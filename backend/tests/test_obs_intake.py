"""F25 T009: one trace covers both parts of the intake graph."""

from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread

import pytest

from cuunan.domain import models
from cuunan.domain.enums import Channel
from cuunan.service import CommandCenter

MESSAGE = "Cứu với, nước ngập tới mái ở Hòa Thịnh, ba người mắc kẹt. SĐT 0900000123"
NODES = ["Trích xuất", "Gộp", "Xếp mức", "Phản hồi"]


@pytest.mark.parametrize("queued", [False, True])
def test_intake_trace_has_root_and_four_nodes(settings, queued, monkeypatch):
    from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter

    from cuunan.obs import Tracing

    new_id = models.new_id
    monkeypatch.setattr(
        models, "new_id", lambda prefix: "msg-a123456789" if prefix == "msg" else new_id(prefix)
    )
    enabled = settings.model_copy(update={"trace_enabled": True})
    sink = InMemorySpanExporter()
    tracing = Tracing(enabled, exporter=sink)
    center = CommandCenter(enabled, tracing=tracing, use_configured_client=False)
    try:
        if queued:
            receipt = center.accept(MESSAGE, Channel.WEB)
            assert not sink.get_finished_spans()
            with ThreadPoolExecutor(max_workers=1) as worker:
                result = worker.submit(center.run_once).result(timeout=10)
            assert result.msg_id == receipt.msg_id
        else:
            result = center.ingest(MESSAGE, Channel.REPLAY)
        assert result is not None
        *nodes, root = sink.get_finished_spans()
        assert root.name == "Tiếp nhận tin"
        assert root.parent is None
        assert [node.name for node in nodes] == NODES
        assert [node.attributes["cuunan.node"] for node in nodes] == ["extract", "fuse", "triage", "notify"]
        assert all(node.parent == root.context for node in nodes)
        assert root.attributes["cuunan.msg_id"] == result.msg_id
        assert root.attributes["cuunan.incident_id"] == result.incident_id
        assert root.attributes["cuunan.state"] == result.state
        assert root.attributes["cuunan.priority"] == result.priority
        assert root.attributes["cuunan.is_new"] is not result.merged
        assert root.attributes["cuunan.channel"] == ("web" if queued else "replay")
        assert root.attributes["cuunan.mode"] == "OFFLINE"
        assert root.attributes["cuunan.lock_wait_ms"] >= 0.0
        assert root.attributes["cuunan.scenario_time"]
        assert "0900000123" not in str([span.attributes for span in [*nodes, root]])
    finally:
        tracing.shutdown()


def test_intake_exports_to_loopback_without_environment_proxy(settings, monkeypatch):
    received = []

    class Collector(BaseHTTPRequestHandler):
        def do_POST(self):
            received.append((self.path, self.rfile.read(int(self.headers["Content-Length"]))))
            self.send_response(200)
            self.send_header("Content-Length", "0")
            self.end_headers()

    monkeypatch.setenv("HTTP_PROXY", "http://example.invalid:8080")
    monkeypatch.setenv("NO_PROXY", "")
    with ThreadingHTTPServer(("127.0.0.1", 0), Collector) as server:
        worker = Thread(target=server.serve_forever, daemon=True)
        worker.start()
        traced = settings.model_copy(
            update={
                "trace_enabled": True,
                "trace_endpoint": f"http://127.0.0.1:{server.server_port}/v1/traces",
            }
        )
        center = CommandCenter(traced, use_configured_client=False)
        try:
            center.ingest(MESSAGE, Channel.WEB)
            center.tracing.shutdown()
        finally:
            server.shutdown()
            worker.join(timeout=5)
    ((path, body),) = received
    assert path == "/v1/traces"
    assert "Tiếp nhận tin".encode() in body
    assert b"0900000123" not in body


def test_offline_rejects_external_trace_endpoint(settings, caplog):
    traced = settings.model_copy(
        update={
            "trace_enabled": True,
            "trace_endpoint": "https://example.invalid/v1/traces",
            "trace_allowed_hosts": ["example.invalid"],
        }
    )
    center = CommandCenter(traced, use_configured_client=False)
    try:
        assert center.ingest(MESSAGE, Channel.WEB).msg_id
    finally:
        center.tracing.shutdown()
    assert caplog.text.count("đích gửi vết không phải máy cục bộ") == 1
