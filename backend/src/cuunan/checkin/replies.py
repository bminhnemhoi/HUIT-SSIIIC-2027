"""Nhận dạng câu trả lời điểm danh bằng quy tắc (F32 R-04, spec mục Giả định). Không dùng mô hình."""

from __future__ import annotations

from typing import Literal

from cuunan.nlp.normalize import fold

MAX_LEN = 40  # câu dài hơn không bao giờ là câu trả lời điểm danh: nó đi vào cổng như tin mới
_WORDS: dict[str, Literal["on", "can_giup", "da_so_tan"]] = {
    **dict.fromkeys(("1", "on", "ok", "van on"), "on"),
    **dict.fromkeys(("2", "can giup", "cuu", "giup"), "can_giup"),
    **dict.fromkeys(("3", "da so tan", "so tan roi"), "da_so_tan"),
}


def parse_checkin_reply(text: str) -> Literal["on", "can_giup", "da_so_tan"] | None:
    """Bỏ dấu, viết thường, gộp khoảng trắng, bỏ dấu câu ở hai đầu, rồi so nguyên câu với danh sách từ khóa."""
    if len(text) > MAX_LEN:
        return None
    return _WORDS.get(fold(text).strip(" .,!?"))
