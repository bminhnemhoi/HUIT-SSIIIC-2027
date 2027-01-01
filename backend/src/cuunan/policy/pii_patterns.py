"""Mẫu nhận diện PII dùng chung cho các luật chính sách (POL-003, POL-007) và bước che dữ liệu.

Hàm thuần, không gọi mạng. Cố ý bắt rộng (thà chặn nhầm một truy vấn còn hơn để lọt SĐT/tên ra ngoài).
"""

from __future__ import annotations

import re
from collections.abc import Sequence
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
    "PLACE_MARKERS",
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
    "titles_a_place",
    "trailing_given_name",
    "without_shouting",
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
# Từ thường hay đứng sau "bà", "chị", "cháu"... mà không phải tên: "cháu nhỏ", "bác sĩ", "cô lập", "bà nằm liệt", "chị ơi". Chỉ
# xét chữ viết thường; "bà Lành", "ông Nhỏ" viết hoa thì vẫn là tên.
_ORDINARY = frozenset(
    {
        # vai trong nhà, nghề, cụm cố định
        "dâu", "rể", "gái", "trai", "họ", "ruột", "nhỏ", "lớn", "trẻ", "đơn", "bộ", "cố", "mụ", "bố", "má", "vợ",
        "chồng", "cô", "chú", "bác", "dì", "cậu", "thím", "mợ", "mệ", "tôi", "tui", "tớ", "ai", "tuổi", "người", "đứa", "thể",
        "ck", "trưởng", "trực", "dược", "hộ", "thợ", "thú", "trời",
        # từ nối, từ đệm, phó từ
        "ơi", "à", "ạ", "nhé", "nha", "nghen", "hen", "hả", "của", "cho", "từ", "đến", "tới", "qua", "vào", "vô", "ra", "theo",
        "như", "bằng", "nếu", "vì", "nên", "để", "khi", "lúc", "trước", "sau", "giữa", "bên", "cạnh", "gần", "sát", "kế",
        "đầu", "cuối", "vừa", "mới", "sẽ", "vẫn", "còn", "chưa", "chỉ", "cứ", "hay", "rất", "quá", "lại", "nữa", "đều", "thôi",
        "rồi", "xong", "hết", "nhiều", "ít", "bao", "đừng", "hãy", "là", "lấy", "cùng", "tự", "toàn", "một", "lần", "giờ", "lỡ",
        # việc đang làm, tình trạng
        "nằm", "ngồi", "đứng", "leo", "trèo", "bám", "ôm", "bơi", "chạy", "ngã", "té", "kêu", "la", "khóc", "nói", "kể", "hỏi",
        "gọi", "nhắn", "báo", "xem", "nghe", "thấy", "biết", "nhớ", "nhờ", "xin", "giúp", "cứu", "ăn", "uống", "ngủ", "thức",
        "thở", "sốt", "ho", "nôn", "ói", "ngất", "xỉu", "đau", "mệt", "yếu", "khỏe", "khoẻ", "ổn", "ốm", "bệnh", "chết", "mất",
        "sống", "lo", "sợ", "run", "lạnh", "nóng", "đói", "khát", "giữ", "đợi", "chờ", "tìm", "trông", "chăm", "nuôi", "đẻ",
        "mổ", "đuối", "trượt", "giẫm", "gõ", "đặt", "bán", "buồn", "bỏ", "dùng", "đưa", "đón", "chở", "cõng", "bế", "dắt",
        "chuyển", "ngâm", "ngập", "trôi", "mắc", "vướng", "sụp", "bò", "lết", "lả", "lơ", "li", "ngắt", "sưng", "phù", "rên",
        "trắng", "tím", "mê", "tỉnh", "mù", "điếc", "câm", "liệt", "lẫn", "lãng", "khó", "cao", "thấp", "nặng", "nhẹ", "cấp",
        "nước", "ghe", "xuồng", "thuyền", "ca", "sao", "níu", "chừng", "giùm", "trả", "hồi", "từng", "riêng", "vịn", "đu",
        "khiêng", "vác", "kéo", "đẩy", "bưng", "mang", "nhìn", "ngó", "tưởng", "nghĩ", "muốn", "thường", "hiện", "quay", "trở",
        "dậy", "chịu", "cảm", "thiếu", "tắt", "gục", "tái", "tê", "co", "bơm", "thích", "giải", "bớt", "nghẹn", "sặc", "xoay",
        "gửi", "trữ", "chích", "tiêm", "đỡ", "khỏi", "choáng", "mỏi", "xanh", "phỏng", "bỏng", "rớt", "đầy", "tiểu", "phổi", "vết",
        "vỉ", "khớp", "mỗi", "than", "xài", "chê", "lái", "đích", "suy", "bạn", "định", "cán",
    }
)  # fmt: skip

