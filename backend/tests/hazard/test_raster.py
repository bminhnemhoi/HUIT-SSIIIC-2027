"""Đọc ảnh và phép chiếu: vị trí phải đúng nguồn (1:1)."""

import numpy as np
import pytest
import shapely

from cuunan.hazard.http import SourceError
from cuunan.hazard.raster import (
    Window,
    coarse,
    polygonize,
    read_window,
    tile_origin,
    tile_to_lonlat,
    to_equi7,
    to_lonlat,
    window,
)
from tests.hazard.conftest import RIVER, WET
from tests.hazard.fakes import DONG_HOA, ORIGIN, SIZE, TILE, cog, pixel_of

# Góc ô E060N009T3 theo STAC của EODC (tải ngày 22/12/2026)
CORNERS = [
    ((108.20629642588521, 10.6163415342388), (6_000_000, 900_000)),
    ((108.49004285797156, 13.284501507644055), (6_000_000, 1_200_000)),
    ((111.07273595219769, 12.843082314365713), (6_300_000, 1_200_000)),
]


def _reader(blob: bytes, log: list[tuple[int, int]] | None = None):
    def read(a: int, b: int) -> bytes:
        if log is not None:
            log.append((a, b))
        return blob[a:b]

    return read


@pytest.mark.parametrize(("lonlat", "xy"), CORNERS)
def test_projection_matches_the_corners_published_by_the_source(lonlat, xy):
    assert to_equi7(*lonlat) == pytest.approx(xy, abs=0.01)
    assert to_lonlat(*xy) == pytest.approx(lonlat, abs=1e-7)


def test_bulk_conversion_is_within_one_metre_of_the_exact_one():
    xy = np.array(ORIGIN) + np.random.default_rng(1).random((200, 2)) * 300_000
    exact = np.array([to_lonlat(x, y) for x, y in xy])
    assert np.abs(tile_to_lonlat(ORIGIN, xy) - exact).max() * 111_320 < 1


def test_tile_name_is_validated():
    assert tile_origin(TILE) == ORIGIN
    with pytest.raises(SourceError):
        tile_origin("AF020M_E060N009T3")


def test_window_reads_only_the_needed_part_of_the_file(rasters):
    win = window(ORIGIN, DONG_HOA, 20)
    assert win is not None
    log: list[tuple[int, int]] = []
    px = read_window(_reader(rasters["moi_flood.tif"], log), win)
    row, col = pixel_of(*WET)
    assert px[row - win.row0, col - win.col0] == 1
    assert px[row - win.row0 - 200, col - win.col0] == 0
    assert log[0] == (0, 32 * 1024)


def test_strip_layout_of_the_water_mask_is_read(rasters):
    row, col = pixel_of(*RIVER)
    win = Window(ORIGIN, 20, row - 50, row + 50, col - 50, col + 50)
    px = read_window(_reader(rasters["water.tif"]), win, head=160 * 1024)
    assert px.shape == (100, 100)
    assert px[50, 50] == 1
    assert px[0, 0] == 0


@pytest.mark.parametrize("blob", [b"", b"khong phai tiff", b"II*\0" + b"\xff" * 400])
def test_broken_files_are_a_source_error(blob):
    with pytest.raises(SourceError):
        read_window(_reader(blob), Window(ORIGIN, 20, 0, 10, 0, 10))


def test_truncated_download_is_a_source_error():
    px = np.full((SIZE, SIZE), 255, np.uint8)
    px[:512, :512] = np.random.default_rng(0).integers(0, 2, (512, 512))
    blob = cog(px)
    with pytest.raises(SourceError):
        read_window(_reader(blob[:-1000]), Window(ORIGIN, 20, 0, 10, 0, 10))


def test_polygon_lands_on_the_right_place_and_keeps_holes():
    row, col = pixel_of(*WET)
    win = Window(ORIGIN, 20, row - 50, row + 50, col - 50, col + 50)
    mask = np.zeros(win.shape, np.bool_)
    mask[30:70, 30:70] = True
    mask[45:55, 45:55] = False
    geom = polygonize(mask, win)
    assert not geom.contains(shapely.Point(*WET))  # lỗ giữa vùng ngập
    assert shapely.convex_hull(geom).contains(shapely.Point(*WET))
    west, south, east, north = geom.bounds
    assert (north - south) * 110_600 == pytest.approx(800, abs=150)  # ô hơi xoay so với kinh tuyến
    assert (east - west) * 111_320 * np.cos(np.radians(12.985)) == pytest.approx(800, abs=150)


@pytest.mark.parametrize("cells", [(1, 1), (1, 2), (2, 2)])
def test_small_flood_keeps_its_whole_area(cells):
    row, col = pixel_of(*WET)
    win = Window(ORIGIN, 20, row - 50, row + 50, col - 50, col + 50)
    small, big = np.zeros(win.shape, np.bool_), np.zeros(win.shape, np.bool_)
    small[40 : 40 + cells[0], 40 : 40 + cells[1]] = True
    big[30:70, 30:70] = True
    each = polygonize(big, win).area / 1600
    # một ô nhỏ phải rộng bằng một ô trong vùng lớn, không mất góc thành tam giác
    assert polygonize(small, win).area == pytest.approx(cells[0] * cells[1] * each, rel=0.03)


def test_coarse_cell_needs_enough_share():
    mask = np.zeros((20, 25), np.bool_)
    mask[:10, :8] = True  # 80% của ô đầu
    mask[:10, 10:17] = True  # 70% của ô thứ hai
    assert coarse(mask, 10, 0.8).tolist() == [[True, False, False], [False, False, False]]
