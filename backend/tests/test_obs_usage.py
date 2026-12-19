"""F25 T023, T024: bảng ``llm_usage`` trong kết quả ``cuunan-replay --json`` (AC-F25-17).

Truy vết tắt trong mọi ca ở đây: bảng được đếm trong tiến trình, không đọc lại từ dịch vụ truy vết.
Hình dạng bảng kiểm theo specs/025-observability/contracts/replay-llm-usage.schema.json (khóa bắt buộc, khóa cho phép,
giá trị liệt kê); repo chưa có thư viện jsonschema nên các tập khóa chép từ hợp đồng vào đây.
"""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path

import httpx
import pytest

from cuunan.config import REPO_ROOT, LlmProvider, OperatingMode, Settings
from cuunan.domain.enums import Hazard, WaterTrend
from cuunan.extraction.llm import LlmFields
from cuunan.obs.usage import LlmUsage, UsageCounter, summarize
from cuunan.replay import cli

S1 = "S1-dong-dak-lak-2025-11"
LIMIT = 6

TOP_REQUIRED = {
    "price_table_version",
    "messages",
    "messages_cached",
    "messages_rules_only",
    "models",
    "cost_status",
}
TOP_ALLOWED = TOP_REQUIRED | {"total_cost_usd"}
ROW_REQUIRED = {
    "provider",
    "model",
    "calls",
    "calls_unmeasured",
    "calls_failed",
    "input_tokens",
    "output_tokens",
    "cost_status",
}
ROW_ALLOWED = ROW_REQUIRED | {"calls_escalated", "cost_usd", "price_as_of", "wall_seconds"}
RUN_STATUS = {"do_duoc", "mo_hinh_cuc_bo", "chua_du", "khong_goi_mo_hinh"}
ROW_STATUS = {"do_duoc", "mo_hinh_cuc_bo", "chua_do", "chua_du"}


def _assert_contract(table: dict) -> None:
    assert TOP_REQUIRED <= table.keys() <= TOP_ALLOWED
    assert table["cost_status"] in RUN_STATUS
    assert table["price_table_version"] is None or isinstance(table["price_table_version"], str)
    for key in ("messages", "messages_cached", "messages_rules_only"):
        assert isinstance(table[key], int)
        assert table[key] >= 0
    total = table.get("total_cost_usd")
    assert total is None or (isinstance(total, int | float) and total >= 0)
    for row in table["models"]:
        assert ROW_REQUIRED <= row.keys() <= ROW_ALLOWED
        assert row["cost_status"] in ROW_STATUS
        for key in (
            "calls",
            "calls_escalated",
            "calls_unmeasured",
            "calls_failed",
            "input_tokens",
            "output_tokens",
        ):
            if key in row:
                assert type(row[key]) is int
                assert row[key] >= 0
        assert row["cost_usd"] is None or row["cost_usd"] >= 0
        assert row["price_as_of"] is None or date.fromisoformat(row["price_as_of"])
        assert row["wall_seconds"] >= 0


def _fake_ollama(monkeypatch: pytest.MonkeyPatch) -> list[int]:
    calls: list[int] = []
    fields = LlmFields(
        reporter_is_victim=True,
        people_count=2,
        vulnerable=[],
        hazards=[Hazard.NUOC_DANG],
        water_trend=WaterTrend.DANG_LEN,
        says_already_safe=False,
        address_text="thon 3 xa Hoa Thinh",
        confidence=0.8,
    )

    def post(url, json, timeout):
        if url.endswith(
            "/api/show"
        ):  # F07 T029: Ollama xác nhận mô hình chạy trên máy này (không phải lời gọi mô hình)
            return httpx.Response(200, json={"details": {}}, request=httpx.Request("POST", url))
        calls.append(1)
        body = {"message": {"content": fields.model_dump_json()}, "prompt_eval_count": 412, "eval_count": 96}
        return httpx.Response(200, json=body, request=httpx.Request("POST", url))

    monkeypatch.setattr(httpx, "post", post)
    return calls


