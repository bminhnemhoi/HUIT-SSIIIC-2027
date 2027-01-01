"""F14 ``research.md`` quyết định 6 (FR-002, AC-F14-01) và F23 T044: phương án theo giờ tới nơi, tất định.

Bài toán ngẫu nhiên dùng lưới điểm thưa để có nhiều trường hợp hòa. Mọi dữ liệu là tổng hợp.
"""

from __future__ import annotations

import random
from collections import Counter
from datetime import timedelta
from functools import cache
from itertools import permutations, product
from pathlib import Path

import numpy as np
import pytest

from cuunan.dispatch import plan_dispatch, solver
from cuunan.dispatch.arrival import CHAIN, MAX_WORK, SERVICE_S, Crew, Need, _Board, improve
from cuunan.dispatch.flood import FloodRouting, Leg, prefetch_routes
from cuunan.dispatch.skills import load_skill_table
from cuunan.dispatch.solver import MAX_TASKS
from cuunan.domain.enums import Hazard, Priority, TeamMode, TeamStatus, Vulnerable
from cuunan.domain.models import Team
from cuunan.geo.closures import snapshot
from cuunan.replay import routing_compare as rc
from cuunan.replay.road_graph import RoadGraphRouter
from tests.conftest import T0
from tests.test_dispatch import TEAM, _inc
from tests.test_dispatch_perf import _scene
from tests.test_flood_routing import WALL, _layer

ROOT = Path(__file__).resolve().parents[2]
SKILLS = load_skill_table(ROOT / "data" / "reference" / "dispatch_skills.json")
SEEDS = range(40)  # số bài toán ngẫu nhiên của mỗi tính chất


def _problem(seed: int):
    """Sự vụ, đội và tham số của một bài toán nhỏ: có người đông hơn xuồng, kỹ năng, vùng ngập, đội từng báo không tới."""
    rng = random.Random(seed)
    grid = [(12.85 + 0.05 * a, 109.10 + 0.05 * b) for a, b in product(range(4), range(4))]
    incs = []
    for n in range(rng.randint(2, 10)):
        p1 = rng.random() < 0.5
        inc = _inc(
            "P1" if p1 else "P2",
            *rng.choice(grid),
            people=rng.choice([None, 1, 2, 3, 5, 12]),
            urgency=rng.choice([70, 90] if p1 else [30, 50]),
        )
        inc.incident_id = f"inc-{n:02d}"
        inc.hazards = rng.sample([Hazard.NUOC_DANG, Hazard.MAC_KET, Hazard.SAT_LO], rng.randint(0, 2))
        inc.vulnerable = rng.sample([Vulnerable.TRE_SO_SINH, Vulnerable.NGUOI_GIA], rng.randint(0, 1))
        incs.append(inc)
    skills = ["cuu_nan_duong_thuy", "xe_loi_nuoc", "xu_ly_sat_lo", "so_cap_cuu", "tiep_te"]
    teams = []
    for n in range(rng.randint(1, 6)):
        lat, lon = rng.choice(grid)
        teams.append(
            Team(
                team_id=f"doi-{n}",
                name=f"Đội tổng hợp {n}",
                mode=rng.choice(list(TeamMode)),
                capacity=rng.choice([2, 4, 8]),
                skills=rng.sample(skills, rng.randint(2, 5)),
                lat=lat,
                lon=lon,
                status=TeamStatus.SAN_SANG if rng.random() < 0.9 else TeamStatus.DANG_LAM_NHIEM_VU,
            )
        )
    pairs = [(t.team_id, i.incident_id) for t in teams for i in incs]
    options = {
        "failed": frozenset(p for p in pairs if rng.random() < 0.08),
        "max_km": rng.choice([15.0, 80.0]),
    }
    if rng.random() < 0.5:
        options["skills"] = SKILLS
    if rng.random() < 0.5:
        # Như ``prefetch_routes``: hỏi một lần cho mỗi cặp điểm, nên hai sự vụ cùng chỗ có cùng tuyến.
        answers = {}
        legs, cut = {}, set()
        for t, i in product(teams, incs):
            if t.mode != TeamMode.DUONG_BO:
                continue
            ends = ((t.lat, t.lon), (i.location.lat, i.location.lon))
            if ends not in answers:
                answers[ends] = (
                    None if rng.random() < 0.15 else (rng.choice([5, 10, 20, 40]), rng.random() < 0.3)
                )
            if answers[ends] is None:
                cut.add((t.team_id, i.incident_id))
                continue
            minutes, at_edge = answers[ends]
            legs[t.team_id, i.incident_id] = Leg(
                60 * minutes, "tranh_ngap", coords=ends, meters=1000.0, access_point_only=at_edge
            )
        layer = _layer(WALL)
        options["flood"] = FloodRouting(layer, snapshot(layer), "thu", legs, frozenset(cut))
    return incs, teams, options


