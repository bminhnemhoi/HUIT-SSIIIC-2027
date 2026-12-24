"""F14 SC-002: bộ giải chạy ngoài khóa kho trên bản chụp; lúc lưu so lại với kho (``dispatch/proposal.py``).

Tin mới không phải chờ bộ giải, và phương án được lưu luôn đúng với số liệu đang có. Mọi dữ liệu là tổng hợp.
"""

from __future__ import annotations

import threading

import pytest

from cuunan.dispatch import plan_dispatch
from cuunan.dispatch.matrix import RoadPoint, RoadTable
from cuunan.dispatch.proposal import solver_view
from cuunan.dispatch.skills import load_skill_table
from cuunan.domain.enums import EvidenceType, IncidentState, TeamMode, TeamStatus
from cuunan.domain.models import EvidenceItem, Incident
from cuunan.service import center as center_module
from tests.conftest import T0
from tests.test_dispatch import TEAM, _inc
from tests.test_dispatch_arrival import _dump, _problem
from tests.test_dispatch_perf import SKILLS, _scene

BASIC = EvidenceItem(type=EvidenceType.BAO_CAO_DOC_LAP, detail="tin tổng hợp", source="kiểm thử", at=T0)


def _load(center, inc, incident_id, state=IncidentState.TRIAGED) -> str:
    row = inc.model_dump() | {"incident_id": incident_id, "state": state, "evidence": [BASIC]}
    center.store.incidents[incident_id] = Incident.model_validate(row)
    return incident_id


@pytest.fixture
def desk(center):
    """Hai ca nô rảnh; một P1 và một P2 đang chờ."""
    center.store.teams.clear()
    for tid, lat in (("ca-no-1", 12.95), ("ca-no-2", 12.90)):
        center.store.teams[tid] = TEAM.model_copy(update={"team_id": tid, "lat": lat})
    _load(center, _inc("P1", 12.94, 109.27), "inc-p1")
    _load(center, _inc("P2", 12.91, 109.27), "inc-p2")
    return center


@pytest.fixture
def while_solving(monkeypatch):
    """Chạy một việc ngay sau lần giải đầu tiên (ngoài khóa), trước lúc lưu; đếm số lần giải."""

    def install(action):
        real, calls = center_module.solve, []

        def solve(inputs, now):
            out = real(inputs, now)
            calls.append(out)
            if len(calls) == 1:
                action()
            return out

        monkeypatch.setattr(center_module, "solve", solve)
        return calls

    return install


def _teams(plan) -> dict[str, str]:
    return {a["incident_id"]: a["team_id"] for a in plan["assignments"]}


def test_store_lock_is_free_while_the_solver_runs(desk, commander, while_solving):
    got = []

    def from_another_thread():
        def grab():
            ok = desk.store.lock.acquire(timeout=5)
            got.append(ok)
            if ok:
                desk.store.lock.release()

        t = threading.Thread(target=grab)
        t.start()
        t.join(10)

    calls = while_solving(from_another_thread)
    plan = desk.propose_dispatch(commander)
    assert got == [True]
    assert len(calls) == 1  # không có gì đổi: dùng luôn phương án đã giải
    assert _teams(plan) == {"inc-p1": "ca-no-1", "inc-p2": "ca-no-2"}


def test_team_that_got_busy_meanwhile_is_not_used(desk, commander, while_solving):
    def take():
        busy = {"status": TeamStatus.DANG_LAM_NHIEM_VU}
        desk.store.teams["ca-no-1"] = desk.store.teams["ca-no-1"].model_copy(update=busy)

    calls = while_solving(take)
    plan = desk.propose_dispatch(commander)
    assert len(calls) == 2
    assert _teams(plan)["inc-p1"] == "ca-no-2"
    assert "ca-no-1" not in _teams(plan).values()


def test_incident_changed_in_place_meanwhile_is_solved_again(desk, commander, while_solving):
    def more_people():
        desk.incident("inc-p1").people_count = 14

    calls = while_solving(more_people)
    plan = desk.propose_dispatch(commander)
    assert len(calls) == 2
    [order] = [a for a in plan["assignments"] if a["incident_id"] == "inc-p1"]
    assert order["people_total"] == 14


def test_new_p1_meanwhile_is_in_the_plan(desk, commander, while_solving):
    calls = while_solving(lambda: _load(desk, _inc("P1", 12.90, 109.27, urgency=95), "inc-p1-moi"))
    plan = desk.propose_dispatch(commander)
    assert len(calls) == 2
    assert _teams(plan)["inc-p1-moi"] == "ca-no-2"


def test_new_p2_meanwhile_waits_for_the_next_proposal(desk, commander, while_solving):
    calls = while_solving(lambda: _load(desk, _inc("P2", 12.90, 109.27), "inc-p2-moi"))
    plan = desk.propose_dispatch(commander)
    assert len(calls) == 1
    assert "inc-p2-moi" not in _teams(plan)
    assert desk.incident("inc-p2-moi").state == IncidentState.TRIAGED  # vẫn ở hàng chờ, không mất


def test_new_evidence_does_not_force_a_second_solve(desk, commander, while_solving):
    calls = while_solving(lambda: desk.incident("inc-p1").evidence.append(BASIC))
    desk.propose_dispatch(commander)
    assert len(calls) == 1


