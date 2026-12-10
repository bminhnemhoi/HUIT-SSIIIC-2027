"""Tọa độ: trích từ văn bản (ghim GPS, link bản đồ), khoảng cách, điểm trong đa giác."""

from __future__ import annotations

import json
import math
import re
from dataclasses import dataclass
from pathlib import Path

# "13.0912, 109.2345" hoặc link ...@13.09,109.23 / ?q=13.09,109.23 / ll=13.09,109.23
_COORD = re.compile(r"(?<![\d.])(-?\d{1,2}\.\d{3,8})\s*[,;\s]\s*(-?\d{2,3}\.\d{3,8})(?![\d.])")
# Dấu phẩy thập phân kiểu Việt Nam: "12,8896 109,2570", "12,8896; 109,257". Hai số cách nhau bằng khoảng trắng,
# dấu chấm phẩy, hoặc dấu phẩy CÓ khoảng trắng sau (dấu phẩy thập phân không bao giờ có khoảng trắng sau).
_COMMA_COORD = re.compile(r"(?<![\d.,])(-?\d{1,2},\d{3,8})(?:\s*;\s*|,?\s+)(-?\d{2,3},\d{3,8})(?![\d,])")
# Độ-phút-giây từ ứng dụng la bàn, GPS cầm tay, Google Maps: 12°53'22.6"N 109°15'25.2"E, 12°53.377′N 109°15.42′E
_DMS_PART = (
    r"(\d{1,3}(?:[.,]\d+)?)\s*°"
    r"(?:\s*(\d{1,2}(?:[.,]\d+)?)\s*(?:'(?!')|′|’(?!’)))?"
    r"(?:\s*(\d{1,2}(?:[.,]\d+)?)\s*(?:\"|″|''|”|’’))?"
    r"\s*([NSEWnsew])\b"
)
_DMS = re.compile(_DMS_PART + r"[\s,;]*" + _DMS_PART)

EARTH_R_M = 6_371_000.0

# Lớp ngập MINH HỌA: đa giác tổng hợp cho demo, không phải quan trắc hay dự báo. "synthetic" là tên cũ của cùng loại
# dữ liệu. Bằng chứng từ các vùng này chỉ để giải thích, không bao giờ cộng vào độ tin cậy (fusion/evidence.py).
ILLUSTRATIVE_SOURCE = "minh_hoa_tong_hop"
ILLUSTRATIVE_SOURCES = frozenset({ILLUSTRATIVE_SOURCE, "synthetic"})


def find_coordinates(text: str) -> tuple[float, float] | None:
    """Cặp (vĩ độ, kinh độ) đầu tiên trong khung Việt Nam: thập phân dấu chấm, độ-phút-giây, thập phân dấu phẩy."""
    pairs = [(float(m.group(1)), float(m.group(2))) for m in _COORD.finditer(text)]
    pairs += [p for m in _DMS.finditer(text) if (p := _dms_pair(m)) is not None]
    pairs += [(_num(m.group(1)), _num(m.group(2))) for m in _COMMA_COORD.finditer(text)]
    return next(((lat, lon) for lat, lon in pairs if _in_vn_box(lat, lon)), None)


def _in_vn_box(lat: float, lon: float) -> bool:
    return 8.0 <= lat <= 23.5 and 102.0 <= lon <= 110.5


def _num(s: str) -> float:
    return float(s.replace(",", "."))


def _dms_pair(m: re.Match[str]) -> tuple[float, float] | None:
    """Hai phần độ-phút-giây → (vĩ độ, kinh độ); phần nào là vĩ độ do chữ N/S quyết, không do thứ tự."""
    parts: dict[str, float] = {}
    for i in (1, 5):
        deg, minutes, sec, hemi = m.group(i, i + 1, i + 2, i + 3)
        value = _num(deg) + _num(minutes or "0") / 60 + _num(sec or "0") / 3600
        hemi = hemi.upper()
        axis = "lat" if hemi in "NS" else "lon"
        if axis in parts:
            return None
        parts[axis] = -value if hemi in "SW" else value
    return parts["lat"], parts["lon"]


def haversine_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * EARTH_R_M * math.asin(math.sqrt(a))


def _in_ring(lon: float, lat: float, ring: list[list[float]]) -> bool:
    inside = False
    j = len(ring) - 1
    for i, (xi, yi) in enumerate(ring):
        xj, yj = ring[j][0], ring[j][1]
        if (yi > lat) != (yj > lat) and lon < (xj - xi) * (lat - yi) / (yj - yi + 1e-15) + xi:
            inside = not inside
        j = i
    return inside


def _in_polygon(lon: float, lat: float, rings: list[list[list[float]]]) -> bool:
    return bool(rings) and _in_ring(lon, lat, rings[0]) and not any(_in_ring(lon, lat, h) for h in rings[1:])


@dataclass(frozen=True, slots=True)
class FloodZone:
    zone_id: str
    source: str
    depth_class: str | None
    polygons: tuple[tuple[tuple[tuple[float, float], ...], ...], ...]
    depth_label: str | None = None  # mô tả tiếng Việt của depth_class (khóa depth_classes của tệp)

    @property
    def illustrative(self) -> bool:
        """Vùng minh họa (dữ liệu tổng hợp): hiện ra để giải thích, không phải bằng chứng xác nhận."""
        return self.source in ILLUSTRATIVE_SOURCES

    def contains(self, lat: float, lon: float) -> bool:
        return any(_in_polygon(lon, lat, [list(map(list, r)) for r in poly]) for poly in self.polygons)


class FloodLayer:
    """Lớp vùng ngập (GeoJSON Polygon/MultiPolygon). Dùng làm bằng chứng ``vung_ngap``.

    Thuộc tính ``source`` của từng vùng cho biết vùng có phải minh họa không (``FloodZone.illustrative``).
    """

    def __init__(self, zones: list[FloodZone], version: str) -> None:
        self.zones = zones
        self.version = version

    @classmethod
    def load(cls, path: Path) -> FloodLayer:
        if not path.exists():
            return cls([], "none")
        gj = json.loads(path.read_text(encoding="utf-8"))
        depth_labels = gj.get("depth_classes") or {}
        zones: list[FloodZone] = []
        for i, feat in enumerate(gj.get("features", [])):
            geom, props = feat.get("geometry") or {}, feat.get("properties") or {}
            if geom.get("type") == "Polygon":
                polys = [geom["coordinates"]]
            elif geom.get("type") == "MultiPolygon":
                polys = geom["coordinates"]
            else:
                continue
            frozen = tuple(
                tuple(tuple((float(x), float(y)) for x, y, *_ in ring) for ring in p) for p in polys
            )
            zones.append(
                FloodZone(
                    zone_id=str(props.get("zone_id", f"zone-{i}")),
                    source=str(props.get("source", "unknown")),
                    depth_class=props.get("depth_class"),
                    polygons=frozen,
                    depth_label=depth_labels.get(props.get("depth_class")),
                )
            )
        return cls(zones, f"{path.name}:{len(zones)}")

    def zone_at(self, lat: float, lon: float) -> FloodZone | None:
        return next((z for z in self.zones if z.contains(lat, lon)), None)
