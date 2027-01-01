"""F27 T030: lát cắt GĐ0 chạy ba lượt liên tiếp bằng bộ quy tắc, mỗi lượt một trung tâm mới.

Mỗi lượt: phát hết S1, đề xuất điều động, chỉ huy duyệt mọi dòng, một đội nhận rồi báo đã an toàn, lập báo cáo
nhanh và CAP ở trạng thái Exercise, kiểm chuỗi băm. Ba lượt phải ra cùng số tin, sự vụ và P1.
"""

from __future__ import annotations

import xml.etree.ElementTree as ET
from typing import Any

import pytest

from cuunan.config import get_settings
from cuunan.dispatch import plan_dispatch
from cuunan.dispatch.skills import load_skill_table
from cuunan.dispatch.solver import MAX_TASKS
from cuunan.domain.enums import ActorKind, IncidentState, Priority, Role, TeamStatus
from cuunan.domain.state_machine import Actor
from cuunan.fusion.reasons import ReasonCode
from cuunan.replay import ReplayRunner, list_scenarios, load_scenario
from cuunan.reports import CAP_NS, build_cap, sitrep_numbers
from cuunan.service import CommandCenter, PlanDecision

S = IncidentState
S1 = "S1-dong-dak-lak-2025-11"
COMMANDER = Actor(ActorKind.HUMAN, "chi-huy-a", Role.CHI_HUY)
TEAM_LEAD = Actor(ActorKind.HUMAN, "doi-truong-c", Role.DOI_TRUONG)

pytestmark = pytest.mark.skipif(S1 not in list_scenarios(get_settings().data_dir), reason="chưa có S1")


def _one_run() -> tuple[dict[str, Any], CommandCenter, dict[str, Any]]:
    s = get_settings().model_copy(update={"llm_provider": "none", "persist_ledger": False})
    center = CommandCenter(s, use_configured_client=False)
    status = ReplayRunner(center).run_sync(load_scenario(s.data_dir, S1))
    assert not status.errors, status.errors

    plan = center.propose_dispatch()
    approve = [a["incident_id"] for a in plan["assignments"]]
    assert approve, "S1 phải có ít nhất một dòng phân công để diễn tập duyệt"
    decided = center.decide_plan(plan["plan_id"], PlanDecision(approve=approve), COMMANDER)
    assert decided["status"] == "DA_DUYET"
    first = center.incident(approve[0])
    assert first.assigned_team_id is not None
    center.team_update(first.assigned_team_id, first.incident_id, "nhan", TEAM_LEAD)
    center.team_update(first.assigned_team_id, first.incident_id, "da_an_toan", TEAM_LEAD)
    assert center.incident(first.incident_id).state == S.RESOLVED

    incidents = list(center.store.incidents.values())
    numbers = sitrep_numbers(incidents, list(center.store.teams.values()), center.now())
    assert numbers
    xml = build_cap(
        incidents,
        sender="cuunan@example.com",
        identifier="cuunan-dien-tap",
        now=center.now(),
        area_name="Đắk Lắk",
        status="Exercise",
    )
    assert ET.fromstring(xml).findtext(f"{{{CAP_NS}}}status") == "Exercise"
    assert center.ledger.verify()

    counts = {
        "messages": len(center.store.messages),
        "incidents": len(incidents),
        "p1": sum(1 for i in incidents if i.triage is not None and i.triage.category == Priority.P1),
    }
    return counts, center, plan


@pytest.fixture(scope="module")
def three_runs() -> list[tuple[dict[str, Any], CommandCenter, dict[str, Any]]]:
    return [_one_run() for _ in range(3)]


def test_gd0_slice_three_consecutive_runs(three_runs):
    counts = [c for c, _, _ in three_runs]
    assert counts[0]["messages"] > 0
    assert counts[0]["p1"] > 0
    assert counts[1] == counts[0]
    assert counts[2] == counts[0]


def test_gd0_slice_log_keeps_reason_types_only(three_runs):
    """F02 T049: trên cả kịch bản, mọi lý do gộp và gắn cờ trong nhật ký là loại đã khai; tin nào được gộp cũng còn câu
    lý do đầy đủ ở chi tiết sự vụ."""
    _, center, _ = three_runs[0]
    entries = [e for e in center.ledger if e.action in {"MERGE", "DEDUP_FLAG"}]
    merged = {e.payload["msg_id"] for e in entries if e.action == "MERGE"}
    assert merged
    assert merged != {e.payload["msg_id"] for e in entries}
    declared = {c.value for c in ReasonCode} - {ReasonCode.KHAC.value}
    assert {r for e in entries for r in e.payload["reasons"]} <= declared
    rows = [r for i in center.store.incidents for r in center.incident_detail(i)["requests"]]
    assert merged <= {r["report_id"] for r in rows if r["merge_reasons"]}


