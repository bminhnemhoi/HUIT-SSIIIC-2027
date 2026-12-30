"""F25 T016: vết đi qua OTLP/HTTP thật tới bộ nhận loopback, có đoạn "Gọi mô hình", không mang dữ liệu cá nhân."""

from __future__ import annotations

import pytest

pytest.importorskip("opentelemetry.sdk")

from tests.obs_loopback import FIELD_TEXT, PHONE, Receiver, leaks, page, run_scan


def test_wire_scan_covers_model_calls_without_leaks():
    result = run_scan(limit=4)
    assert result["mo_hinh"].startswith("giả lập")
    assert result["vet_du_goc_va_bon_doan"] == result["tin"] == 5
    assert result["goi_mo_hinh"] >= 5
    assert result["goi_mo_hinh_co_token"] == result["goi_mo_hinh"]
    assert not any(result["ro_ri"].values())
    assert result["truy_vet"]["dropped_spans"] == 0
    assert result["nhat_ky_hop_le"]


def test_leak_check_finds_planted_leaks():
    """Đối chứng: bộ quét phải thấy số điện thoại và chữ của tin khi chúng thật sự nằm trong gói OTLP."""
    from opentelemetry.proto.collector.trace.v1.trace_service_pb2 import ExportTraceServiceRequest

    request = ExportTraceServiceRequest()
    span = request.resource_spans.add().scope_spans.add().spans.add(name="Trích xuất")
    span.attributes.add(key="cuunan.node").value.string_value = FIELD_TEXT
    span.status.message = f"lỗi {PHONE}"
    sink = Receiver()
    sink.add(request.SerializeToString())
    assert all(leaks(sink, [FIELD_TEXT]).values())
    assert "Trích xuất" in page(sink)


def test_viewer_escapes_span_text():
    from opentelemetry.proto.collector.trace.v1.trace_service_pb2 import ExportTraceServiceRequest

    request = ExportTraceServiceRequest()
    request.resource_spans.add().scope_spans.add().spans.add(name="<script>x</script>")
    sink = Receiver()
    sink.add(request.SerializeToString())
    assert "<script>" not in page(sink)


def test_viewer_puts_parent_first_when_starts_tie():
    from opentelemetry.proto.collector.trace.v1.trace_service_pb2 import ExportTraceServiceRequest

    request = ExportTraceServiceRequest()
    spans = request.resource_spans.add().scope_spans.add().spans
    spans.add(
        name="con", span_id=b"2" * 8, parent_span_id=b"1" * 8, start_time_unix_nano=5, end_time_unix_nano=6
    )
    spans.add(name="cha", span_id=b"1" * 8, start_time_unix_nano=5, end_time_unix_nano=9)
    sink = Receiver()
    sink.add(request.SerializeToString())
    html = page(sink)
    assert html.index(">cha<") < html.index(">con<")
