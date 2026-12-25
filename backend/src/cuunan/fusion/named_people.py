"""Người được nêu tên trong tin: khóa ``ten:`` (tên gọi) và ``nguoi:`` (chữ cái đầu) của bộ gộp trùng (F09 research R2d).

Người miền Trung, miền Nam gọi nhau theo thứ: "ông Tư", "bà Ba", "cô Út". Nhiều tên gọi khác trùng một từ thường khi bỏ dấu:
"Minh" với "mình", "Thành" với "thành phố", "Chi" với "chị". Danh sách từ dừng so theo dạng bỏ dấu từng vứt hết các tên này,
nên "nhà ông Tư" và "nhà ông Ba" cùng thôn thành một sự vụ.

Khóa sai cũng có giá: hai tin cùng hộ thành "hai người khác nhau" và chỉ được gắn cờ. Vì vậy chỉ nhận tên khi:
  * viết hoa ngay sau danh xưng, và chữ đó không đúng là một từ thường (so theo dấu: "Minh" là tên, "Mình" thì không). Tin
    không dấu chỉ nhận từ trùng danh xưng ("ong Ba") khi danh xưng viết thường còn tên viết hoa;
  * viết thường thì chỉ khi câu không đọc được cách khác: tên theo thứ có dấu ("nhà ông tư", không phải "bà năm mươi tuổi"),
    hoặc khung "nhà + danh xưng + tên + từ chỉ nơi" ("nha chu sau thon …"). "Nha ong ba thon …" không dấu có thể là "ông
    bà" nên bỏ qua.
Tên người ta nhắc để chỉ đường ("nhà em sát nhà chị Hoa") không phải người của hộ này.
"""

from __future__ import annotations

import re
from collections.abc import Collection

from cuunan.nlp.normalize import fold, has_diacritics, is_title, to_nfc_clean
from cuunan.policy.pii_patterns import SURNAMES_ASCII

_WORD = re.compile(r"\w+", re.UNICODE)
TITLES = {"ong", "ba", "anh", "chi", "co", "chu", "bac", "cu", "di", "cau", "thim", "mo", "o"}
# Danh xưng đứng trước TÊN. Từ có dấu phải đúng dạng có dấu: "ở", "đi", "có", "cũ", "cầu" không phải danh xưng. Từ không
# dấu "o", "di", "cau" không nhận: trong tin thật gần như luôn là "ở", "đi", "cầu" ("em o Ha Noi", "cau Da Rang"; S1 có 15
# khóa ``ten:`` thì cả 15 là kiểu này).
_ACCENTED = frozenset({"ông", "bà", "anh", "chị", "cô", "chú", "bác", "cụ", "dì", "cậu", "thím", "mợ"})
_PLAIN = frozenset(TITLES - {"o", "di", "cau"})
# Từ thường, so đúng dạng có dấu: chữ viết hoa sau danh xưng mà là một trong các từ này thì không phải tên
_ORDINARY = frozenset(
    {
        "không", "ko", "kịp", "rồi", "nước", "nhà", "có", "đã", "đang", "bị", "gần", "ở", "với", "và",
        "là", "của", "mình", "tôi", "tui", "em", "xã", "phường", "huyện", "tỉnh", "ngập", "lên", "cứu",
        "thị", "trấn", "phố", "tp", "thôn", "xóm", "ấp", "buôn", "làng", "khóm", "đội", "tổ", "khu",
        "kp", "nội", "ngoại", "con", "cháu", "bà", "ông", "chị", "cô", "chú", "bác", "cụ", "dì", "cậu",
        "thím", "mợ", "sĩ", "giáo", "già", "gái", "trai", "dâu", "rể", "họ", "ruột", "ấy", "này", "kia",
        "đó", "nào", "chủ", "trưởng",
    }
)  # fmt: skip
# Cùng việc cho tin không dấu. "Minh", "Thanh", "Tinh", "Cau", "Anh" viết hoa giữa câu là tên; các từ này thì không
_ORDINARY_PLAIN = (frozenset(map(fold, _ORDINARY)) | {"tich", "ma", "me", "bo", "nguoi", "be", "tre", "ai", "mot"}) - {
    "minh", "tinh", "cau", "khu", "ho", "ba", "chi", "di", "nao",
}  # fmt: skip
_BOTH_TITLE_AND_NAME = frozenset({"ba", "chi", "anh", "cau", "di"})  # không dấu: "Ba"/"Bà", "Chi"/"Chị"
_RANKS = frozenset({"hai", "ba", "tư", "năm", "sáu", "bảy", "bẩy", "tám", "chín", "mười", "út"})
RANKS_PLAIN = frozenset(map(fold, _RANKS))
# Tên theo thứ viết thường mà từ sau là một trong các từ này thì chữ đó là số ("bà năm mươi tuổi", "cô hai con") hay từ khác
# ("bà năm nay 80", "ông ba tôi")
_NOT_AFTER_RANK = frozenset(
    {
        "mươi", "muoi", "mười", "lăm", "mốt", "trăm", "người", "ng", "đứa", "cháu", "con", "bé", "tuổi",
        "tháng", "ngày", "tuần", "giờ", "hộ", "nhà", "cái", "chiếc", "lần", "vợ", "chồng", "mẹ", "ông",
        "bà", "anh", "chị", "cô", "chú", "bác", "bữa", "hôm", "tầng", "mét", "m", "chân", "tay", "mắt",
        "bên", "nay", "ngoái", "trước", "chục", "tôi", "tui", "em", "mình", "vấn", "tưởng", "chuyện",
        "đến", "tới",
    }
)  # fmt: skip
_DIGIT_RANKS = {
    "2": "hai", "3": "ba", "4": "tu", "5": "nam", "6": "sau", "7": "bay", "8": "tam", "9": "chin", "10": "muoi",
}  # fmt: skip
_COUNTING = frozenset({"hai", "ba", "bốn", "năm", "mấy", "các", "những", "nhiều", "vài"})  # "hai ông ba bà"
_PLACES = frozenset({"thon", "xom", "ap", "buon", "lang", "khom", "kp", "khu", "to", "doi", "xa", "phuong"})
_NEAR = frozenset({"sat", "vach", "canh", "ben", "ke", "gan", "dien", "sau", "truoc", "mat", "lung"})
# Chữ thường nằm giữa danh xưng và từ chỉ nơi mà không phải tên: "nhà bà cụ thôn", "nhà ông ngập thôn"
_NOT_LOWER_NAME = _ORDINARY | frozenset(
    {
        "bầu", "liệt", "bệnh", "yếu", "đau", "ốm", "trẻ", "nhỏ", "lớn", "hàng", "xóm", "bạn", "cũng",
        "còn", "vẫn", "sập", "trôi", "mất", "chết", "cả", "lớp", "hiện", "cuối", "đầu", "giữa", "trong",
        "ngoài", "trên", "dưới", "bên", "cạnh", "sát", "thuộc", "tại", "từ", "qua", "vô", "vào", "ra",
        "về", "đi", "được", "cần", "xin", "nhờ", "báo", "ơi", "nằm", "ngồi", "đứng", "kẹt", "mắc",
        "sống",
    }
)  # fmt: skip
_MAX_NAME_WORDS = 4


