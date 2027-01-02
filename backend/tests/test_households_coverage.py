"""F38 US5: độ phủ đứng cạnh thước đo chính (AC-F38-05, AC-F38-16, AC-F38-17; research.md R-06)."""

from __future__ import annotations

from cuunan.domain.households import HouseholdState, StatusSource
from cuunan.geo.coords import FloodLayer, FloodZone
from tests.conftest import T0
from tests.test_household_review import hh, load

S = HouseholdState
KNOWN = [S.DA_SO_TAN, S.O_LAI_AN_TOAN, S.DA_KIEM_TRA]
SOURCE = {
    S.DA_SO_TAN: StatusSource.DIEM_SO_TAN,
    S.O_LAI_AN_TOAN: StatusSource.TO_TRUONG,
    S.DA_KIEM_TRA: StatusSource.CAN_BO,
}


def _grid(prefix: str, n: int, lat0: float, lon0: float):
    return [hh(f"{prefix}-{i:03d}", at=(lat0 + (i // 10) * 0.004, lon0 + (i % 10) * 0.006)) for i in range(n)]


def test_coverage_counts_known_over_in_flood(center, clock):
    svc = load(center, *_grid("V", 100, 12.865, 109.225), *_grid("N", 5, 13.2, 109.5))
    for i in range(60):
        state = KNOWN[i % 3]
        svc.record_status(f"V-{i:03d}", state, SOURCE[state], "truc-xa", T0)
    cov = svc.coverage()
    assert (cov.known, cov.in_flood, cov.ratio) == (60, 100, 0.6)
    assert cov.computed_at == clock()
    assert cov.label_vi == "60% (60/100 hộ trong vùng ngập đã rõ tình trạng)"
    assert cov.has_registry


def test_coverage_recomputes_on_flood_change(center):
    inside = _grid("V", 10, 12.87, 109.23)
    beyond = _grid("M", 6, 12.95, 109.23)  # bắc ranh vùng ngập của đồ gá (12.92)
    svc = load(center, *inside, *beyond)
    for h in inside[:5]:
        svc.record_status(h.household_id, S.DA_SO_TAN, StatusSource.DIEM_SO_TAN, "truc-xa", T0)
    before = svc.coverage()
    assert (before.known, before.in_flood) == (5, 10)
    # Lớp ngập mở rộng lên phía bắc tới vĩ 13.00
    ring = ((109.22, 12.86), (109.30, 12.86), (109.30, 13.00), (109.22, 13.00), (109.22, 12.86))
    center.flood = FloodLayer([FloodZone("Z-RONG", "tong_hop", None, ((ring,),))], "mo-rong:1")
    after = svc.coverage()
    assert after.in_flood == 16
    assert after.known == 5
    assert after.ratio is not None
    assert after.ratio <= 1
    assert after.flood_layer_version == "mo-rong:1" != before.flood_layer_version
    new_rows = {r.household_id: r.state for r in svc.review_queue()}
    assert {h.household_id for h in beyond} <= set(
        new_rows
    )  # hộ mới vào vùng ở "chưa rõ", có trong hàng rà soát
    assert {new_rows[h.household_id] for h in beyond} == {"chua_ro"}


def test_coverage_without_registry(center):
    cov = center.households.coverage()
    assert cov.has_registry is False
    assert cov.ratio is None
    assert cov.label_vi == "Chưa có sổ hộ"
    svc = load(center, hh("N-1", at=(13.2, 109.5)))  # có sổ nhưng không hộ nào trong vùng ngập
    cov = svc.coverage()
    assert (cov.has_registry, cov.ratio, cov.in_flood) == (True, None, 0)
    assert cov.label_vi == "Chưa có hộ nào trong vùng ngập"
