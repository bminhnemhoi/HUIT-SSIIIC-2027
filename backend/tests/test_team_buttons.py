"""F15 T009 (khóa hành vi, AC-F15-02, AC-F15-08, AC-F15-09): ba nút của đội đi qua hàm chuyển trạng thái trung tâm."""

import pytest

from cuunan.domain.enums import Channel, IncidentState, SenderKind
from cuunan.service import PlanDecision
from tests.test_center_flow import MSG_A

S = IncidentState


def _assigned(center, commander) -> tuple[str, str]:
    r = center.ingest(MSG_A, Channel.ZALO, sender_kind=SenderKind.NAN_NHAN)
    plan = center.propose_dispatch()
    center.decide_plan(plan["plan_id"], PlanDecision(approve=[r.incident_id]), commander)
    inc = center.incident(r.incident_id)
    assert inc.state == S.ASSIGNED
    return r.incident_id, inc.assigned_team_id


def _moves(center, iid) -> list[str]:
    return [e.action for e in center.ledger.for_incident(iid) if e.action.startswith("STATE:")]


@pytest.mark.parametrize("path", ["nhan", "da_an_toan", "khong_tiep_can"])
def test_accept_resolve_block_paths(center, commander, team_lead, path):
    iid, team = _assigned(center, commander)
    before = _moves(center, iid)
    center.team_update(team, iid, "nhan", team_lead)
    assert center.incident(iid).state == S.EN_ROUTE
    assert _moves(center, iid)[len(before) :] == ["STATE:ASSIGNED->EN_ROUTE"]
    if path == "nhan":
        return

    mark = len(_moves(center, iid))
    if path == "da_an_toan":
        center.team_update(team, iid, "da_an_toan", team_lead)
        assert center.incident(iid).state == S.RESOLVED
        assert _moves(center, iid)[mark:] == ["STATE:EN_ROUTE->RESOLVED"]
    else:
        note = "nước chảy xiết, ca nô không vào được hẻm"
        center.team_update(team, iid, "khong_tiep_can", team_lead, note)
        inc = center.incident(iid)
        assert inc.state == S.TRIAGED
        assert inc.assigned_team_id is None
        assert _moves(center, iid)[mark:] == ["STATE:EN_ROUTE->BLOCKED", "STATE:BLOCKED->TRIAGED"]
        reasons = [
            e.payload["reason"] for e in center.ledger.for_incident(iid) if e.action.startswith("STATE:")
        ]
        assert reasons[-2:] == [note, note]
    assert center.store.teams[team].status.value == "san_sang"
    assert center.ledger.verify()
