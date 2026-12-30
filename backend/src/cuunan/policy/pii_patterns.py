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
        "thị", "đường", "số", "lập",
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

    Viết hoa chữ cái đầu thì là tên; khi cả danh xưng lẫn từ sau đều viết hoa toàn bộ (tin viết hoa cả câu,
    F07 T051), từ thường dùng như "EM TÊN", "BÀ CON", "CÔ LẬP" không bị nhận nhầm là tên. Với danh xưng có dấu
    ("bà", "ông", "chị"...) thì cả tên viết thường ("bà lan") cũng là tên, trừ các cụm thường gặp.
    Viết thường sau danh xưng không dấu ("ba nguoi", "ba thôn") không bị coi là tên.
    """
    bare = _bare(word)
    if not bare[:1].isalpha():
        return False
    if bare[:1].isupper():
        if _shout(_bare(honorific)) and _shout(bare):
            low = bare.lower()
            return low not in (_LOWER_NOT_NAME_ASCII if fold(low) == low else _LOWER_NOT_NAME)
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
# "Hồ Sông Hinh", "Hồ Chí Minh", "Phan Rang Tháp Chàm", "Lý Sơn", "Hoàng Sa": mở đầu bằng một họ nhưng là địa danh hoặc từ ghép
_PLACE_STARTS = {
    "hồ": frozenset(
        {"sông", "hòn", "thủy", "núi", "suối", "đồng", "chứa", "chí", "tây", "gươm", "nước", "tràm", "cốc"}
    ),
    "phan": frozenset({"rang", "thiết", "ri", "rí"}),
    "lý": frozenset({"sơn", "nhân", "do"}),
    "hoàng": frozenset({"sa", "mai", "hóa", "su", "liên", "hôn", "loạn"}),
    "lê": frozenset({"chân", "thê", "lết"}),
    "trần": frozenset({"nhà", "trụi", "gian"}),
    "phạm": frozenset({"vi"}),
    "đỗ": frozenset({"xe"}),
    "bùi": frozenset({"ngùi"}),
    "ngô": frozenset({"khoai"}),
    "dương": frozenset({"tính"}),
    "vũ": frozenset({"bão", "lực", "khí"}),
    "võ": frozenset({"thuật"}),
}
_PLACE_STARTS_ASCII = {fold(k): frozenset(fold(v) for v in vs) for k, vs in _PLACE_STARTS.items()}
# Không dấu thì "duong", "ho", "do", "vo", "dang", "tran" còn là đường, hồ, đổ, vô/vợ, đang, tràn
_CLEAR_SURNAMES_ASCII = SURNAMES_ASCII - {"duong", "ho", "do", "vo"}
# Họ có dấu ít nhập nhằng khi viết thường toàn bộ (F07 T051): tránh "hồ chứa", "đỗ xe", "lý do", "dương tính", "lê thê"
_LOWER_SURNAMES = SURNAMES - {"hồ", "đỗ", "lý", "dương", "lê", "vũ", "võ"}
# Chữ đầu câu viết hoa đứng trước họ tên ("Cứu Trần Quốc Tuấn"); chữ viết hoa khác là phần đầu của một địa danh
_BEFORE_A_PERSON = frozenset(
    {
        "cứu",
        "cuu",
        "nhà",
        "nha",
        "đình",
        "tìm",
        "tim",
        "có",
        "co",
        "giúp",
        "giup",
        "gọi",
        "goi",
        "người",
        "báo",
        "cho",
    }
)
# Từ thường dùng trong tin cứu nạn (đại từ, động từ, giới từ, danh từ chỉ đồ vật/tình trạng) không phải tên người
# khi xét tên viết thường ngoài khung "tên" hoặc tin viết hoa cả câu (F07 T051). Cố ý KHÔNG đưa các tên riêng phổ biến
# ("an", "bình", "mai", "nam", "hoa", "lan", "minh", "sơn", "thành", "trung", "nghĩa"...) vào danh sách này.
_LOWER_NOT_NAME = (
    _NOT_A_NAME
    | _NOT_A_NAME_HERE
    | _SELF
    | _KIN
    | _AT
    | frozenset(
        {
            "tui",
            "bè",
            "sơ",
            "nhỏ",
            "lớn",
            "dân",
            "khách",
            "nạn",
            "sinh",
            "tình",
            "nguyện",
            "đoàn",
            "nhóm",
            "sĩ",
            "tá",
            "thợ",
            "lái",
            "mọi",
            "ai",
            "đây",
            "vừa",
            "sắp",
            "mới",
            "vẫn",
            "chỉ",
            "rất",
            "quá",
            "lắm",
            "hơn",
            "nhất",
            "đừng",
            "hãy",
            "xin",
            "làm",
            "ơn",
            "ơi",
            "ôi",
            "à",
            "ạ",
            "nhé",
            "nha",
            "vậy",
            "nữa",
            "lại",
            "ra",
            "vào",
            "vô",
            "tới",
            "đến",
            "từ",
            "cho",
            "của",
            "bằng",
            "tự",
            "sẽ",
            "ko",
            "còn",
            "hết",
            "thiếu",
            "muốn",
            "biết",
            "thấy",
            "nghe",
            "nói",
            "nhắn",
            "báo",
            "hỏi",
            "cứu",
            "giúp",
            "tìm",
            "chạy",
            "ngồi",
            "đứng",
            "nằm",
            "sống",
            "chết",
            "chìm",
            "đuối",
            "rét",
            "lạnh",
            "run",
            "ho",
            "ói",
            "nôn",
            "yếu",
            "nặng",
            "nhẹ",
            "khỏe",
            "ổn",
            "vác",
            "ôm",
            "bồng",
            "cõng",
            "khóc",
            "đau",
            "bụng",
            "sanh",
            "đẻ",
            "chảy",
            "máu",
            "khó",
            "thở",
            "ngất",
            "sốt",
            "thuốc",
            "gạo",
            "mì",
            "sữa",
            "trượt",
            "té",
            "ngã",
            "gãy",
            "cố",
            "hộ",
            "vài",
            "nhiều",
            "ít",
            "một",
            "hai",
            "ba",
            "bốn",
            "năm",
            "sáu",
            "bảy",
            "tám",
            "chín",
            "mười",
            "chục",
            "trăm",
            "nhưng",
            "hoặc",
            "hay",
            "nếu",
            "vì",
            "nên",
            "khi",
            "lúc",
            "giờ",
            "hôm",
            "nay",
            "đêm",
            "sáng",
            "trưa",
            "chiều",
            "tối",
            "lũ",
            "lụt",
            "mưa",
            "gió",
            "bão",
            "sông",
            "suối",
            "đầm",
            "ao",
            "sân",
            "giường",
            "bếp",
            "cửa",
            "sổ",
            "cổng",
            "vách",
            "tường",
            "phòng",
            "xe",
            "ghe",
            "thuyền",
            "xuồng",
            "đò",
            "nô",
            "điện",
            "thoại",
            "sóng",
            "mạng",
            "xăng",
            "đèn",
            "nước",
            "lúa",
            "kho",
            "chăn",
            "áo",
            "quần",
            "giấy",
            "tờ",
            "đồ",
            "đạc",
            "rút",
            "dâng",
            "xiết",
            "sâu",
            "cao",
            "nhanh",
            "chậm",
            "mặt",
            "cổ",
            "ngực",
            "đầu",
            "gối",
            "lưng",
            "chân",
            "tay",
            "mái",
            "nóc",
            "gác",
            "lầu",
            "tầng",
            "trệt",
            "lửng",
            "ngói",
            "tôn",
            "gạch",
            "đất",
            "đá",
            "bùn",
            "cây",
            "xanh",
            "đỏ",
            "trắng",
            "đen",
            "sập",
            "sụp",
            "sạt",
            "lở",
            "cuốn",
            "trôi",
            "mất",
            "liên",
            "lạc",
            "pin",
            "ngập",
            "gấp",
            "gọi",
            "sđt",
            "rồi",
            "nhờ",
            "ghé",
            "coi",
            "xem",
            "đưa",
            "di",
            "dời",
            "tán",
            "tránh",
            "trú",
            "dâu",
            "rể",
            "láng",
            "giềng",
            "chỗ",
            "nơi",
            "bên",
            "kế",
            "cạnh",
            "sau",
            "trước",
            "giữa",
            "cuối",
            "xong",
            "thôi",
            "chừ",
            "nớ",
            "mô",
            "ni",
            "răng",
            "chắc",
            "lỡ",
            "chính",
            "riêng",
            "chung",
            "cùng",
            "theo",
            "tạm",
            "thời",
            "đều",
            "cứ",
            "để",
            "mang",
            "chờ",
            "đợi",
            "gửi",
            "nhận",
            "chuyển",
            "hẹn",
            "tuần",
            "ngày",
            "tháng",
            "tuổi",
            "mét",
            "tấc",
            "phân",
            "đợt",
            "lần",
            "bữa",
            "bài",
            "chuyện",
            "tin",
            "lời",
            "câu",
            "tên",
            "mã",
            "phiếu",
            "lực",
            "lượng",
            "quyền",
            "tế",
            "cấp",
            "thương",
            "tích",
            "bệnh",
            "tim",
            "huyết",
            "áp",
            "tiểu",
            "hen",
            "suyễn",
            "thần",
            "kinh",
            "tai",
            "biến",
            "đột",
            "quỵ",
            "thai",
            "phụ",
            "sản",
            "sạc",
            "máy",
            "tín",
            "hiệu",
            "chập",
            "chờn",
            "ngắt",
            "quãng",
            "ồn",
            "kết",
            "thúc",
            "giây",
            "phút",
            "tổng",
            "tĩnh",
            "phào",
            "cám",
            "cảm",
            "đăng",
            "ký",
            "hỗ",
            "trợ",
            "giống",
            "vụ",
            "bảo",
            "hiểm",
            "văn",
            "hóa",
            "muối",
            "cá",
            "khô",
            "bao",
            "thùng",
            "gói",
            "lít",
            "đồng",
            "triệu",
            "nghìn",
            "ngàn",
            "tỷ",
            "đủ",
            "rõ",
            "sẵn",
            "sàng",
            "khẩn",
            "nguy",
            "thấp",
            "nhỉ",
            "chứ",
            "sao",
            "nhiêu",
            "sos",
            "help",
            "mn",
            "ae",
            "ad",
            "sdt",
            "dt",
            "đt",
            "tđv",
            "ng",
            "tràn",
            "vỡ",
            "bị",
            "với",
            "trời",
            "liệt",
            "dậy",
            "đỡ",
            "chừng",
            "nhịp",
            "kêu",
            "mắt",
            "mở",
            "rỉ",
            "chút",
            "bẩn",
            "lơ",
            "mơ",
            "mải",
            "mãi",
            "kịp",
            "lội",
            "bơi",
            "bám",
            "trèo",
            "leo",
            "dắt",
            "kèm",
            "ngang",
            "xoáy",
            "đục",
            "ngầu",
            "cát",
            "bờ",
            "đê",
            "cống",
            "mương",
            "ruộng",
            "vườn",
            "cầu",
            "ngầm",
            "tròn",
            "vuông",
            "tụi",
            "bọn",
            "chúng",
        }
    )
) - {"minh"}
# Tên riêng phổ biến khi bỏ dấu trùng với từ thường ("lần"→lan, "hóa"→hoa, "mái"→mai, "mình"→minh, "tuần"→tuan...):
# chỉ loại khỏi danh sách không dấu để không bỏ sót "Lan", "Hoa", "Mai", "Minh", "Tuấn"...
_COMMON_GIVEN_ASCII = frozenset(
    {
        "an",
        "anh",
        "binh",
        "chi",
        "cuong",
        "duc",
        "dung",
        "ha",
        "hai",
        "hanh",
        "hien",
        "hieu",
        "hoa",
        "hung",
        "huong",
        "huy",
        "khanh",
        "khoa",
        "kien",
        "lam",
        "lan",
        "lien",
        "linh",
        "loc",
        "loi",
        "long",
        "luan",
        "mai",
        "minh",
        "my",
        "na",
        "nam",
        "nga",
        "nghia",
        "ngoc",
        "nhi",
        "nhung",
        "oanh",
        "phat",
        "phong",
        "phu",
        "phuc",
        "phuong",
        "quan",
        "quang",
        "quy",
        "quynh",
        "son",
        "tai",
        "tam",
        "tan",
        "thai",
        "thang",
        "thanh",
        "thao",
        "thinh",
        "thu",
        "thuy",
        "tien",
        "toan",
        "trang",
        "tri",
        "trong",
        "truc",
        "trung",
        "tu",
        "tuan",
        "tung",
        "tuyen",
        "tuyet",
        "uyen",
        "van",
        "viet",
        "vinh",
        "vy",
        "xuan",
        "yen",
    }
)
_LOWER_NOT_NAME_ASCII = frozenset(fold(w) for w in _LOWER_NOT_NAME) - _COMMON_GIVEN_ASCII
_MAX_NAME_WORDS = 4


def framed_name_spans(text: str) -> list[tuple[int, int]]:
    """Các đoạn là tên người theo khung câu, ngoài hai dấu hiệu của ``has_person_name`` (F18 T038, F07 T051):

    - tự xưng: "em tên Tuấn", "tên em là Hương", "tôi là Tuấn", "tôi là tuấn", "EM TÊN TUẤN";
    - danh xưng viết tắt: "c.Hoa", "c.hoa", "a. Tuấn", "a. tuấn", "a Tuấn", "C.HOA";
    - từ chỉ quan hệ không có trong ``HONORIFICS``: "cậu Minh", "cậu minh", "vợ tuấn", "bé na", "CẬU MINH";
    - họ phổ biến đứng trần từ hai chữ trở lên: "Trần Quốc Tuấn", "Nguyễn Lan", "nguyễn lan", "NGUYỄN LAN".

    Tên đứng sau từ chỉ nơi ("đường", "trường", "xã", "thôn"), sau số nhà, giới từ nơi chốn, trong dãy tên đường hay
    địa danh bắt đầu bằng một họ ("Hồ Tây", "Phan Thiết", "Lý Sơn", "Hoàng Sa") thì bỏ qua.
    """
    words = list(_WORD.finditer(text))
    found: list[tuple[int, int]] = []
    places: set[int] = (
        set()
    )  # chữ cuối của một họ tên đã nhận là địa danh, để xét tiếp dãy "đường Lê Lợi, Trần Phú"
    i = 0
    while i < len(words):
        hit = _framed_at(text, words, i, places)
        if hit is None:
            i += 1
            continue
        start, kind = hit
        end = _name_end(text, words, start, kind)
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


def _in_allcaps(words: list[re.Match[str]], i: int) -> bool:
    """Từ ``i`` nằm trong một câu hoặc cụm viết hoa toàn bộ."""
    if not _shout(words[i].group()):
        return False
    return any(
        0 <= k < len(words) and k != i and _shout(words[k].group()) for k in (i - 2, i - 1, i + 1, i + 2)
    )


def _is_not_name_word(words: list[re.Match[str]], i: int) -> bool:
    """Từ ``i`` là từ thường dùng (không phải tên người) trong ngữ cảnh viết thường hoặc viết hoa cả câu."""
    low = _low(words, i)
    if not low or not low.isalpha() or len(low) < 2:
        return True
    if low in _LOWER_NOT_NAME:
        return True
    if fold(low) == low and low in _LOWER_NOT_NAME_ASCII:
        return True
    if low == "an" and (_low(words, i + 1) in {"toàn", "toan"} or _low(words, i - 1) in {"công", "cong"}):
        return True
    return low in {"bình", "binh"} and _low(words, i + 1) in {"tĩnh", "tinh", "dương", "duong"}


def _proper(words: list[re.Match[str]], i: int) -> bool:
    """Từ viết hoa chữ đầu có thể là tên người."""
    if not (0 <= i < len(words)):
        return False
    word = words[i].group()
    return word[0].isupper() and word.isalpha() and word.lower() not in _NOT_A_NAME_HERE


def _name_candidate(words: list[re.Match[str]], i: int, *, allow_lower: bool = False) -> str | None:
    """Kiểu chữ của từ có thể là tên ở vị trí ``i``: ``"title"``, ``"shout"``, ``"lower"`` hoặc ``None``."""
    if not (0 <= i < len(words)):
        return None
    word = words[i].group()
    if not word.isalpha():
        return None
    if _in_allcaps(words, i):
        return None if _is_not_name_word(words, i) else "shout"
    if _proper(words, i) and not _shout(word):
        return "title"
    if allow_lower and word.islower() and not _is_not_name_word(words, i):
        return "lower"
    return None


def _is_place_start(low: str, next_low: str) -> bool:
    if next_low in _PLACE_STARTS.get(low, ()):
        return True
    return fold(low) == low and fold(next_low) in _PLACE_STARTS_ASCII.get(low, ())


def _framed_at(text: str, words: list[re.Match[str]], i: int, places: set[int]) -> tuple[int, str] | None:
    """(Vị trí chữ đầu của tên, kiểu khớp) nếu khung câu mở ở từ ``i``."""
    low = _low(words, i)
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
        if _named(text, words, j) and j + 1 < len(words):
            kind = _name_candidate(words, j + 1, allow_lower=own)
            if kind is not None:
                return j + 1, kind
            # Trường hợp "em tên tuấn" khi từ sau là chữ thường hợp lệ với danh sách hẹp hơn của khung "tên"
            after = words[j + 1].group()
            plain = own and after.isalpha() and after.islower() and len(after) > 1
            if plain and after not in _NOT_A_NAME_HERE | _NOT_A_NAME and fold(after) not in _NOT_A_NAME_ASCII:
                return j + 1, "lower"
        return None
    if low in _SELF and _low(words, i + 1) in {"là", "la"}:
        if _spaced(text, words, i) and _spaced(text, words, i + 1) and i + 2 < len(words):
            if (_low(words, i + 2), _low(words, i + 3)) == ("công", "an"):
                return None
            kind = _name_candidate(words, i + 2, allow_lower=True)
            if kind is not None:
                return i + 2, kind
        return None
    if low in _KIN and _spaced(text, words, i) and i + 1 < len(words):
        kind = _name_candidate(words, i + 1, allow_lower=True)
        if kind is not None:
            return i + 1, kind
        return None
    if low in {"a", "b", "c", "e", "o"} and i + 1 < len(words):
        kind = _short_title(text, words, i)
        if kind is not None:
            return i + 1, kind
    bare = _bare_full_name(text, words, i, places)
    return (i, bare) if bare is not None else None


def _short_title(text: str, words: list[re.Match[str]], i: int) -> str | None:
    """ "c.Hoa", "c.hoa", "a. Tuấn", "a. tuấn", "a Tuấn", "C.HOA". Chữ hoa kèm khoảng trắng thì không: "khu B. Nước lên"."""
    letter, gap = words[i].group(), text[words[i].end() : words[i + 1].start()]
    has_dot = gap in {".", ". "}
    allowed = {"."} if letter.isupper() else {".", ". "} | ({" "} if letter in {"a", "c"} else set())
    before, name = _low(words, i - 1), words[i + 1].group()
    if gap not in allowed or (i > 0 and text[words[i].start() - 1] in "./-"):
        return None
    if len(name) <= 1 or before[-1:].isdigit() or before in _PLACE_TYPES:
        return None
    if _shout(name):
        # "C.HOA KẸT TRÊN MÁI": chữ cái đầu viết hoa kèm dấu chấm và chữ sau viết hoa toàn bộ
        return "shout" if letter.isupper() and gap == "." and not _is_not_name_word(words, i + 1) else None
    # Chữ thường chỉ nhận khi có dấu chấm ("c.hoa", "a. tuấn"): tránh "a homestay", "a boat" trong tin tiếng Anh
    return _name_candidate(words, i + 1, allow_lower=has_dot)


def is_allcaps_stop(word: str) -> bool:
    """Từ viết hoa toàn bộ là từ thường (không phải phần nối của tên người) trong tin viết hoa cả câu."""
    if not word.isupper():
        return False
    low = word.lower()
    return low in (_LOWER_NOT_NAME_ASCII if fold(low) == low else _LOWER_NOT_NAME)


def _bare_full_name(text: str, words: list[re.Match[str]], i: int, places: set[int]) -> str | None:
    """Họ phổ biến và ít nhất một chữ tên nữa (F07 T051), không đứng sau dấu hiệu của một địa danh."""
    low = _low(words, i)
    word = words[i].group()
    if not word.isalpha():
        return None
    allcaps = _in_allcaps(words, i)
    if word[0].isupper():
        if not (low in SURNAMES or (fold(low) == low and low in _CLEAR_SURNAMES_ASCII)):
            return None
        kind = "shout" if allcaps else "title"
    elif word.islower() and low in _LOWER_SURNAMES:
        kind = "lower"
    else:
        return None

    n = _run_end(text, words, i, kind)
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
    inside = (
        kind == "title"
        and i > 0
        and gap.isspace()
        and words[i - 1].group()[0].isupper()
        and before not in _BEFORE_A_PERSON
    )
    place_start = i + 1 < len(words) and _spaced(text, words, i) and _is_place_start(low, _low(words, i + 1))
    if in_list or joined or named_place or inside or place_start:
        places.add(max(n - 1, i + 1))
        return None
    if n - i < 2 or not all(w.group().isalpha() for w in words[i:n]):
        return None
    if kind == "title":
        # Hai chữ không dấu đứng trần ("Vo Con", "Dang Ngoi"): tránh ghép nhầm từ thường; có dấu hoặc 3 chữ giữ như cũ
        if n - i == 2 and _is_not_name_word(words, i + 1):
            return None
        # Nếu chỉ cụm họ tên viết hoa trong câu thường ("cứu TRẦN QUỐC TUẤN với"), vẫn giữ kiểu title
        around = [w.group() for w in (*words[max(i - 1, 0) : i], *words[n : n + 1])]
        if all(_shout(w.group()) for w in words[i:n]) and any(map(_shout, around)):
            return None
    return kind


def _run_end(text: str, words: list[re.Match[str]], start: int, kind: str = "title") -> int:
    """Hết dãy chữ thuộc tên từ ``start`` theo kiểu chữ (``title``, ``lower``, ``shout``)."""
    if kind == "lower":
        if _low(words, start) not in _LOWER_SURNAMES | SURNAMES:
            return start + 1
        n = start + 1
        while n < min(len(words), start + _MAX_NAME_WORDS) and _spaced(text, words, n - 1):
            w = words[n].group()
            if not (w.islower() and w.isalpha()) or _is_not_name_word(words, n):
                break
            n += 1
        return n
    if kind == "shout":
        is_surname = _low(words, start) in SURNAMES | _CLEAR_SURNAMES_ASCII
        limit = _MAX_NAME_WORDS if is_surname else 1
        n = start + 1
        while n < min(len(words), start + limit) and _spaced(text, words, n - 1):
            w = words[n].group()
            if not _shout(w) or _is_not_name_word(words, n):
                break
            n += 1
        return n
    # title: giữ nguyên hành vi cũ cho tên viết hoa chữ đầu (tối đa 4 chữ; quá 4 chữ thì phần sau là địa danh)
    n = start + 1
    while n < min(len(words), start + _MAX_NAME_WORDS + 2) and _spaced(text, words, n - 1):
        if not words[n].group()[0].isupper():
            break
        n += 1
    return n


def _name_end(text: str, words: list[re.Match[str]], start: int, kind: str = "title") -> int:
    """Chỉ số ngay sau chữ cuối của tên. Quá bốn chữ viết hoa liền nhau thì phần sau là địa danh: lấy ba chữ."""
    n = _run_end(text, words, start, kind)
    if kind != "title" or n - start <= _MAX_NAME_WORDS:
        return n
    return start + (3 if _low(words, start) in SURNAMES | SURNAMES_ASCII else 1)
