"""Chuẩn hóa tiếng Việt thực địa: bỏ dấu để so khớp, giải teencode, tách SĐT sang kho PII.

Người dân nhắn tin lúc hoảng loạn: không dấu, viết tắt, teencode, dán số điện thoại vào giữa
câu. Mọi so khớp quy tắc làm trên dạng "gấp" (folded): chữ thường, không dấu, đ→d.
"""

from __future__ import annotations

import hashlib
import hmac
import logging
import re
import secrets
import threading
import unicodedata
from collections.abc import Callable, Iterable, Iterator
from collections.abc import Set as AbstractSet
from contextlib import contextmanager
from contextvars import ContextVar
from datetime import datetime
from typing import Any

from cuunan.nlp.spoken_numbers import digits_from_speech

log = logging.getLogger(__name__)

# Đổi khi dạng so khớp đổi (luật trích xuất chạy trên dạng này). F06 T008, T009: bước số và đơn vị, số ghép bằng chữ.
NORMALISER_VERSION = "vi-norm-2026.12.11"

# Dấu ngăn giữa các chữ số của SĐT: khoảng trắng, ".", "-", chữ nổi trống U+2800 (nhìn như dấu cách) và khung phím số
# U+20E3 của emoji "0️⃣9️⃣…" (chữ số + U+FE0F + U+20E3; U+FE0F đã bị ``strip_invisible`` bỏ trước đó).
PHONE_SEP = r"[\s.\-\u2800\u20e3]"
# Khoảng giữa hai chữ số của một SĐT: tối đa ba khoảng trắng (kể cả chữ nổi trống), hoặc một dấu "-", ".", "," hay "_" có
# khoảng trắng hai bên ("0900 - 000 - 125", "0900  000 126", "0900,000,123"), dấu ")" đóng đầu số ("(090) 0000123",
# "(+84) 900000123", gộp từ #16), hoặc khung phím số của emoji. Không nhận
# "/" và ":" để ngày giờ ("05/11/2025 09:30") không thành SĐT liên lạc; POL-003 vẫn chặn các dạng đó trước LLM đám mây.
PHONE_GAP = r"(?:[\s\u2800]{0,3}[-.,_][\s\u2800]{0,3}|[\s\u2800\u20e3]{1,3}|\)[\s\u2800]{0,3})"
# Chữ số trong SĐT: chấp nhận chữ O/o gõ nhầm thay số 0 khi đứng cạnh chữ số hoặc O/o khác ("O900000123", "09OO000123"),
# không bắt chữ "o" đứng riêng của tiếng Việt. Ranh giới đầu (?<!\d)(?<!\d\.) cho phép số dính sau chữ ("sdt0900000123",
# "gọi0900000123") hay sau viết tắt có dấu chấm ("lh.0900000123") nhưng không đụng phần thập phân dài của tọa độ
# ("12.0900000123"). Riêng đầu số gõ bằng chữ O thì trước nó không được là chữ cái ("tao900000123" không phải SĐT).
_PHONE_BOUNDARY = r"(?<!\d)(?<!\d\.)"
_LETTER_O_HEAD = r"(?<![A-Za-zÀ-ỹ])[Oo]"
_PHONE_DIGIT = r"(?:\d|(?<=[\dOo])[Oo]|[Oo](?=[\dOo]))"
# Đầu số: "0"/"O", hoặc mã nước 84 viết "84", "+84", "0084", kể cả "+84 (0) 900 …"
_PHONE_HEAD = rf"(?:\(?(?:\+|00)?84\)?(?:{PHONE_GAP}?\([0Oo]\))?|\(?0|{_LETTER_O_HEAD}){PHONE_GAP}?"
PHONE = re.compile(rf"{_PHONE_BOUNDARY}{_PHONE_HEAD}[35789](?:{PHONE_GAP}?{_PHONE_DIGIT}){{8}}\u20e3?(?!\d)")
_PHONE = PHONE  # tên cũ
# Số di động gõ thiếu số 0 đầu ("900000123", "900 000 123"). Chín chữ số cũng có thể là số tiền hay mã khác, nên cổng tiếp
# nhận chỉ nhận khi có chữ báo số điện thoại đứng trước; POL-003 chặn cả khi không có chữ đó.
_CUT = r"[ .\-_]?"
NINE_DIGITS = (
    rf"(?=[35789])(?:\d{{3}}{_CUT}\d{{3}}{_CUT}\d{{3}}|\d{{2}}{_CUT}\d{{3}}{_CUT}(?:\d{{4}}|\d{{2}}{_CUT}\d{{2}}))"
    rf"(?!{_CUT}\d)(?!\s*(?:đồng|dong|vnd|đ|d)\b)"
)
_LABELLED_NINE = re.compile(
    r"(?<!\w)(?:sđt|sdt|đt|dt|(?:điện|dien)\s(?:thoại|thoai)|phone|tel|hotline|zalo|lh|(?:liên|lien)\s(?:hệ|he|lạc|lac)"
    r"|gọi|goi|alo|số|so)(?:[\s:.\-]{1,3}(?:là|la|số|so|cho|qua|của|cua|em|tôi|toi|mình|minh|nhà|nha)){0,3}[\s:.\-]{1,3}"
    rf"(?P<number>{NINE_DIGITS})",
    re.IGNORECASE,
)
# Chữ số ngoài 0-9 (toàn khổ "０９", Ả Rập "٠٩"): đổi từng ký tự một nên vị trí trong văn bản không đổi
_OTHER_DIGIT = re.compile(r"[^\D0-9]")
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
    "bthuong": "binh thuong",
    "bthg": "binh thuong",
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