# Tên gọi và chữ đệm thường gặp. Chỉ dùng khi chữ hoa không giúp được: tin viết thường, tin viết hoa cả câu. Một họ và một
# hai chữ trong bảng này là họ tên ("nguyễn lan", "TRẦN QUỐC TUẤN"); "trần nhà", "đỗ xe", "nguyên nhân" thì không.
_GIVEN = frozenset(
    {
        "an", "anh", "ánh", "ân", "bách", "bảo", "bằng", "bích", "bình", "cảnh", "châu", "chi", "chí", "chiến", "chính",
        "chung", "chương", "công", "cúc", "cương", "cường", "danh", "diễm", "diệp", "diệu", "dung", "dũng", "duy", "duyên",
        "đan", "đạo", "đạt", "đăng", "điền", "điệp", "định", "đình", "đoan", "đoàn", "đông", "đức", "gia", "giang", "hà", "hải",
        "hạnh", "hân", "hằng", "hào", "hảo", "hậu", "hiên", "hiền", "hiển", "hiếu", "hiệp", "hoa", "hòa", "hoà", "hoài", "hoan",
        "hoàn", "hoàng", "hồng", "huân", "huệ", "hùng", "huy", "huyền", "hưng", "hương", "hường", "hữu", "khải", "khang",
        "khánh", "khoa", "khôi", "khuê", "kiên", "kiệt", "kiều", "kim", "kỳ", "lài", "lam", "lan", "lành", "lâm", "lân", "lệ",
        "liên", "liễu", "linh", "loan", "long", "lộc", "lợi", "luân", "luận", "lực", "lương", "ly", "mai", "mạnh", "mẫn",
        "minh", "my", "mỹ", "nam", "nga", "ngà", "ngân", "nghĩa", "ngọc", "nguyên", "nguyệt", "nhàn", "nhân", "nhật", "nhi",
        "nhung", "như", "nhựt", "ninh", "nương", "oanh", "phát", "phi", "phong", "phú", "phúc", "phụng", "phương", "phước",
        "phượng", "quân", "quang", "quế", "quốc", "quý", "quyên", "quyền", "quyết", "quỳnh", "sang", "sen", "sinh", "sơn",
        "sương", "tài", "tâm", "tân", "tấn", "thái", "thanh", "thành", "thảo", "thắm", "thắng", "thế", "thiên", "thiện",
        "thịnh", "thoa", "thọ", "thông", "thơ", "thu", "thuận", "thúy", "thuý", "thùy", "thuỳ", "thủy", "thuỷ", "thư", "thương",
        "tiên", "tiến", "tiệp", "tín", "tính", "tình", "tịnh", "toàn", "toản", "trang", "trâm", "trân", "trí", "triết", "trinh",
        "trọng", "trúc", "trung", "trường", "tú", "tuân", "tuấn", "tuệ", "tùng", "tuyền", "tuyến", "tuyết", "tường", "uyên",
        "vân", "vi", "viên", "việt", "vinh", "vĩnh", "vương", "vy", "xuân", "yên", "yến",
    }
)  # fmt: skip
_NOT_A_NAME_ASCII = (frozenset(map(fold, _NOT_A_NAME)) - {"minh"}) | (
    frozenset(map(fold, _ORDINARY)) - frozenset(map(fold, _GIVEN))
)
# Không dấu thì các chữ này gần như luôn là "đang", "nằm", "mái", "hai", "trong", "đất"...
_GIVEN_ASCII = frozenset(map(fold, _GIVEN)) - {
    "bang", "bao", "chi", "chung", "cong", "dan", "dang", "dat", "dien", "dinh", "dong", "gia", "hai", "mai", "nam", "nhu", "sang",
    "the", "thong", "tin", "tinh", "trong", "vi",
}  # fmt: skip
# Sau "anh", "em" và danh xưng gõ không dấu, chữ viết thường thường là từ khác ("anh sinh năm", "em mai đi", "bi anh huong"),
# nên chỉ nhận chữ trong ``_GIVEN`` trừ các chữ dưới đây.
_UNSURE_ALONE = frozenset(
    {
        "an", "anh", "ánh", "bằng", "bình", "cảnh", "châu", "chi", "chiến", "chính", "chung", "công", "danh", "đăng", "đạo", "điền",
        "định", "đình", "đoàn", "đông", "gia", "giang", "hà", "hậu", "hoàn", "hữu", "kỳ", "lành", "lợi", "luận", "lực", "mai",
        "mạnh", "minh", "nam", "nguyên", "nhân", "nhật", "như", "phát", "phi", "quyền", "quyết", "sang", "sinh", "tân", "tấn",
        "thắng", "thế", "thông", "thu", "thư", "thuận", "thương", "tính", "tình", "tiến", "toàn", "trung", "trường", "tuyến",
        "vi", "viên", "việt", "yên",
    }
)  # fmt: skip
_ALONE = _GIVEN - _UNSURE_ALONE
_ALONE_ASCII = frozenset(
    {
        "cuong", "diem", "dieu", "duyen", "hanh", "hoa", "hung", "khanh", "khoi", "kiet", "lan", "linh", "loan", "long",
        "ngan", "ngoc", "oanh", "phuc", "phuoc", "phuong", "quyen", "quynh", "thao", "trang", "trinh", "tuan",
        "tuyet", "uyen", "vinh", "yen",
    }
)  # fmt: skip
# Gõ không dấu: "co" còn là "có", "di" là "đi", "cu" là "cứ", "bac" là "bắc", "ba" là số ba
_SURE_ASCII_HONORIFICS = frozenset({"anh", "em", "ong", "chi", "chu", "thim"})
# Tên thôn, xã hay mở đầu bằng các chữ này: "nhà em hòa thịnh", "nha em phu hoa" là nơi ở, không phải người tên Hòa
_PLACE_HEADS = frozenset(
    {
        "hòa", "hoà", "sơn", "phú", "phước", "long", "đức", "vĩnh", "hương", "hưng", "phong", "quang", "hải", "kim", "ngọc", "mỹ",
        "duy", "quế", "tiên", "lộc", "lâm", "liên", "xuân", "thạnh",
    }
)  # fmt: skip
_PLACE_HEADS_ASCII = frozenset(map(fold, _PLACE_HEADS))
# Danh xưng và chữ sau nó làm thành địa danh hay từ khác, viết hoa cũng vậy: "Ba Vì ngập", "bi anh huong"
_NOT_A_TITLE_IN = frozenset(
    {
        "ba vì", "ba đình", "ba bể", "ba tơ", "ba tri", "ba đồn", "bà rịa", "bà nà", "bà đen", "cô tô", "chi lăng", "chi nê",
        "bà triệu", "ba trieu", "bà trưng", "ba trung",
        "ba vi", "ba dinh", "ba be", "ba to", "ba don", "ba ria", "ba den", "co to", "chi lang", "chi ne", "anh huong",
        "bảo vệ", "bao ve", "bất tỉnh", "sinh viên", "công an", "công nhân", "quân y", "điều dưỡng", "yên tâm", "bình thường",
    }
)  # fmt: skip
# Chữ sau còn là tên thật ("ông lập", "anh Sĩ"), chỉ đi với đúng danh xưng này mới là từ khác
_FIXED_PAIRS = frozenset({("cô", "lập"), ("bác", "sĩ"), ("bác", "sỹ"), ("bác", "tài")})
_ILLNESSES = frozenset({"copd", "covid"})  # "ông COPD hết thuốc xịt": viết hoa mà không phải tên
_RANKS = frozenset({"hai", "ba", "tư", "năm", "sáu", "bảy", "tám", "chín", "mười"})
_COUNTED = frozenset(
    {"mươi", "mười", "chục", "tuổi", "tháng", "người", "đứa", "cháu", "con", "nhà", "hộ", "mẹ", "vợ"}
)
# Tên theo thứ gõ không dấu chỉ nhận khi có tên thôn đứng sau: "nha ong tu thon canh tinh"; "ba nam" còn là "bà nằm"
_RANKS_ASCII = frozenset({"hai", "ba", "tu", "nam", "sau", "bay", "tam", "chin", "muoi", "ut"})

