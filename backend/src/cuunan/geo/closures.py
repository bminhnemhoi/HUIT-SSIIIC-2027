"""Lớp chặn đường cho định tuyến tránh ngập (F23 GĐ1, data-model.md mục 2): các phép kiểm trên ``ClosureLayer``.

Hợp đồng (``ClosurePolygon``, ``ClosureLayer``) ở ``cuunan.domain.models``; ở đây là các phép không thuộc hợp đồng:

- ``snapshot``: chuỗi ``layer_id@<12 ký tự đầu của content_hash>`` để ghi vào phương án (``closures_snapshot``);
- ``crosses``: đường gấp khúc có chạm phần trong của đa giác nào không, kể cả chạm mép trong dung sai. Đây là phép kiểm
  lại tuyến của bộ định tuyến: không tin bộ định tuyến, tuyến "tránh ngập" phải qua được phép này (F23 T009);
- ``containing``, ``access_point``: sự vụ nằm trong vùng ngập thì tuyến đường bộ dừng ở mép (F23 T017);
- ``add_closure``, ``layer_from_flood_geojson``: dựng lớp mới, không sửa lớp cũ.

Tọa độ vào của các phép kiểm là ``(vĩ độ, kinh độ)`` như mọi chỗ khác trong backend; đa giác lưu ``(kinh độ, vĩ độ)``
như GeoJSON. Phép giao dùng ``shapely`` (đã là phụ thuộc của lớp thiên tai).
"""

from __future__ import annotations

import threading
from collections.abc import Sequence
from datetime import datetime
from typing import Any

import shapely
from shapely import STRtree
from shapely.geometry import LineString, Point, Polygon

from cuunan.domain.models import ClosureLayer, ClosurePolygon
from cuunan.domain.planar import project, unproject
from cuunan.geo.area import OperatingArea
from cuunan.geo.coords import image_time

EMPTY_SNAPSHOT = "chưa áp dụng vùng ngập: lớp chặn rỗng"


class ClosureRejectedError(ValueError):
    """Vùng chặn hỏng hay ngoài địa bàn: API trả 422 (contracts/routing-api.md mục 3), lớp giữ phiên bản cũ."""


DEFAULT_TOLERANCE_M = 5.0
LatLon = tuple[float, float]


def snapshot(layer: ClosureLayer) -> str:
    if not layer.polygons:
        return EMPTY_SNAPSHOT
    return f"{layer.layer_id}@{layer.content_hash[:12]}"


class _Shapes:
    """Hình của một lớp chặn, chiếu phẳng (m) quanh một vĩ độ chung, có chỉ mục không gian.

    Lớp ngập thật có hàng trăm vùng và hàng chục nghìn đỉnh: chiếu và xét lại cả lớp ở mỗi câu hỏi thì một lần đề xuất
    mất hàng phút."""

    __slots__ = ("_banks", "lat0", "outer", "tree")

    def __init__(self, layer: ClosureLayer) -> None:
        self.lat0 = layer.polygons[0].rings[0][0][1]
        rings = [
            [[project(lat, lon, self.lat0) for lon, lat in ring] for ring in poly.rings]
            for poly in layer.polygons
        ]
        # Lỗ thủng vẽ lệch ra ngoài vòng (người vẽ tay) vẫn phải hỏi được
        self.tree = STRtree([shapely.make_valid(Polygon(r[0], r[1:])) for r in rings])
        self.outer = [Polygon(r[0]) for r in rings]
        shapely.prepare(self.tree.geometries)
        self._banks: dict[tuple[int, float], shapely.Geometry] = {}

    def bank(self, k: int, metres: float) -> shapely.Geometry:
        """Vùng thứ ``k`` (vòng ngoài) nới ra ``metres``. Nới một vùng lớn mất cả chục mili giây nên chỉ làm một lần."""
        if (k, metres) not in self._banks:
            self._banks[k, metres] = self.outer[k].buffer(metres)
        return self._banks[k, metres]

    def line(self, points: Sequence[LatLon]) -> Point | LineString:
        xy = [project(lat, lon, self.lat0) for lat, lon in points]
        return LineString(xy) if len(xy) > 1 else Point(xy[0])


_SHAPES: dict[str, _Shapes] = {}  # mã băm nội dung lớp → hình; chỉ giữ vài lớp gần nhất
_KEEP_LAYERS = 4
_SHAPES_LOCK = threading.Lock()  # đề xuất được giải ngoài khóa của kho, nên nhiều luồng có thể hỏi cùng lúc


def _shapes(layer: ClosureLayer) -> _Shapes:
    with _SHAPES_LOCK:
        shapes = _SHAPES.get(layer.content_hash)
        if shapes is None:
            shapes = _Shapes(layer)
            while len(_SHAPES) >= _KEEP_LAYERS:
                del _SHAPES[next(iter(_SHAPES))]
            _SHAPES[layer.content_hash] = shapes
        return shapes


def crosses(
    layer: ClosureLayer,
    line: Sequence[LatLon],
    tol_m: float = DEFAULT_TOLERANCE_M,
    *,
    drawn_only: bool = False,
) -> bool:
    """``line`` là đường gấp khúc ``[(vĩ độ, kinh độ), ...]`` (một điểm cũng được). ``drawn_only``: chỉ xét vùng do người
    trực vẽ, bỏ vùng ngập lưu sẵn."""
    if not layer.polygons:
        return False
    shapes = _shapes(layer)
    hits = shapes.tree.query(shapes.line(line), predicate="dwithin", distance=tol_m)
    return any(not drawn_only or layer.polygons[k].kind == "nguoi_ve" for k in hits)


def containing(layer: ClosureLayer, lat: float, lon: float) -> ClosurePolygon | None:
    if not layer.polygons:
        return None
    shapes = _shapes(layer)
    found = shapes.tree.query(shapes.line([(lat, lon)]), predicate="intersects")
    return layer.polygons[int(found.min())] if found.size else None


def access_point(
    layer: ClosureLayer, origin: LatLon, dest: LatLon, back_off_m: float = 30.0
) -> LatLon | None:
    """Điểm khô gần ``dest`` nhất trên đoạn ``origin → dest``, cách mọi vùng nước ít nhất ``back_off_m`` mét. ``None`` khi
    ``dest`` không ở trong vùng chặn nào, hoặc cả đoạn không có chỗ khô nào (điểm đi cũng ở trong vùng).

    Xét mọi vùng, không chỉ vùng chứa ``dest``: vùng ngập thật vỡ thành nhiều mảnh sát nhau, lùi khỏi mảnh này có thể
    rơi vào mảnh kia. Xét cả vòng ngoài: khoảng khô nằm lọt trong vùng nước thì xe đường bộ cũng không tới được, và bộ
    định tuyến tránh nguyên vòng ngoài."""
    if containing(layer, *dest) is None:
        return None
    shapes = _shapes(layer)
    path = shapes.line([origin, dest])
    near = [int(k) for k in shapes.tree.query(path, predicate="dwithin", distance=back_off_m)]
    left = path
    for k in near:
        left = left.difference(shapes.bank(k, back_off_m))
    dry = [part for part in shapely.get_parts(left) if not part.is_empty]
    if not dry:  # căn cứ ở sát mép nước: đứng tại đó là chỗ khô duy nhất
        start = shapes.line([origin])
        return None if any(shapes.outer[k].intersects(start) for k in near) else origin
    x, y = max(dry, key=lambda part: path.project(Point(part.coords[-1]))).coords[-1]
    return unproject(x, y, shapes.lat0)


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
                    captured_at=image_time(props.get("captured_at")),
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
