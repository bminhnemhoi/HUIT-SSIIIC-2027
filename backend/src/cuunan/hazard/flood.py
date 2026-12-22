"""Vùng ngập quan sát từ vệ tinh Sentinel-1: Copernicus Global Flood Monitoring (GFM), qua STAC của EODC.

Mỗi điểm ảnh lấy theo lượt chụp MỚI NHẤT đi qua nó. Điểm nằm trong ``exclusion_mask`` là radar không nhìn được (rừng, phố,
sườn dốc): không đưa vào ``coverage``, nên bản đồ không được vẽ là khô. ``reference_water_mask`` (nước thường xuyên và nước
theo mùa) được trừ lại ở khung nhỏ; bản cả nước dựa vào phép trừ sẵn của sản phẩm (PDD v4.0 mục 4.2).
"""

from __future__ import annotations

import logging
import re
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry

from cuunan.hazard.frames import NATIONAL_FLOOD, BBox, Frame
from cuunan.hazard.http import Fetcher, SourceError
from cuunan.hazard.models import (
    CoverageCollection,
    CoverageFeature,
    CoverageProperties,
    FloodCollection,
    FloodFeature,
    FloodProperties,
    MultiPolygonGeometry,
)
from cuunan.hazard.raster import (
    HEAD_BYTES,
    NODATA,
    Mask,
    Pixels,
    Window,
    coarse,
    polygonize,
    read_window,
    tile_origin,
    window,
)

log = logging.getLogger(__name__)
SOURCE = "Copernicus GFM (vệ tinh Sentinel-1)"
STAC_URL = "https://stac.eodc.eu/api/v1/search"
LOOKBACK_DAYS = 12  # một chu kỳ lặp của Sentinel-1
MAX_PAGES = 5
MAX_SCENES_PER_TILE = 24
AREA_PIXEL_M, NATIONAL_PIXEL_M = 20, 160
_WATER_HEAD_BYTES = 160 * 1024  # mặt nạ nước có bảng 15000 hàng ở đầu tệp
# Mặt nạ loại trừ lốm đốm tới từng điểm ảnh, nên vùng quan sát vẽ theo ô 10×10 điểm ảnh (200 m; bản cả nước 1,6 km):
# ô được tính là đã quan sát khi vệ tinh nhìn rõ ít nhất 80% diện tích.
COVERAGE_PIXELS, COVERAGE_SHARE = 10, 0.8
_FLOOD, _EXCLUDED, _WATER = "ensemble_flood_extent", "exclusion_mask", "reference_water_mask"


def _decimals(resolution_m: int) -> int:
    """Số lẻ của tọa độ: 5 (khoảng 1 m) cho khung nhỏ, 4 (khoảng 11 m) cho bản cả nước."""
    return 4 if resolution_m in (NATIONAL_PIXEL_M, NATIONAL_PIXEL_M * COVERAGE_PIXELS) else 5


@dataclass(frozen=True, slots=True)
class Scene:
    at: datetime
    tile: str
    flood: str
    excluded: str
    water: str


@dataclass(frozen=True, slots=True)
class Pass:
    """Phần của một lượt chụp còn là mới nhất trong một ô."""

    at: datetime
    seen: BaseGeometry
    flooded: BaseGeometry


def _scene(item: Any) -> Scene:
    try:
        props, assets = item["properties"], item["assets"]
        at = datetime.fromisoformat(props["datetime"])
        if at.tzinfo is None:
            raise ValueError
        return Scene(at, props["Equi7Tile"], *(assets[k]["href"] for k in (_FLOOD, _EXCLUDED, _WATER)))
    except (KeyError, TypeError, ValueError):
        raise SourceError("danh mục ảnh vệ tinh sai định dạng") from None


