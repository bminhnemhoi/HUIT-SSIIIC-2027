"""F26: ba lớp thuần sau phiên đăng nhập, thử thẳng với giờ cho trước (AC-F26-17, AC-F26-18; data-model mục 5).

Các bài đi qua máy chủ giữ luồng chính; ở đây giữ mốc giờ và chỗ gắn người: hết giờ khóa thì mở lại, đăng nhập đúng thì xóa
bộ đếm sai, mã xác thực lại chỉ đúng người, đúng phương án, còn hạn và dùng một lần.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest

from cuunan.auth.sessions import LoginGuard, ReauthGrants, Session, SessionCodec
from cuunan.domain.enums import Role

T0 = datetime(2027, 1, 1, 8, 0, tzinfo=UTC)
LOCK = timedelta(minutes=15)
TTL = timedelta(minutes=5)
SECOND = timedelta(seconds=1)


def _locked_guard() -> LoginGuard:
    guard = LoginGuard(max_failures=3, lock=LOCK)
    for _ in range(3):
        guard.settle("truc-xa-a", False, T0)
    return guard


def test_the_lock_opens_again_exactly_when_it_ends():
    guard = _locked_guard()
    assert guard.locked_until("truc-xa-a", T0 + LOCK - SECOND) == T0 + LOCK
    assert guard.locked_until("truc-xa-a", T0 + LOCK) is None


def test_a_correct_password_counts_again_once_the_lock_has_ended():
    guard = _locked_guard()
    assert guard.settle("truc-xa-a", True, T0 + LOCK - SECOND) == (0, T0 + LOCK)
    assert guard.settle("truc-xa-a", True, T0 + LOCK) == (0, None)
    assert guard.settle("truc-xa-a", False, T0 + LOCK) == (1, None)


def test_a_correct_password_clears_the_failures_before_it():
    guard = LoginGuard(max_failures=3, lock=LOCK)
    for ok in (False, False, True):
        guard.settle("truc-xa-a", ok, T0)
    assert guard.settle("truc-xa-a", False, T0) == (1, None)


def test_correct_passwords_never_lock_an_account():
    guard = LoginGuard(max_failures=3, lock=LOCK)
    assert [guard.settle("truc-xa-a", True, T0) for _ in range(4)] == [(0, None)] * 4


@pytest.mark.parametrize(
    ("uid", "plan_id", "after"),
    [
        ("chi-huy-b", "plan-1", timedelta(0)),
        ("chi-huy-a", "plan-2", timedelta(0)),
        ("chi-huy-a", "plan-1", TTL),
    ],
    ids=["nguoi-khac", "phuong-an-khac", "het-han"],
)
def test_a_grant_is_refused_for_another_person_another_plan_or_too_late(uid, plan_id, after):
    grants = ReauthGrants(TTL)
    code, _ = grants.issue("chi-huy-a", "plan-1", T0)
    assert grants.consume(code, uid, plan_id, T0 + after) is False


def test_a_grant_works_once_until_the_last_second():
    grants = ReauthGrants(TTL)
    code, expires_at = grants.issue("chi-huy-a", "plan-1", T0)
    assert expires_at == T0 + TTL
    assert grants.consume(None, "chi-huy-a", "plan-1", T0) is False
    assert grants.consume(code, "chi-huy-a", "plan-1", T0 + TTL - SECOND) is True
    assert grants.consume(code, "chi-huy-a", "plan-1", T0 + TTL - SECOND) is False


def test_a_new_grant_does_not_cancel_one_that_is_still_good():
    grants = ReauthGrants(TTL)
    first, _ = grants.issue("chi-huy-a", "plan-1", T0)
    grants.issue("chi-huy-b", "plan-2", T0 + SECOND)
    assert grants.consume(first, "chi-huy-a", "plan-1", T0 + SECOND) is True


def test_a_cookie_ends_at_its_expiry_second():
    codec = SessionCodec(b"khoa-chi-dung-cho-kiem-thu-" * 2)
    exp = int((T0 + TTL).timestamp())
    session = Session(uid="truc-xa-a", role=Role.TRUC_XA, exp=exp, pw="dau-mat-khau")
    cookie = codec.encode(session)
    assert codec.decode(cookie, T0 + TTL - SECOND) == session
    assert codec.decode(cookie, T0 + TTL) is None


def test_a_short_signing_key_is_refused():
    SessionCodec(b"x" * 32)
    with pytest.raises(ValueError):
        SessionCodec(b"x" * 31)
