"""Chuẩn hóa tiếng Việt thực địa: bỏ dấu để so khớp, giải teencode, tách SĐT sang kho PII.

Người dân nhắn tin lúc hoảng loạn: không dấu, viết tắt, teencode, dán số điện thoại vào giữa
câu. Mọi so khớp quy tắc làm trên dạng "gấp" (folded): chữ thường, không dấu, đ→d.
"""

from __future__ import annotations

import hashlib
import re
import threading
import unicodedata

# SĐT di động Việt Nam ở mọi dạng người dân hay gõ: "0900000123", "090 000 0123", "09.00.00.01.23",
# "(090) 0000123", "0900  000123", "+84 900000123", "(+84) 900000123", "+84 (0) 900000123".
# Dùng chung cho bước che (``redact_phones``) và luật POL-003/POL-007 (``cuunan.policy.pii_patterns``).
PHONE = re.compile(
    r"(?<![\d.])"
    r"(?:\(?\+?84\)?(?:[\s.\-]{0,2}\(0\))?|\(?0)"  # +84 / (+84) / 84 / +84 (0) / 0 / (0
    r"[\s.\-]{0,2}[35789]"
    r"(?:[\s.\-()]{0,2}\d){8}"
    r"(?!\d)"
)
_PHONE = PHONE
_SPACE = re.compile(r"\s+")
_NON_WORD = re.compile(r"[^\w\s]", re.UNICODE)

# Teencode/viết tắt phổ biến trong tin kêu cứu → dạng gấp chuẩn. Chỉ gồm mục ít nhập nhằng.
TEENCODE: dict[str, str] = {
    "ko": "khong",
    "k": "khong",
    "kh": "khong",
    "hok": "khong",
    "hong": "khong",
    "dc": "duoc",
    "đc": "duoc",
    "nc": "nuoc",
    "ng": "nguoi",
    "nguoj": "nguoi",
    "mn": "moi nguoi",
    "mng": "moi nguoi",
    "ae": "anh em",
    "sdt": "so dien thoai",
    "dt": "dien thoai",
    "bn": "bao nhieu",
    "ntn": "nhu the nao",
    "vs": "voi",
    "j": "gi",
    "r": "roi",
    "cx": "cung",
    "tr": "troi",
    "ah": "a",
    "plz": "lam on",
    "sos": "sos",
    "t": "toi",
    "m": "minh",
    "e": "em",
    "a": "anh",
    "c": "chi",
}


def fold(text: str) -> str:
    """Chữ thường, bỏ dấu, đ→d, gộp khoảng trắng. Dùng cho so khớp, không để hiển thị."""
    text = text.replace("Đ", "D").replace("đ", "d")
    decomposed = unicodedata.normalize("NFD", text)
    no_marks = "".join(ch for ch in decomposed if unicodedata.category(ch) != "Mn")
    return _SPACE.sub(" ", no_marks.lower()).strip()


def expand_teencode(folded: str) -> str:
    words = _NON_WORD.sub(" ", folded).split()
    return " ".join(TEENCODE.get(w, w) for w in words)


def fold_words(text: str) -> str:
    """Gấp + bỏ dấu câu, KHÔNG giải teencode (giữ chữ cái đầu tên người như "bà H.")."""
    return " ".join(_NON_WORD.sub(" ", fold(text)).split())


def normalize_for_match(text: str) -> str:
    """Dạng chuẩn để chạy quy tắc: gấp + giải teencode + bỏ dấu câu."""
    return expand_teencode(fold(text))


def has_diacritics(text: str) -> bool:
    return fold(text) != _SPACE.sub(" ", text.lower()).strip()


def tokens(text: str) -> set[str]:
    """Tập từ (đã chuẩn hóa) để tính độ giống nhau giữa hai tin."""
    stop = {"o", "la", "va", "cua", "co", "thi", "nha", "oi", "a", "di", "len", "voi", "cho", "minh", "toi"}
    return {w for w in normalize_for_match(text).split() if len(w) > 1 and w not in stop}


def jaccard(a: set[str], b: set[str]) -> float:
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


# ------------------------------------------------------------------ PII


def canonical_phone(raw: str) -> str:
    digits = re.sub(r"\D", "", raw)
    if digits.startswith("840") and len(digits) == 12:  # "+84 (0) 900000123"
        digits = digits[2:]
    elif digits.startswith("84"):
        digits = "0" + digits[2:]
    return digits


def phone_hash(phone: str) -> str:
    """Băm SĐT để gộp trùng mà không lưu số thô ở các bước AI."""
    return hashlib.sha256(canonical_phone(phone).encode()).hexdigest()[:16]


class PiiVault:
    """Kho PII tách riêng (bất biến 6). Bản MVP giữ trong bộ nhớ; GĐ1 chuyển sang kho mã hóa.

    Các bước AI chỉ nhận ``contact_ref`` dạng ``pii://contact/<băm>``; chỉ bàn trực và đội
    được giao mới tra ra số thật qua ``reveal()`` (có ghi nhật ký ở tầng API).
    """

    def __init__(self) -> None:
        self._data: dict[str, str] = {}
        self._lock = threading.Lock()

    def store(self, phone: str) -> str:
        ref = f"pii://contact/{phone_hash(phone)}"
        with self._lock:
            self._data[ref] = canonical_phone(phone)
        return ref

    def reveal(self, ref: str) -> str | None:
        return self._data.get(ref)

    def __len__(self) -> int:
        return len(self._data)


def redact_phones(text: str, vault: PiiVault) -> tuple[str, list[str]]:
    """Thay mọi SĐT trong văn bản bằng ``[SĐT]`` và trả về danh sách contact_ref tương ứng."""
    refs: list[str] = []

    def _sub(m: re.Match[str]) -> str:
        refs.append(vault.store(m.group()))
        return "[SĐT]"

    return _PHONE.sub(_sub, text), refs
