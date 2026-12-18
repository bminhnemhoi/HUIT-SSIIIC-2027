"""Bộ lọc giá trị chuỗi trước khi ghi vào vết (F25 T015, data-model.md mục 4).

Lớp chặn thứ hai sau danh sách khóa cho phép: khóa nào lỡ mang văn bản tự do thì các dãy dáng dữ liệu cá nhân vẫn bị
thay bằng ``[đã che]``. Số nguyên và số thực không qua lọc (token, thời lượng, điểm).
"""

from __future__ import annotations

import re

MASK = "[đã che]"

_SEP = r"[ .-]?"
_PATTERNS = (
    # Khóa liên hệ trước, để phần sau "pii://" không bị che dở dang.
    re.compile(r"pii://\S+"),
    re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+", re.IGNORECASE),
    # Di động: 0 hoặc (+)84, đầu 3, 5, 7, 8, 9, rồi 8 chữ số; cho phép dấu cách, chấm, gạch giữa nhóm.
    re.compile(rf"(?<![\w+])(?:\+?84|0){_SEP}[35789](?:{_SEP}\d){{8}}(?!\d)"),
    # Máy bàn: 0 hoặc (+)84, đầu 2, rồi 9 chữ số.
    re.compile(rf"(?<![\w+])(?:\+?84|0){_SEP}2(?:{_SEP}\d){{9}}(?!\d)"),
    # Lưới cuối: dãy từ 9 chữ số trở lên, liền hay có dấu phân cách (số nước ngoài, số viết lạ).
    re.compile(r"(?<!\w)\+?\d(?:[ .-]?\d){8,}"),
    re.compile(r"\d{9,}"),
)
_GENERATED_ID = {
    "cuunan.msg_id": re.compile(r"msg-[0-9a-f]{10}"),
    "cuunan.incident_id": re.compile(r"inc-[0-9a-f]{10}"),
    "cuunan.plan_id": re.compile(r"plan-[0-9a-f]{10}"),
}


def scrub(value: str) -> str:
    """Thay mọi dãy dáng dữ liệu cá nhân trong ``value`` bằng ``[đã che]``."""
    for pattern in _PATTERNS:
        value = pattern.sub(MASK, value)
    return value


def scrub_attr(key: str, value: str) -> str:
    """Như ``scrub``, trừ mã nội bộ do hệ thống sinh đúng dạng của khóa mang nó (msg-…, inc-…)."""
    generated = _GENERATED_ID.get(key)
    if generated is not None and generated.fullmatch(value):
        return value
    return scrub(value)
