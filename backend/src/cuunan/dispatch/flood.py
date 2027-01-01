"""Thời gian đường bộ tránh vùng ngập cho bộ giải (F23 T014 dạng gọn, T017, T031; research.md R2, R3, R6, R11).

``prefetch_routes`` hỏi bộ định tuyến (cổng ``cuunan.geo.routing.Router``) tuyến từ căn cứ mỗi đội đường bộ còn rảnh tới
mỗi sự vụ trong tầm với, tránh mọi đa giác của lớp chặn. Hàm không đụng kho: bên gọi chụp đội, sự vụ và lớp chặn dưới
``store.lock`` rồi gọi hàm này NGOÀI khóa (R11), vì chờ mạng trong khóa làm cả bàn trực đứng.

Mỗi cặp đội–sự vụ đường bộ ra đúng một trong ba kết quả:

- **có tuyến** (``tranh_ngap``): tuyến đã được kiểm lại bằng ``geo.closures.crosses``, không tin bộ định tuyến (FR-001).
  Sự vụ nằm trong vùng ngập thì tuyến dừng ở điểm tiếp cận ngoài mép (``access_point_only``) và thời gian chỉ tính
  chặng đường bộ; chặng cuối là việc của đường thủy (R3).
- **không tới được**: bộ định tuyến nói không có đường, căn cứ đội nằm trong vùng ngập, hoặc không có điểm tiếp cận.
  Cặp bị cấm trong bộ giải; KHÔNG thay bằng ước lượng (FR-007).
- **ước lượng** (``uoc_luong``): bộ định tuyến quá hạn, lỗi, hoặc trả tuyến cắt vùng chặn. Thời gian là đường chim bay
  như GĐ0, cờ ``crosses_closure`` khi đường thẳng cắt lớp chặn, và cặp được đếm vào ``fallback_pairs`` (FR-014).
  Quá hạn hay lỗi một lần thì bộ định tuyến bị coi là vắng cho cả lượt: không bắt người chỉ huy chờ n lần thời hạn. Căn cứ
  hoặc sự vụ ở ngoài vùng có dữ liệu đường, hay tệp mạng đường thiếu hoặc hỏng, thì chỉ các cặp đó phải ước lượng: thiếu dữ
  liệu không phải là không tới được.

Bản gọn: chỉ tính chặng từ căn cứ tới sự vụ, nên khi có tuyến, mỗi đội đường bộ nhận MỘT điểm mỗi phương án (chặng nối
tiếp giữa hai sự vụ chưa được định tuyến). Ca nô không theo đường bộ (``mat_nuoc``, R7; giữ thời gian ước lượng của GĐ0,
gồm hệ số 1,4: Vai A quyết giữ ngày 31/12/2026). Đội đi bộ giữ ước lượng, kèm cờ cắt vùng chặn.
"""

from __future__ import annotations

import logging
import threading
from collections.abc import Iterable, Mapping, Sequence
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field, replace
from typing import Literal

from cuunan.dispatch.solver import DEFAULT_MAX_KM, DETOUR, ROUTED_MODES, _travel_s, _within, eligible
from cuunan.domain.enums import TeamMode, TeamStatus
from cuunan.domain.models import Assignment, ClosureLayer, DispatchPlan, Incident, Team
from cuunan.geo.closures import DEFAULT_TOLERANCE_M, access_point, containing, crosses, snapshot
from cuunan.geo.coords import haversine_m
from cuunan.geo.routing import (
    LatLon,
    LonLat,
    OutsideRoadDataError,
    RoadDataMissingError,
    Route,
    RouteNotFoundError,
    Router,
)

log = logging.getLogger(__name__)

WORKERS = 4  # [Mục tiêu] số lượt gọi bộ định tuyến song song (R2: "gọi song song có giới hạn")
NOT_APPLIED = "chưa áp dụng vùng ngập: "
NO_ANSWER = NOT_APPLIED + "bộ định tuyến không trả lời"
OUTSIDE_DATA = NOT_APPLIED + "căn cứ đội hoặc nơi cần cứu ở ngoài vùng có dữ liệu đường"
BAD_ROUTES = NOT_APPLIED + "tuyến của bộ định tuyến cắt vùng chặn"

Pair = tuple[str, str]  # (team_id, incident_id)


@dataclass(frozen=True, slots=True)
class Leg:
    """Chặng đường bộ từ căn cứ đội tới sự vụ (hoặc tới điểm tiếp cận ở mép vùng ngập)."""

    seconds: int
    source: Literal["tranh_ngap", "uoc_luong"]
    coords: tuple[LatLon, ...]  # (vĩ độ, kinh độ)
    meters: float
    access_point_only: bool = False
    crosses_closure: bool = False
    off_road_m: float = 0.0