def whole_text(text: str) -> str:
    """Bỏ nửa emoji (nửa cặp thay thế UTF-16, do ô nhập hay cổng tin cắt chữ giữa chừng); hai nửa đứng liền nhau thì
    ghép lại. Python giữ được ký tự này nhưng không mã hóa UTF-8 được: nhật ký, kho bền và điểm dừng đều ném lỗi."""
    try:
        text.encode()
    except UnicodeEncodeError:
        return text.encode("utf-16", "surrogatepass").decode("utf-16", "ignore")
    return text


def whole_data(value: Any) -> Any:
    """``whole_text`` cho mọi chuỗi (cả khóa) của một giá trị dạng JSON."""
    if isinstance(value, str):
        return whole_text(value)
    if isinstance(value, dict):
        return {whole_data(k): whole_data(v) for k, v in value.items()}
    if isinstance(value, list):
        return [whole_data(v) for v in value]
    if isinstance(value, tuple):
        return tuple(whole_data(v) for v in value)
    return value


class _WithoutCategory(dict[int, int | None]):
    """Bảng cho ``str.translate``: bỏ các ký tự thuộc một nhóm Unicode. Mỗi ký tự chỉ hỏi ``unicodedata`` một lần."""

    def __init__(self, category: str) -> None:
        super().__init__()
        self._category = category

    def __missing__(self, code: int) -> int | None:
        kept = None if unicodedata.category(chr(code)) == self._category else code
        self[code] = kept
        return kept


_NO_FORMAT = _WithoutCategory("Cf")


def strip_invisible(text: str) -> str:
    """Bỏ ký tự vô hình: định dạng Unicode Cf (dấu cách độ rộng 0, ZWJ, BOM, gạch nối mềm) và các ký tự máy bỏ qua
    khi hiển thị dù không thuộc Cf (bộ chọn biến thể U+FE0F của emoji, dấu nối tổ hợp U+034F, ký tự lấp chỗ U+3164…).

    Dán từ Zalo hay Facebook hay kèm các ký tự này giữa một từ ("k\u200bẹt") hay giữa các chữ số của SĐT
    ("0900\u034f000123"): từ bị tách đôi và quy tắc bỏ sót, SĐT không bị che mà lọt qua cả POL-003.
    """
    return _IGNORABLE.sub("", whole_text(text).translate(_NO_FORMAT))


def to_nfc_clean(text: str) -> str:
    """Đưa văn bản về dạng tổ hợp sẵn NFC và bỏ ký tự vô hình (F06 T012, AC-F06-09)."""
    return unicodedata.normalize("NFC", strip_invisible(text))


