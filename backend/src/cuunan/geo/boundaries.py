"""Một điểm nằm ở xã nào, theo ranh giới chính thức (F08 US6: FR-015, FR-016).

Hai tệp do ``data/tools/build_communes.py`` dựng, đọc một lần lúc khởi động, không cần mạng:

* ``communes.geojson``: các xã, phường của tỉnh hoạt động;
* ``communes-giap-ranh.geojson``: xã của tỉnh khác nằm quanh địa bàn, để phân biệt "ở Khánh Hòa" với "ở ngoài khơi".

Tra một điểm: lọc theo khung bao rồi thử điểm trong đa giác, không cần thư viện hình học. Điểm nằm ngoài mọi xã của tỉnh
nhưng cách ranh không quá ``EDGE_SLACK_M`` vẫn nhận xã gần nhất: ranh đã đơn giản hóa 60 m, GPS điện thoại sai vài chục mét,
và người đứng ở bãi biển hay cầu cảng vẫn là người của xã đó.

Thiếu tệp hay tệp hỏng thì ``load`` trả ``None`` và hệ thống chạy như khi chưa có lớp này (``geo/area.py``).
"""

from __future__ import annotations

import itertools
import json
import logging
import math
from dataclasses import dataclass
from pathlib import Path

from cuunan.domain.planar import M_PER_DEG_LAT, point_segment_distance, project
from cuunan.geo.coords import Polygons, in_polygon, polygons_of

log = logging.getLogger(__name__)

EDGE_SLACK_M = 300.0


@dataclass(frozen=True, slots=True)
class Commune:
    code: str
    name: str  # có loại đơn vị: "Xã Hòa Thịnh"
    province: str  # "Tỉnh Đắk Lắk"
    area_km2: float
    polygons: Polygons
    box: tuple[float, float, float, float]  # vĩ độ, kinh độ nhỏ nhất rồi lớn nhất

    def contains(self, lat: float, lon: float) -> bool:
        return self._near(lat, lon, 0.0) and any(in_polygon(lon, lat, p) for p in self.polygons)

    def distance_m(self, lat: float, lon: float) -> float:
        """Khoảng cách tới ranh giới gần nhất (m); 0 khi điểm nằm trong xã."""
        if self.contains(lat, lon):
            return 0.0
        here = project(lat, lon, lat)
        rings = ([project(y, x, lat) for x, y in ring] for polygon in self.polygons for ring in polygon)
        return min(point_segment_distance(here, a, b) for ring in rings for a, b in itertools.pairwise(ring))

    def _near(self, lat: float, lon: float, slack_deg: float) -> bool:
        b = self.box
        return b[0] - slack_deg <= lat <= b[2] + slack_deg and b[1] - slack_deg <= lon <= b[3] + slack_deg


@dataclass(frozen=True, slots=True)
class CommuneMap:
    own: tuple[Commune, ...]
    around: tuple[Commune, ...] = ()

    @classmethod
    def load(cls, own: Path, around: Path | None = None) -> CommuneMap | None:
        if not own.is_file():
            return None
        try:
            return cls(_read(own), _read(around) if around is not None and around.is_file() else ())
        except (OSError, ValueError, KeyError, TypeError, IndexError):
            log.exception("không đọc được lớp ranh giới xã %s; xã của tọa độ sẽ theo lời người gửi", own.name)
            return None

    def get(self, code: str | None) -> Commune | None:
        return next((c for c in self.own if c.code == code), None)

    def at(self, lat: float, lon: float) -> Commune | None:
        """Xã của tỉnh hoạt động chứa điểm, hoặc xã gần nhất trong ``EDGE_SLACK_M``; ``None`` khi xa hơn."""
        slack = 1.5 * EDGE_SLACK_M / M_PER_DEG_LAT  # nới thêm vì một độ kinh ngắn hơn một độ vĩ
        nearby = [c for c in self.own if c._near(lat, lon, slack)]
        for c in nearby:
            if c.contains(lat, lon):
                return c
        distance, nearest = min(
            ((c.distance_m(lat, lon), c) for c in nearby), key=lambda x: x[0], default=(math.inf, None)
        )
        return nearest if distance <= EDGE_SLACK_M else None

    def neighbour_at(self, lat: float, lon: float) -> Commune | None:
        """Xã của tỉnh khác chứa điểm."""
        return next((c for c in self.around if c.contains(lat, lon)), None)


def _read(path: Path) -> tuple[Commune, ...]:
    found = []
    for feature in json.loads(path.read_text(encoding="utf-8"))["features"]:
        props, polygons = feature["properties"], polygons_of(feature["geometry"])
        points = [pt for polygon in polygons for pt in polygon[0]]
        lons, lats = [p[0] for p in points], [p[1] for p in points]
        found.append(
            Commune(
                code=str(props["commune_code"]),
                name=str(props["name"]),
                province=str(props["province"]),
                area_km2=float(props["area_km2"]),
                polygons=polygons,
                box=(min(lats), min(lons), max(lats), max(lons)),
            )
        )
    return tuple(found)
