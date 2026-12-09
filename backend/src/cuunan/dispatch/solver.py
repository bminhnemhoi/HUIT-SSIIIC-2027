"""Điều động (tầng L2): SOLVER quyết phân công, LLM không chọn đội (bất biến 2).

GĐ0 dùng VROOM (pyvroom, BSD-2) trên ma trận thời gian ƯỚC LƯỢNG từ khoảng cách đường chim bay
× hệ số đường vòng ÷ tốc độ theo phương tiện; ghi rõ trong ``closures_snapshot``. GĐ1 thay bằng
ma trận OSRM và Valhalla ``exclude_polygons`` để tránh đường ngập (ADR-0004).
Kế hoạch luôn ra ở trạng thái ``DE_XUAT``; chỉ người chỉ huy chuyển sang ``DA_DUYET`` (I1).
"""

from __future__ import annotations

import logging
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
MATRIX_NOTE = "uoc-luong-duong-chim-bay-x1.4 (chua co OSRM/vung ngap)"
_ELIGIBLE = {Priority.P1, Priority.P2}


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
        and i.assigned_team_id is None
    ]


def _priority(i: Incident) -> int:
    assert i.triage is not None
    return 100 if i.triage.category == Priority.P1 else int(min(i.triage.urgency, 99))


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


def _solve_vroom(jobs: list[Incident], teams: list[Team], now: datetime) -> DispatchPlan:
    import numpy as np
    import vroom
    from vroom import _vroom

    points: list[tuple[float, float]] = [(t.lat, t.lon) for t in teams] + [
        (i.location.lat, i.location.lon)  # type: ignore[misc]
        for i in jobs
    ]
    problem = vroom.Input()
    for mode in {t.mode for t in teams}:
        matrix = [[_travel_s(a, b, mode) for b in points] for a in points]
        # Truyền sẵn _vroom.Matrix với dtype C "unsigned int": trên Windows numpy "uint32" mang mã
        # kiểu 'L' và bị pybind11 từ chối ("Incompatible buffer format").
        problem.set_durations_matrix(
            profile=mode.value, matrix_input=_vroom.Matrix(np.asarray(matrix, dtype=np.uintc))
        )
    for k, t in enumerate(teams):
        problem.add_vehicle(
            vroom.Vehicle(
                id=k, start=k, profile=t.mode.value, capacity=[t.capacity], max_tasks=3, description=t.team_id
            )
        )
    for j, inc in enumerate(jobs):
        people = min(inc.people_count or 1, max(t.capacity for t in teams))
        problem.add_job(
            vroom.Job(
                id=j,
                location=len(teams) + j,
                default_service=SERVICE_S,
                pickup=vroom.Amount([people]),
                priority=_priority(inc),
                description=inc.incident_id,
            )
        )
    sol = problem.solve(exploration_level=5, nb_threads=2)
    routes = sol.routes
    assignments: list[Assignment] = []
    served: set[str] = set()
    for row in routes.itertuples(index=False):
        row: Any = row  # namedtuple động của pandas: type, id, vehicle_id, arrival
        if row.type != "job":
            continue
        inc = jobs[int(row.id)]
        team = teams[int(row.vehicle_id)]
        assignments.append(
            Assignment(
                incident_id=inc.incident_id,
                team_id=team.team_id,
                mode=team.mode,
                eta_minutes=max(round(float(row.arrival) / 60.0, 1), 1.0),
            )
        )
        served.add(inc.incident_id)
    return DispatchPlan(
        solver="vroom",
        solver_version=f"pyvroom-{_pkg_version('pyvroom')}",
        assignments=assignments,
        unassigned=[i.incident_id for i in jobs if i.incident_id not in served],
        created_at=now,
        closures_snapshot=MATRIX_NOTE,
    )


def _solve_greedy(jobs: list[Incident], teams: list[Team], now: datetime) -> DispatchPlan:
    order = sorted(jobs, key=lambda i: -_priority(i))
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
