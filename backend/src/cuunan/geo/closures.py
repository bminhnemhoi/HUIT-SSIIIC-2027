"""Lớp chặn đường cho định tuyến tránh ngập (F23 GĐ1, data-model.md mục 2): các phép kiểm trên ``ClosureLayer``.

Hợp đồng (``ClosurePolygon``, ``ClosureLayer``) ở ``cuunan.domain.models``; ở đây là các phép không thuộc hợp đồng:

- ``snapshot``: chuỗi ``layer_id@<12 ký tự đầu của content_hash>`` để ghi vào phương án (``closures_snapshot``);
- ``crosses``: đường gấp khúc có chạm phần trong của đa giác nào không, kể cả chạm mép trong dung sai. Đây là phép kiểm
  lại tuyến của bộ định tuyến: không tin bộ định tuyến, tuyến "tránh ngập" phải qua được phép này (F23 T009);
- ``containing``, ``access_point``: sự vụ nằm trong vùng ngập thì tuyến đường bộ dừng ở mép (F23 T017);
- ``add_closure``, ``layer_from_flood_geojson``: dựng lớp mới, không sửa lớp cũ.

Tọa độ vào của các phép kiểm là ``(vĩ độ, kinh độ)`` như mọi chỗ khác trong backend; đa giác lưu ``(kinh độ, vĩ độ)``
như GeoJSON. Không thêm phụ thuộc: hình học phẳng ở ``cuunan.domain.planar``.
"""

from __future__ import annotations

import itertools
from collections.abc import Sequence
from datetime import datetime
from typing import Any

from cuunan.domain.models import ClosureLayer, ClosurePolygon
from cuunan.domain.planar import (
    XY,
    intersection_t,
    point_in_ring,
    project,
    segment_distance,
    unproject,
)
from cuunan.geo.area import OperatingArea

EMPTY_SNAPSHOT = "chưa áp dụng vùng ngập: lớp chặn rỗng"


class ClosureRejectedError(ValueError):
    """Vùng chặn hỏng hay ngoài địa bàn: API trả 422 (contracts/routing-api.md mục 3), lớp giữ phiên bản cũ."""


DEFAULT_TOLERANCE_M = 5.0
LatLon = tuple[float, float]


def snapshot(layer: ClosureLayer) -> str:
    if not layer.polygons:
        return EMPTY_SNAPSHOT
    return f"{layer.layer_id}@{layer.content_hash[:12]}"


def _rings_xy(poly: ClosurePolygon, lat0: float) -> list[list[XY]]:
    return [[project(lat, lon, lat0) for lon, lat in ring] for ring in poly.rings]


def _inside(p: XY, rings: list[list[XY]]) -> bool:
    """Trong vòng ngoài và không trong lỗ nào."""
    return point_in_ring(p, rings[0]) and not any(point_in_ring(p, hole) for hole in rings[1:])


def _edges(rings: list[list[XY]]) -> list[tuple[XY, XY]]:
    return [(a, b) for ring in rings for a, b in itertools.pairwise(ring)]


def crosses(
    layer: ClosureLayer,
    line: Sequence[LatLon],
    tol_m: float = DEFAULT_TOLERANCE_M,
    *,
    drawn_only: bool = False,
) -> bool:
    """``line`` là đường gấp khúc ``[(vĩ độ, kinh độ), ...]`` (một điểm cũng được). ``drawn_only``: chỉ xét vùng do người
    trực vẽ, bỏ vùng ngập lưu sẵn.

    Chỉ kiểm kỹ những đoạn có khung bao chạm khung bao của vùng (nới ``tol_m``): đoạn nằm ngoài khung đó không thể ở
    trong vùng hay cách mép dưới ``tol_m``. Tuyến thật có vài trăm điểm, kiểm mọi đoạn với mọi cạnh thì quá chậm."""
    for poly in layer.polygons:
        if drawn_only and poly.kind != "nguoi_ve":
            continue
        lat0 = poly.rings[0][0][1]
        rings = _rings_xy(poly, lat0)
        xs, ys = [x for x, _ in rings[0]], [y for _, y in rings[0]]
        west, east, south, north = min(xs) - tol_m, max(xs) + tol_m, min(ys) - tol_m, max(ys) + tol_m
        pts = [project(lat, lon, lat0) for lat, lon in line]
        near = [
            (a, b)
            for a, b in list(itertools.pairwise(pts)) or [(pts[0], pts[0])]
            if max(a[0], b[0]) >= west
            and min(a[0], b[0]) <= east
            and max(a[1], b[1]) >= south
            and min(a[1], b[1]) <= north
        ]
        if any(_inside(a, rings) or _inside(b, rings) for a, b in near):
            return True
        edges = _edges(rings) if near else []
        if any(segment_distance(a, b, c, d) <= tol_m for a, b in near for c, d in edges):
            return True
    return False


