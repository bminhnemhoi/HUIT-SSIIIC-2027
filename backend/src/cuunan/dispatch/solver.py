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

Trước khi giải, mỗi sự vụ được sàng (F14 T010, AC-F14-04, AC-F14-06). Ngoài vùng hoạt động (``Location.in_area`` của
F01) hay không còn đội rảnh nào trong tầm với (``dispatch_max_km``, đường chim bay từ căn cứ) thì không vào bộ giải, và
nằm trong ``unassigned`` với đúng một lý do (``UnassignedReason``). Trong bộ giải, cặp đội–sự vụ quá tầm với bị cấm
bằng kỹ năng của VROOM: việc j đòi kỹ năng {j}, đội chỉ có kỹ năng của những việc trong tầm với của căn cứ đội.
Tài liệu đã đối chiếu ngày 11/12/2026 (context7 không có trong phiên làm việc): docs/API.md của VROOM (nhánh master)
và docstring pyvroom 1.15.2 đã cài. ``priority`` là số nguyên 0–100, tài liệu không nêu trọng số chính xác trong hàm
mục tiêu, nên thứ tự bậc dựa vào việc giải theo tầng, không dựa vào trọng số; "một việc chỉ được phục vụ bởi xe có
ĐỦ mọi kỹ năng việc đó đòi"; ``max_tasks`` là số việc tối đa trên một tuyến.
"""

from __future__ import annotations

import logging
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from importlib.metadata import version as _pkg_version
from typing import TYPE_CHECKING, Any, Literal

from cuunan.dispatch.matrix import RoadTable, TravelTimes
from cuunan.dispatch.skills import SkillTable
from cuunan.domain.enums import LocationResolution, Priority, TeamMode, TeamStatus, UnassignedReason
from cuunan.domain.models import Assignment, DispatchPlan, Incident, Team, new_id
from cuunan.geo.coords import haversine_m
from cuunan.geo.matrix import (
    MatrixRequest,
    PrefetchedMatrix,
    closures_text,
    fallback_note,
    haversine_note,
    matrix_needs,
    point_key,
)

if TYPE_CHECKING:
    from cuunan.dispatch.flood import FloodRouting

log = logging.getLogger(__name__)

SERVICE_S = 15 * 60  # thời gian đưa người lên xuồng/xe tại mỗi điểm
MAX_TASKS = 3  # số sự vụ tối đa một đội nhận trong một phương án
SPEED_KMH = {TeamMode.CA_NO: 12.0, TeamMode.DUONG_BO: 20.0, TeamMode.DI_BO: 3.5}
DETOUR = 1.4
MATRIX_NOTE = "uoc-luong-duong-chim-bay-x1.4 (chua co OSRM/vung ngap)"
TIERS: tuple[Priority, ...] = (Priority.P1, Priority.P2)  # thứ tự giải; tầng trên luôn giải trước
_ELIGIBLE = set(TIERS)
DEFAULT_MAX_KM = 80.0  # [Mục tiêu] ngưỡng tầm với (AC-F14-06); cấu hình: CUUNAN_DISPATCH_MAX_KM
GREEDY_VERSION = "greedy-v1"
# F23: phương tiện đi theo tuyến đường bộ của bộ định tuyến. Ca nô đi mặt nước; đội đi bộ giữ ước lượng (GĐ1).
ROUTED_MODES = frozenset({TeamMode.DUONG_BO})
# Nhãn trên giao diện (data-model F14); câu chữ là một phần hợp đồng với bàn trực.
UNASSIGNED_REASON_VI: dict[UnassignedReason, str] = {
    UnassignedReason.THIEU_DOI: "thiếu đội",
    UnassignedReason.NGOAI_DIA_BAN: "ngoài địa bàn, cần kiểm lại vị trí",
    UnassignedReason.NGOAI_TAM_VOI: "ngoài tầm với của đội xã",
    UnassignedReason.THIEU_KY_NANG: "thiếu đội đủ kỹ năng",
    UnassignedReason.KHONG_TOI_DUOC: "không đội nào tới được",
}


def _travel_s(a: tuple[float, float], b: tuple[float, float], mode: TeamMode) -> int:
    """Ước lượng đường chim bay (GĐ0); bảng theo đường đi qua ``TravelTimes`` (``matrix.py``)."""
    km = haversine_m(a[0], a[1], b[0], b[1]) / 1000.0 * DETOUR
    return int(km / SPEED_KMH[mode] * 3600)


def _travel(road: RoadTable | None = None) -> TravelTimes:
    return TravelTimes(_travel_s, road)


class _RoutedTimes(TravelTimes):
    """Thời gian khi có tuyến tránh ngập (F23): chặng căn cứ → sự vụ của đội đường bộ lấy từ tuyến (hoặc ước lượng dự
    phòng của chính cặp đó); mọi chặng khác là ước lượng như GĐ0. Không dùng bảng theo đường của F14: bảng đó chưa
    tránh vùng ngập."""

    def __init__(
        self, table: dict[tuple[tuple[float, float], tuple[float, float], TeamMode], int], label: str
    ) -> None:
        super().__init__(_travel_s)
        self.table = table
        self.label = label

    def seconds(self, a: tuple[float, float], b: tuple[float, float], mode: TeamMode) -> int:
        hit = self.table.get((a, b, mode))
        return hit if hit is not None else super().seconds(a, b, mode)

    def source(self) -> str:
        return self.label


class _MatrixTimes(TravelTimes):
    """Ma trận Goong đã lấy sẵn ngoài khóa kho (#16, ADR-0009): chỉ đội đường bộ. Phương tiện nào Goong không phủ đủ ô bộ
    giải cần (sự vụ tới sau lúc chụp) hay đã rơi về ước lượng lúc lấy thì cả phương tiện đó dùng bảng theo đường hoặc
    ước lượng như trước, kèm lý do; cặp Goong không tìm được đường thì riêng cặp đó ước lượng. Goong chưa tính vùng
    ngập: khi có tuyến tránh ngập (F23) bộ giải dùng ``_RoutedTimes``, không dùng lớp này."""

    def __init__(
        self,
        tables: dict[TeamMode, dict[tuple[tuple[float, float], tuple[float, float]], int | None]],
        notes: dict[TeamMode, str],
        road: RoadTable | None,
    ) -> None:
        super().__init__(_travel_s, road)
        self.tables = tables
        self.notes = notes
        self.goong_pairs = 0

    def seconds(self, a: tuple[float, float], b: tuple[float, float], mode: TeamMode) -> int:
        if a == b:
            return 0
        table = self.tables.get(mode)
        if table is not None:
            hit = table.get((point_key(a), point_key(b)))
            if hit is not None:
                self.goong_pairs += 1
                return hit
        return super().seconds(a, b, mode)

    def source(self) -> str:
        rest = super().source()
        if not self.tables:
            return rest
        return f"goong-ma-tran:{','.join(m.value for m in sorted(self.tables))}+{rest}"

    def closures(self) -> str:
        """``closures_snapshot`` theo từng phương tiện (dạng của ``geo.matrix.closures_text``, web đọc được)."""
        return closures_text(self.notes)


def _matrix_times(
    pre: PrefetchedMatrix, road: RoadTable | None, teams: list[Team], jobs: list[Incident]
) -> _MatrixTimes:
    """Ô Goong dùng được cho bài toán này: phương tiện nào thiếu ô thì bỏ cả phương tiện (không trộn hai nguồn trong
    cùng một phương tiện, để thứ tự ETA giữa các đội cùng loại không lệch theo nguồn)."""
    points = [(t.lat, t.lon) for t in teams] + [(i.location.lat or 0.0, i.location.lon or 0.0) for i in jobs]
    keys = [point_key(p) for p in points]
    tables: dict[TeamMode, dict[tuple[tuple[float, float], tuple[float, float]], int | None]] = {}
    notes: dict[TeamMode, str] = {}
    other = f"bảng theo đường {road.version} (điểm ngoài bảng thì ước lượng)" if road is not None else None
    for mode, (rows, cols) in matrix_needs([t.mode for t in teams], len(jobs)).items():
        res = pre.results.get(mode)
        if res is None or res.table is None:
            notes[mode] = res.note if res is not None else (other or haversine_note(mode))
            continue
        needed = {(keys[i], keys[j]) for i in rows for j in cols if keys[i] != keys[j]}
        if not needed <= res.table.keys():
            notes[mode] = fallback_note(mode, "danh sách điểm đổi trong lúc lấy ma trận")
            continue
        tables[mode], notes[mode] = res.table, res.note
    return _MatrixTimes(tables, notes, road)


def matrix_request(
    incidents: list[Incident], teams: list[Team], *, max_km: float = DEFAULT_MAX_KM
) -> MatrixRequest | None:
    """Bài toán ma trận Goong chụp dưới khóa kho (#16): đội rảnh trước, sự vụ sau, như ``plan_dispatch`` dựng điểm.

    Chỉ sự vụ trong hàng chờ, trong địa bàn và trong tầm với của ít nhất một đội rảnh: sự vụ khác không vào bộ giải nên
    không đáng tốn lượt gọi. Thừa vài ô (sự vụ bị sàng vì kỹ năng, vùng ngập) không sao vì bộ giải tra từng cặp."""
    free = [t for t in teams if t.status == TeamStatus.SAN_SANG]
    jobs = [
        i
        for i in _queued(incidents)
        if i.location.in_area is not False and any(_within(t, i, max_km) for t in free)
    ]
    if not jobs or not free:
        return None
    points = tuple((t.lat, t.lon) for t in free) + tuple(
        (i.location.lat or 0.0, i.location.lon or 0.0) for i in jobs
    )
    return MatrixRequest(points, matrix_needs([t.mode for t in free], len(jobs)))


def _queued(incidents: list[Incident]) -> list[Incident]:
    """Sự vụ thuộc hàng chờ điều động: P1 hoặc P2, có tọa độ dùng được, chưa có đội. Gồm cả sự vụ ngoài địa bàn: nó
    không bao giờ được giao đội, nhưng phải nằm trong danh sách chưa có đội kèm lý do (không bỏ tin)."""
    return [
        i
        for i in incidents
        if i.triage is not None
        and i.triage.category in _ELIGIBLE
        and i.location.lat is not None
        and i.location.lon is not None
        and i.location.resolution != LocationResolution.KHONG_RO
        and i.assigned_team_id is None
    ]


def eligible(incidents: list[Incident]) -> list[Incident]:
    """Sự vụ trong hàng chờ mà bộ giải được xét: như ``_queued`` nhưng bỏ sự vụ ngoài địa bàn."""
    return [i for i in _queued(incidents) if i.location.in_area is not False]


def _within(team: Team, inc: Incident, max_km: float) -> bool:
    lat, lon = inc.location.lat, inc.location.lon
    if lat is None or lon is None:  # ``_queued`` đã loại; không có tọa độ thì không tính là trong tầm với
        return False
    return haversine_m(team.lat, team.lon, lat, lon) <= max_km * 1000.0


@dataclass
class _Screened:
    jobs: list[Incident]
    reach: dict[str, set[str]]  # đội được phép nhận từng sự vụ (trong tầm với, đủ kỹ năng, ưu tiên nếu có)
    reasons: dict[str, UnassignedReason]
    qualified: dict[str, set[str]]  # chỉ những sự vụ bị ưu tiên thu hẹp: tập đội đủ kỹ năng để nới khi cần


def _screen(
    queued: list[Incident],
    free: list[Team],
    roster: list[Team],
    max_km: float,
    skills: SkillTable | None = None,
    blocked: frozenset[tuple[str, str]] = frozenset(),
    failed: frozenset[tuple[str, str]] = frozenset(),
) -> _Screened:
    """Tách sự vụ vào bộ giải (kèm tập đội được phép nhận) khỏi sự vụ chắc chắn chưa có đội (kèm lý do).

    Không còn đội rảnh nào trong tầm với: ``NGOAI_TAM_VOI`` khi không đội nào của danh sách (kể cả đội đang bận) có căn
    cứ trong tầm với, tức là vị trí cần kiểm lại; ngược lại ``THIEU_DOI`` (đội trong tầm với đang bận, hoặc chưa có đội
    nào). Có bảng kỹ năng đã duyệt (GĐ1): có đội rảnh trong tầm với nhưng không đội nào đủ kỹ năng thì
    ``THIEU_KY_NANG``; có đội đủ kỹ năng mang kỹ năng ưu tiên thì chỉ các đội đó được phép, kèm tập đủ kỹ năng để nới.
    ``blocked``: cặp (đội, sự vụ) không tới được vì vùng ngập (F23); có đội rảnh trong tầm với mà mọi cặp đều bị chặn
    thì ``KHONG_TOI_DUOC``. ``failed``: cặp (đội, sự vụ) mà đội đã đi và báo không tiếp cận được; đội đó nhường đội khác
    đủ điều kiện, và chỉ được xét lại khi nới ưu tiên."""
    out = _Screened([], {}, {}, {})
    for inc in queued:
        iid = inc.incident_id
        if inc.location.in_area is False:
            out.reasons[iid] = UnassignedReason.NGOAI_DIA_BAN
            continue
        near = [t for t in free if _within(t, inc, max_km)]
        if not near:
            out.reasons[iid] = (
                UnassignedReason.NGOAI_TAM_VOI
                if roster and not any(_within(t, inc, max_km) for t in roster)
                else UnassignedReason.THIEU_DOI
            )
            continue
        open_road = [t for t in near if (t.team_id, iid) not in blocked]
        if not open_road:
            out.reasons[iid] = UnassignedReason.KHONG_TOI_DUOC
            continue
        near = open_road
        able = near if skills is None else [t for t in near if skills.qualified(t, inc)]
        if not able:
            out.reasons[iid] = UnassignedReason.THIEU_KY_NANG
            continue
        first = [t for t in able if (t.team_id, iid) not in failed] or able
        if skills is not None:
            first = [t for t in first if skills.favoured(t, inc)] or first
        if len(first) < len(able):
            out.qualified[iid] = {t.team_id for t in able}
        out.jobs.append(inc)
        out.reach[iid] = {t.team_id for t in first}
    return out


def _order(inc: Incident, team: Team, eta_minutes: float) -> Assignment:
    """Một lệnh, ghi số người thật và cảnh báo khi vượt sức chứa của đội nhận lệnh (AC-F14-10; không cắt)."""
    people = inc.people_count if inc.people_count and inc.people_count >= 1 else None
    warning = None
    if people is not None and people > team.capacity:
        warning = f"cần nhiều chuyến hoặc nhiều đội: {people} người, đội chở {team.capacity}"
    return Assignment(
        incident_id=inc.incident_id,
        team_id=team.team_id,
        mode=team.mode,
        eta_minutes=max(round(eta_minutes, 1), 1.0),
        people_total=people,
        capacity_warning=warning,
    )


def order_for(inc: Incident, team: Team, road: RoadTable | None = None) -> Assignment:
    """Lệnh một chặng từ căn cứ đội tới sự vụ, khi người chỉ huy đổi đội (F14 T020, AC-F14-03).

    Thời gian theo cùng nguồn của bộ giải (bảng theo đường nếu có và phủ cặp điểm, không thì ước lượng), theo phương
    tiện của đội mới; số người và cảnh báo sức chứa tính lại cho đội mới. Không giữ số của đội cũ."""
    return order_with_source(inc, team, road)[0]


def order_with_source(inc: Incident, team: Team, road: RoadTable | None = None) -> tuple[Assignment, bool]:
    """Như ``order_for``, kèm cờ: thời gian của lệnh là ước lượng (không có bảng, hoặc bảng không phủ cặp điểm này)."""
    lat, lon = inc.location.lat, inc.location.lon
    if lat is None or lon is None:
        raise ValueError(f"sự vụ {inc.incident_id} không có tọa độ dùng được")
    travel = _travel(road)
    seconds = travel.seconds((team.lat, team.lon), (lat, lon), team.mode)
    estimated = road is None or bool(travel.missing_points or travel.missing_modes)
    return _order(inc, team, seconds / 60.0), estimated


def _plan(
    solver: Literal["vroom", "greedy"],
    solver_version: str,
    queued: list[Incident],
    assignments: list[Assignment],
    reasons: dict[str, UnassignedReason],
    now: datetime,
    travel: TravelTimes | None = None,
    flood: FloodRouting | None = None,
    support: list[Assignment] | None = None,
) -> DispatchPlan:
    """Sự vụ trong hàng chờ mà không có lệnh: lý do đã sàng, hoặc ``THIEU_DOI`` (đội trong tầm với đã nhận việc khác).
    ``support``: lệnh của đội hỗ trợ khi sự vụ được tách (``_support``, AC-F14-15)."""
    served = {a.incident_id for a in assignments}
    unassigned = [i.incident_id for i in queued if i.incident_id not in served]
    if flood is not None:
        return _flood_plan(
            solver, solver_version, queued, assignments, unassigned, reasons, now, flood, support or []
        )
    return DispatchPlan(
        solver=solver,
        solver_version=solver_version,
        assignments=assignments,
        support_assignments=support or [],
        unassigned=unassigned,
        unassigned_reasons={iid: reasons.get(iid, UnassignedReason.THIEU_DOI) for iid in unassigned},
        created_at=now,
        closures_snapshot=travel.closures()
        if isinstance(travel, _MatrixTimes)
        else MATRIX_NOTE
        if travel is None or travel.road is None
        else f"{travel.source()} (chua tranh vung ngap)",
        travel_time_source=(travel or _travel()).source(),
    )


def _flood_plan(
    solver: Literal["vroom", "greedy"],
    solver_version: str,
    queued: list[Incident],
    assignments: list[Assignment],
    unassigned: list[str],
    reasons: dict[str, UnassignedReason],
    now: datetime,
    flood: FloodRouting,
    support: list[Assignment],
) -> DispatchPlan:
    """Phương án có lớp chặn (F23 T015, T017, T031): mỗi lệnh (chính hay hỗ trợ) mang ``route_ref``, nguồn thời gian
    và cờ của nó."""
    plan_id = new_id("plan")
    where = {i.incident_id: (i.location.lat or 0.0, i.location.lon or 0.0) for i in queued}
    orders: list[Assignment] = []
    helpers: list[Assignment] = []
    missing = (
        0  # lệnh đường bộ không có chặng đã hỏi (sự vụ tới sau lúc chụp): ước lượng, đếm vào fallback_pairs
    )
    for a, out in [(a, orders) for a in assignments] + [(a, helpers) for a in support]:
        fields = a.model_dump()
        fields["route_ref"] = f"route:{plan_id}:{a.incident_id}:{a.team_id}"
        leg = flood.legs.get((a.team_id, a.incident_id)) if a.mode in ROUTED_MODES else None
        if a.mode == TeamMode.CA_NO:
            fields["route_source"] = "mat_nuoc"
        elif leg is not None:
            fields |= {
                "route_source": leg.source,
                "access_point_only": leg.access_point_only,
                "crosses_closure": leg.crosses_closure,
            }
        else:
            missing += a.mode in ROUTED_MODES
            start = flood.points.get(a.team_id)
            fields["crosses_closure"] = start is not None and flood.straight_crosses(
                start, where[a.incident_id]
            )
        out.append(Assignment(**fields))
    return DispatchPlan(
        plan_id=plan_id,
        solver=solver,
        solver_version=solver_version,
        assignments=orders,
        support_assignments=helpers,
        unassigned=unassigned,
        unassigned_reasons={iid: reasons.get(iid, UnassignedReason.THIEU_DOI) for iid in unassigned},
        created_at=now,
        closures_snapshot=flood.snapshot,
        travel_time_source=flood.label(),
        fallback_pairs=flood.fallback_pairs + missing,
    )


def _tier(i: Incident) -> int:
    assert i.triage is not None
    return TIERS.index(i.triage.category)


def _priority(i: Incident) -> int:
    """``priority`` của VROOM TRONG một tầng: U làm tròn, kẹp vào 0–100."""
    assert i.triage is not None
    return max(0, min(100, round(i.triage.urgency)))


def plan_dispatch(
    incidents: list[Incident],
    teams: list[Team],
    now: datetime,
    *,
    max_km: float = DEFAULT_MAX_KM,
    skills: SkillTable | None = None,
    road: RoadTable | None = None,
    flood: FloodRouting | None = None,
    matrix: PrefetchedMatrix | None = None,
    failed: frozenset[tuple[str, str]] = frozenset(),
) -> DispatchPlan:
    """Phương án ở ``DE_XUAT``. ``teams`` là danh sách đội của địa bàn (mọi trạng thái): chỉ đội ``SAN_SANG`` được giao,
    nhưng cả danh sách dùng để phân biệt "ngoài tầm với" với "thiếu đội". ``max_km``: ngưỡng tầm với (cấu hình).
    ``skills``: bảng kỹ năng đã duyệt (GĐ1, AC-F14-14); ``None`` thì không xét kỹ năng, như GĐ0. ``road``: bảng thời
    gian theo đường (GĐ1, AC-F14-16); ``None`` hay điểm bảng không phủ thì ước lượng, và nhãn nguồn nói rõ.
    ``flood``: tuyến tránh ngập đã hỏi trước, ngoài khóa kho (F23, ``dispatch.flood.prefetch_routes``); ``None`` thì
    như GĐ0. Có tuyến thì bảng theo đường bị bỏ qua (bảng chưa tránh vùng ngập) và mỗi đội đường bộ nhận một điểm.
    ``matrix``: ma trận Goong đã lấy sẵn ngoài khóa kho (#16, ``CUUNAN_ROUTING_PROVIDER=goong``); có tuyến tránh ngập
    thì bỏ qua. Phương tiện Goong không phủ thì như không có ``matrix``.
    ``failed``: cặp (đội, sự vụ) đội đã báo không tiếp cận được: ưu tiên đội khác, không có thì vẫn đề xuất đội cũ."""
    queued = _queued(incidents)
    free = [t for t in teams if t.status == TeamStatus.SAN_SANG]
    blocked = flood.unreachable if flood is not None else frozenset()
    s = _screen(queued, free, teams, max_km, skills, blocked, failed)
    if not s.jobs:
        return _plan("greedy", "none", queued, [], s.reasons, now, flood=flood)
    if flood is not None:
        travel = _routed_times(flood, free, s.jobs)
    elif matrix is not None:
        travel = _matrix_times(matrix, road, free, s.jobs)
    else:
        travel = _travel(road)
    single = (
        frozenset(t.team_id for t in free if t.mode in ROUTED_MODES) if flood is not None else frozenset()
    )
    try:
        version = f"pyvroom-{_pkg_version('pyvroom')}"
        solver_name: Literal["vroom", "greedy"] = "vroom"
        assignments = _with_relaxed_preferences(lambda r: _solve_vroom(s.jobs, free, r, travel, single), s)
    except Exception:  # VROOM lỗi thì vẫn phải có phương án: rơi về greedy, có ghi log
        log.exception("VROOM lỗi, dùng phương án greedy")
        version, solver_name = GREEDY_VERSION, "greedy"
        assignments = _with_relaxed_preferences(lambda r: _assign_greedy(s.jobs, free, r, travel), s)
    assignments, support = _support(assignments, s, free, travel, failed)
    return _plan(solver_name, version, queued, assignments, s.reasons, now, travel, flood, support)


def _support(
    assignments: list[Assignment],
    s: _Screened,
    free: list[Team],
    travel: TravelTimes,
    failed: frozenset[tuple[str, str]] = frozenset(),
) -> tuple[list[Assignment], list[Assignment]]:
    """F14 T027 (AC-F14-15, thiết kế Vai A duyệt 18/12/2026): tách sự vụ đông hơn sức chứa của đội chính.

    Chạy SAU khi bộ giải đã giao đội cho mọi sự vụ nó giao được, nên P1 luôn có đội trước khi sự vụ nào được tách.
    Đội hỗ trợ chỉ lấy từ đội rảnh chưa có lệnh nào trong phương án, được phép nhận sự vụ đó (trong tầm với, không bị
    vùng ngập chặn, đủ kỹ năng nếu có bảng đã duyệt), chưa từng báo không tới được sự vụ đó, và không nằm trong tầm với
    của một P1 còn chưa có đội. Sự vụ xét theo tầng rồi U; đội theo thời gian tới sớm nhất; dừng khi đủ chỗ cho mọi
    người hoặc hết đội. Mỗi lệnh ghi số người đội đó chở; còn thiếu thì lệnh chính ghi rõ phần thiếu. Không đội hỗ trợ
    nào thì lệnh giữ nguyên cảnh báo GĐ0 (AC-F14-10). Trả về (lệnh chính đã cập nhật, lệnh hỗ trợ)."""
    jobs = {i.incident_id: i for i in s.jobs}
    by_team = {t.team_id: t for t in free}
    served = _served(assignments)
    used = {a.team_id for a in assignments}
    guarded: set[str] = set()  # đội với tới một P1 còn chưa có đội: để dành, không đem đi hỗ trợ
    for iid, inc in jobs.items():
        if _tier(inc) == 0 and iid not in served:
            guarded |= s.qualified.get(iid, s.reach.get(iid, set()))
    spare = [t for t in free if t.team_id not in used and t.team_id not in guarded]
    main = list(assignments)
    support: list[Assignment] = []
    order = sorted(
        (k for k, a in enumerate(assignments) if a.incident_id in jobs),
        key=lambda k: (
            _tier(jobs[assignments[k].incident_id]),
            -_priority(jobs[assignments[k].incident_id]),
            k,
        ),
    )
    for k in order:
        a = assignments[k]
        inc, team, people = jobs[a.incident_id], by_team.get(a.team_id), a.people_total
        if team is None or people is None or people <= team.capacity:
            continue
        iid = a.incident_id
        allowed = s.qualified.get(iid, s.reach.get(iid, set()))
        dest = (inc.location.lat or 0.0, inc.location.lon or 0.0)
        eta = {
            t.team_id: travel.seconds((t.lat, t.lon), dest, t.mode)
            for t in spare
            if t.team_id in allowed and (t.team_id, iid) not in failed
        }
        left = people - team.capacity
        picked: list[tuple[Team, int]] = []
        for t in sorted((t for t in spare if t.team_id in eta), key=lambda t: (eta[t.team_id], t.team_id)):
            if left <= 0:
                break
            carried = min(t.capacity, left)
            picked.append((t, carried))
            left -= carried
        if not picked:
            continue
        taken = {t.team_id for t, _ in picked}
        spare = [t for t in spare if t.team_id not in taken]
        warning = (
            None
            if left <= 0
            else f"còn thiếu {left} người: {people} người, {1 + len(picked)} đội chở {people - left}"
        )
        main[k] = a.model_copy(update={"people_carried": team.capacity, "capacity_warning": warning})
        support += [
            _order(inc, t, eta[t.team_id] / 60.0).model_copy(
                update={"people_carried": carried, "capacity_warning": None}
            )
            for t, carried in picked
        ]
    return main, support


def _routed_times(flood: FloodRouting, teams: list[Team], jobs: list[Incident]) -> TravelTimes:
    by_id = {t.team_id: t for t in teams}
    at = {i.incident_id: (i.location.lat or 0.0, i.location.lon or 0.0) for i in jobs}
    table = {
        ((team.lat, team.lon), at[iid], team.mode): leg.seconds
        for (tid, iid), leg in flood.legs.items()
        if (team := by_id.get(tid)) is not None and iid in at
    }
    return _RoutedTimes(table, flood.label())


def _with_relaxed_preferences(
    solve: Callable[[dict[str, set[str]]], list[Assignment]], s: _Screened
) -> list[Assignment]:
    """Giải với ưu tiên (kỹ năng, đội chưa từng báo không tới được); ưu tiên không bao giờ được làm sự vụ nào mất đội (AC-F14-14: "được ưu tiên ... khi có
    đội như vậy", không phải chờ đội đó).

    Có sự vụ không được phục vụ thì giải thêm hai lần: nới ưu tiên cho riêng các sự vụ đó, và bỏ hẳn ưu tiên cho mọi
    sự vụ. Lần nới riêng không đủ khi chính ưu tiên của sự vụ KHÁC chiếm đội duy nhất mà sự vụ thiếu đội cần (ca của
    Tiến ở #103: ca y tế ưu tiên đội X, ca sạt lở bắt buộc X, đội Y không kỹ năng ngồi không). Giữ phương án phục vụ
    nhiều P1 hơn, rồi P2, rồi P3; hòa thì giữ phương án còn tôn trọng ưu tiên."""
    first = solve(s.reach)
    candidates = [first]
    starved = {iid: teams for iid, teams in s.qualified.items() if iid not in _served(first)}
    if not starved and _served(first) >= set(s.reach):
        return first
    if starved:
        candidates.append(solve({**s.reach, **starved}))
    if s.qualified:
        candidates.append(solve({**s.reach, **s.qualified}))
    tiers = {i.incident_id: _tier(i) for i in s.jobs}

    def coverage(assignments: list[Assignment]) -> tuple[int, ...]:
        served = _served(assignments)
        return tuple(sum(1 for iid in served if tiers.get(iid) == k) for k in range(len(TIERS)))

    # max() giữ phần tử đầu khi hòa: thứ tự ứng viên là từ tôn trọng ưu tiên nhiều nhất tới ít nhất.
    return max(candidates, key=coverage)


def _served(assignments: list[Assignment]) -> set[str]:
    return {a.incident_id for a in assignments}


@dataclass
class _Leg:
    """Phần còn lại của một đội sau các tầng đã giải."""

    team: Team
    at: int  # chỉ số điểm trong ma trận: vị trí đội, hoặc việc cuối đã nhận
    free_at_s: int = 0  # giây kể từ lúc đề xuất tới khi đội xong việc cuối
    load: int = 0  # số người đã nhận lên
    tasks: int = 0
    limit: int = (
        MAX_TASKS  # F23: đội đường bộ có tuyến tránh ngập nhận một điểm (chặng nối tiếp chưa định tuyến)
    )

    def has_room(self) -> bool:
        return self.tasks < self.limit and self.load < self.team.capacity


def _solve_vroom(
    jobs: list[Incident],
    teams: list[Team],
    reach: dict[str, set[str]],
    travel: TravelTimes | None = None,
    single: frozenset[str] = frozenset(),
) -> list[Assignment]:
    travel = travel or _travel()
    import numpy as np

    points: list[tuple[float, float]] = [(t.lat, t.lon) for t in teams] + [
        (i.location.lat, i.location.lon)  # type: ignore[misc]
        for i in jobs
    ]
    # dtype C "unsigned int": trên Windows numpy "uint32" mang mã kiểu 'L' và bị pybind11 từ chối
    # ("Incompatible buffer format"). Mỗi tầng dựng _vroom.Matrix mới từ mảng này (xem _solve_tier).
    matrices = {
        mode: np.asarray([[travel.seconds(a, b, mode) for b in points] for a in points], dtype=np.uintc)
        for mode in sorted({t.mode for t in teams})
    }
    # Sự vụ đông hơn mọi đội vẫn được xét: coi như lấp đầy một đội (đội quay lại chở tiếp). Lệnh vẫn ghi số người thật
    # và cảnh báo vượt sức chứa (``_order``). Mức kẹp là đội lớn nhất TRONG TẦM VỚI của chính sự vụ đó: kẹp theo đội
    # lớn nhất cả danh sách thì một đội lớn quá tầm với làm sự vụ vô nghiệm với mọi đội gần, và nó rơi oan vào "thiếu
    # đội" trong khi đội gần đang rảnh.
    cap = {
        inc.incident_id: max(t.capacity for t in teams if t.team_id in reach[inc.incident_id]) for inc in jobs
    }
    legs = [_Leg(team=t, at=k, limit=1 if t.team_id in single else MAX_TASKS) for k, t in enumerate(teams)]
    assignments: list[Assignment] = []
    for tier in range(len(TIERS)):
        # Tầng trên còn sự vụ đông hơn đội đã nhận: đội rảnh để dành hỗ trợ nó (``_support``), tầng này không có lượt hai
        upper_short = any(a.capacity_warning for a in assignments)
        # Lượt hai cho sự vụ đông hơn đội còn rảnh (đội lớn đã nhận việc khác): mỗi đội CHƯA có việc nào nhận một sự vụ
        # như vậy, kèm cảnh báo nhiều chuyến, trước khi tầng dưới được xét. Không có lượt này thì P1 đông người nằm lại
        # "thiếu đội" trong khi đội nhỏ rảnh, hay đi đón P2 (AC-F14-01).
        for overfull in (False,) if upper_short else (False, True):
            open_legs = [leg for leg in legs if leg.has_room() and not (overfull and leg.tasks)]
            open_ids = {leg.team.team_id for leg in open_legs}
            served = _served(assignments)
            # Việc không còn đội mở nào trong tầm với thì không đưa vào: nó ở lại "thiếu đội".
            tier_jobs = [
                (len(teams) + j, inc)
                for j, inc in enumerate(jobs)
                if _tier(inc) == tier and inc.incident_id not in served and reach[inc.incident_id] & open_ids
            ]
            if tier_jobs and open_legs:
                assignments += _solve_tier(tier_jobs, open_legs, matrices, cap, reach, overfull=overfull)
    return assignments


def _solve_tier(
    tier_jobs: list[tuple[int, Incident]],
    legs: list[_Leg],
    matrices: dict[TeamMode, Any],
    cap: dict[str, int],
    reach: dict[str, set[str]],
    *,
    overfull: bool = False,
) -> list[Assignment]:
    """Một bài toán VROOM cho một tầng; cập nhật ``legs`` để tầng sau chỉ dùng phần còn lại. ``overfull``: mỗi đội nhận
    một việc đông hơn sức chứa của nó, và việc đó lấp đầy đội.

    Tầm với đi vào bài toán bằng kỹ năng: việc j đòi kỹ năng {j}; đội có kỹ năng j khi căn cứ đội trong tầm với của
    sự vụ j. Đội không có kỹ năng nào thì không nhận được việc nào."""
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
                skills={
                    j for j, (_, inc) in enumerate(tier_jobs) if leg.team.team_id in reach[inc.incident_id]
                },
                max_tasks=1 if overfull else leg.limit - leg.tasks,
                description=leg.team.team_id,
            )
        )
    people: list[int] = []
    for j, (point, inc) in enumerate(tier_jobs):
        people.append(min(inc.people_count or 1, cap[inc.incident_id]))
        problem.add_job(
            vroom.Job(
                id=j,
                location=point,
                default_service=SERVICE_S,
                pickup=vroom.Amount([1 if overfull else people[j]]),
                skills={j},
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
        if leg.team.team_id not in reach[inc.incident_id]:  # lưới an toàn: kỹ năng đã cấm cặp này
            raise RuntimeError(f"VROOM giao {inc.incident_id} cho đội ngoài tầm với {leg.team.team_id}")
        assignments.append(_order(inc, leg.team, (leg.free_at_s + float(row.arrival)) / 60.0))
        leg.at = point
        leg.load = min(leg.load + people[j], leg.team.capacity)
        leg.tasks += 1
    for k, end_s in ends.items():
        legs[k].free_at_s = end_s
    return assignments


def _assign_greedy(
    jobs: list[Incident],
    teams: list[Team],
    reach: dict[str, set[str]] | None,
    travel: TravelTimes | None = None,
) -> list[Assignment]:
    """Phương án dự phòng "đội gần nhất còn rảnh": P1 trước mọi P2, mỗi đội một việc, chỉ đội trong tầm với.

    Đội gần nhất mà lại là đội duy nhất còn lại của một sự vụ cùng tầng chưa xét thì nhường, nếu sự vụ đang xét còn đội
    khác: nhìn trước một bước để sự vụ U cao hơn không lấy mất đội của sự vụ chỉ có một lựa chọn (ca #103)."""
    order = sorted(jobs, key=lambda i: (_tier(i), -_priority(i)))  # P1 luôn trước mọi P2
    free = list(teams)
    assignments: list[Assignment] = []

    def options_of(inc: Incident) -> list[Team]:
        return [t for t in free if reach is None or t.team_id in reach.get(inc.incident_id, set())]

    for k, inc in enumerate(order):
        options = options_of(inc)
        if not options:
            continue
        dest = (inc.location.lat or 0.0, inc.location.lon or 0.0)
        tt = travel or _travel()
        sole: set[str] = set()
        for later in order[k + 1 :]:
            if _tier(later) != _tier(inc):
                break
            left = options_of(later)
            if len(left) == 1:
                sole.add(left[0].team_id)
        spare = [t for t in options if t.team_id not in sole] or options
        best = min(spare, key=lambda t: tt.seconds((t.lat, t.lon), dest, t.mode))
        free.remove(best)
        assignments.append(_order(inc, best, tt.seconds((best.lat, best.lon), dest, best.mode) / 60.0))
    return assignments


def _solve_greedy(
    jobs: list[Incident], teams: list[Team], now: datetime, reach: dict[str, set[str]] | None = None
) -> DispatchPlan:
    """Phương án dự phòng trên ``jobs`` đã sàng; ``reach`` None: mọi đội đều trong tầm với."""
    return _plan("greedy", GREEDY_VERSION, jobs, _assign_greedy(jobs, teams, reach), {}, now)