def search(fetcher: Fetcher, bbox: BBox, now: datetime) -> list[Scene]:
    fields = ["id", "properties.datetime", "properties.Equi7Tile"]
    fields += [f"assets.{k}.href" for k in (_FLOOD, _EXCLUDED, _WATER)]
    params = {
        "collections": "GFM",
        "bbox": ",".join(f"{v:g}" for v in bbox),
        "datetime": f"{now - timedelta(days=LOOKBACK_DAYS):%Y-%m-%dT%H:%M:%SZ}/{now:%Y-%m-%dT%H:%M:%SZ}",
        "limit": "200",
        "fields": ",".join(fields),
    }
    scenes: list[Scene] = []
    for _ in range(MAX_PAGES):
        page = fetcher.get_json(STAC_URL, params)
        if not isinstance(page, dict) or not isinstance(page.get("features"), list):
            raise SourceError("danh mục ảnh vệ tinh sai định dạng")
        scenes += [_scene(i) for i in page["features"]]
        links = page.get("links") or []
        href = next((str(k.get("href")) for k in links if isinstance(k, dict) and k.get("rel") == "next"), "")
        token = re.search(r"[?&]token=([^&]+)", href)
        if token is None:
            break
        params["token"] = token[1].replace("%3A", ":")
    return sorted(scenes, key=lambda s: s.at, reverse=True)


class _TileJob:
    def __init__(self, fetcher: Fetcher, bbox: BBox, pixel_m: int) -> None:
        self.fetcher, self.bbox, self.pixel_m = fetcher, bbox, pixel_m

    def _read(self, url: str, win: Window, head: int = HEAD_BYTES) -> Pixels:
        def part(a: int, b: int) -> bytes:
            return self.fetcher.get(url, max_bytes=b - a, byte_range=(a, b))

        return read_window(part, win, head=head)

    def run(self, scenes: list[Scene]) -> tuple[list[Pass], int, int]:
        """(các lượt chụp có ích, số ảnh đã thử, số ảnh lỗi) của một ô 300 km."""
        origin = tile_origin(scenes[0].tile)
        win = window(origin, self.bbox, self.pixel_m)
        if win is None:
            return [], 0, 0
        frame = shapely.box(*self.bbox)
        todo: Mask = np.ones(win.shape, np.bool_)
        passes: list[Pass] = []
        tried = failed = 0
        for scene in scenes[:MAX_SCENES_PER_TILE]:
            if not todo.any():
                break
            tried += 1
            try:
                flood = self._read(scene.flood, win)
                fresh = todo & (flood != NODATA)
                if not fresh.any():
                    continue  # vệt chụp không đi qua khung
                seen = fresh & (self._read(scene.excluded, win) == 0)
                wet = seen & (flood == 1)
                if self.pixel_m == AREA_PIXEL_M and wet.any():
                    wet &= self._read(scene.water, win, _WATER_HEAD_BYTES) == 0
            except SourceError as exc:
                failed += 1
                log.warning("bỏ qua một ảnh vệ tinh: %s", exc)
                continue
            todo &= ~fresh
            k = COVERAGE_PIXELS
            cover = coarse(seen, k, COVERAGE_SHARE) | coarse(wet, k, 1 / k**2)
            passes.append(
                Pass(
                    scene.at,
                    shapely.intersection(polygonize(cover, win, k=k), frame),
                    shapely.intersection(polygonize(wet, win), frame),
                )
            )
        return passes, tried, failed


def multipolygon(geom: BaseGeometry, decimals: int) -> MultiPolygonGeometry | None:
    """Chỉ giữ phần diện tích; ``None`` khi rỗng."""
    grid = shapely.set_precision(geom, 10**-decimals)
    polys = [
        p for p in shapely.get_parts(shapely.get_parts(grid)) if p.geom_type == "Polygon" and not p.is_empty
    ]
    if not polys:
        return None
    ring = lambda r: [(round(x, decimals), round(y, decimals)) for x, y in r.coords]  # noqa: E731
    return MultiPolygonGeometry(
        coordinates=[[ring(p.exterior), *(ring(i) for i in p.interiors)] for p in polys]
    )


