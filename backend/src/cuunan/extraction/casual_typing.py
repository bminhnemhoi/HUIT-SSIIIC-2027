"""Cách gõ vội trong tin nhắn: chữ viết dính liền ("cuuvoi", "nuoclen toimai") và chữ tắt mà bảng teencode chung không
nhận ("kt trong nhà", "ck e", "dj", "dag") (F07 T036).

Chữ dính chỉ được tách khi mọi mảnh đều thuộc một bộ từ ĐÓNG về lũ lụt và chỉ có đúng một cách tách. Bộ từ không có từ
nào làm nhẹ tin đi ("an toàn", "rút", "ổn"): chữ dính chỉ được làm lộ ra nguy hiểm, không được hạ mức. Chữ dính có cụm kêu
cứu mà không tách chắc được thì báo cho người trực đọc, không đoán. Một từ bị giữ phím ("nướcccc", "cứuuuu") được rút về từ
thường theo cùng bộ từ đó.

Chỉ bộ quy tắc đọc bản đã viết lại; tin lưu lại, ô địa chỉ và việc gộp tin trùng vẫn dùng nguyên văn.
"""

from __future__ import annotations

import re
from itertools import pairwise

from cuunan.nlp.normalize import fold

# Từ của tin kêu cứu (dạng gấp), mỗi từ là một tiếng. Không thêm từ làm nhẹ tin, không thêm tên đất.
_WORDS = frozenset(
    (  # noqa: SIM905  danh sách dài, viết theo nhóm dễ rà hơn
        "cuu voi giup gium ho nguoi keu goi nhanh gap khan cap"
        " nuoc len ngap lut lu dang cao toi noc mai chay xiet cuon troi ngang bung nguc dau co nha san giuong gac lau tang tren trong"
        " ket mac bi ngat tho mau chim ghe xuong lat sap do tuong cay cot de vui chet duoi dien giat lo dat"
        " em ba me ma cha anh chi ong con chau vo chong be gia nho tui minh ca deu het roi qua lam moi hai"
        " sinh sanh de duong ra vao vo khong ko dc duoc di co ben ngoi leo o dau benh sot thuoc"
    ).split()
) - {"o"}
_LONGEST = max(map(len, _WORDS))

# Một tiếng Việt viết không dấu. Chữ dính là chữ KHÔNG đọc được thành một tiếng ("truong", "nghieng" thì để yên).
_SYLLABLE = re.compile(
    r"(?:ngh|ng|nh|ch|gh|gi|kh|ph|qu|th|tr|[bcdghklmnprstvx])?"
    r"(?:(?:uye|ie|ye|oa|oe|oo|uo|ua|ue|uy|a|e|i|o|u|y)(?:ch|ng|nh|c|m|n|p|t)"
    r"|uoi|uou|uya|uyu|ieu|yeu|oai|oao|oay|oeo|uay|ai|ao|au|ay|eo|eu|ia|iu|oa|oe|oi|ua|ue|ui|uo|uu|uy|a|e|i|o|u|y)"
)
_WORD = re.compile(r"[^\W\d_]{4,}")
# Địa chỉ mạng, thư điện tử, thẻ, tên tài khoản: không phải lời kể
_NOT_SPEECH = re.compile(r"^[#@]|https?:|www\.|@|\.(?:com|vn|net|org|info|me|gov)\b|/\S*/", re.IGNORECASE)
_STRETCHED = re.compile(r"(\w)\1{2,}")

# Cụm kêu cứu còn nằm trong chữ dính không tách được. Cụm chứ không phải một tiếng: "ketoan", "tracuu", "nguyencuu"
# không phải tin kêu cứu.
_CRY = re.compile(
    r"c+u+(?:voi|giup|gium|toi|tui|em|nguoi|nha|ho|chung|thuong|mang)|(?:keu|xin)cuu|capcuu(?!duoc)|khancap"
    r"|nuoc(?:len|ngap|cuon|dang|toi|chay)|ngap(?:nha|toi|noc|mai|sau)|(?:toi|len)(?:noc|mai)(?!l|t)|bi(?:cuon|troi|ket|de|ngat|chim|dien)"
    r"|ket(?:nha|trong|tren|duoi|roi|mai)|ghe(?:lat|chim)|(?:lat|chim)(?:ghe|xuong)|(?:nha|tuong)sap|sap(?:nha|tuong)|duoinuoc|chetduoi"
    r"|sapsinh|vooi|khongtho|khotho"
)


def _pieces(folded: str) -> list[tuple[int, ...]]:
    """Các cách tách ``folded`` thành từ hai mảnh trở lên của bộ từ, dừng khi đã có hai cách. Mỗi cách là các vị trí cắt."""
    ways: list[tuple[int, ...]] = []

    def walk(start: int, cuts: tuple[int, ...]) -> None:
        if len(ways) > 1:
            return
        if start == len(folded):
            ways.append(cuts[:-1])
            return
        for end in range(start + 2, min(len(folded), start + _LONGEST) + 1):
            if folded[start:end] in _WORDS:
                walk(end, (*cuts, end))

    if folded not in _WORDS:
        walk(0, ())
    return ways