def _without_marks(decomposed: str) -> str:
    """Bỏ dấu thanh, dấu mũ (loại Mn). Chỉ tra loại của các ký tự KHÁC NHAU (vài chục) thay vì từng ký tự: hàm này chạy
    nhiều lượt trên mỗi tin, và tin dài phải xong trong 50 ms (AC-F06-03)."""
    for ch in set(decomposed):
        if unicodedata.category(ch) == "Mn":
            decomposed = decomposed.replace(ch, "")
    return decomposed


def fold(text: str) -> str:
    """Chữ thường, bỏ dấu, bỏ ký tự vô hình, đ→d, gộp khoảng trắng. Dùng cho so khớp, không để hiển thị."""
    text = to_nfc_clean(text).replace("Đ", "D").replace("đ", "d")
    no_marks = _without_marks(unicodedata.normalize("NFD", text))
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


# Một lần đọc tin gấp đi gấp lại cùng một đoạn hơn mười lần. Bộ nhớ này chỉ sống trong một lần đọc rồi bỏ: không giữ nội dung
# tin của dân trong tiến trình.
_FOLDED: ContextVar[dict[Any, str] | None] = ContextVar("folded_texts", default=None)


@contextmanager
def folding_each_text_once() -> Iterator[None]:
    """Trong khối ``with``, ``normalize_for_match`` gấp mỗi đoạn văn bản đúng một lần. Lồng nhau thì dùng chung khối ngoài."""
    if _FOLDED.get() is not None:
        yield
        return
    token = _FOLDED.set({})
    try:
        yield
    finally:
        _FOLDED.reset(token)


def once_per_message(rewrite: Callable[[str], str], text: str) -> str:
    """``rewrite(text)``, nhớ lại trong khối ``folding_each_text_once`` như ``normalize_for_match``."""
    known = _FOLDED.get()
    if known is None:
        return rewrite(text)
    if (rewrite, text) not in known:
        known[rewrite, text] = rewrite(text)
    return known[rewrite, text]


def normalize_for_match(text: str) -> str:
    """Dạng so khớp cho bộ quy tắc: gấp → số và đơn vị → bỏ dấu câu (giữ số thập phân) → giải teencode → số bằng chữ.

    Bước số chạy trước teencode. Lỗi bất ngờ ở các bước mới rơi về đường cũ (gấp + giải teencode) và chỉ ghi cảnh báo
    loại lỗi, không ghi văn bản tin (FR-005).
    """
    known = _FOLDED.get()
    if known is None:
        return _fold_for_match(text)
    if text not in known:
        known[text] = _fold_for_match(text)
    return known[text]


def _fold_for_match(text: str) -> str:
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


def is_title(word: str, accented: AbstractSet[str], plain: AbstractSet[str]) -> bool:
    """Từ là danh xưng đứng trước tên người ("bà Lan", "ong Tu"), so theo dấu.

    Từ có dấu phải đúng dạng có dấu trong ``accented`` (NFC, chữ thường): "đi", "cầu", "có", "cũ", "chủ" không phải
    "dì", "cậu", "cô", "cụ", "chú". Từ không dấu so với ``plain`` (dạng gấp). Dùng chung cho bộ che tên của nhật ký và
    khóa tên người của bộ gộp; mỗi nơi tự chọn danh sách của mình.
    """
    w = unicodedata.normalize("NFC", strip_invisible(word).lower())
    return w in accented if has_diacritics(w) else w in plain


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
    if re.search(r"\d", raw):
        raw = re.sub(r"(?<=[\dOo])[Oo]|[Oo](?=[\dOo])", "0", raw)
    digits = re.sub(r"\D", "", raw)
    if digits.startswith("00"):  # tiền tố quốc tế "00": "0084 900 000 123" là "+84 900 000 123"
        digits = digits[2:]
    if digits.startswith("840"):  # "+84 (0) 900 000 123": số 0 trung kế viết trong ngoặc
        digits = digits[2:]
    elif digits.startswith("84"):
        digits = "0" + digits[2:]
    return digits


