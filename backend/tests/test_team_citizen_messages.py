"""F15 T021 (khóa hành vi, AC-F15-15): tin "đội đang trên đường" chỉ gửi sau khi đội bấm Nhận, có dòng tin tự động."""

from cuunan.comms.templates import FOOTER
from cuunan.domain.enums import Channel, SenderKind
from cuunan.service import PlanDecision
from tests.test_center_flow import MSG_A


def test_on_the_way_only_after_accept(center, commander, team_lead):
    r = center.ingest(MSG_A, Channel.ZALO, sender_kind=SenderKind.NAN_NHAN)
    plan = center.propose_dispatch()
    center.decide_plan(plan["plan_id"], PlanDecision(approve=[r.incident_id]), commander)
    assert [m for m in center.store.outbox if m.template_id == "DOI_DANG_DEN"] == []

    center.team_update(center.incident(r.incident_id).assigned_team_id, r.incident_id, "nhan", team_lead)
    [msg] = [m for m in center.store.outbox if m.template_id == "DOI_DANG_DEN"]
    assert msg.ticket_code == r.ticket_code
    assert msg.automated is True
    assert msg.body_vi.endswith(FOOTER)
