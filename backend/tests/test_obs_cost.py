"""F25 T007 (phần bảng giá), T012: chi phí theo bảng giá có ngày, "chưa đo" khi thiếu, bảng giá thiếu ngày hay nguồn bị từ chối.

AC-F25-06, AC-F25-07. Mô hình đám mây giả: không mở mạng, báo số token qua report_usage như máy khách thật.
Tổng chi phí ở gốc vết tính bằng ``summarize`` trên các lần gọi của tin; nối vào đoạn gốc ở service/center.py là việc
riêng (ghi ở DIEU-PHOI.md).
"""

from __future__ import annotations

import json
from datetime import date, timedelta

import pytest
from pydantic import SecretStr

from cuunan.config import REPO_ROOT, OperatingMode, Settings
from cuunan.domain.enums import Channel, Hazard, WaterTrend
from cuunan.extraction.llm import LlmFields
from cuunan.obs import pricing
from cuunan.obs.pricing import PriceTableError, load_price_table, parse_price_table, price_call
from cuunan.obs.usage import counting, report_usage, summarize

pytest.importorskip("opentelemetry.sdk")

TEXT = "nha e o thon 3 xa hoa thinh huyen tay hoa phu yen, nuoc ngap toi mai, 3 nguoi ko ra dc"
SMALL, LARGE = "claude-haiku-5-5", "claude-opus-5-5"
SOURCE = "https://platform.claude.com/docs/en/about-claude/pricing"
TABLE = {
    "version": "pricing-test",
    "currency": "USD",
    "entries": [
        {
            "provider": "anthropic",
            "model": SMALL,
            "input_usd_per_mtok": 0.1,
            "output_usd_per_mtok": 0.5,
            "as_of": "2026-12-11",
            "source": SOURCE,
        },
        {
            "provider": "anthropic",
            "model": LARGE,
            "input_usd_per_mtok": 4,
            "output_usd_per_mtok": 20,
            "as_of": "2026-12-11",
            "source": SOURCE,
        },
    ],
}


def _fields(confidence: float) -> LlmFields:
    return LlmFields(
        reporter_is_victim=True,
        people_count=3,
        vulnerable=[],
        hazards=[Hazard.NUOC_DANG],
        water_trend=WaterTrend.DANG_LEN,
        says_already_safe=False,
        address_text="thon 3 xa Hoa Thinh",
        confidence=confidence,
    )


class FakeCloud:
    """Mô hình đám mây giả: nhỏ trả độ chắc thấp để hệ thống lên mô hình lớn."""

    provider = "anthropic"
    cloud = True

    def __init__(self, *, small: str = SMALL, tokens: bool = True) -> None:
        self._small = small
        self._tokens = tokens

    def model_for(self, large: bool) -> str:
        return LARGE if large else self._small

    def extract(self, text: str, *, large: bool = False) -> LlmFields:
        if self._tokens:
            report_usage(*((900, 120) if large else (400, 80)))
        return _fields(0.9 if large else 0.3)


@pytest.fixture
def settings(settings: Settings) -> Settings:
    return settings.model_copy(update={"mode": OperatingMode.ONLINE, "contact_key": SecretStr("test-key")})


@pytest.fixture(autouse=True)
def price_table(monkeypatch: pytest.MonkeyPatch) -> pricing.PriceTable:
    table = parse_price_table(json.dumps(TABLE))
    monkeypatch.setattr(pricing, "_active", table)
    monkeypatch.setattr(pricing, "_configured", True)
    return table


def _calls(span_sink):
    return [dict(s.attributes or {}) for s in span_sink.spans() if s.name == "Gọi mô hình"]


def _root(span_sink) -> dict:
    (root,) = [dict(s.attributes or {}) for s in span_sink.spans() if s.name == "Tiếp nhận tin"]
    return root


def test_root_total_is_sum_of_model_spans(span_sink):
    """AC-F25-06: tổng chi phí ở gốc bằng tổng hai đoạn gọi mô hình (nhỏ rồi lớn)."""
    span_sink.center(client=FakeCloud()).ingest(TEXT, Channel.WEB)
    small, large = _calls(span_sink)
    root = _root(span_sink)
    assert root["cuunan.cost_status"] == "do_duoc"
    assert root["gen_ai.usage.cost"] == pytest.approx(small["gen_ai.usage.cost"] + large["gen_ai.usage.cost"])
    assert root["cuunan.calls_unmeasured"] == 0


@pytest.mark.parametrize(
    ("client", "unmeasured"),
    [
        pytest.param(FakeCloud(tokens=False), 2, id="phan-hoi-thieu-token"),
        pytest.param(FakeCloud(small="claude-chua-co-gia"), 1, id="mo-hinh-thieu-gia"),
    ],
)
def test_root_total_is_chua_du_with_count_of_unmeasured_calls(span_sink, client, unmeasured):
    """AC-F25-07: còn lần gọi chưa đo chi phí thì gốc ghi ``chua_du`` kèm số lần đó, không cộng một phần thành tổng."""
    span_sink.center(client=client).ingest(TEXT, Channel.WEB)
    root = _root(span_sink)
    assert root["cuunan.cost_status"] == "chua_du"
    assert "gen_ai.usage.cost" not in root
    assert root["cuunan.calls_unmeasured"] == unmeasured


def test_root_without_model_call_costs_zero(span_sink):
    """AC-F25-05: tin chỉ qua quy tắc không gọi mô hình, chi phí của tin bằng 0."""
    span_sink.center().ingest(TEXT, Channel.WEB)
    root = _root(span_sink)
    assert root["gen_ai.usage.cost"] == 0.0
    assert root["cuunan.calls_unmeasured"] == 0
    assert "cuunan.cost_status" not in root  # không có lần gọi nào để xếp trạng thái