# Họ phổ biến (khoảng 90% dân số) và tên đệm "Văn"/"Thị": dấu hiệu họ tên đầy đủ không kèm danh xưng.
SURNAMES = frozenset(
    {
        "nguyễn", "trần", "lê", "phạm", "hoàng", "huỳnh", "phan", "vũ", "võ", "đặng", "bùi", "đỗ",
        "hồ", "ngô", "dương", "lý",
    }
)  # fmt: skip
SURNAMES_ASCII = frozenset(fold(s) for s in SURNAMES)
# Các họ kế tiếp. Nhiều chữ còn là từ thường ("đoàn", "mai", "cao", "hà"), nên chỉ tính khi có đệm "Văn"/"Thị" và viết đúng dấu;
# "Trương", "Đinh", "Trịnh" thì không nhập nhằng.
_CLEAR_MORE_SURNAMES = frozenset({"trương", "đinh", "trịnh"})
_MORE_SURNAMES = _CLEAR_MORE_SURNAMES | frozenset(
    {
        "đoàn", "mai", "cao", "hà", "lâm", "lương", "tạ", "tô", "châu", "thái", "tống", "vương", "quách", "phùng", "đào", "đàm",
        "triệu", "lưu", "mạc", "kiều", "hứa", "nông", "la", "tăng", "văn", "tôn", "chu", "thạch", "sơn", "kim", "danh",
    }
)  # fmt: skip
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


_CLAUSE = re.compile(r"[^.!?\n]+")
_LOWERABLE = re.compile(r"(?<![\w\[])[^\W\d_]\w*")


def _calm(text: str) -> str:
    words = _LOWERABLE.findall(text)
    shouted = len(words) >= 4 and all(w.isupper() for w in words)
    titled = len(words) >= 6 and sum(w[0].isupper() for w in words) >= 0.85 * len(words)
    if not (shouted or titled):
        return text
    lowered = _LOWERABLE.sub(lambda w: w.group().lower(), text)
    return lowered if len(lowered) == len(text) else text


