"""Phần lời kể riêng của một nhà: từ còn lại sau khi bỏ tên nơi và cảnh ngập mà nhà nào trong thôn cũng tả (F09 research R2d).

"Thôn Phú Thứ xã Hòa Thịnh nước ngập tới mái, cả nhà ngồi trên nóc, cứu với" từ hai số giống nhau tới 0,82 nhưng không nói gì về
nhà nào. "Mẹ già nằm một chỗ" hay "trước trường mẫu giáo, mái hiên sập" thì có.
"""

import re
from collections.abc import Iterable

MIN_STORY_WORDS = 3  # số từ riêng phải chung để coi là kể cùng một chuyện [Mục tiêu]

# Từ đã bỏ dấu, như ``nlp.normalize.tokens`` trả về
_SCENERY = frozenset(
    {
        # nước và trời
        "nuoc", "ngap", "lut", "lu", "dang", "xuong", "rut", "chay", "xiet", "manh", "sau", "cao", "toi",
        "ngang", "nua", "met", "nguc", "bung", "dau", "goi", "tran", "vo", "vao", "suoi", "song", "bien",
        "mua", "gio", "bao", "lon", "nhanh", "qua", "kip", "lai", "xoi", "lo", "mong",
        # nhà và chỗ đứng
        "mai", "noc", "gac", "tang", "tret", "lau", "san", "cua", "giuong", "ban", "tu", "ghe", "bep",
        "ton", "vach", "tuong", "dien", "cup", "dem", "ket", "mac", "leo", "ngoi", "dung", "tren", "duoi",
        "trong", "ngoai", "co", "lap", "bi", "chim", "het", "sap",
        # xin giúp
        "cuu", "giup", "gium", "dum", "sos", "help", "khan", "cap", "thuyen", "cano", "ca", "no", "doi",
        "den", "don", "cho", "xin", "can", "nho", "gap", "lien", "som", "ai", "lam", "on", "nguoi", "moi",
        "ba", "con", "tin",
        # thiếu ăn, điện thoại (hết pin thì không phải nhà nào cũng nói)
        "do", "an", "uong", "com", "gao", "mi", "thuc", "pham", "khat", "lanh", "sdt", "thoai", "lac",
        "khong", "ko", "chua", "duoc", "nhan", "may",
        # giờ giấc
        "sang", "trua", "chieu", "hom", "nay", "tieng", "ngay", "phut",
        # xưng hô và từ nối
        "em", "anh", "chi", "tui", "ta", "chung", "ho", "dinh", "nha", "minh", "van", "da", "roi", "nhieu",
        "ma", "de", "ve", "cung", "kia", "day", "thi", "khoang", "voi", "luon", "ra", "rat", "gan", "sat",
        "canh", "ke",
        # người thân: đã tính ở khóa ``than:`` và nhóm dễ tổn thương
        "me", "ong", "cu", "chau", "be", "chong", "noi", "tre", "dua", "hai", "tuoi",
        # nơi chốn
        "thon", "xom", "ap", "buon", "lang", "khu", "pho", "kp", "xa", "phuong", "huyen", "tinh", "tp",
        "tx", "duong", "hem", "ngo", "so", "dia",
    }
)  # fmt: skip


# Tên xã, huyện không có trong danh bạ (viết sai, tên cũ) vẫn là tên nơi
_ADMIN_NAME = re.compile(r"\b(?:xa|phuong|thi tran|thi xa|huyen|tinh|tp) (\w+ \w+)")


def place_names(folded: str) -> list[str]:
    return _ADMIN_NAME.findall(folded)


def story_words(said_tokens: set[str], named: Iterable[str]) -> set[str]:
    """Từ riêng trong lời kể. ``named``: tên nơi, tên người, tên mốc (gấp) mà tin đã nêu, vì chúng được so theo luật riêng."""
    elsewhere = {w for name in named for w in name.split()}
    if "dinh" in said_tokens:
        elsewhere.add("gia")  # "gia đình", không phải "mẹ già"
    return {w for w in said_tokens - _SCENERY - elsewhere if w.isalpha()}
