"""Hàng rà soát gồm thêm hộ của danh sách theo dõi mô phỏng (F40 T038; contracts/review-queue-extension.md)."""

from __future__ import annotations

from cuunan.domain.households import HouseholdState, StatusSource
from tests.sandbox_helpers import at
from tests.test_household_review import hh
from tests.test_sandbox_watch import pin, ready  # noqa: F401 - đồ gá dùng chung

S = HouseholdState


def rows(center):
    return [(r.household_id, r.basis, r.simulated_stage_delta_cm) for r in center.households.review_queue()]


def test_simulated_rows_after_flood_rows(ready, commander):  # noqa: F811
    assert rows(ready) == [("NGAP", "vung_ngap", None)]
    pin(ready, commander)
    # SAP-2 không tự di chuyển được nhưng vẫn đứng sau hộ đang ngập thật; trong phần mô phỏng thì đứng trước SAP-1
    assert rows(ready) == [("NGAP", "vung_ngap", None), ("SAP-2", "mo_phong", 50), ("SAP-1", "mo_phong", 50)]
    row = ready.households.review_queue()[1]
    assert row.reason_vi.startswith("Theo mô phỏng +50 cm · Người không tự di chuyển được")
    page = ready.households.review_page(commander, 1, 2)
    assert (page["total"], [r["household_id"] for r in page["rows"]]) == (3, ["NGAP", "SAP-2"])


def test_coverage_unchanged_by_watch(ready, commander):  # noqa: F811
    before = ready.households.coverage()
    shown = ready.households.map_view(commander)["features"]
    pin(ready, commander)
    assert ready.households.coverage() == before
    assert ready.households.map_view(commander)["features"] == shown  # bản đồ im lặng chỉ vẽ vùng ngập thật


def test_household_in_both_sources_has_one_flood_row(ready, commander):  # noqa: F811
    pin(ready, commander)
    zone = ready.flood.zones[0]
    wider = [(109.20, 12.85), (109.32, 12.85), (109.32, 12.94), (109.20, 12.94), (109.20, 12.85)]
    ready.flood = type(ready.flood)([type(zone)("Z2", "synthetic", None, ((wider,),))], "rong-hon")
    got = rows(ready)
    assert sorted(h for h, _, _ in got) == ["CAO", "NGAP", "SAP-1", "SAP-2"]
    assert {b for _, b, _ in got} == {"vung_ngap"}


def test_known_status_drops_simulated_row(ready, commander, clock):  # noqa: F811
    pin(ready, commander)
    ready.households.record_status("SAP-2", S.DA_SO_TAN, StatusSource.CAN_BO, "truc-b", clock())
    assert rows(ready) == [("NGAP", "vung_ngap", None), ("SAP-1", "mo_phong", 50)]
    ready.sandbox.clear_watch(commander)
    assert rows(ready) == [("NGAP", "vung_ngap", None)]


def test_registry_reload_forgets_missing_households(ready, commander):  # noqa: F811
    pin(ready, commander)
    ready.households.load([hh("NGAP", at=at(100))])
    assert rows(ready) == [("NGAP", "vung_ngap", None)]