def area_ha(geom: BaseGeometry) -> float:
    """Diện tích gần đúng (sai dưới 1%): độ → km theo vĩ độ của tâm từng mảnh."""
    parts = shapely.get_parts(shapely.get_parts(geom))
    if parts.size == 0:
        return 0.0
    lat = np.radians(shapely.get_y(shapely.centroid(parts)))
    return round(float(np.sum(shapely.area(parts) * np.cos(lat)) * 111.32 * 110.6 * 100), 1)


def collections(passes: list[Pass], pixel_m: int) -> tuple[CoverageCollection | None, FloodCollection | None]:
    decimals = _decimals(pixel_m)
    by_time: dict[datetime, list[Pass]] = defaultdict(list)
    for p in passes:
        by_time[p.at].append(p)
    seen, flooded = [], []
    for at in sorted(by_time, reverse=True):
        group = by_time[at]
        cover = multipolygon(shapely.union_all([p.seen for p in group]), decimals)
        wet = shapely.union_all([p.flooded for p in group])
        if cover is None:
            continue
        seen.append(
            CoverageFeature(
                geometry=cover,
                properties=CoverageProperties(observed_at=at, resolution_m=pixel_m * COVERAGE_PIXELS),
            )
        )
        shape = multipolygon(wet, decimals)
        if shape is not None:
            props = FloodProperties(observed_at=at, resolution_m=pixel_m, area_ha=area_ha(wet))
            flooded.append(FloodFeature(geometry=shape, properties=props))
    if not seen:
        return None, None
    return CoverageCollection(features=seen), FloodCollection(features=flooded)


def fetch(
    fetcher: Fetcher, frame: Frame, now: datetime
) -> tuple[CoverageCollection | None, FloodCollection | None]:
    """``(None, None)`` khi nguồn trả lời được nhưng không ảnh nào nhìn thấy khung này."""
    bbox = NATIONAL_FLOOD if frame.national else frame.bbox
    pixel_m = NATIONAL_PIXEL_M if frame.national else AREA_PIXEL_M
    tiles: dict[str, list[Scene]] = defaultdict(list)
    for scene in search(fetcher, bbox, now):
        tiles[scene.tile].append(scene)
    job = _TileJob(fetcher, bbox, pixel_m)
    with ThreadPoolExecutor(max_workers=6 if frame.national else 2) as pool:
        results = list(pool.map(job.run, tiles.values()))
    tried, failed = sum(r[1] for r in results), sum(r[2] for r in results)
    if failed * 3 > tried:  # mất quá nhiều ảnh: giữ bản đệm cũ còn hơn thay bằng bản thủng
        raise SourceError(f"không đọc được {failed}/{tried} ảnh vệ tinh")
    return collections([p for r in results for p in r[0]], pixel_m)


def clip(
    coverage: CoverageCollection, data: FloodCollection, bbox: BBox
) -> tuple[CoverageCollection | None, FloodCollection | None]:
    """Cắt theo khung đang xem. Khung không có chỗ nào được quan sát thì trả ``(None, None)``."""
    w, s, e, n = NATIONAL_FLOOD
    if bbox[0] <= w and bbox[1] <= s and bbox[2] >= e and bbox[3] >= n:
        return coverage, data  # xem cả nước: không có gì phải cắt
    box = shapely.box(*bbox)

    def cut(geom: MultiPolygonGeometry) -> BaseGeometry:
        shape: BaseGeometry = shapely.multipolygons(
            [shapely.Polygon(rings[0], rings[1:]) for rings in geom.coordinates]
        )
        return shapely.intersection(shapely.make_valid(shape), box)

    seen, flooded = [], []
    for f in coverage.features:
        shape = multipolygon(cut(f.geometry), _decimals(f.properties.resolution_m))
        if shape is not None:
            seen.append(CoverageFeature(geometry=shape, properties=f.properties))
    for f in data.features:
        part = cut(f.geometry)
        shape = multipolygon(part, _decimals(f.properties.resolution_m))
        if shape is not None:
            props = f.properties.model_copy(update={"area_ha": area_ha(part)})
            flooded.append(FloodFeature(geometry=shape, properties=props))
    if not seen:
        return None, None
    return CoverageCollection(features=seen), FloodCollection(features=flooded)