def looks_like_phone(raw: str) -> bool:
    """Ô SĐT có dáng số điện thoại: 9–15 chữ số sau khi chuẩn hóa (số nước ngoài tới 15 chữ số theo E.164).

    Chỉ để loại ô rác "không có", "0", "-": số thật quá dài cũng phải giữ, nếu không đội không gọi lại được.
    """
    return 9 <= len(canonical_phone(raw)) <= 15


def phone_hash(phone: str, key: bytes) -> str:
    """Tạo mã tham chiếu có khóa cho số liên lạc đã chuẩn hóa."""
    return hmac.digest(key, canonical_phone(phone).encode(), "sha256").hex()[:32]


_ACCOUNT = "pii://account/"


class PiiVault:
    """Kho PII tách riêng (bất biến 6). Bản này giữ trong bộ nhớ; bản bền ở tệp riêng là ``store/vault.py`` (F03 T017).

    Các bước AI chỉ nhận ``contact_ref`` dạng ``pii://contact/<băm>``; chỉ bàn trực và đội
    được giao mới tra ra số thật qua ``reveal()`` (có ghi nhật ký ở tầng API).
    """

    def __init__(self, salt: bytes | None = None, *, contact_key: bytes | None = None) -> None:
        self._data: dict[str, str] = {}
        self._lock = threading.Lock()
        # Lúc cất gần nhất của từng khóa trong lần chạy này: bộ nối kênh cất khóa trước khi tin vào kho, nên ``remove``
        # không xóa khóa vừa cất. ``clock`` do bàn trực đặt (giờ kịch bản khi phát lại); ``None`` thì không ghi.
        self.clock: Callable[[], datetime] | None = None
        self._put_at: dict[str, datetime] = {}
        # Muối của băm vị trí (F02 D7): của nơi triển khai (CUUNAN_LEDGER_SALT) hoặc ngẫu nhiên cho phiên này.
        self._salt = salt or secrets.token_bytes(16)
        self._contact_key = contact_key or secrets.token_bytes(32)

    def location_hash(self, lat: float, lon: float) -> str:
        """Băm có muối của một tọa độ, cho nhật ký thay tọa độ thô (AC-F02-10).

        Không dò ngược được từ lưới tọa độ khi không có muối; người giữ muối đối chiếu được hai lần ghim cùng chỗ.
        """
        point = f"{lat:.5f},{lon:.5f}".encode()
        return hashlib.sha256(self._salt + point).hexdigest()[:16]

    def identifier_hash(self, value: str) -> str:
        """HMAC-SHA-256 có khóa của một định danh ngoài (mã người dùng của kênh…), cho nhật ký (F02 mục 3.2 quy tắc 3).

        SHA-256 trần dò ngược được khi không gian giá trị nhỏ, như số điện thoại.
        """
        return hmac.new(self._salt, value.encode(), hashlib.sha256).hexdigest()[:16]

    def store(self, phone: str) -> str:
        ref = f"pii://contact/{phone_hash(phone, self._contact_key)}"
        abroad = foreign_phones(phone)  # giữ dấu "+", nếu không thì không gọi lại được từ Việt Nam
        self._put(ref, abroad[0][2] if abroad else canonical_phone(phone))
        return ref

    def _put(self, ref: str, value: str) -> None:
        with self._lock:
            self._touch(ref)
            self._data[ref] = value

    def _touch(self, ref: str) -> None:
        if self.clock is not None:
            self._put_at[ref] = self.clock()

    def refs(self) -> list[str]:
        """Mọi khóa đang có giá trị (không trả giá trị)."""
        with self._lock:
            return list(self._data)

    def remove(self, refs: Iterable[str], *, put_before: datetime) -> list[str]:
        """Xóa giá trị theo hạn lưu; trả các khóa vừa xóa. Khóa được cất từ ``put_before`` trở đi thì giữ: có thể nó thuộc
        một tin đang vào."""
        with self._lock:
            gone = [
                r
                for r in refs
                if r in self._data and ((at := self._put_at.get(r)) is None or at < put_before)
            ]
            self._erase(gone)
            for ref in gone:
                del self._data[ref]
                self._put_at.pop(ref, None)
            return gone

    def _erase(self, refs: list[str]) -> None:
        """Xóa ở bản bền, trước khi quên trong bộ nhớ. Bản bộ nhớ không có gì để xóa."""

    def close(self) -> None:
        """Nhả tệp của kho (bản bền). Bản bộ nhớ không có gì để nhả."""

    def reveal(self, ref: str) -> str | None:
        """Số điện thoại của khóa. Tài khoản nhắn tin không gọi được: chỉ trả số mà người đó tự ghi trong tin."""
        return self._data.get(f"{ref}/phone" if ref.startswith(_ACCOUNT) else ref)

    def has_phone(self, ref: str | None) -> bool:
        value = self.reveal(ref) if ref is not None else None
        return value is not None and looks_like_phone(value)

    def store_account(self, channel: str, user_id: str) -> str:
        """Mã cuộc trò chuyện do Zalo hay Telegram cấp, để trả lời đúng người: ``pii://account/<băm có khóa>``."""
        digest = hmac.digest(self._contact_key, f"{channel}:{user_id}".encode(), "sha256").hex()[:32]
        self._put(ref := f"{_ACCOUNT}{digest}", user_id)
        return ref

    def reveal_account(self, ref: str) -> str | None:
        return self._data.get(ref) if ref.startswith(_ACCOUNT) else None

    def link_phone(self, account_ref: str, phone_ref: str) -> None:
        """Người nhắn qua tài khoản có ghi số trong tin: bàn trực và đội gọi được số đó. Số ghi sau thay số ghi trước."""
        phone = self.reveal(phone_ref)
        if phone is not None and account_ref.startswith(_ACCOUNT):
            self._put(f"{account_ref}/phone", phone)

    def store_geo(self, lat: float, lon: float) -> str:
        """Tọa độ ghi trong ảnh (GPS của EXIF, F21 R-06): chỉ là gợi ý, cất ở đây dạng ``pii://geo/<băm có muối>``.

        Bản ghi ảnh, nhật ký và mô hình chỉ thấy khóa; ``reveal_geo`` dành cho bàn trực khi cán bộ bấm xem.
        """
        ref = f"pii://geo/{self.location_hash(lat, lon)}"
        self._put(ref, f"{lat:.6f},{lon:.6f}")
        return ref

    def reveal_geo(self, ref: str) -> tuple[float, float] | None:
        raw = self._data.get(ref) if ref.startswith("pii://geo/") else None
        if raw is None:
            return None
        lat, lon = raw.split(",")
        return float(lat), float(lon)

    def __len__(self) -> int:
        return len(self._data)


