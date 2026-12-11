"""F25 T017, T019: gửi vết khi dịch vụ truy vết tắt, treo, trả 3xx hoặc đích không hợp lệ; khối tracing của /health.

AC-F25-03, AC-F25-12, AC-F25-14, AC-F25-15, AC-F25-16. Dịch vụ truy vết giả là máy chủ HTTP trên 127.0.0.1.
"""

from __future__ import annotations

import logging
import socket
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Event, Thread

import pytest
from pydantic import SecretStr

from cuunan.api.main import health
from cuunan.config import OperatingMode
from cuunan.domain.enums import Channel
from cuunan.obs import Tracing
from cuunan.obs.export import LOST_MESSAGE, GuardedExporter, TraceState, TraceStatus
from cuunan.service import CommandCenter

pytest.importorskip("opentelemetry.sdk")

MESSAGES = [
    "Cứu với, nước ngập tới mái ở Hòa Thịnh, ba người mắc kẹt",
    "Thôn 2 xã Hòa Thịnh nước lên nhanh, có bà cụ 80 tuổi",
    "Nhà ở Phú Hòa ngập tới cổ, hai trẻ nhỏ chưa ra được",
]
SECRET = "Authorization=Basic%20bWF0LWtoYXUtdGh1"  # khóa thử, không được lộ ra /health


def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


class _Collector:
    """Dịch vụ truy vết giả: ghi đường dẫn mỗi POST; có thể trả mã khác hoặc treo."""

    def __init__(
        self, status: int = 200, hang: Event | None = None, body: bytes = b"", content_type: str = ""
    ) -> None:
        paths: list[str] = []
        header_names: set[str] = set()
        self.paths = paths
        self.header_names = header_names

        class Handler(BaseHTTPRequestHandler):
            def do_POST(self) -> None:
                self.rfile.read(int(self.headers.get("Content-Length", "0")))
                paths.append(self.path)
                header_names.update(k.lower() for k in self.headers)
                if hang is not None:
                    hang.wait(10)
                self.send_response(status)
                if status in (301, 302, 307, 308):
                    self.send_header("Location", "http://127.0.0.1:9/khac")
                if content_type:
                    self.send_header("Content-Type", content_type)
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, format: str, *args: object) -> None:
                return

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.server.daemon_threads = True
        self.url = f"http://127.0.0.1:{self.server.server_address[1]}/api/public/otel/v1/traces"
        Thread(target=self.server.serve_forever, daemon=True).start()

    def close(self) -> None:
        self.server.shutdown()
        self.server.server_close()


def _center(settings, endpoint: str, **extra) -> CommandCenter:
    enabled = settings.model_copy(update={"trace_enabled": True, "trace_endpoint": endpoint, **extra})
    return CommandCenter(enabled, use_configured_client=False)


def _ingest_all(center: CommandCenter) -> float:
    start = time.perf_counter()
    for text in MESSAGES:
        assert center.ingest(text, Channel.REPLAY) is not None
    return time.perf_counter() - start


def _lost_warnings(caplog) -> list[logging.LogRecord]:
    return [r for r in caplog.records if r.levelno == logging.WARNING and r.getMessage() == LOST_MESSAGE]


def test_trace_service_down_pipeline_ok_one_warning(settings, caplog):
    caplog.set_level(logging.INFO)
    center = _center(settings, f"http://127.0.0.1:{_free_port()}/api/public/otel/v1/traces")
    _ingest_all(center)
    started = time.perf_counter()
    center.tracing.shutdown()
    assert time.perf_counter() - started < 5.5
    assert len(_lost_warnings(caplog)) == 1
    state = center.tracing.health()
    assert state["state"] == TraceState.MAT_KET_NOI
    assert state["endpoint_kind"] == "may_cuc_bo"
    assert state["first_error_at"]
    assert state["dropped_spans"] > 0
    assert center.ledger.verify()
    # Không còn dòng nào từ bộ gửi gốc: chỉ GuardedExporter báo lỗi gửi.
    assert not [
        r for r in caplog.records if r.name.startswith("opentelemetry") and r.levelno >= logging.WARNING
    ]


