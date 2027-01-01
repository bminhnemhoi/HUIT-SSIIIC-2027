"""Mực nền theo lớp vùng ngập hiện hành (F40 T010; AC-F40-07, AC-F40-08)."""

from __future__ import annotations

import numpy as np
import pytest

from cuunan.geo.coords import FloodLayer, FloodZone
from cuunan.sandbox.baseline import fit_baseline
from cuunan.sandbox.dataset import SandboxData
from tests.conftest import T0
from tests.sandbox_helpers import CELL, NORTH, ROWS, STREAM, WEST, grid, write_package

SOUTH = NORTH - ROWS * CELL


@pytest.fixture
def data(tmp_path) -> SandboxData:
    return SandboxData.load(write_package(tmp_path / "goi"))


def layer(west: float, east: float, version: str = "v1") -> FloodLayer:
    ring = [(west, SOUTH), (east, SOUTH), (east, NORTH), (west, NORTH), (west, SOUTH)]
    return FloodLayer([FloodZone("Z", "synthetic", None, (((ring),),))], version)


def test_baseline_fit_known_stage(data):
    # Đa giác phủ đúng các ô có HAND ≤ 120 cm: 60 ô mỗi phía của lòng sông
    got = fit_baseline(data, layer(WEST + (STREAM - 60) * CELL, WEST + (STREAM + 61) * CELL), T0)
    assert (got.stage_abs_cm, got.source, got.flood_layer_version) == (120, "lop_ngap", "v1")
    assert got.fit_iou == pytest.approx(1.0)
    assert got.trusted is True


def test_baseline_empty_layer(data):
    got = fit_baseline(data, FloodLayer([], "none"), T0)
    assert (got.stage_abs_cm, got.source, got.fit_iou, got.trusted) == (0, "chua_hieu_chinh", None, False)


def test_baseline_outside_the_model_is_not_calibrated(data):
    """Lớp ngập của địa bàn khác: không khớp được gì, không được bịa ra một mực."""
    ring = [(105.8, 21.0), (105.9, 21.0), (105.9, 21.1), (105.8, 21.0)]
    far = FloodLayer([FloodZone("Z", "synthetic", None, ((ring,),))], "ha-noi")
    assert fit_baseline(data, far, T0).source == "chua_hieu_chinh"


def test_layer_that_ignores_the_terrain_is_not_calibrated(tmp_path):
    """Vùng minh họa trùm cả đồi: chỉ số tăng tới mép thang tìm. Không được báo mực hiện tại là 15 m."""
    hills = SandboxData.load(write_package(tmp_path / "doi", hand=np.where(grid() < 0, grid(), grid() * 10)))
    got = fit_baseline(hills, layer(WEST + (STREAM + 30) * CELL, WEST + (STREAM + 200) * CELL), T0)
    assert (got.stage_abs_cm, got.source, got.trusted) == (0, "chua_hieu_chinh", False)
    assert got.flood_layer_version == "v1"
    assert got.fit_iou is not None
    assert got.fit_iou < 0.5


def test_baseline_below_threshold_is_not_trusted(data):
    """Vùng ngập nằm trên sườn, không chạm sông: chỉ số trùng khớp thấp."""
    got = fit_baseline(data, layer(WEST + (STREAM + 150) * CELL, WEST + (STREAM + 170) * CELL), T0)
    assert got.fit_iou is not None
    assert got.fit_iou < 0.5
    assert got.trusted is False