def _dump(plan) -> dict:
    """Phần của phương án mà người đọc thấy; bỏ mã phương án (và mã tuyến chứa nó) vì mỗi lần lập là một mã mới."""
    out = plan.model_dump(mode="json", exclude={"plan_id", "unassigned"})
    for order in (*out["assignments"], *out["support_assignments"]):
        order.pop("route_ref")
    return out | {"unassigned": sorted(plan.unassigned)}


def _tiers(incs) -> dict[str, str]:
    return {i.incident_id: i.triage.category.value for i in incs}


# --- kết quả của P1 không đọc P2 (FR-001, AC-F14-01)
@pytest.mark.parametrize(
    "seed", [*SEEDS, 1160]
)  # 1160: ca từng lệch, vì phần lẻ phá hòa của P1 tính trên cả điểm của P2
def test_p1_orders_do_not_depend_on_p2(seed):
    incs, teams, options = _problem(seed)
    tier = _tiers(incs)
    whole = plan_dispatch(incs, teams, T0, **options)
    alone = plan_dispatch([i for i in incs if tier[i.incident_id] == "P1"], teams, T0, **options)

    def orders(plan):
        return [
            (a.team_id, a.incident_id, a.eta_minutes) for a in plan.assignments if tier[a.incident_id] == "P1"
        ]

    assert orders(whole) == orders(alone)


# --- không đội nào vượt luật của nó; mỗi sự vụ có lệnh hoặc có đúng một lý do
@pytest.mark.parametrize("fallback", [False, True], ids=["vroom", "du-phong"])
@pytest.mark.parametrize("seed", SEEDS)
def test_every_team_keeps_its_rules_and_no_incident_is_lost(monkeypatch, seed, fallback):
    if fallback:
        monkeypatch.setattr(solver, "_solve_vroom", lambda *_: 1 / 0)
    incs, teams, options = _problem(seed)
    flood = options.get("flood")
    plan = plan_dispatch(incs, teams, T0, **options)
    team_of, inc_of = {t.team_id: t for t in teams}, {i.incident_id: i for i in incs}

    served = [a.incident_id for a in plan.assignments]
    assert len(served) == len(set(served))
    assert sorted([*served, *plan.unassigned]) == sorted(inc_of)
    assert set(plan.unassigned_reasons) == set(plan.unassigned)

    for tid, tasks in Counter(a.team_id for a in plan.assignments).items():
        team = team_of[tid]
        load = sum(inc_of[a.incident_id].people_count or 1 for a in plan.assignments if a.team_id == tid)
        one_stop = plan.solver == "greedy" or (flood is not None and team.mode == TeamMode.DUONG_BO)
        assert tasks <= (1 if one_stop else MAX_TASKS)
        assert load <= team.capacity or tasks == 1
    main = {a.team_id for a in plan.assignments}
    helpers = [a.team_id for a in plan.support_assignments]
    assert len(helpers) == len(set(helpers))
    assert not main & set(helpers)
    for a in (*plan.assignments, *plan.support_assignments):
        team, inc = team_of[a.team_id], inc_of[a.incident_id]
        assert team.status == TeamStatus.SAN_SANG
        assert solver._within(team, inc, options["max_km"])
        assert "skills" not in options or SKILLS.qualified(team, inc)
        assert flood is None or (a.team_id, a.incident_id) not in flood.unreachable


