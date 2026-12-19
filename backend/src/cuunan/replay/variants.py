"""Bộ sinh bản biến đổi tất định cho đánh giá bền vững F07 (T035, AC-F07-17).

Sinh ba biến đổi độc lập (bỏ dấu, teencode, tên hành chính cũ trước 01/07/2025) và bản kết hợp từ một câu
tiếng Việt chuẩn, không ngẫu nhiên và không gọi mạng.
"""

from __future__ import annotations

import re
import unicodedata

# Biến đổi ngược từ chuẩn sang teencode phổ biến trên Zalo/SMS (giữ danh sách đóng, tất định).
_TEENCODE_SUBS: tuple[tuple[re.Pattern[str], str], ...] = (
    (re.compile(r"\bmọi người\b", re.IGNORECASE), "mn"),
    (re.compile(r"\bkhông\b", re.IGNORECASE), "ko"),
    (re.compile(r"\bđược\b", re.IGNORECASE), "dc"),
    (re.compile(r"\bnước\b", re.IGNORECASE), "nc"),
    (re.compile(r"\bngười\b", re.IGNORECASE), "ng"),
    (re.compile(r"\brồi\b", re.IGNORECASE), "r"),
    (re.compile(r"\bvới\b", re.IGNORECASE), "vs"),
    (re.compile(r"\b(\d{1,3})\s+tuổi\b", re.IGNORECASE), r"\1t"),
    (re.compile(r"\b(\d{1,2})\s+tháng\b", re.IGNORECASE), r"\1th"),
)

# Ánh xạ tên đơn vị hành chính mới → tên cũ trước sáp nhập 01/07/2025 cho các xã trọng điểm S1/Đắk Lắk.
_OLD_ADMIN_SUBS: tuple[tuple[re.Pattern[str], str], ...] = (
    (
        re.compile(r"\bXã\s+Hòa\s+Thịnh\s*,?\s*(?:Tỉnh\s+)?Đắk\s+Lắk\b", re.IGNORECASE),
        "xã Hòa Thịnh, huyện Tây Hòa, tỉnh Phú Yên",
    ),
    (
        re.compile(r"\bXã\s+Hòa\s+Đồng\s*,?\s*(?:Tỉnh\s+)?Đắk\s+Lắk\b", re.IGNORECASE),
        "xã Hòa Đồng, huyện Tây Hòa, tỉnh Phú Yên",
    ),
    (
        re.compile(r"\bXã\s+Hòa\s+Mỹ\s*,?\s*(?:Tỉnh\s+)?Đắk\s+Lắk\b", re.IGNORECASE),
        "xã Hòa Mỹ Đông, huyện Tây Hòa, tỉnh Phú Yên",
    ),
    (
        re.compile(r"\bXã\s+Xuân\s+Phước\s*,?\s*(?:Tỉnh\s+)?Đắk\s+Lắk\b", re.IGNORECASE),
        "xã Xuân Phước, huyện Đồng Xuân, tỉnh Phú Yên",
    ),
    (
        re.compile(r"\bPhường\s+Tuy\s+Hòa\s*,?\s*(?:Tỉnh\s+)?Đắk\s+Lắk\b", re.IGNORECASE),
        "thành phố Tuy Hòa, tỉnh Phú Yên",
    ),
)


def strip_diacritics(text: str) -> str:
    """Bỏ dấu tiếng Việt và đổi đ/Đ → d/D, giữ nguyên hoa thường và dấu câu."""
    replaced = text.replace("Đ", "D").replace("đ", "d")
    decomposed = unicodedata.normalize("NFD", replaced)
    return "".join(ch for ch in decomposed if unicodedata.category(ch) != "Mn")


def to_teencode(text: str) -> str:
    """Đổi các cụm phổ biến sang teencode thực địa một cách tất định."""
    out = text
    for pattern, repl in _TEENCODE_SUBS:
        out = pattern.sub(repl, out)
    return out


def to_old_admin(text: str) -> str:
    """Đổi tên đơn vị hành chính mới sang cách gọi cũ trước 01/07/2025 (nếu khớp danh sách)."""
    out = text
    for pattern, repl in _OLD_ADMIN_SUBS:
        out = pattern.sub(repl, out)
    return out


def generate_variants(text: str) -> dict[str, str]:
    """Sinh đầy đủ 4 bản biến đổi tất định từ một câu đầu vào."""
    no_diacritics = strip_diacritics(text)
    teencode = to_teencode(text)
    old_admin = to_old_admin(text)
    combined = strip_diacritics(to_teencode(old_admin))
    return {
        "no_diacritics": no_diacritics,
        "teencode": teencode,
        "old_admin": old_admin,
        "combined": combined,
    }
