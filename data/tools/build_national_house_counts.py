"""Đếm công trình theo ô 200 m của cả nước, mỗi mảnh bản đồ một tệp: đầu vào ``<thư mục ô>`` của ``eval/geo/search_order.py``.

Nguồn: Global ML Building Footprints của Microsoft (https://github.com/microsoft/GlobalMLBuildingFootprints), giấy phép
CDLA-Permissive-2.0. Đó là đường viền mái nhà do máy nhận ra từ ảnh vệ tinh: có cả nhà kho, chuồng trại; thiếu nhà dưới tán cây.
Chỉ số đếm theo ô được giữ lại, không giữ hình căn nhà nào.

Tải các mảnh có ``RegionName=Vietnam`` trong ``dataset-links.csv`` của nguồn. Tên tệp phải bắt đầu bằng mã mảnh bậc 9 của Bing Maps
(``132213201_.csv.gz``), hoặc tệp nằm trong thư mục ``quadkey=132213201`` như ở nguồn. Rồi:

    cd backend && uv run python ../data/tools/build_national_house_counts.py <thư mục mảnh> <thư mục ra>

Mỗi mảnh ra ``<mã mảnh>.csv`` gồm các dòng ``i,j,số công trình``, không có dòng tiêu đề, xếp theo ô. Tệp được đọc từng dòng nên
không cần bộ nhớ lớn; cùng đầu vào thì ra đúng từng byte.

Công trình tính vào ô chứa ĐỈNH ĐẦU của nó: đó là cách đếm của bộ tệp đã dùng cho các số ở F08 R-12. Ngày 24/12/2026 đã dựng lại hai
mảnh 132213201 và 132213203 và khớp từng byte; 24 mảnh kia của bộ đó chưa so vì máy không còn tệp nguồn.
``build_house_counts.py`` (tệp của tỉnh, dùng khi chạy) lại lấy trung bình các đỉnh; ``--point trung-binh`` đếm theo cách đó. Hai cách
xếp 4,7% công trình vào hai ô khác nhau, gần như luôn kề nhau (12 mảnh, 2.477.644 công trình).

Tự kiểm: gần hết công trình phải nằm trong mảnh ghi ở tên tệp (chặn tệp đặt nhầm tên hay tọa độ bị đảo), tệp nén cụt hay một dòng
hỏng thì dừng, và tệp ghi ra được đọc lại để so với số đã đếm. Sai thì không ghi mảnh đó.
"""

from __future__ import annotations

import argparse
import csv
import gzip
import json
import math
import re
import sys
from collections import Counter, defaultdict
from collections.abc import Callable, Iterable, Iterator
from pathlib import Path

from cuunan.geo.grid import Cell, cell_of

LEVEL = 9
# Nguồn xếp cả nhà nằm ngoài mép tới khoảng 175 m vào mảnh. Trong 26 mảnh đã đếm, mảnh thấp nhất có khoảng 98,6% nằm trong
MIN_INSIDE = 0.95
_NAME = re.compile(rf"(?:quadkey=)?([0-3]{{{LEVEL}}})(?![0-9])")


def quadkey(lat: float, lon: float, level: int = LEVEL) -> str:
    """Mã mảnh Bing Maps chứa một điểm."""
    n = 2**level
    x = int((lon + 180) / 360 * n)
    s = math.sin(math.radians(lat))
    y = int((0.5 - math.log((1 + s) / (1 - s)) / (4 * math.pi)) * n)
    return "".join(str(((x >> k) & 1) + 2 * ((y >> k) & 1)) for k in range(level - 1, -1, -1))


def tiles(folder: Path) -> dict[str, list[Path]]:
    """Mã mảnh → các tệp của nó; một mảnh có thể được nguồn chia thành nhiều phần."""
    out: dict[str, list[Path]] = defaultdict(list)
    for path in sorted(folder.rglob("*.csv.gz")):
        found = _NAME.match(path.name) or _NAME.match(path.parent.name)
        if found is None:
            raise ValueError(f"{path}: tên tệp và thư mục đều không có mã mảnh bậc {LEVEL}")
        out[found[1]].append(path)
    return dict(sorted(out.items()))