def name_title(word: str) -> bool:
    return is_title(word, _ACCENTED, _PLAIN)


class _Words:
    def __init__(self, text: str) -> None:
        text = to_nfc_clean(text)
        found = list(_WORD.finditer(text))
        # "Nhà Ông Tư Bị Ngập": viết hoa mọi chữ thì chữ hoa không nói lên điều gì, đọc như chữ thường
        capitals = sum(m.group()[:1].isupper() for m in found)
        if len(found) >= 6 and capitals >= 0.85 * len(found):
            text = text.lower()
            found = list(_WORD.finditer(text))
        self.orig = [m.group() for m in found]
        self.folded = [fold(w) for w in self.orig]
        self.accented = has_diacritics(text)
        # Từ thứ k nối liền từ trước chỉ bằng khoảng trắng ("Phú Yên (cũ). Từ đêm qua" không là "cụ Tư")
        self.spaced = [False] + [
            text[found[k - 1].end() : found[k].start()].isspace() for k in range(1, len(found))
        ]
        self.dotted = [text[m.end() : m.end() + 1] == "." for m in found]

    def at(self, i: int) -> str:
        """Từ thứ ``i`` dạng gấp, rỗng khi hết câu hay hết tin."""
        return self.folded[i] if 0 <= i < len(self.folded) else ""

    def next_word(self, i: int) -> str:
        """Từ ngay sau từ ``i``, chữ thường giữ dấu; rỗng khi có dấu câu chen giữa hoặc hết tin."""
        return self.orig[i + 1].lower() if i + 1 < len(self.orig) and self.spaced[i + 1] else ""


def person_keys(text: str, admin_names: Collection[str] = frozenset()) -> set[str]:
    """Khóa ``nguoi:ba h`` ("bà H.") và ``ten:ong tu`` ("ông Tư"). Tên trùng đơn vị hành chính thì bỏ."""
    w = _Words(text)
    keys: set[str] = set()
    named_until = 0  # chữ "Ba" trong "ông Ba Lành" là tên, không phải danh xưng của "Lành"
    for i, f in enumerate(w.folded[:-1]):
        if f not in TITLES or i < named_until:
            continue
        nxt = w.orig[i + 1]
        if len(nxt) == 1 and (nxt.isupper() or w.dotted[i + 1]) and nxt.isalpha():
            if not _is_direction(w, i):
                keys.add(f"nguoi:{f} {nxt.lower()}")
            continue
        if not name_title(w.orig[i]) or not w.spaced[i + 1]:
            continue
        name = _capitalised(w, i, admin_names) or _lower_case(w, i)
        if name and f"{f} {name}" not in admin_names:
            named_until = i + 1 + len(name.split())
            if not _is_direction(w, i):
                keys.add(f"ten:{f} {name}")
    return keys


