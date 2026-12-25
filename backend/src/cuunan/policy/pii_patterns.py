"""Mẫu nhận diện PII dùng chung cho các luật chính sách (POL-003, POL-007) và bước che dữ liệu.

Hàm thuần, không gọi mạng. Cố ý bắt rộng (thà chặn nhầm một truy vấn còn hơn để lọt SĐT/tên ra ngoài).
"""

from __future__ import annotations

import re
from itertools import pairwise

from cuunan.nlp.normalize import (
    LANDLINE,
    NINE_DIGITS,
    PHONE,
    ascii_digits,
    fold,
    foreign_phones,
    strip_invisible,
)

__all__ = [
    "EMAIL",
    "HONORIFICS",
    "HONORIFICS_VI",
    "MIDDLE_NAMES",
    "MIDDLE_NAMES_ASCII",
    "PHONE",
    "SURNAMES",
    "SURNAMES_ASCII",
    "framed_name_spans",
    "full_name_at",
    "has_coordinates",
    "has_full_name",
    "has_honorific_name",
    "has_person_name",
    "has_phone_or_email",
    "name_follows",
    "system_ids",
]

EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")

# Danh xưng đứng trước tên người: "bà Nguyễn Thị Lan", "anh Tuấn", "ba Lan" (không dấu).
HONORIFICS_VI = frozenset(
    {"ông", "bà", "anh", "chị", "em", "cô", "chú", "bác", "cháu", "cụ", "dì", "mợ", "thím"}
)
HONORIFICS = HONORIFICS_VI | frozenset(
    {"ong", "ba", "chi", "co", "chu", "bac", "chau", "cu", "di", "mo", "thim"}
)
# Danh xưng CÓ DẤU không nhập nhằng với từ khác ("bà" khác "ba" = số ba): khi đó cả tên viết thường
# ("bà lan") cũng là tên người, trừ các từ dưới đây ("bà con", "ông bà", "cụ già"...).
_DIACRITIC_HONORIFICS = HONORIFICS_VI - {"anh", "em"}
_NOT_A_NAME = frozenset(
    {
        "con", "nội", "ngoại", "già", "cả", "ấy", "đó", "này", "kia", "ta", "nó", "mình", "và", "với",
        "ở", "tại", "bị", "đã", "đang", "cần", "kẹt", "lão", "bà", "ông", "cụ", "cháu", "chủ", "hàng",
        "xóm", "cũng", "thì", "mà", "đi", "về", "lên", "xuống", "không", "có", "được", "phải", "nhà",
        "mẹ", "bầu", "bé", "em", "chị", "anh", "ý", "giáo", "mấy", "nào", "đâu", "gì", "trong", "ngoài",
        "trên", "dưới", "thôn", "buôn", "ấp", "làng", "khu", "tổ", "xã", "phường", "huyện", "tỉnh",
        "thị", "đường", "số",
    }
)  # fmt: skip
_NOT_A_NAME_ASCII = frozenset(fold(w) for w in _NOT_A_NAME)

# Họ phổ biến (khoảng 90% dân số) và tên đệm "Văn"/"Thị": dấu hiệu họ tên đầy đủ không kèm danh xưng.
SURNAMES = frozenset(
    {
        "nguyễn", "trần", "lê", "phạm", "hoàng", "huỳnh", "phan", "vũ", "võ", "đặng", "bùi", "đỗ",
        "hồ", "ngô", "dương", "lý",
    }
)  # fmt: skip
SURNAMES_ASCII = frozenset(fold(s) for s in SURNAMES)
MIDDLE_NAMES = frozenset({"văn", "thị"})
MIDDLE_NAMES_ASCII = frozenset({"van", "thi"})
# Từ đứng trước tên đường/khu đặt theo tên người ("đường Nguyễn Thị Minh Khai", "khu đô thị"...)
_STREET_WORDS = frozenset(
    {"đường", "phố", "đ", "hẻm", "ngõ", "kiệt", "duong", "pho", "d", "hem", "ngo", "kiet", "khu", "ql"}
)

