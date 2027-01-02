"""Sinh sổ hộ TỔNG HỢP cho kịch bản S1 (F12 T045): ``data/scenarios/S1-dong-dak-lak-2025-11/households.json``.

Chạy từ gốc repo (chỉ thư viện chuẩn, tất định theo hạt giống cố định):

    python data/tools/gen_households.py

Mọi thứ ở đây là dữ liệu GIẢ. Không họ tên, không số điện thoại thật: hộ nào có khóa liên lạc thì khóa là băm của một
số giả dạng 0900000xxx (số giả không được ghi ra tệp). Hộ đặt quanh 10 đa giác ngập minh họa của
``data/reference/flood_zones.geojson`` (phần lớn trong vùng, một phần ngoài), kèm vài hộ dựng sẵn ở xã Hòa Thịnh để kịch
bản demo có ví dụ: cụ bà nằm liệt nhà một tầng, ông cụ sống một mình, nhà có trẻ sơ sinh, hộ im lặng lâu nhất.

Script cũng sinh ``building_cells.json``: lớp số nhà TỔNG HỢP theo ô lưới vuông 200 m (F38 T001, research R-05) cho tầng
"vùng im lặng". Mỗi vùng ngập có vài cụm dân cư dựng theo hạt giống; mật độ giảm dần ra ruộng; ô có hộ trong sổ không ít
nhà hơn số hộ đó, và ô không có đất thì bỏ. Lưới phải trùng ``backend/src/cuunan/geo/grid.py`` (kiểm thử đối chiếu). Số nhà là ``[Mục tiêu]`` cho dữ
liệu mẫu, không phải số đo; nhãn nguồn ``tong_hop``.

``initial_status`` là trạng thái ban đầu tại mốc gốc của kịch bản. Một số hộ "ở lại, an toàn" báo lúc 0,5 đến 5 giờ trước
mốc gốc, nên hạn 6 giờ của họ rơi vào những giờ đầu của buổi phát lại và hộ chuyển sang "mất liên lạc" (AC-F12-19).
Tỉ lệ cờ theo F38 research R-07, đều là ``[Mục tiêu]`` cho dữ liệu mẫu, không phải số đo.

Vùng ngập minh họa của phường Hòa Hiệp lấn ra khỏi bờ, nên điểm sinh ngẫu nhiên có thể rơi xuống biển. Điểm nằm ngoài mọi
xã của ``data/reference/communes.geojson`` được dời tới chỗ gần nhất trên đất của đúng xã (``onto_land``); mọi trường khác
của hộ giữ nguyên, kể cả việc hộ ở trong hay ngoài vùng ngập.
"""

from __future__ import annotations

import hashlib
import json
import math
import random
from datetime import datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCENARIO = ROOT / "data" / "scenarios" / "S1-dong-dak-lak-2025-11"
FLOOD = ROOT / "data" / "reference" / "flood_zones.geojson"
COMMUNES = ROOT / "data" / "reference" / "communes.geojson"
SEED = 20251119
HOUSEHOLDS_IN_ZONE = {"S1-FZ-01": 20}  # xã Hòa Thịnh có nhiều hộ nhất vì là xã của tin mẫu; vùng khác: 8 hộ
DEFAULT_IN_ZONE = 8
OUTSIDE_PER_ZONE = 4
SAFE_STAY_HOURS = 6
# Lưới vuông 200 m: trùng backend/src/cuunan/geo/grid.py
CELL_M = 200.0
DLAT = CELL_M / 111_320.0
DLON = CELL_M / (111_320.0 * math.cos(math.radians(16.0)))
CELL_MARGIN = 2  # số vòng ô quanh hộp bao của vùng ngập: lớp ngập đổi thì vẫn có số nhà ở rìa
VILLAGES_PER_ZONE = (3, 5)
VILLAGE_PEAK = (35, 60)  # số nhà ở ô trung tâm cụm dân cư
VILLAGE_RADIUS_M = (350.0, 650.0)
LAND_STEP = 0.001  # độ, khoảng 110 m: bước dò điểm trên đất cho hộ rơi xuống biển
SHORE_MARGIN = 0.0015  # độ, khoảng 160 m: điểm được chọn cách bờ và cách ranh xã ít nhất ngần này

