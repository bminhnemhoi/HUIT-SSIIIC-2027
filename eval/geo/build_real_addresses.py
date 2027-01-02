"""Dựng tập địa chỉ thật để đo bước định vị (F08): mỗi dòng là một địa chỉ OpenStreetMap và xã mới đang chứa nó.

Đáp án không lấy từ bộ giải hay thư viện địa chỉ: đó là xã có đa giác chính thức (COD-AB) chứa điểm trên bản đồ. Phần chữ là
tên xã, huyện, tỉnh cũ do người vẽ bản đồ ghi ở thẻ ``addr:*``. Tên cửa hàng, tên người, số nhà và tên đường bị bỏ ngay
khi đọc.

Hai tệp đầu vào đều công khai (địa chỉ tải và mã băm ở ``eval/geo/README.md``). Kết quả là dữ liệu dẫn xuất của
OpenStreetMap (ODbL), nên để ngoài repo; ai cần thì dựng lại. Mất khoảng một phút:

    cd backend && uv run --with osmium --with shapely python ../eval/geo/build_real_addresses.py \\
        <vietnam-latest.osm.pbf> <vnm_admin2.geojson> <dia-chi-that.jsonl>
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from collections.abc import Iterator
from pathlib import Path

import shapely
from cuunan.geo.admin import _vau_rows
from shapely.geometry import shape

KEPT = ("subdistrict", "district", "province", "city")  # thẻ addr:* giữ lại
_WARD_TYPE = re.compile(r"^(xã|phường|đặc khu|thị trấn)\s+")
_PROVINCE_TYPE = re.compile(r"^(tỉnh|thành phố|tp\.?)\s+")


def addresses(pbf: Path) -> Iterator[dict]:
    """Mọi đối tượng (điểm, nhà) có ghi cả tên xã và tên huyện."""
    import osmium  # chỉ lệnh này cần; ``point_rules.py`` dùng lại phần đa giác bên dưới

    wanted = osmium.filter.KeyFilter("addr:subdistrict")
    for obj in osmium.FileProcessor(str(pbf)).with_locations().with_filter(wanted):
        if obj.is_relation() or "addr:district" not in obj.tags:
            continue
        if obj.is_node():
            points = [(obj.location.lat, obj.location.lon)]
        else:
            points = [(n.location.lat, n.location.lon) for n in obj.nodes if n.location.valid()]
        if not points:
            continue
        lat, lon = (round(sum(p[i] for p in points) / len(points), 6) for i in (0, 1))
        yield {"lat": lat, "lon": lon, **{k: obj.tags[f"addr:{k}"] for k in KEPT if f"addr:{k}" in obj.tags}}


def name_key(name: str, kind: re.Pattern[str]) -> str:
    """Tên còn nguyên dấu tiếng Việt: hai xã chỉ khác nhau ở dấu là hai xã khác nhau."""
    plain = " ".join(name.casefold().replace("-", " ").translate({ord(c): None for c in "'’`"}).split())
    return kind.sub("", plain)


def communes(path: Path) -> tuple[list, list[tuple[str, str] | None]]:
    """Đa giác chính thức của cả nước, và (mã xã, tỉnh) của từng đa giác theo danh bạ."""
    codes: dict[tuple[str, str], tuple[str, str]] = {}
    for r in _vau_rows("SELECT ward, wardCode, provinceShort FROM admin_units"):
        key = (name_key(r["provinceShort"], _PROVINCE_TYPE), name_key(r["ward"] or "", _WARD_TYPE))
        codes[key] = (str(r["wardCode"]), r["provinceShort"])
    shapes, units = [], []
    with path.open(encoding="utf-8") as fh:  # tệp gốc ghi mỗi đối tượng một dòng
        for line in fh:
            line = line.strip().rstrip(",")
            if not line.startswith("{") or '"type":"Feature"' not in line[:40].replace(" ", ""):
                continue
            f = json.loads(line)
            p = f["properties"]
            shapes.append(shapely.make_valid(shape(f["geometry"])))
            units.append(
                codes.get((name_key(p["adm1_name"], _PROVINCE_TYPE), name_key(p["adm2_name"], _WARD_TYPE)))
            )
    return shapes, units


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("osm", type=Path)
    parser.add_argument("communes", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()

    found = list(addresses(args.osm))
    shapes, units = communes(args.communes)
    points = shapely.points([a["lon"] for a in found], [a["lat"] for a in found])
    under = dict(zip(*shapely.STRtree(shapes).query(points, predicate="within").tolist(), strict=True))
    dropped: Counter[str] = Counter()
    with args.out.open("w", encoding="utf-8", newline="\n") as fh:
        for i, address in enumerate(found):
            unit = units[under[i]] if i in under else None
            if unit is None:
                dropped["ngoài mọi xã" if i not in under else "tên xã không có trong danh bạ"] += 1
                continue
            row = {**address, "code": unit[0], "province_new": unit[1]}
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")
    print(f"{len(found) - sum(dropped.values())} địa chỉ, bỏ {dict(dropped)}", file=sys.stderr)


if __name__ == "__main__":
    main()
