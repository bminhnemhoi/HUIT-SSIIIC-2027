"""Chuẩn hóa tiếng Việt thực địa: bỏ dấu để so khớp, giải teencode, tách SĐT sang kho PII.

Người dân nhắn tin lúc hoảng loạn: không dấu, viết tắt, teencode, dán số điện thoại vào giữa
câu. Mọi so khớp quy tắc làm trên dạng "gấp" (folded): chữ thường, không dấu, đ→d.
"""

from __future__ import annotations

import hashlib
import re
import threading
import unicodedata

# Dấu ngăn giữa các chữ số của SĐT: khoảng trắng, ".", "-", chữ nổi trống U+2800 (nhìn như dấu cách) và khung phím số
# U+20E3 của emoji "0️⃣9️⃣…" (chữ số + U+FE0F + U+20E3; U+FE0F đã bị ``strip_invisible`` bỏ trước đó).
PHONE_SEP = r"[\s.\-\u2800\u20e3]"
_PHONE = re.compile(rf"(?<![\d.])(?:\+?84|0){PHONE_SEP}?(?:3|5|7|8|9)(?:{PHONE_SEP}?\d){{8}}\u20e3?(?!\d)")
# Ký tự máy bỏ qua khi hiển thị (Default_Ignorable_Code_Point) mà KHÔNG thuộc Cf: dấu nối tổ hợp U+034F, ký tự lấp chỗ
# tiếng Hàn, nguyên âm câm tiếng Khmer, bộ chọn biến thể (tiếng Mông Cổ, emoji, khối bổ sung) và các mã còn trống trong
# cùng dải. Không có dấu thanh tiếng Việt nào ở đây: U+0300, U+0301, U+0303, U+0309, U+0323 vẫn giữ.
_IGNORABLE = re.compile(
    r"[\u034f\u115f\u1160\u17b4\u17b5\u180b-\u180f\u2065\u3164\ufe00-\ufe0f\uffa0\ufff0-\ufff8\U000e0000-\U000e0fff]"
)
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


def strip_invisible(text: str) -> str:
    """Bỏ ký tự vô hình: định dạng Unicode Cf (dấu cách độ rộng 0, ZWJ, BOM, gạch nối mềm) và các ký tự máy bỏ qua
    khi hiển thị dù không thuộc Cf (bộ chọn biến thể U+FE0F của emoji, dấu nối tổ hợp U+034F, ký tự lấp chỗ U+3164…).

    Dán từ Zalo hay Facebook hay kèm các ký tự này giữa một từ ("k\u200bẹt") hay giữa các chữ số của SĐT
    ("0900\u034f000123"): từ bị tách đôi và quy tắc bỏ sót, SĐT không bị che mà lọt qua cả POL-003.
    """
    return _IGNORABLE.sub("", "".join(ch for ch in text if unicodedata.category(ch) != "Cf"))


def fold(text: str) -> str:
    """Chữ thường, bỏ dấu, bỏ ký tự vô hình, đ→d, gộp khoảng trắng. Dùng cho so khớp, không để hiển thị."""
    text = strip_invisible(text).replace("Đ", "D").replace("đ", "d")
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
    if digits.startswith("00"):  # tiền tố quốc tế "00": "0084 900 000 123" là "+84 900 000 123"
        digits = digits[2:]
    if digits.startswith("84"):
        digits = "0" + digits[2:]
    return digits


def looks_like_phone(raw: str) -> bool:
    """Ô SĐT có dáng số điện thoại: 9–15 chữ số sau khi chuẩn hóa (số nước ngoài tới 15 chữ số theo E.164).

    Chỉ để loại ô rác "không có", "0", "-": số thật quá dài cũng phải giữ, nếu không đội không gọi lại được.
    """
    return 9 <= len(canonical_phone(raw)) <= 15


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
