"""Điều động (tầng L2): SOLVER quyết phân công, LLM không chọn đội (bất biến 2).

GĐ0 dùng VROOM (pyvroom, BSD-2) trên ma trận thời gian lấy từ một ``RoutingMatrix``
(``cuunan.geo.matrix``). Mặc định là ước lượng đường chim bay × hệ số đường vòng ÷ tốc độ theo
phương tiện, ``closures_snapshot`` giữ nguyên chuỗi cũ. Khi truyền ``matrix`` (ví dụ Goong cho đội
đường bộ), ``closures_snapshot`` ghi nguồn của TỪNG phương tiện. GĐ1 thêm ma trận OSRM và Valhalla
``exclude_polygons`` để tránh đường ngập (ADR-0004).
Kế hoạch luôn ra ở trạng thái ``DE_XUAT``; chỉ người chỉ huy chuyển sang ``DA_DUYET`` (I1).
"""

from __future__ import annotations

import logging
from datetime import datetime
from importlib.metadata import version as _pkg_version
from typing import Any

from cuunan.domain.enums import LocationResolution, Priority, TeamMode, TeamStatus
from cuunan.domain.models import Assignment, DispatchPlan, Incident, Team
from cuunan.geo.matrix import (
    DETOUR,
    MATRIX_NOTE,
    SPEED_KMH,
    HaversineMatrix,
    Matrix,
    MatrixRequest,
    Point,
    RoutingMatrix,
    closures_text,
    fallback_note,
    matrix_needs,
)
from cuunan.geo.matrix import travel_s as _travel_s

log = logging.getLogger(__name__)

__all__ = [
    "DETOUR",
    "MATRIX_NOTE",
    "SPEED_KMH",
    "_travel_s",
    "eligible",
    "matrix_request",
    "plan_dispatch",
    "points_of",
]

SERVICE_S = 15 * 60  # thời gian đưa người lên xuồng/xe tại mỗi điểm
_ELIGIBLE = {Priority.P1, Priority.P2}
Durations = dict[TeamMode, Matrix]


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


def free_teams(teams: list[Team]) -> list[Team]:
    return [t for t in teams if t.status == TeamStatus.SAN_SANG]


def points_of(jobs: list[Incident], teams: list[Team]) -> list[Point]:
    """Điểm của bài toán theo đúng thứ tự solver dùng: căn cứ đội trước, sự vụ sau."""
    return [(t.lat, t.lon) for t in teams] + [(i.location.lat or 0.0, i.location.lon or 0.0) for i in jobs]


def matrix_request(incidents: list[Incident], teams: list[Team]) -> MatrixRequest | None:
    """Bài toán ma trận đúng như ``plan_dispatch`` sẽ dựng (chụp dưới khóa kho, gọi mạng ngoài khóa)."""
    jobs = eligible(incidents)
    free = free_teams(teams)
    if not jobs or not free:
        return None
    return MatrixRequest(tuple(points_of(jobs, free)), matrix_needs([t.mode for t in free], len(jobs)))


def build_durations(
    jobs: list[Incident], teams: list[Team], matrix: RoutingMatrix | None = None
) -> tuple[Durations, str]:
    """Ma trận thời gian theo từng phương tiện có đội rảnh, kèm chuỗi ``closures_snapshot``.

    ``matrix=None``: đường chim bay, ``closures_snapshot`` = ``MATRIX_NOTE`` (y hệt trước khi có cổng
    ma trận). Nguồn ma trận lỗi bất ngờ hoặc trả sai kích thước thì phương tiện đó rơi về đường chim
    bay (tất định) và ghi lý do.
    """
    points = points_of(jobs, teams)
    n = len(points)
    source: RoutingMatrix = matrix if matrix is not None else HaversineMatrix()
    durations: Durations = {}
    notes: dict[TeamMode, str] = {}
    for mode, (rows, cols) in matrix_needs([t.mode for t in teams], len(jobs)).items():
        try:
            values, note = source.durations_s(points, mode, rows=rows, cols=cols)
            if len(values) != n or any(len(r) != n or min(r, default=0) < 0 for r in values):
                raise ValueError("ma trận sai kích thước hoặc có giá trị âm")
        except Exception:
            log.exception("nguồn ma trận lỗi cho %s, dùng đường chim bay", mode.value)
            values = HaversineMatrix().durations_s(points, mode)[0]
            note = fallback_note(mode, "nguồn ma trận lỗi")
        durations[mode], notes[mode] = [[int(v) for v in r] for r in values], note
    return durations, (MATRIX_NOTE if matrix is None else closures_text(notes))


def plan_dispatch(
    incidents: list[Incident], teams: list[Team], now: datetime, matrix: RoutingMatrix | None = None
) -> DispatchPlan:
    """Đề xuất phân công. ``matrix=None`` = đường chim bay (mặc định, chạy OFFLINE, kết quả như cũ)."""
    jobs = eligible(incidents)
    free = free_teams(teams)
    if not jobs or not free:
        return DispatchPlan(
            solver="greedy",
            solver_version="none",
            assignments=[],
            unassigned=[i.incident_id for i in jobs],
            created_at=now,
            closures_snapshot=MATRIX_NOTE,
        )
    durations, closures = build_durations(jobs, free, matrix)
    try:
        return _solve_vroom(jobs, free, now, durations, closures)
    except Exception:  # VROOM lỗi thì vẫn phải có phương án: rơi về greedy, có ghi log
        log.exception("VROOM lỗi, dùng phương án greedy")
        return _solve_greedy(jobs, free, now, durations, closures)


def _solve_vroom(
    jobs: list[Incident],
    teams: list[Team],
    now: datetime,
    durations: Durations | None = None,
    closures: str = MATRIX_NOTE,
) -> DispatchPlan:
    import numpy as np
    import vroom
    from vroom import _vroom

    if durations is None:
        durations, closures = build_durations(jobs, teams)
    problem = vroom.Input()
    for mode, matrix in durations.items():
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
        closures_snapshot=closures,
    )


def _solve_greedy(
    jobs: list[Incident],
    teams: list[Team],
    now: datetime,
    durations: Durations | None = None,
    closures: str = MATRIX_NOTE,
) -> DispatchPlan:
    if durations is None:
        durations, closures = build_durations(jobs, teams)
    first_job = len(teams)  # sự vụ j nằm ở điểm len(teams) + j của ma trận
    order = sorted(range(len(jobs)), key=lambda j: -_priority(jobs[j]))
    free = list(range(len(teams)))
    assignments: list[Assignment] = []
    unassigned: list[str] = []
    for j in order:
        inc = jobs[j]
        if not free:
            unassigned.append(inc.incident_id)
            continue
        best = min(free, key=lambda k: durations[teams[k].mode][k][first_job + j])
        free.remove(best)
        team = teams[best]
        eta = durations[team.mode][best][first_job + j] / 60.0
        assignments.append(
            Assignment(
                incident_id=inc.incident_id,
                team_id=team.team_id,
                mode=team.mode,
                eta_minutes=max(round(eta, 1), 1.0),
            )
        )
    return DispatchPlan(
        solver="greedy",
        solver_version="greedy-v1",
        assignments=assignments,
        unassigned=unassigned,
        created_at=now,
        closures_snapshot=closures,
    )
