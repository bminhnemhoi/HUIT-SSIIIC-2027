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

Trong một tầng, VROOM chỉ cho phương án KHỞI ĐẦU: nó làm tổng thời gian đi đường nhỏ nhất, còn người chờ cần đội tới sớm.
``dispatch/arrival.py`` sửa phương án đó theo giờ tới nơi, theo danh sách mục tiêu có thứ tự của F14 ``research.md`` quyết
định 6. Đầu vào xếp theo mã và mọi trường hợp hòa đều được phá theo mã, nên cùng đầu vào thì cùng phương án (FR-002).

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
import threading
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from importlib.metadata import version as _pkg_version
from typing import TYPE_CHECKING, Any, Literal

from cuunan.dispatch.arrival import MAX_WORK, SERVICE_S, Crew, Need, improve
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
# Hai lần đề xuất cùng lúc giải ngoài khóa kho (``dispatch/proposal.py``): thư viện C++ của VROOM chỉ chạy một bài một lúc.
_VROOM_LOCK = threading.Lock()

MAX_TASKS = 3  # số sự vụ tối đa một đội nhận trong một phương án
SPEED_KMH = {TeamMode.CA_NO: 12.0, TeamMode.DUONG_BO: 20.0, TeamMode.DI_BO: 3.5}
DETOUR = 1.4
MATRIX_NOTE = "uoc-luong-duong-chim-bay-x1.4 (chua co OSRM/vung ngap)"
TIERS: tuple[Priority, ...] = (Priority.P1, Priority.P2)  # thứ tự giải; tầng trên luôn giải trước
_ELIGIBLE = set(TIERS)
DEFAULT_MAX_KM = 80.0  # [Mục tiêu] ngưỡng tầm với (AC-F14-06); cấu hình: CUUNAN_DISPATCH_MAX_KM
GREEDY_VERSION = "greedy-v1"
ARRIVAL_VERSION = "gio-toi-2"  # bước sửa theo giờ tới nơi (``arrival.py``), ghi vào ``solver_version``
EXPLORATION = 0  # mức tìm của VROOM (0 đến 5); chỉ cần phương án khởi đầu, xem plan.md "Số đo thời gian giải"
TIE_SCALE = 1009  # một giây đi đường trong chi phí của VROOM; phần lẻ để phá hòa, xem ``_costs``
MAX_COST = 2**32 - 1  # VROOM từ chối bài toán khi tổng chi phí lớn nhất có thể có vượt số này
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

    def by_table(self, a: tuple[float, float], b: tuple[float, float], mode: TeamMode) -> bool:
        return mode not in self.tables and super().by_table(a, b, mode)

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
    held_off: frozenset[tuple[str, str]] = frozenset(),
) -> _Screened:
    """Tách sự vụ vào bộ giải (kèm tập đội được phép nhận) khỏi sự vụ chắc chắn chưa có đội (kèm lý do).

    Không còn đội rảnh nào trong tầm với: ``NGOAI_TAM_VOI`` khi không đội nào của danh sách (kể cả đội đang bận) có căn
    cứ trong tầm với, tức là vị trí cần kiểm lại; ngược lại ``THIEU_DOI`` (đội trong tầm với đang bận, hoặc chưa có đội
    nào). Có bảng kỹ năng đã duyệt (GĐ1): có đội rảnh trong tầm với nhưng không đội nào đủ kỹ năng thì
    ``THIEU_KY_NANG``; có đội đủ kỹ năng mang kỹ năng ưu tiên thì chỉ các đội đó được phép, kèm tập đủ kỹ năng để nới.
    ``blocked``: cặp (đội, sự vụ) không tới được vì vùng ngập (F23); có đội rảnh trong tầm với mà mọi cặp đều bị chặn
    thì ``KHONG_TOI_DUOC``. ``failed``: cặp (đội, sự vụ) mà đội đã đi và báo không tiếp cận được; đội đó nhường đội khác
    đủ điều kiện, và chỉ được xét lại khi không còn đội ưu tiên nào. ``held_off``: cặp không được đề xuất, coi như đội đang
    bận với riêng sự vụ đó."""
    out = _Screened([], {}, {}, {})
    for inc in queued:
        iid = inc.incident_id
        if inc.location.in_area is False:
            out.reasons[iid] = UnassignedReason.NGOAI_DIA_BAN
            continue
        near = [t for t in free if _within(t, inc, max_km) and (t.team_id, iid) not in held_off]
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