def _is_direction(w: _Words, i: int) -> bool:
    """Tên ở vị trí danh xưng ``i`` chỉ để chỉ đường: "nhà em sát nhà chị Hoa". "Có ai gần nhà bà Sáu" thì vẫn là nhà bà Sáu,
    nên phải thấy một chữ "nhà" nữa ở trước, trong cùng vế câu."""
    k = i - 1 if w.at(i - 1) == "nha" and w.spaced[i] else i
    if w.at(k - 1) not in _NEAR:
        return False
    for back in range(k - 1, max(k - 7, -1), -1):
        if w.folded[back] == "nha":
            return True
        if not w.spaced[back]:
            return False
    return False


def _capitalised(w: _Words, i: int, admin_names: Collection[str]) -> str:
    """Tên viết hoa kiểu tiêu đề ngay sau danh xưng, tối đa 4 tiếng, không qua dấu câu. Chữ IN HOA cả từ không tính."""
    name: list[str] = []
    j = i + 1
    while j < len(w.orig) and len(name) < _MAX_NAME_WORDS and w.spaced[j]:
        word, f = w.orig[j], w.folded[j]
        if len(word) < 2 or not word[:1].isupper() or word[1:] != word[1:].lower() or not word.isalpha():
            break
        # "bà Lan Hòa Thịnh" viết liền tên xã
        if name and any(" ".join(w.folded[j : j + n]) in admin_names for n in (2, 3)):
            break
        middle = f == "thi" and name and name[0] in SURNAMES_ASCII and w.at(j + 1) not in {"tran", "xa"}
        if not middle and not _can_be_a_name(w, i, j):
            break
        name.append(f)
        j += 1
    return " ".join(name)


def _can_be_a_name(w: _Words, title: int, j: int) -> bool:
    if w.accented:
        return w.orig[j].lower() not in _ORDINARY
    f = w.folded[j]
    if f in _BOTH_TITLE_AND_NAME and j == title + 1:
        return w.orig[title][:1].islower()  # "nha ong Ba": người viết hoa có chủ ý; "Ong Ba" thì không rõ
    return f not in _ORDINARY_PLAIN


def _lower_case(w: _Words, i: int) -> str:
    """Tên viết thường, chỉ khi câu không đọc được cách khác."""
    word, f = w.orig[i + 1], w.folded[i + 1]
    after_nha = w.at(i - 1) == "nha" and w.spaced[i]
    if f.isdigit():  # "nha ba 6 o thon …", "nhà chú 7 thôn …"
        ranked = after_nha and f in _DIGIT_RANKS and _place_follows(w, i + 1)
        return _DIGIT_RANKS[f] if ranked else ""
    if w.accented:
        before = w.orig[i - 1].lower() if i and w.spaced[i] else ""
        if word in _RANKS and before not in _COUNTING and not before.isdigit():
            nxt = w.next_word(i + 1)
            return f if nxt not in _NOT_AFTER_RANK and not nxt.isdigit() else ""
        named = after_nha and word.isalpha() and word.islower() and word not in _NOT_LOWER_NAME
        return f if named and _place_follows(w, i + 1) else ""
    if not after_nha or not _place_follows(w, i + 1):
        return ""
    # "nha ong ba", "nha ba ba" là "ông bà", "ba bà"; "nha co hai thon" là "nhà có hai thôn"
    unclear = f != "ut" if w.at(i) == "co" else (f == "ba" and w.at(i) in {"ong", "ba"})
    return f if f in RANKS_PLAIN and not unclear else ""


def _place_follows(w: _Words, i: int) -> bool:
    """Ngay sau từ ``i`` là "thôn", "xóm", "ở thôn" …: khung "nhà ông tư thôn Phú Hữu"."""
    j = i + 2 if w.at(i + 1) in {"o", "tai"} else i + 1
    return w.at(j) in _PLACES and all(w.spaced[k] for k in range(i + 1, j + 1))


def people(keys: Collection[str]) -> set[str]:
    """Mọi người được nêu, kèm danh xưng: {"ong t", "ba nguyen thi nam"}."""
    return {k.split(":", 1)[1] for k in keys if k.startswith(("nguoi:", "ten:"))}


def _called(person: str) -> set[str]:
    """Các cách gọi một người, bỏ danh xưng: "ong ba lanh" → {"ba", "lanh"}, "ba nguyen thi nam" → {"nam"}."""
    words = person.split()[1:]
    return {words[0], words[-1]} if words[0] in RANKS_PLAIN else {words[-1]}


def same_person(a: str, b: str) -> bool:
    """ "ông Tư" khớp "bà Tư" (vợ chồng), "ông T.", "ông Nguyễn Văn Tư"; "ông Ba Lành" khớp "ông Ba" và "ông Lành" nhưng
    không khớp "ông Ba Đực"."""
    ca, cb = _called(a), _called(b)
    if len(ca) == len(cb) == 2:
        return ca == cb
    return any(x[0] == y[0] if len(x) == 1 or len(y) == 1 else x == y for x in ca for y in cb)


def shared_people(new: Collection[str], old: Collection[str]) -> set[str]:
    """Người được nêu ở cả hai bên, dạng gấp kèm danh xưng (không để hiện hay ghi nhật ký)."""
    theirs = people(old)
    return {min(x, y, key=len) for x in people(new) for y in theirs if same_person(x, y)}
