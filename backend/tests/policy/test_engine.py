from datetime import UTC, datetime

import pytest

from cuunan.domain.enums import ActorKind, Verdict
from cuunan.domain.models import PolicyVerdict, ProposedAction
from cuunan.ledger import DecisionLedger
from cuunan.policy import PolicyEngine, PolicyViolationError


def _action():
    return ProposedAction(
        action="XUAT_BAO_CAO", actor_kind=ActorKind.SYSTEM, actor_id="s", payload={"audience": "noi_bo"}
    )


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


def test_dispatch_without_approver_blocked_and_logged_once():
    """F18 T007 (AC-F18-01) với bộ luật thật: giao nhiệm vụ thiếu approver_id → CHAN mã POL-004, đúng một bản ghi."""
    from cuunan.domain.enums import Role
    from cuunan.ledger import DecisionLedger
    from cuunan.policy.engine import POLICY_VERSION

    ledger = DecisionLedger()
    action = ProposedAction(
        action="GIAO_NHIEM_VU",
        actor_kind=ActorKind.HUMAN,
        actor_id="chi-huy-a",
        actor_role=Role.CHI_HUY,
        incident_id="inc-1",
        payload={"plan_status": "DA_DUYET"},
    )
    decision = PolicyEngine(ledger).check(action)
    assert decision.verdict == Verdict.CHAN
    assert [v.rule_id for v in decision.verdicts if v.verdict == Verdict.CHAN] == ["POL-004"]
    assert [e.action for e in ledger] == ["POLICY:CHAN"]
    assert ledger.last().payload["policy_version"] == POLICY_VERSION  # type: ignore[union-attr]
    assert ledger.verify()


def test_crashing_rule_is_a_block():
    """F18 T027 (AC-F18-11): luật ném lỗi thì cổng trả CHAN kèm mã của luật đó và một bản ghi, không cho qua."""
    from cuunan.domain.enums import Role
    from cuunan.policy import engine as eng
    from cuunan.policy.rules import pol_006_report_release

    def broken(action: ProposedAction) -> PolicyVerdict | None:
        raise KeyError("payload hỏng")

    broken.__module__ = pol_006_report_release.__name__  # mang mã POL-006 như một luật thật
    ledger = DecisionLedger()
    action = ProposedAction(
        action="XUAT_BAO_CAO",
        actor_kind=ActorKind.HUMAN,
        actor_id="chi-huy-a",
        actor_role=Role.CHI_HUY,
        payload={"audience": "noi_bo"},
    )
    decision = PolicyEngine(ledger, rules=(*eng.RULES, broken)).check(action)
    assert decision.verdict == Verdict.CHAN
    assert [v.rule_id for v in decision.verdicts if v.verdict == Verdict.CHAN] == ["POL-006"]
    assert [e.action for e in ledger] == ["POLICY:CHAN"]
    with pytest.raises(PolicyViolationError, match="POL-006"):
        PolicyEngine(rules=(broken,)).enforce(action)
