"""F38 T050, SC-005: hàng rà soát, độ phủ và tầng vùng cho 2.000 hộ và 500 ô trong ≤ 1 giây [Mục tiêu].

In số đo (``-s``) để ghi vào research.md kèm mã commit. Dữ liệu tổng hợp tất định, trong vùng ngập của đồ gá."""

from __future__ import annotations

import random
import time

from cuunan.domain.households import HouseholdState, StatusSource
from cuunan.geo.grid import cell_id, cell_of
from tests.test_household_review import hh

LIMIT_S = 1.0  # [Mục tiêu] SC-005


def test_review_coverage_silence_under_1s(center, clock):
    rng = random.Random(38)
    households = [
        hh(
            f"P-{i:04d}",
            at=(rng.uniform(12.861, 12.919), rng.uniform(109.221, 109.299)),
            members=rng.randint(1, 7),
        )
        for i in range(2000)
    ]
    center.households.load(households)
    for h in households[::3]:
        center.households.record_status(
            h.household_id, HouseholdState.MAT_LIEN_LAC, StatusSource.CAN_BO, "x", clock()
        )
    cells: dict[str, int] = {}
    while len(cells) < 500:
        cells[cell_id(cell_of(rng.uniform(12.861, 12.919), rng.uniform(109.221, 109.299)))] = rng.randint(
            5, 60
        )
    center.silence.load_cells(cells, source="tong_hop")
    timings = {}
    for name, run in (
        ("hang_ra_soat", center.households.review_queue),
        ("do_phu", center.households.coverage),
        ("tang_vung", center.silence.cells),
    ):
        t = time.perf_counter()
        run()
        timings[name] = time.perf_counter() - t
    total = sum(timings.values())
    print(
        "SC-005: 2000 hộ, 500 ô: "
        + ", ".join(f"{k} {v * 1000:.0f} ms" for k, v in timings.items())
        + f"; tổng {total * 1000:.0f} ms"
    )
    assert total <= LIMIT_S
