"""Đóng gói ô địa hình và ô HAND cho trình duyệt (F40 T013): PNG mã hóa Terrarium trong hai tệp PMTiles.

Gọi từ ``build.py``. Terrarium: giá trị (m) = R × 256 + G + B / 256 − 32768. Ô HAND không có dữ liệu ghi 9.000 m để lớp mặt
nước không bao giờ tô. Cùng đầu vào thì ra cùng từng byte: PNG không có dấu thời gian, PMTiles không nén thư mục.
"""

from __future__ import annotations

import hashlib
import io
import json
import math
import struct
from pathlib import Path

import numpy as np
from build import NODATA, Config, Grid, write_json
from PIL import Image

SIZE = 256
DRY_M = 9000.0
HAND_CAP_M = (
    40.0  # trên mọi mực của thang (tối đa 1.500 + 300 cm): cắt ngọn cho tệp nhỏ, không đổi hình mặt nước
)
Tile = tuple[int, int, int]


def terrarium(values_m: np.ndarray) -> np.ndarray:
    v = np.rint((values_m + 32768.0) * 256).astype(np.int64)
    return np.stack([v >> 16 & 255, v >> 8 & 255, v & 255], axis=-1).astype(np.uint8)


def png(rgb: np.ndarray) -> bytes:
    buf = io.BytesIO()
    Image.fromarray(rgb).save(buf, "PNG", optimize=True)
    return buf.getvalue()


def tiles_of(bbox: tuple[float, float, float, float], zoom: int) -> list[Tile]:
    w, s, e, n = bbox
    k = 1 << zoom

    def col(lon: float) -> int:
        return int((lon + 180) / 360 * k)

    def row(lat: float) -> int:
        return int((1 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2 * k)

    return [(zoom, x, y) for x in range(col(w), col(e) + 1) for y in range(row(n), row(s) + 1)]


def pixel_centres(tile: Tile) -> tuple[np.ndarray, np.ndarray]:
    """(vĩ độ từng hàng, kinh độ từng cột) của tâm điểm ảnh, hệ Web Mercator."""
    z, x, y = tile
    k = 1 << z
    step = (np.arange(SIZE) + 0.5) / SIZE
    return np.degrees(np.arctan(np.sinh(math.pi * (1 - 2 * (y + step) / k)))), (x + step) / k * 360 - 180


def sample(values: np.ndarray, grid: Grid, tile: Tile, empty: float) -> np.ndarray:
    """Giá trị của ô lưới chứa tâm từng điểm ảnh; ngoài lưới hoặc ô trống thì ``empty``."""
    lat, lon = pixel_centres(tile)
    r = np.floor((grid.north - lat) / grid.cell).astype(np.int64)
    c = np.floor((lon - grid.west) / grid.cell).astype(np.int64)
    inside = ((r >= 0) & (r < values.shape[0]))[:, None] & ((c >= 0) & (c < values.shape[1]))[None, :]
    got = values[np.ix_(r.clip(0, values.shape[0] - 1), c.clip(0, values.shape[1] - 1))].astype(np.float64)
    return np.where(inside & ~np.isnan(got), got, empty)


def tile_id(tile: Tile) -> int:
    """Số thứ tự PMTiles v3: số ô của các mức nhỏ hơn cộng vị trí trên đường Hilbert."""
    z, x, y = tile
    total, side = ((1 << 2 * z) - 1) // 3, (1 << z) // 2
    while side > 0:
        rx, ry = int((x & side) > 0), int((y & side) > 0)
        total += side * side * ((3 * rx) ^ ry)
        if ry == 0:
            if rx == 1:
                x, y = side - 1 - (x & (side - 1)), side - 1 - (y & (side - 1))
            x, y = y, x
        side //= 2
    return total


def varint(n: int) -> bytes:
    out = bytearray()
    while n >= 0x80:
        out.append(n & 0x7F | 0x80)
        n >>= 7
    out.append(n)
    return bytes(out)


def pmtiles(
    tiles: dict[Tile, bytes], bbox: tuple[float, float, float, float], metadata: dict[str, str]
) -> bytes:
    """Một tệp PMTiles v3 (ô PNG, thư mục gốc không nén). Vài trăm ô nên không cần thư mục lá."""
    items = sorted((tile_id(t), data) for t, data in tiles.items())
    ids = [i for i, _ in items]
    directory = b"".join(
        [
            varint(len(items)),
            *(varint(b - a) for a, b in zip([0, *ids], ids, strict=False)),
            *(varint(1) for _ in items),
            *(varint(len(data)) for _, data in items),
            *(varint(1 if k == 0 else 0) for k in range(len(items))),  # 0: nối liền ô trước
        ]
    )
    if 127 + len(directory) > 16384:
        raise ValueError("thư mục gốc quá 16 KiB: cần thư mục lá")
    meta = json.dumps(metadata, ensure_ascii=False, sort_keys=True).encode()
    body = b"".join(data for _, data in items)
    at_meta = 127 + len(directory)
    at_body = at_meta + len(meta)
    zooms = [z for z, _, _ in tiles]
    w, s, e, n = (round(v * 10_000_000) for v in bbox)
    header = b"PMTiles\x03" + struct.pack(
        "<11Q6B4iB2i",
        *(127, len(directory), at_meta, len(meta), at_body, 0, at_body, len(body)),
        *(len(items), len(items), len(items)),
        *(1, 1, 1, 2, min(zooms), max(zooms)),  # theo cụm, không nén, ô không nén, PNG
        *(w, s, e, n, min(zooms), (w + e) // 2, (s + n) // 2),
    )
    return header + directory + meta + body


def write_tiles(
    config: Config,
    hand: np.ndarray,
    hand_grid: Grid,
    dem_m: np.ndarray,
    dem_grid: Grid,
    out: Path,
    web_out: Path,
    checksums: Path,
) -> None:
    """Ghi hai tệp ô, bản sao rút gọn của manifest cho trình duyệt và ``CHECKSUMS.txt``."""
    b = config.build
    bbox = tuple(b["bbox"])
    wet = np.where(hand == NODATA, np.nan, np.minimum(hand / 100.0, HAND_CAP_M))
    meta = {
        "attribution": config.source["attribution"],
        "encoding": "terrarium",
        "name": config.source["name"],
    }
    todo = [t for z in range(b["minzoom"], b["maxzoom"] + 1) for t in tiles_of(bbox, z)]
    layers = {
        "terrain.pmtiles": {t: png(terrarium(sample(dem_m, dem_grid, t, 0.0))) for t in todo},
        "hand.pmtiles": {t: png(terrarium(sample(wet, hand_grid, t, DRY_M))) for t in todo},
    }
    web_out.mkdir(parents=True, exist_ok=True)
    manifest = json.loads((out / "manifest.json").read_text(encoding="utf-8"))
    for name, tiles in layers.items():
        data = pmtiles(tiles, bbox, meta)
        (web_out / name).write_bytes(data)
        manifest["files"][name] = hashlib.sha256(data).hexdigest()
        print(f"{name}: {len(tiles)} ô, {len(data) / 1e6:.1f} MB")
    write_json(out / "manifest.json", manifest)
    brief = (
        "version",
        "bbox",
        "source_name",
        "attribution",
        "disclaimer",
        "resolution_m",
        "vertical_error_cm",
    )
    write_json(web_out / "manifest.json", {k: manifest[k] for k in brief})
    lines = [f"{digest}  {name}" for name, digest in sorted(manifest["files"].items())]
    checksums.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