# Vị trí của người dân viết trong văn bản tự do: tọa độ thập phân ("12.8896, 109.257", "12,8896 109,257"
# kiểu dấu phẩy thập phân), độ-phút (12°53'), và Plus Code ("8X2V+QH", "7P2X8X2V+QH").
_COORDS = re.compile(r"(?<![\d.,])-?\d{1,3}[.,]\d{2,}\s*[,;/\s]\s*-?\d{1,3}[.,]\d{2,}(?![\d.,]?\d)")
_DMS = re.compile(r"\d{1,3}\s*°\s*\d{1,2}\s*['′]")
_PLUS_CODE = re.compile(
    r"(?<![0-9A-Za-z])[23456789CFGHJMPQRVWX]{4,8}\+[23456789CFGHJMPQRVWX]{2,3}(?![0-9A-Za-z])", re.I
)
_WORD_EDGE = re.compile(r"^[^\w]+|[^\w]+$")
# Dấu che do hệ thống đặt ("ông [TÊN]", "chị [SĐT]"): đứng sau danh xưng thì không phải tên người
_MASKED = re.compile(r"^[^\w\[]*\[(?:TÊN|SĐT)\]")


# Lưới cuối, rộng hơn mẫu của cổng tiếp nhận: chuỗi mở đầu như một SĐT ("0", "84", "+84", "0084", có thể trong ngoặc)
# còn ít nhất 9 chữ số khi bỏ các dấu ngăn ngắn giữa chúng ("0900/000/127", "(0257) 3823 456"). Ngày giờ kiểu
# "05/11/2025 09:30" cũng bị chặn: chặn nhầm chỉ làm lời gọi đó không ra ngoài, còn lọt thì SĐT ra nước ngoài.
# Tọa độ ("12.8896, 109.2570") không mở đầu bằng 0 hay 84 nên không bị chặn (tọa độ có luật riêng ở POL-007).
_DIGIT_RUN = re.compile(r"(?<![\w.])\(?(?:\+|00)?(?:84|0)(?:(?:[^\w\n]|_){0,3}\d){8}")
# SĐT đọc thành chữ ("không chín không ... một hai ba"), hay gặp ở lời phiên âm cuộc gọi: chín chữ số liền nhau trở lên, mở
# đầu bằng "không" hoặc "tám bốn". Chạy trên dạng gấp. Lời đếm người không bao giờ có chín chữ số liền nhau.
_SPOKEN_RUN = re.compile(
    r"\b(?:khong|0|tam\W{1,3}bon)(?:\W{1,3}(?:\d|khong|mot|hai|ba|bon|tu|nam|lam|sau|bay|tam|chin)\b){8}"
)
# Chín chữ số của một số di động thiếu số 0 đầu ("900000123"), không cần chữ báo số điện thoại; số tiền thì không tính
_NINE_RUN = re.compile(rf"(?<![\w.,]){NINE_DIGITS}", re.IGNORECASE)


# Mã do ``domain.models.new_id`` sinh và có mặt trong lời nhắc gửi mô hình: tiền tố, một gạch nối, đúng 10 chữ số hệ 16.
# Mã toàn chữ số ("ev-0305723291") có dáng SĐT nhưng không phải SĐT. Chỉ miễn đúng dáng này: chữ hoa, khoảng trắng, dấu
# chấm hay thêm một chữ số đều vẫn bị xét như SĐT. Số người dân viết trong tin đã bị che ở cổng tiếp nhận trước đó.
_SYSTEM_ID = re.compile(r"(?<![\w-])(?:ev|inc|plan)-[0-9a-f]{10}(?![\w-])")


def system_ids(text: str) -> list[str]:
    """Các mã bằng chứng, sự vụ, phương án có trong văn bản, đúng dáng ``new_id`` sinh."""
    return _SYSTEM_ID.findall(text)


