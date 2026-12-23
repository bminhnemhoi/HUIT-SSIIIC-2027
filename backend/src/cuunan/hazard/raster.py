"""Đọc GeoTIFF của Copernicus GFM và đổi điểm ảnh thành đa giác kinh độ, vĩ độ.

GFM dùng lưới Equi7 châu Á (phép chiếu phương vị cách đều, tâm 47°B 94°Đ), ô 300 km, điểm ảnh 20 m, nên không cần
GDAL: Pillow đọc thẻ TIFF, zstandard giải nén từng ô, geographiclib tính trắc địa đúng trên ellipsoid WGS84, shapely
dựng đa giác. Cả bốn đã có sẵn trong khóa phụ thuộc.
"""

from __future__ import annotations

import io
import math
import re
import struct
from collections.abc import Callable
from dataclasses import dataclass
from functools import lru_cache
from typing import Any

import numpy as np
import shapely
import zstandard
from geographiclib.geodesic import Geodesic
from PIL import Image, TiffImagePlugin
from shapely.geometry.base import BaseGeometry

from cuunan.hazard.frames import BBox
from cuunan.hazard.http import SourceError

NODATA = 255
TILE_M = 300_000
PIXEL_M = 20
_LAT0, _LON0, _FE, _FN = 47.0, 94.0, 4340913.84808, 4812712.92347
_NODE_M = 5_000  # nút lưới trắc địa; nội suy giữa nút sai dưới 1 m (test_raster)
_TILE_NAME = re.compile(r"AS020M_E(\d{3})N(\d{3})T3")

HEAD_BYTES = 32 * 1024  # đủ thẻ của mọi mức và gần hết bản thu nhỏ 160 m
_GAP_BYTES = 32 * 1024
_WINDOW_MAX_BYTES = 16 * 1024 * 1024
_BAND_ROWS = 512
Reader = Callable[[int, int], bytes]  # (byte đầu, byte cuối không tính) → nội dung

Mask = np.ndarray[Any, np.dtype[np.bool_]]
Pixels = np.ndarray[Any, np.dtype[np.uint8]]


def tile_origin(name: str) -> tuple[int, int]:
    """Góc tây nam (m) của ô, đọc từ tên ``AS020M_E060N009T3``."""
    m = _TILE_NAME.fullmatch(name)
    if m is None:
        raise SourceError("tên ô ảnh lạ")
    return int(m[1]) * 100_000, int(m[2]) * 100_000


def to_equi7(lon: float, lat: float) -> tuple[float, float]:
    g: Any = Geodesic.WGS84.Inverse(_LAT0, _LON0, lat, lon)  # pyright: ignore[reportAttributeAccessIssue]
    az = math.radians(g["azi1"])
    return _FE + g["s12"] * math.sin(az), _FN + g["s12"] * math.cos(az)


def to_lonlat(x: float, y: float) -> tuple[float, float]:
    dx, dy = x - _FE, y - _FN
    g: Any = Geodesic.WGS84.Direct(  # pyright: ignore[reportAttributeAccessIssue]
        _LAT0, _LON0, math.degrees(math.atan2(dx, dy)), math.hypot(dx, dy)
    )
    return g["lon2"], g["lat2"]


@lru_cache(maxsize=32)
def _nodes(origin: tuple[int, int]) -> np.ndarray[Any, np.dtype[np.float64]]:
    n = TILE_M // _NODE_M + 1
    return np.array(
        [[to_lonlat(origin[0] + i * _NODE_M, origin[1] + j * _NODE_M) for i in range(n)] for j in range(n)]
    )


def tile_to_lonlat(origin: tuple[int, int], xy: np.ndarray[Any, Any]) -> np.ndarray[Any, Any]:
    """Đổi hàng loạt điểm (m) trong một ô sang kinh độ, vĩ độ bằng nội suy song tuyến giữa các nút trắc địa."""
    nodes = _nodes(origin)
    u = (xy - np.array(origin)) / _NODE_M
    i = np.clip(np.floor(u).astype(int), 0, nodes.shape[0] - 2)
    f = u - i
    fx, fy, ix, iy = f[:, :1], f[:, 1:], i[:, 0], i[:, 1]
    return (
        nodes[iy, ix] * (1 - fx) * (1 - fy)
        + nodes[iy, ix + 1] * fx * (1 - fy)
        + nodes[iy + 1, ix] * (1 - fx) * fy
        + nodes[iy + 1, ix + 1] * fx * fy
    )


