"""F25 T014: AC-F25-02, AC-F25-10, AC-F25-11. Vết không mang số điện thoại, email, khóa liên hệ; trên S1 mọi khóa
thuộc danh sách cho phép và không thuộc tính nào bị bỏ."""

from __future__ import annotations

import pytest

from cuunan.domain.enums import Channel
from cuunan.obs.scrub import MASK, scrub, scrub_attr
from cuunan.obs.tracing import _ALLOWED_KEYS, set_attrs
from tests.obs_scan import scan_spans

pytest.importorskip("opentelemetry.sdk")

S1 = "S1-dong-dak-lak-2025-11"
# Số máy bàn 11 chữ số đầu 02 dựng trong kiểm thử, không phải số thật.
LANDLINE = "02" + "573" + "123456"
FORMS = ["0900 000 123", "+84 900 000 125", "nguoibao@example.com", LANDLINE, "pii://contact/ab12cd34ef"]
TEXT = (
    "nha e o thon 3 xa hoa thinh huyen tay hoa phu yen, nuoc ngap toi mai, 3 nguoi ko ra dc, "
    "goi 0900 000 123 hoac +84 900 000 125, mail nguoibao@example.com, may ban " + LANDLINE
)


def _all_strings(spans):
    for span in spans:
        yield span.name
        for value in (span.attributes or {}).values():
            if isinstance(value, str):
                yield value
        for event in span.events or ():
            for value in (event.attributes or {}).values():
                if isinstance(value, str):
                    yield value


def _digits(s: str) -> str:
    return "".join(ch for ch in s if ch.isdigit())


def test_trace_has_no_phone_number(span_sink):
    center = span_sink.center()
    center.ingest("nha e o thon 3 xa hoa thinh, nuoc ngap, sdt 0900000123", Channel.WEB)
    spans = span_sink.spans()
    assert spans
    for value in _all_strings(spans):
        assert "0900000123" not in _digits(value)


@pytest.mark.parametrize("form", FORMS)
def test_scrub_masks_each_form(form):
    out = scrub(f"liên hệ {form} giúp")
    assert form not in out
    assert MASK in out
    assert len(_digits(out)) < 9


def test_scrub_keeps_ordinary_values():
    for clean in ["Thôn 2 xã Hòa Thịnh", "2025-11-19T21:00:00+07:00", "rules-2026.12.09", "qwen3:1.7b", "P1"]:
        assert scrub(clean) == clean
    assert scrub_attr("cuunan.msg_id", "msg-a123456789") == "msg-a123456789"
    assert MASK in scrub_attr("cuunan.node", "msg-a123456789")


def test_trace_scrubs_all_phone_forms_email_contact_ref(span_sink):
    center = span_sink.center()
    center.ingest(TEXT, Channel.WEB)
    with span_sink.tracing.span("Kiểm thử") as span:
        # Khóa cho phép mà lỡ nhận văn bản tự do: giá trị vẫn qua bộ lọc.
        set_attrs(span, **{"cuunan.node": " ".join(FORMS)})
    spans = span_sink.spans()
    assert scan_spans(spans) == []
    for value in _all_strings(spans):
        for form in FORMS:
            assert form not in value
    (probe,) = [s for s in spans if s.name == "Kiểm thử"]
    assert dict(probe.attributes or {})["cuunan.node"].count(MASK) == len(FORMS)


def test_s1_trace_attributes_allowlisted():
    from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter

    from cuunan.config import get_settings
    from cuunan.obs import Tracing
    from cuunan.replay import ReplayRunner, list_scenarios, load_scenario
    from cuunan.service import CommandCenter

    base = get_settings()
    if S1 not in list_scenarios(base.data_dir):
        pytest.skip("chưa có S1")
    settings = base.model_copy(
        update={"llm_provider": "none", "persist_ledger": False, "trace_enabled": True}
    )
    exporter = InMemorySpanExporter()
    tracing = Tracing(settings, exporter=exporter)
    try:
        center = CommandCenter(settings, tracing=tracing, use_configured_client=False)
        ReplayRunner(center).run_sync(load_scenario(settings.data_dir, S1))
        spans = list(exporter.get_finished_spans())
    finally:
        tracing.shutdown()
    assert len([s for s in spans if s.name == "Tiếp nhận tin"]) >= 70
    keys = {k for s in spans for k in (s.attributes or {})}
    assert keys <= _ALLOWED_KEYS
    assert tracing.status.dropped_attrs == 0
    assert scan_spans(spans) == []
