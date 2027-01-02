"""F25 T006 (một phần), T010, T011: đoạn Tra bộ đệm và Gọi mô hình, nhãn nguồn, số token, chi phí mô hình cục bộ.

AC-F25-04, AC-F25-05, AC-F25-08. Mô hình cục bộ giả: OllamaClient thật với httpx.post bị thay, không mở mạng.
"""

from __future__ import annotations

from itertools import pairwise

import httpx
import pytest

from cuunan.domain.enums import Channel, Hazard, Vulnerable, WaterTrend
from cuunan.extraction.llm import LlmFields, OllamaClient
from cuunan.service import CommandCenter
from tests.obs_scan import scan_spans

pytest.importorskip("opentelemetry.sdk")

TEXT = (
    "nha e o thon 3 xa hoa thinh huyen tay hoa phu yen, nuoc ngap toi mai, 3 nguoi ko ra dc, sdt 0900000123"
)
FIELDS = LlmFields(
    reporter_is_victim=True,
    people_count=3,
    vulnerable=[Vulnerable.NGUOI_GIA],
    hazards=[Hazard.NUOC_DANG],
    water_trend=WaterTrend.DANG_LEN,
    says_already_safe=False,
    address_text="thon 3 xa Hoa Thinh huyen Tay Hoa Phu Yen",
    confidence=0.8,
)


def _fake_ollama(monkeypatch, *, tokens: bool = True, fail: bool = False) -> list[int]:
    calls: list[int] = []

    def post(url, json, timeout):
        request = httpx.Request("POST", url)
        if url.endswith(
            "/api/show"
        ):  # F07 T029: Ollama xác nhận mô hình chạy trên máy này (không phải lời gọi mô hình)
            return httpx.Response(200, json={"details": {}}, request=request)
        calls.append(1)
        if fail:
            raise httpx.ConnectTimeout("hết giờ", request=request)
        body = {"message": {"content": FIELDS.model_dump_json()}}
        if tokens:
            body |= {"prompt_eval_count": 412, "eval_count": 96}
        return httpx.Response(200, json=body, request=request)

    monkeypatch.setattr(httpx, "post", post)
    return calls


def _by_name(spans, name):
    return [s for s in spans if s.name == name]


def test_local_model_call_has_tokens_and_zero_cost(span_sink, monkeypatch):
    _fake_ollama(monkeypatch)
    center = span_sink.center(client=OllamaClient("http://127.0.0.1:11434", "qwen3:1.7b"))
    center.ingest(TEXT, Channel.WEB)
    spans = span_sink.spans()
    (call,) = _by_name(spans, "Gọi mô hình")
    attrs = dict(call.attributes or {})
    assert attrs["gen_ai.system"] == "ollama"
    assert attrs["gen_ai.request.model"] == "qwen3:1.7b"
    assert attrs["gen_ai.usage.input_tokens"] == 412
    assert attrs["gen_ai.usage.output_tokens"] == 96
    assert attrs["cuunan.cost_status"] == "mo_hinh_cuc_bo"
    assert attrs["gen_ai.usage.cost"] == 0.0
    assert attrs["cuunan.source"] == "live"
    (extract,) = _by_name(spans, "Trích xuất")
    assert call.parent is not None
    assert call.parent.span_id == extract.context.span_id
    assert dict(extract.attributes or {})["cuunan.source"] == "live"
    assert not _by_name(spans, "Tra bộ đệm")
    assert scan_spans(spans) == []


def test_missing_tokens_left_unmeasured(span_sink, monkeypatch):
    _fake_ollama(monkeypatch, tokens=False)
    center = span_sink.center(client=OllamaClient("http://127.0.0.1:11434", "qwen3:1.7b"))
    center.ingest(TEXT, Channel.WEB)
    (call,) = _by_name(span_sink.spans(), "Gọi mô hình")
    attrs = dict(call.attributes or {})
    assert "gen_ai.usage.input_tokens" not in attrs
    assert "gen_ai.usage.output_tokens" not in attrs


