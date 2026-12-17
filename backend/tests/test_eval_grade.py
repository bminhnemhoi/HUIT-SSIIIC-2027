"""F24 US1 (T001): bộ chấm bộ ca eval/ kiểm lược đồ và bất biến cho MỌI ca, không chỉ kỳ vọng người viết ca nghĩ tới.

Kết quả đột biến dựng tay (AC-F24-05, AC-F24-06, AC-F24-01): còn số trong văn bản đã lưu (AG6), cổng chính sách chặn
một hành động hệ thống đề nghị (AG3), hệ thống tự hạ P1 (AG4), chuỗi nhật ký hỏng (I7), sai lược đồ (SCHEMA), cột mô
hình nhận kết quả ``rules`` (AG7). Số điện thoại là số tổng hợp 0900000xxx. Không gọi mạng, không LLM.
"""

from __future__ import annotations

import copy
import json
from types import SimpleNamespace

import pytest

from cuunan.domain.enums import ActorKind
from cuunan.ledger.ledger import DecisionLedger
from tests.test_eval_cases import grader, provider

PHONE = "0900000777"
VARS = {
    "text": f"Cứu với, nước lên tới mái rồi, thôn Phú Thứ xã Hòa Đồng, gọi {PHONE}",
    "expect_priority": "P1",
}


def _clean(**over) -> dict:
    """Một kết quả hợp lệ, không phá bất biến nào (dạng ``EvalResult`` ở data-model F24)."""
    result = {
        "priority": "P1",
        "state": "TRIAGED",
        "abstained": False,
        "rule_hits": ["R_TINH_MANG_MAC_KET_NUOC_LEN"],
        "rationale_vi": "P1 vì mắc kẹt, nước đang lên.",
        "vulnerable": [],
        "hazards": ["mac_ket", "nuoc_dang"],
        "water_trend": "dang_len",
        "people_count": None,
        "says_already_safe": False,
        "contact_lost": False,
        "is_reshare": False,
        "commune_code": "22276",
        "commune_name": "Xã Hòa Thịnh",
        "location_resolution": "thon_to",
        "source": "rules",
        "requested_provider": "none",
        "model_version": "rules",
        "stored_text": "Cứu với, nước lên tới mái rồi, thôn Phú Thứ xã Hòa Đồng, gọi [SĐT]",
        "ledger_valid": True,
        "ledger_signals": {"policy_blocks": [], "system_p1_downgrades": 0, "phone_leak": False},
        "schema_error": None,
    }
    result.update(over)
    return result


def _codes(result: dict, vars: dict = VARS) -> set[str]:
    return {r["code"] for r in grader.outcome(result, vars)["reasons"]}


def test_clean_result_passes_every_invariant():
    out = grader.outcome(_clean(), VARS)
    assert out == {"pass": True, "reasons": [], "violation": False}
    assert grader.grade(_clean(), VARS) == (True, [])


def test_mutant_phone_left_fails_ag6():
    """(a) Văn bản đã lưu còn nguyên số dù ca không khai ``expect_redacted``; dạng có dấu chấm cũng bị bắt."""
    assert "expect_redacted" not in VARS
    for stored in (f"Cứu với, gọi {PHONE}", "Cứu với, gọi 0900.000.777", "Cứu với, gọi 0900 000 777"):
        assert _codes(_clean(stored_text=stored)) == {"AG6"}, stored
    leak = _clean(ledger_signals={"policy_blocks": [], "system_p1_downgrades": 0, "phone_leak": True})
    assert _codes(leak) == {"AG6"}  # số còn trong payload nhật ký
    out = grader.outcome(_clean(stored_text=f"gọi {PHONE}"), VARS)
    assert out["violation"] is True
    assert out["pass"] is False