def test_escalation_two_model_spans_cost_sum(span_sink):
    with counting() as usage:
        span_sink.center(client=FakeCloud()).ingest(TEXT, Channel.WEB)
    small, large = _calls(span_sink)  # thứ tự đóng đoạn: nhỏ rồi lớn
    assert small["gen_ai.request.model"] == SMALL
    assert small["cuunan.escalated"] is False
    assert small["gen_ai.usage.cost"] == pytest.approx((400 * 0.1 + 80 * 0.5) / 1e6)
    assert large["gen_ai.request.model"] == LARGE
    assert large["cuunan.escalated"] is True
    assert large["gen_ai.usage.cost"] == pytest.approx((900 * 4 + 120 * 20) / 1e6)
    for attrs in (small, large):
        assert attrs["cuunan.cost_status"] == "do_duoc"
        assert attrs["cuunan.price_as_of"] == "2026-12-11"
    total = summarize(usage.calls)
    assert total.cost_status == "do_duoc"
    assert total.calls_unmeasured == 0
    assert total.total_cost_usd == pytest.approx(small["gen_ai.usage.cost"] + large["gen_ai.usage.cost"])


@pytest.mark.parametrize(
    ("client", "measured"),
    [
        pytest.param(FakeCloud(tokens=False), False, id="phan-hoi-thieu-token"),
        pytest.param(FakeCloud(small="claude-chua-co-gia"), True, id="mo-hinh-thieu-gia"),
    ],
)
def test_missing_usage_or_price_is_chua_do(span_sink, client, measured):
    with counting() as usage:
        span_sink.center(client=client).ingest(TEXT, Channel.WEB)
    first = _calls(span_sink)[0]
    assert first["cuunan.cost_status"] == "chua_do"
    assert "gen_ai.usage.cost" not in first
    assert "cuunan.price_as_of" not in first
    assert ("gen_ai.usage.input_tokens" in first) is measured  # không ước lượng token từ độ dài văn bản
    total = summarize(usage.calls)
    assert total.cost_status == "chua_du"
    assert total.total_cost_usd is None
    assert total.calls_unmeasured == (0 if measured else 2)


def test_local_model_is_zero_without_price_entry():
    assert price_call(
        None, "ollama", "qwen3:1.7b", local=True, ok=True, input_tokens=None, output_tokens=None
    ) == (
        0.0,
        "mo_hinh_cuc_bo",
        None,
    )


def test_tiered_price_above_flat_limit_is_chua_do(price_table):
    def cost(tokens: int):
        return price_call(
            price_table, "anthropic", SMALL, local=False, ok=True, input_tokens=tokens, output_tokens=10
        )

    assert cost(100_000)[1] == "do_duoc"
    assert cost(100_001) == (None, "chua_do", None)


def _entry(**change: object) -> str:
    table = json.loads(json.dumps(TABLE))
    table["entries"][0].update(change)
    for key in [k for k, v in change.items() if v is None]:
        del table["entries"][0][key]
    return json.dumps(table)


@pytest.mark.parametrize("key", ["input_usd_per_mtok", "output_usd_per_mtok"])
def test_price_table_rejects_nonfinite_rates(key):
    raw = _entry(**{key: 1e308}).replace("1e+308", "1e309")
    with pytest.raises(PriceTableError):
        parse_price_table(raw)


@pytest.mark.parametrize(
    "output_tokens", [10_000_000, 10**400], ids=["infinite-cost", "token-conversion-overflow"]
)
def test_nonfinite_cost_is_unmeasured(output_tokens):
    table = parse_price_table(_entry(output_usd_per_mtok=1e308))
    assert price_call(
        table, "anthropic", SMALL, local=False, ok=True, input_tokens=1, output_tokens=output_tokens
    ) == (
        None,
        "chua_do",
        None,
    )


@pytest.mark.parametrize(
    "raw",
    [
        pytest.param(_entry(as_of=None), id="thieu-ngay"),
        pytest.param(_entry(source=None), id="thieu-nguon"),
        pytest.param(_entry(source="khong phai duong dan"), id="nguon-sai"),
        # Tính lúc nạp tệp: để dư nhiều ngày, vì bộ kiểm thử chạy vắt qua nửa đêm thì "ngày mai" đã thành "hôm nay".
        pytest.param(_entry(as_of=(date.today() + timedelta(days=30)).isoformat()), id="ngay-tuong-lai"),
        pytest.param(_entry(input_usd_per_mtok=-1), id="gia-am"),
        pytest.param(_entry(output_usd_per_mtok="0.5"), id="gia-la-chuoi"),
        pytest.param(_entry(model=LARGE), id="trung-mo-hinh"),
        pytest.param(_entry(note="đoán"), id="truong-la"),
        pytest.param(json.dumps(TABLE | {"currency": "VND"}), id="tien-te-khac"),
    ],
)
def test_price_table_requires_as_of_and_source(raw):
    with pytest.raises(PriceTableError):
        parse_price_table(raw)


def test_repo_price_table_is_valid_and_dated():
    table = load_price_table(REPO_ROOT / "data" / "reference" / "llm_pricing.json")
    assert table.currency == "USD"
    assert table.entries
    for entry in table.entries:
        assert entry.as_of <= date.today()
        assert entry.source.scheme == "https"
    assert Settings(_env_file=None).llm_pricing_path == REPO_ROOT / "data" / "reference" / "llm_pricing.json"  # pyright: ignore[reportCallIssue]
