"""Trạng thái của ứng dụng FastAPI dùng chung không được rò từ tệp kiểm thử này sang tệp khác."""

from __future__ import annotations

from cuunan.api import main
from tests.app_state import app_state_restored


def _state() -> dict[str, object]:
    return dict(main.app.state._state)


def test_login_left_by_a_client_is_gone_afterwards():
    """``lifespan`` đặt ``auth`` khi đăng nhập và không gỡ; ``deps.py`` hiểu thiếu ``auth`` là chế độ demo."""
    with app_state_restored():
        before = _state()
        with app_state_restored():
            main.app.state.auth = object()
            main.app.state.la_moi = True
        assert _state() == before


def test_values_from_before_come_back():
    with app_state_restored():
        main.app.state.auth = kept = object()
        with app_state_restored():
            main.app.state.auth = None
            del main.app.state.auth
        assert main.app.state.auth is kept


def test_cleanup_runs_when_the_test_fails():
    before = _state()
    try:
        with app_state_restored():
            main.app.state.auth = object()
            raise RuntimeError("ca kiểm thử hỏng")
    except RuntimeError:
        pass
    assert _state() == before