def containing(layer: ClosureLayer, lat: float, lon: float) -> ClosurePolygon | None:
    for poly in layer.polygons:
        lat0 = poly.rings[0][0][1]
        if _inside(project(lat, lon, lat0), _rings_xy(poly, lat0)):
            return poly
    return None


def access_point(
    layer: ClosureLayer, origin: LatLon, dest: LatLon, back_off_m: float = 30.0
) -> LatLon | None:
    """Điểm trên mép đa giác chứa ``dest``, nơi đoạn ``origin → dest`` vào đa giác lần cuối, lùi ra ngoài ``back_off_m``
    mét về phía ``origin``. ``None`` khi ``dest`` không ở trong vùng chặn nào, hoặc đoạn không cắt mép (điểm đi cũng ở
    trong cùng vùng)."""
    poly = containing(layer, *dest)
    if poly is None:
        return None
    lat0 = poly.rings[0][0][1]
    o, d = project(*origin, lat0), project(*dest, lat0)
    hits = [t for c, e in _edges(_rings_xy(poly, lat0)) if (t := intersection_t(o, d, c, e)) is not None]
    if not hits:
        return None
    t = max(hits)  # lần cắt mép gần điểm đến nhất
    length = ((d[0] - o[0]) ** 2 + (d[1] - o[1]) ** 2) ** 0.5
    t_back = max(0.0, t - back_off_m / length) if length else 0.0
    x, y = o[0] + t_back * (d[0] - o[0]), o[1] + t_back * (d[1] - o[1])
    return unproject(x, y, lat0)


def add_closure(
    layer: ClosureLayer, polygon: ClosurePolygon, area: OperatingArea, *, created_at: datetime
) -> ClosureLayer:
    """Lớp mới có thêm ``polygon``. Đa giác ngoài địa bàn hay trùng mã thì ``ValueError`` và lớp cũ giữ nguyên."""
    if any(p.closure_id == polygon.closure_id for p in layer.polygons):
        raise ValueError(f"vùng chặn {polygon.closure_id} đã có trong lớp {layer.layer_id}")
    outside = [(lon, lat) for ring in polygon.rings for lon, lat in ring if area.in_boxes(lat, lon) is False]
    if outside:
        lon, lat = outside[0]
        raise ClosureRejectedError(
            f"vùng chặn {polygon.closure_id} có đỉnh ({lon}, {lat}) ngoài địa bàn hoạt động"
        )
    return ClosureLayer.build(
        layer.layer_id,
        [*layer.polygons, polygon],
        flood_source_version=layer.flood_source_version,
        created_at=created_at,
    )


def layer_from_flood_geojson(
    fc: dict[str, Any], layer_id: str, *, created_at: datetime, flood_source_version: str | None = None
) -> ClosureLayer:
    """Lớp chặn từ lớp vùng ngập lưu sẵn (``data/reference/flood_zones.geojson``): mỗi Polygon hay MultiPolygon thành
    đa giác ``vung_ngap``; mã đa giác là ``zone_id`` (MultiPolygon thêm hậu tố ``#k``)."""
    polys: list[ClosurePolygon] = []
    for k, feat in enumerate(fc.get("features", [])):
        props = feat.get("properties") or {}
        geom = feat.get("geometry") or {}
        base_id = str(props.get("zone_id") or f"vung-{k}")
        parts = (
            [geom["coordinates"]]
            if geom.get("type") == "Polygon"
            else list(geom.get("coordinates", []))
            if geom.get("type") == "MultiPolygon"
            else []
        )
        for j, rings in enumerate(parts):
            polys.append(
                ClosurePolygon(
                    closure_id=base_id if len(parts) == 1 else f"{base_id}#{j}",
                    kind="vung_ngap",
                    rings=[[(float(x), float(y)) for x, y, *_ in ring] for ring in rings],
                    source=str(props.get("source") or "khong_ro"),
                    depth_class=props.get("depth_class"),
                )
            )
    version = flood_source_version if flood_source_version is not None else str(fc.get("name") or "")
    return ClosureLayer.build(layer_id, polys, flood_source_version=version, created_at=created_at)


__all__ = [
    "DEFAULT_TOLERANCE_M",
    "EMPTY_SNAPSHOT",
    "ClosureRejectedError",
    "access_point",
    "add_closure",
    "containing",
    "crosses",
    "layer_from_flood_geojson",
    "snapshot",
]
