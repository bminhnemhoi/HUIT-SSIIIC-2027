"""Tin chỉ nêu xã thì nên tìm ở đâu trước (F08 US8).

Vòng tròn quanh tâm xã coi rừng, ruộng và khu dân cư như nhau. Ở đây mỗi ô 200 m có công trình được một trọng số:

    số công trình ^ 0,75  ×  exp(-khoảng cách tới tâm xã / thang)

Tin nêu tên xã cũ thì tính từ tâm xã cũ và thang ngắn; chỉ nêu xã mới thì tính từ tâm xã mới và thang dài. Cộng các ô từ nặng xuống
nhẹ: đủ một nửa tổng trọng số là phần tìm trước, đủ chín phần mười là phần tìm tiếp. Đó là phần của trọng số, không phải xác suất
đã kiểm: trên địa chỉ thật ở các tỉnh giữ riêng, hai phần cộng lại chứa khoảng bảy trong mười nhà (``eval/geo/README.md``).

Không dùng khi tin đã có điểm của thôn hay khi xã nhỏ: ở đó phép đo không cho thấy nó hơn vòng tròn (F08 research R-12).

Kết quả chỉ để người trực và đội xem. Nó không đổi vị trí, mức ưu tiên hay đề xuất điều đội.
"""

from __future__ import annotations

import csv
import logging
import math
from collections import defaultdict
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path

from cuunan.domain.enums import LocationResolution
from cuunan.domain.models import Location
from cuunan.geo.admin import AdminResolver
from cuunan.geo.coords import haversine_m
from cuunan.geo.grid import CELL_M, DLAT, DLON, Cell, cell_center
from cuunan.geo.hamlets import HAMLET_RADIUS_M, HamletMap

log = logging.getLogger(__name__)

HOUSE_POWER = 0.75
OLD_COMMUNE_SCALE_M = 1_500.0
NEW_COMMUNE_SCALE = 0.9  # nhân với bán kính cỡ xã
FIRST_SHARE, NEXT_SHARE = 0.5, 0.9
# Ở xã nhỏ hơn mức này, tìm theo thứ tự nhà không ít hơn tìm từ tâm ra ngoài
MIN_COMMUNE_RADIUS_M = 3_000.0
MAX_PLACES = 5
_SIDES = ("bắc", "đông bắc", "đông", "đông nam", "nam", "tây nam", "tây", "tây bắc")
NEAR_HAMLET_M = 1_000.0


class Clue(StrEnum):
    """Tin gọi xã bằng tên nào."""

    XA_CU = "xa_cu"
    XA_MOI = "xa_moi"


@dataclass(frozen=True, slots=True)
class Place:
    """Một cụm ô liền nhau trong phần tìm trước."""

    name_vi: str
    lat: float
    lon: float
    houses: int
    share: float  # phần trọng số của cụm trên tổng của vùng
    cells: tuple[Cell, ...]


@dataclass(frozen=True, slots=True)
class SearchArea:
    clue: Clue
    first: tuple[Cell, ...]
    then: tuple[Cell, ...]
    places: tuple[Place, ...]


@dataclass(frozen=True, slots=True)
class _Anchor:
    """Điểm mốc để tính khoảng cách, và cách gọi nó cho người đọc."""

    lat: float
    lon: float
    name_vi: str


_ANCHOR_VI = {Clue.XA_CU: "tâm xã cũ", Clue.XA_MOI: "tâm xã"}


class HouseMap:
    """Số công trình trên ảnh vệ tinh, theo xã và ô 200 m."""

    def __init__(self, by_commune: Mapping[str, Mapping[Cell, int]]) -> None:
        self._by_commune = by_commune

    @classmethod
    def load(cls, path: Path) -> HouseMap | None:
        """``None`` khi không có tệp hay tệp hỏng: bàn trực chỉ có vòng tròn như trước."""
        if not path.is_file():
            return None
        by_commune: dict[str, dict[Cell, int]] = defaultdict(dict)
        try:
            with path.open(encoding="utf-8", newline="") as fh:
                for r in csv.DictReader(line for line in fh if not line.startswith("#")):
                    row, column = int(r["row"]), 0
                    for part in r["cells"].split():
                        step, houses = part.split(":")
                        column += int(step)
                        by_commune[r["commune_code"]][row, column] = int(houses)
        except (OSError, ValueError, KeyError, TypeError):
            log.exception("không đọc được số nhà theo ô %s; không có vùng nên tìm trước", path.name)
            return None
        return cls(by_commune)

    def of(self, commune_codes: Iterable[str]) -> dict[Cell, int]:
        found: dict[Cell, int] = defaultdict(int)
        for code in commune_codes:
            for cell, houses in self._by_commune.get(code, {}).items():
                found[cell] += houses
        return dict(found)


def at_hamlet(loc: Location) -> bool:
    """Tọa độ là điểm của một thôn trong danh bạ, không phải tâm xã."""
    return loc.resolution is LocationResolution.THON_TO and loc.uncertainty_m == HAMLET_RADIUS_M


def clue_of(loc: Location) -> Clue | None:
    """``None`` khi đã có tọa độ hay điểm của thôn, hoặc chưa biết cả xã."""
    if loc.lat is None or loc.commune_code is None or loc.resolution is LocationResolution.TOA_DO:
        return None
    if at_hamlet(loc):
        return None
    return Clue.XA_CU if loc.old_admin_text else Clue.XA_MOI


