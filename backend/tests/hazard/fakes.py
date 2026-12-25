"""Nguồn thiên tai giả cho kiểm thử: GeoTIFF tổng hợp đúng bố cục của GFM và máy chủ HTTP giả."""

from __future__ import annotations

import io
import json
import struct
from collections.abc import Callable
from datetime import UTC, datetime, timedelta

import httpx
import numpy as np
import zstandard
from PIL import Image

from cuunan.hazard.raster import PIXEL_M, TILE_M, to_equi7

NOW = datetime(2026, 12, 22, 14, 5, tzinfo=UTC)
DONG_HOA = (109.2, 12.85, 109.42, 13.12)
TILE = "AS020M_E060N009T3"
ORIGIN = (6_000_000, 900_000)
SIZE = TILE_M // PIXEL_M
T = 512


def pixel_of(lon: float, lat: float) -> tuple[int, int]:
    """(hàng, cột) điểm ảnh 20 m của một tọa độ trong ô ``TILE``."""
    x, y = to_equi7(lon, lat)
    return int((ORIGIN[1] + TILE_M - y) // PIXEL_M), int((x - ORIGIN[0]) // PIXEL_M)


def _tiff(width: int, tags: list[tuple[int, int, list[int]]], blobs: list[bytes], off_tag: int) -> bytes:
    """TIFF một mức; bảng thẻ ở đầu tệp như COG. ``tags``: (mã, kiểu, giá trị); bảng vị trí điền sau."""
    head = 8 + 2 + 12 * len(tags) + 4
    extra = {k: struct.pack(f"<{len(v)}{'I' if t == 4 else 'H'}", *v) for k, t, v in tags}
    pos, where = head, {}
    for k, raw in extra.items():
        if len(raw) > 4:
            where[k] = pos
            pos += len(raw)
    offsets = []
    for b in blobs:
        offsets.append(pos if b else 0)
        pos += len(b)
    extra[off_tag] = struct.pack(f"<{len(offsets)}I", *offsets)
    ifd = b"".join(
        struct.pack("<HHI", k, t, len(v))
        + (struct.pack("<I", where[k]) if k in where else extra[k].ljust(4, b"\0"))
        for k, t, v in tags
    )
    body = b"".join(raw for k, raw in extra.items() if k in where)
    return struct.pack("<2sHIH", b"II", 42, 8, len(tags)) + ifd + bytes(4) + body + b"".join(blobs)


def cog(pixels: np.ndarray) -> bytes:
    """Ảnh 15000×15000 dạng ô 512, nén zstd; ô toàn 255 để trống."""
    n = -(-SIZE // T)
    zip_ = zstandard.ZstdCompressor()
    blobs = []
    for ty in range(n):
        for tx in range(n):
            part = np.full((T, T), 255, np.uint8)
            src = pixels[ty * T : (ty + 1) * T, tx * T : (tx + 1) * T]
            part[: src.shape[0], : src.shape[1]] = src
            blobs.append(b"" if (part == 255).all() else zip_.compress(part.tobytes()))
    counts = [len(b) for b in blobs]
    tags = [
        (256, 4, [SIZE]),
        (257, 4, [SIZE]),
        (258, 3, [8]),
        (259, 3, [50000]),
        (262, 3, [1]),
        (277, 3, [1]),
    ]
    tags += [(322, 3, [T]), (323, 3, [T]), (324, 4, [0] * len(blobs)), (325, 4, counts)]
    return _tiff(SIZE, tags, blobs, 324)


def water_tiff(rows: dict[int, np.ndarray]) -> bytes:
    """Mặt nạ nước nền: mỗi hàng một dải LZW, như tệp thật."""

    def lzw(row: np.ndarray) -> bytes:
        buf = io.BytesIO()
        Image.fromarray(row.reshape(1, -1)).save(buf, "TIFF", compression="tiff_lzw")
        with Image.open(io.BytesIO(buf.getvalue())) as im:
            tags = im.tag_v2  # pyright: ignore[reportAttributeAccessIssue]
            at, count = tags[273][0], tags[279][0]
        return buf.getvalue()[at : at + count]

    dry = lzw(np.zeros(SIZE, np.uint8))
    blobs = [lzw(rows[r]) if r in rows else dry for r in range(SIZE)]
    tags = [(256, 4, [SIZE]), (257, 4, [SIZE]), (258, 3, [8]), (259, 3, [5]), (262, 3, [1])]
    tags += [(273, 4, [0] * SIZE), (277, 3, [1]), (278, 3, [1]), (279, 4, [len(b) for b in blobs])]
    return _tiff(SIZE, tags, blobs, 273)


def scene(name: str, at: datetime) -> dict:
    base = "https://data.eodc.eu/x"
    return {
        "id": name,
        "properties": {"datetime": f"{at:%Y-%m-%dT%H:%M:%SZ}", "Equi7Tile": TILE},
        "assets": {
            "ensemble_flood_extent": {"href": f"{base}/{name}_flood.tif"},
            "exclusion_mask": {"href": f"{base}/{name}_excl.tif"},
            "reference_water_mask": {"href": f"{base}/water.tif"},
        },
    }


def tc_event(name: str, lon: float, lat: float, *, current: bool, todate: datetime) -> dict:
    return {
        "type": "Feature",
        "geometry": {"type": "Point", "coordinates": [lon, lat]},
        "properties": {
            "eventtype": "TC",
            "eventid": 1,
            "episodeid": 2,
            "eventname": name,
            "name": f"Tropical Cyclone {name}",
            "iscurrent": "true" if current else "false",
            "fromdate": f"{todate - timedelta(days=2):%Y-%m-%dT%H:%M:%S}",
            "todate": f"{todate:%Y-%m-%dT%H:%M:%S}",
            "severitydata": {"severity": 120.37, "severityunit": "km/h"},
        },
    }


GONE = tc_event("CU-26", 80.0, 15.0, current=False, todate=NOW - timedelta(days=40))


class FakeSources:
    """Bốn nguồn giả. ``down``: tên máy chủ đang hỏng. ``calls``: máy chủ của từng yêu cầu."""

    def __init__(self) -> None:
        self.calls: list[str] = []
        self.requests: list[httpx.Request] = []
        self.down: set[str] = set()
        self.scenes: list[dict] = []
        self.files: dict[str, bytes] = {}
        self.events: list[dict] = [GONE]
        self.track: dict | None = None
        self.river: float | None = 50.0
        self.rain: Callable[[int], float | None] = lambda hour: 1.0

    def transport(self) -> httpx.MockTransport:
        return httpx.MockTransport(self)

    def __call__(self, request: httpx.Request) -> httpx.Response:
        host = request.url.host
        self.calls.append(host)
        self.requests.append(request)
        if host in self.down:
            return httpx.Response(503)
        if host == "stac.eodc.eu":
            return httpx.Response(200, json={"features": self.scenes, "links": []})
        if host == "data.eodc.eu":
            blob = self.files[request.url.path.rsplit("/", 1)[-1]]
            a, b = request.headers["Range"].removeprefix("bytes=").split("-")
            return httpx.Response(206, content=blob[int(a) : int(b) + 1])
        if host == "www.gdacs.org":
            if "getgeometry" in request.url.path:
                return httpx.Response(200, json=self.track) if self.track else httpx.Response(500)
            return httpx.Response(200, json={"features": self.events})
        return httpx.Response(200, content=json.dumps(self._meteo(request.url.params, host)))

    def _meteo(self, q: httpx.QueryParams, host: str) -> list[dict] | dict:
        lats, lons = q["latitude"].split(","), q["longitude"].split(",")
        rows = []
        for lat, lon in zip(lats, lons, strict=True):
            row: dict = {"latitude": float(lat), "longitude": float(lon)}
            if host.startswith("flood"):
                row["daily_units"] = {"river_discharge": "m³/s"}
                row["daily"] = {
                    "time": ["2026-12-22", "2026-12-23"],
                    "river_discharge": [self.river, self.river],
                }
            else:
                t0, t1 = (datetime.fromisoformat(q[k]) for k in ("start_hour", "end_hour"))
                times = [t0 + timedelta(hours=i) for i in range(int((t1 - t0).total_seconds() // 3600) + 1)]
                row["hourly_units"] = {"precipitation": "mm"}
                row["hourly"] = {
                    "time": [f"{t:%Y-%m-%dT%H:%M}" for t in times],
                    "precipitation": [self.rain(i) for i in range(len(times))],
                }
            rows.append(row)
        return rows if len(rows) > 1 else rows[0]