Polygon = list[list[list[float]]]  # vành ngoài rồi các lỗ, tọa độ [kinh độ, vĩ độ]


def point_in_ring(lon: float, lat: float, ring: list[list[float]]) -> bool:
    inside = False
    j = len(ring) - 1
    for i in range(len(ring)):
        xi, yi = ring[i][0], ring[i][1]
        xj, yj = ring[j][0], ring[j][1]
        if (yi > lat) != (yj > lat) and lon < (xj - xi) * (lat - yi) / (yj - yi) + xi:
            inside = not inside
        j = i
    return inside


def in_any_zone(lon: float, lat: float, rings: list[list[list[float]]]) -> bool:
    return any(point_in_ring(lon, lat, r) for r in rings)


def load_communes() -> dict[str, list[Polygon]]:
    """Mã xã → các đa giác của xã."""
    out: dict[str, list[Polygon]] = {}
    for f in json.loads(COMMUNES.read_text(encoding="utf-8"))["features"]:
        geom = f["geometry"]
        polygons = geom["coordinates"] if geom["type"] == "MultiPolygon" else [geom["coordinates"]]
        out[f["properties"]["commune_code"]] = polygons
    return out


def on_land(lon: float, lat: float, polygons: list[Polygon]) -> bool:
    return any(
        point_in_ring(lon, lat, p[0]) and not any(point_in_ring(lon, lat, hole) for hole in p[1:])
        for p in polygons
    )


def onto_land(
    lon: float,
    lat: float,
    commune: list[Polygon],
    rings: list[list[list[float]]],
    taken: set[tuple[float, float]],
) -> tuple[float, float]:
    """Điểm gần nhất trên đất của xã, cùng phía với điểm cũ so với vùng ngập và chưa hộ nào dùng. Không gieo ngẫu nhiên."""
    in_flood = in_any_zone(lon, lat, rings)
    ring_points = [p for polygon in commune for p in polygon[0]]
    lon0, lat0 = min(p[0] for p in ring_points), min(p[1] for p in ring_points)
    n_lon = math.ceil((max(p[0] for p in ring_points) - lon0) / LAND_STEP)
    n_lat = math.ceil((max(p[1] for p in ring_points) - lat0) / LAND_STEP)
    lattice = [
        (round(lon0 + i * LAND_STEP, 5), round(lat0 + j * LAND_STEP, 5))
        for i in range(n_lon + 1)
        for j in range(n_lat + 1)
    ]
    shrink = math.cos(math.radians(lat))
    lattice.sort(key=lambda p: (((p[0] - lon) * shrink) ** 2 + (p[1] - lat) ** 2, p))
    m = SHORE_MARGIN
    for x, y in lattice:
        if (x, y) in taken or in_any_zone(x, y, rings) != in_flood:
            continue
        if all(on_land(x + dx, y + dy, commune) for dx, dy in ((0, 0), (m, 0), (-m, 0), (0, m), (0, -m))):
            return x, y
    raise ValueError(f"xã không có chỗ trên đất cho điểm {lat}, {lon}")


def contact_key(n: int) -> str:
    """Khóa liên lạc đã băm của số giả 0900000xxx; số giả không ghi ra tệp."""
    return "ref-" + hashlib.sha256(f"0900000{n % 1000:03d}".encode()).hexdigest()[:16]


