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