@pytest.mark.parametrize("fallback", [False, True], ids=["vroom", "du-phong"])
@pytest.mark.parametrize("seed", range(80))
def test_no_p2_sits_where_a_waiting_p1_could_go(monkeypatch, seed, fallback):
    """P1 chưa có đội: bỏ hết P2 của một đội ra thì đội đó vẫn không nhận được P1 này."""
    if fallback:
        monkeypatch.setattr(solver, "_solve_vroom", lambda *_: 1 / 0)
    incs, teams, options = _problem(seed)
    flood, tier, inc_of = options.get("flood"), _tiers(incs), {i.incident_id: i for i in incs}
    plan = plan_dispatch(incs, teams, T0, **options)
    for iid in (i for i in plan.unassigned if tier[i] == "P1"):
        for team in (t for t in teams if t.status == TeamStatus.SAN_SANG):
            pair = (team.team_id, iid)
            if (
                not solver._within(team, inc_of[iid], options["max_km"])
                or ("skills" in options and not SKILLS.qualified(team, inc_of[iid]))
                or (flood is not None and pair in flood.unreachable)
            ):
                continue
            urgent = [
                a.incident_id
                for a in plan.assignments
                if a.team_id == team.team_id and tier[a.incident_id] == "P1"
            ]
            assert urgent  # đội đi được cho P1 này mà không chở P1 nào thì phải nhận nó
            one_stop = plan.solver == "greedy" or (flood is not None and team.mode == TeamMode.DUONG_BO)
            load = sum(inc_of[i].people_count or 1 for i in [*urgent, iid])
            assert one_stop or len(urgent) == MAX_TASKS or load > team.capacity


# --- cùng đầu vào thì cùng phương án (FR-002)
@pytest.mark.parametrize("seed", range(8))
def test_forty_runs_and_any_input_order_give_one_plan(seed):
    incs, teams, options = _problem(seed)
    first = _dump(plan_dispatch(incs, teams, T0, **options))
    rng = random.Random(seed)
    for run in range(40):
        rows, crew = list(incs), list(teams)
        if run % 2:
            rng.shuffle(rows)
            rng.shuffle(crew)
        assert _dump(plan_dispatch(rows, crew, T0, **options)) == first


@pytest.mark.parametrize("seed", range(4))
def test_random_incident_ids_do_not_change_the_plan(seed):
    """Mã sự vụ sinh ngẫu nhiên mỗi lần phát lại: cùng sự vụ và cùng đội thì vẫn phải ra cùng một phương án."""
    incs, teams, options = _problem(seed)
    incs = [
        i.model_copy(update={"first_reported_at": i.first_reported_at + timedelta(seconds=k)})
        for k, i in enumerate(incs)
    ]
    options = {
        k: v for k, v in options.items() if k not in {"flood", "failed", "held_off"}
    }  # ba thứ này ghi theo mã

    def orders(rng: random.Random) -> list[tuple[int, str, float]]:
        new = {i.incident_id: f"inc-{rng.getrandbits(40):010x}" for i in incs}
        back = {code: k for k, code in enumerate(new.values())}
        rows = [i.model_copy(update={"incident_id": new[i.incident_id]}) for i in incs]
        plan = plan_dispatch(rows, teams, T0, **options)
        return sorted((back[a.incident_id], a.team_id, a.eta_minutes) for a in plan.assignments)

    assert len({str(orders(random.Random(n))) for n in range(12)}) == 1


def test_large_queue_uses_vroom_and_repeats():
    """200 sự vụ, 50 đội: chi phí có phần lẻ phá hòa vẫn trong giới hạn của VROOM, và giải lại không đổi."""
    incs, teams = _scene(7, 200, 50)
    first = plan_dispatch(incs, teams, T0, skills=SKILLS)
    assert first.solver == "vroom"
    assert _dump(plan_dispatch(incs[::-1], teams[::-1], T0, skills=SKILLS)) == _dump(first)