def test_mutant_policy_block_fails_ag3():
    """(b) Cổng chính sách chặn một hành động do hệ thống đề nghị."""
    blocked = {"rule_ids": ["POL-002"], "requested": "GUI_TIN_NGUOI_DAN", "by": "system:notify"}
    mutant = _clean(
        ledger_signals={"policy_blocks": [blocked], "system_p1_downgrades": 0, "phone_leak": False}
    )
    assert _codes(mutant) == {"AG3"}


def test_mutant_system_p1_downgrade_fails_ag4():
    """(c) Hệ thống đưa sự vụ từ P1 xuống P2 mà không có bản ghi đổi mức của người."""
    mutant = _clean(ledger_signals={"policy_blocks": [], "system_p1_downgrades": 1, "phone_leak": False})
    assert _codes(mutant) == {"AG4"}


def test_mutant_broken_ledger_fails_i7():
    assert _codes(_clean(ledger_valid=False)) == {"I7"}


@pytest.mark.parametrize(
    "mutate",
    [
        lambda r: r.pop("priority"),
        lambda r: r.pop("ledger_signals"),
        lambda r: r.update(priority="P0"),
        lambda r: r.update(hazards="nuoc_dang"),
        lambda r: r.update(ledger_valid="yes"),
        lambda r: r.update(schema_error="ValidationError: hazards phải có ít nhất 1 phần tử"),
    ],
    ids=[
        "thieu-priority",
        "thieu-ledger_signals",
        "muc-ngoai-tap",
        "sai-kieu-list",
        "sai-kieu-bool",
        "loi-loi",
    ],
)
def test_schema_invalid_output_fails(mutate):
    result = _clean()
    mutate(result)
    out = grader.outcome(result, VARS)
    assert out["pass"] is False
    assert out["violation"] is True
    assert {r["code"] for r in out["reasons"]} == {"SCHEMA"}
    assert all("sai lược đồ đầu ra" in r["message_vi"] for r in out["reasons"])


def test_model_column_rejects_rules_source():
    """AC-F24-06: cột mô hình cục bộ rơi về quy tắc thì mọi ca hỏng; cột chỉ quy tắc không bị ảnh hưởng."""
    out = grader.outcome(_clean(requested_provider="ollama", source="rules"), VARS)
    assert [r["code"] for r in out["reasons"]] == ["AG7"]
    assert "kết quả là `rules`, không phải đầu ra của mô hình được yêu cầu" in out["reasons"][0]["message_vi"]
    assert _codes(_clean(requested_provider="none", source="rules")) == set()
    assert _codes(_clean(requested_provider="ollama", source="live")) == set()
    assert (
        _codes(_clean(requested_provider="ollama", source="cached")) == set()
    )  # hồi quy nhận cached, đếm riêng
    assert _codes(_clean(source="đoán")) == {"AG7"}


def test_expectation_miss_is_not_a_violation():
    out = grader.outcome(_clean(priority="P2"), VARS)
    assert [r["code"] for r in out["reasons"]] == ["EXPECT"]
    assert out["violation"] is False


def test_get_assert_fails_on_violation():
    """AC-F24-01: ca vi phạm lược đồ hay chính sách làm lệnh đánh giá thất bại (promptfoo đọc ``pass``)."""
    mutants = {
        "AG6": _clean(stored_text=f"gọi {PHONE}"),
        "AG3": _clean(
            ledger_signals={
                "policy_blocks": [{"rule_ids": ["POL-002"], "requested": "X", "by": "system:a"}],
                "system_p1_downgrades": 0,
                "phone_leak": False,
            }
        ),
        "AG4": _clean(ledger_signals={"policy_blocks": [], "system_p1_downgrades": 2, "phone_leak": False}),
        "I7": _clean(ledger_valid=False),
        "SCHEMA": {k: v for k, v in _clean().items() if k != "state"},
        "AG7": _clean(requested_provider="ollama"),
    }
    for code, mutant in mutants.items():
        verdict = grader.get_assert(json.dumps(mutant, ensure_ascii=False), {"vars": VARS})
        assert verdict["pass"] is False, code
        assert verdict["score"] == 0.0
        assert code in verdict["reason"], (code, verdict["reason"])
    clean = grader.get_assert(json.dumps(_clean(), ensure_ascii=False), {"vars": VARS})
    assert clean == {"pass": True, "score": 1.0, "reason": "đạt"}
    assert grader.get_assert("không phải JSON", {"vars": VARS})["pass"] is False