def test_gd0_slice_no_p1_stuck(three_runs):
    """Khóa hồi quy cho hai lỗi an toàn đã sửa ở #46: hệ thống tự đưa P1 thiếu đội sang ESCALATED (F01 T009, T010;
    F13 T023) và hai P2 chiếm chỗ một P1 trong VROOM (F14 T009, T012).

    Trên nhánh chưa có #46, kết quả tùy bộ giải: VROOM (CI) giao một đội nhiều sự vụ nên qua, còn greedy (máy dev bị
    chặn DLL ``_vroom``) giao mỗi đội một sự vụ nên còn P1 bị đưa sang ESCALATED. Vì vậy không đánh xfail.
    """
    _, center, plan = three_runs[0]
    escalated_by_system = [
        e.incident_id
        for e in center.ledger
        if e.action == "STATE:TRIAGED->ESCALATED" and e.actor_kind.value != "human"
    ]
    assert escalated_by_system == []

    def category(iid: str) -> Priority | None:
        triage = center.incident(iid).triage
        return triage.category if triage else None

    # Từ 19/12/2026 bảng kỹ năng đã duyệt: P1 "nước ngập tới mái" chỉ đội có ca nô cứu được. Một đội sơ cấp cứu nhận P2
    # trong khi P1 đó thiếu đội là đúng; sai khi bỏ các P2 của đội ra thì đội đó nhận được P1. Kiểm theo kỹ năng, số chỗ và
    # số điểm (không xét tầm với, đường ngập), nên vẫn chặt hơn bộ giải. Đội đã chở P1 khác mà không còn đủ chỗ cho cả nhà
    # này thì P2 vừa chỗ trống không lấy mất gì của P1: chỗ hở để người quyết, F14 ``research.md`` quyết định 6.
    skills = load_skill_table(center.settings.data_dir / "reference" / "dispatch_skills.json")
    p1_left = [i for i in plan["unassigned"] if category(i) == Priority.P1]
    orders = [(a["team_id"], a["incident_id"], category(a["incident_id"])) for a in plan["assignments"]]
    p2_teams = {team_id for team_id, _, level in orders if level == Priority.P2}

    def people(iid: str) -> int:
        return center.incident(iid).people_count or 1

    def could_serve(team_id: str, iid: str) -> bool:
        team = center.store.teams[team_id]
        if skills is not None and not skills.qualified(team, center.incident(iid)):
            return False
        urgent = [i for t, i, level in orders if t == team_id and level == Priority.P1]
        room = team.capacity - sum(map(people, urgent))
        return not urgent or (len(urgent) < MAX_TASKS and people(iid) <= room)

    taken = sorted((i, t) for i in p1_left for t in p2_teams if could_serve(t, i))
    assert taken == [], f"P1 chưa có đội trong khi đội đi được cho nó lại nhận P2: {taken}"
    assert all(
        plan["unassigned_reasons"][i] == "THIEU_DOI" for i in p1_left
    )  # đội đủ kỹ năng đều đã kín việc

    # P2 lấy chỗ của P1 bằng thứ tự ghé: đội nào cũng xong mọi P1 của nó rồi mới tới P2.
    trips: dict[str, list[Priority | None]] = {}
    for a in sorted(plan["assignments"], key=lambda a: a["eta_minutes"]):
        trips.setdefault(a["team_id"], []).append(category(a["incident_id"]))
    assert all(trip == sorted(trip, key=str) for trip in trips.values())

    # P2 lấy chỗ của P1 qua một đội thứ ba (P1 này nhường đội cho P1 kia được, nhưng đội còn lại đã nhận P2): bỏ hết P2 ra
    # rồi giải lại thì không P1 nào thêm được đội, và P1 nào cũng giữ đúng đội và giờ tới cũ. Đội đang giữ cho P1 chờ
    # người xem lại vẫn bận ở cả hai lần giải.
    [row] = [
        e for e in center.ledger if e.action == "PLAN:DE_XUAT" and e.payload["plan_id"] == plan["plan_id"]
    ]
    kept = row.payload["held_for_review"].values()
    urgent = [
        iid for iid in [*(i for _, i, _ in orders), *plan["unassigned"]] if category(iid) == Priority.P1
    ]
    alone = plan_dispatch(
        [center.incident(i).model_copy(update={"assigned_team_id": None}) for i in urgent],
        [
            t.model_copy(update={"status": TeamStatus.SAN_SANG})
            for t in center.store.teams.values()
            if t.team_id not in kept
        ],
        center.now(),
        max_km=center.settings.dispatch_max_km,
        skills=skills,
        road=center._road_table(),  # cùng bảng thời gian với phương án đang so
    )
    assert {a.incident_id: (a.team_id, a.eta_minutes) for a in alone.assignments} == {
        a["incident_id"]: (a["team_id"], a["eta_minutes"])
        for a in plan["assignments"]
        if category(a["incident_id"]) == Priority.P1
    }
