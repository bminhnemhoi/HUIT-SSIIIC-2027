"""Đội chỉ rảnh lại khi đã xong MỌI việc được giao (rà soát: r3_team_freed_early.py).

Solver giao mỗi đội tới 3 sự vụ trong một phương án. Trước đây đội xong (hoặc không tiếp cận được) MỘT
việc là bị đặt lại ``san_sang`` dù còn việc khác, và lần đề xuất sau giao thêm việc cho chính đội ấy. Đội
chỉ ``san_sang`` khi không còn sự vụ nào ở ASSIGNED, EN_ROUTE hoặc BLOCKED mang mã đội đó.
"""

from __future__ import annotations

from cuunan.domain.enums import Channel, IncidentState, Priority, TeamStatus
from cuunan.service import CommandCenter, PlanDecision
from tests.test_center_flow import MSG_A
from tests.test_p1_no_team import SECOND_P1

S = IncidentState
BOAT = "doi-ca-no-1"
THIRD_P1 = (
    "Cứu, bà 80 tuổi nằm liệt, nước đang lên tới giường, thôn Đông Phước xã Hòa Bình 1 huyện Tây Hòa Phú Yên"
)


def _only_boat_free(center: CommandCenter) -> None:
    for tid, t in list(center.store.teams.items()):
        if tid != BOAT:
            center.store.teams[tid] = t.model_copy(update={"status": TeamStatus.DANG_LAM_NHIEM_VU})


def _boat_takes_two(center: CommandCenter, commander) -> tuple[str, str]:  # type: ignore[no-untyped-def]
    _only_boat_free(center)
    a = center.ingest(MSG_A, Channel.ZALO)
    b = center.ingest(SECOND_P1, Channel.ZALO)
    assert a.priority == b.priority == Priority.P1.value
    assert not b.merged
    plan = center.propose_dispatch(commander)
    assert {(x["incident_id"], x["team_id"]) for x in plan["assignments"]} == {
        (a.incident_id, BOAT),
        (b.incident_id, BOAT),
    }
    center.decide_plan(plan["plan_id"], PlanDecision(approve=[a.incident_id, b.incident_id]), commander)
    assert center.store.teams[BOAT].status == TeamStatus.DANG_LAM_NHIEM_VU
    return a.incident_id, b.incident_id


def test_team_stays_busy_until_its_last_task_is_done(center, clock, commander, team_lead):
    first, second = _boat_takes_two(center, commander)
    center.team_update(BOAT, first, "nhan", team_lead)
    center.team_update(BOAT, first, "da_an_toan", team_lead)
    assert center.incident(first).state == S.RESOLVED
    assert center.incident(second).state == S.ASSIGNED
    assert center.store.teams[BOAT].status == TeamStatus.DANG_LAM_NHIEM_VU

    clock.advance(minutes=5)
    c = center.ingest(THIRD_P1, Channel.ZALO)
    assert c.priority == Priority.P1.value
    assert not c.merged
    busy = center.propose_dispatch(commander)
    assert busy["assignments"] == []  # đội còn việc thứ hai thì không nhận thêm
    assert busy["unassigned"] == [c.incident_id]

    center.team_update(BOAT, second, "nhan", team_lead)
    assert center.store.teams[BOAT].status == TeamStatus.DANG_LAM_NHIEM_VU
    center.team_update(BOAT, second, "da_an_toan", team_lead)
    assert center.store.teams[BOAT].status == TeamStatus.SAN_SANG
    free = center.propose_dispatch(commander)
    assert [(x["incident_id"], x["team_id"]) for x in free["assignments"]] == [(c.incident_id, BOAT)]


def test_unreachable_task_frees_the_team_only_when_nothing_else_is_assigned(center, commander, team_lead):
    first, second = _boat_takes_two(center, commander)
    center.team_update(BOAT, first, "nhan", team_lead)
    center.team_update(BOAT, first, "khong_tiep_can", team_lead, note="cầu tràn bị cuốn")
    assert center.incident(first).state == S.TRIAGED
    assert center.incident(first).assigned_team_id is None
    assert center.store.teams[BOAT].status == TeamStatus.DANG_LAM_NHIEM_VU  # còn việc thứ hai

    center.team_update(BOAT, second, "nhan", team_lead)
    center.team_update(BOAT, second, "khong_tiep_can", team_lead, note="nước chảy xiết")
    assert center.store.teams[BOAT].status == TeamStatus.SAN_SANG
