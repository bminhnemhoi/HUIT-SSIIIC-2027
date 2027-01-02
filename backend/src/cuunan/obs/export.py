"""Gửi vết có rào chắn (F25 T021, research R6, contracts/health-tracing.md).

Dịch vụ truy vết tắt, treo hay trả lỗi thì xử lý tin vẫn chạy: mọi lỗi gửi bị nuốt ở đây, chỉ ghi một cảnh báo cho mỗi
đợt mất kết nối và một dòng thông tin khi gửi lại được.
"""

from __future__ import annotations

import logging
import threading
from collections.abc import Sequence
from datetime import UTC, datetime
from enum import StrEnum
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from opentelemetry.sdk.trace import ReadableSpan
    from opentelemetry.sdk.trace.export import SpanExporter, SpanExportResult

log = logging.getLogger("cuunan.obs")

LOST_MESSAGE = "không gửi được vết tới dịch vụ truy vết; xử lý tin vẫn chạy bình thường"
BACK_MESSAGE = "đã gửi lại được vết tới dịch vụ truy vết"
# Logger của bộ gửi OTLP 1.46.1 và của hàng đợi theo lô trong SDK (research R6). Chỉ GuardedExporter được báo lỗi gửi.
_EXPORTER_LOGGERS = (
    "opentelemetry.exporter.otlp.proto.http.trace_exporter",
    "opentelemetry.exporter.otlp.common",
    "opentelemetry.exporter.http.transport",
)
_QUEUE_LOGGER = "opentelemetry.sdk._shared_internal"


class TraceState(StrEnum):
    TAT = "tat"
    DANG_GUI = "dang_gui"
    MAT_KET_NOI = "mat_ket_noi"
    TU_CHOI_DICH = "tu_choi_dich"
    THIEU_GOI = "thieu_goi"


class EndpointKind(StrEnum):
    MAY_CUC_BO = "may_cuc_bo"
    DANH_SACH_CHO_PHEP = "danh_sach_cho_phep"
    KHONG_HOP_LE = "khong_hop_le"


class TraceStatus:
    """Trạng thái gửi vết cho khối `tracing` của /health. Không giữ địa chỉ đích hay khóa."""

    def __init__(self, state: TraceState = TraceState.TAT, endpoint_kind: EndpointKind | None = None) -> None:
        self._lock = threading.Lock()
        self.trace_state = state
        self.endpoint_kind = endpoint_kind
        self.first_error_at: datetime | None = None
        self.dropped_spans = 0
        self.dropped_attrs = 0

    def drop_spans(self, count: int) -> None:
        with self._lock:
            self.dropped_spans += count

    def drop_attr(self) -> None:
        with self._lock:
            self.dropped_attrs += 1

    def mark_lost(self) -> bool:
        """Ghi đợt mất kết nối; trả True nếu đây là lần đầu của đợt (cần cảnh báo)."""
        with self._lock:
            if self.trace_state == TraceState.MAT_KET_NOI:
                return False
            self.trace_state = TraceState.MAT_KET_NOI
            self.first_error_at = datetime.now(UTC)
            return True

    def mark_sent(self) -> bool:
        """Ghi gửi được; trả True nếu vừa hồi phục sau mất kết nối."""
        with self._lock:
            recovered = self.trace_state == TraceState.MAT_KET_NOI
            self.trace_state = TraceState.DANG_GUI
            self.first_error_at = None
            return recovered

    def as_dict(self) -> dict[str, Any]:
        with self._lock:
            return {
                "state": self.trace_state.value,
                "endpoint_kind": None if self.trace_state == TraceState.TAT else self.endpoint_kind,
                "first_error_at": self.first_error_at.isoformat() if self.first_error_at else None,
                "dropped_spans": self.dropped_spans,
                "dropped_attrs": self.dropped_attrs,
            }


