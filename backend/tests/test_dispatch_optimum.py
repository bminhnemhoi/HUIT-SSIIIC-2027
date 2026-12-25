"""F14 ``research.md`` quyết định 6: phương án so với tối ưu thật của danh sách mục tiêu, tính bằng cách khác.

Tối ưu tính thẳng từ sự vụ và đội bằng quy hoạch động trên tập con: không dùng bảng giá, cách đóng gói mục tiêu hay phép
sàng của bộ giải. Mỗi bậc được chấm riêng, bậc P2 tính trên phần còn lại sau đúng các lệnh P1 của phương án. Mọi dữ liệu là
tổng hợp.
"""

from __future__ import annotations

import random
from collections import Counter
from itertools import combinations, permutations

import pytest

from cuunan.dispatch import plan_dispatch
from cuunan.domain.enums import TeamMode, TeamStatus
from cuunan.domain.models import Team
from cuunan.geo.coords import haversine_m
from tests.conftest import T0
from tests.test_dispatch import _inc
from tests.test_dispatch_arrival import _problem

SERVICE = 15 * 60
SPEED_KMH = {TeamMode.CA_NO: 12.0, TeamMode.DUONG_BO: 20.0, TeamMode.DI_BO: 3.5}
LINES = ("chưa có đội", "không tới tận nơi", "U bị bỏ lại", "ngoài nhóm ưu tiên", "thiếu chỗ", "giờ tới")


def _drive(a, b, mode) -> int:
    return int(haversine_m(*a, *b) / 1000 * 1.4 / SPEED_KMH[mode] * 3600)


class _Case:
    """Bài toán đọc lại từ đầu vào, và phần còn lại của từng đội khi các lệnh được giao dần."""

    def __init__(self, incs, teams, options) -> None:
        self.inc = {i.incident_id: i for i in incs}
        self.team = {t.team_id: t for t in teams if t.status == TeamStatus.SAN_SANG}
        self.failed, self.flood = options.get("failed", frozenset()), options.get("flood")
        self.level = {i.incident_id: i.triage.category.value for i in incs}
        skills, reach = options.get("skills"), options.get("max_km", 80.0) * 1000
        self.allowed: dict[str, set[str]] = {}
        self.preferred: dict[str, set[str]] = {}
        for iid, inc in self.inc.items():
            able = [
                t
                for t in self.team.values()
                if haversine_m(t.lat, t.lon, *self.at(iid)) <= reach
                and not (self.flood and (t.team_id, iid) in self.flood.unreachable)
                and (skills is None or skills.qualified(t, inc))
            ]
            first = [t for t in able if (t.team_id, iid) not in self.failed] or able
            if skills is not None:
                first = [t for t in first if skills.favoured(t, inc)] or first
            self.allowed[iid] = {t.team_id for t in able}
            self.preferred[iid] = {t.team_id for t in first}
        self.done: dict[str, list[str]] = {t: [] for t in self.team}
        self.clock = dict.fromkeys(self.team, 0)
        self.eta: dict[str, int] = {}

    def at(self, iid):
        return self.inc[iid].location.lat, self.inc[iid].location.lon

    def people(self, iids) -> int:
        return sum(self.inc[i].people_count or 1 for i in iids)

    def urgency(self, iid) -> int:
        return max(1, min(100, round(self.inc[iid].triage.urgency)))

    def leg(self, tid, iid):
        return self.flood.legs.get((tid, iid)) if self.flood else None

    def travel(self, tid, before, iid) -> int:
        team = self.team[tid]
        if before is not None:
            return _drive(self.at(before), self.at(iid), team.mode)
        leg = self.leg(tid, iid)
        return leg.seconds if leg else _drive((team.lat, team.lon), self.at(iid), team.mode)

    def short(self, tid, iid) -> bool:
        leg = self.leg(tid, iid)
        return (tid, iid) in self.failed or bool(leg and leg.access_point_only)

    def cost(self, tid, trip):
        """Dòng 2 tới 6 của một đội khi đi thêm ``trip`` theo đúng thứ tự này; ``None``: trái luật."""
        done, team = self.done[tid], self.team[tid]
        most = 1 if self.flood and team.mode == TeamMode.DUONG_BO else 3
        room = team.capacity - self.people(done)
        extra = self.people(trip) - room
        if len(done) + len(trip) > most or room <= 0 or any(tid not in self.allowed[i] for i in trip):
            return None
        if extra > 0 and (done or len(trip) > 1):
            return None
        clock, before, waited = self.clock[tid], done[-1] if done else None, 0
        for iid in trip:
            clock += self.travel(tid, before, iid)
            waited += self.urgency(iid) * clock
            clock, before = clock + SERVICE, iid
        short = [i for i in trip if self.short(tid, i)]
        odd = sum(tid not in self.preferred[i] for i in trip)
        return len(short), sum(map(self.urgency, short)), odd, max(0, extra), waited

    def best(self, iids) -> tuple[int, ...]:
        """Giá trị tốt nhất của dòng 1 tới 6 cho một bậc, trên mọi cách chia sự vụ cho các đội."""
        bit = {iid: 1 << k for k, iid in enumerate(iids)}
        table = {0: (0, 0, 0, 0, 0)}
        for tid in self.team:
            trips = {}
            for size in (1, 2, 3):
                for group in combinations(iids, size):
                    found = [c for trip in permutations(group) if (c := self.cost(tid, trip)) is not None]
                    if found:
                        trips[sum(bit[i] for i in group)] = min(found)
            grown = dict(table)
            for held, so_far in table.items():
                for group, cost in trips.items():
                    if not held & group:
                        value = tuple(a + b for a, b in zip(so_far, cost, strict=True))
                        grown[held | group] = min(value, grown.get(held | group, value))
            table = grown
        return min(self.lines([i for i in iids if not held & bit[i]], v) for held, v in table.items())

    def lines(self, left, value) -> tuple[int, ...]:
        short, behind, *rest = value
        return (len(left), short, behind + sum(map(self.urgency, left)), *rest)

    def take(self, iids, orders) -> tuple[int, ...]:
        """Dòng 1 tới 6 của các lệnh thật ``{đội: [sự vụ theo thứ tự ghé]}``; các đội đi luôn các lệnh đó."""
        total = (0, 0, 0, 0, 0)
        for tid, trip in orders.items():
            cost = self.cost(tid, trip)
            assert cost is not None, f"đội {tid} trái luật: {trip}"
            total = tuple(a + b for a, b in zip(total, cost, strict=True))
            for iid in trip:
                before = self.done[tid][-1] if self.done[tid] else None
                self.eta[iid] = self.clock[tid] + self.travel(tid, before, iid)
                self.clock[tid] = self.eta[iid] + SERVICE
                self.done[tid].append(iid)
        served = {i for trip in orders.values() for i in trip}
        return self.lines([i for i in iids if i not in served], total)


