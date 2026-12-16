"""Mọi điểm vào của ứng dụng hoặc là công khai, hoặc đi qua `require(op)` của F26 (T006).

Ở GĐ0 phần lớn điểm đọc chưa gắn kiểm vai (danh tính chỉ là tiêu đề tự khai ở các điểm ghi), nên
`test_every_route_is_public_or_guarded` là xfail strict: nó đỏ có chủ đích cho tới khi F26 T003 và T009 gắn
`require(op)` vào mọi điểm đọc, rồi XPASS làm bộ kiểm đỏ để nhắc gỡ dấu xfail. Thông báo lỗi liệt kê đúng các điểm còn
hở. Luồng sự kiện `GET /api/events` nằm ngoài (F12-T059 làm phía giao diện và phiên).
"""

from __future__ import annotations

import pytest
from fastapi.routing import APIRoute

from cuunan.api import main as api
from tests.test_rbac_public import SPEC_PUBLIC_ROUTES

# Điểm có sẵn trong ứng dụng hôm nay mà F26 data-model mục 1 liệt kê là công khai (trừ đăng nhập, chỉ có từ GĐ1).
PUBLIC_NOW = {r for r in SPEC_PUBLIC_ROUTES if r[1] not in {"/api/auth/login", "/docs", "/openapi.json"}}
EXEMPT = {("GET", "/api/events")}


def _routes() -> dict[tuple[str, str], APIRoute]:
    out: dict[tuple[str, str], APIRoute] = {}
    for route in api.app.routes:
        if isinstance(route, APIRoute):
            for method in route.methods - {"HEAD", "OPTIONS"}:
                out[(method, route.path)] = route
    return out


def _guards(route: APIRoute) -> bool:
    """Điểm có phụ thuộc `require(op)`: hàm con do `require` trả về (tên đủ `require.<locals>...`).

    Chỉ xét các phụ thuộc, không xét chính hàm xử lý, nên một hàm xử lý tên `require_*` không được tính là đã gắn.
    """

    def walk(dep) -> bool:
        if getattr(dep.call, "__qualname__", "").startswith("require.<locals>."):
            return True
        return any(walk(d) for d in dep.dependencies)

    return any(walk(d) for d in route.dependant.dependencies)


def test_public_routes_exist_in_the_app():
    """Mọi điểm công khai theo spec còn tồn tại: đổi tên đường dẫn thì danh sách công khai không lặng lẽ lệch."""
    assert set(_routes()) >= PUBLIC_NOW


def test_app_has_the_routes_this_audit_expects():
    """Chặn trường hợp bộ duyệt trống (ví dụ đổi cách đăng ký route) mà vẫn xanh."""
    assert len(_routes()) >= 25


@pytest.mark.xfail(
    strict=True, reason="chờ F26 T003 và T009: gắn require(op) vào mọi điểm đọc", raises=AssertionError
)
def test_every_route_is_public_or_guarded():
    unguarded = sorted(
        f"{m} {p}" for (m, p), r in _routes().items() if (m, p) not in PUBLIC_NOW | EXEMPT and not _guards(r)
    )
    assert not unguarded, "điểm chưa công khai và chưa gắn require(op): " + "; ".join(unguarded)
