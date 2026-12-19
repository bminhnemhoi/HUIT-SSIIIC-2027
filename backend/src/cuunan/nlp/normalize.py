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
from collections.abc import Set as AbstractSet

log = logging.getLogger(__name__)

# Đổi khi dạng so khớp đổi (luật trích xuất chạy trên dạng này). F06 T008, T009: bước số và đơn vị, số ghép bằng chữ.
NORMALISER_VERSION = "vi-norm-2026.12.11"

# Dấu ngăn giữa các chữ số của SĐT: khoảng trắng, ".", "-", chữ nổi trống U+2800 (nhìn như dấu cách) và khung phím số
# U+20E3 của emoji "0️⃣9️⃣…" (chữ số + U+FE0F + U+20E3; U+FE0F đã bị ``strip_invisible`` bỏ trước đó).
PHONE_SEP = r"[\s.\-\u2800\u20e3]"
# Khoảng giữa hai chữ số của một SĐT: tối đa ba khoảng trắng (kể cả chữ nổi trống), hoặc một dấu "-", "." hay "," có
# khoảng trắng hai bên ("0900 - 000 - 125", "0900  000 126", "0900,000,123"), dấu ")" đóng đầu số ("(090) 0000123",
# "(+84) 900000123", gộp từ #16), hoặc khung phím số của emoji. Không nhận
# "/" và ":" để ngày giờ ("05/11/2025 09:30") không thành SĐT liên lạc; POL-003 vẫn chặn các dạng đó trước LLM đám mây.
PHONE_GAP = r"(?:[\s\u2800]{0,3}[-.,][\s\u2800]{0,3}|[\s\u2800\u20e3]{1,3}|\)[\s\u2800]{0,3})"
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


def to_nfc_clean(text: str) -> str:
    """Đưa văn bản về dạng tổ hợp sẵn NFC và bỏ ký tự vô hình (F06 T012, AC-F06-09)."""
    return unicodedata.normalize("NFC", strip_invisible(text))


def fold(text: str) -> str:
    """Chữ thường, bỏ dấu, bỏ ký tự vô hình, đ→d, gộp khoảng trắng. Dùng cho so khớp, không để hiển thị."""
    text = to_nfc_clean(text).replace("Đ", "D").replace("đ", "d")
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


class PiiVault:
    """Kho PII tách riêng (bất biến 6). Bản này giữ trong bộ nhớ; bản bền ở tệp riêng là ``store/vault.py`` (F03 T017).

    Các bước AI chỉ nhận ``contact_ref`` dạng ``pii://contact/<băm>``; chỉ bàn trực và đội
    được giao mới tra ra số thật qua ``reveal()`` (có ghi nhật ký ở tầng API).
    """

    def __init__(self, salt: bytes | None = None, *, contact_key: bytes | None = None) -> None:
        self._data: dict[str, str] = {}
        self._lock = threading.Lock()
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
        self._put(ref, canonical_phone(phone))
        return ref

    def _put(self, ref: str, value: str) -> None:
        with self._lock:
            self._data[ref] = value

    def close(self) -> None:
        """Nhả tệp của kho (bản bền). Bản bộ nhớ không có gì để nhả."""

    def reveal(self, ref: str) -> str | None:
        return self._data.get(ref)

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


def redact_phones(text: str, vault: PiiVault) -> tuple[str, list[str]]:
    """Thay mọi SĐT (di động và máy bàn) trong văn bản bằng ``[SĐT]`` và trả về danh sách contact_ref tương ứng."""
    refs: list[str] = []

    def _sub(m: re.Match[str]) -> str:
        refs.append(vault.store(m.group()))
        return "[SĐT]"

    # Di động trước, máy bàn sau (đầu số không chồng nhau): contact_ref đầu tiên là số di động nếu tin có cả hai.
    return LANDLINE.sub(_sub, PHONE.sub(_sub, text)), refs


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


# ------------------------------------------------------------------ che tên cho bản gửi ra ngoài (F06 T019, AC-F06-13)
# Bộ từ nhận diện tên thống nhất với ``pii_patterns.py`` (nhánh feat/goong-geo): danh xưng có dấu và không dấu, từ
# không phải tên (giữ cụm thân tộc như "bà ngoại", "bà con", "ông bà"), họ phổ biến và tên đệm "Văn"/"Thị".
NAME_MASK = "[TÊN]"
_HONORIFICS_VI = frozenset(
    unicodedata.normalize("NFC", w)
    for w in ("ông", "bà", "anh", "chị", "em", "cô", "chú", "bác", "cháu", "cụ", "dì", "mợ", "thím", "cậu")
)
_HONORIFICS_PLAIN = frozenset(fold(w) for w in _HONORIFICS_VI)
_DIACRITIC_HONORIFICS = _HONORIFICS_VI - {"anh", "em"}
_NOT_A_NAME = frozenset(
    unicodedata.normalize("NFC", w)
    for w in (
        "con", "nội", "ngoại", "già", "cả", "ấy", "đó", "này", "kia", "ta", "nó", "mình", "và", "với",
        "ở", "tại", "bị", "đã", "đang", "cần", "kẹt", "lão", "bà", "ông", "cụ", "cháu", "chủ", "hàng",
        "xóm", "cũng", "thì", "mà", "đi", "về", "lên", "xuống", "không", "có", "được", "phải", "nhà",
        "mẹ", "bầu", "bé", "em", "chị", "anh", "ý", "giáo", "mấy", "nào", "đâu", "gì", "trong", "ngoài",
        "trên", "dưới", "thôn", "buôn", "ấp", "làng", "khu", "tổ", "xã", "phường", "huyện", "tỉnh",
        "thị", "đường", "số", "người", "tôi", "tui", "chúng", "gọi", "nhờ", "ơi", "ạ",
    )
)  # fmt: skip
_NOT_A_NAME_ASCII = frozenset(fold(w) for w in _NOT_A_NAME)
_SURNAMES = frozenset(
    unicodedata.normalize("NFC", w)
    for w in (
        "nguyễn", "trần", "lê", "phạm", "hoàng", "huỳnh", "phan", "vũ", "võ", "đặng", "bùi", "đỗ",
        "hồ", "ngô", "dương", "lý",
    )
)  # fmt: skip
_SURNAMES_ASCII = frozenset(fold(w) for w in _SURNAMES)
_MIDDLE_NAMES = frozenset({"văn", "thị"})
_MIDDLE_NAMES_ASCII = frozenset({"van", "thi"})
_STREET_WORDS = frozenset(
    {"đường", "phố", "đ", "hẻm", "ngõ", "kiệt", "duong", "pho", "d", "hem", "ngo", "kiet", "khu", "ql"}
)
_WORD_TOKEN = re.compile(r"\w+", re.UNICODE)
_MAX_NAME_WORDS = 4


