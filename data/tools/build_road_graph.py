"""Dựng mạng đường cho bộ định tuyến cục bộ (F23 T005, ADR-0010) từ một bản trích OpenStreetMap có sẵn trên máy.

    cd backend && uv run --with osmium python ../data/tools/build_road_graph.py <vietnam-latest.osm.pbf> --date 2026-12-22

Bản trích lấy ở https://download.geofabrik.de/asia/vietnam.html (công khai, không cần khóa); công cụ không gọi mạng. Mỗi vùng ở
``REGIONS`` ra một tệp ``data/reference/road_graph/<vùng>.npz``. Tệp là dữ liệu dẫn xuất của OpenStreetMap nên giữ ODbL 1.0.
Cùng một đầu vào thì ra đúng những số đó.

Rút gọn: bỏ đường xe và người đều không đi được, gộp các nút chỉ nối hai đoạn cùng loại, bỏ điểm uốn lệch dưới ``SIMPLIFY_M``,
làm tròn tọa độ 5 chữ số (khoảng 1 m), và chỉ giữ phần mạng liền nhau lớn nhất (đường rời không tới được từ căn cứ nào).
"""

from __future__ import annotations

import argparse
import hashlib
import itertools
import json
import sys
from collections import Counter, defaultdict
from collections.abc import Iterable
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any

import numpy as np
import shapely
from cuunan.domain.enums import TeamMode
from cuunan.domain.planar import project
from cuunan.geo.road_router import BRIDGE, CLASSES, MAIN, ONEWAY, SPEED_KMH, TUNNEL, UNPAVED

OUT = Path(__file__).resolve().parents[1] / "reference" / "road_graph"
# nam, tây, bắc, đông. Phủ mọi căn cứ đội và mọi tọa độ trong nhãn của S1, S3, cộng lề để đi vòng (README.md của thư mục ra)
REGIONS = {
    "dak-lak": (12.6, 108.6, 13.8, 109.5),
    "mien-trung": (14.6, 107.2, 16.8, 109.1),
}
SIMPLIFY_M = 3.0
FOOT = {"path", "footway", "pedestrian", "cycleway", "steps", "bridleway"}
UNPAVED_SURFACES = {
    "unpaved",
    "dirt",
    "ground",
    "earth",
    "gravel",
    "fine_gravel",
    "pebblestone",
    "sand",
    "mud",
    "grass",
    "compacted",
    "rock",
}
Way = tuple[int, int, list[tuple[int, float, float]]]  # loại, cờ, [(mã nút, vĩ độ, kinh độ)]


def classify(tags: Any) -> tuple[int, int] | None:
    """``(loại, cờ)`` của một đường, hoặc ``None`` khi không giữ."""
    kind = tags.get("highway", "")
    if kind in FOOT:
        kind = "path"
    elif kind == "road":
        kind = "unclassified"
    elif kind != "motorway_link":
        kind = kind.removesuffix("_link")
    if kind not in CLASSES or tags.get("area") == "yes":
        return None
    barred = {tags.get(k) for k in ("access", "motor_vehicle", "vehicle", "motorcar")}
    if "no" in barred:  # xe không vào được; người đi bộ thì vẫn đi
        if tags.get("access") == "no" and tags.get("foot") not in {"yes", "designated"}:
            return None
        kind = "path"
    flag = 0
    oneway = tags.get("oneway")
    if oneway in {"yes", "1", "true", "-1"} or (
        oneway != "no" and (kind.startswith("motorway") or tags.get("junction") in {"roundabout", "circular"})
    ):
        flag |= ONEWAY
    if tags.get("bridge", "no") != "no":
        flag |= BRIDGE
    if tags.get("tunnel", "no") != "no":
        flag |= TUNNEL
    if tags.get("surface") in UNPAVED_SURFACES or (kind == "track" and "surface" not in tags):
        flag |= UNPAVED
    return CLASSES.index(kind), flag


def read_ways(pbf: Path, index: Path) -> dict[str, list[Way]]:
    import osmium

    out: dict[str, list[Way]] = {name: [] for name in REGIONS}
    ways = (
        osmium.FileProcessor(str(pbf), osmium.osm.NODE | osmium.osm.WAY)
        .with_locations(f"sparse_file_array,{index}")  # tọa độ nút nằm trên đĩa, không chiếm bộ nhớ
        .with_filter(osmium.filter.EntityFilter(osmium.osm.WAY))
        .with_filter(osmium.filter.KeyFilter("highway"))
    )
    for way in ways:
        kept = classify(way.tags)
        if kept is None:
            continue
        points = [(n.ref, n.location.lat, n.location.lon) for n in way.nodes if n.location.valid()]
        if way.tags.get("oneway") == "-1":
            points.reverse()
        for name, box in REGIONS.items():
            if len(points) > 1 and any(_in(box, lat, lon) for _, lat, lon in points):
                out[name].append((*kept, points))
    return out