@dataclass(frozen=True, slots=True)
class Window:
    """Cửa sổ điểm ảnh của một ô, ở độ phân giải ``pixel_m``. Hàng tính từ mép bắc."""

    origin: tuple[int, int]
    pixel_m: int
    row0: int
    row1: int
    col0: int
    col1: int

    @property
    def shape(self) -> tuple[int, int]:
        return self.row1 - self.row0, self.col1 - self.col0


def window(origin: tuple[int, int], bbox: BBox, pixel_m: int) -> Window | None:
    """Phần của ô phủ khung ``bbox``; ``None`` khi không giao."""
    w, s, e, n = bbox
    t = [i / 20 for i in range(21)]
    edge = [(w + (e - w) * k, lat) for k in t for lat in (s, n)]
    edge += [(lon, s + (n - s) * k) for k in t for lon in (w, e)]
    pts = [to_equi7(lon, lat) for lon, lat in edge]
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    size = TILE_M // pixel_m
    top = origin[1] + TILE_M
    clamp = lambda v: min(max(v, 0), size)  # noqa: E731
    # thêm một điểm ảnh mỗi phía: mép khung giữa hai điểm lấy mẫu hơi cong
    win = Window(
        origin,
        pixel_m,
        clamp(math.floor((top - max(ys)) / pixel_m) - 1),
        clamp(math.ceil((top - min(ys)) / pixel_m) + 1),
        clamp(math.floor((min(xs) - origin[0]) / pixel_m) - 1),
        clamp(math.ceil((max(xs) - origin[0]) / pixel_m) + 1),
    )
    return win if win.row1 > win.row0 and win.col1 > win.col0 else None


def _strip_tiff(width: int, rows: int, compression: int, blobs: list[bytes]) -> bytes:
    """TIFF nhỏ chỉ gồm vài hàng: để Pillow giải nén một phần tệp lớn mà không mở cả ảnh 225 triệu điểm."""
    n = len(blobs)
    tags = 9
    table = 8 + 2 + tags * 12 + 4
    data = table + 8 * n
    offsets, at = [], data
    for b in blobs:
        offsets.append(at)
        at += len(b)
    ptr = lambda values, pos: values[0] if n == 1 else pos  # noqa: E731
    counts = [len(b) for b in blobs]
    entries = [
        (256, 4, 1, width),
        (257, 4, 1, rows),
        (258, 3, 1, 8),
        (259, 3, 1, compression),
        (262, 3, 1, 1),
        (273, 4, n, ptr(offsets, table)),
        (277, 3, 1, 1),
        (278, 4, 1, 1),
        (279, 4, n, ptr(counts, table + 4 * n)),
    ]
    head = struct.pack("<2sHIH", b"II", 42, 8, tags)
    head += b"".join(struct.pack("<HHII", *e) for e in entries) + struct.pack("<I", 0)
    return head + struct.pack(f"<{n}I", *offsets) + struct.pack(f"<{n}I", *counts) + b"".join(blobs)


def read_window(read: Reader, win: Window, *, head: int = HEAD_BYTES) -> Pixels:
    """Đọc cửa sổ từ GeoTIFF ở xa: tải phần đầu tệp (thẻ và bản thu nhỏ), rồi chỉ tải các ô ảnh chạm cửa sổ."""
    size = TILE_M // win.pixel_m
    try:
        start = read(0, head)
        im = TiffImagePlugin.TiffImageFile(io.BytesIO(start))
        level = 0
        while im.size[0] != size:
            level += 1
            im.seek(level)
        if im.size != (size, size) or im.mode != "L":
            raise SourceError("ảnh vệ tinh sai kích thước")
        tags: Any = im.tag_v2
        if 324 in tags:
            return _read_tiles(read, start, tags, size, win)
        if tags.get(278) == 1 and tags.get(259) == 5 and tags.get(317, 1) == 1:
            spans = list(zip(tags[273][win.row0 : win.row1], tags[279][win.row0 : win.row1], strict=True))
            strips = _strip_tiff(size, len(spans), 5, _load(read, start, spans))
            with Image.open(io.BytesIO(strips)) as part:
                return np.asarray(part)[:, win.col0 : win.col1].copy()
    except SourceError:
        raise
    except Exception as exc:  # tệp hỏng có thể ném đủ loại lỗi từ Pillow, zstandard, struct
        raise SourceError(f"không đọc được ảnh vệ tinh ({type(exc).__name__})") from None
    raise SourceError("ảnh vệ tinh dùng kiểu nén lạ")