def without_shouting(text: str) -> str:
    """Viết thường cả tin, hay từng câu, mà chữ hoa không nói lên điều gì; độ dài không đổi, "[TÊN]", "[SĐT]" giữ nguyên.

    Đó là chỗ viết hoa cả ("BÀ CON ƠI CỨU VỚI", từ bốn chữ) hay viết hoa mọi chữ đầu ("Nhà Ông Tư Ngập Nhiều Lắm", từ sáu
    chữ). Đọc như chữ thường thì "BÀ CON" là bà con, còn "BÀ LAN" vẫn là một người.
    """
    return _CLAUSE.sub(lambda clause: _calm(clause.group()), _calm(text))


def _is(word: str, accented: frozenset[str], plain: frozenset[str]) -> bool:
    """Chữ (viết thường) có trong bảng không: gõ có dấu thì phải đúng dấu, gõ không dấu thì so dạng gấp."""
    return word in accented or (fold(word) == word and word in plain)


def _given(word: str) -> bool:
    return _is(word, _GIVEN, _GIVEN_ASCII)


def name_follows(honorific: str, word: str, after: str = "") -> bool:
    """``word`` đứng ngay sau danh xưng ``honorific`` có phải (một phần) tên người không; ``after`` là từ kế tiếp nếu có.

    Viết hoa chữ cái đầu thì là tên. Với danh xưng có dấu ("bà", "ông", "chị"...) thì cả tên viết thường ("bà lan") cũng là
    tên, trừ các cụm thường gặp như "bà con", "cháu nhỏ", "bác sĩ", "bà ở thôn...". Sau "anh", "em" và danh xưng gõ không dấu
    thì chỉ nhận tên quen ("anh tuấn", "chi lan"); "ba nguoi", "em ở thôn", "nhà em hòa thịnh" không phải tên.
    """
    bare = _bare(word)
    title, low, then = _bare(honorific).lower(), bare.lower(), _bare(after).lower()
    if not bare[:1].isalpha() or low in _ILLNESSES or {f"{title} {low}", f"{low} {then}"} & _NOT_A_TITLE_IN:
        return False
    if bare[:1].isupper():
        return True
    counted = low in _RANKS and then in _COUNTED  # "bà sáu mươi tuổi", "một bà hai cháu"
    if counted or (title, low) in _FIXED_PAIRS:
        return False
    at_hamlet = then in {"thôn", "xóm", "ấp", "buôn", "thon", "xom", "ap", "buon"}
    if at_hamlet and low in _RANKS_ASCII and (title in {"ong", "ba", "chu", "bac", "chi"} or low == "ut"):
        return (title, low) != ("ong", "ba")  # "nha ong ba thon phu huu" là nhà ông bà
    if len(low) == 1 or _is(low, _ORDINARY | _NOT_A_NAME, _NOT_A_NAME_ASCII):
        return False
    if title in _DIACRITIC_HONORIFICS:
        return True
    if _is(low, _PLACE_HEADS, _PLACE_HEADS_ASCII) and _given(then):
        return False
    if fold(low) == low:
        return title in _SURE_ASCII_HONORIFICS and low in (_GIVEN_ASCII if at_hamlet else _ALONE_ASCII)
    return title in {"anh", "em"} and low in (_GIVEN if at_hamlet else _ALONE)


_TITLE_INSIDE_WORD = frozenset(
    {
        "dinh cu",
        "dan cu",
        "chung cu",
        "ngã ba",
        "nga ba",
        "sông ba",
        "song ba",
        "công cụ",
        "dụng cụ",
        "ghi chú",
        "ghi chu",
    }
)


def titles_a_place(before: str, honorific: str) -> bool:
    """Danh xưng là một phần của địa danh hay từ khác: "đường Bà Triệu", "cầu Ông Lãnh", "tai dinh cu Phu Lac", "ghi chú"."""
    surname = before[:1].isupper() and fold(before).lower() in SURNAMES_ASCII  # chữ đệm: "Nguyen Chi Thanh"
    before = _bare(before).lower()
    if honorific[:1].isupper() and (surname or before in _STREET_WORDS | _NAMED_AFTER):
        return True
    return f"{before} {honorific.lower()}" in _TITLE_INSIDE_WORD


def trailing_given_name(words: Sequence[str]) -> bool:
    """Chữ đầu của ``words`` còn thuộc tên đứng ngay trước không, khi chữ hoa không giúp được.

    "nguyễn thị mỹ | lan kẹt" thì còn; "bà lan | hòa thịnh ngập" thì không: tên thôn, xã đi thành đôi, nên số chữ trong bảng
    tên gọi mà lẻ thì chữ đầu là của người.
    """
    run = 0
    while run < len(words) and _given(words[run].lower()):
        run += 1
    return run % 2 == 1


def has_honorific_name(text: str) -> bool:
    """Có cụm "danh xưng + tên" (dấu hiệu tên người) không, xem ``name_follows``.

    Chỉ xét hai từ liền nhau trong cùng một vế (không cắt qua dấu phẩy/chấm).
    """
    words = without_shouting(text).split()
    for i, (a, b) in enumerate(pairwise(words)):
        if a[-1:] in ",.;:!?)" or _bare(a).lower() not in HONORIFICS or _MASKED.match(b):
            continue
        after = words[i + 2] if i + 2 < len(words) and b[-1:] not in ",.;:!?)" else ""
        if name_follows(a, b, after) and not titles_a_place(words[i - 1] if i else "", a):
            return True
    return False


