"""F14 T016: khóa hành vi của bước duyệt phương án điều động (AC-F14-02, AC-F14-11, AC-F14-12).

Ba hành vi đã có trên nhánh tích hợp; các kiểm thử này giữ cho chúng không bị phá về sau:

- duyệt bởi người không có vai chỉ huy bị chặn mà không để lại tác dụng phụ nào (I1, POL-004);
- gửi lại cùng quyết định (bấm hai lần, mạng chập chờn) bị từ chối, không sự vụ nào được giao hai lần;
- bản ghi đề xuất mang nguồn thời gian di chuyển: ước lượng đường chim bay nhân hệ số 1,4, chưa tính đường ngập.
"""

from __future__ import annotations

from collections import Counter

import pytest

from cuunan.dispatch.solver import MATRIX_NOTE
from cuunan.domain.enums import Channel, IncidentState, Priority, SenderKind, TeamStatus
from cuunan.policy import PolicyViolationError
from cuunan.service import PlanDecision
from tests.test_center_flow import MSG_A

S = IncidentState


def _proposed(center, commander):
    r = center.ingest(MSG_A, Channel.ZALO, sender_kind=SenderKind.NAN_NHAN)
    assert center.incident(r.incident_id).triage.category == Priority.P1
    plan = center.propose_dispatch(commander)
    assert plan["status"] == "DE_XUAT"
    assert center.incident(r.incident_id).state == S.PROPOSED
    return r.incident_id, plan


def _assigned_entries(center, incident_id):
    return [e for e in center.ledger.for_incident(incident_id) if e.action == "STATE:PROPOSED->ASSIGNED"]


def _sent(center, template_id):
    return [m for m in center.store.outbox if m.template_id == template_id]


def test_blocked_approval_has_no_side_effect(center, commander, operator):
    """AC-F14-02: phương án không có người duyệt vai chỉ huy thì không sự vụ nào sang ASSIGNED, không thẻ nào gửi."""
    iid, plan = _proposed(center, commander)
    team_id = plan["assignments"][0]["team_id"]
    outbox_before = len(center.store.outbox)

    with pytest.raises(PolicyViolationError):
        center.decide_plan(plan["plan_id"], PlanDecision(approve=[iid]), operator)

    assert center.incident(iid).state == S.PROPOSED
    assert center.incident(iid).assigned_team_id is None
    assert center.store.teams[team_id].status == TeamStatus.SAN_SANG
    assert len(center.store.outbox) == outbox_before
    assert _sent(center, "DA_GIAO_DOI") == []
    assert _assigned_entries(center, iid) == []
    assert center.store.plans[plan["plan_id"]].status == "DE_XUAT"  # vẫn chờ người có thẩm quyền
    assert center.ledger.verify()


def test_plan_decided_twice_assigns_once(center, commander):
    """AC-F14-11: lần gửi thứ hai bị từ chối với "kế hoạch không còn chờ duyệt"; giao một lần, báo người dân một lần."""
    iid, plan = _proposed(center, commander)
    decided = center.decide_plan(plan["plan_id"], PlanDecision(approve=[iid]), commander)
    assert decided["status"] == "DA_DUYET"

    with pytest.raises(ValueError, match="kế hoạch không còn chờ duyệt"):
        center.decide_plan(plan["plan_id"], PlanDecision(approve=[iid]), commander)

    assert center.incident(iid).state == S.ASSIGNED
    assert len(_assigned_entries(center, iid)) == 1
    per_ticket = Counter(m.ticket_code for m in _sent(center, "DA_GIAO_DOI"))
    assert per_ticket
    assert set(per_ticket.values()) == {1}
    assert center.ledger.verify()


def test_plan_records_estimated_travel_time_source(center, commander):
    """AC-F14-12: bản ghi PLAN:DE_XUAT mang nguồn thời gian di chuyển, và nguồn đó nói rõ là ước lượng."""
    iid, plan = _proposed(center, commander)
    # bản ghi đề xuất thuộc cả phương án, không gắn một sự vụ: tìm theo plan_id
    proposed = [
        e for e in center.ledger if e.action == "PLAN:DE_XUAT" and e.payload["plan_id"] == plan["plan_id"]
    ]
    assert len(proposed) == 1
    assert iid in {a["incident_id"] for a in proposed[0].payload["assignments"]}
    source = proposed[0].payload["matrix"]
    assert source == MATRIX_NOTE == plan["closures_snapshot"]
    assert "chim-bay" in source  # đường chim bay
    assert "x1.4" in source  # hệ số đường vòng 1,4
    assert "vung ngap" in source  # nói rõ chưa tính đường ngập
    assert "tinh san" not in source  # không tự nhận là ma trận tính sẵn
    assert all(a["eta_minutes"] > 0 for a in proposed[0].payload["assignments"])
