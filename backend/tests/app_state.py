"""Giữ ``app.state`` của máy chủ dùng chung không rò giữa các tệp kiểm thử."""

from __future__ import annotations

import sys
from collections.abc import Iterator
from contextlib import contextmanager


@contextmanager
def app_state_restored() -> Iterator[None]:
    """Trả ``app.state`` về đúng như lúc vào.

    ``lifespan`` đặt ``center``, ``auth``… mà không gỡ khi tắt. Kiểm thử dùng ``TestClient(app)`` không qua ``lifespan`` và chỉ
    thay ``center`` sẽ nhận nhầm phiên đăng nhập của tệp chạy trước, rồi bị 401. Không nạp máy chủ cho tệp không cần nó.
    """
    before = _state()
    kept = dict(before) if before is not None else {}
    try:
        yield
    finally:
        after = _state()
        if after is not None:
            after.clear()
            after.update(kept)


def _state() -> dict[str, object] | None:
    main = sys.modules.get("cuunan.api.main")
    return main.app.state._state if main is not None else None