_OFFICE = frozenset({"trưởng", "phó", "thư", "tịch"})


def after_office(two_before: str, before: str) -> bool:
    """ "trưởng thôn", "bí thư xã", "chủ tịch xã": chức danh, chữ sau là tên người."""
    return _bare(two_before).lower() in _OFFICE and _bare(before).lower() in {
        "thôn",
        "xã",
        "ấp",
        "xóm",
        "buôn",
        "khóm",
        "phường",
    }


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
    # "sáng mai thi goi": họ không có dấu ("mai", "cao") thì chữ đệm phải viết có dấu
    more = sa in _MORE_SURNAMES and (fold(sa) != sa or sb in MIDDLE_NAMES)
    surname = sa in SURNAMES or more or (fold(sa) == sa and sa in SURNAMES_ASCII)
    middle = sb in MIDDLE_NAMES or (fold(sb) == sb and sb in MIDDLE_NAMES_ASCII)
    if not (surname and middle):
        return False
    # "duong van di duoc", "do thi", "vo van con": đường vẫn, đô thị, vỡ vẫn
    if sa in _UNCLEAR_SURNAMES_ASCII and a[:1].islower() and not _given(_bare(c).lower()):
        return False
    if fold(sb) == "thi" and fold(_bare(c)) in {"tran", "xa", "sat"}:  # "thị trấn", "thị xã", "đoàn thị sát"
        return False
    if i > 1 and after_office(words[i - 2], words[i - 1]):
        return True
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
# "bác sĩ Ngân", "cô giáo Hạnh"
_JOB_TITLES = frozenset(
    {
        ("bác", "sĩ"), ("bác", "sỹ"), ("y", "sĩ"), ("y", "sỹ"), ("y", "tá"), ("dược", "sĩ"), ("cô", "giáo"), ("thầy", "giáo"),
    }
)  # fmt: skip
# Từ chỉ loại địa danh hay công trình: tên người đứng sau là tên của nơi đó ("trường THPT Trần Quốc Tuấn"). Không có
# "nhà", "gia đình", "cho": "nhà Trần Quốc Tuấn" là nhà của một người.
_HAMLETS = frozenset(
    {"thôn", "thon", "buôn", "buon", "ấp", "ap", "xóm", "xom", "tổ", "tdp", "kp", "khóm", "khu", "đội"}
)
# Chữ mở đầu tên một nơi: tên người đứng trước nó đã hết ("chị Thu KP1", "ông Tư Thôn Phú Hữu")
PLACE_MARKERS = (_HAMLETS - {"đội"}) | frozenset({"xã", "phường", "huyện", "tỉnh", "đường"})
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
_PLACE_PAIRS = frozenset(
    {
        ("ngã", "tư"), ("ngã", "ba"), ("nga", "tu"), ("nga", "ba"), ("công", "viên"), ("bệnh", "viện"), ("trung", "tâm"),
    }
)  # fmt: skip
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
_BARE_SURNAMES = SURNAMES | _CLEAR_MORE_SURNAMES
# Không dấu thì "duong", "ho", "do", "vo" còn là đường, hồ, đổ, vỡ
_UNCLEAR_SURNAMES_ASCII = frozenset({"duong", "ho", "do", "vo"})
_CLEAR_SURNAMES_ASCII = SURNAMES_ASCII - _UNCLEAR_SURNAMES_ASCII
# Nhân vật lịch sử thường được đặt tên đường, trường, xã, thôn; và địa danh hai chữ mở đầu bằng một họ. Đứng trần cũng là
# nơi chốn: "Lê Lợi ngập nửa mét". Đối chiếu danh sách đơn vị hành chính của vietnamadminunits và thon.csv; các xã trùng một
# tên người thường gặp ("Vũ Minh", "Hoàng An") không đưa vào, viết trần thì bị che.
_PLACE_NAMES = frozenset(
    {
        "lê lợi", "lê lai", "lê duẩn", "lê chân", "lê hoàn", "lê hồng phong", "lê quý đôn", "lê đại hành", "lê thánh tôn",
        "lê thánh tông", "lê thành phương", "lê trung kiên", "trần phú", "trần hưng đạo", "trần quang khải",
        "trần quang diệu", "trần nhân tông", "trần nhật duật", "trần cao vân", "trần quý cáp", "trần bình trọng", "nguyễn du",
        "nguyễn huệ", "nguyễn trãi", "nguyễn tất thành", "nguyễn thái học", "nguyễn công trứ", "nguyễn trung trực",
        "nguyễn đình chiểu", "nguyễn bỉnh khiêm", "nguyễn chí thanh", "nguyễn hữu thọ", "nguyễn tri phương",
        "phan bội châu", "phan chu trinh", "phan châu trinh",
        "phan đình phùng", "phan đăng lưu", "phạm hồng thái", "phạm ngũ lão", "hoàng diệu", "hoàng hoa thám",
        "hoàng quốc việt", "huỳnh thúc kháng", "hồ chí minh", "hồ xuân hương", "hồ tùng mậu", "lý bôn",
        "lý thái tổ", "lý thường kiệt", "lý tự trọng", "ngô quyền", "ngô mây", "ngô gia tự", "võ nguyên giáp",
        "võ trứ", "đặng thùy trâm", "đỗ xuân hợp", "đỗ động", "đỗ sơn",
        "trương định", "trương công định", "trương vĩnh ký", "đinh tiên hoàng", "đinh công tráng",
        "hoàng mai", "hoàng sa", "hoàng liên", "hoàng su phì", "hoàng liệt", "hồ xá", "hồ tràm", "lý sơn", "lý nhân", "phan rang",
        "phan thiết", "phan rí", "võ nhai", "võ xu", "võ cường", "vũ quang", "vũ thư", "vũ bản", "dương kinh", "dương tơ",
        "dương đông", "dương minh châu", "dương nội",
    }
)  # fmt: skip
_PLACE_NAMES_ASCII = frozenset(map(fold, _PLACE_NAMES))
# Viết thường thì các họ này còn là từ thường ("xử lý", "hồ thủy điện", "đỗ xe", "ngô đông xuân", "không đặng"): cần hai chữ
# trong bảng tên gọi theo sau; "hồ", "lý" còn cần một chữ gọi người đứng trước ("cứu hồ lan").
_COMMON_WORD_SURNAMES = frozenset({"đặng", "đỗ", "ngô", "dương", "vũ"})
_CALLS_A_PERSON = frozenset(
    {"cứu", "tìm", "tên", "nhân", "cuu", "tim", "ten", "anh", "chị", "ông", "bà", "chú", "bác", "cô"}
)
# Đứng trước một họ thì chữ đó không còn là họ: "vi phạm", "kinh hoàng", "phu huynh", "sập trần"
_NOT_BEFORE_SURNAME = frozenset(
    {"vi", "xâm", "tội", "kinh", "bàng", "huy", "phu", "phụ", "sập", "cởi", "đại", "hải", "bình"}
)
# Chữ trong bảng tên gọi mà đi thành cụm thường: "xe đỗ an toàn", "lực lượng võ trang", "ngô đông xuân", "phạm nhân"
_COMMON_PAIRS = frozenset(
    {
        ("an", "toàn"), ("an", "toan"), ("bình", "an"), ("binh", "an"), ("đông", "xuân"), ("dong", "xuan"), ("võ", "trang"),
        ("vũ", "trang"), ("phạm", "nhân"), ("pham", "nhan"), ("nguyên", "nhân"), ("nguyen", "nhan"), ("nguyen", "tam"),
        ("nguyen", "trang"), ("nguyen", "ca"), ("phan", "anh"), ("phạm", "vi"), ("pham", "vi"),
    }
)  # fmt: skip
# Chữ đầu câu viết hoa đứng trước họ tên ("Cứu Trần Quốc Tuấn"); chữ viết hoa khác là phần đầu của một địa danh
_BEFORE_A_PERSON = frozenset(
    {
        "cứu", "cuu", "nhà", "đình", "tìm", "tim", "có", "giúp", "gọi", "người", "báo", "cho", "còn", "nhờ", "gặp", "tên", "là",
        "và", "với", "của",
    }
)  # fmt: skip
_MAX_NAME_WORDS = 4