def test_local_collector_receives_traces_offline(settings):
    collector = _Collector()
    try:
        center = _center(settings, collector.url)
        assert center.settings.mode == OperatingMode.OFFLINE
        _ingest_all(center)
        center.tracing.shutdown()
        assert collector.paths
        assert set(collector.paths) == {"/api/public/otel/v1/traces"}
        assert center.tracing.health()["state"] == TraceState.DANG_GUI
        assert center.tracing.health()["dropped_spans"] == 0
    finally:
        collector.close()


def test_env_otlp_headers_never_sent(settings, monkeypatch):
    # Khóa của collector khác đặt cho cả tiến trình không được gửi kèm tới đích của bàn trực.
    monkeypatch.setenv("OTEL_EXPORTER_OTLP_HEADERS", "x-khoa-khac=bi-mat-1")
    monkeypatch.setenv("OTEL_EXPORTER_OTLP_TRACES_HEADERS", "x-khoa-vet=bi-mat-2")
    collector = _Collector()
    try:
        center = _center(settings, collector.url, trace_headers=SecretStr("Authorization=Basic%20abc"))
        _ingest_all(center)
        center.tracing.shutdown()
        assert collector.paths
        assert "authorization" in collector.header_names
        assert not collector.header_names & {"x-khoa-khac", "x-khoa-vet"}
    finally:
        collector.close()


def _partial_body(kind: str, rejected: int) -> tuple[bytes, str]:
    if kind == "json":
        return (b'{"partialSuccess": {"rejectedSpans": "%d"}}' % rejected, "application/json")
    from opentelemetry.proto.collector.trace.v1.trace_service_pb2 import ExportTraceServiceResponse

    message = ExportTraceServiceResponse()
    message.partial_success.rejected_spans = rejected
    return (message.SerializeToString(), "application/x-protobuf")


@pytest.mark.parametrize("kind", ["protobuf", "json"])
def test_partial_success_rejected_spans_are_counted(settings, kind):
    body, content_type = _partial_body(kind, 2)
    collector = _Collector(body=body, content_type=content_type)
    try:
        center = _center(settings, collector.url)
        _ingest_all(center)
        center.tracing.shutdown()
        assert collector.paths
        state = center.tracing.health()
        assert state["state"] == TraceState.DANG_GUI
        assert state["dropped_spans"] == 2 * len(collector.paths)
    finally:
        collector.close()


def test_redirect_counts_as_lost_not_sending(settings, caplog):
    caplog.set_level(logging.INFO)
    collector = _Collector(status=307)
    try:
        center = _center(settings, collector.url)
        _ingest_all(center)
        center.tracing.shutdown()
        assert collector.paths
        assert center.tracing.health()["state"] == TraceState.MAT_KET_NOI
        assert len(_lost_warnings(caplog)) == 1
    finally:
        collector.close()


def test_hung_service_does_not_slow_intake_and_shutdown_is_bounded(settings):
    release = Event()
    collector = _Collector(hang=release)
    try:
        center = _center(settings, collector.url)
        baseline = _ingest_all(CommandCenter(settings, use_configured_client=False))
        elapsed = _ingest_all(center)
        # Gửi chạy nền: tin không chờ dịch vụ treo. Ngưỡng nới cho CI.
        assert elapsed < baseline + 1.0
        started = time.perf_counter()
        center.tracing.shutdown()
        assert time.perf_counter() - started < 5.5
    finally:
        release.set()
        collector.close()


@pytest.fixture
def no_network(monkeypatch):
    attempts: list[object] = []

    def refuse(*args: object, **kwargs: object):
        attempts.append(args[0] if args else kwargs)
        raise OSError("kiểm thử chặn mọi kết nối mạng")

    monkeypatch.setattr(socket, "create_connection", refuse)
    monkeypatch.setattr(socket, "getaddrinfo", refuse)
    return attempts


