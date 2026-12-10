"""Chuẩn hóa tiếng Việt thực địa: bỏ dấu để so khớp, giải teencode, tách SĐT sang kho PII.

Người dân nhắn tin lúc hoảng loạn: không dấu, viết tắt, teencode, dán số điện thoại vào giữa
câu. Mọi so khớp quy tắc làm trên dạng "gấp" (folded): chữ thường, không dấu, đ→d.
"""

from __future__ import annotations

import hashlib
import logging
import re
import threading
import unicodedata

log = logging.getLogger(__name__)

# Đổi khi dạng so khớp đổi (luật trích xuất chạy trên dạng này). F06 T008, T009: bước số và đơn vị, số ghép bằng chữ.
NORMALISER_VERSION = "vi-norm-2026.12.11"

_PHONE = re.compile(r"(?<![\d.])(?:\+?84|0)[\s.-]?(?:3|5|7|8|9)(?:[\s.-]?\d){8}(?!\d)")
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


# Bỏ dấu câu nhưng giữ dấu chấm, phẩy nằm giữa hai chữ số: "1,5" và "1.5" là MỘT số (AC-F06-06).
_PUNCT = re.compile(r"(?<!\d)[.,]|[.,](?!\d)|[^\w\s.,]", re.UNICODE)


def expand_teencode(folded: str) -> str:
    words = _PUNCT.sub(" ", folded).split()
    return " ".join(TEENCODE.get(w, w) for w in words)


# ------------------------------------------------------------------ số và đơn vị (F06 T008, research R-04)
# Chạy trên dạng gấp, TRƯỚC khi giải teencode: chữ đơn ngay sau số là đơn vị ("80 t" là 80 tuổi, "1,5 m" là 1,5 mét),
# không phải "tôi" hay "mình". "2t" luôn là 2 tuổi, không đoán là tháng. "1m6", "1m2" (mét rưỡi kiểu nói) giữ nguyên
# vì sau "m" còn chữ số, không có ranh giới từ.
_NUM_UNITS: tuple[tuple[re.Pattern[str], str], ...] = (
    (re.compile(r"(?<![\d.,])(\d{1,3}) ?(?:t|tuoi)\b"), r"\1 tuoi"),
    (re.compile(r"(?<![\d.,])(\d{1,2}) ?(?:th|thg|thang)\b"), r"\1 thang"),
    (re.compile(r"(?<![\d.,])(\d+(?:[.,]\d+)?) ?m\b"), r"\1 met"),
    (re.compile(r"(?<![\d.,])(\d+)(tuan|ngay|nguoi)\b"), r"\1 \2"),
)


def _numbers_and_units(folded: str) -> str:
    for rx, repl in _NUM_UNITS:
        folded = rx.sub(repl, folded)
    return folded


# ------------------------------------------------------------------ số ghép bằng chữ (F06 T009, research R-05)
# Ngữ pháp đóng, chỉ áp dụng khi cả cụm chữ số đứng NGAY trước danh từ đếm, để không đổi nhầm "ba ngoai", "nam liet".
# Cụm phải đọc được trọn vẹn; cụm thừa chữ ("hai mot nguoi": "hai mốt" hay "hai, một"?, "ong ba hai nguoi") giữ nguyên,
# không đoán. "vai", "may", "chuc" (ước lượng) không thuộc ngữ pháp nên không bao giờ thành số.
_DIGIT = {"mot": 1, "hai": 2, "ba": 3, "bon": 4, "nam": 5, "sau": 6, "bay": 7, "tam": 8, "chin": 9}
_ALONE = {k: v for k, v in _DIGIT.items() if k != "mot"} | {"muoi": 10}  # như _COUNT_WORDS của luật cũ
_AFTER_TENS = _DIGIT | {"tu": 4, "lam": 5}  # "hai mươi mốt", "hai mươi tư", "mười lăm"
_NUMBER_WORDS = frozenset(_DIGIT) | {"muoi", "tu", "lam"}
_COUNT_NOUNS = frozenset(
    {"nguoi", "mang", "chau", "dua", "be", "tre", "thang", "tuoi", "ngay", "tuan", "ho", "nhan"}
)


def _parse_number_words(run: list[str]) -> int | None:
    if len(run) == 1:
        return _ALONE.get(run[0])
    if len(run) == 2:
        if run[0] == "muoi" and run[1] in _AFTER_TENS:
            return 10 + _AFTER_TENS[run[1]]
        if run[1] == "muoi" and run[0] in _DIGIT and run[0] != "mot":
            return 10 * _DIGIT[run[0]]
        return None
    if len(run) == 3 and run[1] == "muoi" and run[0] in _DIGIT and run[0] != "mot" and run[2] in _AFTER_TENS:
        return 10 * _DIGIT[run[0]] + _AFTER_TENS[run[2]]
    return None


def _number_words(text: str) -> str:
    words = text.split()
    out: list[str] = []
    for i, w in enumerate(words):
        is_noun = w in _COUNT_NOUNS and (w != "nhan" or (i + 1 < len(words) and words[i + 1] == "khau"))
        if is_noun:
            j = len(out)
            while j > 0 and out[j - 1] in _NUMBER_WORDS:
                j -= 1
            value = _parse_number_words(out[j:]) if j < len(out) else None
            if value is not None:
                del out[j:]
                out.append(str(value))
        out.append(w)
    return " ".join(out)


def fold_words(text: str) -> str:
    """Gấp + bỏ dấu câu, KHÔNG giải teencode (giữ chữ cái đầu tên người như "bà H.")."""
    return " ".join(_NON_WORD.sub(" ", fold(text)).split())


def normalize_for_match(text: str) -> str:
    """Dạng so khớp cho bộ quy tắc: gấp → số và đơn vị → bỏ dấu câu (giữ số thập phân) → giải teencode → số bằng chữ.

    Bước số chạy trước teencode. Lỗi bất ngờ ở các bước mới rơi về đường cũ (gấp + giải teencode) và chỉ ghi cảnh báo
    loại lỗi, không ghi văn bản tin (FR-005).
    """
    folded = fold(text)
    try:
        return _number_words(expand_teencode(_numbers_and_units(folded)))
    except Exception as exc:
        log.warning(
            "bộ chuẩn hóa %s lỗi (%s), dùng dạng gấp + teencode", NORMALISER_VERSION, type(exc).__name__
        )
        return expand_teencode(folded)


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
    if digits.startswith("84"):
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


# Số máy bàn "0 2x", 10–11 chữ số kể cả mã vùng (0257 3823 456, 024.3825.1234, +84 24 3825 1234). Đặt một lần ở đây,
# cùng chỗ với mẫu di động ``_PHONE``, để nhật ký (F02), cổng tiếp nhận (F05) và chuẩn hóa (F06) dùng chung.
LANDLINE = re.compile(r"(?<![\d.])(?:\+?84[\s.-]?|0)2\d(?:[\s.-]?\d){7,8}(?!\d)")
