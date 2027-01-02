"""Vết OpenTelemetry cho luồng tiếp nhận, mặc định tắt."""

from __future__ import annotations

import logging
import threading
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from functools import wraps
from ipaddress import ip_address
from typing import TYPE_CHECKING, Any
from urllib.parse import unquote, urlsplit, urlunsplit

from cuunan.config import OperatingMode, Settings
from cuunan.obs.export import (
    EndpointKind,
    GuardedExporter,
    TraceState,
    TraceStatus,
    quiet_exporter_logs,
    release_exporter_logs,
)
from cuunan.obs.scrub import scrub_attr

if TYPE_CHECKING:
    from opentelemetry.sdk.trace import TracerProvider
    from opentelemetry.sdk.trace.export import SpanExporter
    from opentelemetry.trace import Span, Tracer

log = logging.getLogger(__name__)
_current: ContextVar[Tracing | None] = ContextVar("cuunan_tracing", default=None)
_ALLOWED_KEYS = frozenset(
    {
        "cuunan.node",
        "cuunan.msg_id",
        "cuunan.incident_id",
        "cuunan.channel",
        "cuunan.mode",
        "cuunan.is_new",
        "cuunan.state",
        "cuunan.priority",
        "cuunan.lock_wait_ms",
        "cuunan.scenario_time",
        "error.type",
        # F25 T010, T011: đoạn Tra bộ đệm và Gọi mô hình (data-model.md mục 2).
        "cuunan.source",
        "cuunan.escalated",
        "cuunan.inner_retries",
        "cuunan.cost_status",
        "cuunan.calls_unmeasured",
        "cuunan.price_as_of",
        "gen_ai.system",
        "gen_ai.request.model",
        "gen_ai.usage.input_tokens",
        "gen_ai.usage.output_tokens",
        "gen_ai.usage.cost",
        # F25 T013: luồng duyệt và luồng điều động (data-model.md mục 1.2).
        "cuunan.plan_id",
        "cuunan.paused_for_human",
        "cuunan.rerun_after_pause",
        "cuunan.human_wait_s",
        "cuunan.decider_role",
    }
)


def _endpoint(settings: Settings) -> tuple[str, EndpointKind] | None:
    try:
        parts = urlsplit(settings.trace_endpoint)
        host = parts.hostname
        port = parts.port
        if (
            parts.scheme not in {"http", "https"}
            or not host
            or parts.username is not None
            or parts.password is not None
            or parts.fragment
        ):
            return None
        if host == "localhost":
            # Ghim địa chỉ vòng lặp thay vì phân giải tên trong chế độ ngoại tuyến.
            parts = parts._replace(netloc=f"127.0.0.1:{port}" if port else "127.0.0.1")
            return urlunsplit(parts), EndpointKind.MAY_CUC_BO
        try:
            address = ip_address(host)
        except ValueError:
            address = None
        if address is not None and address.is_loopback:
            return settings.trace_endpoint, EndpointKind.MAY_CUC_BO
        if settings.mode != OperatingMode.OFFLINE and host in settings.trace_allowed_hosts:
            return settings.trace_endpoint, EndpointKind.DANH_SACH_CHO_PHEP
    except ValueError:
        return None
    return None


def _headers(settings: Settings) -> dict[str, str]:
    headers = {}
    if settings.trace_headers:
        for entry in settings.trace_headers.get_secret_value().split(","):
            key, separator, value = entry.partition("=")
            if separator:
                headers[unquote(key.strip())] = unquote(value.strip())
    return headers


# Header HTTP chuẩn mà bộ gửi OTLP và requests tự đặt; mọi header khác phải do CUUNAN_TRACE_HEADERS khai.
_TRANSPORT_HEADERS = frozenset(
    {
        "accept",
        "accept-encoding",
        "connection",
        "content-encoding",
        "content-length",
        "content-type",
        "user-agent",
    }
)


def _own_headers_session(own: dict[str, str]) -> Any:
    """Phiên requests chỉ gửi header của bàn trực.

    Bộ gửi OTLP gộp OTEL_EXPORTER_OTLP_HEADERS và OTEL_EXPORTER_OTLP_TRACES_HEADERS của cả tiến trình vào mỗi
    lần gửi; khóa dành cho collector khác vì thế có thể đi tới đích của bàn trực. Phiên này bỏ mọi header không
    nằm trong header chuẩn hay header bàn trực khai, ngay trước khi gửi.
    """
    from requests import Session

    allowed = _TRANSPORT_HEADERS | {key.lower() for key in own}

    class _OwnHeadersSession(Session):
        def send(self, request: Any, **kwargs: Any) -> Any:
            for key in [k for k in request.headers if k.lower() not in allowed]:
                del request.headers[key]
            return super().send(request, **kwargs)

    session = _OwnHeadersSession()
    session.trust_env = False
    return session