def main() -> None:
    rng = random.Random(SEED)
    scenario = json.loads((SCENARIO / "scenario.json").read_text(encoding="utf-8"))
    base = datetime.fromisoformat(scenario["base_time"])
    ward_code = {c["admin_new"]: c["ward_code"] for c in scenario["communes"]}
    zones = json.loads(FLOOD.read_text(encoding="utf-8"))["features"]
    rings = [z["geometry"]["coordinates"][0] for z in zones]
    communes = load_communes()
    land = [p for polygons in communes.values() for p in polygons]

    households: list[dict] = []
    statuses: list[dict] = []

    def add(zone: dict, lon: float, lat: float, in_flood: bool, **fixed: object) -> dict:
        n = len(households) + 1
        centre_lon = sum(p[0] for p in zone["geometry"]["coordinates"][0]) / len(
            zone["geometry"]["coordinates"][0]
        )
        centre_lat = sum(p[1] for p in zone["geometry"]["coordinates"][0]) / len(
            zone["geometry"]["coordinates"][0]
        )
        thon = f"Thôn {1 + (lon > centre_lon) + 2 * (lat > centre_lat)}"  # 4 thôn theo góc phần tư quanh tâm vùng
        alone = rng.random() < 0.08
        bedridden = rng.random() < 0.05
        newborn = rng.random() < 0.04
        vulnerable: list[str] = []
        if alone:
            vulnerable.append("nguoi_gia")
        if bedridden:
            vulnerable.append(rng.choice(["nam_liet", "khuyet_tat"]))
        if newborn:
            vulnerable.append("tre_so_sinh")
        has_contact = rng.random() < 0.6
        never_reached = rng.random() < 0.15
        last_contact = None if never_reached else base - timedelta(minutes=rng.randint(10, 14 * 60))
        hh = {
            "household_id": f"S1-HH-{n:04d}",
            "commune_code": ward_code[zone["properties"]["new_unit"]],
            "thon": thon,
            "lat": round(lat, 5),
            "lon": round(lon, 5),
            "location_resolution": "nha" if rng.random() < 0.7 else "thon",
            "members": 1 if alone else rng.randint(2, 7),
            "vulnerable": vulnerable,
            "cannot_self_move": bedridden or newborn,
            "lives_alone": alone,
            "single_storey": rng.random() < 0.45,
            "contact_ref": contact_key(n) if has_contact else None,
            "list_source": "tong_hop",
            "last_contact_at": last_contact.isoformat() if last_contact else None,
        }
        hh.update(fixed)
        households.append(hh)
        return hh

    def random_point_in(zone: dict) -> tuple[float, float]:
        ring = zone["geometry"]["coordinates"][0]
        lons, lats = [p[0] for p in ring], [p[1] for p in ring]
        while True:
            lon, lat = rng.uniform(min(lons), max(lons)), rng.uniform(min(lats), max(lats))
            if point_in_ring(lon, lat, ring):
                return lon, lat

    def random_point_near_outside(zone: dict) -> tuple[float, float]:
        ring = zone["geometry"]["coordinates"][0]
        c_lon = sum(p[0] for p in ring) / len(ring)
        c_lat = sum(p[1] for p in ring) / len(ring)
        while True:
            lon, lat = c_lon + rng.uniform(-0.05, 0.05), c_lat + rng.uniform(-0.05, 0.05)
            if not in_any_zone(lon, lat, rings):
                return lon, lat

    # Bốn hộ dựng sẵn ở vùng ngập Hòa Thịnh, chưa rõ tình trạng (không có trạng thái ban đầu): ví dụ của #13 mục 6.1.
    first = zones[0]
    demo = [
        {  # cụ bà nằm liệt, nhà một tầng, gọi lại được
            "members": 2, "vulnerable": ["nguoi_gia", "nam_liet"], "cannot_self_move": True, "lives_alone": False,
            "single_storey": True, "contact_ref": contact_key(901), "location_resolution": "nha",
            "last_contact_at": (base - timedelta(hours=2)).isoformat(),
        },
        {  # ông cụ sống một mình
            "members": 1, "vulnerable": ["nguoi_gia"], "cannot_self_move": False, "lives_alone": True,
            "single_storey": True, "contact_ref": None, "location_resolution": "nha",
            "last_contact_at": (base - timedelta(hours=1)).isoformat(),
        },
        {  # nhà có trẻ sơ sinh
            "members": 4, "vulnerable": ["tre_so_sinh"], "cannot_self_move": True, "lives_alone": False,
            "single_storey": False, "contact_ref": contact_key(903), "location_resolution": "nha",
            "last_contact_at": (base - timedelta(hours=3)).isoformat(),
        },
        {  # không cờ nào nhưng im lặng lâu nhất: chưa từng liên lạc được
            "members": 3, "vulnerable": [], "cannot_self_move": False, "lives_alone": False,
            "single_storey": False, "contact_ref": None, "location_resolution": "thon", "last_contact_at": None,
        },
    ]  # fmt: skip
    for fixed in demo:
        lon, lat = random_point_in(first)
        add(first, lon, lat, True, **fixed)

    for zone in zones:
        total = HOUSEHOLDS_IN_ZONE.get(zone["properties"]["zone_id"], DEFAULT_IN_ZONE)
        inside = len(
            [h for h in households if h["commune_code"] == ward_code[zone["properties"]["new_unit"]]]
        )
        for _ in range(total - inside):
            lon, lat = random_point_in(zone)
            add(zone, lon, lat, True)
        for _ in range(OUTSIDE_PER_ZONE):
            lon, lat = random_point_near_outside(zone)
            add(zone, lon, lat, False)

    # Dời sau khi mọi hộ đã sinh xong nên chuỗi số ngẫu nhiên, và cả các hộ khác, không đổi.
    taken: set[tuple[float, float]] = set()
    for hh in households:
        if not on_land(hh["lon"], hh["lat"], land):
            hh["lon"], hh["lat"] = onto_land(hh["lon"], hh["lat"], communes[hh["commune_code"]], rings, taken)
            taken.add((hh["lon"], hh["lat"]))

    # Trạng thái ban đầu tại mốc gốc: bốn hộ dựng sẵn giữ "chưa rõ"; hộ khác chia theo tỉ lệ.
    for i, hh in enumerate(households):
        if i < len(demo):
            continue
        roll = rng.random()
        if roll < 0.30:
            at = base - timedelta(minutes=rng.randint(60, 300))
            statuses.append({"household_id": hh["household_id"], "state": "da_so_tan", "source": "diem_so_tan",
                             "actor_id": "to-truong-tong-hop", "at": at.isoformat()})  # fmt: skip
        elif roll < 0.50:
            at = base - timedelta(minutes=rng.randint(30, 300))
            statuses.append({"household_id": hh["household_id"], "state": "o_lai_an_toan", "source": "dan_tra_loi",
                             "actor_id": "nguoi-dan-tong-hop", "at": at.isoformat(),
                             "expires_at": (at + timedelta(hours=SAFE_STAY_HOURS)).isoformat()})  # fmt: skip
        elif roll < 0.55:
            statuses.append({"household_id": hh["household_id"], "state": "mat_lien_lac", "source": "het_han",
                             "actor_id": "he-thong", "at": (base - timedelta(minutes=rng.randint(10, 120))).isoformat()})  # fmt: skip

    header = {
        "scenario_id": scenario["scenario_id"],
        "synthetic": True,
        "generated_by": "data/tools/gen_households.py",
        "seed": SEED,
        "note": "Sổ hộ TỔNG HỢP cho demo. Không họ tên, không số điện thoại; khóa liên lạc là băm của số giả. "
        "Tỉ lệ cờ và trạng thái ban đầu là [Mục tiêu] cho dữ liệu mẫu, không phải số đo.",
    }
    lines = [json.dumps(header, ensure_ascii=False, indent=1)[:-2].rstrip()]  # bỏ "\n}" cuối để nối tiếp
    lines.append(' ,"households": [')
    lines.append(",\n".join("  " + json.dumps(h, ensure_ascii=False) for h in households))
    lines.append(" ],")
    lines.append(' "initial_status": [')
    lines.append(",\n".join("  " + json.dumps(s, ensure_ascii=False) for s in statuses))
    lines.append(" ]\n}")
    out = SCENARIO / "households.json"
    out.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    json.loads(out.read_text(encoding="utf-8"))  # đọc lại được
    print(f"{out.relative_to(ROOT)}: {len(households)} hộ, {len(statuses)} trạng thái ban đầu")
    write_building_cells(scenario, zones, households, land)