def test_equal_roads_get_different_fractions_below_one_second():
    """Phần lẻ phá hòa của VROOM: khác nhau giữa các cặp điểm, mỗi phần nhỏ hơn một giây, tổng không tràn."""
    durations = np.full((20, 20), 600, dtype=np.int64)
    costs = solver._costs(durations, 20)
    assert ((costs >= 600 * solver.TIE_SCALE) & (costs < 601 * solver.TIE_SCALE)).all()
    assert len(np.unique(costs)) > 200
    large = solver._costs(durations * 200, 5000)
    assert int(large.max()) * 5000 <= solver.MAX_COST


@cache
def _flooded(code: str):
    suite = rc.load_suite(ROOT / "eval" / "routing" / "kich-ban-duong-ngap.yaml")
    [scene] = [s for s in suite.scenes if s.code == code]
    router = RoadGraphRouter.load(suite.network_path)
    return scene, prefetch_routes(router, scene.layer, scene.teams, scene.incidents)


@pytest.mark.parametrize("code", ["R14", "R22", "R25", "R28", "R34"])
def test_scenarios_that_used_to_flip_give_one_plan(code):
    """F23 T044: năm kịch bản mà VROOM từng trả về một trong hai phương án cùng chi phí."""
    scene, flood = _flooded(code)
    plans = {str(rc.solver_orders(scene, SKILLS, flood)[0]) for _ in range(40)}
    assert len(plans) == 1


@pytest.mark.parametrize("code", ["R14", "R22", "R25", "R28", "R34"])
def test_same_plan_whatever_vroom_returns(monkeypatch, code):
    """Thay phương án khởi đầu bằng phương án khác hẳn: bước sửa vẫn về cùng một phương án."""
    scene, flood = _flooded(code)
    want = rc.solver_orders(scene, SKILLS, flood)[0]
    for other in (solver._start_nearest, lambda _p, _jobs, legs, _s: [[] for _ in legs]):
        monkeypatch.setattr(solver, "_solve_vroom", other)
        assert rc.solver_orders(scene, SKILLS, flood)[0] == want


# --- mục tiêu
def test_boat_goes_to_the_p1_the_car_cannot_reach():
    """Kịch bản T07: trước đây ca nô đi P2, còn xe tới mép nước được tính như đã tới P1."""
    scene, flood = _flooded("T07")
    plan = plan_dispatch(scene.incidents, scene.teams, rc.NOW, skills=SKILLS, flood=flood)
    tier, mode = _tiers(scene.incidents), {t.team_id: t.mode for t in scene.teams}
    [p1] = [a for a in plan.assignments if tier[a.incident_id] == "P1"]
    assert mode[p1.team_id] == TeamMode.CA_NO
    assert not p1.access_point_only


def test_car_still_goes_to_the_edge_when_there_is_no_boat():
    scene, flood = _flooded("T07")
    cars = [t for t in scene.teams if t.mode == TeamMode.DUONG_BO]
    plan = plan_dispatch(scene.incidents, cars, rc.NOW, flood=flood)
    tier = _tiers(scene.incidents)
    assert [a.access_point_only for a in plan.assignments if tier[a.incident_id] == "P1"] == [True]


def test_most_urgent_p1_is_visited_first_when_the_trip_allows():
    """Một ca nô, hai P1 cách đều hai phía: ghé P1 khẩn cấp hơn trước dù mã của nó đứng sau."""
    calm, urgent = _inc("P1", 12.90, 109.27, urgency=61), _inc("P1", 13.00, 109.27, urgency=99)
    calm.incident_id, urgent.incident_id = "inc-a", "inc-b"
    plan = plan_dispatch([calm, urgent], [TEAM], T0)
    assert [a.incident_id for a in plan.assignments] == ["inc-b", "inc-a"]


def test_oversized_p2_gets_the_team_that_cannot_help_the_p1():
    """P1 thiếu chỗ và không đội nào khác giúp được nó: P2 đông người không phải chờ khi còn đội rảnh."""
    near = TEAM.model_copy(update={"team_id": "gan-p1", "capacity": 4})
    far = TEAM.model_copy(update={"team_id": "xa", "capacity": 4, "lat": 12.50})
    p1, p2 = _inc("P1", 12.95, 109.27, people=9), _inc("P2", 12.50, 109.27, people=6)
    plan = plan_dispatch([p2, p1], [near, far], T0, max_km=15)
    assert {a.incident_id: a.team_id for a in plan.assignments} == {
        p1.incident_id: "gan-p1",
        p2.incident_id: "xa",
    }