def has_phone_or_email(text: str) -> bool:
    """SĐT di động, máy bàn, số nước ngoài, dãy số kiểu SĐT, SĐT đọc thành chữ hay email, kể cả khi bị chèn ký tự vô hình
    ("0900\u200b000123").

    Dùng chung cho POL-003 (LLM đám mây) và POL-007 (dịch vụ bản đồ trực tuyến): một nơi duy nhất để siết.
    Mã nội bộ (``system_ids``) không tính là số. Bên nhận văn do mô hình viết phải tự đối chiếu mã với danh sách mã thật,
    để "ev-" không thành lối đưa một số ra ngoài (xem ``gate_rationale``)."""
    # Thay mã bằng một chữ cái, không xóa trắng: "ev-0305723291@example.com" vẫn còn dáng email. Làm trước khi bỏ ký tự
    # vô hình: mã bị chèn ký tự lạ không phải mã máy sinh.
    plain = strip_invisible(_SYSTEM_ID.sub("x", text))
    plain = ascii_digits(plain)
    return (
        any(rx.search(plain) for rx in (PHONE, LANDLINE, _DIGIT_RUN, _NINE_RUN, EMAIL))
        or bool(_SPOKEN_RUN.search(fold(plain)))
        or bool(foreign_phones(plain))
    )


def has_coordinates(text: str) -> bool:
    """Có tọa độ (thập phân, độ-phút) hoặc Plus Code trong văn bản tự do không."""
    return bool(_COORDS.search(text) or _DMS.search(text) or _PLUS_CODE.search(text))


def _bare(word: str) -> str:
    return _WORD_EDGE.sub("", word)


def name_follows(honorific: str, word: str) -> bool:
    """``word`` đứng ngay sau danh xưng ``honorific`` có phải (một phần) tên người không.

    Viết hoa chữ cái đầu thì là tên. Với danh xưng có dấu ("bà", "ông", "chị"...) thì cả tên viết thường
    ("bà lan") cũng là tên, trừ các cụm thường gặp như "bà con", "ông bà", "bà ở thôn...".
    Viết thường sau danh xưng không dấu ("ba nguoi", "ba thôn") không bị coi là tên.
    """
    bare = _bare(word)
    if not bare[:1].isalpha():
        return False
    if bare[:1].isupper():
        return True
    if _bare(honorific).lower() not in _DIACRITIC_HONORIFICS:
        return False
    low = bare.lower()
    return low not in (_NOT_A_NAME_ASCII if fold(low) == low else _NOT_A_NAME)


def has_honorific_name(text: str) -> bool:
    """Có cụm "danh xưng + tên" (dấu hiệu tên người) không, xem ``name_follows``.

    Chỉ xét hai từ liền nhau trong cùng một vế (không cắt qua dấu phẩy/chấm).
    """
    words = text.split()
    for a, b in pairwise(words):
        if a[-1:] in ",.;:!?)" or _bare(a).lower() not in HONORIFICS or _MASKED.match(b):
            continue
        if name_follows(a, b):
            return True
    return False


def full_name_at(words: list[str], i: int) -> bool:
    """``words[i:i+3]`` có phải họ tên đầy đủ "Nguyễn Văn A" / "lê thị hoa" / "nguyen van a" không.

    Dấu hiệu: họ phổ biến + tên đệm "Văn"/"Thị" + một từ nữa, trong cùng một vế. Bỏ qua khi đứng sau
    từ chỉ đường, khu, trường, xã, thôn ("đường Nguyễn Thị Minh Khai", "trường Nguyễn Văn Trỗi", "khu đô thị") vì đó là
    địa danh, và "thị trấn".
    """
    if i + 2 >= len(words):
        return False
    a, b, c = words[i], words[i + 1], words[i + 2]
    if a[-1:] in ",.;:!?)" or b[-1:] in ",.;:!?)" or not _bare(c)[:1].isalpha():
        return False
    sa, sb = _bare(a).lower(), _bare(b).lower()
    surname = sa in SURNAMES or (fold(sa) == sa and sa in SURNAMES_ASCII)
    middle = sb in MIDDLE_NAMES or (fold(sb) == sb and sb in MIDDLE_NAMES_ASCII)
    if not (surname and middle):
        return False
    if fold(sb) == "thi" and fold(_bare(c)) in {"tran", "xa"}:  # "thị trấn", "thị xã"
        return False
    return not (i > 0 and _bare(words[i - 1]).lower() in _STREET_WORDS | _NAMED_AFTER)


def has_full_name(text: str) -> bool:
    """Có họ tên đầy đủ (không cần danh xưng) ở bất kỳ vị trí nào, xem ``full_name_at``."""
    words = text.split()
    return any(full_name_at(words, i) for i in range(len(words)))


