"""Chụp bản lưu thiên tai cho chế độ OFFLINE. GỌI MẠNG THẬT, chỉ chạy tay:

  uv run python -m cuunan.hazard.snapshot [--bbox 109.2,12.85,109.42,13.12] [--only rain,river] [--out thư-mục]
  uv run python -m cuunan.hazard.snapshot --rivers   # dò lại ô GloFAS cho bảng STATIONS

Mặc định chụp khung Đông Hòa và bản cả nước vào ``data/reference/hazard_snapshot``. In thời gian, dung lượng, số đối tượng.
"""

from __future__ import annotations

import argparse
import sys
import time
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from pathlib import Path

from cuunan.config import REPO_ROOT
from cuunan.hazard import weather
from cuunan.hazard.frames import NATIONAL_FRAME, Frame, frame_for, parse_bbox
from cuunan.hazard.http import Fetcher, SourceError
from cuunan.hazard.models import HazardKind
from cuunan.hazard.service import KINDS, fetch_entry, frame_of, write_entry

DONG_HOA = "109.2,12.85,109.42,13.12"  # khung nền của màn toàn cảnh 3D
# Đô thị ven sông (tọa độ thành phố, tra tay); ô sông thật được dò quanh đó
TOWNS = (
    ("Sông Hồng, Hà Nội", 105.87, 21.04),
    ("Sông Thao, Yên Bái", 104.87, 21.70),
    ("Sông Lô, Tuyên Quang", 105.21, 21.82),
    ("Sông Đà, Hòa Bình", 105.33, 20.82),
    ("Sông Mã, Thanh Hóa", 105.78, 19.85),
    ("Sông Cả, Nam Đàn", 105.50, 18.70),
    ("Sông Gianh, Ba Đồn", 106.42, 17.75),
    ("Sông Thạch Hãn, Quảng Trị", 107.19, 16.75),
    ("Sông Hương, Huế", 107.58, 16.46),
    ("Sông Thu Bồn, Hội An", 108.30, 15.87),
    ("Sông Trà Khúc, Quảng Ngãi", 108.79, 15.13),
    ("Sông Đà Rằng, Tuy Hòa", 109.30, 13.08),
    ("Sông Đồng Nai, Biên Hòa", 106.82, 10.95),
    ("Sông Tiền, Tân Châu", 105.24, 10.80),
    ("Sông Hậu, Châu Đốc", 105.13, 10.71),
    ("Sông Hậu, Cần Thơ", 105.79, 10.04),
)


def _rivers(fetcher: Fetcher, budget: weather.Budget) -> None:
    offsets = [round(-0.1 + 0.05 * i, 2) for i in range(5)]
    grid = [
        (
            name,
            round(int((lon + dx) / 0.05) * 0.05 + 0.025, 3),
            round(int((lat + dy) / 0.05) * 0.05 + 0.025, 3),
        )
        for name, lon, lat in TOWNS
        for dx in offsets
        for dy in offsets
    ]
    # 14 ngày là mức dài nhất còn tính một lượt mỗi điểm; 400 điểm nằm dưới trần 600 lượt mỗi phút
    span = {"daily": "river_discharge", "start_date": "2025-11-01", "end_date": "2025-11-14"}
    rows = weather.query(fetcher, budget, weather.RIVER_URL, [(x, y) for _, x, y in grid], span)
    best: dict[str, list[tuple[float, float, float]]] = defaultdict(list)
    for (name, x, y), row in zip(grid, rows, strict=True):
        have = [v for v in row["daily"]["river_discharge"] if v is not None]
        if have:
            best[name].append((sum(have) / len(have), x, y))
    for name, cells in best.items():
        mean, x, y = max(cells)
        print(f'    ("{name}", {x}, {y}),  # trung bình 01–14/11/2025: {mean:.0f} m³/s')


def main() -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")  # pyright: ignore[reportAttributeAccessIssue]
    ap = argparse.ArgumentParser(description="Chụp bản lưu thiên tai (gọi mạng thật)")
    ap.add_argument("--bbox", default=DONG_HOA)
    ap.add_argument("--only", default=",".join(KINDS))
    ap.add_argument("--out", type=Path, default=REPO_ROOT / "data" / "reference" / "hazard_snapshot")
    ap.add_argument("--rivers", action="store_true")
    args = ap.parse_args()
    budget = weather.Budget(9_000, lambda: datetime.now(UTC))
    if args.rivers:
        _rivers(Fetcher(allowed=lambda: True, timeout_s=60), budget)
        return 0
    only: list[HazardKind] = [k for k in KINDS if k in args.only.split(",")]
    jobs: dict[tuple[HazardKind, str], Frame] = {}
    frames = (frame_for(parse_bbox(args.bbox)), NATIONAL_FRAME)
    for frame in frames:
        for kind in only:
            own = frame_of(kind, frame)
            jobs[(kind, own.key)] = own

    def one(item: tuple[tuple[HazardKind, str], Frame]) -> bool:
        (kind, key), frame = item
        fetcher, start = Fetcher(allowed=lambda: True, timeout_s=30), time.monotonic()
        try:
            entry = fetch_entry(kind, frame, fetcher, budget, datetime.now(UTC))
        except SourceError as exc:
            print(f"LỖI {kind} {key}: {exc}", flush=True)
            return False
        write_entry(args.out, entry)
        data = getattr(entry, kind)
        size = (args.out / f"{kind}_{key}.json").stat().st_size
        print(
            f"{kind:5} {key}: {time.monotonic() - start:.1f} s, {fetcher.requests} yêu cầu, tải {fetcher.bytes / 1024:.0f} KB,"
            f" {len(data.features) if data else 'không có'} đối tượng, tệp {size / 1024:.0f} KB",
            flush=True,
        )
        return True

    with ThreadPoolExecutor(max_workers=2) as pool:
        return 0 if all(list(pool.map(one, jobs.items()))) else 1


if __name__ == "__main__":
    raise SystemExit(main())