def test_two_proposals_at_once_never_share_a_team(desk, commander, while_solving):
    """Lần hai chụp bài toán trước khi lần một lưu: đội của lần một phải thành bận khi lần hai lưu."""
    first = []

    def other():
        first.append(desk.propose_dispatch(commander))

    while_solving(other)
    second = desk.propose_dispatch(commander)
    assert _teams(first[0])
    assert not set(_teams(first[0]).values()) & set(_teams(second).values())
    assert not set(_teams(first[0])) & set(_teams(second))


def _press_together(desk, commander, monkeypatch) -> list[dict]:
    """Hai người bấm "Đề xuất phương án" cùng lúc: cả hai giải xong trên cùng một bản chụp rồi mới lưu."""
    real, both_solved, mine = center_module.solve, threading.Barrier(2), threading.local()

    def solve(inputs, now):
        out = real(inputs, now)
        if not getattr(mine, "waited", False):  # lần giải lại trong khóa thì không chờ
            mine.waited = True
            both_solved.wait(30)
        return out

    monkeypatch.setattr(center_module, "solve", solve)
    plans: list[dict] = []
    threads = [
        threading.Thread(target=lambda: plans.append(desk.propose_dispatch(commander))) for _ in range(2)
    ]
    for t in threads:
        t.start()
    for t in threads:
        t.join(60)
    monkeypatch.setattr(center_module, "solve", real)
    assert len(plans) == 2
    return plans


def test_two_people_press_at_the_same_moment(desk, commander, monkeypatch):
    one, two = _press_together(desk, commander, monkeypatch)
    assert sorted([*_teams(one), *_teams(two)]) == ["inc-p1", "inc-p2"]
    assert not set(_teams(one).values()) & set(_teams(two).values())


def test_p1_in_review_never_holds_two_teams(desk, commander, monkeypatch):
    """P1 chờ người xem lại đã có đội giữ trong một phương án còn mở: lần đề xuất sau giữ đúng đội đó cho nó, không lấy
    thêm đội khác khỏi các sự vụ đang chờ."""
    desk.store.teams["ca-no-3"] = TEAM.model_copy(update={"team_id": "ca-no-3", "lat": 12.93})
    desk.store.teams["ca-no-4"] = TEAM.model_copy(update={"team_id": "ca-no-4", "lat": 12.92})
    _load(desk, _inc("P1", 12.93, 109.27), "inc-xem-lai", IncidentState.REVIEW)
    _press_together(desk, commander, monkeypatch)
    _load(desk, _inc("P2", 12.93, 109.27), "inc-p2-moi")
    third = desk.propose_dispatch(commander)
    assert list(_teams(third)) == ["inc-p2-moi"]
    assert third["held_for_review"] == ["inc-xem-lai"]
    rows = [e.payload["held_for_review"] for e in desk.ledger if e.action == "PLAN:DE_XUAT"]
    assert [list(row) for row in rows] == [["inc-xem-lai"]] * 3
    assert len({row["inc-xem-lai"] for row in rows}) == 1


def _bare(inc: Incident) -> Incident:
    """``solver_view`` mà trường nào nó không chép thì đọc vào là lỗi, thay vì âm thầm nhận giá trị mặc định."""
    view = solver_view(inc)
    for part in (view, view.location, view.triage):
        assert part is not None
        for name in set(part.__dict__) - part.model_fields_set:
            del part.__dict__[name]
    with pytest.raises(AttributeError):
        _ = view.water_trend
    return view


@pytest.mark.parametrize("seed", range(40))
def test_solver_reads_only_the_fields_that_are_compared(seed):
    """Bộ giải đọc thêm một trường mà ``solver_view`` không chép thì ``still_fits`` không thấy trường đó đổi: phải đỏ ở
    đây. Bài toán có kỹ năng, vùng ngập, đội từng báo không tới; đọc lỗi thì VROOM bị thay bằng phương án dự phòng."""
    incs, teams, options = _problem(seed)
    for k, inc in enumerate(incs):
        inc.location.in_area = [None, True, False][k % 3]
        inc.assigned_team_id = "doi-khac" if k % 7 == 6 else None
    plan = plan_dispatch([_bare(i) for i in incs], teams, T0, **options)
    assert _dump(plan) == _dump(plan_dispatch(incs, teams, T0, **options))
    assert plan.solver_version == "none" or plan.solver == "vroom"


def test_solver_view_of_a_large_queue_gives_the_same_plan():
    incidents, teams = _scene(0, 30, 8)
    table = load_skill_table(SKILLS)
    plans = [
        plan_dispatch(rows, teams, T0, skills=table, road=road)
        for road in (None, _road(teams))
        for rows in (incidents, [_bare(i) for i in incidents])
    ]
    assert _dump(plans[0]) == _dump(plans[1])
    assert _dump(plans[2]) == _dump(plans[3])
    assert plans[2].travel_time_source != plans[0].travel_time_source


def _road(teams) -> RoadTable:
    points = [RoadPoint(id=t.team_id, lat=t.lat, lon=t.lon) for t in teams]
    seconds = [[60 * abs(a - b) for b in range(len(points))] for a in range(len(points))]
    return RoadTable(version="thu", points=points, seconds=dict.fromkeys(TeamMode, seconds))