class Tracing:
    """Nguồn vết riêng của một bàn trực, không cài tracer toàn cục."""

    def __init__(self, settings: Settings, *, exporter: SpanExporter | None = None) -> None:
        self._provider: TracerProvider | None = None
        self._tracer: Tracer | None = None
        self._queue_filter = None
        self.status = TraceStatus()
        # Mốc dừng chờ người của luồng duyệt và điều động (obs/flows.py), riêng cho bàn trực này.
        self.flow_paused: dict[str, float] = {}
        self.flow_resumed: set[str] = set()
        if not settings.trace_enabled:
            return
        target = _endpoint(settings)
        if target is None and exporter is None:
            # T020: không dựng bộ gửi, không tra DNS, không mở kết nối nào.
            self.status = TraceStatus(TraceState.TU_CHOI_DICH, EndpointKind.KHONG_HOP_LE)
            log.warning(
                "đích gửi vết không phải máy cục bộ và không có trong danh sách cho phép; không gửi vết"
            )
            return
        try:
            from opentelemetry.sdk.resources import Resource
            from opentelemetry.sdk.trace import TracerProvider
            from opentelemetry.sdk.trace.export import BatchSpanProcessor, SimpleSpanProcessor

            if exporter is not None:
                processor = SimpleSpanProcessor(exporter)
                self.status = TraceStatus(TraceState.DANG_GUI, EndpointKind.MAY_CUC_BO)
            else:
                from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter

                assert target is not None
                endpoint, kind = target
                self.status = TraceStatus(TraceState.DANG_GUI, kind)
                own = _headers(settings)
                session = _own_headers_session(own)
                transport = OTLPSpanExporter(endpoint=endpoint, headers=own, timeout=2.0, session=session)
                # T021: gửi nền theo lô qua rào chắn; lỗi gửi không bao giờ chạm tới luồng xử lý tin.
                guarded = GuardedExporter(transport, self.status)
                session.hooks["response"].append(guarded.record_response)
                self._queue_filter = quiet_exporter_logs(self.status)
                processor = BatchSpanProcessor(
                    guarded,  # pyright: ignore[reportArgumentType]
                    max_queue_size=2048,
                    max_export_batch_size=512,
                    schedule_delay_millis=2000,
                )
        except ImportError:
            self.status = TraceStatus(TraceState.THIEU_GOI)
            log.warning("chưa cài nhóm phụ thuộc obs; không gửi vết")
            return
        except (OSError, ValueError):
            log.warning("không khởi tạo được bộ gửi vết; xử lý tin vẫn chạy bình thường")
            return
        self._provider = TracerProvider(resource=Resource({"service.name": "cuunan"}), shutdown_on_exit=False)
        self._provider.add_span_processor(processor)
        self._tracer = self._provider.get_tracer("cuunan.intake")

    @contextmanager
    def span(self, name: str, *, root: bool = False) -> Iterator[Span | None]:
        if self._tracer is None:
            yield None
            return
        from opentelemetry.context import Context
        from opentelemetry.trace import StatusCode

        token = _current.set(self)
        try:
            with self._tracer.start_as_current_span(
                name,
                context=Context() if root else None,
                record_exception=False,
                set_status_on_exception=False,
            ) as span:
                try:
                    yield span
                except Exception as error:
                    set_attrs(span, **{"error.type": type(error).__name__})
                    span.set_status(StatusCode.ERROR)
                    raise
        finally:
            _current.reset(token)

    def shutdown(self, timeout_s: float = 5.0) -> None:
        """Đẩy nốt và tắt bộ gửi trong tối đa ``timeout_s`` giây (research R6), kể cả khi dịch vụ truy vết treo."""
        provider, self._provider = self._provider, None
        self._tracer = None
        if provider is None:
            return

        def close() -> None:
            try:
                provider.force_flush(timeout_millis=int(timeout_s * 1000 / 2))
                provider.shutdown()
            except Exception:  # tắt máy không được hỏng vì dịch vụ truy vết
                log.debug("lỗi khi tắt bộ gửi vết", exc_info=True)

        worker = threading.Thread(target=close, name="cuunan-trace-shutdown", daemon=True)
        worker.start()
        worker.join(timeout_s)
        if self._queue_filter is not None:
            release_exporter_logs(self._queue_filter)
            self._queue_filter = None

    def clear_flows(self) -> None:
        """Bỏ mốc dừng chờ người, dùng khi làm mới dữ liệu demo."""
        self.flow_paused.clear()
        self.flow_resumed.clear()

    def health(self) -> dict[str, Any]:
        return self.status.as_dict()


def set_attrs(span: Span | None, **attrs: str | int | float | bool | None) -> None:
    if span is None:
        return
    for key, value in attrs.items():
        if key not in _ALLOWED_KEYS:
            tracing = _current.get()
            if tracing is not None:
                tracing.status.drop_attr()
            continue
        if value is not None:
            if isinstance(value, str):
                value = scrub_attr(key, value)  # F25 T015: obs/scrub.py
            span.set_attribute(key, value)


def traced_node[**P, R](code: str, name: str) -> Callable[[Callable[P, R]], Callable[P, R]]:
    def decorate(node: Callable[P, R]) -> Callable[P, R]:
        @wraps(node)
        def run(*args: P.args, **kwargs: P.kwargs) -> R:
            tracing = _current.get()
            if tracing is None:
                return node(*args, **kwargs)
            with tracing.span(name) as span:
                set_attrs(span, **{"cuunan.node": code})
                return node(*args, **kwargs)

        return run

    return decorate
