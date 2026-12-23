"""Tin chưa có tọa độ: phải tìm bao nhiêu km² mới tới đúng ô có nhà (F08 US8)?

So hai cách đi trên địa chỉ thật: tìm từ điểm mốc ra ngoài như vòng tròn trên bản đồ, và tìm theo thứ tự của
``cuunan.geo.search_area``. Ba loại câu: chỉ tên xã mới, tên xã cũ, và tên thôn (cần ``--osm``). Mỗi tên xã hay thôn tính một
lần, là trung vị của các địa chỉ mang tên đó. Chỉ tính câu đã ra đúng xã.

``cells``: thư mục số công trình theo ô 200 m, mỗi mảnh bậc 9 của Bing Maps một tệp ``<quadkey>.csv`` gồm các dòng ``i,j,số nhà``
(đếm bằng ``count()`` của ``data/tools/build_house_counts.py``). Xã nằm ngoài các mảnh có trong thư mục thì bỏ qua.

    cd backend && uv run --with osmium --with shapely --with numpy python ../eval/geo/search_order.py \\
        <ra.jsonl> <vnm_admin2.geojson> <thư mục ô> --osm <pbf> --group phat-trien

Nhóm ``giu-rieng`` mỗi lần mở phải ghi một dòng ở ``eval/geo/README.md``.
"""

from __future__ import annotations

import argparse
import math
import statistics
from collections import defaultdict
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import shapely
from build_real_addresses import communes
from cuunan.domain.models import Location
from cuunan.geo.admin import AdminResolver
from cuunan.geo.coords import haversine_m
from cuunan.geo.grid import DLAT, DLON, Cell, cell_center, cell_of
from cuunan.geo.locate import locate
from cuunan.geo.search_area import (
    MIN_COMMUNE_RADIUS_M,
    Clue,
    HouseMap,
    _communes,
    area_km2,
    cell_weights,
    clue_of,
    scale_of,
    split_by_share,
)
from hamlet_points import placed_at_hamlet
from real_addresses import GROUPS, by_unit, read_rows


class Country:
    """Ô có nhà và mọi ô của từng xã, dựng khi cần."""

    def __init__(self, admin: Path, folder: Path) -> None:
        shapes, units = communes(admin)
        self._shape = {u[0]: g for g, u in zip(shapes, units, strict=True) if u is not None}
        tiles = sorted(folder.glob("*.csv"))
        self._tiles = {t.stem for t in tiles}
        rows = np.concatenate([np.loadtxt(t, delimiter=",", dtype=np.int32, ndmin=2) for t in tiles])
        self._rows = rows[np.lexsort((rows[:, 1], rows[:, 0]))]
        self._known: dict[str, tuple[frozenset[Cell], dict[Cell, int]] | None] = {}

    def commune(self, code: str) -> tuple[frozenset[Cell], dict[Cell, int]] | None:
        """(mọi ô có tâm trong xã, số nhà của ô có nhà); ``None`` khi chưa có đủ số liệu của xã."""
        if code not in self._known:
            self._known[code] = self._read(code)
        return self._known[code]

    def _read(self, code: str) -> tuple[frozenset[Cell], dict[Cell, int]] | None:
        shape = self._shape.get(code)
        if shape is None:
            return None
        west, south, east, north = shape.bounds
        if not {_quadkey(lat, lon) for lat in (south, north) for lon in (west, east)} <= self._tiles:
            return None
        (i0, j0), (i1, j1) = cell_of(south, west), cell_of(north, east)
        i, j = (a.ravel() for a in np.meshgrid(np.arange(i0, i1 + 1), np.arange(j0, j1 + 1), indexing="ij"))
        inside = shapely.contains_xy(shape, (j + 0.5) * DLON, (i + 0.5) * DLAT)
        cells = frozenset(zip(i[inside].tolist(), j[inside].tolist(), strict=True))
        lo, hi = np.searchsorted(self._rows[:, 0], [i0, i1 + 1])
        return cells, {(a, b): n for a, b, n in self._rows[lo:hi].tolist() if (a, b) in cells}


def _quadkey(lat: float, lon: float, level: int = 9) -> str:
    n = 2**level
    x = int((lon + 180) / 360 * n)
    s = math.sin(math.radians(lat))
    y = int((0.5 - math.log((1 + s) / (1 - s)) / (4 * math.pi)) * n)
    return "".join(str(((x >> k) & 1) + 2 * ((y >> k) & 1)) for k in range(level - 1, -1, -1))


@dataclass(frozen=True)
class Outcome:
    commune: str
    addresses: int
    circle_km2: float  # tìm từ điểm mốc ra ngoài
    ordered_km2: float  # tìm theo thứ tự của hệ thống
    first_km2: float
    all_km2: float  # tìm trước và tìm tiếp
    in_first: float  # tỉ lệ địa chỉ nằm trong phần tìm trước
    in_all: float


