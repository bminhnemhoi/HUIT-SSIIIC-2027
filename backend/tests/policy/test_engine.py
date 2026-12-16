from datetime import UTC, datetime

import pytest

from cuunan.domain.enums import ActorKind, Verdict
from cuunan.domain.models import PolicyVerdict, ProposedAction
from cuunan.ledger import DecisionLedger
from cuunan.policy import PolicyEngine, PolicyViolationError


def _action():
    return ProposedAction(action="XUAT_BAO_CAO", actor_kind=ActorKind.SYSTEM, actor_id="s")


def test_block_beats_ask_beats_allow():
    rules = (
        lambda a: PolicyVerdict(rule_id="POL-901", verdict=Verdict.CHO_PHEP, reason_vi="ok"),
        lambda a: PolicyVerdict(rule_id="POL-902", verdict=Verdict.HOI_NGUOI, reason_vi="hỏi"),
        lambda a: PolicyVerdict(rule_id="POL-903", verdict=Verdict.CHAN, reason_vi="chặn"),
    )
    d = PolicyEngine(rules=rules).check(_action())
    assert d.verdict == Verdict.CHAN
    assert d.reasons_vi == ["POL-903: chặn"]


def test_no_applicable_rule_means_allow():
    assert PolicyEngine(rules=(lambda a: None,)).check(_action()).allowed


def test_non_allow_verdicts_are_logged_and_enforce_raises():
    ledger = DecisionLedger()
    engine = PolicyEngine(
        ledger, rules=(lambda a: PolicyVerdict(rule_id="POL-909", verdict=Verdict.CHAN, reason_vi="n"),)
    )
    with pytest.raises(PolicyViolationError):
        engine.enforce(_action())
    assert [e.action for e in ledger] == ["POLICY:CHAN"]
    assert ledger.verify()


def test_logged_verdicts_use_the_engine_clock():
    """Nhật ký dùng giờ của hệ thống (giờ kịch bản khi phát lại), không lẫn giờ máy giữa các dòng khác."""
    ledger = DecisionLedger()
    scenario_time = datetime(2025, 11, 19, 14, 0, tzinfo=UTC)
    engine = PolicyEngine(
        ledger,
        rules=(lambda a: PolicyVerdict(rule_id="POL-909", verdict=Verdict.HOI_NGUOI, reason_vi="hỏi"),),
        clock=lambda: scenario_time,
    )
    engine.check(_action())
    assert [e.at for e in ledger] == [scenario_time]


def test_hard_rules_still_hold_with_full_registry():
    """Bảo vệ hai luật cứng khi thêm luật mới: chỉ người hạ P1; không gửi PII ra ngoài."""
    engine = PolicyEngine()
    downgrade = ProposedAction(
        action="DOI_MUC_UU_TIEN",
        actor_kind=ActorKind.MODEL,
        actor_id="m",
        incident_id="inc-1",
        payload={"from": "P1", "to": "P3", "reason": "x"},
    )
    pii = ProposedAction(
        action="GOI_LLM_DAM_MAY", actor_kind=ActorKind.SYSTEM, actor_id="s", payload={"text": "0900000123"}
    )
    assert engine.check(downgrade).verdict == Verdict.CHAN
    assert engine.check(pii).verdict == Verdict.CHAN
