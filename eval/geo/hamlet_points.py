"""Điểm thôn có gần nhà hơn tâm xã không (F08 US7)? Đo bằng chính ``locate()`` trên địa chỉ thật có ghi tên thôn.

Mỗi địa chỉ OpenStreetMap có ghi "thôn ...", "ấp ..." thành một câu "<thôn>, <xã, huyện, tỉnh cũ>" (thiếu tên cũ thì dùng tên
xã mới). Câu được định vị hai lần, có và không có danh bạ thôn, rồi so với tọa độ thật của địa chỉ. Chỉ tính các câu mà bộ giải
đã ra đúng xã, vì đây là phép đo của riêng bước thôn. Danh bạ thôn dựng đúng như ``data/tools/build_hamlets.py``, trừ một điều:
``--numbered`` giữ cả thôn chỉ có số, để thấy vì sao bản chính thức bỏ chúng.

Nhóm ``giu-rieng`` là các tỉnh không dùng để chọn quy tắc; mỗi lần mở phải ghi một dòng ở ``eval/geo/README.md``.

    cd backend && uv run --with osmium --with shapely python ../eval/geo/hamlet_points.py \\
        <vietnam-latest.osm.pbf> <vnm_admin2.geojson> --group phat-trien
"""

from __future__ import annotations

import argparse
import math
import re
import statistics
import sys
from collections import defaultdict
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

import shapely
from build_real_addresses import communes
from cuunan.domain.models import Location
from cuunan.geo.admin import AdminResolver
from cuunan.geo.coords import haversine_m
from cuunan.geo.hamlets import HAMLET_RADIUS_M, Hamlet, HamletMap
from cuunan.geo.locate import locate
from real_addresses import DEV_PROVINCES, GROUPS, unit_text, wilson

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "data" / "tools"))
from build_hamlets import settlements, unit_names, why_dropped

_HAMLET = re.compile(
    r"\b(?:thôn|ấp|xóm|buôn|làng|khóm|khu phố|tổ dân phố|kp|tdp|plei)\s+[^\s,;()][^,;()]*", re.I
)
_UNIT_KEYS = ("subdistrict", "district", "province", "city")
_TEXT_KEYS = ("hamlet", "place", "village", "neighbourhood", "quarter", "subdistrict", "street", "full")


@dataclass(frozen=True)
class Address:
    lat: float
    lon: float
    hamlet: str
    unit: str
    code: str
    province: str


@dataclass(frozen=True)
class Row:
    code: str
    hamlet: str  # tên trong danh bạ
    node_m: float  # điểm thôn cách nhà
    centre_m: float  # tâm xã cách nhà


def addresses(pbf: Path) -> list[tuple[float, float, str, str]]:
    """(vĩ độ, kinh độ, "thôn ...", tên xã huyện tỉnh cũ). Tên cửa hàng, tên người, số nhà bị bỏ ngay khi đọc."""
    import osmium

    out = []
    keys = osmium.filter.KeyFilter(*(f"addr:{k}" for k in _TEXT_KEYS))
    for obj in osmium.FileProcessor(str(pbf)).with_locations().with_filter(keys):
        if obj.is_relation():
            continue
        tags = {k: obj.tags[f"addr:{k}"] for k in {*_TEXT_KEYS, *_UNIT_KEYS} if f"addr:{k}" in obj.tags}
        named = next((m.group() for k in _TEXT_KEYS if (m := _HAMLET.search(tags.get(k, "")))), None)
        if named is None:
            continue
        if obj.is_node():
            points = [(obj.location.lat, obj.location.lon)]
        else:
            points = [(n.location.lat, n.location.lon) for n in obj.nodes if n.location.valid()]
        if points:
            lat, lon = (sum(p[i] for p in points) / len(points) for i in (0, 1))
            out.append((lat, lon, named.strip(), unit_text(tags)))
    return out


def under(tree: shapely.STRtree, lats: list[float], lons: list[float]) -> dict[int, int]:
    return dict(zip(*tree.query(shapely.points(lons, lats), predicate="within").tolist(), strict=True))


