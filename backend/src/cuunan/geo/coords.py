"""Tọa độ: trích từ văn bản (ghim GPS, link bản đồ), khoảng cách, điểm trong đa giác."""

from __future__ import annotations

import json
import math
import re
from dataclasses import dataclass
from datetime import datetime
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
# F10 R-04: vùng khai ``source_type`` = ``quan_trac`` là quan trắc (sản phẩm ảnh vệ tinh lưu sẵn). Vùng khai loại khác là
# tổng hợp. Vùng không khai ``source_type`` giữ cách cũ (theo ``source``) cho tới khi F10 T006 của Vai C chốt mặc định.
OBSERVED_SOURCE_TYPE = "quan_trac"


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
    # F10 GĐ1 (data-model mục 5): loại nguồn, nguồn cấp, thời điểm ảnh, câu ghi công của sản phẩm lưu sẵn
    source_type: str | None = None
    provider: str | None = None
    captured_at: datetime | None = None
    attribution: str | None = None

    @property
    def illustrative(self) -> bool:
        """Vùng minh họa (dữ liệu tổng hợp): hiện ra để giải thích, không phải bằng chứng xác nhận."""
        if self.source_type is not None:
            return self.source_type != OBSERVED_SOURCE_TYPE
        return self.source in ILLUSTRATIVE_SOURCES

    def contains(self, lat: float, lon: float) -> bool:
        return any(_in_polygon(lon, lat, [list(map(list, r)) for r in poly]) for poly in self.polygons)


class FloodLayer:
    """Lớp vùng ngập (GeoJSON Polygon/MultiPolygon). Dùng làm bằng chứng ``vung_ngap``.

    Thuộc tính ``source`` của từng vùng cho biết vùng có phải minh họa không (``FloodZone.illustrative``).
    """

    def __init__(
        self,
        zones: list[FloodZone],
        version: str,
        coverage: tuple[tuple[tuple[tuple[float, float], ...], ...], ...] = (),
        path: Path | None = None,
    ) -> None:
        self.zones = zones
        self.version = version
        # Vùng phủ cấp lớp (F10 GĐ1): ranh vùng quan sát của sản phẩm. Rỗng: không có vùng phủ. Điểm ngoài vùng phủ thì
        # lớp không kết luận gì, kể cả khi một đa giác ngập tràn ra ngoài ranh (AC-F10-16).
        self.coverage = coverage
        self.path = path  # tệp đã nạp; điểm đọc bản đồ trả đúng tệp này

    @property
    def kind(self) -> str:
        """Loại lớp cho trang sức khỏe: ``quan_trac``, ``minh_hoa`` hay ``khong_co`` (thiếu tệp hoặc tệp rỗng)."""
        if not self.zones:
            return "khong_co"
        return "minh_hoa" if all(z.illustrative for z in self.zones) else "quan_trac"

    @classmethod
    def load(cls, path: Path) -> FloodLayer:
        if not path.exists():
            return cls([], "none")
        gj = json.loads(path.read_text(encoding="utf-8"))
        depth_labels = gj.get("depth_classes") or {}
        zones: list[FloodZone] = []
        for i, feat in enumerate(gj.get("features", [])):
            geom, props = feat.get("geometry") or {}, feat.get("properties") or {}
            frozen = _polygons(geom)
            if not frozen:
                continue
            zones.append(
                FloodZone(
                    zone_id=str(props.get("zone_id", f"zone-{i}")),
                    source=str(props.get("source", "unknown")),
                    depth_class=props.get("depth_class"),
                    polygons=frozen,
                    depth_label=depth_labels.get(props.get("depth_class")),
                    source_type=_opt_str(props.get("source_type")),
                    provider=_opt_str(props.get("provider")),
                    captured_at=_opt_time(props.get("captured_at")),
                    attribution=_opt_str(props.get("attribution")),
                )
            )
        return cls(zones, f"{path.name}:{len(zones)}", _polygons(gj.get("coverage") or {}), path)

    def zone_at(self, lat: float, lon: float) -> FloodZone | None:
        if self.coverage and not any(
            _in_polygon(lon, lat, [list(map(list, r)) for r in poly]) for poly in self.coverage
        ):
            return None
        return next((z for z in self.zones if z.contains(lat, lon)), None)


def _polygons(geom: dict) -> tuple[tuple[tuple[tuple[float, float], ...], ...], ...]:
    """Polygon hoặc MultiPolygon GeoJSON thành bộ bất biến; dạng khác thì rỗng."""
    if geom.get("type") == "Polygon":
        polys = [geom["coordinates"]]
    elif geom.get("type") == "MultiPolygon":
        polys = geom["coordinates"]
    else:
        return ()
    return tuple(tuple(tuple((float(x), float(y)) for x, y, *_ in ring) for ring in p) for p in polys)


def _opt_str(value: object) -> str | None:
    return str(value).strip() or None if value is not None else None


def _opt_time(value: object) -> datetime | None:
    """Thời điểm ảnh ISO 8601 có múi giờ; thiếu hay sai dạng thì rỗng (không đoán múi giờ)."""
    if not isinstance(value, str):
        return None
    try:
        at = datetime.fromisoformat(value)
    except ValueError:
        return None
    return at if at.tzinfo is not None else None
