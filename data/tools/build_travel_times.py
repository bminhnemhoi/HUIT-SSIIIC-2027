"""Dựng bảng thời gian đi theo đường cho kịch bản S1 (F14 T028) từ mạng đường ``data/reference/road_graph/``.

    cd backend && uv run python ../data/tools/build_travel_times.py

Ra ``data/reference/travel_time/travel_times.json``, đúng định dạng ``cuunan.dispatch.matrix.RoadTable`` đọc. Điểm của bảng là
mọi căn cứ đội trong ``teams.json``, mọi tọa độ trong nhãn S1, và tâm các xã có trong nhãn (tâm xã mới và xã cũ), vì tin chỉ nêu
tên xã được hệ thống đặt ở tâm xã, không phải ở tọa độ trong nhãn. Thời gian KHÔNG tránh vùng ngập: phương án dùng bảng luôn mang
nhãn "chưa tránh vùng ngập". Ca nô không có trong bảng (không đi đường bộ), nên phương án vẫn ước lượng ca nô và ghi rõ.

Không gọi mạng. Cùng mạng đường, đội và nhãn thì ra đúng từng byte.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from cuunan.config import get_settings
from cuunan.dispatch.matrix import RoadPoint, RoadTable
from cuunan.domain.enums import TeamMode
from cuunan.geo.admin import AdminResolver
from cuunan.geo.road_router import LocalRoadRouter
from cuunan.geo.routing import RouteNotFoundError

DATA = Path(__file__).resolve().parents[1]
SCENARIO = "S1-dong-dak-lak-2025-11"
OUT = DATA / "reference" / "travel_time" / "travel_times.json"
SNAP_M = 50.0


def table_points() -> list[dict[str, str | float]]:
    teams = json.loads((DATA / "reference" / "teams.json").read_text(encoding="utf-8"))["teams"]
    lines = (DATA / "scenarios" / SCENARIO / "labels.jsonl").read_text(encoding="utf-8").splitlines()
    labels = [json.loads(line) for line in lines if line.strip()]
    at: dict[tuple[float, float], str] = {}
    for t in teams:
        at.setdefault((t["base_lat"], t["base_lon"]), t["id"])
    for row in labels:
        if row["lat"] is not None:
            at.setdefault((row["lat"], row["lon"]), row["msg_id"])
    communes = {row["ward_code"] for row in labels if row["ward_code"]}
    for place in AdminResolver.for_area(get_settings())._places:
        m = place.match
        if m.ward_code in communes:
            at.setdefault((m.lat, m.lon), f"xa {m.ward_code} {(m.old_text or m.ward).split(',')[0]}")
    return [{"id": name, "lat": lat, "lon": lon} for (lat, lon), name in at.items()]


def build(router_folder: Path, points: list[dict[str, str | float]]) -> tuple[RoadTable, list[str]]:
    places = [(float(p["lat"]), float(p["lon"])) for p in points]
    seconds: dict[TeamMode, list[list[int]]] = {}
    failed: list[str] = []
    off_road = [0] * len(
        places
    )  # xe dừng cách điểm đó bao xa; đường gần nhất có thể không tới được từ vài nơi, lấy số lớn
    version = ""
    for mode in (TeamMode.DUONG_BO, TeamMode.DI_BO):
        router = LocalRoadRouter(router_folder, mode=mode, timeout_s=60.0)
        rows = []
        for i, a in enumerate(places):
            row = []
            for j, b in enumerate(places):
                if i == j:
                    row.append(0)
                    continue
                try:
                    route = router.route(a, b, exclude=())
                    version = route.source.removeprefix("local:")  # chỉ vùng chứa các điểm này
                    row.append(round(route.seconds))
                    if mode == TeamMode.DUONG_BO:
                        off_road[j] = max(off_road[j], round(route.off_road_m))
                except RouteNotFoundError as e:
                    failed.append(f"{mode.value}: {points[i]['id']} tới {points[j]['id']}: {e}")
                    row.append(0)
            rows.append(row)
        seconds[mode] = rows
    table = RoadTable(
        version=f"s1-{version}",
        source=f"data/reference/road_graph ({version}), dựng bằng data/tools/build_travel_times.py; "
        "tốc độ là giả định, chưa tránh vùng ngập",
        license="ODbL-1.0, © OpenStreetMap contributors",
        snap_m=SNAP_M,
        points=[
            RoadPoint.model_validate(p | {"off_road_m": m}) for p, m in zip(points, off_road, strict=True)
        ],
        seconds=seconds,
    )
    return table, failed


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--roads", type=Path, default=DATA / "reference" / "road_graph")
    parser.add_argument("--out", type=Path, default=OUT)
    args = parser.parse_args()
    points = table_points()
    table, failed = build(args.roads, points)
    if failed:  # bảng không ghi được "không có đường": thà không ra tệp còn hơn ghi một số bịa
        sys.exit(f"{len(failed)} cặp không có đường, không ghi bảng:\n" + "\n".join(failed[:20]))
    args.out.parent.mkdir(parents=True, exist_ok=True)
    body = json.dumps(table.model_dump(mode="json"), ensure_ascii=False, separators=(",", ":"))
    args.out.write_text(
        body.replace("],[", "],\n[").replace("},{", "},\n{") + "\n", encoding="utf-8", newline="\n"
    )
    print(
        f"{args.out.name}: {len(points)} điểm, {', '.join(m.value for m in table.seconds)}, {table.version}"
    )


if __name__ == "__main__":
    main()