def ascii_digits(text: str) -> str:
    """Chữ số toàn khổ hay của hệ chữ khác thành 0-9, từng ký tự một."""
    return _OTHER_DIGIT.sub(lambda m: str(int(m.group())), text)


def redact_phones(text: str, vault: PiiVault) -> tuple[str, list[str]]:
    """Thay mọi SĐT (di động, máy bàn, số nước ngoài có "+" hay "00") trong văn bản bằng ``[SĐT]`` và trả về danh sách contact_ref tương ứng.

    Kể cả số đọc bằng chữ, chữ số toàn khổ và số thiếu số 0 đầu có chữ báo ("sdt 900000123")."""
    refs: list[str] = []

    def _sub(m: re.Match[str]) -> str:
        refs.append(vault.store(m.group()))
        return "[SĐT]"

    def _sub_nine(m: re.Match[str]) -> str:
        refs.append(vault.store("0" + re.sub(r"\D", "", m["number"])))
        return text[m.start() : m.start("number")] + "[SĐT]"

    text = ascii_digits(digits_from_speech(text))
    # Số nước ngoài che trước, nếu không một đoạn giữa của nó bị đọc thành số trong nước; khóa của nó xếp sau cùng.
    abroad = foreign_phones(text)
    for start, end, _ in reversed(abroad):
        text = text[:start] + "[SĐT]" + text[end:]
    # Di động trước, máy bàn sau (đầu số không chồng nhau): contact_ref đầu tiên là số di động nếu tin có cả hai.
    text = PHONE.sub(_sub, text)
    text = _LABELLED_NINE.sub(_sub_nine, text)
    text = LANDLINE.sub(_sub, text)
    return text, refs + [vault.store(number) for _, _, number in abroad]


