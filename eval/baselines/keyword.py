"""B2: xếp mức theo từ khóa, mức mà một bảng tính với ô tìm kiếm làm được (F24 T041).

Danh sách viết riêng từ nghĩa của ba mức trong hướng dẫn gán nhãn, trước khi chạy trên bất kỳ kịch bản nào, và KHÔNG
sửa theo kết quả: sửa cho khớp tập đo thì nó không còn là đường cơ sở. Không chép bảng luật của
``backend/src/cuunan/extraction`` hay ``triage``; không xử lý phủ định, thời điểm hay tin chia sẻ lại.
"""

from __future__ import annotations

import re
import unicodedata

P1 = (
    "cuu voi",
    "cuu mang",
    "cap cuu",
    "khan cap",
    "nguy kich",
    "nguy hiem tinh mang",
    "duoi nuoc",
    "bi cuon",
    "mai nha",
    "noc nha",
    "sap nha",
    "bat tinh",
    "kho tho",
    "sap sinh",
    "chet",
)
P2 = (
    "mac ket",
    "co lap",
    "ngap",
    "nuoc len",
    "nguoi gia",
    "tre em",
    "em be",
    "ba bau",
    "benh",
    "het thuoc",
    "het do an",
    "het nuoc uong",
    "can giup",
)


def _plain(text: str) -> str:
    """Chữ thường, bỏ dấu, mọi ký tự khác chữ và số thành một dấu cách."""
    decomposed = unicodedata.normalize("NFD", text.lower().replace("đ", "d"))
    letters = "".join(c for c in decomposed if not unicodedata.combining(c))
    return f" {re.sub(r'[^a-z0-9]+', ' ', letters).strip()} "


def level_of(text: str) -> str:
    plain = _plain(text)
    if any(f" {k} " in plain for k in P1):
        return "P1"
    return "P2" if any(f" {k} " in plain for k in P2) else "P3"