def _in(box: tuple[float, float, float, float], lat: float, lon: float) -> bool:
    return box[0] <= lat <= box[2] and box[1] <= lon <= box[3]


Edge = tuple[int, int, list[int]]  # loại, cờ, chuỗi mã nút


def split(ways: Iterable[Way]) -> tuple[list[Edge], dict[int, tuple[float, float]]]:
    """Cắt đường ở mọi nút dùng chung, để mỗi đoạn chỉ gặp đoạn khác ở hai đầu."""
    ways = list(ways)
    at: dict[int, tuple[float, float]] = {}
    used: Counter[int] = Counter()
    for _, _, points in ways:
        for ref, lat, lon in points:
            at[ref] = (lat, lon)
            used[ref] += 1
        used[points[0][0]] += 1
        used[points[-1][0]] += 1
    edges: list[Edge] = []
    for cls, flag, points in ways:
        run = [points[0][0]]
        for ref, _, _ in points[1:]:
            if ref == run[-1]:
                continue
            run.append(ref)
            if used[ref] > 1:
                edges.append((cls, flag, run))
                run = [ref]
    return edges, at


def merge(edges: list[Edge]) -> list[Edge]:
    """Nối các đoạn cùng loại, cùng cờ gặp nhau ở một nút chỉ có hai đoạn đó."""
    touching: dict[int, list[int]] = defaultdict(list)
    for k, (_, _, run) in enumerate(edges):
        touching[run[0]].append(k)
        touching[run[-1]].append(k)

    def follow(k: int, node: int) -> int | None:
        near = touching[node]
        if len(near) != 2 or near[0] == near[1]:
            return None
        other = near[0] if near[1] == k else near[1]
        (cls, flag, run), (cls2, flag2, run2) = edges[k], edges[other]
        if (cls, flag) != (cls2, flag2):
            return None
        if flag & ONEWAY and (run[-1] == node) != (run2[0] == node):  # hai chiều ngược nhau gặp nhau
            return None
        return other

    done = [False] * len(edges)
    out: list[Edge] = []
    for k, (cls, flag, run) in enumerate(edges):
        if done[k]:
            continue
        done[k] = True
        chain = list(run)
        for forward in (True, False):
            at = k
            while (nxt := follow(at, chain[-1] if forward else chain[0])) is not None and not done[nxt]:
                done[nxt] = True
                more = edges[nxt][2]
                if forward:
                    chain += (more if more[0] == chain[-1] else more[::-1])[1:]
                else:
                    chain = (more if more[-1] == chain[0] else more[::-1])[:-1] + chain
                at = nxt
        out.append((cls, flag, chain))
    return out


def largest_part(edges: list[Edge]) -> list[Edge]:
    parent: dict[int, int] = {}

    def root(x: int) -> int:
        while parent.setdefault(x, x) != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for _, _, run in edges:
        a, b = root(run[0]), root(run[-1])
        if a != b:
            parent[max(a, b)] = min(a, b)
    size = Counter(root(run[0]) for _, _, run in edges)
    keep = max(size, key=lambda r: (size[r], -r))
    return [e for e in edges if root(e[2][0]) == keep]


def car_core(edges: list[Edge]) -> set[int]:
    """Nút của phần mạng xe đi tới được và quay về được từ một ngã tư lớn (thành phần liên thông mạnh)."""
    drivable = SPEED_KMH[TeamMode.DUONG_BO]
    ahead: dict[int, list[int]] = defaultdict(list)
    behind: dict[int, list[int]] = defaultdict(list)
    big: Counter[int] = Counter()
    for cls, flag, run in edges:
        if CLASSES[cls] not in drivable:
            continue
        a, b = run[0], run[-1]
        for x, y in [(a, b)] if flag & ONEWAY else [(a, b), (b, a)]:
            ahead[x].append(y)
            behind[y].append(x)
        if CLASSES[cls] in {"trunk", "primary"} and not flag & ONEWAY:
            big.update((a, b))
    hub = max(big, key=lambda n: (big[n], -n))

    def reach(links: dict[int, list[int]]) -> set[int]:
        seen, stack = {hub}, [hub]
        while stack:
            for n in links[stack.pop()]:
                if n not in seen:
                    seen.add(n)
                    stack.append(n)
        return seen

    core = reach(ahead) & reach(behind)
    if len(core) < 0.8 * len(ahead):
        sys.exit(f"phần mạng xe đi về được chỉ có {len(core)} trong {len(ahead)} nút: xem lại dữ liệu")
    return core


def _morton(lat: float, lon: float) -> int:
    """Thứ tự nút theo ô lưới lồng nhau: nút gần nhau nằm cạnh nhau, hiệu hai dòng nhỏ nên nén tốt."""
    x, y, code = int(lon * 1e4), int(lat * 1e4), 0
    for k in range(22):
        code |= (x >> k & 1) << 2 * k | (y >> k & 1) << 2 * k + 1
    return code