# Số máy bàn "0 2x", 10–11 chữ số kể cả mã vùng (0257 3823 456, (0257) 3823-456, 024.3825.1234, +84 24 3825 1234).
# Đặt một lần ở đây, cùng chỗ với mẫu di động ``PHONE``: cổng tiếp nhận (``redact_phones``, F05), POL-003 và nhật ký
# (F02) dùng chung. Đầu số và khoảng giữa các chữ số theo cùng luật với số di động (``PHONE_GAP``).
LANDLINE = re.compile(
    rf"{_PHONE_BOUNDARY}(?:"
    rf"\([0Oo]{PHONE_GAP}?2\d{PHONE_GAP}?\d\){PHONE_GAP}?{_PHONE_DIGIT}(?:{PHONE_GAP}?{_PHONE_DIGIT}){{6}}"
    rf"|\([0Oo]{PHONE_GAP}?2\d\){PHONE_GAP}?{_PHONE_DIGIT}(?:{PHONE_GAP}?{_PHONE_DIGIT}){{6,7}}"
    rf"|{_PHONE_HEAD}2\d(?:{PHONE_GAP}?{_PHONE_DIGIT}){{7,8}}"
    rf")\u20e3?(?!\d)"
)


# ------------------------------------------------------------------ số nước ngoài (F43 AC-F43-17, phần của gói VN)
# Chỉ nhận khi có "+" hay "00" và mã nước thật khác 84 đứng trước, nên không đụng số trong nước. Trước "00" không được là
# chữ số, dấu thập phân hay giờ ("17:00 20-11-2025", "17h00 …"). Mã nước theo E.164, các chữ số của mã viết liền nhau.
_COUNTRY = (
    r"(?:1|7|2[07]|3[0-469]|4[013-9]|5[1-8]|6[0-6]|8[126]|9[0-58]"
    r"|2[1-689]\d|3[578]\d|42\d|5[09]\d|6[789]\d|8[0578]\d|9[679]\d)"
)
_FOREIGN_HEAD = re.compile(rf"\(?(?:(?<!\d)\+|(?<!\d)(?<!\d[.,:hHgG])00){PHONE_GAP}?(?P<cc>{_COUNTRY})")
_NEXT_GROUP = re.compile(rf"(?P<gap>(?:{PHONE_GAP})?)\(?(?P<digits>\d+)")
# Số chữ số sau mã nước (không kể số 0 trung kế), cho các nước hay có người thân của người gặp nạn. Biết độ dài thì con số
# đứng ngay sau ("+65 9000 0001 5 người kẹt") không bị nuốt. Nước không có ở đây dùng khoảng rộng.
_NATIONAL_DIGITS = {
    "1": (10, 10), "7": (10, 10), "33": (9, 9), "44": (9, 10), "48": (9, 9), "60": (8, 10), "61": (9, 9), "62": (9, 12),
    "63": (8, 10), "65": (8, 8), "66": (8, 9), "81": (9, 10), "82": (8, 10), "86": (10, 11), "95": (8, 10), "420": (9, 9),
    "670": (7, 8), "673": (7, 7), "852": (8, 8), "853": (8, 8), "855": (8, 9), "856": (8, 10), "886": (8, 9),
}  # fmt: skip
_MONEY = re.compile(r"(?:[.,]000){2,}$")
_CURRENCY = re.compile(r"\s*(?:đồng|dong|vnđ|vnd|đ|d)\b", re.IGNORECASE)
_DECIMAL = re.compile(r"[+-]?\d{1,3}[.,]\d{3,}(?!\d)")
_DECIMAL_PAIR = re.compile(rf"(?<![\d.,]){_DECIMAL.pattern}(?:\s*[,;]\s*|\s+){_DECIMAL.pattern}")