def write_building_cells(
    scenario: dict, zones: list[dict], households: list[dict], land: list[Polygon]
) -> None:
    """Lớp số nhà theo ô (F38 T001): hạt giống riêng, để sổ hộ ở trên không đổi khi lớp này đổi."""
    rng = random.Random(SEED + 1)
    counts: dict[tuple[int, int], int] = {}
    for zone in zones:
        ring = zone["geometry"]["coordinates"][0]
        lons, lats = [p[0] for p in ring], [p[1] for p in ring]
        villages = []
        for _ in range(rng.randint(*VILLAGES_PER_ZONE)):
            while True:  # tâm cụm dân cư nằm trong vùng ngập
                lon, lat = rng.uniform(min(lons), max(lons)), rng.uniform(min(lats), max(lats))
                if point_in_ring(lon, lat, ring):
                    break
            villages.append((lat, lon, rng.randint(*VILLAGE_PEAK), rng.uniform(*VILLAGE_RADIUS_M)))
        i0, i1 = math.floor(min(lats) / DLAT) - CELL_MARGIN, math.floor(max(lats) / DLAT) + CELL_MARGIN
        j0, j1 = math.floor(min(lons) / DLON) - CELL_MARGIN, math.floor(max(lons) / DLON) + CELL_MARGIN
        for i in range(i0, i1 + 1):
            for j in range(j0, j1 + 1):
                clat, clon = (i + 0.5) * DLAT, (j + 0.5) * DLON
                density = 0.0
                for vlat, vlon, peak, radius in villages:
                    d = math.hypot(
                        (clat - vlat) * 111_320.0, (clon - vlon) * 111_320.0 * math.cos(math.radians(clat))
                    )
                    density += peak * math.exp(-((d / radius) ** 2))
                n = round(density + rng.uniform(-0.15, 0.15) * density) + (rng.random() < 0.35) * rng.randint(
                    1, 3
                )
                if n > 0:
                    counts[(i, j)] = max(counts.get((i, j), 0), n)
    # Bỏ ô có tâm ngoài biển sau khi gieo xong, nên số nhà của các ô còn lại không đổi.
    counts = {c: n for c, n in counts.items() if on_land((c[1] + 0.5) * DLON, (c[0] + 0.5) * DLAT, land)}
    for h in households:  # ô có hộ trong sổ có ít nhất ngần ấy nhà
        if h.get("lat") is not None and h.get("lon") is not None:
            cell = (math.floor(h["lat"] / DLAT), math.floor(h["lon"] / DLON))
            counts[cell] = max(counts.get(cell, 0), sum(1 for o in households if o.get("lat") is not None
                                                        and (math.floor(o["lat"] / DLAT), math.floor(o["lon"] / DLON)) == cell))  # fmt: skip
    header = {
        "scenario_id": scenario["scenario_id"],
        "synthetic": True,
        "source": "tong_hop",
        "cell_m": CELL_M,
        "generated_by": "data/tools/gen_households.py",
        "seed": SEED + 1,
        "note": "Lớp số nhà TỔNG HỢP theo ô lưới vuông 200 m cho tầng vùng im lặng (F38). Số nhà là [Mục tiêu] cho dữ liệu "
        "mẫu, không phải số đo; không gắn với nhà thật nào.",
    }
    rows = [{"cell_id": f"g200:{i}:{j}", "buildings": n} for (i, j), n in sorted(counts.items())]
    out = SCENARIO / "building_cells.json"
    body = json.dumps(header, ensure_ascii=False, indent=1)[:-2].rstrip()
    body += ',\n "cells": [\n' + ",\n".join("  " + json.dumps(r) for r in rows) + "\n ]\n}\n"
    out.write_text(body, encoding="utf-8", newline="\n")
    json.loads(out.read_text(encoding="utf-8"))
    print(f"{out.relative_to(ROOT)}: {len(rows)} ô, {sum(r['buildings'] for r in rows)} nhà")


if __name__ == "__main__":
    main()
