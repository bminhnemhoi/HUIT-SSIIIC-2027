"""Sinh mạng đường, vùng chặn và kịch bản đường ngập tổng hợp cho phép so sánh cách điều động (F23 T036).

Thiết kế và lý do ở ``specs/023-flood-aware-routing/research.md`` mục R13. Không đọc dữ liệu thật nào, không lấy từ lớp
vùng ngập của S1. Mạng đường là lưới xê dịch ngẫu nhiên, không phải đường thật dù tọa độ nằm trong tỉnh.

    cd backend && uv run python ../data/tools/build_routing_scenarios.py

Bộ thứ hai (``ARRIVAL``, F14, ``specs/014-dispatch-proposal/research.md`` quyết định 6) là 60 kịch bản rút ngẫu nhiên khác trên
cùng mạng đường và cùng thư viện vùng chặn, để đo bộ giải mới một lần. Không đọc tệp này khi sửa bộ giải.

Cùng hạt giống thì ra đúng từng byte. Chỉ dùng ``Random.random()``, hàm mà Python giữ nguyên dãy số giữa các phiên bản.
"""

from __future__ import annotations

import json
import math
import random
from datetime import UTC, datetime
from pathlib import Path

from cuunan.domain.planar import project, unproject
from cuunan.geo.closures import containing, layer_from_flood_geojson

ROOT = Path(__file__).resolve().parents[2]
NETWORK = ROOT / "eval" / "routing" / "mang-duong-tong-hop.json"
SCENARIOS = ROOT / "eval" / "routing" / "kich-ban-duong-ngap.yaml"
ARRIVAL = ROOT / "eval" / "routing" / "kich-ban-gio-toi.yaml"
CLOSURES = ROOT / "data" / "reference" / "closures" / "vung-chan-tong-hop.geojson"
SEED = 20261224
N_RANDOM = 40
ARRIVAL_SEED = 2026122402
N_ARRIVAL = 60
SIDE = 8  # lưới 8 x 8 nút
LAT0, LON0, D_LAT, D_LON = 12.87, 109.08, 0.0225, 0.023  # khoảng 2,5 km mỗi ô
JITTER = 0.005
RIVER_ROW = 3  # sông chảy ngang giữa hàng 3 và hàng 4
BRIDGES = (1, 4, 6)
DROP = 0.15
P_CLOSURE = 0.4
NOW = datetime(2026, 12, 24, tzinfo=UTC)

rng = random.Random(SEED)
Point = tuple[float, float]  # (vĩ độ, kinh độ)


def between(a: float, b: float) -> float:
    return a + (b - a) * rng.random()


def whole(a: int, b: int) -> int:
    """Số nguyên từ ``a`` tới ``b``, kể cả hai đầu."""
    return a + int(rng.random() * (b - a + 1))


def shift(p: Point, east_m: float, north_m: float) -> Point:
    x, y = project(*p, p[0])
    lat, lon = unproject(x + east_m, y + north_m, p[0])
    return round(lat, 5), round(lon, 5)


def blob(center: Point, radius_m: float, corners: int, *, rough: bool = True) -> list[list[float]]:
    """Vòng khép kín ``[kinh độ, vĩ độ]`` quanh ``center``."""
    ring = []
    for k in range(corners):
        r = radius_m * (between(0.8, 1.15) if rough else 1.0)
        a = 2 * math.pi * k / corners
        lat, lon = shift(center, r * math.cos(a), r * math.sin(a))
        ring.append([lon, lat])
    return [*ring, ring[0]]


# ------------------------------------------------------------------ mạng đường


def build_network() -> tuple[dict[str, Point], list[tuple[str, str]]]:
    nodes = {
        f"n{r}{c}": (
            round(LAT0 + r * D_LAT + between(-JITTER, JITTER), 5),
            round(LON0 + c * D_LON + between(-JITTER, JITTER), 5),
        )
        for r in range(SIDE)
        for c in range(SIDE)
    }
    bridges = [(f"n{RIVER_ROW}{c}", f"n{RIVER_ROW + 1}{c}") for c in BRIDGES]
    roads = [(f"n{r}{c}", f"n{r}{c + 1}") for r in range(SIDE) for c in range(SIDE - 1)]
    roads += [(f"n{r}{c}", f"n{r + 1}{c}") for r in range(SIDE - 1) if r != RIVER_ROW for c in range(SIDE)]
    to_drop = round(DROP * len(roads))
    for edge in sorted(roads, key=lambda e: (rng.random(), e)):
        if not to_drop:
            break
        rest = [e for e in roads if e != edge]
        if connected(nodes, bridges + rest):
            roads, to_drop = rest, to_drop - 1
    return nodes, bridges + roads