def foreign_phones(text: str) -> list[tuple[int, int, str]]:
    """Các số điện thoại nước ngoài: (đầu, cuối, dạng E.164 để gọi lại)."""
    pairs = [m.span() for m in _DECIMAL_PAIR.finditer(text)]  # cặp tọa độ có dấu "+"
    found: list[tuple[int, int, str]] = []
    at = 0
    while head := _FOREIGN_HEAD.search(text, at):
        at = head.end()
        if any(a <= head.end() <= b for a, b in pairs):
            continue
        end, national = _national_number(text, head)
        if national and not _MONEY.search(text[head.start() : end]) and not _CURRENCY.match(text, end):
            found.append((head.start(), end, f"+{head['cc']}{national}"))
            at = end
    return found


def _national_number(text: str, head: re.Match[str]) -> tuple[int, str]:
    """(Chỗ kết thúc, các chữ số sau mã nước); không đủ dáng một số điện thoại thì chữ số là chuỗi rỗng."""
    cc = head["cc"]
    shortest, longest = _NATIONAL_DIGITS.get(cc, (8, 13) if len(cc) == 2 else (7, 12))
    end, digits = head.end(), ""
    while group := _NEXT_GROUP.match(text, end):
        enough = len(digits) >= shortest
        spaced = any(ch.isspace() or ch == "," for ch in group["gap"])
        if enough and spaced and (len(group["digits"]) < 3 or _starts_a_local_phone(text, group)):
            break
        longer = (digits + group["digits"]).removeprefix("0")  # "+66 080 …", "+44 (0)7700 …"
        if len(longer) > longest and enough:
            break
        end, digits = group.end(), longer
    # Gõ thừa vài chữ số vẫn che; dài hơn số dài nhất của E.164 thì là mã khác
    fits = (
        shortest <= len(digits) <= 15 - len(cc)
        and digits[0] != "0"
        and (cc != "1" or digits[0] in "23456789")
    )
    return end, digits if fits else ""


def _starts_a_local_phone(text: str, group: re.Match[str]) -> bool:
    at = group.start("digits")
    return any(rx.match(text, at) is not None for rx in (PHONE, LANDLINE))


def replace_phones(text: str, mark: str) -> str:
    """Thay mọi số điện thoại, trong và ngoài nước, bằng ``mark``; không cất số nào."""
    for start, end, _ in reversed(foreign_phones(text)):
        text = text[:start] + mark + text[end:]
    return LANDLINE.sub(mark, PHONE.sub(mark, text))


# ------------------------------------------------------------------ che tên cho bản gửi ra ngoài (F06 T019, AC-F06-13)
# Dùng lại trực tiếp bộ nhận diện tên của ``cuunan.policy.pii_patterns`` (đã gộp từ nhánh feat/goong-geo #162):
# một định nghĩa duy nhất cho cả POL-007 và bước che gửi ra mô hình đám mây, không giữ bản sao thứ hai.
NAME_MASK = "[TÊN]"
_WORD_TOKEN = re.compile(r"\w+", re.UNICODE)
_MAX_NAME_WORDS = 4