# ---- chữ tắt. Chỉ các dạng đứng một mình đã rõ nghĩa, hoặc rõ nhờ từ đứng sau ("ck" còn là chuyển khoản, "kt" còn là
# kiểm tra, kỹ thuật). Viết ra dạng không dấu để tin gõ không dấu vẫn được đọc như tin không dấu.
_SHORT_WORDS = {
    "dag": "dang",
    "đag": "dang",
    "trog": "trong",
    "hqua": "hom qua",
    "hnay": "hom nay",
    "bjo": "bay gio",
    "bgio": "bay gio",
    "ngta": "nguoi ta",
    "trc": "truoc",
    "ciu": "cuu",
    "cíu": "cuu",
}
_SHORT = re.compile(rf"\b(?:{'|'.join(_SHORT_WORDS)})\b", re.IGNORECASE)
_KT = re.compile(
    r"\bkt(?= (?:ở |o )?(?:bên |ben )?(?:trong|dưới|duoi|trên|tren) "
    r"(?:đó|do|nhà|nha|xe|hẻm|hem|hầm|ham|mái|mai|nóc|noc|gác|gac|cây|cay|đống|dong|tường|tuong)\b)|(?<=\bbị )kt\b|(?<=\bbi )kt\b",
    re.IGNORECASE,
)
_SPOUSE = re.compile(
    r"\b([cv])k(?= (?:e|em|t|tui|toi|tôi|mình|minh|m|chị|chi|bị|bi|đang|dang)\b)", re.IGNORECASE
)
# "dj", "bj", "gjuong", "jup": chữ "j" viết thay "i" hay "gi", chỉ đổi khi ra đúng một tiếng Việt
_WITH_J = re.compile(r"\b[^\W\d_]*j[^\W\d_]*\b", re.IGNORECASE)


def _without_j(m: re.Match[str]) -> str:
    word = m.group()
    if len(word) < 2 or word in {"DJ", "Dj"}:
        return word
    plain = re.sub(r"^[jJ]", "gi", word).replace("j", "i").replace("J", "I").replace("gii", "gi")
    return plain if _SYLLABLE.fullmatch(fold(plain)) else word


def _expand(text: str) -> str:
    text = _SHORT.sub(lambda m: _SHORT_WORDS[m.group().lower()], text)
    text = _SPOUSE.sub(lambda m: "chong" if m.group(1).lower() == "c" else "vo", _KT.sub("ket", text))
    return _WITH_J.sub(_without_j, text) if "j" in text or "J" in text else text


def _chunk_around(text: str, start: int, end: int) -> str:
    """Cụm không có dấu cách chứa đoạn ``start:end``: để nhận ra địa chỉ mạng, thẻ và tên tài khoản."""
    while start > 0 and not text[start - 1].isspace():
        start -= 1
    while end < len(text) and not text[end].isspace():
        end += 1
    return text[start:end]


def _released(word: str, plain: str) -> str | None:
    """Từ bị giữ phím rút về từ thường, giữ dấu đã gõ; None khi không ra từ nào của bộ từ. Thử giữ một rồi hai chữ cái của
    đoạn lặp vì "cứu" gấp dấu có hai chữ u liền nhau."""
    runs = [m.span() for m in _STRETCHED.finditer(plain)]
    for keep in (1, 2) if runs else ():
        dropped = {i for a, b in runs for i in range(a + keep, b)}
        if "".join(c for i, c in enumerate(plain) if i not in dropped) in _WORDS:
            return "".join(c for i, c in enumerate(word) if i not in dropped)
    return None


def spell_out(text: str) -> tuple[str, bool]:
    """(tin đã viết lại chữ tắt và tách chữ dính, còn chữ dính nào có cụm kêu cứu mà không tách chắc được không)"""
    text = _expand(text)
    unread = False
    syllables: set[str] = set()  # từ đã xem là một tiếng thường: tin dài lặp từ nhiều

    def split_word(m: re.Match[str]) -> str:
        nonlocal unread
        word = m.group()
        if word in syllables:
            return word
        plain = fold(word)
        if len(plain) != len(word) or _SYLLABLE.fullmatch(plain):
            syllables.add(word)
            return word
        if _NOT_SPEECH.search(_chunk_around(text, m.start(), m.end())):
            return word
        if (one := _released(word, plain)) is not None:
            return one
        ways = _pieces(plain)
        if not ways:  # "cuuuvoiii": bỏ chữ kéo dài rồi thử lại, không giữ dấu
            short = _STRETCHED.sub(r"\1", re.sub(r"cu{2,}", "cuu", plain))
            if short != plain and (ways := _pieces(short)):
                word = short
        if len(ways) == 1:
            cuts = (0, *ways[0], len(word))
            return " ".join(word[a:b] for a, b in pairwise(cuts))
        unread = unread or bool(_CRY.search(plain))
        return word

    return _WORD.sub(split_word, text), unread