def has_person_name(text: str) -> bool:
    """Tên người theo một trong hai dấu hiệu: danh xưng + tên, hoặc họ + tên đệm + tên."""
    return has_honorific_name(text) or has_full_name(text)


# ------------------------------------------------------------------ tên nhận ra nhờ khung câu (POL-003)
# Chỉ dùng cho văn bản gửi mô hình đám mây. POL-007 không dùng: câu hỏi địa chỉ thường chỉ có tên đường trần ("Trần Hưng
# Đạo, Tuy Hòa"), chặn theo khung này thì không tra được địa chỉ nào như vậy.
_WORD = re.compile(r"\w+")
_SELF = frozenset(
    {"tôi", "tui", "mình", "em", "con", "cháu", "anh", "chị", "cô", "chú", "bác", "toi", "minh", "chau"}
)
_KIN = frozenset({"cậu", "dượng", "mự", "bé", "thầy", "bố", "mẹ", "má", "vợ", "chồng", "bạn", "thằng"})
# Từ chỉ loại địa danh hay công trình: tên người đứng sau là tên của nơi đó ("trường THPT Trần Quốc Tuấn"). Không có
# "nhà", "gia đình", "cho": "nhà Trần Quốc Tuấn" là nhà của một người.
_HAMLETS = frozenset(
    {"thôn", "thon", "buôn", "buon", "ấp", "ap", "xóm", "xom", "tổ", "tdp", "kp", "khóm", "khu", "đội"}
)
_NAMED_AFTER = (_HAMLETS - {"đội"}) | frozenset(
    {
        "trường", "truong", "học", "thpt", "thcs", "ptth", "xã", "xa", "phường", "phuong", "làng", "cầu", "chợ", "viện",
    }
)  # fmt: skip
_PLACE_TYPES = _STREET_WORDS | _NAMED_AFTER | frozenset(
    {
        "th", "mn", "non", "p", "bản", "vực", "huyện", "huyen", "quận", "tỉnh", "tp", "tx", "tt", "trấn", "chùa", "đền",
        "miếu", "thờ", "đảo", "hồ", "đập", "kênh", "ga", "bến", "cảng", "tượng", "đài", "trạm", "lộ", "lô", "dãy",
        "block", "tòa", "lớp",
    }
)  # fmt: skip
_PLACE_PAIRS = frozenset({("ngã", "tư"), ("ngã", "ba"), ("nga", "tu"), ("nga", "ba"), ("công", "viên")})
# Giới từ nơi chốn: "ở Trần Hưng Đạo" là con đường, không phải một người
_AT = frozenset(
    {"ở", "o", "tại", "tai", "gần", "gan", "trên", "dưới", "dọc", "ngoài", "qua", "đoạn", "tuyến", "ngay"}
)
# Sau "tôi là", "vợ", "bé"... mà gặp các từ này thì là chức vụ, quan hệ hay nơi chốn, không phải tên
_NOT_A_NAME_HERE = _PLACE_TYPES | frozenset(
    {
        "nhà", "nha",
        "trưởng", "phó", "chủ", "bí", "cán", "người", "bộ", "đội", "giáo", "hàng", "hội", "y", "việt", "là", "thật", "họ",
        "đầy", "khác", "chưa", "trai", "gái", "nguoi", "ông", "bà", "anh", "chị", "em", "cô", "chú", "bác", "cậu", "mẹ", "bố", "vợ",
    }
)  # fmt: skip
# "Hồ Sông Hinh", "Hồ Chí Minh", "Phan Rang Tháp Chàm": mở đầu bằng một họ nhưng là địa danh
_PLACE_STARTS = {
    "hồ": frozenset({"sông", "hòn", "thủy", "núi", "suối", "đồng", "chứa", "chí", "tây", "gươm"}),
    "phan": frozenset({"rang", "thiết", "ri", "rí"}),
}
# Không dấu thì "duong", "ho", "do", "vo" còn là đường, hồ, đổ, vỡ
_CLEAR_SURNAMES_ASCII = SURNAMES_ASCII - {"duong", "ho", "do", "vo"}
# Chữ đầu câu viết hoa đứng trước họ tên ("Cứu Trần Quốc Tuấn"); chữ viết hoa khác là phần đầu của một địa danh
_BEFORE_A_PERSON = frozenset(
    {"cứu", "cuu", "nhà", "đình", "tìm", "tim", "có", "giúp", "gọi", "người", "báo", "cho"}
)
_MAX_NAME_WORDS = 4


