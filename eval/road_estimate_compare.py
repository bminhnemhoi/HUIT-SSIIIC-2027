"""So thời gian ước lượng (đường chim bay x 1,4) với thời gian theo đường OpenStreetMap, và đếm tuyến bị vùng ngập cắt.

    cd backend && uv run python ../eval/road_estimate_compare.py [--scenario S1-dong-dak-lak-2025-11]

Mỗi cặp là một căn cứ đội đường bộ và một tọa độ sự vụ khác nhau trong nhãn. Hỏi đúng bộ định tuyến và đúng cách hỏi của sản
phẩm (``dispatch.flood``): nhà khô thì tới tận nơi, nhà trong vùng ngập thì tới mép nước.

Đọc số cho đúng: đường là dữ liệu thật; tốc độ theo loại đường là giả định của đội; tin, đội và **vùng ngập là dữ liệu tổng hợp**.
Vì vậy cột quãng đường (không phụ thuộc tốc độ) đáng tin hơn cột thời gian, và số tuyến bị cắt chỉ nói về kịch bản này.
"""

from __future__ import annotations

import argparse
import json
import statistics
import sys
import time
from datetime import UTC, datetime
from pathlib import Path

from cuunan.config import get_settings
from cuunan.dispatch.solver import DETOUR, SPEED_KMH, _travel_s
from cuunan.domain.enums import TeamMode
from cuunan.geo.closures import access_point, containing, crosses, layer_from_flood_geojson
from cuunan.geo.coords import haversine_m
from cuunan.geo.road_router import LocalRoadRouter
from cuunan.geo.routing import RouteNotFoundError
from cuunan.replay.cli import _commit
from cuunan.replay.scenario import load_scenario, settings_for

ROOT = Path(__file__).resolve().parents[1]
LOW = 0.7  # ước lượng dưới 70% thời gian theo đường: thấp hơn thật quá 30%


def _quantile(values: list[float], q: float) -> float:
    ordered = sorted(values)
    return ordered[min(len(ordered) - 1, max(0, round(q * len(ordered) + 0.5) - 1))]


def _vn(x: float, digits: int = 1) -> str:
    return f"{x:.{digits}f}".replace(".", ",")


def _spread(values: list[float], unit: str = "") -> str:
    return f"trung vị {_vn(statistics.median(values))}{unit}, phân vị 90 {_vn(_quantile(values, 0.9))}{unit}"


