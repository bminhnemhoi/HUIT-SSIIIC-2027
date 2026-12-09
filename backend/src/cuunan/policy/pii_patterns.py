"""Mẫu nhận diện PII dùng chung cho các luật chính sách (POL-003, POL-007) và bước che dữ liệu.

Hàm thuần, không gọi mạng. Cố ý bắt rộng (thà chặn nhầm một truy vấn còn hơn để lọt SĐT/tên ra ngoài).
"""

from __future__ import annotations

import re
from itertools import pairwise

from cuunan.nlp.normalize import PHONE

__all__ = ["EMAIL", "HONORIFICS", "PHONE", "has_honorific_name", "has_phone_or_email"]

EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")

# Danh xưng đứng trước tên người: "bà Nguyễn Thị Lan", "anh Tuấn", "ba Lan" (không dấu).
HONORIFICS = frozenset(
    {
        "ông", "bà", "anh", "chị", "em", "cô", "chú", "bác", "cháu", "cụ", "dì", "mợ", "thím",
        "ong", "ba", "chi", "co", "chu", "bac", "chau", "cu", "di", "mo", "thim",
    }
)  # fmt: skip
_WORD_EDGE = re.compile(r"^[^\w]+|[^\w]+$")


def has_phone_or_email(text: str) -> bool:
    return bool(PHONE.search(text) or EMAIL.search(text))


def has_honorific_name(text: str) -> bool:
    """Có cụm "danh xưng + Tên viết hoa" (dấu hiệu tên người) không.

    Chỉ xét hai từ liền nhau trong cùng một vế (không cắt qua dấu phẩy/chấm), từ sau phải viết hoa
    chữ cái đầu. Viết thường toàn bộ ("ba nguoi") không bị coi là tên.
    """
    words = text.split()
    for a, b in pairwise(words):
        if a[-1:] in ",.;:!?)" or not b[:1].isalpha():
            continue
        if _WORD_EDGE.sub("", a).lower() in HONORIFICS and b[:1].isupper():
            return True
    return False