def _tight(seed: int):
    """Nhiều P1, đội ít và vừa khít chỗ: loại bài mà sửa từng bước dễ kẹt."""
    rng = random.Random(seed)
    incs, urgent = [], rng.randint(2, 7)
    for n in range(urgent + rng.randint(0, 3)):
        p1 = n < urgent
        inc = _inc(
            "P1" if p1 else "P2",
            rng.uniform(12.85, 13.00),
            rng.uniform(109.10, 109.25),
            people=rng.choice([None, 1, 2, 3, 4, 5, 6]),
            urgency=rng.randint(60, 100) if p1 else rng.randint(20, 60),
        )
        inc.incident_id = f"inc-{n:02d}"
        incs.append(inc)
    teams = [
        Team(
            team_id=f"doi-{n}",
            name=f"Đội tổng hợp {n}",
            mode=rng.choice(list(TeamMode)),
            capacity=rng.choice([3, 4, 5, 6, 8, 10]),
            lat=rng.uniform(12.85, 13.00),
            lon=rng.uniform(109.10, 109.25),
        )
        for n in range(rng.randint(2, 4))
    ]
    pairs = [(t.team_id, i.incident_id) for t in teams for i in incs]
    failed = frozenset(p for p in pairs if rng.random() < 0.1)
    return incs, teams, {"failed": failed, "max_km": rng.choice([8.0, 12.0, 80.0])}


def _missed(case: _Case, plan) -> dict[str, int]:
    """Bậc → dòng đầu tiên kém tối ưu (0: đạt tối ưu cả sáu dòng). Kiểm luôn luật của từng đội và thứ tự bậc."""
    out = {}
    trips: dict[str, list] = {}
    for a in sorted(plan.assignments, key=lambda a: a.eta_minutes):
        trips.setdefault(a.team_id, []).append(a.incident_id)
    for trip in trips.values():
        levels = [case.level[i] for i in trip]
        assert levels == sorted(levels), "một đội ghé P2 trước P1"
    # P1 thiếu chỗ thì P2 đông người phải chờ đội hỗ trợ của P1: bậc P2 không còn là một bài toán riêng để chấm.
    split = any(a.capacity_warning or a.people_carried for a in plan.assignments)
    for level in ("P1", "P2"):
        iids = sorted(i for i, at in case.level.items() if at == level)
        orders = {t: mine for t, trip in trips.items() if (mine := [i for i in trip if i in iids])}
        best = case.best(iids) if level == "P1" or not split else None
        got = case.take(iids, orders)
        if best is not None:
            assert got >= best
            out[level] = next((k for k, (a, b) in enumerate(zip(got, best, strict=True), 1) if a != b), 0)
    for a in plan.assignments:
        if not a.people_carried and a.incident_id in case.eta:
            assert a.eta_minutes == pytest.approx(max(1, case.eta[a.incident_id] / 60), abs=0.1)
    return out


@pytest.mark.parametrize("make", [_problem, _tight], ids=["hon-hop", "khit-cho"])
def test_p1_is_never_left_waiting_when_the_optimum_serves_it(make):
    """Dòng 1 tới 3 của P1 phải đạt tối ưu trên mọi bài ở đây; các dòng dưới được lệch ở rất ít bài."""
    seen: Counter[str] = Counter()
    for seed in (*range(400), 843):  # 843: sự vụ phải nhường chỗ khẩn cấp hơn sự vụ được cứu
        incs, teams, options = make(seed)
        plan = plan_dispatch(incs, teams, T0, **options)
        for level, line in _missed(_Case(incs, teams, options), plan).items():
            seen[level] += 1
            if line:
                assert (level, line) not in {("P1", 1), ("P1", 2), ("P1", 3)}, (
                    f"hạt {seed}: {LINES[line - 1]}"
                )
                seen[f"{level} lệch"] += 1
    assert seen["P1"] > 300
    assert seen["P1 lệch"] + seen["P2 lệch"] <= 2