def test_disallowed_endpoint_no_connection_one_warning(settings, caplog, no_network):
    caplog.set_level(logging.WARNING)
    center = _center(
        settings.model_copy(
            update={"mode": OperatingMode.ONLINE, "contact_key": SecretStr("khoa-thu-lien-he")}
        ),
        "https://vet.example.com/api/public/otel/v1/traces",
    )
    _ingest_all(center)
    center.tracing.shutdown()
    assert no_network == []
    warnings = [
        r for r in caplog.records if r.levelno == logging.WARNING and "danh sách cho phép" in r.getMessage()
    ]
    assert len(warnings) == 1
    assert center.tracing.health() | {} == {
        "state": "tu_choi_dich",
        "endpoint_kind": "khong_hop_le",
        "first_error_at": None,
        "dropped_spans": 0,
        "dropped_attrs": 0,
    }


def test_offline_refuses_allowed_remote_host(settings, no_network):
    center = _center(
        settings,
        "https://vet.example.com/api/public/otel/v1/traces",
        trace_allowed_hosts=["vet.example.com"],
    )
    _ingest_all(center)
    center.tracing.shutdown()
    assert no_network == []
    assert center.tracing.health()["state"] == TraceState.TU_CHOI_DICH


def test_offline_tracing_off_opens_no_socket(settings, no_network):
    center = CommandCenter(settings, use_configured_client=False)
    _ingest_all(center)
    center.tracing.shutdown()
    assert no_network == []
    assert center.tracing.health()["state"] == TraceState.TAT
    assert center.tracing.health()["endpoint_kind"] is None


def test_guarded_exporter_recovers_with_one_info_line(caplog):
    from opentelemetry.sdk.trace.export import SpanExportResult

    caplog.set_level(logging.INFO, logger="cuunan.obs")
    results = [Exception("mất mạng"), SpanExportResult.FAILURE, SpanExportResult.SUCCESS]

    class Flaky:
        def export(self, spans):
            outcome = results.pop(0)
            if isinstance(outcome, Exception):
                raise outcome
            return outcome

        def shutdown(self) -> None:
            return

        def force_flush(self, timeout_millis: int = 0) -> bool:
            return True

    status = TraceStatus(TraceState.DANG_GUI)
    guarded = GuardedExporter(Flaky(), status)  # pyright: ignore[reportArgumentType]
    assert guarded.export([object(), object()]) == SpanExportResult.FAILURE  # pyright: ignore[reportArgumentType]
    assert guarded.export([object()]) == SpanExportResult.FAILURE  # pyright: ignore[reportArgumentType]
    assert status.as_dict()["dropped_spans"] == 3
    assert guarded.export([object()]) == SpanExportResult.SUCCESS  # pyright: ignore[reportArgumentType]
    messages = [(r.levelname, r.getMessage()) for r in caplog.records if r.name == "cuunan.obs"]
    assert messages == [("WARNING", LOST_MESSAGE), ("INFO", "đã gửi lại được vết tới dịch vụ truy vết")]
    assert status.as_dict()["state"] == "dang_gui"
    assert status.as_dict()["first_error_at"] is None


def test_health_reports_tracing_state(settings):
    """T019: ba trạng thái tắt, đang gửi, mất kết nối; không lộ đích hay khóa."""
    off = health(CommandCenter(settings, use_configured_client=False))
    assert off["tracing"] == {
        "state": "tat",
        "endpoint_kind": None,
        "first_error_at": None,
        "dropped_spans": 0,
        "dropped_attrs": 0,
    }
    assert off["status"] == "ok"

    from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter

    enabled = settings.model_copy(update={"trace_enabled": True})
    sending = CommandCenter(
        enabled, tracing=Tracing(enabled, exporter=InMemorySpanExporter()), use_configured_client=False
    )
    assert health(sending)["tracing"]["state"] == "dang_gui"

    port = _free_port()
    lost = _center(
        settings, f"http://127.0.0.1:{port}/api/public/otel/v1/traces", trace_headers=SecretStr(SECRET)
    )
    _ingest_all(lost)
    lost.tracing.shutdown()
    body = health(lost)
    assert body["tracing"]["state"] == "mat_ket_noi"
    text = repr(body)
    assert "bWF0LWtoYXUtdGh1" not in text
    assert str(port) not in text
    assert "127.0.0.1" not in text
