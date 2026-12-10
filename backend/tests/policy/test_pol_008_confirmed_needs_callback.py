"""POL-008 (F18 T010, AC-F18-05): chỉ gọi lại xác nhận thành công mới được đặt CONFIRMED.

Bất biến I2 có ở máy trạng thái; luật này đưa cùng điều kiện lên cổng chính sách, để lời đề nghị đặt CONFIRMED khi chưa
gọi lại bị chặn với mã luật riêng và có một bản ghi ``POLICY:CHAN``, kể cả khi điểm tin cậy đã cao.
"""

from __future__ import annotations

import pytest

from cuunan.domain.enums import ActorKind, CallbackResult, Channel, IncidentState, Role, SenderKind, Verdict
from cuunan.domain.models import ProposedAction
from cuunan.ledger import DecisionLedger
from cuunan.policy import PolicyEngine
from tests.test_center_flow import RESHARE


def _a(has_callback, kind=ActorKind.HUMAN, role=Role.TRUC_XA, to="CONFIRMED", **extra):
    payload = {"to": to, "has_successful_callback": has_callback, **extra}
    return ProposedAction(
        action="DAT_TRANG_THAI",
        actor_kind=kind,
        actor_id="u",
        actor_role=role,
        incident_id="inc-1",
        payload=payload,
    )


def test_confirmed_without_callback_blocked():
    from cuunan.policy.rules.pol_008_confirmed_needs_callback import RULE_ID, evaluate

    ledger = DecisionLedger()
    decision = PolicyEngine(ledger).check(_a(False, credibility=0.95))  # điểm tin cậy cao vẫn không đủ
    assert decision.verdict == Verdict.CHAN
    assert [v.rule_id for v in decision.verdicts] == [RULE_ID] == ["POL-008"]
    assert [e.action for e in ledger] == ["POLICY:CHAN"]
    assert ledger.last().payload["rules"][0]["rule_id"] == "POL-008"  # type: ignore[union-attr]
    assert evaluate(_a(True)).verdict == Verdict.CHO_PHEP
    assert evaluate(_a(False, kind=ActorKind.SYSTEM, role=None)).verdict == Verdict.CHAN


@pytest.mark.parametrize("claim", [None, "true", 1])
def test_only_a_real_true_counts_as_a_callback(claim):
    from cuunan.policy.rules.pol_008_confirmed_needs_callback import evaluate

    assert evaluate(_a(claim)).verdict == Verdict.CHAN


def test_other_moves_are_not_this_rules_business():
    from cuunan.policy.rules.pol_008_confirmed_needs_callback import evaluate

    assert evaluate(_a(False, to="TRIAGED")) is None
    other = ProposedAction(action="GUI_TIN_DAN", actor_kind=ActorKind.SYSTEM, actor_id="s")
    assert evaluate(other) is None


def test_callback_flow_still_confirms_through_the_gate(center, operator):
    """Luồng thật: bàn trực gọi lại xác nhận → cổng cho phép → UNCONFIRMED sang CONFIRMED, không có POLICY:CHAN."""
    iid = center.ingest(RESHARE, Channel.ZALO, sender_kind=SenderKind.NGUOI_THAN).incident_id
    # Ở luồng thật UNCONFIRMED chỉ thoáng qua (bước xếp mức đưa ngay sang TRIAGED); dựng sự vụ ở UNCONFIRMED như khi nạp
    # lại từ kho, không gán trạng thái (AG5).
    unconfirmed = center.incident(iid).model_copy(update={"state": IncidentState.UNCONFIRMED})
    center.store.incidents[iid] = unconfirmed
    seen = len(center.ledger)
    center.record_callback(iid, CallbackResult.XAC_NHAN, "đã gọi, còn kẹt", operator)
    actions = [e.action for e in list(center.ledger)[seen:]]
    assert "STATE:UNCONFIRMED->CONFIRMED" in actions
    assert "POLICY:CHAN" not in actions
