"""Điều động (tầng L2): SOLVER quyết phân công, LLM không chọn đội (bất biến 2).

GĐ0 dùng VROOM (pyvroom, BSD-2) trên ma trận thời gian ƯỚC LƯỢNG từ khoảng cách đường chim bay
× hệ số đường vòng ÷ tốc độ theo phương tiện; ghi rõ trong ``closures_snapshot``. GĐ1 thay bằng
ma trận OSRM và Valhalla ``exclude_polygons`` để tránh đường ngập (ADR-0004).
Kế hoạch luôn ra ở trạng thái ``DE_XUAT``; chỉ người chỉ huy chuyển sang ``DA_DUYET`` (I1). Kế hoạch không có
phân công nào được ``CommandCenter.step_propose`` lưu thẳng ở ``KHONG_CO_LENH`` (hợp đồng C7).

Mức ưu tiên là thứ tự TỪ ĐIỂN, không cộng dồn. VROOM tối đa hóa TỔNG ``priority`` của các việc được giao,
nên nếu giải chung một lần thì hai P2 (U=60) thắng một P1 (100). Vì vậy solver giải theo TẦNG: tầng P1
trước với mọi đội rảnh; tầng P2 sau, chỉ với phần còn lại của mỗi đội (điểm xuất phát là việc P1 cuối,
sức chứa và số việc còn lại, ETA cộng tiếp từ lúc xong P1). Mỗi tầng không đụng tới kết quả của tầng trên,
nên thêm hay bớt P2 không bao giờ đổi việc P1 nào được giao, giao đội nào, hay ETA của nó. Trong một tầng,
``priority`` = U (0–100) như ADR-0004. P3 không được điều động.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import datetime
from importlib.metadata import version as _pkg_version
from typing import Any

from cuunan.domain.enums import LocationResolution, Priority, TeamMode, TeamStatus
from cuunan.domain.models import Assignment, DispatchPlan, Incident, Team
from cuunan.geo.coords import haversine_m

log = logging.getLogger(__name__)

SPEED_KMH = {TeamMode.CA_NO: 12.0, TeamMode.DUONG_BO: 20.0, TeamMode.DI_BO: 3.5}
DETOUR = 1.4
SERVICE_S = 15 * 60  # thời gian đưa người lên xuồng/xe tại mỗi điểm
MAX_TASKS = 3  # số sự vụ tối đa một đội nhận trong một phương án
MATRIX_NOTE = "uoc-luong-duong-chim-bay-x1.4 (chua co OSRM/vung ngap)"
TIERS: tuple[Priority, ...] = (Priority.P1, Priority.P2)  # thứ tự giải; tầng trên luôn giải trước
_ELIGIBLE = set(TIERS)


def _travel_s(a: tuple[float, float], b: tuple[float, float], mode: TeamMode) -> int:
    km = haversine_m(a[0], a[1], b[0], b[1]) / 1000.0 * DETOUR
    return int(km / SPEED_KMH[mode] * 3600)


def eligible(incidents: list[Incident]) -> list[Incident]:
    return [
        i
        for i in incidents
        if i.triage is not None
        and i.triage.category in _ELIGIBLE
        and i.location.lat is not None
        and i.location.resolution != LocationResolution.KHONG_RO
        and i.location.in_area is not False  # ngoài địa bàn: chờ người xác minh, không điều đội
        and i.assigned_team_id is None
    ]


def _tier(i: Incident) -> int:
    assert i.triage is not None
    return TIERS.index(i.triage.category)


def _priority(i: Incident) -> int:
    """``priority`` của VROOM TRONG một tầng: U làm tròn, kẹp vào 0–100."""
    assert i.triage is not None
    return max(0, min(100, round(i.triage.urgency)))


def plan_dispatch(incidents: list[Incident], teams: list[Team], now: datetime) -> DispatchPlan:
    jobs = eligible(incidents)
    free = [t for t in teams if t.status == TeamStatus.SAN_SANG]
    if not jobs or not free:
        return DispatchPlan(
            solver="greedy",
            solver_version="none",
            assignments=[],
            unassigned=[i.incident_id for i in jobs],
            created_at=now,
            closures_snapshot=MATRIX_NOTE,
        )
    try:
        return _solve_vroom(jobs, free, now)
    except Exception:  # VROOM lỗi thì vẫn phải có phương án: rơi về greedy, có ghi log
        log.exception("VROOM lỗi, dùng phương án greedy")
        return _solve_greedy(jobs, free, now)


@dataclass
class _Leg:
    """Phần còn lại của một đội sau các tầng đã giải."""

    team: Team
    at: int  # chỉ số điểm trong ma trận: vị trí đội, hoặc việc cuối đã nhận
    free_at_s: int = 0  # giây kể từ lúc đề xuất tới khi đội xong việc cuối
    load: int = 0  # số người đã nhận lên
    tasks: int = 0

    def has_room(self) -> bool:
        return self.tasks < MAX_TASKS and self.load < self.team.capacity


def _solve_vroom(jobs: list[Incident], teams: list[Team], now: datetime) -> DispatchPlan:
    import numpy as np

    points: list[tuple[float, float]] = [(t.lat, t.lon) for t in teams] + [
        (i.location.lat, i.location.lon)  # type: ignore[misc]
        for i in jobs
    ]
    # dtype C "unsigned int": trên Windows numpy "uint32" mang mã kiểu 'L' và bị pybind11 từ chối
    # ("Incompatible buffer format"). Mỗi tầng dựng _vroom.Matrix mới từ mảng này (xem _solve_tier).
    matrices = {
        mode: np.asarray([[_travel_s(a, b, mode) for b in points] for a in points], dtype=np.uintc)
        for mode in sorted({t.mode for t in teams})
    }
    # Sự vụ đông hơn mọi đội vẫn được xét: coi như lấp đầy một đội (đội quay lại chở tiếp).
    max_people = max(t.capacity for t in teams)
    legs = [_Leg(team=t, at=k) for k, t in enumerate(teams)]
    assignments: list[Assignment] = []
    for tier in range(len(TIERS)):
        tier_jobs = [(len(teams) + j, inc) for j, inc in enumerate(jobs) if _tier(inc) == tier]
        open_legs = [leg for leg in legs if leg.has_room()]
        if tier_jobs and open_legs:
            assignments += _solve_tier(tier_jobs, open_legs, matrices, max_people)
    served = {a.incident_id for a in assignments}
    return DispatchPlan(
        solver="vroom",
        solver_version=f"pyvroom-{_pkg_version('pyvroom')}",
        assignments=assignments,
        unassigned=[i.incident_id for i in jobs if i.incident_id not in served],
        created_at=now,
        closures_snapshot=MATRIX_NOTE,
    )


def _solve_tier(
    tier_jobs: list[tuple[int, Incident]], legs: list[_Leg], matrices: dict[TeamMode, Any], max_people: int
) -> list[Assignment]:
    """Một bài toán VROOM cho một tầng; cập nhật ``legs`` để tầng sau chỉ dùng phần còn lại."""
    import vroom
    from vroom import _vroom

    problem = vroom.Input()
    for mode in sorted({leg.team.mode for leg in legs}):
        # Mỗi bài toán một _vroom.Matrix mới: truyền lại Matrix đã dùng làm sập tiến trình (access violation).
        problem.set_durations_matrix(profile=mode.value, matrix_input=_vroom.Matrix(matrices[mode]))
    for k, leg in enumerate(legs):
        problem.add_vehicle(
            vroom.Vehicle(
                id=k,
                start=leg.at,
                profile=leg.team.mode.value,
                capacity=[leg.team.capacity - leg.load],
                max_tasks=MAX_TASKS - leg.tasks,
                description=leg.team.team_id,
            )
        )
    people: list[int] = []
    for j, (point, inc) in enumerate(tier_jobs):
        people.append(min(inc.people_count or 1, max_people))
        problem.add_job(
            vroom.Job(
                id=j,
                location=point,
                default_service=SERVICE_S,
                pickup=vroom.Amount([people[j]]),
                priority=_priority(inc),
                description=inc.incident_id,
            )
        )
    sol = problem.solve(exploration_level=5, nb_threads=2)
    assignments: list[Assignment] = []
    ends: dict[int, int] = {}
    for row in sol.routes.itertuples(index=False):  # theo thứ tự tuyến của từng đội
        row: Any = row  # namedtuple động của pandas: vehicle_id, type, arrival, id, ...
        k = int(row.vehicle_id)
        leg = legs[k]
        if row.type == "end":
            ends[k] = leg.free_at_s + int(row.arrival)
        if row.type != "job":
            continue
        j = int(row.id)
        point, inc = tier_jobs[j]
        assignments.append(
            Assignment(
                incident_id=inc.incident_id,
                team_id=leg.team.team_id,
                mode=leg.team.mode,
                eta_minutes=max(round((leg.free_at_s + float(row.arrival)) / 60.0, 1), 1.0),
            )
        )
        leg.at = point
        leg.load += people[j]
        leg.tasks += 1
    for k, end_s in ends.items():
        legs[k].free_at_s = end_s
    return assignments


def _solve_greedy(jobs: list[Incident], teams: list[Team], now: datetime) -> DispatchPlan:
    order = sorted(jobs, key=lambda i: (_tier(i), -_priority(i)))  # P1 luôn trước mọi P2
    free = list(teams)
    assignments: list[Assignment] = []
    unassigned: list[str] = []
    for inc in order:
        if not free:
            unassigned.append(inc.incident_id)
            continue
        dest = (inc.location.lat or 0.0, inc.location.lon or 0.0)
        best = min(free, key=lambda t: _travel_s((t.lat, t.lon), dest, t.mode))
        free.remove(best)
        eta = _travel_s((best.lat, best.lon), dest, best.mode) / 60.0
        assignments.append(
            Assignment(
                incident_id=inc.incident_id,
                team_id=best.team_id,
                mode=best.mode,
                eta_minutes=max(round(eta, 1), 1.0),
            )
        )
    return DispatchPlan(
        solver="greedy",
        solver_version="greedy-v1",
        assignments=assignments,
        unassigned=unassigned,
        created_at=now,
        closures_snapshot=MATRIX_NOTE,
    )