def framed_name_spans(text: str) -> list[tuple[int, int]]:
    """Các đoạn là tên người theo khung câu, ngoài hai dấu hiệu của ``has_person_name``:

    - tự xưng: "em tên Tuấn", "tên em là Hương", "tôi là Tuấn";
    - danh xưng viết tắt: "c.Hoa", "a. Tuấn", "a Tuấn";
    - từ chỉ quan hệ không có trong ``HONORIFICS``: "cậu Minh", "vợ Tuấn", "bé Na";
    - họ phổ biến và ít nhất hai chữ viết hoa nữa: "Trần Quốc Tuấn".

    Tên đứng sau từ chỉ nơi ("đường", "trường", "xã", "thôn"), sau số nhà, giới từ nơi chốn, hay trong dãy tên đường thì
    bỏ qua. Không thấy được: "Nguyễn Lan" đứng trần, tên viết thường ngoài khung "tên", và tin viết hoa cả câu.
    """
    words = list(_WORD.finditer(text))
    found: list[tuple[int, int]] = []
    places: set[int] = (
        set()
    )  # chữ cuối của một họ tên đã nhận là địa danh, để xét tiếp dãy "đường Lê Lợi, Trần Phú"
    i = 0
    while i < len(words):
        start = _framed_at(text, words, i, places)
        if start is None:
            i += 1
            continue
        end = _name_end(text, words, start)
        found.append((words[start].start(), words[end - 1].end()))
        i = end
    return found


def _low(words: list[re.Match[str]], i: int) -> str:
    return words[i].group().lower() if 0 <= i < len(words) else ""


def _spaced(text: str, words: list[re.Match[str]], i: int) -> bool:
    """Từ ``i`` và từ sau nó chỉ cách nhau khoảng trắng."""
    return i + 1 < len(words) and text[words[i].end() : words[i + 1].start()].isspace()


def _named(text: str, words: list[re.Match[str]], i: int) -> bool:
    """Như ``_spaced``, thêm dấu hai chấm của dòng khai "Tên: Tuấn"."""
    return _spaced(text, words, i) or (
        i + 1 < len(words) and text[words[i].end() : words[i + 1].start()].strip() == ":"
    )


def _shout(word: str) -> bool:
    return len(word) > 1 and word.isupper()


def _proper(words: list[re.Match[str]], i: int) -> bool:
    """Từ viết hoa chữ đầu có thể là tên người."""
    word = words[i].group()
    return word[0].isupper() and word.isalpha() and word.lower() not in _NOT_A_NAME_HERE


def _framed_at(text: str, words: list[re.Match[str]], i: int, places: set[int]) -> int | None:
    """Vị trí chữ đầu của tên nếu khung câu mở ở từ ``i``."""
    word, low = words[i].group(), _low(words, i)
    if words[i].start() > 0 and text[words[i].start() - 1] == "[":  # "[TÊN]", "[SĐT]"
        return None
    if (
        low in {"tên", "ten"}
        and _low(words, i - 1) not in _PLACE_TYPES
        and _low(words, i - 2) not in _PLACE_TYPES
    ):
        j, own = i, _low(words, i - 1) in _SELF
        if (
            _spaced(text, words, j)
            and _low(words, j + 1) in _SELF | {"bé"}
            and _low(words, j + 2) in {"là", "la"}
        ):
            j, own = j + 1, True
        if _spaced(text, words, j) and _low(words, j + 1) in {"là", "la"}:
            j += 1
        if _named(text, words, j):
            after = words[j + 1].group()
            if _proper(words, j + 1) and not (_shout(after) and _shout(word)):
                return j + 1
            plain = own and after.isalpha() and after.islower() and len(after) > 1
            if plain and after not in _NOT_A_NAME_HERE | _NOT_A_NAME and fold(after) not in _NOT_A_NAME_ASCII:
                return j + 1
        return None
    if low in _SELF and _low(words, i + 1) in {"là", "la"}:
        ok = _spaced(text, words, i) and _spaced(text, words, i + 1) and _proper(words, i + 2)
        ok = ok and not _shout(words[i + 2].group())
        return i + 2 if ok and (_low(words, i + 2), _low(words, i + 3)) != ("công", "an") else None
    if low in _KIN and _spaced(text, words, i):
        return i + 1 if _proper(words, i + 1) and not _shout(words[i + 1].group()) else None
    if low in {"a", "b", "c", "e", "o"} and i + 1 < len(words) and _short_title(text, words, i):
        return i + 1
    return i if _bare_full_name(text, words, i, places) else None


