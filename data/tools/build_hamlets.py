"""Dựng danh bạ thôn, buôn, khu phố có tên của tỉnh hoạt động (F08 T039) từ OpenStreetMap.

Chỉ lấy thôn mang TÊN ("Mỹ Xuân", "Ea Kmar"). Thôn chỉ có số ("Thôn 2") bị bỏ có chủ ý: trên địa chỉ thật, điểm của thôn đánh số
không gần nhà hơn tâm xã, vì gộp xã làm số bị lặp (``eval/geo/hamlet_points.py``). Điểm mang đúng tên xã, cũ hay mới, cũng bị
bỏ: trên bản đồ đó thường là trung tâm xã chứ không phải một thôn.

    cd backend && uv run --with osmium python ../data/tools/build_hamlets.py <vietnam-latest.osm.pbf> --date 2026-12-22

Kết quả ``data/reference/thon.csv`` là dữ liệu dẫn xuất của OpenStreetMap nên giữ giấy phép ODbL 1.0. Cùng một đầu vào thì ra
đúng từng byte.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import re
import sys
from collections import Counter, defaultdict
from collections.abc import Iterator
from pathlib import Path

from cuunan.geo.admin import AdminResolver
from cuunan.geo.boundaries import CommuneMap
from cuunan.geo.hamlets import FIELDS
from cuunan.nlp.hamlet import hamlet_name_key
from cuunan.nlp.normalize import fold

REFERENCE = Path(__file__).resolve().parents[1] / "reference"
SETTLEMENTS = frozenset({"village", "hamlet", "suburb", "quarter", "neighbourhood", "isolated_dwelling"})
_NUMBER_ONLY = re.compile(r"\d+[a-z]?|[ivx]+")


def settlements(pbf: Path) -> Iterator[tuple[str, str, float, float]]:
    """(mã đối tượng, tên, vĩ độ, kinh độ); tên khác của cùng một nơi thành dòng riêng."""
    import osmium

    for obj in osmium.FileProcessor(str(pbf), osmium.osm.NODE).with_filter(osmium.filter.KeyFilter("place")):
        if obj.tags["place"] in SETTLEMENTS:
            names = [obj.tags[k] for k in ("name", "name:vi", "alt_name", "old_name") if k in obj.tags]
            for name in dict.fromkeys(n.strip() for joined in names for n in joined.split(";")):
                yield f"n{obj.id}", name, obj.location.lat, obj.location.lon


def unit_names(resolver: AdminResolver) -> dict[str, set[str]]:
    """Mã xã mới → tên của chính nó và của các xã cũ nằm trong nó, ở dạng tra danh bạ."""
    out: dict[str, set[str]] = defaultdict(set)
    for place in resolver._places:
        for code in (place.match.ward_code, *(c for c, _ in place.match.also)):
            out[code].add(place.base.replace(" ", ""))
    return out


def why_dropped(
    name: str, commune_code: str, units: dict[str, set[str]], resolver: AdminResolver
) -> str | None:
    """Lý do không đưa một tên vào danh bạ thôn; ``None`` khi đó là tên thôn dùng được."""
    name = resolver._respell(name)  # "Buôn Mê Thuột" → "Buôn Ma Thuột"
    key = hamlet_name_key(name)
    if len(key) < 2 or _NUMBER_ONLY.fullmatch(key):
        return "chỉ có số"
    if key in units[commune_code]:
        return "trùng tên xã, cũ hay mới"
    if {fold(name), f"buon {fold(name)}"} & {n for n in resolver.admin_names if n.startswith("buon ")}:
        return "tên đơn vị hành chính mở đầu bằng Buôn"
    return None


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("osm", type=Path)
    parser.add_argument("--date", required=True, help="ngày của bản trích OpenStreetMap")
    parser.add_argument("--province", default="Đắk Lắk")
    args = parser.parse_args()

    communes = CommuneMap.load(REFERENCE / "communes.geojson")
    if communes is None:
        sys.exit("chưa có data/reference/communes.geojson: chạy build_communes.py trước")
    resolver = AdminResolver([args.province])
    units = unit_names(resolver)
    rows: set[tuple[str, str, str, str, str]] = set()
    dropped: Counter[str] = Counter()
    for osm_id, name, lat, lon in settlements(args.osm):
        commune = next((c for c in communes.own if c.contains(lat, lon)), None)
        if commune is None:
            continue
        if reason := why_dropped(name, commune.code, units, resolver):
            dropped[reason] += 1
        else:
            rows.add((commune.code, name, f"{lat:.5f}", f"{lon:.5f}", osm_id))
    digest = hashlib.file_digest(args.osm.open("rb"), "md5").hexdigest()
    out = REFERENCE / "thon.csv"
    with out.open("w", encoding="utf-8", newline="") as fh:
        fh.write(
            f"# © OpenStreetMap contributors, ODbL 1.0; Geofabrik vietnam-latest {args.date}, md5 {digest}\n"
        )
        writer = csv.writer(fh, lineterminator="\n")
        writer.writerow(FIELDS)
        writer.writerows(sorted(rows))
    print(f"{len(rows)} tên thôn ở {len({r[0] for r in rows})}/{len(communes.own)} xã; bỏ {dict(dropped)}")


if __name__ == "__main__":
    main()