def connected(nodes: dict[str, Point], edges: list[tuple[str, str]]) -> bool:
    links: dict[str, set[str]] = {n: set() for n in nodes}
    for a, b in edges:
        links[a].add(b)
        links[b].add(a)
    first = next(iter(nodes))
    seen, stack = {first}, [first]
    while stack:
        for n in links[stack.pop()] - seen:
            seen.add(n)
            stack.append(n)
    return len(seen) == len(nodes)


# ------------------------------------------------------------------ vùng chặn


def middle(a: Point, b: Point) -> Point:
    return (a[0] + b[0]) / 2, (a[1] + b[1]) / 2


def build_closures(nodes: dict[str, Point], edges: list[tuple[str, str]]) -> list[dict]:
    river = LAT0 + (RIVER_ROW + 0.5) * D_LAT
    out = []

    def add(zone: str, name: str, ring: list[list[float]], group: str) -> None:
        out.append(
            {
                "type": "Feature",
                "properties": {
                    "zone_id": zone,
                    "ten": name,
                    "nhom": group,
                    "source": "synthetic",
                    "depth_class": None,
                },
                "geometry": {"type": "Polygon", "coordinates": [ring]},
            }
        )

    for zone, name, west, east in (
        ("SONG-1", "Sông tràn bờ, khúc tây (phủ cầu 1)", 109.070, 109.135),
        ("SONG-2", "Sông tràn bờ, khúc giữa (phủ cầu 2)", 109.145, 109.202),
        ("SONG-3", "Sông tràn bờ, khúc đông (phủ cầu 3)", 109.204, 109.255),
    ):
        lo, hi = round(river - 0.004, 5), round(river + 0.004, 5)
        ring = [[west, lo], [east, lo], [east, hi], [west, hi], [west, lo]]
        add(zone, name, ring, "thu-vien")
    far = SIDE - 1
    for k in range(1, 6):
        center = (between(LAT0, LAT0 + far * D_LAT), between(LON0, LON0 + far * D_LON))
        add(f"DONG-{k}", f"Cánh đồng ngập số {k}", blob(center, between(1100, 1900), 8), "thu-vien")
    roads = [e for e in edges if not (e[0][1] == str(RIVER_ROW) and e[1][1] == str(RIVER_ROW + 1))]
    for k in range(1, 7):
        a, b = roads[whole(0, len(roads) - 1)]
        add(f"DUT-{k}", f"Đoạn đường đứt số {k}", blob(middle(nodes[a], nodes[b]), 200, 6), "thu-vien")
    # Vùng riêng của nhóm dựng tay.
    empty_cell = middle(nodes["n60"], nodes["n71"])
    add("TAY-XA", "Ruộng ngập không chạm đường nào", blob(empty_cell, 500, 8, rough=False), "dung-tay")
    leaf = middle(nodes["n46"], nodes["n47"])
    add("TAY-CO-LAP", "Ngập cắt đường duy nhất vào thôn", blob(leaf, 800, 8, rough=False), "dung-tay")
    add("TAY-THON", "Thôn ngập", blob(nodes["n57"], 700, 8, rough=False), "dung-tay")
    add("TAY-CAN-CU", "Căn cứ đội xe bị ngập", blob(nodes["n33"], 400, 8, rough=False), "dung-tay")
    return out


# ------------------------------------------------------------------ kịch bản


def team(tid: str, mode: str, capacity: int, at: Point, skills: list[str] | None = None) -> dict:
    default = ["cuu_nan_duong_thuy"] if mode == "ca_no" else []
    return {
        "ma": tid,
        "phuong_tien": mode,
        "suc_cho": capacity,
        "ky_nang": default if skills is None else skills,
        "lat": at[0],
        "lon": at[1],
    }