Point = tuple[float, float]  # (vĩ độ, kinh độ)


def first_vertex(ring: list[list[float]]) -> Point:
    return ring[0][1], ring[0][0]


def mean_vertex(ring: list[list[float]]) -> Point:
    return sum(p[1] for p in ring) / len(ring), sum(p[0] for p in ring) / len(ring)


POINTS = {"dinh-dau": first_vertex, "trung-binh": mean_vertex}


def points(path: Path, point_of: Callable[[list[list[float]]], Point]) -> Iterator[Point]:
    """Điểm đại diện của từng công trình, lấy từ vòng ngoài của đa giác."""
    with gzip.open(path, "rt", encoding="utf-8") as fh:
        for number, line in enumerate(fh, 1):
            try:
                # đỉnh cuối lặp lại đỉnh đầu
                point = point_of(json.loads(line)["geometry"]["coordinates"][0][:-1])
            except (ValueError, KeyError, IndexError, TypeError, ZeroDivisionError) as exc:
                raise ValueError(f"{path}, dòng {number}: không đọc được đa giác") from exc
            yield point


def count(key: str, where: Iterable[Point]) -> Counter[Cell]:
    """Số công trình của từng ô; báo lỗi khi các điểm không thuộc mảnh ``key``."""
    cells: Counter[Cell] = Counter()
    read = inside = 0
    for lat, lon in where:
        read += 1
        inside += quadkey(lat, lon) == key
        cells[cell_of(lat, lon)] += 1
    if not read:
        raise ValueError(f"{key}: không có công trình nào")
    if inside < MIN_INSIDE * read:
        raise ValueError(f"{key}: chỉ {inside}/{read} công trình nằm trong mảnh, tên tệp hoặc tọa độ sai")
    return cells


def write(path: Path, cells: Counter[Cell]) -> None:
    """Ghi qua tệp tạm, đọc lại để so, rồi mới đổi tên: máy dừng giữa chừng thì không để lại tệp cụt."""
    part = path.with_suffix(".part")
    with part.open("w", encoding="ascii", newline="") as fh:
        csv.writer(fh).writerows((i, j, n) for (i, j), n in sorted(cells.items()))
    with part.open(encoding="ascii", newline="") as fh:
        back = Counter({(int(i), int(j)): int(n) for i, j, n in csv.reader(fh)})
    if back != cells:
        raise OSError(f"{part}: đọc lại khác với số đã đếm")
    part.replace(path)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    parser.add_argument("tiles", type=Path, help="thư mục chứa các mảnh *.csv.gz")
    parser.add_argument("out", type=Path, help="thư mục ghi <mã mảnh>.csv")
    parser.add_argument("--only", action="append", metavar="MÃ_MẢNH", help="chỉ làm mảnh này, lặp lại được")
    parser.add_argument("--point", choices=POINTS, default="dinh-dau", help="điểm đại diện của công trình")
    args = parser.parse_args(argv)

    found = tiles(args.tiles)
    if missing := set(args.only or ()) - found.keys():
        parser.error(f"không thấy mảnh {', '.join(sorted(missing))}")
    if not found:
        parser.error(f"không có tệp *.csv.gz nào trong {args.tiles}")
    args.out.mkdir(parents=True, exist_ok=True)
    houses = squares = 0
    for key in args.only or found:
        cells = count(key, (c for path in found[key] for c in points(path, POINTS[args.point])))
        write(args.out / f"{key}.csv", cells)
        houses, squares = houses + cells.total(), squares + len(cells)
        print(f"{key}: {cells.total()} công trình, {len(cells)} ô", flush=True)
    print(f"Tổng: {houses} công trình, {squares} ô")
    return 0


if __name__ == "__main__":
    sys.exit(main())