def framed_name_spans(text: str) -> list[tuple[int, int]]:
    """Các đoạn là tên người theo khung câu, ngoài hai dấu hiệu của ``has_person_name``:

    - tự xưng: "em tên Tuấn", "tên em là Hương", "tôi là Tuấn";
    - danh xưng viết tắt: "c.Hoa", "a. Tuấn", "a Tuấn";
    - từ chỉ quan hệ không có trong ``HONORIFICS``: "cậu Minh", "vợ Tuấn", "bé Na";
    - họ phổ biến và ít nhất một chữ viết hoa nữa: "Nguyễn Lan", "Trần Quốc Tuấn";
    - khi chữ hoa không giúp được (tin viết thường, tin viết hoa cả câu): họ phổ biến và chữ trong bảng tên gọi, "cứu nguyễn
      lan với", "TRẦN QUỐC TUẤN KẸT Ở THÔN 3"; "vợ hùng", "tôi là tuấn", "c.hoa", "bé na" (F07 T051, Luân);
    - tên người Ê Đê, Gia Rai: "H'Hoa Niê", "Y Blô Mlô".

    Tên đứng sau từ chỉ nơi ("đường", "trường", "xã", "thôn"), sau số nhà, giới từ nơi chốn, hay trong dãy tên đường thì
    bỏ qua, cũng như tên đường hay gặp ("Lê Lợi ngập"). Không thấy được: một chữ đứng trần ("Lan kẹt trên mái"), họ hay tên
    ngoài các bảng khi viết thường ("lò páo"), và "ba lan", "co hoa" không dấu.
    """
    text = without_shouting(text)
    words = list(_WORD.finditer(text))
    found: list[tuple[int, int]] = []
    places: set[int] = (
        set()
    )  # chữ cuối của một họ tên đã nhận là địa danh, để xét tiếp dãy "đường Lê Lợi, Trần Phú"
    i = 0
    while i < len(words):
        start = _framed_at(text, words, i, places)
        if start is not None:
            end = _name_end(text, words, start)
        elif plain := _plain_name(text, words, i, places):
            start, end = plain
        elif highland := _highland_name(text, words, i):
            start, end = i, highland
        else:
            i += 1
            continue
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
        and (_low(words, i - 1) in _SELF or _low(words, i - 2) not in _PLACE_TYPES)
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
        ok = ok or (
            _spaced(text, words, i) and _spaced(text, words, i + 1) and _lone_given(text, words, i + 2)
        )
        return i + 2 if ok and (_low(words, i + 2), _low(words, i + 3)) != ("công", "an") else None
    if (low in _KIN or (_low(words, i - 1), low) in _JOB_TITLES) and _spaced(text, words, i):
        named = _proper(words, i + 1) and not _shout(words[i + 1].group())
        return i + 1 if named and (_low(words, i + 1), _low(words, i + 2)) not in _PLACE_PAIRS else None
    if low in {"a", "b", "c", "e", "o"} and i + 1 < len(words) and _short_title(text, words, i):
        return i + 1
    return i if _bare_full_name(text, words, i, places) else None