def mask_for_external(text: str) -> str:
    """Che cụm "danh xưng + tên riêng" và họ tên đầy đủ thành ``[TÊN]`` trước khi gửi tới mô hình bên ngoài.

    Giữ nguyên cụm thân tộc ("bà ngoại", "bà con", "ông bà"), số đếm ("ba nguoi") và tên đường
    ("đường Nguyễn Thị Minh Khai"). Hàm thuần, gọi hai lần cho cùng kết quả (AC-F06-13).
    """
    from cuunan.policy import pii_patterns

    s = to_nfc_clean(text)
    words = list(_WORD_TOKEN.finditer(pii_patterns.without_shouting(s)))  # cùng độ dài: vị trí dùng cho ``s``
    word_strs = [m.group() for m in words]
    spans: list[tuple[int, int]] = []

    def full_name(k: int) -> bool:
        spaced = k + 2 < len(words) and all(
            s[words[n].end() : words[n + 1].start()].isspace() for n in (k, k + 1)
        )
        return spaced and pii_patterns.full_name_at(word_strs, k)

    def name_end(k: int) -> int:
        """Chỉ số ngay sau từ cuối của tên bắt đầu ở ``k``: che hết tên, không để lại tên riêng sau họ và đệm."""
        full = full_name(k)
        n = k + (3 if full else 1)
        # Họ tên đủ được dài thêm một từ ("Nguyễn Thị Lan Anh Thư"); chữ in hoa cả từ thì không, để khỏi che lan
        limit = _MAX_NAME_WORDS + (full and not word_strs[k].isupper())
        while n < len(words) and n - k < limit:
            gap = s[words[n - 1].end() : words[n].start()]
            word = word_strs[n]
            in_name = word[0].isupper() and word.isalpha() and word.lower() not in pii_patterns.PLACE_MARKERS
            if gap not in {"'", "\u2019"} and not (gap.isspace() and in_name):
                break
            n += 1
        if word_strs[n - 1].islower():  # viết thường: "nguyễn thị mỹ lan", "chị lan anh"
            rest = n
            while rest < len(words) and s[words[rest - 1].end() : words[rest].start()].isspace():
                rest += 1
            n += pii_patterns.trailing_given_name(word_strs[n:rest])
        return n

    def following(k: int) -> str:
        spaced = k + 1 < len(words) and s[words[k].end() : words[k + 1].start()].isspace()
        return word_strs[k + 1] if spaced else ""

    i = 0
    while i < len(words):
        w = words[i]
        # Không đụng bên trong dấu ngoặc vuông đã che ("[SĐT]", "[TÊN]")
        if w.start() > 0 and s[w.start() - 1] == "[":
            i += 1
            continue
        before = word_strs[i - 1] if i and s[words[i - 1].end() : w.start()].isspace() else ""
        title = w.group()
        if title.lower() in pii_patterns.HONORIFICS and not pii_patterns.titles_a_place(before, title):
            j = i + 1
            if (
                j < len(words)
                and s[words[j - 1].end() : words[j].start()].isspace()
                and pii_patterns.name_follows(title, words[j].group(), following(j))
            ):
                j = name_end(j)
                span_end = words[j - 1].end()
                # Tên viết tắt một chữ cái kèm dấu chấm ("chi H."): gộp cả dấu chấm vào "[TÊN]"
                if len(words[j - 1].group()) == 1 and span_end < len(s) and s[span_end] == ".":
                    span_end += 1
                spans.append((w.start(), span_end))
                i = j
                continue
        if full_name(i):
            end_idx = name_end(i)
            spans.append((w.start(), words[end_idx - 1].end()))
            i = end_idx
            continue
        i += 1
    for start, end in reversed(spans):
        s = s[:start] + NAME_MASK + s[end:]
    for start, end in reversed(pii_patterns.framed_name_spans(s)):
        s = s[:start] + NAME_MASK + s[end:]
    return s


# ------------------------------------------------------------------ dấu vân tay văn bản (F06 T034, AC-F06-18)
_PHONE_TAG = re.compile(r"\[s(?:đ|d)t\]", re.IGNORECASE)


def fingerprint(text: str) -> str:
    """Dấu vân tay 16 ký tự hex từ dạng so khớp sau khi bỏ dấu che SĐT và gộp khoảng trắng.

    Hai tin chỉ khác dấu, hoa thường, khoảng trắng, dấu câu, teencode hay số điện thoại (đã che) cho cùng dấu vân
    tay; khác số người hay tên thôn cho dấu vân tay khác nhau. F06 chỉ tính dấu vân tay; F10 dùng để đếm nguồn.
    """
    cleaned = _PHONE_TAG.sub(" ", to_nfc_clean(text))
    cleaned = replace_phones(cleaned, " ")
    norm = " ".join(normalize_for_match(cleaned).split())
    return hashlib.sha256(norm.encode("utf-8")).hexdigest()[:16]