def test_cache_hit_has_lookup_span_and_no_model_call(span_sink, monkeypatch):
    calls = _fake_ollama(monkeypatch)
    center = span_sink.center(client=OllamaClient("http://127.0.0.1:11434", "qwen3:1.7b"))
    center.ingest(TEXT, Channel.WEB)
    span_sink.exporter.clear()
    center.ingest(TEXT, Channel.WEB)
    spans = span_sink.spans()
    assert len(calls) == 1
    (lookup,) = _by_name(spans, "Tra bộ đệm")
    assert (
        dict(lookup.attributes or {})["cuunan.source"] == "cached"
    )  # AC-F25-05: đoạn Tra bộ đệm nhãn cached
    assert not _by_name(spans, "Gọi mô hình")
    (extract,) = _by_name(spans, "Trích xuất")
    assert dict(extract.attributes or {})["cuunan.source"] == "cached"


def test_rules_only_has_no_model_spans(span_sink):
    center = span_sink.center()
    center.ingest(TEXT, Channel.WEB)
    spans = span_sink.spans()
    assert not _by_name(spans, "Gọi mô hình")
    assert not _by_name(spans, "Tra bộ đệm")
    (extract,) = _by_name(spans, "Trích xuất")
    assert dict(extract.attributes or {})["cuunan.source"] == "rules"


def test_model_error_span_has_only_error_type(span_sink, monkeypatch):
    _fake_ollama(monkeypatch, fail=True)
    center = span_sink.center(client=OllamaClient("http://127.0.0.1:11434", "qwen3:1.7b"))
    assert center.ingest(TEXT, Channel.WEB) is not None  # rơi về bộ quy tắc, tin không mất
    spans = span_sink.spans()
    (call,) = _by_name(spans, "Gọi mô hình")
    attrs = dict(call.attributes or {})
    assert attrs["error.type"] == "LlmError"
    assert call.status.status_code.name == "ERROR"
    assert not call.events
    assert "gen_ai.usage.cost" not in attrs
    assert "cuunan.cost_status" not in attrs
    (extract,) = _by_name(spans, "Trích xuất")
    assert dict(extract.attributes or {})["cuunan.source"] == "rules"


def test_model_error_outcome_is_the_same_with_tracing_off(span_sink, monkeypatch):
    """AC-F25-08: mô hình lỗi rồi rơi về quy tắc; mức, trạng thái và dãy bản ghi nhật ký giống hệt khi tắt truy vết."""
    _fake_ollama(monkeypatch, fail=True)
    traced = span_sink.center(client=OllamaClient("http://127.0.0.1:11434", "qwen3:1.7b"))
    plain = CommandCenter(
        span_sink.settings.model_copy(update={"trace_enabled": False}),
        use_configured_client=False,
        client=OllamaClient("http://127.0.0.1:11434", "qwen3:1.7b"),
    )
    with_trace, without = traced.ingest(TEXT, Channel.WEB), plain.ingest(TEXT, Channel.WEB)
    assert with_trace is not None
    assert without is not None
    assert (with_trace.priority, with_trace.state) == (without.priority, without.state)
    assert [e.action for e in traced.ledger] == [e.action for e in plain.ledger]
    assert _by_name(span_sink.spans(), "Gọi mô hình")  # lượt bật truy vết đúng là có đoạn lỗi


def test_root_and_four_steps_in_order(span_sink, monkeypatch):
    """AC-F25-01: một vết cho một tin, gốc Tiếp nhận tin và bốn đoạn bước đúng thứ tự, cùng một mã vết."""
    _fake_ollama(monkeypatch)
    center = span_sink.center(client=OllamaClient("http://127.0.0.1:11434", "qwen3:1.7b"))
    center.ingest(TEXT, Channel.WEB)
    spans = span_sink.spans()
    (root,) = _by_name(spans, "Tiếp nhận tin")
    assert root.parent is None
    assert {s.context.trace_id for s in spans} == {root.context.trace_id}
    steps = sorted(
        (s for s in spans if s.parent is not None and s.parent.span_id == root.context.span_id),
        key=lambda s: s.start_time,
    )
    assert [s.name for s in steps] == ["Trích xuất", "Gộp", "Xếp mức", "Phản hồi"]
    assert [dict(s.attributes or {})["cuunan.node"] for s in steps] == ["extract", "fuse", "triage", "notify"]
    for earlier, later in pairwise(steps):
        assert earlier.end_time <= later.start_time
    attrs = dict(root.attributes or {})
    assert attrs["cuunan.channel"] == "web"
    assert attrs["cuunan.mode"] == "OFFLINE"