def _is_name_token(honorific: str, token: str) -> bool:
    if not token[:1].isalpha():
        return False
    low = unicodedata.normalize("NFC", token.lower())
    not_name = _NOT_A_NAME_ASCII if not has_diacritics(low) else _NOT_A_NAME
    if low in not_name:
        return False
    if token[0].isupper():
        return True
    h_nfc = unicodedata.normalize("NFC", honorific.lower())
    return h_nfc in _DIACRITIC_HONORIFICS


def _is_full_name_at(words: list[re.Match[str]], text: str, i: int) -> int:
    """Trả về chỉ số kết thúc (exclusive) nếu ``words[i:]`` là họ + tên đệm + tên, ngược lại 0."""
    if i + 2 >= len(words):
        return 0
    a, b, c = words[i], words[i + 1], words[i + 2]
    if not (text[a.end() : b.start()].isspace() and text[b.end() : c.start()].isspace()):
        return 0
    if not c.group()[:1].isalpha():
        return 0
    sa = unicodedata.normalize("NFC", a.group().lower())
    sb = unicodedata.normalize("NFC", b.group().lower())
    surname = sa in _SURNAMES or (not has_diacritics(sa) and sa in _SURNAMES_ASCII)
    middle = sb in _MIDDLE_NAMES or (not has_diacritics(sb) and sb in _MIDDLE_NAMES_ASCII)
    if not (surname and middle):
        return 0
    if fold(sb) == "thi" and fold(c.group()) in {"tran", "xa"}:
        return 0
    if i > 0 and text[words[i - 1].end() : a.start()].isspace():
        prev = unicodedata.normalize("NFC", words[i - 1].group().lower())
        if prev in _STREET_WORDS:
            return 0
    end_idx = i + 3
    if (
        end_idx < len(words)
        and text[words[end_idx - 1].end() : words[end_idx].start()].isspace()
        and words[end_idx].group()[0].isupper()
        and unicodedata.normalize("NFC", words[end_idx].group().lower()) not in _NOT_A_NAME
    ):
        end_idx += 1
    return end_idx


def mask_for_external(text: str) -> str:
    """Che cụm "danh xưng + tên riêng" và họ tên đầy đủ thành ``[TÊN]`` trước khi gửi tới mô hình bên ngoài.

    Giữ nguyên cụm thân tộc ("bà ngoại", "bà con", "ông bà"), số đếm ("ba nguoi") và tên đường
    ("đường Nguyễn Thị Minh Khai"). Hàm thuần, gọi hai lần cho cùng kết quả (AC-F06-13).
    """
    s = to_nfc_clean(text)
    words = list(_WORD_TOKEN.finditer(s))
    spans: list[tuple[int, int]] = []
    i = 0
    while i < len(words):
        w = words[i]
        # Không đụng bên trong dấu ngoặc vuông đã che ("[SĐT]", "[TÊN]")
        if w.start() > 0 and s[w.start() - 1] == "[":
            i += 1
            continue
        if is_title(w.group(), _HONORIFICS_VI, _HONORIFICS_PLAIN):
            j = i + 1
            if (
                j < len(words)
                and s[words[j - 1].end() : words[j].start()].isspace()
                and _is_name_token(w.group(), words[j].group())
            ):
                j += 1
                while (
                    j < len(words)
                    and j - i <= _MAX_NAME_WORDS
                    and s[words[j - 1].end() : words[j].start()].isspace()
                    and words[j].group()[0].isupper()
                    and unicodedata.normalize("NFC", words[j].group().lower()) not in _NOT_A_NAME
                ):
                    j += 1
                span_end = words[j - 1].end()
                # Tên viết tắt một chữ cái kèm dấu chấm ("chi H."): gộp cả dấu chấm vào "[TÊN]"
                if len(words[j - 1].group()) == 1 and span_end < len(s) and s[span_end] == ".":
                    span_end += 1
                spans.append((w.start(), span_end))
                i = j
                continue
        full_end = _is_full_name_at(words, s, i)
        if full_end:
            spans.append((w.start(), words[full_end - 1].end()))
            i = full_end
            continue
        i += 1
    for start, end in reversed(spans):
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
    cleaned = LANDLINE.sub(" ", PHONE.sub(" ", cleaned))
    norm = " ".join(normalize_for_match(cleaned).split())
    return hashlib.sha256(norm.encode("utf-8")).hexdigest()[:16]