def _load(read: Reader, start: bytes, spans: list[tuple[int, int]]) -> list[bytes]:
    """Nội dung từng đoạn (vị trí, độ dài); đoạn gần nhau tải chung một lượt."""
    runs: list[list[int]] = []
    for offset, count in sorted(spans):
        if offset + count <= len(start):
            continue
        if runs and offset - runs[-1][1] <= _GAP_BYTES:
            runs[-1][1] = max(runs[-1][1], offset + count)
        else:
            runs.append([offset, offset + count])
    if sum(b - a for a, b in runs) > _WINDOW_MAX_BYTES:
        raise SourceError("ảnh vệ tinh vượt giới hạn dung lượng")
    parts = [(0, start)] + [(a, read(a, b)) for a, b in runs]

    def piece(offset: int, count: int) -> bytes:
        for at, blob in parts:
            if at <= offset and offset + count <= at + len(blob):
                return blob[offset - at : offset - at + count]
        raise SourceError("ảnh vệ tinh tải thiếu")

    return [piece(o, c) for o, c in spans]


def _read_tiles(read: Reader, start: bytes, tags: Any, size: int, win: Window) -> Pixels:
    t = tags[322]
    if tags[323] != t or tags.get(259) != 50000 or tags.get(317, 1) != 1 or not 0 < t <= 4096:
        raise SourceError("ảnh vệ tinh dùng kiểu nén lạ")
    across = -(-size // t)
    out = np.full(win.shape, NODATA, np.uint8)
    cells = [
        (ty, tx)
        for ty in range(win.row0 // t, -(-win.row1 // t))
        for tx in range(win.col0 // t, -(-win.col1 // t))
        if tags[325][ty * across + tx] > 0  # ô thưa: không có dữ liệu
    ]
    spans = [(tags[324][ty * across + tx], tags[325][ty * across + tx]) for ty, tx in cells]
    unzip = zstandard.ZstdDecompressor()
    for (ty, tx), blob in zip(cells, _load(read, start, spans), strict=True):
        px = np.frombuffer(unzip.decompress(blob, max_output_size=t * t), np.uint8).reshape(t, t)
        r0, r1 = max(win.row0, ty * t), min(win.row1, (ty + 1) * t)
        c0, c1 = max(win.col0, tx * t), min(win.col1, (tx + 1) * t)
        out[r0 - win.row0 : r1 - win.row0, c0 - win.col0 : c1 - win.col0] = px[
            r0 - ty * t : r1 - ty * t, c0 - tx * t : c1 - tx * t
        ]
    return out


def coarse(mask: Mask, k: int, share: float) -> Mask:
    """Gộp ``k``×``k`` điểm ảnh thành một ô; ô là ``True`` khi ít nhất ``share`` diện tích là ``True``."""
    h, w = -(-mask.shape[0] // k), -(-mask.shape[1] // k)
    full = np.zeros((h * k, w * k), np.bool_)
    full[: mask.shape[0], : mask.shape[1]] = mask
    return full.reshape(h, k, w, k).mean((1, 3)) >= share


def polygonize(mask: Mask, win: Window, *, k: int = 1) -> BaseGeometry:
    """Gộp các ô ``True`` (mỗi ô ``k`` điểm ảnh) thành đa giác giản lược tới một ô, đổi sang kinh độ, vĩ độ."""
    bands = []
    for top in range(0, mask.shape[0], _BAND_ROWS):  # từng dải để không dựng hàng triệu ô vuông cùng lúc
        rows, cols = np.nonzero(mask[top : top + _BAND_ROWS])
        if rows.size:
            rows = rows + top
            bands.append(shapely.coverage_union_all(shapely.box(cols, rows, cols + 1, rows + 1)))
    if not bands:
        return shapely.MultiPolygon()
    # các ô vuông khít nhau nên dùng phép gộp coverage: nhanh, luôn cho hình hợp lệ
    parts = shapely.get_parts(shapely.coverage_union_all(bands))
    slim = shapely.simplify(parts, 1.0, preserve_topology=True)
    # Vùng chỉ vài ô mà giản lược thì ô vuông mất một góc, thành tam giác nửa diện tích: giữ nguyên những vùng đó.
    size = shapely.area(parts)
    merged = shapely.union_all(np.where(np.abs(shapely.area(slim) - size) > 0.03 * size, parts, slim))
    west, north, m = win.origin[0], win.origin[1] + TILE_M, win.pixel_m

    def place(c: np.ndarray[Any, Any]) -> np.ndarray[Any, Any]:
        xy = np.column_stack((west + (win.col0 + c[:, 0] * k) * m, north - (win.row0 + c[:, 1] * k) * m))
        return tile_to_lonlat(win.origin, xy)

    return shapely.make_valid(shapely.transform(merged, place))
