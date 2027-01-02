"""Không ghi đường dẫn của kênh nhắn tin vào nhật ký (F05 T030).

httpx và httpcore ghi đường dẫn đầy đủ ở mức INFO, DEBUG. Đường dẫn Bot API chứa khóa bot, đường dẫn tải tệp trỏ tới ảnh
và tin thoại của người dân. ``quiet_http`` chỉ bỏ các bản ghi đó trong lúc bộ nối gọi; phần khác của hệ thống dùng httpx
vẫn ghi như cũ.
"""

from __future__ import annotations

import logging
from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar

_quiet: ContextVar[bool] = ContextVar("kairos_quiet_http", default=False)
_LOGGERS = (
    "httpx",
    "httpcore",
    "httpcore.connection",
    "httpcore.http11",
    "httpcore.http2",
    "httpcore.proxy",
    "httpcore.socks",
)


class _QuietFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        return record.levelno >= logging.WARNING or not _quiet.get()


for _name in _LOGGERS:  # bộ lọc của logger không áp cho logger con, nên gắn từng cái
    logging.getLogger(_name).addFilter(_QuietFilter())


@contextmanager
def quiet_http() -> Iterator[None]:
    token = _quiet.set(True)
    try:
        yield
    finally:
        _quiet.reset(token)
