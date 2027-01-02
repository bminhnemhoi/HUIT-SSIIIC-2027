"""Địa bàn hoạt động và cỡ một xã, để vị trí nói thật về độ bất định của nó (hợp đồng C2).

Tọa độ có nằm trong tỉnh đang trực không?
    Có lớp ranh giới xã (``geo/boundaries.py``, F08 FR-016) thì theo ranh giới: điểm trong một xã của tỉnh là trong địa
    bàn, điểm trong xã của tỉnh khác là ngoài. Điểm không thuộc xã nào (thuyền ngoài khơi) và bản triển khai chưa có lớp
    ranh giới thì theo khung bao dưới đây, dựng từ dữ liệu có sẵn của gói ``vietnamadminunits`` (MIT).

Khung bao
    Tỉnh mới (từ 1/7/2025) là hợp của trọn các tỉnh cũ (``converter_2025.json``: Đắk Lắk mới = Đắk Lắk
    cũ + Phú Yên cũ). Mỗi huyện cũ có khung bao (``admin_units_legacy.districtBounds``). Hợp các khung
    này phủ trọn tỉnh, vì mỗi huyện nằm trong khung của nó. Đã kiểm: mọi tâm xã cũ (286) và mới (102),
    các tọa độ trong bảng bí danh, vị trí đội và kịch bản S1 đều nằm trong; Hà Nội, Pleiku, Nha Trang,
    Quy Nhơn, Gia Nghĩa, Đà Lạt đều nằm ngoài (``tests/test_location_area.py``).
    Khung bao rộng hơn ranh giới thật: các khung phủ 22.552 km² cho một tỉnh 18.188 km², trong đó 3.299 km² là đất
    tỉnh khác, nên một mình nó chỉ bắt được tọa độ sai tỉnh ở xa. Không dùng khung bao của từng
    xã cũ: vài khung chỉ rộng vài trăm mét (lỗi geocode của dữ liệu gốc), nên hợp của chúng thủng lỗ
    ngay giữa tỉnh và sẽ đẩy nhầm người trong tỉnh ra ngoài.

Cỡ một xã
    Bán kính hình tròn có cùng diện tích với xã mới. Diện tích lấy từ lớp ranh giới khi có; bảng của gói địa chỉ sai ở
    vài xã (Phường Tân An nhỏ hơn thật 7 lần, Xã Quảng Phú lớn hơn thật 2,4 lần). Đây là thang đo cỡ xã, không phải cận
    trên: xã dài và hẹp có điểm cách tâm xa hơn bán kính này.
"""

from __future__ import annotations

import json
import logging
import math
import re
import statistics
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field, replace
from functools import lru_cache

from cuunan.geo.admin import _VAU_DATA, _clean, _vau_rows
from cuunan.geo.boundaries import Commune, CommuneMap
from cuunan.geo.hamlets import HamletMap

log = logging.getLogger(__name__)

# Khi không biết xã (mã xã không có trong dữ liệu): dùng trung vị bán kính các xã của địa bàn; không có
# dữ liệu thì lấy 7 km, xấp xỉ trung vị của Đắk Lắk mới.
COMMUNE_RADIUS_FALLBACK_M = 7_000.0
_NUMBER = re.compile(r"-?\d+(?:\.\d+)?")

Box = tuple[float, float, float, float]  # vĩ độ nhỏ nhất, kinh độ nhỏ nhất, vĩ độ lớn nhất, kinh độ lớn nhất


@dataclass(frozen=True, slots=True)
class OperatingArea:
    boxes: tuple[Box, ...] = ()
    commune_radius_m: Mapping[str, float] = field(default_factory=dict)
    fallback_radius_m: float = COMMUNE_RADIUS_FALLBACK_M
    communes: CommuneMap | None = None
    hamlets: HamletMap | None = None

    def contains(self, lat: float, lon: float) -> bool | None:
        """``None`` khi không có dữ liệu địa bàn: không kiểm được thì không kết luận "ngoài địa bàn"."""
        if self.commune_at(lat, lon) is not None:
            return True
        if self.neighbour_at(lat, lon) is not None:
            return False
        return self.in_boxes(lat, lon)

    def in_boxes(self, lat: float, lon: float) -> bool | None:
        """Trong khung bao của địa bàn. Rộng hơn ranh tỉnh, dùng cho hình được phép vắt qua ranh (vùng chặn đường)."""
        if not self.boxes:
            return None
        return any(b[0] <= lat <= b[2] and b[1] <= lon <= b[3] for b in self.boxes)

    def commune_at(self, lat: float, lon: float) -> Commune | None:
        """Xã của địa bàn chứa điểm; ``None`` khi điểm không thuộc xã nào hoặc chưa có lớp ranh giới."""
        return self.communes.at(lat, lon) if self.communes is not None else None

    def neighbour_at(self, lat: float, lon: float) -> Commune | None:
        """Xã của tỉnh khác chứa điểm, để nói rõ điểm ngoài địa bàn thuộc về đâu."""
        return self.communes.neighbour_at(lat, lon) if self.communes is not None else None

    def radius_of(self, ward_code: str | None) -> float:
        """Bán kính cỡ xã (m) của xã mới ``ward_code``."""
        return self.commune_radius_m.get(ward_code or "", self.fallback_radius_m)