def _replay_json(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], state_dir: Path, provider: str
) -> dict:
    settings = Settings(
        _env_file=None,  # pyright: ignore[reportCallIssue]
        data_dir=REPO_ROOT / "data",
        state_dir=state_dir,
        persist_ledger=False,
        llm_cache_path=state_dir / "llm-cache.json",
        llm_provider=LlmProvider(provider),
        ollama_url="http://127.0.0.1:11434",
        mode=OperatingMode.OFFLINE,
        trace_enabled=False,
    )
    monkeypatch.setattr(cli, "get_settings", lambda: settings)
    capsys.readouterr()
    assert cli.main(["--scenario", S1, "--provider", provider, "--limit", str(LIMIT), "--json"]) == 0
    return json.loads(capsys.readouterr().out)


def test_replay_json_has_llm_usage_table(monkeypatch, capsys, tmp_path):
    calls = _fake_ollama(monkeypatch)
    report = _replay_json(monkeypatch, capsys, tmp_path, "ollama")
    table = report["llm_usage"]
    _assert_contract(table)
    assert table["price_table_version"] == "pricing-2026.12.11"
    assert table["messages"] == LIMIT
    assert table["messages_rules_only"] == 0
    (row,) = table["models"]
    assert (row["provider"], row["model"]) == ("ollama", "qwen3:1.7b")
    assert row["calls"] == len(calls) == LIMIT - table["messages_cached"]
    assert row["calls_unmeasured"] == row["calls_failed"] == 0
    assert (row["input_tokens"], row["output_tokens"]) == (412 * row["calls"], 96 * row["calls"])
    assert (row["cost_status"], row["cost_usd"], row["price_as_of"]) == ("mo_hinh_cuc_bo", 0.0, None)
    assert (table["cost_status"], table["total_cost_usd"]) == ("mo_hinh_cuc_bo", 0.0)

    # Lượt thứ hai cùng bộ đệm: mọi tin lấy từ bộ đệm, không gọi mô hình.
    again = _replay_json(monkeypatch, capsys, tmp_path, "ollama")["llm_usage"]
    _assert_contract(again)
    assert again["messages_cached"] == again["messages"] == LIMIT
    assert again["models"] == []
    assert again["cost_status"] == "khong_goi_mo_hinh"


def test_replay_without_model_counts_rules_only(monkeypatch, capsys, tmp_path):
    table = _replay_json(monkeypatch, capsys, tmp_path, "none")["llm_usage"]
    _assert_contract(table)
    assert table["messages"] == table["messages_rules_only"] == LIMIT
    assert table["models"] == []
    assert (table["cost_status"], table["total_cost_usd"]) == ("khong_goi_mo_hinh", 0.0)


def _call(model: str, **kw: object) -> LlmUsage:
    usage = LlmUsage(provider="anthropic", model=model, escalated=False, local=False)
    for key, value in kw.items():
        setattr(usage, key, value)
    return usage


def test_partly_unmeasured_cloud_rows_have_no_total():
    counter = UsageCounter()
    counter.record_call(
        _call(
            "a",
            input_tokens=10,
            output_tokens=2,
            cost_usd=0.5,
            cost_status="do_duoc",
            price_as_of=date(2026, 12, 11),
        )
    )
    counter.record_call(_call("a"))  # phản hồi không có số token
    counter.record_call(_call("b", ok=False))
    table = counter.table("pricing-test")
    _assert_contract(table)
    rows = {row["model"]: row for row in table["models"]}
    assert rows["a"]["cost_status"] == "chua_du"
    assert rows["a"]["cost_usd"] is None
    assert rows["a"]["calls_unmeasured"] == 1
    assert rows["a"]["input_tokens"] == 10  # tổng của các lần gọi đã đo, không ước lượng phần thiếu
    assert rows["a"]["price_as_of"] == "2026-12-11"
    assert rows["b"]["cost_status"] == "chua_do"
    assert rows["b"]["calls_failed"] == 1
    assert (table["cost_status"], table["total_cost_usd"]) == ("chua_du", None)
    assert summarize([]).cost_status == "khong_goi_mo_hinh"


def test_llm_usage_validator_rejects_inconsistent_cost():
    with pytest.raises(ValueError):
        _call("a", cost_status="do_duoc", cost_usd=0.1).validate()  # thiếu ngày bảng giá
    with pytest.raises(ValueError):
        _call("a", cost_status="chua_do", cost_usd=0.1).validate()
    with pytest.raises(ValueError):
        _call("a", input_tokens=-1).validate()
