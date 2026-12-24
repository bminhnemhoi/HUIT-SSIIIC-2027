"""Đếm công trình theo ô 200 m cho từng xã của tỉnh hoạt động (F08 T043).

Nguồn: Global ML Building Footprints của Microsoft (https://github.com/microsoft/GlobalMLBuildingFootprints), giấy phép
CDLA-Permissive-2.0. Đó là đường viền mái nhà do máy nhận ra từ ảnh vệ tinh: có cả nhà kho, chuồng trại; thiếu nhà dưới tán cây.
Chỉ số đếm theo ô được giữ lại, không giữ hình căn nhà nào.

Tải các mảnh ``*.csv.gz`` có ``RegionName=Vietnam`` phủ tỉnh vào một thư mục (danh sách ở ``dataset-links.csv`` của nguồn), rồi:

    cd backend && uv run --with shapely --with numpy python ../data/tools/build_house_counts.py <thư mục mảnh> \\
        <vnm_admin2.geojson> --date 2026-02-23

Xã của một ô là xã có ranh giới gốc (chưa đơn giản hóa, xem ``build_communes.py``) chứa tâm ô. Cùng đầu vào thì ra đúng từng byte.
"""

from __future__ import annotations

import argparse
import gzip
import json
import math
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
import shapely
from build_communes import features, library_units, short_province
from cuunan.config import Settings
from cuunan.geo.grid import DLAT, DLON
from shapely.geometry import shape

OUT = Path(__file__).resolve().parents[1] / "reference" / "nha-theo-o.csv"
SOURCE = "Microsoft Global ML Building Footprints, CDLA-Permissive-2.0"


def count(tiles: list[Path], box: tuple[float, float, float, float]) -> Counter[tuple[int, int]]:
    """Mỗi công trình tính vào ô chứa trung bình các đỉnh của nó."""
    west, south, east, north = box
    cells: Counter[tuple[int, int]] = Counter()
    for path in tiles:
        with gzip.open(path, "rt", encoding="utf-8") as fh:
            for line in fh:
                ring = json.loads(line)["geometry"]["coordinates"][0][:-1]
                lon = sum(p[0] for p in ring) / len(ring)
                lat = sum(p[1] for p in ring) / len(ring)
                if west <= lon <= east and south <= lat <= north:
                    cells[math.floor(lat / DLAT), math.floor(lon / DLON)] += 1
    return cells


def main() -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    parser.add_argument("tiles", type=Path)
    parser.add_argument("communes", type=Path, help="vnm_admin2.geojson của bộ cod-ab-vnm")
    parser.add_argument("--date", required=True, help="ngày của bộ công trình, YYYY-MM-DD")
    args = parser.parse_args()

    provinces = {short_province(p) for p in Settings(_env_file=None).operating_provinces}
    units = library_units()
    shapes, codes = [], []
    for f in features(args.communes):
        province = short_province(f["properties"]["adm1_name"])
        if province in provinces:
            unit = units[province, short_province(f["properties"]["adm2_name"])]
            shapes.append(shape(f["geometry"]))
            codes.append(str(unit["wardCode"]))
    bounds = shapely.total_bounds(np.array(shapes))
    cells = sorted(count(sorted(args.tiles.glob("*.gz")), tuple(bounds)).items())
    centres = shapely.points(
        [(j + 0.5) * DLON for (_, j), _ in cells], [(i + 0.5) * DLAT for (i, _), _ in cells]
    )
    rows: dict[tuple[str, int], list[tuple[int, int]]] = defaultdict(list)
    at, commune = shapely.STRtree(shapes).query(centres, predicate="within")
    for k, c in zip(at.tolist(), commune.tolist(), strict=True):
        (i, j), houses = cells[k]
        rows[codes[c], i].append((j, houses))

    with OUT.open("w", encoding="utf-8", newline="\n") as fh:
        fh.write(f"# {SOURCE}; bản {args.date}. cells: các cặp bước-cột:số-công-trình\n")
        fh.write("commune_code,row,cells\n")
        for (code, i), found in sorted(rows.items()):
            steps, before = [], 0
            for j, houses in sorted(found):
                steps.append(f"{j - before}:{houses}")
                before = j
            fh.write(f"{code},{i},{' '.join(steps)}\n")
    houses = sum(n for r in rows.values() for _, n in r)
    print(
        f"{houses} công trình, {sum(map(len, rows.values()))} ô, {len({c for c, _ in rows})}/{len(codes)} xã"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