def operating_area(
    provinces: Iterable[str], communes: CommuneMap | None = None, hamlets: HamletMap | None = None
) -> OperatingArea:
    """Địa bàn của các tỉnh MỚI ``provinces`` (tên đã hoặc chưa gấp dấu đều được).

    ``communes`` chỉ được dùng khi có đúng các xã của địa bàn. Lớp của tỉnh khác (phát lại S2 tới S4 dùng chung thư mục
    tham chiếu) thì bỏ qua; lớp thiếu hay thừa xã thì báo lỗi rồi bỏ qua, vì nó sẽ đẩy người trong tỉnh ra ngoài.
    """
    names = frozenset(_province(p) for p in provinces)
    area = replace(_load(names), hamlets=hamlets)  # tra theo mã xã nên danh bạ của tỉnh khác vô hại
    if communes is None or names.isdisjoint(_province(c.province) for c in communes.own):
        return area
    if {c.code for c in communes.own} != set(area.commune_radius_m):
        log.error(
            "lớp ranh giới xã không khớp danh bạ của địa bàn (%s): không dùng", ", ".join(sorted(names))
        )
        return area
    radius = {c.code: math.sqrt(c.area_km2 / math.pi) * 1000.0 for c in communes.own}
    return replace(
        area,
        commune_radius_m=radius,
        fallback_radius_m=statistics.median(radius.values()),
        communes=communes,
    )


def _province(name: str) -> str:
    return _clean(name).removeprefix("tinh ").removeprefix("thanh pho ")


@lru_cache(maxsize=4)
def _load(provinces: frozenset[str]) -> OperatingArea:
    if not provinces:
        return OperatingArea()
    try:
        old_by_new = json.loads((_VAU_DATA / "converter_2025.json").read_text(encoding="utf-8"))[
            "DICT_PROVINCE"
        ]
        boxes: set[Box] = set()
        radius: dict[str, float] = {}
        for prov in _vau_rows("SELECT DISTINCT provinceKey, provinceShort FROM admin_units"):
            if _clean(prov["provinceShort"]) not in provinces:
                continue
            new_key = str(prov["provinceKey"])
            for old_key in old_by_new.get(new_key, [new_key]):
                for r in _vau_rows(
                    "SELECT DISTINCT districtBounds FROM admin_units_legacy WHERE provinceKey = ?", (old_key,)
                ):
                    box = _parse_bounds(r["districtBounds"])
                    if box is not None:
                        boxes.add(box)
            for r in _vau_rows(
                "SELECT wardCode, wardAreaKm2 FROM admin_units WHERE provinceKey = ?", (new_key,)
            ):
                if r["wardAreaKm2"]:
                    radius[str(r["wardCode"])] = math.sqrt(float(r["wardAreaKm2"]) / math.pi) * 1000.0
    except Exception:  # dữ liệu gói đổi cấu trúc → không kiểm được địa bàn, nhưng không sập
        log.exception("không dựng được địa bàn hoạt động; in_area sẽ là None")
        return OperatingArea()
    fallback = statistics.median(radius.values()) if radius else COMMUNE_RADIUS_FALLBACK_M
    return OperatingArea(tuple(sorted(boxes)), radius, fallback)


def _parse_bounds(text: str | None) -> Box | None:
    """``"12.706478,108.673108 – 13.695148,109.459014"`` → khung bao; sai dạng thì bỏ qua."""
    nums = [float(x) for x in _NUMBER.findall(text or "")]
    if len(nums) != 4:
        return None
    la1, lo1, la2, lo2 = nums
    return min(la1, la2), min(lo1, lo2), max(la1, la2), max(lo1, lo2)
