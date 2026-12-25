"""Đo các quy tắc gán xã cho một TỌA ĐỘ (F08 research R-06) trên địa chỉ thật của các tỉnh phát triển.

Địa chỉ thật cho sẵn cặp (tên xã người ta ghi, chỗ ở thật), nên trả lời được ba câu mà kịch bản tổng hợp không trả lời được:

1. GPS có sai số thì nên tin xã chứa điểm đo, hay tin xã người gửi nêu?
2. Tọa độ cách xã người gửi nêu bao xa thì đáng báo người trực? Địa chỉ ở đây vốn đúng, nên mọi lần vượt ngưỡng là báo nhầm.
3. Người nêu nhầm xã bên cạnh thường ở cách tâm xã đó mấy lần bán kính xã? (tầm so trùng của bước gộp)

    cd backend && uv run --with shapely python ../eval/geo/point_rules.py <dia-chi-that.jsonl> <vnm_admin2.geojson>
"""

from __future__ import annotations

import argparse
import math
import random
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from pathlib import Path
from statistics import mean

import shapely
from build_real_addresses import communes
from cuunan.geo.admin import AdminResolver
from cuunan.geo.coords import haversine_m
from real_addresses import answer, by_unit, read_rows

M_PER_DEG = 111_320.0
SEED = 20261223
ACCURACIES_M = (50, 150, 350, 1_000, 3_000)
THRESHOLDS_M = (0, 500, 1_000, 2_000, 3_000, 5_000)
REACHES = (1, 2, 3, 4)
GAUSS_68 = 1.5096  # bán kính chứa 68% của phân bố chuẩn hai chiều, tính theo độ lệch chuẩn một trục


@dataclass(frozen=True, slots=True)
class Case:
    named: str  # mã xã mà bộ giải đọc ra từ tên người gửi nêu
    centre: tuple[float, float]
    actual: str  # mã xã chứa chỗ ở thật
    lat: float
    lon: float


class Map:
    def __init__(self, path: Path) -> None:
        shapes, units = communes(path)
        known = [(s, u[0]) for s, u in zip(shapes, units, strict=True) if u is not None]
        self.shape = {code: s for s, code in known}
        self._codes = [code for _, code in known]
        self._tree = shapely.STRtree([s for s, _ in known])

    def at(self, lat: float, lon: float) -> str | None:
        hits = self._tree.query(shapely.Point(lon, lat), predicate="within")
        return self._codes[hits[0]] if len(hits) else None

    def distance_m(self, code: str, lat: float, lon: float) -> float:
        k = math.cos(math.radians(lat))
        near = shapely.box(lon - 0.6, lat - 0.6, lon + 0.6, lat + 0.6)
        part = shapely.intersection(self.shape[code], near)
        if part.is_empty:
            part = self.shape[code]
        flat = shapely.transform(part, lambda p: (p - [lon, lat]) * [M_PER_DEG * k, M_PER_DEG])
        return float(shapely.distance(flat, shapely.Point(0, 0)))

    def radius_m(self, code: str, lat: float) -> float:
        return math.sqrt(self.shape[code].area * M_PER_DEG**2 * math.cos(math.radians(lat)) / math.pi)


def cases(addresses: Path, official: Map) -> dict[tuple[str, str], list[Case]]:
    out: dict[tuple[str, str], list[Case]] = {}
    for province, units in sorted(by_unit(read_rows(addresses, "phat-trien")).items()):
        resolver = AdminResolver([province])
        for text, rows in units.items():
            found = answer(resolver, text)
            if found is not None and found.ward_code in official.shape:
                out[province, text] = [
                    Case(found.ward_code, (found.lat, found.lon), str(r["code"]), r["lat"], r["lon"])
                    for r in rows
                ]
    return out


def per_name(units: Iterable[list[Case]], hit: Callable[[Case], bool]) -> float:
    """Tỉ lệ (%), mỗi tên đơn vị nặng như nhau dù có bao nhiêu nhà."""
    return 100 * mean(mean(hit(c) for c in unit) for unit in units)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("addresses", type=Path)
    parser.add_argument("communes", type=Path)
    args = parser.parse_args()
    official = Map(args.communes)
    found = cases(args.addresses, official)
    units = list(found.values())
    print(f"{len(units)} tên đơn vị, {sum(map(len, units))} địa chỉ")

    print("\n1. Sai số máy báo | xã chứa điểm đo | giữ xã người gửi nêu khi vòng sai số còn chạm")
    for accuracy in ACCURACIES_M:
        rnd = random.Random(SEED)
        measured: dict[int, tuple[str | None, bool]] = {}
        for c in (c for unit in units for c in unit):
            lat = c.lat + rnd.gauss(0, accuracy / GAUSS_68) / M_PER_DEG
            lon = c.lon + rnd.gauss(0, accuracy / GAUSS_68) / (M_PER_DEG * math.cos(math.radians(c.lat)))
            touches = official.distance_m(c.named, lat, lon) <= accuracy
            measured[id(c)] = (official.at(lat, lon), touches)
        by_point = per_name(units, lambda c, m=measured: m[id(c)][0] == c.actual)
        by_rule = per_name(units, lambda c, m=measured: (c.named if m[id(c)][1] else m[id(c)][0]) == c.actual)
        print(f"   {accuracy:5d} m | {by_point:5.1f}% | {by_rule:5.1f}%")

    off = {id(c): official.distance_m(c.named, c.lat, c.lon) for unit in units for c in unit}
    local = [unit for (province, _), unit in found.items() if province == "Đắk Lắk"]
    print(f"\n2. Ngưỡng | báo nhầm, 10 tỉnh | báo nhầm, Đắk Lắk ({len(local)} tên)")
    for limit in THRESHOLDS_M:
        rates = [per_name(group, lambda c, m=limit: off[id(c)] > m) for group in (units, local)]
        print(f"   > {limit:5d} m | {rates[0]:4.2f}% | {rates[1]:4.2f}%")

    strayed = [kept for unit in units if (kept := [c for c in unit if c.named != c.actual])]
    print(f"\n3. Nhà nằm ngoài xã mà địa chỉ nêu: {len(strayed)} tên, {sum(map(len, strayed))} địa chỉ")
    ratio = {
        id(c): haversine_m(*c.centre, c.lat, c.lon) / official.radius_m(c.named, c.lat)
        for unit in strayed
        for c in unit
    }
    for k in REACHES:
        print(f"   trong {k} lần bán kính xã | {per_name(strayed, lambda c, m=k: ratio[id(c)] <= m):4.1f}%")


if __name__ == "__main__":
    main()