def incident(iid: str, level: str, urgency: int, people: int, hazards: list[str], at: Point) -> dict:
    return {
        "ma": iid,
        "muc": level,
        "u": urgency,
        "so_nguoi": people,
        "nguy_hiem": hazards,
        "lat": at[0],
        "lon": at[1],
    }


STUCK = ["mac_ket"]
WATER = ["nuoc_dang", "mac_ket"]
SLIDE = ["sat_lo"]


def hand_made(n: dict[str, Point]) -> list[dict]:
    """Nhóm dựng tay: mỗi kịch bản một tình huống có tên. Vị trí là nút đường cộng độ lệch nhỏ (mét)."""

    def car(k: int, node: str, skills: list[str] | None = None) -> dict:
        return team(f"xe-{k}", "duong_bo", 8, n[node], skills)

    def boat(k: int, node: str) -> dict:
        return team(f"ca-no-{k}", "ca_no", 8, n[node])

    def need(k: int, level: str, urgency: int, node: str, hazards: list[str], east=120, north=-90, people=3):
        return incident(f"sv-{k}", level, urgency, people, hazards, shift(n[node], east, north))

    def scene(code: str, title: str, zones: list[str], teams: list[dict], needs: list[dict]) -> dict:
        return {
            "ma": code,
            "nhom": "dung-tay",
            "ten": title,
            "vung_chan": zones,
            "doi": teams,
            "su_vu": needs,
        }

    return [
        scene(
            "T01",
            "Có vùng ngập nhưng chưa cắt đường nào",
            ["TAY-XA"],
            [car(1, "n41"), car(2, "n54"), boat(1, "n46")],
            [
                need(1, "P1", 85, "n52", STUCK),
                need(2, "P2", 55, "n64", STUCK),
                need(3, "P2", 50, "n60", STUCK),
            ],
        ),
        scene(
            "T02",
            "Cầu gần nhất ngập, mọi xe phải vòng cầu khác",
            ["SONG-2"],
            [car(1, "n44"), car(2, "n56")],
            [need(1, "P1", 85, "n34", STUCK), need(2, "P2", 55, "n54", STUCK)],
        ),
        scene(
            "T03",
            "Đội gần nhất ở bên kia cầu ngập, đội xa hơn ở cùng bờ",
            ["SONG-2"],
            [car(1, "n44"), car(2, "n13")],
            [need(1, "P1", 85, "n34", STUCK)],
        ),
        scene(
            "T04",
            "Thôn bị cô lập, không có ca nô: P1 không đội nào tới được",
            ["TAY-CO-LAP"],
            [car(1, "n46"), car(2, "n55")],
            [need(1, "P1", 90, "n47", STUCK), need(2, "P2", 55, "n45", STUCK)],
        ),
        scene(
            "T05",
            "Thôn bị cô lập, có một ca nô ở xa",
            ["TAY-CO-LAP"],
            [car(1, "n46"), car(2, "n55"), boat(1, "n71")],
            [need(1, "P1", 90, "n47", STUCK), need(2, "P2", 55, "n45", STUCK)],
        ),
        scene(
            "T06",
            "Sự vụ trong vùng ngập, chỉ có xe",
            ["TAY-THON"],
            [car(1, "n55"), car(2, "n67")],
            [need(1, "P1", 88, "n57", STUCK), need(2, "P2", 55, "n65", STUCK)],
        ),
        scene(
            "T07",
            "Sự vụ trong vùng ngập, xe ở gần và ca nô ở xa",
            ["TAY-THON"],
            [car(1, "n66"), boat(1, "n63")],
            [need(1, "P1", 88, "n57", STUCK), need(2, "P2", 55, "n65", STUCK)],
        ),
        scene(
            "T08",
            "Căn cứ của đội xe gần nhất bị ngập",
            ["TAY-CAN-CU"],
            [car(1, "n33"), car(2, "n36")],
            [need(1, "P1", 85, "n32", STUCK)],
        ),
        scene(
            "T09",
            "Ngập cả ba cầu, chỉ có ca nô",
            ["SONG-1", "SONG-2", "SONG-3"],
            [boat(1, "n42"), boat(2, "n35")],
            [
                need(1, "P1", 92, "n32", WATER, people=2),
                need(2, "P1", 78, "n45", WATER, people=2),
                need(3, "P2", 60, "n33", STUCK, people=2),
                need(4, "P2", 45, "n25", STUCK, people=2),
            ],
        ),
        scene(
            "T10",
            "Nhiều sự vụ, ít đội",
            ["SONG-2", "DUT-1", "DUT-2"],
            [car(1, "n43"), car(2, "n14"), boat(1, "n35")],
            [
                need(1, "P1", 95, "n54", STUCK),
                need(2, "P1", 86, "n24", STUCK),
                need(3, "P1", 74, "n36", WATER),
                need(4, "P2", 66, "n53", STUCK),
                need(5, "P2", 61, "n15", STUCK),
                need(6, "P2", 57, "n34", STUCK),
                need(7, "P2", 48, "n42", STUCK),
                need(8, "P2", 41, "n26", STUCK),
            ],
        ),
        scene(
            "T11",
            "Hai sự vụ cùng gần một đội",
            ["TAY-XA"],
            [car(1, "n53"), car(2, "n71")],
            [need(1, "P1", 90, "n63", STUCK), need(2, "P1", 80, "n43", STUCK)],
        ),
        scene(
            "T12",
            "Đường đứt rải rác nhiều nơi",
            [f"DUT-{k}" for k in range(1, 7)],
            [car(1, "n12"), car(2, "n25"), car(3, "n62"), boat(1, "n44")],
            [
                need(1, "P1", 88, "n22", STUCK),
                need(2, "P1", 77, "n64", STUCK),
                need(3, "P2", 64, "n15", STUCK),
                need(4, "P2", 58, "n31", STUCK),
                need(5, "P2", 52, "n52", STUCK),
                need(6, "P2", 44, "n36", STUCK),
            ],
        ),
        scene(
            "T13",
            "Sạt lở cần đội có kỹ năng, hai cầu ngập",
            ["SONG-2", "SONG-3"],
            [car(1, "n44"), car(2, "n12", ["xu_ly_sat_lo"]), car(3, "n71", ["xu_ly_sat_lo"])],
            [need(1, "P1", 85, "n43", SLIDE), need(2, "P2", 55, "n54", STUCK)],
        ),
    ]


