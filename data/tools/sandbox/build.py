"""Dựng lưới "độ cao so với lòng sông gần nhất" (HAND) cho sa bàn nước dâng (F40 T011, T012; research.md R-01, R-03).

    backend/.venv/Scripts/python.exe data/tools/sandbox/build.py --raw <thư mục ô .tif>

Chuỗi bước: ghép ô → xả vùng trũng và hướng dòng chảy → tích lũy → mạng sông → HAND → cắt vùng
đệm. Chỉ dùng numpy và Pillow (backend đã có), không gọi chương trình ngoài, nên cùng đầu vào thì ra cùng từng byte.

Lưới giữ nguyên hệ tọa độ của nguồn (EPSG:4326, một giây cung), không chiếu lại: không có bước nội suy làm mờ lòng sông,
và diện tích mỗi ô tính theo vĩ độ của hàng.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
import tomllib
from array import array
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[3]
SOURCES = ROOT / "data" / "sandbox" / "sources.toml"
DEFAULT_RAW = ROOT / "data" / "sandbox" / "raw"
DEFAULT_OUT = ROOT / "data" / "sandbox" / "build"
WEB_OUT = ROOT / "web" / "public" / "sandbox"
CHECKSUMS = ROOT / "data" / "sandbox" / "CHECKSUMS.txt"
NODATA = -32768  # ô không có dữ liệu (biển, ô nguồn trống): không bao giờ tính là ngập
MAX_CM = 32767
LOSSLESS = {"png"}
STAGE_STEP_CM = 10
M_PER_DEG = 111_320.0
Image.MAX_IMAGE_PIXELS = None


class BuildRefusedError(SystemExit):
    """Đầu vào không được phép dựng: chưa ghi tệp kết quả nào."""


@dataclass(frozen=True)
class Config:
    source_id: str
    source: dict[str, Any]
    build: dict[str, Any]


@dataclass(frozen=True)
class Grid:
    """Lưới theo độ, hàng từ Bắc xuống Nam. ``west``/``north`` là góc tây bắc của ô đầu tiên."""

    west: float
    north: float
    cell: float

    def window(self, bbox: tuple[float, float, float, float]) -> tuple[slice, slice]:
        w, s, e, n = bbox
        r0, r1 = round((self.north - n) / self.cell), round((self.north - s) / self.cell)
        c0, c1 = round((w - self.west) / self.cell), round((e - self.west) / self.cell)
        return slice(r0, r1), slice(c0, c1)

    def at(self, rows: slice, cols: slice) -> Grid:
        return Grid(self.west + cols.start * self.cell, self.north - rows.start * self.cell, self.cell)


def load_config(path: Path) -> Config:
    """Đọc ``sources.toml`` và từ chối nguồn không được phép (AC-F40-29), trước khi đọc hay ghi bất cứ tệp nào khác."""
    raw = tomllib.loads(path.read_text(encoding="utf-8"))
    source_id = raw["build"]["source"]
    source = raw["sources"][source_id]
    if source["licence"] not in raw["allowed_licences"]:
        raise BuildRefusedError(f"giấy phép {source['licence']!r} không có trong allowed_licences")
    if not source["attribution"].strip():
        raise BuildRefusedError("nguồn thiếu câu ghi nguồn (attribution)")
    if raw["build"]["tile_format"] not in LOSSLESS:
        raise BuildRefusedError(
            f"tile_format {raw['build']['tile_format']!r} làm mất dữ liệu độ cao, chỉ nhận {sorted(LOSSLESS)}"
        )
    return Config(source_id, source, raw["build"])


def read_mosaic(raw: Path, tiles: dict[str, str]) -> tuple[np.ndarray, Grid]:
    """Ghép các ô GeoTIFF 1°x1°. Góc và cỡ ô lấy từ thẻ của chính tệp; mã kiểm lệch thì dừng."""
    parts: list[tuple[float, float, np.ndarray]] = []
    cell = 0.0
    for name, digest in tiles.items():
        path = raw / f"{name}.tif"
        if not path.exists():
            raise BuildRefusedError(f"thiếu ô {path}; chạy data/tools/sandbox/fetch_dem.py trước")
        with path.open("rb") as f:
            if hashlib.file_digest(f, "sha256").hexdigest() != digest:
                raise BuildRefusedError(f"{path.name}: mã kiểm không khớp sources.toml")
        im = Image.open(path)
        tie, scale = im.tag_v2[33922], im.tag_v2[33550]
        cell = float(scale[0])
        parts.append((float(tie[3]), float(tie[4]), np.asarray(im, dtype=np.float32)))
    west, north = min(p[0] for p in parts), max(p[1] for p in parts)
    spans = [(round((north - n) / cell), round((w - west) / cell), a) for w, n, a in parts]
    out = np.full(
        (max(r + a.shape[0] for r, _, a in spans), max(c + a.shape[1] for _, c, a in spans)),
        np.nan,
        np.float32,
    )
    for r, c, a in spans:
        out[r : r + a.shape[0], c : c + a.shape[1]] = a
    return out, Grid(west, north, cell)


def cell_area_m2(grid: Grid, rows: int) -> np.ndarray:
    """Diện tích một ô của từng hàng (m²): cạnh đông tây co theo cos vĩ độ."""
    lat = grid.north - (np.arange(rows) + 0.5) * grid.cell
    return (grid.cell * M_PER_DEG) ** 2 * np.cos(np.radians(lat))


def still_water(dem_m: np.ndarray) -> np.ndarray:
    """Mặt hồ và sông rộng: Copernicus DEM ghi cùng một độ cao cho cả mặt nước. Chín ô kề nhau bằng đúng nhau thì là mặt nước."""
    flat = np.zeros(dem_m.shape, dtype=bool)
    flat[1:-1, 1:-1] = np.isfinite(dem_m[1:-1, 1:-1])
    shifts = [(dy, dx) for dy in (-1, 0, 1) for dx in (-1, 0, 1)]
    for dy, dx in shifts:
        flat &= np.roll(dem_m, (dy, dx), (0, 1)) == dem_m
    return np.logical_or.reduce([np.roll(flat, s, (0, 1)) for s in shifts])


def hand_cm(dem_m: np.ndarray, area_m2: np.ndarray, stream_km2: float) -> np.ndarray:
    """HAND (cm, int16) của lưới độ cao ``dem_m`` (m; NaN là trống). Biển (đúng 0 m) và ô trống trả ``NODATA``.

    1. Loang theo độ cao tăng dần từ mép lưới và mặt biển (Barnes 2014): mỗi ô chảy về ô đã loang tới nó, nên vùng trũng kín
       luôn có đường ra. Ô có hàng xóm thấp hơn hẳn thì đổi sang hướng dốc nhất (D8).
    2. Cộng dồn diện tích lưu vực ngược dòng; ô có lưu vực đạt ngưỡng, hoặc là mặt hồ, mặt sông rộng, là lòng sông.
    3. Dọc lòng sông, độ cao không được tăng khi đi xuôi dòng (đào kênh qua cầu, bờ kè lẫn trong mô hình bề mặt).
    4. HAND = độ cao của ô trừ độ cao lòng sông mà nước từ ô đó chảy tới, không âm.
    """
    h, w = dem_m.shape
    dry = np.isnan(dem_m) | (dem_m == 0.0)
    # Viền một ô đã "đóng" quanh lưới để vòng lặp không phải kiểm biên
    W = w + 2
    z = np.zeros((h + 2, W), dtype=np.int32)
    z[1:-1, 1:-1] = np.where(dry, 0, np.rint(np.nan_to_num(dem_m) * 100)).astype(np.int32)
    base = int(z.min())
    z -= base  # độ cao âm nhẹ ở vùng ven biển: dời về 0 để làm chỉ số thùng
    closed_np = np.ones((h + 2, W), dtype=np.uint8)
    closed_np[1:-1, 1:-1] = 0
    seed = np.zeros((h + 2, W), dtype=bool)
    inner = seed[1:-1, 1:-1]
    inner[:] = dry
    inner[0], inner[-1], inner[:, 0], inner[:, -1] = True, True, True, True
    closed_np[seed] = 1

    zl, closed = array("i", z.tobytes()), bytearray(closed_np.tobytes())
    parent = array("i", bytes(4 * len(zl)))
    level = array("i", bytes(4 * len(zl)))
    order = array("i")
    buckets: list[list[int]] = [[] for _ in range(int(z.max()) + 1)]
    for i in np.flatnonzero(seed).tolist():
        parent[i] = i
        buckets[zl[i]].append(i)
    around = (-W, -1, 1, W, -W - 1, -W + 1, W - 1, W + 1)
    for lvl, bucket in enumerate(buckets):
        for c in bucket:  # danh sách dài thêm khi đang duyệt: ô trong vùng trũng vào ngay mức hiện tại
            level[c] = lvl
            for d in around:
                n = c + d
                if not closed[n]:
                    closed[n] = 1
                    parent[n] = c
                    zn = zl[n]
                    (bucket if zn <= lvl else buckets[zn]).append(n)
        order.extend(bucket)
        buckets[lvl] = []

    par = np.frombuffer(parent, dtype=np.int32).copy()
    filled = np.frombuffer(level, dtype=np.int32)
    pos = np.arange(len(par), dtype=np.int32)
    interior = np.flatnonzero((closed_np == 0).ravel())
    drop = np.zeros(len(interior), dtype=np.float32)
    for d in around:
        n = interior + d
        inside = (closed_np.ravel()[n] == 0) | seed.ravel()[n]
        slope = np.where(inside, filled[interior] - filled[n], 0) / (
            math.sqrt(2) if abs(d) not in (1, W) else 1.0
        )
        better = slope > drop
        drop[better] = slope[better]
        par[interior[better]] = n[better]

    area = np.zeros((h + 2, W))
    area[1:-1, 1:-1] = np.where(dry, 0.0, area_m2[:, None])
    acc, down = array("d", area.tobytes()), array("i", par.tobytes())
    for c in reversed(order):  # xuôi dòng luôn được loang trước, nên duyệt ngược là từ thượng nguồn xuống
        p = down[c]
        if p != c:
            acc[p] += acc[c]
    lake = np.zeros((h + 2, W), dtype=bool)
    lake[1:-1, 1:-1] = still_water(dem_m) & ~dry
    stream = (np.frombuffer(acc, dtype=np.float64) >= stream_km2 * 1e6) | lake.ravel()
    is_stream, bed = bytearray(stream.astype(np.uint8).tobytes()), array("i", zl)
    for c in reversed(order):
        if is_stream[c]:
            p = down[c]
            if bed[c] < bed[p]:
                bed[p] = bed[c]

    ref = np.where(stream, pos, par)  # nhảy gấp đôi tới ô lòng sông (hoặc cửa ra ở mép lưới, mặt biển)
    while not np.array_equal(nxt := ref[ref], ref):
        ref = nxt
    height = np.frombuffer(zl, dtype=np.int32) - np.frombuffer(bed, dtype=np.int32)[ref]
    out = np.clip(height, 0, MAX_CM).astype(np.int16).reshape(h + 2, W)[1:-1, 1:-1].copy()
    out[dry] = NODATA
    return out


def build(config: Config, dem_m: np.ndarray, grid: Grid) -> tuple[np.ndarray, Grid]:
    """HAND trong khung và lưới của nó. Tính trên khung cộng vùng đệm rồi mới cắt."""
    b = config.build
    w, s, e, n = b["bbox"]
    pad = b["buffer_km"] * 1000 / M_PER_DEG
    rows, cols = grid.window((w - pad, s - pad, e + pad, n + pad))
    rows = slice(max(rows.start, 0), min(rows.stop, dem_m.shape[0]))
    cols = slice(max(cols.start, 0), min(cols.stop, dem_m.shape[1]))
    big = grid.at(rows, cols)
    hand = hand_cm(dem_m[rows, cols], cell_area_m2(big, rows.stop - rows.start), b["stream_threshold_km2"])
    r, c = big.window((w, s, e, n))
    r, c = slice(max(r.start, 0), r.stop), slice(max(c.start, 0), c.stop)
    return hand[r, c].copy(), big.at(r, c)


def write_dataset(config: Config, hand: np.ndarray, grid: Grid, out: Path) -> None:
    """Ghi lưới HAND và manifest. ``tiles.py`` chạy sau bổ sung mã kiểm của hai tệp ô bản đồ."""
    out.mkdir(parents=True, exist_ok=True)
    np.save(out / "hand_cm.npy", hand, allow_pickle=False)
    transform = {
        "crs": "EPSG:4326",
        "west": round(grid.west, 10),
        "north": round(grid.north, 10),
        "cell_deg": grid.cell,
        "rows": hand.shape[0],
        "cols": hand.shape[1],
        "nodata": NODATA,
    }
    (out / "hand_transform.json").write_text(
        json.dumps(transform, indent=1) + "\n", encoding="utf-8", newline="\n"
    )
    files = {
        p.name: hashlib.sha256(p.read_bytes()).hexdigest()
        for p in (out / "hand_cm.npy", out / "hand_transform.json")
    }
    src, now = config.source, datetime.now(UTC)
    manifest = {
        "version": f"sb-{now:%Y%m%d}-{files['hand_cm.npy'][:8]}",
        "bbox": config.build["bbox"],
        "source_id": config.source_id,
        "source_name": src["name"],
        "source_release": src["release"],
        "licence": src["licence"],
        "attribution": src["attribution"],
        "disclaimer": src.get("disclaimer", ""),
        "resolution_m": src["resolution_m"],
        "vertical_error_cm": src["vertical_error_cm"],
        "stream_threshold_km2": config.build["stream_threshold_km2"],
        "stage_step_cm": STAGE_STEP_CM,
        "files": files,
        "built_at": now.isoformat(timespec="seconds"),
    }
    write_json(out / "manifest.json", manifest)


def write_json(path: Path, value: object) -> None:
    path.write_text(json.dumps(value, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")


def run(sources: Path, raw: Path, out: Path, web_out: Path, checksums: Path) -> np.ndarray:
    """Cả chuỗi dựng. Mọi lý do từ chối đều xảy ra trước khi ghi tệp đầu tiên."""
    from tiles import write_tiles

    config = load_config(sources)
    dem, grid = read_mosaic(raw, config.source["tiles"])
    hand, hand_grid = build(config, dem, grid)
    write_dataset(config, hand, hand_grid, out)
    write_tiles(config, hand, hand_grid, dem, grid, out, web_out, checksums)
    return hand


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--raw", type=Path, default=DEFAULT_RAW)
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    hand = run(SOURCES, args.raw, args.out, WEB_OUT, CHECKSUMS)
    land = hand[hand != NODATA]
    print(
        f"HAND {hand.shape[0]}x{hand.shape[1]}, {land.size} ô có dữ liệu, trung vị {np.median(land) / 100:.1f} m"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