def _mb() -> float | None:
    """Bộ nhớ đang giữ của tiến trình (MB); chỉ đo được trên Windows và Linux."""
    try:
        if sys.platform == "win32":
            import ctypes
            from ctypes import wintypes

            class Counters(ctypes.Structure):
                _fields_ = [("cb", wintypes.DWORD), ("faults", wintypes.DWORD)] + [
                    (f"f{k}", ctypes.c_size_t) for k in range(8)
                ]

            got = Counters()
            got.cb = ctypes.sizeof(got)
            psapi, kernel = ctypes.WinDLL("psapi"), ctypes.WinDLL("kernel32")
            kernel.GetCurrentProcess.restype = wintypes.HANDLE
            psapi.GetProcessMemoryInfo.argtypes = [wintypes.HANDLE, ctypes.c_void_p, wintypes.DWORD]
            psapi.GetProcessMemoryInfo(kernel.GetCurrentProcess(), ctypes.byref(got), got.cb)
            return got.f1 / 1e6
        with open("/proc/self/statm") as fh:
            return int(fh.read().split()[1]) * 4096 / 1e6
    except (OSError, AttributeError):
        return None


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--scenario", default="S1-dong-dak-lak-2025-11")
    args = parser.parse_args()
    base = get_settings()
    scenario = load_scenario(base.data_dir, args.scenario)
    settings = settings_for(base, scenario)
    teams = json.loads(settings.reference_file("teams.json").read_text(encoding="utf-8"))["teams"]
    flood = json.loads(settings.reference_file("flood_zones.geojson").read_text(encoding="utf-8"))
    layer = layer_from_flood_geojson(flood, args.scenario, created_at=datetime.now(UTC))
    exclude = [p.rings[0] for p in layer.polygons]
    bases = [(t["base_lat"], t["base_lon"]) for t in teams if t["mode"] == TeamMode.DUONG_BO.value]
    places = sorted({(r["lat"], r["lon"]) for r in scenario.labels.values() if r.get("lat") is not None})

    before = _mb()
    router = LocalRoadRouter(base.data_dir / "reference" / "road_graph", timeout_s=60.0)
    t0 = time.perf_counter()
    router.route(bases[0], places[0], exclude=())
    load_s, after = time.perf_counter() - t0, _mb()

    est, road, ratio, longer = [], [], [], []
    free_routes, no_road = {}, 0
    t0 = time.perf_counter()
    for a in bases:
        for b in places:
            try:
                r = router.route(a, b, exclude=())
            except RouteNotFoundError:
                no_road += 1
                continue
            free_routes[a, b] = r
            est.append(_travel_s(a, b, TeamMode.DUONG_BO) / 60)
            road.append(r.seconds / 60)
            ratio.append(r.meters / haversine_m(*a, *b))
            longer.append((r.seconds / 60 - est[-1]) / (r.seconds / 60) * 100)
    free_s = time.perf_counter() - t0

    count = dict.fromkeys(("cat", "vong", "toi_noi", "mep", "khong_kho", "khong_ngap", "can_cu"), 0)
    extra: list[float] = []
    dry = wet = 0
    slowest = 0.0
    t0 = time.perf_counter()
    for (a, b), free in free_routes.items():
        flooded = containing(layer, *b) is not None
        dry, wet = dry + (not flooded), wet + flooded
        cut = crosses(layer, free.coords)
        count["cat"] += cut and not flooded
        if containing(layer, *a) is not None:
            count["can_cu"] += 1
            continue
        dest = access_point(layer, a, b) if flooded else b
        started = time.perf_counter()
        try:
            r = router.route(a, dest, exclude=exclude) if dest else None
        except RouteNotFoundError:
            r = None
        slowest = max(slowest, time.perf_counter() - started)
        if r is None:
            count["khong_ngap" if flooded else "khong_kho"] += 1
            continue
        if crosses(layer, r.coords):
            sys.exit(f"tuyến trả về cắt vùng ngập: {a} tới {dest}")
        if flooded:
            count["mep"] += 1
            continue
        count["toi_noi"] += 1
        if cut:
            count["vong"] += 1
            extra.append((r.seconds - free.seconds) / 60)
    closed_s = time.perf_counter() - t0

    tag = f"[Đã đo: {datetime.now(UTC):%d/%m/%Y}, commit {_commit(ROOT)}, {router.name}]"
    low = sum(e < LOW * r for e, r in zip(est, road, strict=True))
    high = sum(r < LOW * e for e, r in zip(est, road, strict=True))
    gap = [abs(e - r) for e, r in zip(est, road, strict=True)]
    n = len(est)
    print(f"""{args.scenario}: {len(bases)} căn cứ đội đường bộ x {len(places)} tọa độ sự vụ trong nhãn. {tag}
Đường thật (OpenStreetMap); tốc độ là giả định; đội, sự vụ và vùng ngập là dữ liệu tổng hợp.

Khi chưa xét vùng ngập ({n} cặp có đường, {no_road} cặp không có):
- Quãng đường thật chia đường chim bay: {_spread(ratio)}; ước lượng dùng {_vn(DETOUR)}. Lớn hơn {_vn(DETOUR)} ở {sum(x > DETOUR for x in ratio)}/{n} cặp.
- Thời gian ước lượng ({SPEED_KMH[TeamMode.DUONG_BO]:.0f} km/h): {_spread(est, " phút")}. Theo đường: {_spread(road, " phút")}.
- Lệch tuyệt đối: {_spread(gap, " phút")}. Theo đường lâu hơn ước lượng (âm là nhanh hơn): trung vị {_vn(statistics.median(longer))}% thời gian theo đường.
- Ước lượng thấp hơn thời gian theo đường quá 30%: {low}/{n} cặp. Thời gian theo đường thấp hơn ước lượng quá 30%: {high}/{n} cặp.

Khi có lớp ngập tổng hợp ({len(layer.polygons)} vùng):
- {dry} cặp tới nhà khô: tuyến ngắn nhất cắt vùng ngập ở {count["cat"]}; trong số đó {count["vong"]} cặp có đường vòng{f", dài thêm {_spread(extra, ' phút')}" if extra else ""}; {count["khong_kho"]} cặp không tới được.
- {wet} cặp tới nhà trong vùng ngập: {count["mep"]} cặp tới được mép nước, {count["khong_ngap"]} cặp không tới được.
- {count["can_cu"]} cặp có căn cứ nằm trong vùng ngập.

Tốc độ máy: lần hỏi đầu (nạp tệp và tìm) {_vn(load_s, 2)} giây; {n} tuyến không chặn {_vn(free_s, 2)} giây; {n} tuyến tránh ngập {_vn(closed_s, 2)} giây, chậm nhất {_vn(slowest, 2)} giây một tuyến.""")
    if before and after:
        print(f"Bộ nhớ: {before:.0f} MB trước khi nạp mạng đường, {after:.0f} MB sau.")


if __name__ == "__main__":
    main()
