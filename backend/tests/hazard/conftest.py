from __future__ import annotations

from collections.abc import Callable, Iterator
from datetime import datetime, timedelta

import numpy as np
import pytest

from cuunan.config import OperatingMode
from cuunan.hazard.service import HazardService
from tests.hazard.fakes import NOW, SIZE, FakeSources, cog, pixel_of, scene, water_tiff

WET, HIDDEN, RIVER = (109.33, 12.985), (109.36, 12.985), (109.30, 12.985)


def _box(center: tuple[float, float], r: int) -> tuple[slice, slice]:
    row, col = pixel_of(*center)
    return slice(row - r, row + r), slice(col - r, col + r)


@pytest.fixture(scope="session")
def rasters() -> dict[str, bytes]:
    """Một lượt chụp phủ cả khung: ngập quanh WET; quanh RIVER là nước thường xuyên; quanh HIDDEN radar không nhìn được."""
    flood = np.full((SIZE, SIZE), 255, np.uint8)
    flood[:2600, 2900:6200] = 0
    flood[_box(WET, 25)] = 1
    flood[_box(RIVER, 25)] = 1
    excluded = np.where(flood == 255, 255, 0).astype(np.uint8)
    excluded[_box(HIDDEN, 40)] = 1
    rows = {}
    rs, cs = _box(RIVER, 30)
    for r in range(rs.start, rs.stop):
        rows[r] = np.zeros(SIZE, np.uint8)
        rows[r][cs] = 1
    empty = np.full((SIZE, SIZE), 255, np.uint8)
    return {
        "moi_flood.tif": cog(flood),
        "moi_excl.tif": cog(excluded),
        "lech_flood.tif": cog(empty),
        "lech_excl.tif": cog(empty),
        "water.tif": water_tiff(rows),
    }


@pytest.fixture
def sources(rasters: dict[str, bytes]) -> FakeSources:
    fake = FakeSources()
    fake.files = rasters
    fake.scenes = [scene("moi", NOW - timedelta(days=5)), scene("lech", NOW - timedelta(days=1))]
    return fake


class Clock:
    def __init__(self) -> None:
        self.t = NOW

    def __call__(self) -> datetime:
        return self.t


@pytest.fixture
def wall() -> Clock:
    return Clock()


@pytest.fixture
def make(settings, sources, wall) -> Iterator[Callable[..., HazardService]]:
    """Dựng dịch vụ với nguồn giả; ``mode`` là danh sách một phần tử để đổi chế độ giữa chừng."""
    built = []

    def _make(mode: list[OperatingMode] | None = None, **update: object) -> HazardService:
        current = mode if mode is not None else [OperatingMode.ONLINE]
        s = settings.model_copy(update=update)
        service = HazardService(s, lambda: current[0], transport=sources.transport(), clock=wall)
        built.append(service)
        return service

    yield _make
    for service in built:
        service.wait()