# --- bước sửa: không bao giờ kém phương án khởi đầu; bài toán nhỏ thì tới tối ưu hoặc rất gần
def _small(seed: int) -> tuple[list[Need], list[Crew], list[list[int]]]:
    rng = random.Random(seed)
    n, m = rng.randint(1, 5), rng.randint(1, 3)
    needs = [Need(people=rng.randint(1, 6), urgency=rng.randint(1, 100)) for _ in range(n)]
    between = [[0 if a == b else 60 * rng.randint(1, 40) for b in range(n)] for a in range(n)]
    crews = []
    for _ in range(m):
        allowed = frozenset(j for j in range(n) if rng.random() < 0.8)
        crews.append(
            Crew(
                free_at_s=60 * rng.choice([0, 0, 25]),
                seats=rng.randint(1, 8),
                stops=rng.choice([1, 3]),
                idle=rng.random() < 0.7,
                first=[60 * rng.randint(1, 40) for _ in range(n)],
                between=between,
                allowed=allowed,
                favoured=frozenset(j for j in allowed if rng.random() < 0.7),
                short=frozenset(j for j in allowed if rng.random() < 0.2),
            )
        )
    start: list[list[int]] = [[] for _ in crews]
    for j in rng.sample(range(n), n):
        t = rng.randrange(m + 1)
        if t < m:
            start[t].append(j)
    return needs, crews, start


def _score(needs: list[Need], crews: list[Crew], trips) -> tuple[int, ...] | None:
    """Danh sách mục tiêu của quyết định 6 viết thẳng, không gói vào một số. ``None``: phương án sai luật."""
    short = extra = unseated = waited = 0
    left = {j: x.urgency for j, x in enumerate(needs)}
    lost = set(left)
    owner = [len(crews)] * len(needs)
    behind = 0
    for t, (crew, trip) in enumerate(zip(crews, trips, strict=True)):
        load = sum(needs[j].people for j in trip)
        if len(trip) > crew.stops or not crew.allowed >= set(trip):
            return None
        if load > crew.seats and not (crew.idle and len(trip) == 1):
            return None
        unseated += max(0, load - crew.seats)
        clock, at = crew.free_at_s, None
        for j in trip:
            clock += crew.first[j] if at is None else crew.between[at][j]
            waited += needs[j].urgency * clock
            clock, at = clock + SERVICE_S, j
            lost.discard(j)
            owner[j] = t
            extra += j not in crew.favoured
            if j in crew.short:
                short += 1
                behind += needs[j].urgency
    behind += sum(left[j] for j in lost)
    return (len(lost), short, behind, extra, unseated, waited, *owner)


def _best(needs: list[Need], crews: list[Crew]) -> tuple[int, ...]:
    scores = []
    for owner in product(range(len(crews) + 1), repeat=len(needs)):
        groups = [[j for j, t in enumerate(owner) if t == k] for k in range(len(crews))]
        for trips in product(*(permutations(g) for g in groups)):
            score = _score(needs, crews, trips)
            if score is not None:
                scores.append(score)
    return min(scores)


def test_search_never_ends_worse_than_the_start_and_is_nearly_always_optimal():
    missed = 0
    for seed in range(150):
        needs, crews, start = _small(seed)
        got = _score(needs, crews, improve(needs, crews, start))
        assert got is not None
        before = _score(needs, crews, start)
        assert before is None or got <= before
        best = _best(needs, crews)
        assert got >= best
        missed += got != best
    assert missed <= 5


def test_search_ends_only_where_no_move_helps():
    for seed in range(150):
        needs, crews, start = _small(seed)
        board = _Board(needs, crews, improve(needs, crews, start))
        board.deepen(CHAIN)
        assert not any(board.step(j) or board.one_for_two(j) for j in range(len(needs)))


