"""CSDL thí điểm Postgres cho kiểm thử của F02 User Story 4 (AC-F02-17, AC-F02-18).

Mỗi kiểm thử nhận một CSDL mới, nhân từ CSDL mẫu đã nạp ``infra/db/schema.sql``. Bảng ``audit_log`` chỉ ghi thêm, nên
không có cách nào dọn bảng giữa hai kiểm thử ngoài việc bỏ cả CSDL.

Biến môi trường:
- ``CUUNAN_DB_URL``: tài khoản đăng nhập của ứng dụng (``cuunan_app_login``) tới CSDL mẫu, ví dụ
  ``postgresql://cuunan_app_login:<mật khẩu>@127.0.0.1:5432/cuunan``;
- ``CUUNAN_DB_ADMIN_URL``: tài khoản quản trị, chỉ dùng để nhân CSDL mẫu ra CSDL kiểm thử rồi bỏ nó đi.

Thiếu một trong hai thì mọi kiểm thử thí điểm bỏ qua. Bộ kiểm thử mặc định trên laptop demo không cần Postgres.
"""

from __future__ import annotations

import os
from collections.abc import Iterator
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any
from urllib.parse import unquote, urlsplit, urlunsplit
from uuid import uuid4

import pytest

if TYPE_CHECKING:
    import pg8000.native

APP_URL = os.environ.get("CUUNAN_DB_URL")
ADMIN_URL = os.environ.get("CUUNAN_DB_ADMIN_URL")

# CI đặt CUUNAN_REQUIRE_PILOT=1 ở bước kiểm thử kho thí điểm: thiếu URL thì hỏng ngay, không lặng lẽ bỏ qua cả bộ.
if os.environ.get("CUUNAN_REQUIRE_PILOT") == "1" and not (APP_URL and ADMIN_URL):
    raise RuntimeError("CUUNAN_REQUIRE_PILOT=1 nhưng thiếu CUUNAN_DB_URL hoặc CUUNAN_DB_ADMIN_URL")

requires_pilot = pytest.mark.skipif(
    not (APP_URL and ADMIN_URL), reason="chưa có CSDL thí điểm (đặt CUUNAN_DB_URL và CUUNAN_DB_ADMIN_URL)"
)


def connect(url: str, database: str | None = None) -> pg8000.native.Connection:
    """Mở một kết nối ``pg8000`` từ URL ``postgresql://người:mật-khẩu@máy:cổng/csdl``."""
    import pg8000.native

    parts = urlsplit(url)
    kwargs: dict[str, Any] = {
        "user": unquote(parts.username or ""),
        "host": parts.hostname or "127.0.0.1",
        "port": parts.port or 5432,
        "database": database or parts.path.lstrip("/"),
    }
    if parts.password is not None:
        kwargs["password"] = unquote(parts.password)
    return pg8000.native.Connection(**kwargs)


def with_database(url: str, database: str) -> str:
    parts = urlsplit(url)
    return urlunsplit(parts._replace(path=f"/{database}"))


@dataclass(frozen=True)
class PilotDb:
    """Một CSDL kiểm thử riêng; ``url`` đăng nhập bằng tài khoản của ứng dụng."""

    name: str
    url: str

    def connect(self) -> pg8000.native.Connection:
        return connect(self.url)


@pytest.fixture
def pilot_db() -> Iterator[PilotDb]:
    if not (APP_URL and ADMIN_URL):
        pytest.skip("chưa có CSDL thí điểm (đặt CUUNAN_DB_URL và CUUNAN_DB_ADMIN_URL)")
    from pg8000.native import identifier

    template = urlsplit(APP_URL).path.lstrip("/")
    name = f"kiem_thu_{uuid4().hex[:12]}"
    admin = connect(ADMIN_URL)
    try:
        admin.run(f"CREATE DATABASE {identifier(name)} TEMPLATE {identifier(template)}")
        try:
            yield PilotDb(name, with_database(APP_URL, name))
        finally:
            admin.run(f"DROP DATABASE IF EXISTS {identifier(name)} WITH (FORCE)")
    finally:
        admin.close()
