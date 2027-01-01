"""Bài toán của một lần đề xuất, tách khỏi kho để giải ngoài khóa (F14 SC-002, ``research.md`` quyết định 6).

Bàn trực chụp bài toán dưới khóa kho (``ProposalInputs``), giải ngoài khóa (``solve``), rồi trong khóa lúc lưu chụp lại và
hỏi ``still_fits``. Khớp thì dùng phương án đã giải; không khớp thì giải lại trong khóa trên số liệu mới. Tin mới vì vậy
không phải chờ bộ giải, và phương án được lưu luôn là phương án của số liệu đang có trong kho.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass, replace
from datetime import datetime

from cuunan.dispatch.flood import FloodRouting
from cuunan.dispatch.matrix import RoadTable
from cuunan.dispatch.skills import SkillTable
from cuunan.dispatch.solver import plan_dispatch
from cuunan.domain.enums import Priority, TeamStatus, UnassignedReason
from cuunan.domain.models import DispatchPlan, Incident, Location, Team, TriageDecision
from cuunan.geo.matrix import PrefetchedMatrix


def solver_view(inc: Incident) -> Incident:
    """Bản sao chỉ mang những trường bộ giải đọc. Hai bản bằng nhau thì bộ giải cho cùng kết quả, nên tin mới chỉ thêm
    bằng chứng hay lời kể vào sự vụ không làm phương án phải giải lại."""
    at, triage = inc.location, inc.triage
    return Incident.model_construct(
        incident_id=inc.incident_id,
        location=Location.model_construct(
            lat=at.lat, lon=at.lon, resolution=at.resolution, in_area=at.in_area
        ),
        first_reported_at=inc.first_reported_at,  # bộ giải xếp sự vụ theo giờ báo
        people_count=inc.people_count,
        hazards=list(inc.hazards),
        vulnerable=list(inc.vulnerable),
        triage=triage and TriageDecision.model_construct(category=triage.category, urgency=triage.urgency),
        assigned_team_id=inc.assigned_team_id,
    )


@dataclass(frozen=True)
class ProposalInputs:
    """Mọi thứ bộ giải đọc trong một lần đề xuất."""

    ready: list[Incident]  # chờ điều động
    held: list[Incident]  # P1 đang chờ người xem lại
    teams: list[Team]  # cả danh sách đội; đội đang giữ cho phương án khác mang trạng thái bận
    max_km: float
    skills: SkillTable | None
    road: RoadTable | None
    flood: FloodRouting | None
    matrix: PrefetchedMatrix | None
    failed: frozenset[tuple[str, str]]
    # (đội, sự vụ) chỉ huy vừa thu hồi lệnh mà đội chưa có tin: không đề xuất lại (``service/team_contact.py``)
    held_off: frozenset[tuple[str, str]] = frozenset()


@dataclass(frozen=True)
class Proposal:
    plan: DispatchPlan
    reserved: dict[str, str]  # P1 chờ người xem lại → đội giữ cho nó
    waiting: dict[str, UnassignedReason]  # P1 chờ người xem lại mà không tìm được đội


def solve(inputs: ProposalInputs, now: datetime) -> Proposal:
    """Giữ đội cho P1 đang chờ người xem lại, rồi lập phương án cho phần còn lại trên các đội khác."""

    def run(incidents: list[Incident], teams: list[Team]) -> DispatchPlan:
        return plan_dispatch(
            incidents,
            teams,
            now,
            max_km=inputs.max_km,
            skills=inputs.skills,
            road=inputs.road,
            flood=inputs.flood,
            matrix=inputs.matrix,
            failed=inputs.failed,
            held_off=inputs.held_off,
        )

    if not inputs.held:
        return Proposal(run(inputs.ready, inputs.teams), {}, {})
    # P1 đang chờ người xem lại vẫn được xếp trước mọi P2 (A3): bộ giải xét nó như mọi P1, đội nó nhận được giữ. Kết quả
    # của P1 không phụ thuộc P2, nên lần giải này không cần P2 nào.
    held = {i.incident_id for i in inputs.held}
    first = run([*(i for i in inputs.ready if _is_p1(i)), *inputs.held], inputs.teams)
    reserved = {a.incident_id: a.team_id for a in first.assignments if a.incident_id in held}
    waiting = {iid: first.unassigned_reasons[iid] for iid in first.unassigned if iid in held}
    # Đội đang giữ cho P1 chờ duyệt không nhận thêm điểm nào. Giải lại phần còn lại trên các đội khác, để không sự vụ nào
    # từng đi chung tuyến với đội đó bị rơi khỏi phương án: nó nhận đội khác hoặc vào danh sách chưa có đội (P1 thì có
    # cảnh báo). Đội đang giữ được tính là bận (không phải bị gạt khỏi danh sách), để sự vụ chỉ có đội đó trong tầm với
    # mang lý do "thiếu đội", không phải "ngoài tầm với".
    return Proposal(run(inputs.ready, mark_busy(inputs.teams, reserved.values())), reserved, waiting)


def still_fits(solved: ProposalInputs, current: ProposalInputs) -> bool:
    """Phương án giải trên ``solved`` còn dùng được cho ``current`` không: mọi thứ bộ giải đọc phải y nguyên.

    Ngoại lệ duy nhất: sự vụ P2 mới vào hàng chờ trong lúc giải. Nó như một tin tới ngay sau khi lập phương án, vẫn ở hàng
    chờ cho lần đề xuất sau. P1 mới thì phải giải lại."""
    seen = {i.incident_id for i in (*solved.ready, *solved.held)}
    late = {i.incident_id for i in current.ready if i.incident_id not in seen and not _is_p1(i)}
    return solved == replace(current, ready=[i for i in current.ready if i.incident_id not in late])


def mark_busy(teams: Iterable[Team], taken: Iterable[str]) -> list[Team]:
    taken = set(taken)
    busy = {"status": TeamStatus.DANG_LAM_NHIEM_VU}
    return [t.model_copy(update=busy if t.team_id in taken else None) for t in teams]


def _is_p1(inc: Incident) -> bool:
    return inc.triage is not None and inc.triage.category == Priority.P1
