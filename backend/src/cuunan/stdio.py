"""Đầu ra tiếng Việt của các lệnh ``python -m cuunan…``."""

from __future__ import annotations

import io
import sys


def vietnamese_output() -> None:
    """Đặt UTF-8 cho đầu ra và đầu ra lỗi. Gọi ở dòng đầu của ``main``, trước khi đọc tham số.

    Windows dùng cp1252 khi đầu ra được chuyển vào tệp hay ống dẫn; cp1252 không có "ế", "ộ", nên lệnh sập ngay lần in đầu.
    """
    for stream in (sys.stdout, sys.stderr):
        if isinstance(stream, io.TextIOWrapper):  # pytest thay bằng bộ đệm riêng, bộ đệm đó đã là UTF-8
            stream.reconfigure(encoding="utf-8")