def _short_title(text: str, words: list[re.Match[str]], i: int) -> bool:
    """ "c.Hoa", "a. Tuấn", "a Tuấn". Chữ hoa kèm khoảng trắng thì không: "khu B. Nước lên" là hết câu."""
    letter, gap = words[i].group(), text[words[i].end() : words[i + 1].start()]
    allowed = {"."} if letter.isupper() else {".", ". "} | ({" "} if letter in {"a", "c"} else set())
    before, name = _low(words, i - 1), words[i + 1].group()
    if (
        letter.islower() and gap in {".", ". "} and name.islower()
    ):  # "c.hoa", "a. tuấn"; "khu c. hoa màu" thì không
        joined = i > 0 and text[words[i].start() - 1] in "./-"
        return _lone_given(text, words, i + 1) and not joined and before not in _PLACE_TYPES
    if gap not in allowed or (i > 0 and text[words[i].start() - 1] in "./-"):
        return False
    return (
        _proper(words, i + 1)
        and len(name) > 1
        and not _shout(name)
        and not before[-1:].isdigit()
        and (before not in _PLACE_TYPES)
    )


# "bé na", "thằng tèo": tên gọi ở nhà, chỉ nhận ngay sau "bé", "thằng"
_PET_NAMES = frozenset({"na", "bi", "bin", "bon", "bông", "tèo", "tí", "mít"})


def _lone_given(text: str, words: list[re.Match[str]], i: int) -> bool:
    """Chữ viết thường ``i`` đứng một mình có chắc là tên gọi không: "tôi là tuấn" có, "tôi là hòa thịnh" (tên xã) không."""
    if i >= len(words) or _low(words, i) != words[i].group() or _low(words, i) not in _ALONE:
        return False
    more = _spaced(text, words, i) and _given(_low(words, i + 1))
    return not (more and _is(_low(words, i), _PLACE_HEADS, _PLACE_HEADS_ASCII))


_HIGHLAND_PLACES = frozenset({"ea", "ia", "cư", "cu", "chư", "krông", "buôn", "buon"})


def _highland_name(text: str, words: list[re.Match[str]], i: int) -> int | None:
    """Tên người Ê Đê, Gia Rai: "H'Hoa Niê", "Y Blô Mlô". "Ea H'leo", "Cư H'lăm", "Y Tý", "Y Yên" là nơi chốn."""
    word, nxt = words[i].group(), words[i + 1].group() if i + 1 < len(words) else ""
    if word not in {"H", "h", "Y"} or len(nxt) < 2 or _low(words, i - 1) in _HIGHLAND_PLACES:
        return None
    gap = text[words[i].end() : words[i + 1].start()]
    girl = word != "Y" and gap in {"'", "\u2019"}
    boy = word == "Y" and gap == " " and nxt.istitle() and nxt not in {"Tý", "Yên", "Tế", "Jút"}
    if not (girl or boy):
        return None
    end = i + 2
    while end < min(len(words), i + 4) and _spaced(text, words, end - 1) and words[end].group()[0].isupper():
        end += 1
    return end