def _short_title(text: str, words: list[re.Match[str]], i: int) -> bool:
    """ "c.Hoa", "a. Tuấn", "a Tuấn". Chữ hoa kèm khoảng trắng thì không: "khu B. Nước lên" là hết câu."""
    letter, gap = words[i].group(), text[words[i].end() : words[i + 1].start()]
    allowed = {"."} if letter.isupper() else {".", ". "} | ({" "} if letter in {"a", "c"} else set())
    before, name = _low(words, i - 1), words[i + 1].group()
    if gap not in allowed or (i > 0 and text[words[i].start() - 1] in "./-"):
        return False
    return (
        _proper(words, i + 1)
        and len(name) > 1
        and not _shout(name)
        and not before[-1:].isdigit()
        and (before not in _PLACE_TYPES)
    )


def _bare_full_name(text: str, words: list[re.Match[str]], i: int, places: set[int]) -> bool:
    """Họ phổ biến và hai chữ viết hoa nữa, không đứng sau dấu hiệu của một địa danh."""
    low = _low(words, i)
    word = words[i].group()
    if not word[0].isupper() or not (low in SURNAMES or (fold(low) == low and low in _CLEAR_SURNAMES_ASCII)):
        return False
    n = _run_end(text, words, i)
    before = _low(words, i - 1)
    gap = text[words[i - 1].end() : words[i].start()] if i > 0 else ""
    in_list = i - 1 in places and gap.strip() in {",", "-", "\u2013", "/", ""}
    joined = i - 2 in places and before in {"và", "với", "va", "voi"}
    house_number = (
        before[:1].isdigit() and _low(words, i - 2) not in _HAMLETS
    )  # "thôn 3 Trần Quốc Tuấn" là người
    named_place = (gap.isspace() or gap in {".", ". "}) and (
        house_number or before in _PLACE_TYPES | _AT or (_low(words, i - 2), before) in _PLACE_PAIRS
    )
    inside = gap.isspace() and words[i - 1].group()[0].isupper() and before not in _BEFORE_A_PERSON
    if in_list or joined or named_place or inside or _low(words, i + 1) in _PLACE_STARTS.get(low, ()):
        places.add(n - 1)
        return False
    if n - i < 3 or not all(w.group().isalpha() for w in words[i:n]):
        return False
    # Viết hoa cả câu thì chữ hoa không còn là dấu hiệu; chỉ họ tên viết hoa ("cứu TRẦN QUỐC TUẤN với") thì còn
    around = [w.group() for w in (*words[max(i - 1, 0) : i], *words[i + 3 : i + 4])]
    return not (all(_shout(w.group()) for w in words[i : i + 3]) and any(map(_shout, around)))


def _run_end(text: str, words: list[re.Match[str]], start: int) -> int:
    """Hết dãy chữ viết hoa liền nhau từ ``start``; dừng ở chữ thứ sáu, đủ để biết dãy dài hơn một tên người."""
    n = start + 1
    while n < min(len(words), start + _MAX_NAME_WORDS + 2) and _spaced(text, words, n - 1):
        if not words[n].group()[0].isupper():
            break
        n += 1
    return n


def _name_end(text: str, words: list[re.Match[str]], start: int) -> int:
    """Chỉ số ngay sau chữ cuối của tên. Quá bốn chữ viết hoa liền nhau thì phần sau là địa danh: lấy ba chữ."""
    n = _run_end(text, words, start)
    if n - start <= _MAX_NAME_WORDS:
        return n
    return start + (3 if _low(words, start) in SURNAMES | SURNAMES_ASCII else 1)