@dataclass
class FloodRouting:
    """Kết quả hỏi bộ định tuyến cho một lần đề xuất. Không chứa dữ liệu cá nhân; tọa độ chỉ ở bộ nhớ, không vào nhật
    ký (nhật ký chỉ ghi ``route_ref`` và băm hình học)."""

    layer: ClosureLayer
    snapshot: str  # ``layer_id@băm`` hoặc "chưa áp dụng vùng ngập: <lý do>"
    router_source: str
    legs: dict[Pair, Leg] = field(default_factory=dict)
    unreachable: frozenset[Pair] = frozenset()
    fallback_pairs: int = 0
    router_down: bool = False
    points: dict[str, LatLon] = field(default_factory=dict)  # team_id / incident_id → vị trí lúc chụp
    tolerance_m: float = DEFAULT_TOLERANCE_M

    @property
    def routed(self) -> bool:
        return any(leg.source == "tranh_ngap" for leg in self.legs.values())

    def label(self) -> str:
        """Nhãn nguồn thời gian (``travel_time_source``), chữ không dấu như các nhãn nguồn khác."""
        if not self.routed:
            return f"uoc-luong-duong-chim-bay-x{DETOUR} (khong tranh duoc vung ngap)"
        tail = f"+uoc-luong({self.fallback_pairs} cap)" if self.fallback_pairs else ""
        return f"tranh-ngap:{self.router_source}{tail}"

    def straight_crosses(self, a: LatLon, b: LatLon) -> bool:
        return crosses(self.layer, [a, b], self.tolerance_m)


def _point(inc: Incident) -> LatLon:
    lat, lon = inc.location.lat, inc.location.lon
    if lat is None or lon is None:  # ``eligible`` đã loại sự vụ thiếu tọa độ
        raise ValueError(f"sự vụ {inc.incident_id} không có tọa độ")
    return (lat, lon)


def prefetch_routes(
    router: Router,
    layer: ClosureLayer,
    teams: Iterable[Team],
    incidents: Iterable[Incident],
    *,
    max_km: float = DEFAULT_MAX_KM,
    tolerance_m: float = DEFAULT_TOLERANCE_M,
    workers: int = WORKERS,
) -> FloodRouting | None:
    """Tuyến cho mọi cặp đội đường bộ rảnh – sự vụ trong tầm với. ``None`` khi lớp chặn rỗng: không có gì để tránh,
    bộ giải chạy như GĐ0 và nhãn của GĐ0 vẫn đúng."""
    if not layer.polygons:
        return None
    teams, incidents = list(teams), list(incidents)
    jobs = eligible(incidents)
    points: dict[str, LatLon] = {t.team_id: (t.lat, t.lon) for t in teams}
    points.update({i.incident_id: _point(i) for i in jobs})
    exclude: list[Sequence[LonLat]] = [p.rings[0] for p in layer.polygons]

    unreachable: set[Pair] = set()
    asks: dict[tuple[LatLon, LatLon], list[tuple[Pair, bool, LatLon]]] = {}
    for t in teams:
        if t.status != TeamStatus.SAN_SANG or t.mode not in ROUTED_MODES:
            continue
        base = (t.lat, t.lon)
        base_flooded = containing(layer, *base) is not None
        for inc in jobs:
            if not _within(t, inc, max_km):
                continue
            pair, target = (t.team_id, inc.incident_id), _point(inc)
            if base_flooded:  # xe không ra khỏi căn cứ bằng đường bộ (R3)
                unreachable.add(pair)
                continue
            dest, at_edge = target, containing(layer, *target) is not None
            if at_edge:
                edge = access_point(layer, base, target)
                if edge is None:
                    unreachable.add(pair)
                    continue
                dest = edge
            asks.setdefault((base, dest), []).append((pair, at_edge, target))

    down = threading.Event()
    no_data: set[str] = set()  # lý do thiếu dữ liệu, theo lời bộ định tuyến

    def ask(od: tuple[LatLon, LatLon]) -> Route | Literal["none", "down", "bad", "outside", "missing"]:
        if down.is_set():
            return "down"
        try:
            route = router.route(od[0], od[1], exclude=exclude)
        except RouteNotFoundError:
            return "none"
        except OutsideRoadDataError:
            return "outside"
        except RoadDataMissingError as exc:
            no_data.add(str(exc))
            return "missing"
        except Exception:  # quá hạn, lỗi có kiểu hay lỗi lạ của dịch vụ: coi là vắng cho cả lượt
            log.warning("bộ định tuyến %s không trả lời; dùng ước lượng", router.name, exc_info=True)
            down.set()
            return "down"
        if len(route.coords) < 2 or crosses(layer, route.coords, tolerance_m):
            log.warning("bộ định tuyến %s trả tuyến cắt vùng chặn; không nhận", router.name)
            return "bad"
        return route

    order = sorted(asks)  # tất định: cùng đầu vào thì cùng thứ tự gọi
    answers: dict[tuple[LatLon, LatLon], Route | str] = {}
    if order:
        answers[order[0]] = ask(order[0])  # lượt dò: dịch vụ vắng thì biết ngay, không mở cả loạt lời gọi
        with ThreadPoolExecutor(max_workers=max(1, min(workers, len(order) - 1))) as pool:
            answers.update(zip(order[1:], pool.map(ask, order[1:]), strict=True))

    legs: dict[Pair, Leg] = {}
    fallback = 0
    source = router.name
    for od in order:
        answer = answers[od]
        for pair, at_edge, target in asks[od]:
            if answer == "none":
                unreachable.add(pair)
            elif isinstance(answer, Route):
                source = answer.source
                legs[pair] = Leg(
                    seconds=round(answer.seconds),
                    source="tranh_ngap",
                    coords=tuple(answer.coords),
                    meters=answer.meters,
                    access_point_only=at_edge,
                    off_road_m=answer.off_road_m,
                )
            else:
                fallback += 1
                base = od[0]
                legs[pair] = Leg(
                    seconds=_travel_s(base, target, _mode_of(teams, pair[0])),
                    source="uoc_luong",
                    coords=(base, target),
                    meters=haversine_m(*base, *target),
                    crosses_closure=crosses(layer, [base, target], tolerance_m),
                )

    routed = any(leg.source == "tranh_ngap" for leg in legs.values())
    if routed or not fallback:
        label = snapshot(layer)
    elif down.is_set():
        label = NO_ANSWER
    elif "bad" in answers.values():
        label = BAD_ROUTES
    elif no_data:
        label = NOT_APPLIED + min(no_data)
    else:
        label = OUTSIDE_DATA
    return FloodRouting(
        layer=layer,
        snapshot=label,
        router_source=source,
        legs=legs,
        unreachable=frozenset(unreachable),
        fallback_pairs=fallback,
        router_down=down.is_set(),
        points=points,
        tolerance_m=tolerance_m,
    )