def _names_a_place(text: str, words: list[re.Match[str]], i: int, n: int, places: set[int]) -> bool:
    """Họ tên bắt đầu ở ``i``, hết trước ``n``, là tên đường, trường, xã, thôn: xem chữ đứng trước và bảng tên đường."""
    low, before = _low(words, i), _low(words, i - 1)
    gap = text[words[i - 1].end() : words[i].start()] if i > 0 else ""
    if gap.isspace() and after_office(_low(words, i - 2), before):
        return False
    in_list = i - 1 in places and gap.strip() in {",", "-", "\u2013", "/", ""}
    joined = i - 2 in places and before in {"và", "với", "va", "voi"}
    house_number = (
        before[:1].isdigit() and _low(words, i - 2) not in _HAMLETS
    )  # "thôn 3 Trần Quốc Tuấn" là người
    named_place = (gap.isspace() or gap in {".", ". "}) and (
        house_number or before in _PLACE_TYPES | _AT or (_low(words, i - 2), before) in _PLACE_PAIRS
    )
    inside = gap.isspace() and words[i - 1].group()[0].isupper() and before not in _BEFORE_A_PERSON
    known = any(
        _is(" ".join(_low(words, k) for k in range(i, i + size)), _PLACE_NAMES, _PLACE_NAMES_ASCII)
        for size in (2, 3, 4)
    )
    known = known or _low(words, i + 1) in _PLACE_STARTS.get(low, ())
    if in_list or joined or named_place or inside or known:
        places.add(n - 1)
        return True
    return False


def _bare_full_name(text: str, words: list[re.Match[str]], i: int, places: set[int]) -> bool:
    """Họ phổ biến và ít nhất một chữ viết hoa nữa, không đứng sau dấu hiệu của một địa danh."""
    if not words[i].group()[0].isupper() or not _is(_low(words, i), _BARE_SURNAMES, _CLEAR_SURNAMES_ASCII):
        return False
    n = _run_end(text, words, i)
    if _names_a_place(text, words, i, n, places):
        return False
    if n - i < 2 or not all(w.group().isalpha() for w in words[i:n]):
        return False
    if n - i == 2:  # "Hồ Nước tràn", "Trần Nhà", "Nguyễn B": chữ thứ hai phải là một tên
        second = _low(words, i + 1)
        shouted = _shout(words[i].group()) != _shout(words[i + 1].group())
        return len(second) > 1 and not shouted and _can_be_given(second)
    # Viết hoa cả câu thì chữ hoa không còn là dấu hiệu; chỉ họ tên viết hoa ("cứu TRẦN QUỐC TUẤN với") thì còn
    around = [w.group() for w in (*words[max(i - 1, 0) : i], *words[i + 3 : i + 4])]
    return not (all(_shout(w.group()) for w in words[i : i + 3]) and any(map(_shout, around)))


def _can_be_given(low: str) -> bool:
    return not _is(low, _ORDINARY | _NOT_A_NAME | _NOT_A_NAME_HERE, _NOT_A_NAME_ASCII)


def _plain_name(text: str, words: list[re.Match[str]], i: int, places: set[int]) -> tuple[int, int] | None:
    """Tên viết thường không có khung nào: "cứu nguyễn lan với", "vợ hùng". Trả (chữ đầu, ngay sau chữ cuối)."""
    if not words[i].group().islower() or not _spaced(text, words, i):
        return None
    low, nxt = _low(words, i), _low(words, i + 1)
    run = i + 1
    while run < len(words) and _spaced(text, words, run - 1) and _given(_low(words, run)):
        run += 1
    given = run - i - 1
    if low in _KIN:
        place = _is(nxt, _PLACE_HEADS, _PLACE_HEADS_ASCII) and given > 1
        # đã gõ "cậu", "bé" có dấu thì "minh" không phải "mình"
        name = nxt in _ALONE or nxt == "minh" or (low in {"bé", "thằng"} and nxt in _PET_NAMES)
        return (i + 1, i + 2) if name and not place else None
    if not given or not _is(low, _BARE_SURNAMES, _CLEAR_SURNAMES_ASCII - {"dang", "ly"}):
        return None
    if given >= 4:  # "nguyễn lan hòa mỹ đông": phần sau là tên xã
        run, given = i + 3, 2
    if _names_a_place(text, words, i, run, places):
        return None
    before = _low(words, i - 1) if i and _spaced(text, words, i - 1) else ""
    pairs = {(low, nxt), (nxt, _low(words, i + 2))}
    if before in _NOT_BEFORE_SURNAME or pairs & _COMMON_PAIRS:
        return None
    if before in _CALLS_A_PERSON or low in {"nguyễn", "huỳnh", "nguyen", "huynh"}:
        return i, run
    unclear = low in _COMMON_WORD_SURNAMES or fold(low) == low
    return (i, run) if low not in {"hồ", "lý"} and given >= (2 if unclear else 1) else None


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
    if words[start].group().islower() and n == start + 1:  # "tôi tên lê minh quân", và câu HOA đã hạ chữ
        while (
            n < min(len(words), start + _MAX_NAME_WORDS)
            and _spaced(text, words, n - 1)
            and _given(_low(words, n))
        ):
            n += 1
        return n
    if n - start <= _MAX_NAME_WORDS:
        return n
    return start + (3 if _low(words, start) in SURNAMES | SURNAMES_ASCII else 1)