class _QueueFullFilter(logging.Filter):
    """Đếm đoạn bị bỏ khi hàng đợi đầy và chặn cảnh báo lặp của SDK (mỗi đoạn một dòng)."""

    def __init__(self, status: TraceStatus) -> None:
        super().__init__()
        self.status = status

    def filter(self, record: logging.LogRecord) -> bool:
        if record.getMessage().startswith("Queue full"):
            self.status.drop_spans(1)
            return False
        return True


def quiet_exporter_logs(status: TraceStatus) -> _QueueFullFilter:
    for name in _EXPORTER_LOGGERS:
        logging.getLogger(name).setLevel(logging.CRITICAL)
    queue_filter = _QueueFullFilter(status)
    logging.getLogger(_QUEUE_LOGGER).addFilter(queue_filter)
    return queue_filter


def release_exporter_logs(queue_filter: _QueueFullFilter) -> None:
    logging.getLogger(_QUEUE_LOGGER).removeFilter(queue_filter)


def _rejected_spans(response: Any) -> int:
    """Số đoạn vết đích từ chối trong phản hồi 2xx; đọc lỗi thì coi là 0."""
    code = getattr(response, "status_code", None)
    body = getattr(response, "content", b"")
    if code is None or not 200 <= code < 300 or not body:
        return 0
    try:
        if "json" in str(response.headers.get("Content-Type", "")).lower():
            import json

            data = json.loads(body)
            partial = data.get("partialSuccess") or data.get("partial_success") or {}
            value = partial.get("rejectedSpans", partial.get("rejected_spans", 0))
        else:
            from opentelemetry.proto.collector.trace.v1.trace_service_pb2 import ExportTraceServiceResponse

            message = ExportTraceServiceResponse()
            message.ParseFromString(body)
            value = message.partial_success.rejected_spans
        return max(int(value), 0)
    except Exception:  # phản hồi lạ không được làm hỏng bộ gửi
        return 0


class GuardedExporter:
    """Bọc bộ gửi OTLP: không bao giờ ném lỗi, trạng thái chỉ là "đang gửi" khi đích trả 2xx."""

    def __init__(self, inner: SpanExporter, status: TraceStatus) -> None:
        self._inner = inner
        self._status = status
        self._local = threading.local()

    def record_response(self, response: Any, *args: Any, **kwargs: Any) -> None:
        """Móc phản hồi của phiên HTTP: bộ gửi gốc coi cả 3xx là thành công (research R6).

        OTLP trả 2xx cả khi đích từ chối một phần lô (``partial_success.rejected_spans``); số đó được tính vào
        số đoạn vết bị bỏ.
        """
        self._local.code = getattr(response, "status_code", None)
        self._local.rejected = _rejected_spans(response)

    def export(self, spans: Sequence[ReadableSpan]) -> SpanExportResult:
        from opentelemetry.sdk.trace.export import SpanExportResult

        self._local.code = None
        self._local.rejected = 0
        try:
            result = self._inner.export(spans)
        except Exception:  # rào chắn: lỗi gửi vết không được chạm tới xử lý tin
            result = SpanExportResult.FAILURE
        code = getattr(self._local, "code", None)
        ok = result == SpanExportResult.SUCCESS and (code is None or 200 <= code < 300)
        if ok:
            rejected = min(getattr(self._local, "rejected", 0), len(spans))
            if rejected:
                self._status.drop_spans(rejected)
            if self._status.mark_sent():
                log.info(BACK_MESSAGE)
            return SpanExportResult.SUCCESS
        self._status.drop_spans(len(spans))
        if self._status.mark_lost():
            log.warning(LOST_MESSAGE)
        return SpanExportResult.FAILURE

    def shutdown(self) -> None:
        try:
            self._inner.shutdown()
        except Exception:
            log.debug("bộ gửi vết lỗi khi tắt", exc_info=True)

    def force_flush(self, timeout_millis: int = 30000) -> bool:
        try:
            return bool(self._inner.force_flush(timeout_millis))
        except Exception:
            return False
