import random

import pytest

from cuunan.dispatch import plan_dispatch
from cuunan.dispatch.solver import _solve_greedy
from cuunan.domain.enums import LocationResolution, Priority, TeamMode
from cuunan.domain.models import DispatchPlan, Incident, Location, Team, TriageDecision
from tests.conftest import T0


def _inc(cat, lat, lon, people=3, urgency=None):
    i = Incident(
        report_ids=["m"],
        location=Location(lat=lat, lon=lon, resolution=LocationResolution.TOA_DO, confidence=0.9),
        first_reported_at=T0,
        last_update_at=T0,
        people_count=people,
    )
    i.triage = TriageDecision(
        incident_id=i.incident_id,
        urgency=urgency if urgency is not None else (80 if cat == "P1" else 50),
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


def test_p1_too_big_for_the_small_team_still_gets_it_before_any_p2():
    """Đội lớn đã nhận một P1 khác. P1 thứ hai (8 người) đông hơn đội nhỏ (4 chỗ) vẫn phải nhận đội nhỏ, kèm cảnh báo
    nhiều chuyến; không được bỏ lại "thiếu đội" trong khi đội nhỏ rảnh hay đi đón một P2."""
    big = TEAM.model_copy(update={"team_id": "lon", "capacity": 12})
    small = TEAM.model_copy(update={"team_id": "nho", "capacity": 4})
    first, second, p2 = (
        _inc("P1", 12.94, 109.27, people=12, urgency=95),
        _inc("P1", 12.93, 109.27, people=8, urgency=90),
        _inc("P2", 12.949, 109.27, people=1),
    )
    for waiting in ([first, second], [first, second, p2]):
        plan = plan_dispatch(waiting, [big, small], T0)
        assert plan.solver == "vroom"
        team = {a.incident_id: a.team_id for a in plan.assignments}
        assert team[first.incident_id] == "lon"
        assert team[second.incident_id] == "nho"
        [order] = [a for a in plan.assignments if a.incident_id == second.incident_id]
        assert order.capacity_warning is not None
        assert order.people_total == 8


def test_small_team_gets_one_p1_larger_than_itself_not_several():
    """Hai P1 đều đông hơn đội nhỏ: đội nhỏ nhận một, P1 kia nằm ở "thiếu đội" cho người trực thấy, không bị giấu sau một
    đội đã đầy."""
    big = TEAM.model_copy(update={"team_id": "lon", "capacity": 12})
    small = TEAM.model_copy(update={"team_id": "nho", "capacity": 4})
    p1s = [_inc("P1", 12.94 - k / 100, 109.27, people=12, urgency=95 - k) for k in range(3)]
    plan = plan_dispatch(p1s, [big, small], T0)
    assert sorted(a.team_id for a in plan.assignments) == ["lon", "nho"]
    assert plan.unassigned == [p1s[2].incident_id]


def test_p2_too_big_for_the_free_team_never_takes_the_support_of_a_p1():
    """P1 60 người, đội 20, 12 và 8 chỗ: hai đội nhỏ đi hỗ trợ P1 (AC-F14-15). Thêm một P2 20 người, không đội nào còn đủ
    chỗ cho nó, thì P1 không được mất đội hỗ trợ nào (FR-002)."""
    teams = [TEAM.model_copy(update={"team_id": f"doi-{n}", "capacity": n}) for n in (20, 12, 8)]
    p1 = _inc("P1", 12.94, 109.27, people=60, urgency=90)
    p2 = _inc("P2", 12.949, 109.27, people=20)
    for waiting in ([p1], [p1, p2]):
        plan = plan_dispatch(waiting, teams, T0)
        assert [(a.incident_id, a.team_id) for a in plan.assignments] == [(p1.incident_id, "doi-20")]
        assert {(a.incident_id, a.team_id) for a in plan.support_assignments} == {
            (p1.incident_id, "doi-12"),
            (p1.incident_id, "doi-8"),
        }
    # không P1 nào thiếu chỗ thì P2 đông người vẫn nhận một đội đang rảnh, kèm cảnh báo
    alone = plan_dispatch([p1.model_copy(update={"people_count": 20}), p2], teams, T0)
    assert {a.incident_id for a in alone.assignments} == {p1.incident_id, p2.incident_id}


def test_greedy_never_double_books_a_team():
    incs = [_inc("P1", 12.89, 109.25), _inc("P1", 12.90, 109.25), _inc("P2", 12.91, 109.25)]
    plan = _solve_greedy(incs, [TEAM], T0)
    assert len(plan.assignments) == 1
    assert len(plan.unassigned) == 2


def test_greedy_serves_every_p1_before_any_p2():
    """Phương án dự phòng cũng theo tầng: P2 U=99 gần đội vẫn xếp sau P1 U=60 ở xa."""
    p2 = _inc("P2", 12.949, 109.27, urgency=99)
    p1 = _inc("P1", 12.80, 109.20, urgency=60)
    plan = _solve_greedy([p2, p1], [TEAM], T0)
    assert [a.incident_id for a in plan.assignments] == [p1.incident_id]
    assert plan.unassigned == [p2.incident_id]


def test_unlocated_or_low_priority_not_dispatched():
    unknown = _inc("P1", 12.9, 109.2)
    unknown.location = Location()
    p3 = _inc("P3", 12.9, 109.25)
    plan = plan_dispatch([unknown, p3], [TEAM], T0)
    assert plan.assignments == []


# --- F14 T006 (AC-F14-01, AC-F14-05, AC-F14-08): P1 đi trước khi thiếu đội, bất kể bao nhiêu P2 gần hơn.
# Lỗi an toàn 3 (VROOM cộng điểm hai P2 vượt một P1) đã sửa ở #46 (F14 T009, T012: ưu tiên theo tầng, P2 chỉ nhận
# phần còn lại sau P1), nên hai kiểm thử dưới chạy thường, không còn xfail.
def _with(i: Incident, **triage) -> Incident:
    assert i.triage is not None
    i.triage = i.triage.model_copy(update=triage)
    return i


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


def test_ten_incidents_four_teams_p1_first_within_budget():
    """AC-F14-01: 10 sự vụ P1–P3, 4 đội. Phương án ra ở DE_XUAT trong ≤ 10 giây [Mục tiêu]; thiếu đội thì P1 trước.

    Bốn P1 tám người lấp đầy bốn ca nô sức chứa 8, nên bốn P2 ở sát căn cứ (U 57–60) không còn chỗ, và P3 không bao giờ
    vào phương án (không có lệnh, cũng không nằm trong danh sách chưa có đội). Thời gian đo trên một lần gọi bộ giải
    thật (VROOM, không phải phương án dự phòng)."""
    import time

    teams = [TEAM.model_copy(update={"team_id": f"t{k}", "lat": 12.95 - 0.02 * k}) for k in range(4)]
    p1s = [_inc("P1", 12.80 + 0.01 * k, 109.20, people=8) for k in range(4)]
    p2s = [_with(_inc("P2", 12.94, 109.27 - 0.005 * k, people=4), urgency=60 - k) for k in range(4)]
    p3s = [_with(_inc("P3", 12.93, 109.26, people=2), urgency=20) for _ in range(2)]
    t0 = time.perf_counter()
    plan = plan_dispatch([*p2s, *p3s, *p1s], teams, T0)
    elapsed = time.perf_counter() - t0
    assert plan.solver == "vroom"
    assert plan.status == "DE_XUAT"
    assert elapsed <= 10.0  # [Mục tiêu] của AC-F14-01
    served = {a.incident_id for a in plan.assignments}
    assert served == {i.incident_id for i in p1s}
    assert set(plan.unassigned) == {i.incident_id for i in p2s}
    assert not {i.incident_id for i in p3s} & (served | set(plan.unassigned))


def test_low_credibility_p1_still_first():
    """AC-F14-08 (khóa hành vi): độ tin cậy thấp không đẩy P1 xuống sau một P2 đã xác nhận ở gần hơn.

    P1 chỉ có một người báo, gọi lại chưa liên lạc được; P2 có ba nguồn độc lập, đã gọi lại xác nhận, nằm sát căn cứ.
    Một đội, chỉ đủ chỗ cho một trong hai. Bộ giải không đọc độ tin cậy (cả ở sự vụ lẫn ở quyết định xếp mức)."""
    from cuunan.domain.enums import CallbackResult, EvidenceType
    from cuunan.domain.models import EvidenceItem

    def callback(result: CallbackResult) -> EvidenceItem:
        return EvidenceItem(
            type=EvidenceType.GOI_LAI, detail="gọi lại", source="truc_xa", at=T0, callback_result=result
        )

    p1 = _with(_inc("P1", 12.80, 109.20, people=6), credibility=0.05)
    p1.credibility, p1.independent_sources = 0.05, 1
    p1.evidence = [callback(CallbackResult.CHUA_LIEN_LAC_DUOC)]
    p2 = _with(_inc("P2", 12.949, 109.27, people=6), credibility=0.95, urgency=60)
    p2.credibility, p2.independent_sources = 0.95, 3
    p2.evidence = [callback(CallbackResult.XAC_NHAN)]
    team = TEAM.model_copy(update={"capacity": 8})
    plan = plan_dispatch([p2, p1], [team], T0)
    assert plan.solver == "vroom"
    assert [a.incident_id for a in plan.assignments] == [p1.incident_id]
    assert plan.unassigned == [p2.incident_id]
    greedy = _solve_greedy([p2, p1], [team], T0)  # phương án dự phòng cũng vậy
    assert [a.incident_id for a in greedy.assignments] == [p1.incident_id]
    assert p1.triage is not None
    assert p1.triage.category == Priority.P1  # điều động không đổi mức (AG4)


def _served(plan: DispatchPlan) -> dict[str, tuple[str, float]]:
    return {a.incident_id: (a.team_id, a.eta_minutes) for a in plan.assignments}


def test_two_p2_next_to_the_team_never_displace_one_far_p1():
    """Rà soát: P1=100 nhỏ hơn tổng hai P2 (U=60) nên VROOM bỏ P1. Ưu tiên phải theo tầng, không cộng dồn."""
    p1 = _inc("P1", 12.80, 109.20, people=8, urgency=61)
    p2a = _inc("P2", 12.951, 109.27, people=4, urgency=60)
    p2b = _inc("P2", 12.949, 109.27, people=4, urgency=60)
    plan = plan_dispatch([p2a, p2b, p1], [TEAM], T0)  # ca nô sức chứa 8, đậu ngay cạnh hai P2
    assert plan.solver == "vroom"
    assert set(_served(plan)) == {p1.incident_id}
    assert set(plan.unassigned) == {p2a.incident_id, p2b.incident_id}


def test_p2_only_gets_what_is_left_after_p1_and_its_eta_counts_the_p1_trip():
    """P2 chỉ nhận phần sức chứa và số việc còn lại; ETA của P2 tính sau khi xong P1 trên cùng đội."""
    p1 = _inc("P1", 12.85, 109.22, people=5)
    near = _inc("P2", 12.949, 109.27, people=3, urgency=90)
    too_big = _inc("P2", 12.948, 109.27, people=4, urgency=99)
    plan = plan_dispatch([too_big, near, p1], [TEAM], T0)
    served = _served(plan)
    assert set(served) == {p1.incident_id, near.incident_id}
    assert plan.unassigned == [too_big.incident_id]
    assert served[near.incident_id][1] > served[p1.incident_id][1] + 15  # 15 phút đưa người lên xuồng ở P1


def test_p1_outcome_never_depends_on_which_p2_are_waiting():
    """Thứ tự từ điển: thêm hay bớt P2 không bao giờ đổi việc P1 nào được giao, giao đội nào, ETA bao nhiêu."""
    rng = random.Random(20261212)
    for _ in range(12):
        teams = [
            TEAM.model_copy(
                update={
                    "team_id": f"t{k}",
                    "mode": rng.choice(list(TeamMode)),
                    "capacity": rng.randint(2, 8),
                    "lat": 12.95 + rng.uniform(-0.05, 0.05),
                    "lon": 109.27 + rng.uniform(-0.05, 0.05),
                }
            )
            for k in range(rng.randint(1, 3))
        ]

        def point() -> tuple[float, float]:
            return 12.90 + rng.uniform(-0.08, 0.08), 109.25 + rng.uniform(-0.05, 0.05)

        p1s = [_inc("P1", *point(), people=rng.randint(1, 8), urgency=rng.randint(60, 100)) for _ in range(4)]
        p2s = [_inc("P2", *point(), people=rng.randint(1, 8), urgency=rng.randint(40, 99)) for _ in range(6)]
        alone = plan_dispatch(p1s, teams, T0)
        mixed = plan_dispatch(p2s + p1s, teams, T0)
        p1_ids = {i.incident_id for i in p1s}
        assert {k: v for k, v in _served(mixed).items() if k in p1_ids} == _served(alone)
        assert set(mixed.unassigned) & p1_ids == set(alone.unassigned)


def test_vroom_plan_is_deterministic():
    incs = [_inc("P1", 12.85 + k * 0.01, 109.22, people=2) for k in range(3)]
    incs += [_inc("P2", 12.93 + k * 0.004, 109.26, people=2, urgency=40 + k) for k in range(5)]
    teams = [TEAM, TEAM.model_copy(update={"team_id": "t2", "mode": TeamMode.DUONG_BO, "lat": 12.90})]
    first = plan_dispatch(incs, teams, T0)
    for _ in range(4):
        again = plan_dispatch(incs, teams, T0)
        assert [a.model_dump() for a in again.assignments] == [a.model_dump() for a in first.assignments]
        assert again.unassigned == first.unassigned