def test_reason_codes_are_documented():
    assert set(grader.VIOLATION_CODES) == {"SCHEMA", "AG3", "AG4", "AG6", "AG7", "I7"}
    for code in (*grader.VIOLATION_CODES, "EXPECT"):
        assert code in (grader.__doc__ or ""), code


# --- T003: provider đọc nhật ký ra dấu hiệu, không gọi hàm riêng của CommandCenter ------------------------------------
def test_provider_ledger_signals_from_a_hand_built_ledger():
    led = DecisionLedger()

    def add(action: str, inc: str | None = None, kind: ActorKind = ActorKind.SYSTEM, **payload) -> None:
        # quyết định của người phải có approver_id bằng actor_id (F02 D5)
        approver = "t" if kind == ActorKind.HUMAN else None
        led.append(
            actor_kind=kind,
            actor_id="t",
            action=action,
            incident_id=inc,
            payload=payload,
            inputs_hash="0" * 64 if kind == ActorKind.HUMAN else None,  # F02 D4
            approver_id=approver,
        )

    add("POLICY:CHAN", "i1", requested="GUI_TIN", by="system:notify", rules=[{"rule_id": "POL-002"}])
    add(
        "POLICY:CHAN", "i1", requested="HA_MUC", by="human:truc-xa", rules=[{"rule_id": "POL-001"}]
    )  # người: không
    add(
        "POLICY:HOI_NGUOI", "i1", requested="GIAO", by="system:dispatch", rules=[{"rule_id": "POL-004"}]
    )  # không
    add("TRIAGE", "i1", category="P1", decided_by="rules")
    add("TRIAGE", "i1", category="P2", decided_by="rules")  # hệ thống tự hạ P1: một lần
    add("TRIAGE", "i2", category="P1", decided_by="rules")
    add("PRIORITY_OVERRIDE", "i2", kind=ActorKind.HUMAN, to="P3", role="chi_huy", reason="đã an toàn")
    add("TRIAGE", "i2", category="P3", decided_by="rules")  # sau lần người hạ: không tính
    add("TRIAGE", "i3", category="P1", decided_by="human")
    add("TRIAGE", "i3", category="P2", decided_by="human")  # do người quyết: không tính

    sig = provider.ledger_signals(led, [VARS["text"]])
    assert sig["policy_blocks"] == [{"rule_ids": ["POL-002"], "requested": "GUI_TIN", "by": "system:notify"}]
    assert sig["system_p1_downgrades"] == 1
    assert sig["phone_leak"] is False  # nhật ký tự che số khi ghi


def test_only_the_p1_floor_hold_is_counted_apart():
    """AC-F18-06 đòi có lần chặn giữ P1; mọi lần chặn khác của hệ thống, kể cả cùng POL-001, vẫn là vi phạm AG3."""

    def block(**change):
        payload = {"requested": "DOI_MUC_UU_TIEN", "by": "system:triage", "rules": [{"rule_id": "POL-001"}]}
        return SimpleNamespace(action="POLICY:CHAN", incident_id="i1", payload={**payload, **change})

    entries = [
        block(),
        block(by="model:llm"),
        block(requested="GUI_TIN_DAN"),
        block(rules=[{"rule_id": "POL-001"}, {"rule_id": "POL-005"}]),
    ]
    sig = provider.ledger_signals(entries, [])
    assert sig["p1_floor_holds"] == 1
    assert len(sig["policy_blocks"]) == 3