def search(
    loc: Location, resolver: AdminResolver, country: Country, truth: Iterable[tuple[float, float]]
) -> Outcome | None:
    clue = clue_of(loc)
    if clue is None or loc.lat is None or loc.lon is None or loc.commune_code is None:
        return None
    codes = _communes(loc, clue, resolver)
    known = {code: got for code in codes if (got := country.commune(code)) is not None}
    if len(known) < len(codes):
        return None
    everywhere = frozenset().union(*(cells for cells, _ in known.values()))
    houses = HouseMap({code: counted for code, (_, counted) in known.items()}).of(codes)
    weights = cell_weights(
        houses, loc.lat, loc.lon, scale_of(clue, resolver.area.radius_of(loc.commune_code))
    )
    lat, lon = loc.lat, loc.lon
    by_distance = sorted(everywhere, key=lambda c: haversine_m(lat, lon, *cell_center(c)))
    # Ô không có nhà nào đứng sau cùng, theo khoảng cách: đội vẫn sẽ tới đó nếu chưa thấy
    ordered = sorted(weights, key=lambda c: -weights[c])
    ordered += [c for c in by_distance if c not in weights]
    where = [cell_of(*t) for t in truth]
    where = [c for c in where if c in everywhere]
    if not where:
        return None
    one = area_km2(by_distance[:1])
    first, then = split_by_share(weights)
    first_set, all_set = set(first), {*first, *then}
    rank_circle = {c: k for k, c in enumerate(by_distance, 1)}
    rank_ordered = {c: k for k, c in enumerate(ordered, 1)}
    return Outcome(
        loc.commune_code,
        len(where),
        statistics.median(rank_circle[c] for c in where) * one,
        statistics.median(rank_ordered[c] for c in where) * one,
        area_km2(first),
        area_km2([*first, *then]),
        sum(c in first_set for c in where) / len(where),
        sum(c in all_set for c in where) / len(where),
    )


def report(title: str, rows: list[Outcome]) -> None:
    if not rows:
        print(f"{title}: không có câu nào")
        return
    n = len(rows)
    circle, ordered = (sorted(getattr(r, k) for r in rows) for k in ("circle_km2", "ordered_km2"))
    less = sum(r.ordered_km2 < r.circle_km2 for r in rows)
    print(
        f"{title}: {n} tên, {len({r.commune for r in rows})} xã, {sum(r.addresses for r in rows)} địa chỉ\n"
        f"  từ mốc ra ngoài:  trung vị {_q(circle, 0.5):.1f} km², p90 {_q(circle, 0.9):.1f} km²\n"
        f"  theo thứ tự nhà:  trung vị {_q(ordered, 0.5):.1f} km², p90 {_q(ordered, 0.9):.1f} km²;"
        f" tìm ít hơn ở {less / n:.0%} số tên\n"
        f"  phần tìm trước:   {statistics.median(r.first_km2 for r in rows):.1f} km²,"
        f" chứa {statistics.fmean(r.in_first for r in rows):.0%} nhà thật\n"
        f"  cả phần tìm tiếp: {statistics.median(r.all_km2 for r in rows):.1f} km²,"
        f" chứa {statistics.fmean(r.in_all for r in rows):.0%} nhà thật"
    )


def _q(ordered: list[float], p: float) -> float:
    return ordered[max(0, math.ceil(p * len(ordered)) - 1)]


def main() -> None:
    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    parser.add_argument("addresses", type=Path, help="tệp của build_real_addresses.py")
    parser.add_argument("communes", type=Path)
    parser.add_argument("cells", type=Path)
    parser.add_argument("--osm", type=Path, help="đo cả câu có tên thôn")
    parser.add_argument("--group", choices=GROUPS, default="phat-trien")
    args = parser.parse_args()

    country = Country(args.communes, args.cells)
    results: dict[tuple[Clue, bool], list[Outcome]] = defaultdict(list)

    def add(clue: Clue, loc: Location, resolver: AdminResolver, truth: list[tuple[float, float]]) -> None:
        if clue_of(loc) is not clue or loc.commune_code is None:
            return
        found = search(loc, resolver, country, truth)
        if found is not None:
            results[clue, resolver.area.radius_of(loc.commune_code) > MIN_COMMUNE_RADIUS_M].append(found)

    for province, units in by_unit(read_rows(args.addresses, args.group)).items():
        resolver = AdminResolver([province])
        homes: dict[str, set[tuple[float, float]]] = defaultdict(set)
        for text, rows in units.items():
            loc = locate(text, resolver)
            for r in rows:
                homes[str(r["code"])].add((r["lat"], r["lon"]))
            add(Clue.XA_CU, loc, resolver, [(r["lat"], r["lon"]) for r in rows])
        for p in resolver._places:
            if not p.old_district and (truth := homes.pop(p.match.ward_code, None)):
                add(Clue.XA_MOI, locate(f"{p.match.ward}, {province}", resolver), resolver, sorted(truth))
    if args.osm is not None:
        hamlets = defaultdict(list)
        for f in placed_at_hamlet(args.osm, args.communes, args.group):
            hamlets[f.address.code, f.hamlet].append(f)
        for found in hamlets.values():
            truth = [(f.address.lat, f.address.lon) for f in found]
            add(Clue.THON, found[0].after, found[0].resolver, truth)

    for large in (True, False):
        size = "bán kính trên 3 km" if large else "bán kính tới 3 km (hệ thống không dùng ở đây)"
        print(f"\nXã {size}, nhóm {args.group}")
        for clue, title in ((Clue.XA_MOI, "Tên xã mới"), (Clue.XA_CU, "Tên xã cũ"), (Clue.THON, "Tên thôn")):
            report(title, results[clue, large])


if __name__ == "__main__":
    main()