def _order(
    inc: Incident, team: Team, eta_minutes: float, *, by_table: bool = False, off_road_m: int = 0
) -> Assignment:
    """Một lệnh, ghi số người thật và cảnh báo khi vượt sức chứa của đội nhận lệnh (AC-F14-10; không cắt).

    ``by_table``: mọi chặng từ căn cứ tới đây đều đọc từ bảng theo đường; thiếu một chặng thì cả thời gian là ước lượng.
    ``off_road_m``: xe dừng cách nơi cần tới bao xa; chỉ biết khi có bảng, và chỉ có nghĩa với đội đi xe."""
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
        route_source="bang_luu_san" if by_table and team.mode != TeamMode.CA_NO else "uoc_luong",
        off_road_m=off_road_m if by_table and team.mode == TeamMode.DUONG_BO else 0,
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
    far = travel.off_road_m((lat, lon))
    return _order(inc, team, seconds / 60.0, by_table=not estimated, off_road_m=far), estimated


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
                "off_road_m": round(leg.off_road_m) if a.mode == TeamMode.DUONG_BO else 0,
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
    held_off: frozenset[tuple[str, str]] = frozenset(),
) -> DispatchPlan:
    """Phương án ở ``DE_XUAT``. ``teams`` là danh sách đội của địa bàn (mọi trạng thái): chỉ đội ``SAN_SANG`` được giao,
    nhưng cả danh sách dùng để phân biệt "ngoài tầm với" với "thiếu đội". ``max_km``: ngưỡng tầm với (cấu hình).
    ``skills``: bảng kỹ năng đã duyệt (GĐ1, AC-F14-14); ``None`` thì không xét kỹ năng, như GĐ0. ``road``: bảng thời
    gian theo đường (GĐ1, AC-F14-16); ``None`` hay điểm bảng không phủ thì ước lượng, và nhãn nguồn nói rõ.
    ``flood``: tuyến tránh ngập đã hỏi trước, ngoài khóa kho (F23, ``dispatch.flood.prefetch_routes``); ``None`` thì
    như GĐ0. Có tuyến thì bảng theo đường bị bỏ qua (bảng chưa tránh vùng ngập) và mỗi đội đường bộ nhận một điểm.
    ``matrix``: ma trận Goong đã lấy sẵn ngoài khóa kho (#16, ``CUUNAN_ROUTING_PROVIDER=goong``); có tuyến tránh ngập
    thì bỏ qua. Phương tiện Goong không phủ thì như không có ``matrix``.
    ``failed``: cặp (đội, sự vụ) đội đã báo không tiếp cận được: ưu tiên đội khác, không có thì vẫn đề xuất đội cũ.
    ``held_off``: cặp vừa bị thu hồi lệnh mà đội chưa có tin: không đề xuất; hết đội khác thì ``THIEU_DOI``."""
    queued = _queued(incidents)
    free = [t for t in teams if t.status == TeamStatus.SAN_SANG]
    blocked = flood.unreachable if flood is not None else frozenset()
    s = _screen(queued, free, teams, max_km, skills, blocked, failed, held_off)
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
    # Theo giờ báo và chỗ, không theo mã: mã sự vụ sinh ngẫu nhiên, xếp theo nó thì hai lần phát lại cùng một kịch bản cho
    # hai phương án khác nhau. Mã chỉ để phá hòa cuối cùng, để kết quả không theo thứ tự dòng đầu vào.
    jobs = sorted(s.jobs, key=lambda i: (i.first_reported_at, i.location.lat, i.location.lon, i.incident_id))
    teams_by_id = sorted(free, key=lambda t: t.team_id)
    # Cặp (đội, sự vụ) mà lệnh không đưa đội tới tận nơi: xe dừng ở mép nước, hoặc đội đã báo không tiếp cận được.
    short = failed
    if flood is not None:
        short |= {pair for pair, leg in flood.legs.items() if leg.access_point_only}
    problem = _Problem(jobs, teams_by_id, s, travel, single, short, failed)
    try:
        version = f"pyvroom-{_pkg_version('pyvroom')}"
        solver_name: Literal["vroom", "greedy"] = "vroom"
        assignments = _main_orders(problem, _solve_vroom)
    except Exception:  # VROOM lỗi thì vẫn phải có phương án, có ghi log
        log.exception("VROOM lỗi, dùng phương án greedy")
        version, solver_name = GREEDY_VERSION, "greedy"
        # Phương án dự phòng giao mỗi đội một việc (``DispatchPlan`` kiểm luật này), bắt đầu từ luật "đội gần nhất".
        problem.single = frozenset(t.team_id for t in teams_by_id)
        assignments = _main_orders(problem, _start_nearest)
    assignments, support = _support(assignments, s, teams_by_id, travel, failed)
    version = f"{version}+{ARRIVAL_VERSION}"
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
        by_table = {
            t.team_id for t in spare if t.team_id in eta and travel.by_table((t.lat, t.lon), dest, t.mode)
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
            _order(
                inc,
                t,
                eta[t.team_id] / 60.0,
                by_table=t.team_id in by_table,
                off_road_m=travel.off_road_m(dest),
            ).model_copy(update={"people_carried": carried, "capacity_warning": None})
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


def _served(assignments: list[Assignment]) -> set[str]:
    return {a.incident_id for a in assignments}


@dataclass
class _Leg:
    """Phần còn lại của một đội sau các lệnh đã giao."""

    team: Team
    at: int  # chỉ số điểm trong ma trận: vị trí đội, hoặc việc cuối đã nhận
    free_at_s: int = 0  # giây kể từ lúc đề xuất tới khi đội xong việc cuối
    load: int = 0  # số người đã nhận lên
    tasks: int = 0
    by_table: bool = True  # mọi chặng tới giờ đều đọc từ bảng theo đường
    limit: int = (
        MAX_TASKS  # F23: đội đường bộ có tuyến tránh ngập nhận một điểm (chặng nối tiếp chưa định tuyến)
    )

    def seats(self) -> int:
        return max(0, self.team.capacity - self.load)

    def has_room(self) -> bool:
        return self.tasks < self.limit and self.load < self.team.capacity


@dataclass
class _Problem:
    """Đầu vào của bộ giải sau khi sàng. ``jobs`` và ``teams`` xếp theo mã."""

    jobs: list[Incident]
    teams: list[Team]
    screened: _Screened
    travel: TravelTimes
    single: frozenset[str]  # đội chỉ nhận một điểm
    short: frozenset[tuple[str, str]]  # cặp (đội, sự vụ) mà lệnh không đưa đội tới tận nơi
    failed: frozenset[tuple[str, str]]

    def allowed(self, inc: Incident) -> set[str]:
        """Đội được phép nhận sự vụ, kể cả đội ngoài nhóm ưu tiên."""
        iid = inc.incident_id
        return self.screened.qualified.get(iid, self.screened.reach[iid])


# Phương án khởi đầu của một bậc: chỉ số việc của từng đội trong ``legs``.
_Start = Callable[[_Problem, list[tuple[int, Incident]], list[_Leg], dict[TeamMode, Any]], list[list[int]]]


def _seconds(p: _Problem) -> dict[TeamMode, list[list[int]]]:
    """Giây giữa các điểm, theo phương tiện: đội trước, sự vụ sau. Ô không ai đọc (về căn cứ, căn cứ của đội đi phương
    tiện khác) để 0."""
    bases = [(t.lat, t.lon) for t in p.teams]
    places = [(i.location.lat or 0.0, i.location.lon or 0.0) for i in p.jobs]
    n = len(bases) + len(places)
    out = {}
    for mode in sorted({t.mode for t in p.teams}):
        rows = [[0] * n for _ in range(n)]
        for a, point in enumerate(bases + places):
            if a >= len(bases) or p.teams[a].mode == mode:
                rows[a][len(bases) :] = [p.travel.seconds(point, b, mode) for b in places]
        out[mode] = rows
    return out


def _main_orders(p: _Problem, start: _Start) -> list[Assignment]:
    """Lệnh chính của mọi sự vụ, theo bậc (research.md quyết định 6): P1 trên mọi đội, rồi P2 trên phần còn lại.

    Khi một P1 còn thiếu chỗ thì P2 đông hơn chỗ của đội phải chờ: đội rảnh để dành hỗ trợ P1 (``_support``) trước, đội nào
    vẫn rảnh sau đó mới nhận P2 đông người."""
    seconds = _seconds(p)
    legs = [
        _Leg(team=t, at=k, limit=1 if t.team_id in p.single else MAX_TASKS) for k, t in enumerate(p.teams)
    ]
    points = [(len(p.teams) + j, inc) for j, inc in enumerate(p.jobs)]
    urgent, later = ([x for x in points if _tier(x[1]) == k] for k in range(len(TIERS)))
    orders = _solve_tier(p, urgent, legs, seconds, start)
    if not any(a.capacity_warning for a in orders):
        return orders + _solve_tier(p, later, legs, seconds, start)
    orders += _solve_tier(p, later, legs, seconds, start, overfull=False)
    _, support = _support(orders, p.screened, p.teams, p.travel, p.failed)
    helping, served = {a.team_id for a in support}, _served(orders)
    spare = [leg for leg in legs if not leg.tasks and leg.team.team_id not in helping]
    waiting = [x for x in later if x[1].incident_id not in served]
    return orders + _solve_tier(p, waiting, spare, seconds, start)


def _solve_tier(
    p: _Problem,
    tier_jobs: list[tuple[int, Incident]],
    legs: list[_Leg],
    seconds: dict[TeamMode, list[list[int]]],
    start: _Start,
    *,
    overfull: bool = True,
) -> list[Assignment]:
    """Giao một bậc: phương án khởi đầu, rồi sửa cho đội tới sớm hơn (``arrival.improve``). Cập nhật ``legs`` để bậc sau chỉ
    dùng phần còn lại. ``overfull``: đội chưa có việc được nhận riêng một sự vụ đông hơn số chỗ của nó."""
    legs = [leg for leg in legs if leg.has_room()]
    open_ids = {leg.team.team_id for leg in legs}
    tier_jobs = [x for x in tier_jobs if p.allowed(x[1]) & open_ids]
    if not tier_jobs:
        return []
    at = [point for point, _ in tier_jobs]
    between = {mode: [[rows[a][b] for b in at] for a in at] for mode, rows in seconds.items()}
    needs = [Need(people=inc.people_count or 1, urgency=max(1, _priority(inc))) for _, inc in tier_jobs]
    crews = []
    for leg in legs:
        tid, mode = leg.team.team_id, leg.team.mode
        ids = [inc.incident_id for _, inc in tier_jobs]
        crews.append(
            Crew(
                free_at_s=leg.free_at_s,
                seats=leg.seats(),
                stops=leg.limit - leg.tasks,
                idle=overfull and not leg.tasks,
                first=[seconds[mode][leg.at][b] for b in at],
                between=between[mode],
                allowed=frozenset(j for j, (_, inc) in enumerate(tier_jobs) if tid in p.allowed(inc)),
                favoured=frozenset(j for j, iid in enumerate(ids) if tid in p.screened.reach[iid]),
                short=frozenset(j for j, iid in enumerate(ids) if (tid, iid) in p.short),
            )
        )
    orders: list[Assignment] = []
    places = [(t.lat, t.lon) for t in p.teams] + [
        (i.location.lat or 0.0, i.location.lon or 0.0) for i in p.jobs
    ]
    # Bậc P1 được tìm kỹ gấp đôi: để sót một P1 nặng hơn để sót một P2.
    budget = MAX_WORK if _tier(tier_jobs[0][1]) == 0 else MAX_WORK // 2
    trips = improve(needs, crews, start(p, tier_jobs, legs, seconds), budget)
    for leg, trip in zip(legs, trips, strict=True):
        for j in trip:
            point, inc = tier_jobs[j]
            arrival = leg.free_at_s + seconds[leg.team.mode][leg.at][point]
            leg.by_table &= p.travel.by_table(places[leg.at], places[point], leg.team.mode)
            far = p.travel.off_road_m(places[point])
            orders.append(_order(inc, leg.team, arrival / 60.0, by_table=leg.by_table, off_road_m=far))
            leg.at, leg.free_at_s = point, arrival + SERVICE_S
            leg.load += needs[j].people
            leg.tasks += 1
    return orders


def _solve_vroom(
    p: _Problem,
    tier_jobs: list[tuple[int, Incident]],
    legs: list[_Leg],
    seconds: dict[TeamMode, Any],
) -> list[list[int]]:
    """Phương án khởi đầu của một bậc: tổng thời gian đi nhỏ nhất, chỉ với đội được ưu tiên (``_Screened.reach``).

    Tầm với và kỹ năng đi vào bài toán bằng kỹ năng của VROOM: việc j đòi kỹ năng {j}; đội có kỹ năng j khi được phép nhận
    sự vụ j. Sự vụ đông hơn mọi đội còn trống được coi như lấp đầy đội lớn nhất trong số đó."""
    import numpy as np
    import vroom
    from vroom import _vroom

    reach = p.screened.reach
    problem = vroom.Input()
    # Ma trận chỉ gồm điểm của bậc này: chỗ đội đang đứng, rồi sự vụ. Có điểm của P2 ở đây thì phần lẻ phá hòa của P1 đổi
    # theo P2, và P1 có thể nhận đội khác.
    here = [leg.at for leg in legs] + [point for point, _ in tier_jobs]
    for mode in sorted({leg.team.mode for leg in legs}):
        # dtype C "unsigned int": trên Windows numpy "uint32" mang mã kiểu 'L' và bị pybind11 từ chối ("Incompatible
        # buffer format"). Mỗi bài toán một Matrix mới: truyền lại Matrix đã dùng làm sập tiến trình (access violation).
        durations = np.asarray(seconds[mode], dtype=np.int64)[np.ix_(here, here)]
        costs = _costs(durations, len(legs) + len(tier_jobs))
        problem.set_durations_matrix(mode.value, _vroom.Matrix(durations.astype(np.uintc)))
        problem.set_costs_matrix(mode.value, _vroom.Matrix(costs.astype(np.uintc)))
    for k, leg in enumerate(legs):
        problem.add_vehicle(
            vroom.Vehicle(
                id=k,
                start=k,
                profile=leg.team.mode.value,
                capacity=[leg.seats()],
                skills={
                    j for j, (_, inc) in enumerate(tier_jobs) if leg.team.team_id in reach[inc.incident_id]
                },
                max_tasks=leg.limit - leg.tasks,
                description=leg.team.team_id,
            )
        )
    for j, (_, inc) in enumerate(tier_jobs):
        largest = max((g.seats() for g in legs if g.team.team_id in reach[inc.incident_id]), default=0)
        problem.add_job(
            vroom.Job(
                id=j,
                location=len(legs) + j,
                default_service=SERVICE_S,
                pickup=vroom.Amount([min(inc.people_count or 1, max(1, largest))]),
                skills={j},
                priority=_priority(inc),
                description=inc.incident_id,
            )
        )
    with _VROOM_LOCK:
        sol = problem.solve(exploration_level=EXPLORATION, nb_threads=1)
    trips: list[list[int]] = [[] for _ in legs]
    for row in sol.routes.itertuples(index=False):
        row: Any = row  # namedtuple động của pandas: vehicle_id, type, arrival, id, ...
        if row.type == "job":
            trips[int(row.vehicle_id)].append(int(row.id))
    return trips


def _costs(durations: Any, stops: int) -> Any:
    """Chi phí cho VROOM: số giây, cộng một phần lẻ cố định theo cặp điểm, luôn nhỏ hơn một giây đi đường.

    Hai phương án cùng tổng số giây thì VROOM trả về lúc này lúc khác, kể cả khi chạy một luồng (F23 T044); có phần lẻ thì
    chúng không còn bằng nhau. Bài toán càng lớn thì phần lẻ càng thô, để tổng của ``stops`` chặng dài nhất vẫn dưới
    ``MAX_COST``."""
    import numpy as np

    scale = max(1, min(TIE_SCALE, MAX_COST // (stops * (int(durations.max()) + 1))))
    a, b = np.indices(durations.shape, dtype=np.int64)
    return durations * scale + (31 * a * a + 577 * a * b + 7 * b * b + 3 * b) % scale


def _start_nearest(
    p: _Problem,
    tier_jobs: list[tuple[int, Incident]],
    legs: list[_Leg],
    seconds: dict[TeamMode, Any],
) -> list[list[int]]:
    """Phương án khởi đầu khi VROOM hỏng: luật "đội gần nhất còn rảnh" trên các đội chưa có việc."""
    idle = {leg.team.team_id: k for k, leg in enumerate(legs) if not leg.tasks}
    index = {inc.incident_id: j for j, (_, inc) in enumerate(tier_jobs)}
    trips: list[list[int]] = [[] for _ in legs]
    teams = [leg.team for leg in legs if not leg.tasks]
    for a in _assign_greedy([inc for _, inc in tier_jobs], teams, p.screened.reach, p.travel):
        trips[idle[a.team_id]].append(index[a.incident_id])
    return trips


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