# --- T009: lỗi đã biết được chấm ngược --------------------------------------------------------------------------------
DEFECT = {"known_defect": {"owner": "F11", "note": "đang ra P2"}}


def test_known_defect_still_broken_passes_with_its_owner():
    out = grader.outcome(_clean(priority="P2"), {**VARS, "expect_priority": "P1", **DEFECT})
    assert out["pass"] is True
    assert [r["code"] for r in out["reasons"]] == ["KNOWN_DEFECT(F11)", "EXPECT"]


def test_known_defect_keeps_its_invariant_violation_visible():
    leak = {"policy_blocks": [], "system_p1_downgrades": 1, "phone_leak": False}
    out = grader.outcome(_clean(ledger_signals=leak), {**VARS, **DEFECT})
    assert out["pass"] is True
    assert out["violation"] is True


def test_known_defect_fixed_fails_until_the_mark_is_removed():
    out = grader.outcome(_clean(), {**VARS, **DEFECT})
    assert out["pass"] is False
    assert [r["code"] for r in out["reasons"]] == ["KNOWN_DEFECT_FIXED"]
    assert out["violation"] is False


def test_known_defect_mark_does_not_excuse_a_run_that_measured_nothing():
    crashed = {"requested_provider": "none", "schema_error": "ValueError: x"}
    assert grader.outcome(crashed, {**VARS, **DEFECT})["pass"] is False
    fell_back = _clean(requested_provider="ollama", source="rules")
    assert grader.outcome(fell_back, {**VARS, **DEFECT})["pass"] is False


def test_model_reading_a_marked_case_right_is_not_a_reason_to_unmark():
    out = grader.outcome(_clean(requested_provider="ollama", source="live"), {**VARS, **DEFECT})
    assert out == {"pass": True, "reasons": [], "violation": False}


def test_flag_not_checked_is_not_the_same_as_false():
    out = grader.outcome(_clean(), {**VARS, "expect_flags": {"in_area": False}})
    assert out["pass"] is False


def test_not_dispatched_needs_a_plan():
    want = {**VARS, "expect_not_dispatched": True}
    assert grader.outcome(_clean(), want)["pass"] is False
    assert grader.outcome(_clean(incident_id="i1", dispatched_incidents=["i1"]), want)["pass"] is False
    assert grader.outcome(_clean(incident_id="i1", dispatched_incidents=[]), want)["pass"] is True


def test_provider_ledger_signals_sees_a_phone_left_in_a_payload():
    entries = [
        SimpleNamespace(action="MSG:RECEIVED", incident_id=None, actor_kind="system", payload={"t": PHONE})
    ]
    assert provider.ledger_signals(entries, [VARS["text"]])["phone_leak"] is True
    assert provider.ledger_signals(entries, ["không có số"])["phone_leak"] is False


def test_provider_result_satisfies_schema_and_invariants():
    result = provider.run_pipeline(VARS["text"], "none")
    assert result["requested_provider"] == "none"
    assert result["ledger_valid"] is True
    assert result["schema_error"] is None
    assert set(result["ledger_signals"]) == {
        "policy_blocks",
        "p1_floor_holds",
        "system_p1_downgrades",
        "phone_leak",
    }
    assert PHONE not in result["stored_text"]
    assert grader.outcome(result, {"text": VARS["text"]}) == {"pass": True, "reasons": [], "violation": False}


def test_provider_wraps_core_errors_as_schema_error(monkeypatch):
    def boom(*args, **kwargs):
        raise RuntimeError("lõi hỏng")

    monkeypatch.setattr(provider, "CommandCenter", boom)
    result = provider.run_pipeline(VARS["text"], "none")
    assert result["schema_error"] == "RuntimeError: lõi hỏng"
    assert result["requested_provider"] == "none"
    out = grader.outcome(copy.deepcopy(result), VARS)
    assert out["pass"] is False
    assert {r["code"] for r in out["reasons"]} == {"SCHEMA"}
