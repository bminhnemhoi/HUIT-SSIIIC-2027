import pytest

from cuunan.dispatch import plan_dispatch
from cuunan.dispatch.solver import _solve_greedy
from cuunan.domain.enums import LocationResolution, Priority, TeamMode
from cuunan.domain.models import Incident, Location, Team, TriageDecision
from tests.conftest import T0


def _inc(cat, lat, lon, people=3):
    i = Incident(
        report_ids=["m"],
        location=Location(lat=lat, lon=lon, resolution=LocationResolution.TOA_DO, confidence=0.9),
        first_reported_at=T0,
        last_update_at=T0,
        people_count=people,
    )
    i.triage = TriageDecision(
        incident_id=i.incident_id,
        urgency=80 if cat == "P1" else 50,
        credibility=0.5,
        actionability=0.6,
        criteria={},
        category=Priority(cat),
        abstained=False,
        rule_hits=["R_TINH_MANG_X"] if cat == "P1" else [],
        rationale_vi="x",
        evidence_ids=["e"],
        ruleset_version="r",
        model_version="m",
    )
    return i


TEAM = Team(team_id="t1", name="Ca nô", mode=TeamMode.CA_NO, capacity=8, lat=12.95, lon=109.27)


def test_vroom_serves_all_when_capacity_allows():
    incs = [_inc("P1", 12.89, 109.25), _inc("P2", 12.93, 109.26)]
    teams = [TEAM, TEAM.model_copy(update={"team_id": "t2", "mode": TeamMode.DUONG_BO})]
    plan = plan_dispatch(incs, teams, T0)
    assert plan.solver == "vroom"
    assert plan.status == "DE_XUAT"
    assert {a.incident_id for a in plan.assignments} == {i.incident_id for i in incs}


def test_scarce_team_goes_to_p1_first():
    p2, p1 = _inc("P2", 12.949, 109.27), _inc("P1", 12.80, 109.20)  # P2 gần hơn nhưng P1 phải được ưu tiên
    plan = plan_dispatch([p2, p1], [TEAM.model_copy(update={"capacity": 3})], T0)
    served = {a.incident_id for a in plan.assignments}
    assert p1.incident_id in served


def test_greedy_never_double_books_a_team():
    incs = [_inc("P1", 12.89, 109.25), _inc("P1", 12.90, 109.25), _inc("P2", 12.91, 109.25)]
    plan = _solve_greedy(incs, [TEAM], T0)
    assert len(plan.assignments) == 1
    assert len(plan.unassigned) == 2


def test_unlocated_or_low_priority_not_dispatched():
    unknown = _inc("P1", 12.9, 109.2)
    unknown.location = Location()
    p3 = _inc("P3", 12.9, 109.25)
    plan = plan_dispatch([unknown, p3], [TEAM], T0)
    assert plan.assignments == []


# --- F14 T006 (AC-F14-01, AC-F14-05, AC-F14-08): P1 đi trước khi thiếu đội, bất kể bao nhiêu P2 gần hơn.
def _has_vroom() -> bool:
    try:
        import vroom  # noqa: F401
    except Exception:  # Windows Application Control có thể chặn DLL _vroom: khi đó plan_dispatch dùng greedy
        return False
    return True


HAS_VROOM = _has_vroom()
# Lỗi an toàn 3 chỉ có ở VROOM: hai P2 (U ≥ 53) cộng điểm vượt 100 của một P1. Greedy xếp theo mức nên đã đúng.
# Không để strict vì máy dev không chạy được VROOM để xác nhận; khi F14 T009, T012 gộp, CI báo XPASS thì gỡ dấu.
P2_BEATS_P1_IN_VROOM = pytest.mark.xfail(
    HAS_VROOM, reason="chờ F14 T009, T012 (Vai B, nhánh fix/gd0-an-toan): VROOM cộng điểm hai P2 vượt một P1"
)


def _with(i: Incident, **triage) -> Incident:
    assert i.triage is not None
    i.triage = i.triage.model_copy(update=triage)
    return i


@P2_BEATS_P1_IN_VROOM
@pytest.mark.parametrize("n_p2", [2, 3, 4, 5])
def test_many_p2_never_outweigh_one_p1(n_p2):
    boat = TEAM.model_copy(update={"capacity": 8})  # căn cứ 12.95, 109.27
    p1 = _inc("P1", 12.80, 109.20, people=8)  # xa căn cứ hơn, đủ đầy một chuyến
    p2s = [_with(_inc("P2", 12.94 - 0.002 * k, 109.27, people=4), urgency=60 - 2 * k) for k in range(n_p2)]
    plan = plan_dispatch([*p2s, p1], [boat], T0)
    assert [a.incident_id for a in plan.assignments] == [p1.incident_id]
    assert set(plan.unassigned) == {i.incident_id for i in p2s}
    p1_alone = plan_dispatch([p1], [boat], T0)
    assert len(plan.assignments) >= len(p1_alone.assignments)


@P2_BEATS_P1_IN_VROOM
def test_ten_incidents_four_teams_p1_first_within_budget():
    import time

    teams = [TEAM.model_copy(update={"team_id": f"t{k}", "lat": 12.95 - 0.02 * k}) for k in range(4)]
    p1s = [_inc("P1", 12.80 + 0.01 * k, 109.20, people=8) for k in range(4)]
    p2s = [_with(_inc("P2", 12.94, 109.27 - 0.005 * k, people=4), urgency=60 - k) for k in range(4)]
    p3s = [_with(_inc("P3", 12.93, 109.26, people=2), urgency=20) for _ in range(2)]
    t0 = time.perf_counter()
    plan = plan_dispatch([*p2s, *p3s, *p1s], teams, T0)
    elapsed = time.perf_counter() - t0
    assert plan.status == "DE_XUAT"
    assert elapsed <= 10.0  # [Mục tiêu] của AC-F14-01
    served = {a.incident_id for a in plan.assignments}
    assert {i.incident_id for i in p1s} <= served
    assert not served & {i.incident_id for i in p3s}


def test_low_credibility_p1_still_first():
    """AC-F14-08 (khóa hành vi): độ tin cậy thấp không đẩy P1 xuống sau một P2 đã xác nhận ở gần hơn."""
    p1 = _with(_inc("P1", 12.80, 109.20, people=6), credibility=0.05)
    p2 = _with(_inc("P2", 12.949, 109.27, people=6), credibility=0.95, urgency=60)
    plan = plan_dispatch([p2, p1], [TEAM.model_copy(update={"capacity": 8})], T0)
    assert [a.incident_id for a in plan.assignments] == [p1.incident_id]
    assert plan.unassigned == [p2.incident_id]