def drop_moved(flood: FloodRouting, teams: Iterable[Team], incidents: Iterable[Incident]) -> FloodRouting:
    """Bỏ kết quả của mọi cặp có đội hay sự vụ đã đổi chỗ sau lúc hỏi bộ định tuyến (người trực sửa vị trí): tuyến đó dẫn
    tới chỗ cũ. Cặp bị bỏ được tính như sự vụ tới sau lúc hỏi: ước lượng, có đếm."""
    now = {t.team_id: (t.lat, t.lon) for t in teams} | {
        i.incident_id: _point(i) for i in eligible(list(incidents))
    }
    moved = {k: at for k, at in now.items() if flood.points.get(k, at) != at}
    if not moved:
        return flood
    return replace(
        flood,
        legs={pair: leg for pair, leg in flood.legs.items() if moved.keys().isdisjoint(pair)},
        unreachable=frozenset(pair for pair in flood.unreachable if moved.keys().isdisjoint(pair)),
        points=flood.points | moved,
    )


def mark_crossing(
    a: Assignment, line: Sequence[LatLon], layer: ClosureLayer, tolerance_m: float = DEFAULT_TOLERANCE_M
) -> Assignment:
    """Lệnh kèm cờ cắt vùng của ``line``: đường thẳng từ căn cứ, qua các điểm dừng trước, tới sự vụ. Ca nô và lệnh đã có
    tuyến tránh thì giữ nguyên."""
    if a.mode == TeamMode.CA_NO or a.route_source == "tranh_ngap":
        return a
    crossed = crosses(layer, line, tolerance_m)
    drawn = crossed and crosses(layer, line, tolerance_m, drawn_only=True)
    return Assignment.model_validate({**a.model_dump(), "crosses_closure": crossed, "crosses_drawn": drawn})


def mark_crossings(
    plan: DispatchPlan,
    layer: ClosureLayer,
    teams: Mapping[str, Team],
    incidents: Mapping[str, Incident],
    tolerance_m: float = DEFAULT_TOLERANCE_M,
) -> DispatchPlan:
    """Cờ cắt vùng cho mọi lệnh đường bộ và đi bộ chưa có tuyến tránh, cả lệnh hỗ trợ. Khi không có bộ định tuyến, đây là
    thứ duy nhất cho người chỉ huy biết một lệnh đi qua vùng chặn vừa vẽ: máy chưa tránh được, chỉ báo.

    Đội nhận nhiều điểm đi lần lượt theo giờ tới, nên chặng trước đã cắt vùng thì các lệnh sau cũng cắt."""
    lines = {t.team_id: [(t.lat, t.lon)] for t in teams.values()}
    marked: dict[Pair, Assignment] = {}
    for a in sorted((*plan.assignments, *plan.support_assignments), key=lambda a: a.eta_minutes):
        line = lines[a.team_id]
        line.append(_point(incidents[a.incident_id]))
        marked[(a.team_id, a.incident_id)] = mark_crossing(a, line, layer, tolerance_m)
    return plan.model_copy(
        update={
            "assignments": [marked[(a.team_id, a.incident_id)] for a in plan.assignments],
            "support_assignments": [marked[(a.team_id, a.incident_id)] for a in plan.support_assignments],
        }
    )


def _mode_of(teams: list[Team], team_id: str):
    return next(t.mode for t in teams if t.team_id == team_id)


__all__ = [
    "BAD_ROUTES",
    "NOT_APPLIED",
    "NO_ANSWER",
    "OUTSIDE_DATA",
    "FloodRouting",
    "Leg",
    "drop_moved",
    "mark_crossing",
    "mark_crossings",
    "prefetch_routes",
]
