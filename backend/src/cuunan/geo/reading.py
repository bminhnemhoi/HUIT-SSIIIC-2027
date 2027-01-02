"""Đọc một câu có địa danh: tên nào đứng ở đâu, sau chữ gì, gõ dấu ra sao.

Mô-đun này không có danh bạ và không cho điểm. Nó chỉ trả lời "chuỗi này có đứng trong câu như tên một xã không", để
``geo/admin.py`` chọn xã. Mỗi quy tắc dưới đây có một câu thật đã từng làm bộ giải trả sai xã (xem
``tests/test_geo.py`` và ``tests/test_geo_real_addresses.py``).

Câu được xét ở dạng ``padded``: bỏ dấu, bỏ dấu câu, mỗi tiếng cách nhau một khoảng trắng và có khoảng trắng ở hai đầu.
Vị trí trong ``padded`` tính theo ký tự; ``word_at`` đổi vị trí ấy ra thứ tự của tiếng.
"""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Iterable, Iterator, Mapping
from dataclasses import dataclass, field

from cuunan.nlp.normalize import fold, has_diacritics, to_nfc_clean
from cuunan.policy.pii_patterns import SURNAMES_ASCII

_PUNCT = re.compile(r"[^\w\s]")
_SPACES = re.compile(r"\s+")

# Chữ chỉ loại đơn vị cấp xã và các cách viết tắt
WARD_TYPES: Mapping[str, tuple[str, ...]] = {
    "xa": ("xa", "x"),
    "phuong": ("phuong", "p"),
    "thi tran": ("thi tran", "tt"),
    "dac khu": ("dac khu",),
}
_WARD_TYPE_OF_WORD = {word: ward_type for ward_type, words in WARD_TYPES.items() for word in words}
# Chữ gồm hai tiếng: "xã An Phú Thành phố Tuy Hòa" không có tên "Phú Thành", "thị xã Nghi Sơn" không phải "xã Nghi Sơn"
_TWO_WORD_UNITS = ("thanh pho", "thi xa", "thi tran")
_DISTRICT_BEFORE = re.compile(r"\b(?:huyen|h|quan|q|thi xa|tx|thanh pho|tp) $")
_PROVINCE_BEFORE = re.compile(r"\b(?:tinh|t) $")

_HAMLET_WORD = r"(?:thon|xom|ap|buon|lang|khom|plei|khu pho|kp|tdp|to dan pho)"
# Tên ngay sau chữ chỉ thôn là tên thôn, dù trùng tên một xã hay một huyện: "kp Hòa Phú, Trảng Bàng", "thôn Phú Hòa 1"
_HAMLET_NAME_BEFORE = re.compile(rf" (?!lang){_HAMLET_WORD} $")
# "thôn 5 Ea Kar", "KP3 Phú Lâm": tên đứng sau cả tên thôn là cấp trên của thôn
_HAMLET_BEFORE = re.compile(rf" {_HAMLET_WORD}(?: \w+){{1,3}} $| kp\d{{1,2}} $")
# "xã Hòa Tân Krông Bông" không dấu phẩy: tên đứng sau cả tên xã là cấp trên của xã
_WARD_BEFORE = re.compile(r" (?:xa|phuong|thi tran)(?: [^\W\d]+){1,3} $")
# "đường Nguyễn Chí Thanh", "số 5 Nguyễn Chí Thanh": đường mang tên người, nên sau chữ chỉ đường là một họ
_STREET_BEFORE = re.compile(
    rf" (?:duong|dai lo|hem|ngo|kiet|\d+\w?) (?:{'|'.join(sorted(SURNAMES_ASCII))})(?: [^\W\d]+){{0,2}} $"
)

# "P.5, Q.3" là "phường 5, quận 3"
_NUMBERED = re.compile(r" (p|q) (\d{1,2})(?= )")
_NUMBERED_UNITS = {"p": "phuong", "q": "quan"}
# Dấu chấm sau chữ viết tắt ("TP. Tuy Hòa", "P.5") không ngắt câu
_ABBREVIATIONS = frozenset({"p", "x", "h", "q", "t", "tp", "tx", "tt", "kp", "tdp", "ql", "tl", "d", "so"})
_TONES = frozenset("\u0300\u0301\u0303\u0309\u0323")

Span = tuple[int, int]


def clean(text: str) -> str:
    """Dạng để so tên: bỏ dấu, chữ thường, bỏ dấu câu."""
    return _SPACES.sub(" ", _PUNCT.sub(" ", fold(text))).strip()