def report(title: str, rows: list[Row]) -> None:
    """Mỗi thôn tính một lần (trung vị các địa chỉ của nó), để vài phường đông địa chỉ không lấn át phần còn lại."""
    if not rows:
        print(f"{title}: không có câu nào")
        return
    by_hamlet: dict[tuple[str, str], list[Row]] = defaultdict(list)
    for r in rows:
        by_hamlet[r.code, r.hamlet].append(r)
    node = [statistics.median(r.node_m for r in g) for g in by_hamlet.values()]
    centre = [statistics.median(r.centre_m for r in g) for g in by_hamlet.values()]
    closer = sum(a < b for a, b in zip(node, centre, strict=True))
    held = sum(sum(r.node_m <= HAMLET_RADIUS_M for r in g) / len(g) for g in by_hamlet.values()) / len(node)
    low, high = wilson(closer, len(node))
    print(
        f"{title}: {len(rows)} địa chỉ, {len(node)} thôn\n"
        f"  điểm thôn cách nhà: trung vị {statistics.median(node):.0f} m, p90 {_p90(node):.0f} m\n"
        f"  tâm xã cách nhà:    trung vị {statistics.median(centre):.0f} m, p90 {_p90(centre):.0f} m\n"
        f"  điểm thôn gần hơn ở {closer / len(node):.0%} số thôn ({low:.0%} tới {high:.0%})\n"
        f"  nhà nằm trong {HAMLET_RADIUS_M:.0f} m quanh điểm thôn: {held:.0%} theo thôn,"
        f" {sum(r.node_m <= HAMLET_RADIUS_M for r in rows) / len(rows):.0%} theo địa chỉ"
    )


def _p90(values: list[float]) -> float:
    return sorted(values)[math.ceil(0.9 * len(values)) - 1]


@dataclass(frozen=True)
class Found:
    text: str
    address: Address
    hamlet: str  # tên trong danh bạ
    numbered: bool
    before: Location  # không có danh bạ thôn
    after: Location  # có danh bạ thôn
    resolver: AdminResolver


def placed_at_hamlet(pbf: Path, admin: Path, group: str, numbered: bool = False) -> Iterator[Found]:
    """Các câu ra đúng xã và được đặt ở điểm của một thôn."""
    shapes, units = communes(admin)
    tree = shapely.STRtree(shapes)
    dev = group == "phat-trien"

    hamlets: dict[str, list[tuple[str, str, float, float]]] = defaultdict(list)
    nodes = list(settlements(pbf))
    for i, j in under(tree, [n[2] for n in nodes], [n[3] for n in nodes]).items():
        if (unit := units[j]) is not None and (unit[1] in DEV_PROVINCES) == dev:
            hamlets[unit[1]].append((unit[0], nodes[i][1], nodes[i][2], nodes[i][3]))

    todo: dict[str, set[Address]] = defaultdict(set)
    found = addresses(pbf)
    for i, j in under(tree, [a[0] for a in found], [a[1] for a in found]).items():
        if (unit := units[j]) is not None and (unit[1] in DEV_PROVINCES) == dev:
            lat, lon, name, text = found[i]
            todo[unit[1]].add(Address(round(lat, 4), round(lon, 4), name, text, *unit))

    asked = right = 0
    for province, items in todo.items():
        plain = AdminResolver([province])
        names = unit_names(plain)
        kept = [
            Hamlet(code, name, lat, lon)
            for code, name, lat, lon in hamlets[province]
            if (why := why_dropped(name, code, names, plain)) is None or (numbered and why == "chỉ có số")
        ]
        known = HamletMap(kept)
        better = AdminResolver([province], hamlets=known)
        new_names = {
            p.match.ward_code: f"{p.match.ward}, {province}" for p in plain._places if not p.old_district
        }
        for a in items:
            asked += 1
            text = f"{a.hamlet}, {a.unit or new_names.get(a.code, province)}"
            before, after = locate(text, plain), locate(text, better)
            if before.lat is None or after.lat is None or after.commune_code != a.code:
                continue
            right += 1
            if (after.lat, after.lon) == (before.lat, before.lon):
                continue  # danh bạ không có thôn này: vị trí như cũ
            hamlet = known.find(text, [a.code])[0].name
            only_number = why_dropped(hamlet, a.code, names, plain) is not None
            yield Found(text, a, hamlet, only_number, before, after, better)
    print(f"nhóm {group}: {asked} địa chỉ có tên thôn, {right} ra đúng xã")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("osm", type=Path)
    parser.add_argument("communes", type=Path)
    parser.add_argument("--group", choices=GROUPS, default="phat-trien")
    parser.add_argument("--numbered", action="store_true", help="giữ cả thôn chỉ có số")
    args = parser.parse_args()

    results: dict[bool, list[Row]] = {False: [], True: []}
    for f in placed_at_hamlet(args.osm, args.communes, args.group, args.numbered):
        a = f.address
        node, centre = (haversine_m(a.lat, a.lon, p.lat, p.lon) for p in (f.after, f.before))
        results[f.numbered].append(Row(a.code, f.hamlet, node, centre))
    report("Thôn có tên", results[False])
    if args.numbered:
        report("Thôn đánh số", results[True])


if __name__ == "__main__":
    main()
