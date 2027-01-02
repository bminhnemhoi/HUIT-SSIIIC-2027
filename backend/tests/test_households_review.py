"""F38 US2: hàng rà soát riêng, đúng thứ tự (AC-F38-09, AC-F38-10; research.md R-02)."""

from __future__ import annotations

from datetime import timedelta

from cuunan.domain.households import HouseholdState, StatusSource
from tests.test_household_review import hh, load


def test_review_order_matches_issue_13(center, clock):
    """A không tự di chuyển được, B sống một mình, C nhà một tầng, D im lặng lâu nhất: thứ tự A, B, C, D."""
    now = clock()
    recent = now - timedelta(minutes=20)
    svc = load(
        center,
        hh("D", last_contact_at=now - timedelta(hours=9)),
        hh("C", single_storey=True, last_contact_at=recent),
        hh("B", lives_alone=True, last_contact_at=recent),
        hh("A", cannot_self_move=True, last_contact_at=recent),
        # Hai hộ giống nhau ở mọi tiêu chí: xếp theo mã hộ
        hh("E-2", last_contact_at=recent),
        hh("E-1", last_contact_at=recent),
    )
    svc.record_status(
        "D", HouseholdState.O_LAI_AN_TOAN, StatusSource.DAN_TRA_LOI, "nguoi-dan", now - timedelta(hours=9)
    )
    expected = ["A", "B", "C", "D", "E-1", "E-2"]
    for _ in range(10):  # mười lần tính cho cùng kết quả
        assert [r.household_id for r in svc.review_queue()] == expected
    states = {r.household_id: r.state for r in svc.review_queue()}
    assert states["D"] == "mat_lien_lac"  # "ở lại, an toàn" đã quá hạn


def test_review_row_has_reason_and_suggestion_only(center):
    svc = load(
        center,
        hh("CO-KHOA", cannot_self_move=True, single_storey=True, contact_ref="ref-0ff3fca07aca0785"),
        hh("KHONG-KHOA", lives_alone=True),
    )
    plans, outbox, incidents = (
        dict(center.store.plans),
        list(center.store.outbox),
        dict(center.store.incidents),
    )
    rows = {r.household_id: r for r in svc.review_queue()}
    assert rows["CO-KHOA"].suggestion == "goi_xac_minh"
    assert rows["KHONG-KHOA"].suggestion == "di_kiem_tra"
    assert (
        rows["CO-KHOA"].reason_vi == "Người không tự di chuyển được · nhà một tầng · chưa từng liên lạc được"
    )
    assert rows["KHONG-KHOA"].reason_vi == "Người già sống một mình · chưa từng liên lạc được"
    # Tính hàng rà soát không thêm gì vào hộp thư đi, danh sách đề xuất điều động hay sự vụ
    assert center.store.plans == plans
    assert center.store.outbox == outbox
    assert center.store.incidents == incidents