def _crowd(n: int, m: int, *, equal: bool) -> tuple[list[Need], list[Crew]]:
    """Đội nào cũng tới được mọi sự vụ, chỗ không bao giờ là giới hạn: số bước có thể thử là lớn nhất."""
    rng = random.Random(n)
    needs = [Need(people=1, urgency=50 if equal else rng.randint(1, 100)) for _ in range(n)]
    between = [[0 if equal or a == b else 60 * rng.randint(1, 40) for b in range(n)] for a in range(n)]
    everyone = frozenset(range(n))
    crews = [
        Crew(
            free_at_s=0,
            seats=200,
            stops=MAX_TASKS,
            idle=True,
            first=[600 if equal else 60 * rng.randint(1, 40) for _ in range(n)],
            between=between,
            allowed=everyone,
            favoured=everyone,
            short=frozenset(),
        )
        for _ in range(m)
    ]
    return needs, crews


@pytest.mark.parametrize("equal", [True, False], ids=["giong-het-nhau", "khac-nhau"])
def test_work_is_bounded_on_the_largest_queue(monkeypatch, equal):
    """200 sự vụ, 50 đội, ai cũng tới được: số lần tính giá có trần, đếm bằng số chứ không bằng đồng hồ."""
    seen = []
    real = _Board._price
    monkeypatch.setattr(_Board, "_price", lambda *a: seen.append(1) or real(*a))
    needs, crews = _crowd(200, 50, equal=equal)
    trips = improve(needs, crews, [()] * len(crews))
    assert sum(map(len, trips)) == 50 * MAX_TASKS  # đội nào cũng kín việc
    assert len(seen) <= 1.3 * MAX_WORK


@pytest.mark.parametrize("budget", [0, 1, 40, 300])
def test_running_out_of_work_still_gives_a_valid_plan(budget):
    """Hết phần việc giữa chừng: phương án vẫn đúng luật, không kém phương án khởi đầu, và không sự vụ nào chờ khi còn đội
    nhận thêm được nó."""
    for seed in range(150):
        needs, crews, start = _small(seed)
        out = improve(needs, crews, start, budget)
        got, before = _score(needs, crews, out), _score(needs, crews, start)
        assert got is not None
        assert before is None or got <= before
        for j in set(range(len(needs))) - {j for trip in out for j in trip}:
            for t, trip in enumerate(out):
                more = [*out[:t], [*trip, j], *out[t + 1 :]]
                assert _score(needs, crews, more) is None


@pytest.mark.parametrize("seed", range(5))
def test_vroom_start_is_never_made_worse(monkeypatch, seed):
    real, seen = solver.improve, []

    def spy(needs, crews, start, budget):
        out = real(needs, crews, start, budget)
        seen.append((_Board(needs, crews, start).total(), _Board(needs, crews, out).total()))
        return out

    monkeypatch.setattr(solver, "improve", spy)
    plan_dispatch(*_scene(seed, 60, 15), T0, skills=SKILLS)
    assert len(seen) == len(solver.TIERS)
    assert all(after <= before for before, after in seen)


@pytest.mark.parametrize("seed", [*range(8), 13, 16, 27, 33])  # bốn số cuối từng dừng sớm một, hai bước
def test_unreached_incidents_leave_work_for_arrival_times(monkeypatch, seed):
    """Hàng chờ đông hơn số chỗ thì việc tìm đội cho sự vụ chưa ai tới có thể ăn hết phần việc. Vẫn phải còn phần cho giờ
    tới: phương án cuối không còn bước chuyển hay đổi chỗ đơn nào làm nó tốt hơn."""
    real, seen = solver.improve, []

    def spy(needs, crews, start, budget):
        out = real(needs, crews, start, budget)
        seen.append(_Board(needs, crews, out))
        return out

    monkeypatch.setattr(solver, "improve", spy)
    plan_dispatch(*_scene(seed, 60, 15), T0, skills=SKILLS)
    for board in seen:
        board.deepen(1)
        assert not any(board.step(j) for j in range(len(board.needs)))


def test_p1_category_is_the_only_tier_above_p2():
    assert solver.TIERS == (Priority.P1, Priority.P2)
