"""Bộ tính của sa bàn (F40 T008, T009, T028, T029): gán HAND cho hộ, tính bao hàm theo mực, khoảng sai số."""

from __future__ import annotations

import itertools

import pytest

from cuunan.domain.households import HouseholdState
from cuunan.geo.grid import cell_id, cell_of
from cuunan.sandbox.dataset import SandboxData, SandboxDataError
from cuunan.sandbox.engine import Curves, depth_class, locate, stage_result
from cuunan.sandbox.models import StageBaseline
from tests.conftest import T0
from tests.sandbox_helpers import CELL, NODATA, ROWS, WEST, at, grid, write_package
from tests.test_household_review import hh

GROUND = StageBaseline(stage_abs_cm=100, source="chua_hieu_chinh", trusted=False, computed_at=T0)
CELLS = {cell_of(*at(cm)): 40 for cm in (0, 100, 200, 300, 400)}
UNKNOWN = HouseholdState.CHUA_RO
HOMES = [
    hh("H000", at=at(0)),
    hh("H100", at=at(100), vulnerable=["nguoi_gia"], single_storey=True),
    hh("H120", at=at(120), cannot_self_move=True),
    hh("H250", at=at(250), single_storey=True),
    hh("H400", at=at(400), location_resolution="thon"),
    hh("NGOAI", at=(13.2, 109.5)),
    hh("TRONG", at=(12.89, WEST + CELL)),
]


@pytest.fixture
def data(tmp_path) -> SandboxData:
    return SandboxData.load(write_package(tmp_path / "goi"))


def homes(data):
    return [locate(data, h, UNKNOWN) for h in HOMES]


def result(data, delta_cm: int, registry=HOMES, baseline=GROUND):
    located = [locate(data, h, UNKNOWN) for h in registry]
    return stage_result(data, Curves.compute(data, CELLS), baseline, located, delta_cm)


def test_household_hand_matches_grid(data):
    got = {h.household.household_id: (h.hand_cm, h.method) for h in homes(data)}
    assert got == {
        "H000": (0, "nha"),
        "H100": (100, "nha"),
        "H120": (120, "nha"),
        "H250": (250, "nha"),
        "H400": (400, "tam_thon"),
        "NGOAI": (None, "ngoai_khu_vuc"),
        "TRONG": (None, "thieu_du_lieu"),
    }


def test_stage_monotone(data):
    """AC-F40-02: mọi cặp mực thấp hơn, cao hơn trên lưới 0–600 cm: tập nhà bao hàm, các số không giảm."""
    curves, located = Curves.compute(data, CELLS), homes(data)
    zero = GROUND.model_copy(update={"stage_abs_cm": 0})
    rows = []
    for stage in range(0, 601, 10):
        base = zero.model_copy(update={"stage_abs_cm": stage})
        r = stage_result(data, curves, base, located, 0)
        wet = {h.household.household_id for h in located if h.hand_cm is not None and h.hand_cm <= stage}
        assert r.households is not None
        assert r.households.mid == len(wet)
        rows.append((wet, r.area_km2.mid, r.roofs_est.mid, r.households.mid))
    for lower, higher in itertools.pairwise(rows):
        assert lower[0] <= higher[0]
        assert all(a <= b for a, b in zip(lower[1:], higher[1:], strict=True))
    assert rows[-1][0] == {"H000", "H100", "H120", "H250", "H400"}


def test_stage_result_has_all_counts(data):
    r = result(data, 150)  # mực 250 cm
    assert (r.stage_abs_cm, r.delta_cm, r.label) == (250, 150, "mo_phong_uoc_tinh")
    assert r.households is not None
    assert r.vulnerable_households is not None
    assert r.roof_risk_houses is not None
    assert r.households.mid == 4
    assert r.vulnerable_households.mid == 2
    assert r.roof_risk_houses.mid == 1  # H100: một tầng, sâu 150 cm; H250 một tầng nhưng mới chạm nước
    assert r.unknown_households == 4
    assert r.outside_model == 2
    # 126 ô mỗi phía sông có HAND ≤ 250, cả lòng sông, trên mọi hàng
    assert r.area_km2.mid == pytest.approx(ROWS * 251 * (CELL * 111.32) ** 2 * 0.975, rel=0.01)
    assert 0 < r.roofs_est.mid < sum(CELLS.values())
    assert r.dataset_version == data.dataset.version


def test_band_uses_vertical_error(data):
    """AC-F40-11: thấp ở mực − 150 cm, cao ở mực + 150 cm; làm tròn xuống bước 10 và kẹp ở 0."""
    r = result(data, 0)  # mực 100, khoảng −50 → 0 và 250
    assert r.households is not None
    assert (r.households.low, r.households.mid, r.households.high) == (1, 2, 4)
    curves = Curves.compute(data, CELLS)
    assert (r.area_km2.low, r.area_km2.high) == (curves.area_km2[0], curves.area_km2[25])


def test_no_registry_keeps_area_and_roofs(data):
    """AC-F40-14: chưa có sổ hộ thì không ghi "0 hộ", vẫn có diện tích và số nóc nhà theo ô."""
    r = result(data, 50, registry=[])
    assert r.households is None
    assert r.vulnerable_households is None
    assert r.roof_risk_houses is None
    assert r.unknown_households is None
    assert r.area_km2.mid > 0
    assert r.roofs_est.mid > 0


def test_roofs_follow_the_share_of_the_cell_under_water(data):
    lat, lon = at(300)
    curves = Curves.compute(data, {cell_of(lat, lon): 100})
    assert parse(cell_id(cell_of(lat, lon)))
    assert curves.roofs_est[0] == 0
    assert curves.roofs_est[-1] == pytest.approx(100)
    half = next(v for v in curves.roofs_est if v > 0)
    assert 0 < half < 100


def parse(value: str) -> bool:
    return value.startswith("g200:")


@pytest.mark.parametrize(
    ("depth", "name"),
    [(0, "duoi_0_5m"), (49, "duoi_0_5m"), (50, "0_5_1m"), (100, "1_2m"), (199, "1_2m"), (200, "tren_2m")],
)
def test_depth_classes_share_names_with_the_flood_layer(depth, name):
    assert depth_class(depth) == name


def test_broken_packages_are_refused(tmp_path):
    with pytest.raises(SandboxDataError, match="chưa có dữ liệu sa bàn"):
        SandboxData.load(tmp_path / "khong-co")
    folder = write_package(tmp_path / "goi")
    data = bytearray((folder / "hand_cm.npy").read_bytes())
    data[-1] ^= 1
    (folder / "hand_cm.npy").write_bytes(data)
    with pytest.raises(SandboxDataError, match="mã kiểm"):
        SandboxData.load(folder)
    write_package(tmp_path / "khac", hand=grid()[:10])
    (tmp_path / "khac" / "hand_transform.json").write_text("{", encoding="utf-8")
    with pytest.raises(SandboxDataError):
        SandboxData.load(tmp_path / "khac")
    assert NODATA == -32768