def arrays(edges: list[Edge], at: dict[int, tuple[float, float]], lat0: float) -> dict[str, np.ndarray]:
    core = car_core(edges)
    rows = []
    for cls, flag, run in edges:
        line = shapely.LineString([project(*at[ref], lat0) for ref in run])
        kept = shapely.get_coordinates(shapely.simplify(line, SIMPLIFY_M)).tolist()
        where = {project(*at[ref], lat0): at[ref] for ref in run}
        inner = [tuple(round(c * 1e5) for c in where[tuple(p)]) for p in kept[1:-1]]
        if {run[0], run[-1]} <= core:
            flag |= MAIN
        rows.append((run[0], run[-1], cls, flag, inner))
    refs = sorted({r for row in rows for r in row[:2]}, key=lambda r: (_morton(*at[r]), r))
    number = {ref: k for k, ref in enumerate(refs)}
    rows = [(number[a], number[b], cls, flag, inner) for a, b, cls, flag, inner in rows]
    # Đoạn hai chiều ghi từ nút nhỏ tới nút lớn; đoạn một chiều giữ chiều đi
    rows = [
        (b, a, cls, flag, inner[::-1]) if b < a and not flag & ONEWAY else (a, b, cls, flag, inner)
        for a, b, cls, flag, inner in rows
    ]
    rows.sort()
    node = np.array([[round(c * 1e5) for c in at[ref]] for ref in refs], dtype=np.int32)
    points = np.array([p for row in rows for p in row[4]], dtype=np.int32).reshape(-1, 2)
    return {
        "node": np.diff(node, axis=0, prepend=np.zeros((1, 2), np.int32)),
        "u": np.diff(np.array([r[0] for r in rows], np.int32), prepend=np.int32(0)),
        "v": np.diff(np.array([r[1] for r in rows], np.int32), prepend=np.int32(0)),
        "cls": np.array([r[2] for r in rows], np.uint8),
        "flag": np.array([r[3] for r in rows], np.uint8),
        "npt": np.array([len(r[4]) for r in rows], np.uint16),
        "pts": np.diff(points, axis=0, prepend=np.zeros((1, 2), np.int32)),
    }


def km_by_class(edges: Iterable[Edge], at: dict[int, tuple[float, float]], lat0: float) -> dict[str, int]:
    total: Counter[str] = Counter()
    for cls, _, run in edges:
        flat = [project(*at[ref], lat0) for ref in run]
        total[CLASSES[cls]] += sum(
            float(np.hypot(b[0] - a[0], b[1] - a[1])) for a, b in itertools.pairwise(flat)
        )
    return {c: round(total[c] / 1000) for c in CLASSES if c in total}


def build(name: str, ways: list[Way]) -> tuple[dict[str, np.ndarray], dict[str, Any]]:
    box = REGIONS[name]
    lat0 = (box[0] + box[2]) / 2
    pieces, at = split(ways)
    merged = merge(pieces)
    edges = largest_part(merged)
    data = arrays(edges, at, lat0)
    before, after = km_by_class(merged, at, lat0), km_by_class(edges, at, lat0)
    return data, {
        "bbox": list(box),
        "classes": list(CLASSES),
        "simplify_m": SIMPLIFY_M,
        "ways": len(ways),
        "nodes": len(data["node"]),
        "edges": len(data["u"]),
        "km": after,
        "km_dropped_islands": sum(before.values()) - sum(after.values()),
    }


def _md5(path: Path) -> str:
    with path.open("rb") as fh:
        return hashlib.file_digest(fh, "md5").hexdigest()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("osm", type=Path)
    parser.add_argument("--date", required=True, help="ngày của bản trích OpenStreetMap")
    parser.add_argument("--index", type=Path, help="tệp tạm giữ tọa độ nút, khoảng 1 GB; xóa sau khi chạy")
    parser.add_argument("--out", type=Path, default=OUT)
    args = parser.parse_args()

    index = args.index or args.osm.with_suffix(".nodes.tmp")
    # Đọc trong tiến trình con: osmium giữ tệp tạm tới khi tiến trình thoát, và Windows không cho xóa tệp đang giữ
    try:
        with ProcessPoolExecutor(1) as pool:
            found = pool.submit(read_ways, args.osm, index).result()
    finally:
        index.unlink(missing_ok=True)
    source = {
        "osm_date": args.date,
        "osm_file": f"Geofabrik vietnam-latest, md5 {_md5(args.osm)}",
        "license": "ODbL-1.0",
        "attribution": "© OpenStreetMap contributors",
        "generated_by": "data/tools/build_road_graph.py",
    }
    args.out.mkdir(parents=True, exist_ok=True)
    for name, ways in found.items():
        data, stats = build(name, ways)
        meta = {"version": f"{name}-osm-{args.date}", **source, **stats}
        path = args.out / f"{name}.npz"
        np.savez_compressed(path, meta=np.array(json.dumps(meta, ensure_ascii=False)), **data)
        print(f"{path.name}: {path.stat().st_size / 1e6:.2f} MB", json.dumps(stats, ensure_ascii=False))


if __name__ == "__main__":
    main()
