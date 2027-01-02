"""F38 US1, US4: sổ trạng thái hộ (AC-F38-01, AC-F38-07, AC-F38-04, AC-F38-15).

Vùng ngập của đồ gá kiểm thử: vĩ 12.86–12.92, kinh 109.22–109.30 (``tests/conftest.py``). Hộ là tổng hợp.
"""

from __future__ import annotations

from datetime import timedelta

import pytest

from cuunan.domain.enums import ActorKind, Role
from cuunan.domain.households import HouseholdState, StatusSource
from cuunan.domain.state_machine import Actor
from cuunan.service.center import RoleDeniedError
from tests.conftest import T0
from tests.test_household_review import OUT, hh, load

S = HouseholdState
CHI_HUY_ACTOR = Actor(ActorKind.HUMAN, "chi-huy-a", Role.CHI_HUY)
TRUC_ACTOR = Actor(ActorKind.HUMAN, "truc-xa-b", Role.TRUC_XA)


def _statuses(center):
    return [e for e in center.ledger if e.action == "HOUSEHOLD:STATUS"]


def test_silent_household_is_unknown_not_safe(center):
    """AC-F38-01: không tin, không trả lời, không dấu kiểm tra thì mọi hộ trong vùng ngập là "chưa rõ"."""
    inside = [hh(f"T-{i:02d}", at=(12.87 + i * 0.002, 109.25)) for i in range(10)]
    outside = [hh(f"N-{i:02d}", at=(OUT[0], OUT[1] + i * 0.001)) for i in range(3)]
    svc = load(center, *inside, *outside)
    assert {svc.current_state(h.household_id) for h in inside + outside} == {S.CHUA_RO}
    rows = svc.review_queue()
    assert {r.household_id for r in rows} == {h.household_id for h in inside}  # đủ, và chỉ hộ trong vùng ngập
    assert {r.state for r in rows} == {"chua_ro"}
    cov = svc.coverage()
    assert (cov.known, cov.in_flood) == (0, len(inside))  # tập "đã rõ" rỗng


def test_status_event_append_only_and_logged(center, clock):
    """AC-F38-07: ba lần đổi, lịch sử giữ đủ ba theo thứ tự, mỗi lần một bản ghi nhật ký, chuỗi băm không đứt."""
    svc = load(center, hh("H1"))
    svc.record_status("H1", S.O_LAI_AN_TOAN, StatusSource.DAN_TRA_LOI, "nguoi-dan", T0)
    clock.advance(minutes=30)
    svc.record_status("H1", S.DA_SO_TAN, StatusSource.TO_TRUONG, "truc-xa-a", clock())
    clock.advance(minutes=30)
    svc.record_status("H1", S.DA_SO_TAN, StatusSource.DIEM_SO_TAN, "truc-xa-b", clock())
    history = svc.history("H1")
    assert [(e.state, e.source, e.actor_id) for e in history] == [
        (S.O_LAI_AN_TOAN, StatusSource.DAN_TRA_LOI, "nguoi-dan"),
        (S.DA_SO_TAN, StatusSource.TO_TRUONG, "truc-xa-a"),
        (S.DA_SO_TAN, StatusSource.DIEM_SO_TAN, "truc-xa-b"),
    ]
    assert [e.at for e in history] == [T0, T0 + timedelta(minutes=30), T0 + timedelta(hours=1)]
    assert history[0].expires_at == T0 + timedelta(hours=6)
    assert all(e.episode_id == "EP-1" for e in history)
    logged = _statuses(center)
    assert [(e.payload["state"], e.payload["source"]) for e in logged] == [
        ("o_lai_an_toan", "dan_tra_loi"),
        ("da_so_tan", "to_truong"),
        ("da_so_tan", "diem_so_tan"),
    ]
    assert center.ledger.verify()
    # Lịch sử trả bản sao: sửa danh sách trả về không đổi được sổ
    history.clear()
    assert len(svc.history("H1")) == 3


def test_safe_expires_to_lost_contact(center, clock):
    """AC-F38-04: "ở lại, an toàn" lúc 18:00 hạn 6 giờ; tới 00:01 thì hộ ở "mất liên lạc" và vào hàng rà soát."""
    svc = load(center, hh("H1"))
    six_pm = (T0 + timedelta(days=1)).replace(hour=18, minute=0)
    clock.t = six_pm
    svc.record_status("H1", S.O_LAI_AN_TOAN, StatusSource.DAN_TRA_LOI, "nguoi-dan", six_pm)
    clock.t = six_pm + timedelta(hours=6, minutes=1)
    # Đọc trước khi tick chạy cũng ra "mất liên lạc" (R-08)
    assert svc.current_state("H1") == S.MAT_LIEN_LAC
    assert len(svc.history("H1")) == 1
    center.tick()
    last = svc.history("H1")[-1]
    assert (last.state, last.source, last.actor_id) == (S.MAT_LIEN_LAC, StatusSource.HET_HAN, "he-thong")
    assert last.at == six_pm + timedelta(hours=6)  # sự kiện mang đúng thời điểm hết hạn
    assert [r.household_id for r in svc.review_queue()] == ["H1"]
    expired = [e for e in _statuses(center) if e.payload["source"] == "het_han"]
    assert len(expired) == 1
    assert expired[0].actor_kind.value == "system"
    # Tick lần nữa không ghi thêm
    clock.advance(minutes=5)
    center.tick()
    assert len(svc.history("H1")) == 2
    assert len([e for e in _statuses(center) if e.payload["source"] == "het_han"]) == 1


def test_evacuated_does_not_expire_in_episode(center, clock):
    """AC-F38-15: "đã sơ tán" không hết hạn trong đợt; chỉ người chỉ huy đóng đợt, đợt mới mọi hộ về "chưa rõ"."""
    svc = load(center, hh("H1"), hh("H2"))
    svc.record_status("H1", S.DA_SO_TAN, StatusSource.DIEM_SO_TAN, "truc-xa", T0)
    clock.advance(hours=24)
    center.tick()
    assert svc.current_state("H1") == S.DA_SO_TAN
    assert len(svc.history("H1")) == 1

    with pytest.raises(RoleDeniedError):
        svc.close_episode(TRUC_ACTOR, "hết đợt lũ")
    assert svc.episode.episode_id == "EP-1"

    old = svc.close_episode(CHI_HUY_ACTOR, "nước đã rút")
    assert old == "EP-1"
    assert svc.episode.episode_id == "EP-2"
    assert svc.episode.closed_at is None
    assert svc.current_state("H1") == S.CHUA_RO
    assert svc.history("H1") == []  # đợt mới chưa có sự kiện
    assert [e.state for e in svc.history("H1", episode_id="EP-1")] == [S.DA_SO_TAN]  # lịch sử đợt cũ còn
    (closed,) = [e for e in center.ledger if e.action == "HOUSEHOLD:EPISODE_CLOSED"]
    assert closed.payload == {"episode_id": "EP-1", "next_episode_id": "EP-2", "note": "nước đã rút"}
    assert closed.actor_id == CHI_HUY_ACTOR.actor_id
    # Ghi mới sau khi đóng thuộc đợt mới
    svc.record_status("H2", S.DA_SO_TAN, StatusSource.DIEM_SO_TAN, "truc-xa", clock())
    assert svc.history("H2")[0].episode_id == "EP-2"
