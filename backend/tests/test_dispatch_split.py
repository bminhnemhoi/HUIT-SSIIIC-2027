"""F14 T027 (AC-F14-15): sự vụ đông người được tách cho nhiều đội, theo thiết kế Vai A duyệt ngày 18/12/2026.

- Một lệnh chính chạy máy trạng thái (``assigned_team_id``, thẻ nhiệm vụ, nút Nhận/Đã an toàn của đội chính).
- Đội thêm là đội hỗ trợ, ở danh sách riêng ``support_assignments``; mỗi lệnh ghi số người đội đó chở.
- Đội hỗ trợ được giữ như đội của lệnh khi phương án còn chờ duyệt, được giao cùng lệnh chính khi duyệt, và được nhả
  khi lệnh chính kết thúc (đã an toàn) hoặc sự vụ về hàng chờ (không tiếp cận được).
- Đổi đội cho sự vụ đã tách bị từ chối ở GĐ1.

Đội và sự vụ là dữ liệu tổng hợp.
"""

from __future__ import annotations

import pytest

from cuunan.domain.enums import IncidentState, TeamMode, TeamStatus, UnassignedReason
from cuunan.domain.models import Team
from cuunan.service import PlanDecision
from cuunan.service.center import TeamActionError
from tests.test_center_flow import MSG_A
from tests.test_dispatch_edit import MSG_C, _p1

S = IncidentState
SUPPORT = ["doi-12", "doi-8"]


def _split_setup(center, people=60):
    """Một P1 đông người và ba đội đường bộ ngay phía bắc nó, gần dần theo thứ tự 20, 12, 8 chỗ."""
    a = _p1(center, MSG_A)
    inc = center.incident(a)
    inc.people_count = people
    lat, lon = inc.location.lat, inc.location.lon
    assert lat is not None
    assert lon is not None
    teams = [
        Team(team_id="doi-20", name="Đội 20", mode=TeamMode.DUONG_BO, capacity=20, lat=lat + 0.002, lon=lon),
        Team(team_id="doi-12", name="Đội 12", mode=TeamMode.DUONG_BO, capacity=12, lat=lat + 0.01, lon=lon),
        Team(team_id="doi-8", name="Đội 8", mode=TeamMode.DUONG_BO, capacity=8, lat=lat + 0.02, lon=lon),
    ]
    center.store.teams.clear()
    center.store.teams.update({t.team_id: t for t in teams})
    return a


def _status(center):
    return {t: center.store.teams[t].status for t in ("doi-20", *SUPPORT)}


def _entries(center, action, plan_id):
    return [e for e in center.ledger if e.action == action and e.payload.get("plan_id") == plan_id]


def test_split_plan_lists_support_teams_and_ledgers_them(center, commander):
    a = _split_setup(center)
    plan = center.propose_dispatch(commander)
    [main] = plan["assignments"]
    assert (main["incident_id"], main["team_id"], main["people_carried"]) == (a, "doi-20", 20)
    assert [(s["team_id"], s["people_carried"]) for s in plan["support_assignments"]] == [
        ("doi-12", 12),
        ("doi-8", 8),
    ]
    [proposed] = _entries(center, "PLAN:DE_XUAT", plan["plan_id"])
    assert [s["team_id"] for s in proposed.payload["support_assignments"]] == SUPPORT


def test_support_teams_are_held_while_the_plan_waits(center, commander):
    """AC-F14-13 cho đội hỗ trợ: phương án thứ hai không dùng đội đang giữ cho phương án còn chờ duyệt."""
    _split_setup(center)
    first = center.propose_dispatch(commander)
    c = _p1(center, MSG_C)
    second = center.propose_dispatch(commander)
    assert second["plan_id"] != first["plan_id"]
    assert c in second["unassigned"]
    assert second["unassigned_reasons"][c] == UnassignedReason.THIEU_DOI.value


def test_approving_a_split_incident_sends_every_team(center, commander):
    a = _split_setup(center)
    plan = center.propose_dispatch(commander)
    decided = center.decide_plan(plan["plan_id"], PlanDecision(approve=[a]), commander)
    assert decided["status"] == "DA_DUYET"
    inc = center.incident(a)
    assert inc.state == S.ASSIGNED
    assert inc.assigned_team_id == "doi-20"
    assert inc.support_team_ids == SUPPORT
    assert set(_status(center).values()) == {TeamStatus.DANG_LAM_NHIEM_VU}
    [approved] = _entries(center, "PLAN:DA_DUYET", plan["plan_id"])
    assert [s["team_id"] for s in approved.payload["support_assignments"]] == SUPPORT


def test_rejected_split_plan_frees_support_teams(center, commander):
    a = _split_setup(center)
    plan = center.propose_dispatch(commander)
    center.decide_plan(plan["plan_id"], PlanDecision(approve=[], note="chờ nước rút"), commander)
    assert center.incident(a).support_team_ids == []
    assert set(_status(center).values()) == {TeamStatus.SAN_SANG}
    again = center.propose_dispatch(commander)
    assert [s["team_id"] for s in again["support_assignments"]] == SUPPORT


def test_support_teams_are_released_when_the_main_order_ends(center, commander, team_lead):
    a = _split_setup(center)
    plan = center.propose_dispatch(commander)
    center.decide_plan(plan["plan_id"], PlanDecision(approve=[a]), commander)
    center.team_update("doi-20", a, "nhan", team_lead)
    assert set(_status(center).values()) == {TeamStatus.DANG_LAM_NHIEM_VU}
    center.team_update("doi-20", a, "da_an_toan", team_lead)
    assert center.incident(a).state == S.RESOLVED
    assert set(_status(center).values()) == {TeamStatus.SAN_SANG}
    assert center.incident(a).support_team_ids == SUPPORT  # còn ghi lại ai đã đi hỗ trợ


def test_not_reached_returns_the_incident_and_every_team(center, commander, team_lead):
    a = _split_setup(center)
    plan = center.propose_dispatch(commander)
    center.decide_plan(plan["plan_id"], PlanDecision(approve=[a]), commander)
    center.team_update("doi-20", a, "nhan", team_lead)
    center.team_update("doi-20", a, "khong_tiep_can", team_lead, "cầu sập, không qua được")
    inc = center.incident(a)
    assert inc.state == S.TRIAGED
    assert inc.support_team_ids == []  # về hàng chờ: lần đề xuất sau tách lại từ đầu
    assert set(_status(center).values()) == {TeamStatus.SAN_SANG}


def test_support_team_cannot_drive_the_main_order(center, commander, team_lead):
    a = _split_setup(center)
    plan = center.propose_dispatch(commander)
    center.decide_plan(plan["plan_id"], PlanDecision(approve=[a]), commander)
    with pytest.raises(TeamActionError, match="đội hỗ trợ") as err:
        center.team_update("doi-12", a, "nhan", team_lead)
    assert err.value.status_code == 403
    assert center.incident(a).state == S.ASSIGNED


def test_swapping_the_team_of_a_split_incident_is_refused(center, commander):
    a = _split_setup(center)
    plan = center.propose_dispatch(commander)
    with pytest.raises(ValueError, match="đã tách cho nhiều đội"):
        center.decide_plan(plan["plan_id"], PlanDecision(approve=[a], swaps={a: "doi-12"}), commander)
    assert center.store.plans[plan["plan_id"]].status == "DE_XUAT"
    assert center.incident(a).state == S.PROPOSED