def accent_key(name: str) -> str:
    """Tên còn dấu ở dạng so sánh được: "Hoà" và "Hòa" là một (dấu thanh đưa về cuối tiếng)."""
    out = []
    for word in unicodedata.normalize("NFC", _PUNCT.sub(" ", name)).lower().split():
        letters, tone = [], ""
        for ch in unicodedata.normalize("NFD", word):
            if ch in _TONES:
                tone = ch
            else:
                letters.append(ch)
        out.append("".join(letters) + tone)
    return " ".join(out)


@dataclass(frozen=True, slots=True)
class Reading:
    """Một câu đã đọc. Dựng bằng ``read``."""

    padded: str
    words: tuple[str, ...]  # từng tiếng như người gửi gõ; rỗng khi không gióng được với ``padded``
    accented: bool  # người gửi có gõ dấu
    breaks: frozenset[int]  # thứ tự các tiếng đứng ngay sau dấu phẩy, dấu chấm câu, xuống dòng
    listed: frozenset[int]  # sau dấu phẩy, mà trước dấu phẩy là một tên hay một số: "Bàu Cá, Long Thành"
    old_map: bool  # có tên một tỉnh không còn nữa ("Phú Yên"): người viết dùng địa giới cũ
    higher: tuple[Span, ...] = ()  # chỗ đứng của tên huyện cũ và tên tỉnh
    units: tuple[Span, ...] = ()  # chỗ đứng của "thành phố", "thị xã", "thị trấn"
    districts: Mapping[str, bool] = field(
        default_factory=dict
    )  # huyện cũ được nêu → có chữ "huyện", "TP" đứng trước

    def ward_spots(self, needle: str, *, typed: bool) -> list[int]:
        """Các vị trí mà ``needle`` đứng như tên một xã. ``typed``: ``needle`` đã gồm chữ "xã", "phường".

        Không tính tên đứng sau chữ chỉ cấp huyện, tỉnh hay ngay sau chữ chỉ thôn, và tên vắt qua dấu phẩy. Tên trơn còn
        phải đứng riêng: tin gõ không dấu câu "tuy hoa phu yen" có chuỗi "hoa phu" (xã Hòa Phú cũ), nhưng đó là đuôi của
        "Tuy Hòa" và đầu của "Phú Yên".
        """
        others = self.units if typed else self.higher + self.units
        return [
            begin
            for begin, end in _spans(self.padded, needle, self.breaks)
            if not self._after(begin, _DISTRICT_BEFORE, _PROVINCE_BEFORE, _HAMLET_NAME_BEFORE)
            and _stands_alone(begin, end, others)
        ]

    def names_ward(self, needle: str, *, typed: bool) -> bool:
        return bool(self.ward_spots(needle, typed=typed))

    def in_street_name(self, at: int) -> bool:
        """ "Đường Nguyễn Chí Thanh": có chữ chỉ đường ở trước, và không có dấu phẩy ngăn giữa."""
        found = _STREET_BEFORE.search(self.padded[:at])
        return found is not None and not _crosses(self.padded, self.breaks, found.start() + 1, at + 1)

    def other_accents(self, at: int, accented_name: str) -> bool:
        """Người gửi có gõ dấu, và dấu ở chỗ này khác ``accented_name`` ("Chí Thanh" so với "Chí Thạnh")."""
        if not accented_name or not self.words or not self.accented:
            return False  # gõ không dấu thì không nói gì về dấu
        first = word_at(self.padded, at)
        typed = " ".join(self.words[first : first + len(accented_name.split())])
        return accent_key(typed) != accented_name

    def split_by_case(self, at: int, base: str) -> bool:
        """Người gửi viết hoa từ giữa tên: "nước sông Trà" nói về sông Trà, không phải xã Sông Trà."""
        first = word_at(self.padded, at)
        typed = self.words[first : first + len(base.split())]
        return bool(typed) and typed[0].islower() and any(w[:1].isupper() for w in typed[1:])

    def after_a_place(self, base: str) -> bool:
        """Mọi chỗ, tên này đều đứng sau một tên nhỏ hơn: "thôn 5, Ea Kar", "Bàu Cá, Long Thành", "xã Hòa Tân Krông Bông"."""
        spots = self.ward_spots(base, typed=False)
        return bool(spots) and all(
            self._after(at, _HAMLET_BEFORE, _WARD_BEFORE) or word_at(self.padded, at) in self.listed
            for at in spots
        )

    def ward_types_of(self, base: str) -> set[str]:
        """Câu gọi tên này là gì: ``{"phuong"}`` khi viết "phường Phước Tân", rỗng khi viết trơn."""
        before = (self.padded[:at].split()[-1:] for at in self.ward_spots(base, typed=False))
        return {_WARD_TYPE_OF_WORD[w[0]] for w in before if w and w[0] in _WARD_TYPE_OF_WORD}

    def _after(self, at: int, *patterns: re.Pattern[str]) -> bool:
        return any(p.search(self.padded[:at]) for p in patterns)