def random_scene(
    k: int, nodes: dict[str, Point], edges: list[tuple[str, str]], zones: list[dict], letter: str = "R"
) -> dict:
    library = [z for z in zones if z["properties"]["nhom"] == "thu-vien"]
    chosen = [z for z in library if rng.random() < P_CLOSURE] or [library[whole(0, len(library) - 1)]]
    layer = layer_from_flood_geojson(
        {"type": "FeatureCollection", "features": chosen}, "sinh-kich-ban", created_at=NOW
    )
    names = list(nodes)
    dry = [n for n in names if containing(layer, *nodes[n]) is None]
    n_cars, n_boats = whole(3, 5), whole(1, 3)
    teams = [
        team(f"xe-{i}", "duong_bo", whole(8, 12), nodes[dry[whole(0, len(dry) - 1)]])
        for i in range(1, n_cars + 1)
    ]
    teams += [
        team(f"ca-no-{i}", "ca_no", whole(6, 10), nodes[names[whole(0, len(names) - 1)]])
        for i in range(1, n_boats + 1)
    ]
    needs = []
    for i in range(1, whole(4, min(10, n_cars + 3 * n_boats)) + 1):
        a, b = (nodes[x] for x in edges[whole(0, len(edges) - 1)])
        t, off = between(0.1, 0.9), between(-300, 300)
        (x1, y1), (x2, y2) = project(*a, a[0]), project(*b, a[0])
        length = math.dist((x1, y1), (x2, y2))
        on_road = (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
        at = shift(on_road, -off * (y2 - y1) / length, off * (x2 - x1) / length)
        critical = rng.random() < 0.4
        flooded = containing(layer, *at) is not None
        needs_boat = rng.random() < 0.7
        needs.append(
            incident(
                f"sv-{i}",
                "P1" if critical else "P2",
                whole(70, 100) if critical else whole(40, 69),
                whole(1, 6),
                WATER if flooded and needs_boat else STUCK,
                at,
            )
        )
    return {
        "ma": f"{letter}{k:02d}",
        "nhom": "rut-ngau-nhien",
        "ten": f"Rút ngẫu nhiên số {k}",
        "vung_chan": [z["properties"]["zone_id"] for z in chosen],
        "doi": teams,
        "su_vu": needs,
    }


HEADER = """\
# Kịch bản đường ngập TỔNG HỢP để so sánh cách điều động (F23 T036). Tệp sinh tự động, không sửa tay:
# data/tools/build_routing_scenarios.py. Thiết kế: specs/023-flood-aware-routing/research.md mục R13.
# Không có người thật, đội thật hay đường thật. Tọa độ là (vĩ độ, kinh độ) trên mạng đường giả.
"""

ARRIVAL_HEADER = """\
# Bộ kịch bản đường ngập TỔNG HỢP thứ hai, để đo bộ giải theo giờ tới nơi MỘT LẦN (F14, research.md quyết định 6).
# KHÔNG đọc và không chỉnh bộ giải theo tệp này. Tệp sinh tự động, không sửa tay: data/tools/build_routing_scenarios.py.
# Không có người thật, đội thật hay đường thật. Tọa độ là (vĩ độ, kinh độ) trên mạng đường giả.
"""


def flow(value: object) -> str:
    return json.dumps(value, ensure_ascii=False)


def rows(items: list, indent: str) -> str:
    """Mỗi phần tử một dòng, để tệp ngắn và dễ so khác biệt."""
    return ",\n".join(indent + flow(x) for x in items)


def as_yaml(head: dict, scenes: list[dict]) -> str:
    """YAML với mỗi đội, mỗi sự vụ một dòng (cú pháp JSON là YAML hợp lệ)."""
    lines = [f"{k}: {flow(v)}" for k, v in head.items()] + ["kich_ban:"]
    for s in scenes:
        lines += [f"  - ma: {s['ma']}", f"    nhom: {s['nhom']}", f"    ten: {flow(s['ten'])}"]
        lines.append(f"    vung_chan: {flow(s['vung_chan'])}")
        for key in ("doi", "su_vu"):
            lines += [f"    {key}:", *(f"      - {flow(row)}" for row in s[key])]
    return "\n".join(lines) + "\n"


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


def main() -> None:
    nodes, edges = build_network()
    zones = build_closures(nodes, edges)
    scenes = hand_made(nodes) + [random_scene(k, nodes, edges, zones) for k in range(1, N_RANDOM + 1)]
    write(
        NETWORK,
        '{\n "phien_ban": "luoi-8x8-1",\n "du_lieu": "tổng hợp, không phải đường thật",\n'
        f' "cach_sinh": "data/tools/build_routing_scenarios.py, hạt giống {SEED}",\n "nut": {{\n'
        + ",\n".join(f'  "{name}": {flow(list(at))}' for name, at in nodes.items())
        + '\n },\n "doan": [\n'
        + rows([list(e) for e in edges], "  ")
        + "\n ]\n}\n",
    )
    write(
        CLOSURES,
        '{\n "type": "FeatureCollection",\n "name": "vung-chan-tong-hop-1",\n "synthetic": true,\n "features": [\n'
        + rows(zones, "  ")
        + "\n ]\n}\n",
    )
    head = {
        "phien_ban": "duong-ngap-1",
        "hat_giong": SEED,
        "mang_duong": "mang-duong-tong-hop.json",
        "vung_chan": "../../data/reference/closures/vung-chan-tong-hop.geojson",
    }
    write(SCENARIOS, HEADER + as_yaml(head, scenes))
    rng.seed(ARRIVAL_SEED)
    fresh = [random_scene(k, nodes, edges, zones, "G") for k in range(1, N_ARRIVAL + 1)]
    head |= {"phien_ban": "duong-ngap-2", "hat_giong": ARRIVAL_SEED}
    write(ARRIVAL, ARRIVAL_HEADER + as_yaml(head, fresh))
    print(
        f"{len(nodes)} nút, {len(edges)} đoạn, {len(zones)} vùng chặn, {len(scenes)} + {len(fresh)} kịch bản"
    )


if __name__ == "__main__":
    main()