def search_area(loc: Location, resolver: AdminResolver, houses: HouseMap) -> SearchArea | None:
    """``None`` khi không giúp được: ``clue_of`` không ra gì, xã nhỏ, hoặc không có số nhà của xã đó."""
    clue = clue_of(loc)
    if clue is None or loc.lat is None or loc.lon is None or loc.commune_code is None:
        return None
    radius = resolver.area.radius_of(loc.commune_code)
    if radius <= MIN_COMMUNE_RADIUS_M:
        return None
    scale = scale_of(clue, radius)
    known = houses.of(communes_of(loc, clue, resolver))
    weights = cell_weights(known, loc.lat, loc.lon, scale)
    if not weights:
        return None
    first, then = split_by_share(weights)
    anchor = _Anchor(loc.lat, loc.lon, _ANCHOR_VI[clue])
    return SearchArea(clue, first, then, _places(first, weights, known, anchor, resolver.area.hamlets))


def scale_of(clue: Clue, commune_radius_m: float) -> float:
    """Trọng số giảm nhanh tới đâu khi xa điểm mốc (m)."""
    return OLD_COMMUNE_SCALE_M if clue is Clue.XA_CU else NEW_COMMUNE_SCALE * commune_radius_m


def cell_weights(houses: Mapping[Cell, int], lat: float, lon: float, scale_m: float) -> dict[Cell, float]:
    return {
        cell: n**HOUSE_POWER * math.exp(-haversine_m(lat, lon, *cell_center(cell)) / scale_m)
        for cell, n in houses.items()
        if n > 0
    }


def split_by_share(weights: Mapping[Cell, float]) -> tuple[tuple[Cell, ...], tuple[Cell, ...]]:
    """Ô từ nặng xuống nhẹ: đủ một nửa tổng trọng số, rồi đủ chín phần mười."""
    total = sum(weights.values())
    first: list[Cell] = []
    then: list[Cell] = []
    before = 0.0
    for cell in sorted(weights, key=lambda c: (-weights[c], c)):
        if before >= NEXT_SHARE * total:
            break
        (first if before < FIRST_SHARE * total else then).append(cell)
        before += weights[cell]
    return tuple(first), tuple(then)


def area_km2(cells: Sequence[Cell]) -> float:
    metres_lat = DLAT * 111_320.0
    return sum(metres_lat * DLON * 111_320.0 * math.cos(math.radians(cell_center(c)[0])) for c in cells) / 1e6


def communes_of(loc: Location, clue: Clue, resolver: AdminResolver) -> tuple[str, ...]:
    """Xã cũ đã chia cho nhiều xã mới thì nhà có thể ở mọi phần."""
    assert loc.commune_code is not None
    if clue is Clue.XA_CU and loc.old_admin_text:
        old = resolver.resolve(loc.old_admin_text)
        if old is not None and loc.commune_code in (
            codes := (old.ward_code, *(code for code, _ in old.also))
        ):
            return codes
    return (loc.commune_code,)


def _places(
    first: Sequence[Cell],
    weights: Mapping[Cell, float],
    houses: Mapping[Cell, int],
    anchor: _Anchor,
    hamlets: HamletMap | None,
) -> tuple[Place, ...]:
    """Các cụm ô liền nhau, cụm nặng nhất trước. Cụm quanh cùng một thôn gộp làm một.

    Điểm của cụm là ô nặng nhất của nó, nên luôn là nơi có nhà.
    """
    total = sum(weights.values())
    named: dict[str, list[Cell]] = defaultdict(list)
    for cells in _clusters(first):
        named[_name(*_heaviest(cells, weights), anchor, hamlets)].extend(cells)
    places = []
    for name, cells in named.items():
        lat, lon = _heaviest(cells, weights)
        share = sum(weights[c] for c in cells) / total
        places.append(Place(name, lat, lon, sum(houses[c] for c in cells), share, tuple(sorted(cells))))
    return tuple(sorted(places, key=lambda p: (-p.share, p.cells))[:MAX_PLACES])


def _heaviest(cells: Iterable[Cell], weights: Mapping[Cell, float]) -> tuple[float, float]:
    return cell_center(max(cells, key=lambda c: (weights[c], c)))


def _clusters(cells: Iterable[Cell]) -> list[tuple[Cell, ...]]:
    left = set(cells)
    found = []
    while left:
        edge = [min(left)]
        left.remove(edge[0])
        cluster = []
        while edge:
            i, j = edge.pop()
            cluster.append((i, j))
            around = {(i + di, j + dj) for di in (-1, 0, 1) for dj in (-1, 0, 1)} & left
            left -= around
            edge.extend(around)
        found.append(tuple(sorted(cluster)))
    return found


def _name(lat: float, lon: float, anchor: _Anchor, hamlets: HamletMap | None) -> str:
    near = hamlets.nearest(lat, lon, NEAR_HAMLET_M) if hamlets is not None else None
    if near is not None:
        return f"Quanh khu {near.name}"
    off = haversine_m(anchor.lat, anchor.lon, lat, lon)
    if off < CELL_M:
        return f"Ngay {anchor.name_vi}"
    east = (lon - anchor.lon) * math.cos(math.radians(anchor.lat))
    side = _SIDES[round(math.degrees(math.atan2(east, lat - anchor.lat)) / 45) % 8]
    return f"Cách {anchor.name_vi} {off / 1000:.1f} km về phía {side}".replace(".", ",")