def read(text: str, *, districts: Iterable[str], provinces: frozenset[str], gone: frozenset[str]) -> Reading:
    """Đọc câu với các tên cấp trên của địa bàn (đã gấp): huyện cũ, mọi tỉnh, và các tỉnh không còn nữa."""
    padded = f" {clean(text)} "
    words, breaks, listed = _typed_words(text, padded.split())
    padded = _NUMBERED.sub(lambda m: f" {_NUMBERED_UNITS[m.group(1)]} {m.group(2)}", padded)
    districts = frozenset(districts)
    higher = tuple(s for name in districts | provinces for s in _spans(padded, name, breaks))
    units = tuple(s for name in _TWO_WORD_UNITS for s in _spans(padded, name, breaks))
    named: dict[str, bool] = {}
    for begin, end in higher:
        name = padded[begin:end]
        if (
            name in districts
            and (typed := _names_district(padded, (begin, end), higher + units, provinces)) is not None
        ):
            named[name] = named.get(name, False) or typed
    return Reading(
        padded=padded,
        words=words,
        accented=has_diacritics(text),
        breaks=breaks,
        listed=listed,
        old_map=any(f" {p} " in padded for p in gone),
        higher=higher,
        units=units,
        districts=named,
    )


def _names_district(
    padded: str, span: Span, others: tuple[Span, ...], provinces: frozenset[str]
) -> bool | None:
    """Chỗ này nêu một huyện: ``True`` khi có chữ "huyện", "thành phố"; ``False`` khi viết trơn; ``None`` khi không phải.

    "Đắk Lắk" không nêu huyện Lắk, "tỉnh Thanh Hóa" và "Thanh Hóa" viết trơn không nêu thành phố Thanh Hóa, "thôn Phú Hòa
    1" không nêu huyện Phú Hòa.
    """
    begin, end = span
    before = padded[:begin]
    if any(b <= begin and end <= e and (b, e) != span for b, e in others) or not _stands_alone(
        begin, end, others
    ):
        return None
    if _DISTRICT_BEFORE.search(before):
        return True
    if (
        padded[begin:end] in provinces
        or _PROVINCE_BEFORE.search(before)
        or _HAMLET_NAME_BEFORE.search(before)
    ):
        return None
    return False


def word_at(padded: str, at: int) -> int:
    """Thứ tự của tiếng chứa vị trí này."""
    return padded.count(" ", 0, at) - 1


def _spans(padded: str, name: str, breaks: frozenset[int]) -> Iterator[Span]:
    """Mọi chỗ ``name`` đứng nguyên tiếng và không vắt qua dấu ngắt."""
    at = padded.find(f" {name} ")
    while at >= 0:
        begin, end = at + 1, at + 1 + len(name)
        if not _crosses(padded, breaks, begin, end):
            yield begin, end
        at = padded.find(f" {name} ", at + 1)


def _crosses(padded: str, breaks: frozenset[int], begin: int, end: int) -> bool:
    """Đoạn này vắt qua một dấu ngắt: "Tân Bình, Thành phố" không có tên "Bình Thành"."""
    return bool(breaks) and any(word_at(padded, begin) < k <= word_at(padded, end - 1) for k in breaks)


def _stands_alone(begin: int, end: int, others: Iterable[Span]) -> bool:
    """Đoạn này không đè lên đoạn nào khác, trừ khi nó chứa trọn đoạn đó."""
    return all(b >= end or e <= begin or (begin <= b and e <= end) for b, e in others)


def _typed_words(text: str, folded: list[str]) -> tuple[tuple[str, ...], frozenset[int], frozenset[int]]:
    """Từng tiếng như người gửi gõ (gióng một-một với ``folded``), các tiếng sau dấu ngắt, và phần là chuỗi địa chỉ.

    Câu viết toàn chữ hoa không phân biệt được tên với lời kêu cứu, nên không có phần thứ ba.
    """
    original = to_nfc_clean(text)
    found = list(re.finditer(r"\w+", original))
    if [clean(m.group()) for m in found] != folded:
        return (), frozenset(), frozenset()
    breaks: set[int] = set()
    listed: set[int] = set()
    for k in range(1, len(found)):
        last, gap = found[k - 1].group(), original[found[k - 1].end() : found[k].start()]
        if "," in gap and (last[:1].isupper() or last.isdigit()):
            listed.add(k)
        if any(ch in gap for ch in ",;:!?()\n") or (
            "." in gap and gap != "." and fold(last) not in _ABBREVIATIONS
        ):
            breaks.add(k)
    return (
        tuple(m.group() for m in found),
        frozenset(breaks),
        frozenset() if original.isupper() else frozenset(listed),
    )
