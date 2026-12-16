"""POL-009 (F18 T021, AC-F18-09; F16 AC-F16-02): không hứa giờ đến khi đội chưa lên đường.

Tin có khe giờ đến (``eta``) khi sự vụ chưa ở ``EN_ROUTE`` bị chặn và không vào hộp thư đi; ở ``EN_ROUTE`` thì được
(giờ đến là ước lượng). Mẫu "đã giao đội" không còn khe giờ đến; câu chữ do F16 chốt.
"""

from __future__ import annotations

import pytest

from cuunan.comms.templates import APPROVED_TEMPLATES, FOOTER
from cuunan.domain.enums import ActorKind, Channel, SenderKind, Verdict
from cuunan.domain.models import ProposedAction
from cuunan.ledger import DecisionLedger
from cuunan.policy import PolicyEngine
from cuunan.service import PlanDecision
from tests.test_center_flow import MSG_A

DA_GIAO_DOI_F16 = (
    "Mã {ticket}: đã phân công đội cứu hộ. Hệ thống sẽ nhắn khi đội lên đường. Ở nơi cao, giữ pin điện thoại."
)


def _send(state: str, slots: list[str], template_id: str = "DOI_DANG_DEN") -> ProposedAction:
    return ProposedAction(
        action="GUI_TIN_DAN",
        actor_kind=ActorKind.SYSTEM,
        actor_id="truyen-thong",
        incident_id="inc-1",
        payload={
            "template_id": template_id,
            "body_vi": f"x {FOOTER}",
            "slots": slots,
            "incident_state": state,
        },
    )


def test_eta_before_en_route_blocked():
    from cuunan.policy.rules.pol_009_no_eta_before_en_route import RULE_ID, evaluate

    for state in ("TRIAGED", "PROPOSED", "ASSIGNED"):
        verdict = evaluate(_send(state, ["ticket", "eta"]))
        assert verdict is not None
        assert (verdict.rule_id, verdict.verdict) == (RULE_ID, Verdict.CHAN) == ("POL-009", Verdict.CHAN)
    assert evaluate(_send("EN_ROUTE", ["ticket", "eta"])).verdict == Verdict.CHO_PHEP  # type: ignore[union-attr]
    assert evaluate(_send("ASSIGNED", ["ticket"])) is None  # không có giờ đến: luật không áp dụng
    ledger = DecisionLedger()
    assert PolicyEngine(ledger).check(_send("ASSIGNED", ["ticket", "eta"])).verdict == Verdict.CHAN
    assert [e.action for e in ledger] == ["POLICY:CHAN"]


@pytest.mark.parametrize("payload", [{"slots": ["eta"]}, {"slots": ["eta"], "incident_state": None}])
def test_unknown_state_counts_as_not_yet_on_the_way(payload):
    from cuunan.policy.rules.pol_009_no_eta_before_en_route import evaluate

    action = ProposedAction(action="GUI_TIN_DAN", actor_kind=ActorKind.SYSTEM, actor_id="s", payload=payload)
    assert evaluate(action).verdict == Verdict.CHAN  # type: ignore[union-attr]


def test_assigned_template_has_no_eta_and_uses_the_f16_wording():
    assert APPROVED_TEMPLATES["DA_GIAO_DOI"] == DA_GIAO_DOI_F16


def test_no_eta_promise_before_en_route(center, commander, team_lead):
    """Luồng đầu cuối: tin "đã giao đội" lúc ASSIGNED không có số phút; đội bấm "Nhận" thì có tin "đội đang tới"."""
    a = center.ingest(MSG_A, Channel.ZALO, sender_kind=SenderKind.NAN_NHAN)
    plan = center.propose_dispatch()
    center.decide_plan(plan["plan_id"], PlanDecision(approve=[a.incident_id]), commander)
    assigned = [m for m in center.store.outbox if m.template_id == "DA_GIAO_DOI"]
    assert len(assigned) == 1
    assert "phút" not in assigned[0].body_vi
    team_id = center.incident(a.incident_id).assigned_team_id
    center.team_update(team_id, a.incident_id, "nhan", team_lead)
    assert [m.template_id for m in center.store.outbox][-1] == "DOI_DANG_DEN"
    assert not [
        e for e in center.ledger if e.action == "POLICY:CHAN" and e.payload.get("requested") == "GUI_TIN_DAN"
    ]
