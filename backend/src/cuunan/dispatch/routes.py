"""Kho tuyến của phương án (F23 T015, data-model.md mục 5, research.md R5).

Hình học tuyến KHÔNG nằm trong lệnh hay nhật ký: lệnh chỉ mang ``route_ref`` (``route:<plan_id>:<incident_id>:<team_id>``)
và nhật ký chỉ mang băm hình học, vì điểm cuối tuyến là chỗ người bị nạn (nguyên tắc VI của hiến pháp). Hình học ở đây,
trong bộ nhớ, phục vụ bản đồ màn điều động qua ``GET /api/dispatch/{plan_id}/routes`` cho vai trò bàn trực.

Lệnh không có chặng của bộ định tuyến (ca nô, đội đi bộ, đường bộ phải ước lượng) có hình học là đoạn thẳng, và nhãn
nói rõ đó là ước lượng.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from typing import Any

from cuunan.dispatch.flood import FloodRouting
from cuunan.dispatch.solver import DETOUR, ROUTED_MODES
from cuunan.domain.enums import TeamMode
from cuunan.domain.models import DispatchPlan
from cuunan.geo.coords import haversine_m

EDGE_NOTE = "đường bộ chỉ tới mép vùng ngập, chặng cuối cần đường thủy"


@dataclass(frozen=True, slots=True)
class RouteGeometry:
    route_ref: str
    plan_id: str
    incident_id: str
    team_id: str
    mode: TeamMode
    route_source: str
    access_point_only: bool
    crosses_closure: bool
    coords: tuple[tuple[float, float], ...]  # (kinh độ, vĩ độ) như GeoJSON
    length_m: int
    duration_s: int
    geometry_hash: str
    label_vi: str

    def feature(self) -> dict[str, Any]:
        return {
            "type": "Feature",
            "properties": {
                "route_ref": self.route_ref,
                "incident_id": self.incident_id,
                "team_id": self.team_id,
                "mode": self.mode.value,
                "route_source": self.route_source,
                "access_point_only": self.access_point_only,
                "crosses_closure": self.crosses_closure,
                "length_m": self.length_m,
                "duration_s": self.duration_s,
                "geometry_hash": self.geometry_hash,
                "label_vi": self.label_vi,
            },
            "geometry": {"type": "LineString", "coordinates": [list(p) for p in self.coords]},
        }


def geometry_hash(coords: tuple[tuple[float, float], ...]) -> str:
    """16 ký tự đầu của sha256 trên tọa độ làm tròn 6 chữ số: đủ để đối chiếu nhật ký với kho, không lộ tọa độ."""
    canon = json.dumps([[round(x, 6), round(y, 6)] for x, y in coords], separators=(",", ":"))
    return hashlib.sha256(canon.encode()).hexdigest()[:16]


def _label(source: str, access: bool, crossing: bool) -> str:
    if source == "tranh_ngap":
        return "Tránh vùng ngập" + (f" · {EDGE_NOTE}" if access else "")
    if source == "mat_nuoc":
        factor = f"{DETOUR:.1f}".replace(".", ",")  # hệ số còn giữ (research.md R7) nên phải nói ra
        return f"Ca nô theo đường thẳng trên mặt nước (ước lượng: khoảng cách thẳng × {factor})"
    note = "Ước lượng đường chim bay, chưa tránh vùng ngập"
    return note + (" · đường thẳng cắt vùng chặn, thời gian có thể sai" if crossing else "")


def build_routes(plan: DispatchPlan, flood: FloodRouting) -> list[RouteGeometry]:
    """Hình học cho mọi lệnh có ``route_ref``, kể cả lệnh của đội hỗ trợ (F14 T027). Lệnh thiếu vị trí lúc chụp thì
    không có hình học (bản đồ bỏ qua)."""
    out: list[RouteGeometry] = []
    for a in [*plan.assignments, *plan.support_assignments]:
        if a.route_ref is None:
            continue
        leg = flood.legs.get((a.team_id, a.incident_id)) if a.mode in ROUTED_MODES else None
        if leg is not None:
            line, meters, seconds = leg.coords, leg.meters, leg.seconds
        else:
            start, end = flood.points.get(a.team_id), flood.points.get(a.incident_id)
            if start is None or end is None:
                continue
            line, meters, seconds = (start, end), haversine_m(*start, *end), round(a.eta_minutes * 60)
        coords = tuple((lon, lat) for lat, lon in line)
        out.append(
            RouteGeometry(
                route_ref=a.route_ref,
                plan_id=plan.plan_id,
                incident_id=a.incident_id,
                team_id=a.team_id,
                mode=a.mode,
                route_source=a.route_source,
                access_point_only=a.access_point_only,
                crosses_closure=a.crosses_closure,
                coords=coords,
                length_m=round(meters),
                duration_s=int(seconds),
                geometry_hash=geometry_hash(coords),
                label_vi=_label(a.route_source, a.access_point_only, a.crosses_closure),
            )
        )
    return out


def feature_collection(plan: DispatchPlan, routes: list[RouteGeometry]) -> dict[str, Any]:
    """Thân của ``GET /api/dispatch/{plan_id}/routes`` (contracts/routing-api.md mục 5)."""
    return {
        "type": "FeatureCollection",
        "plan_id": plan.plan_id,
        "closures_snapshot": plan.closures_snapshot,
        "features": [r.feature() for r in routes],
    }


__all__ = ["EDGE_NOTE", "RouteGeometry", "build_routes", "feature_collection", "geometry_hash"]
