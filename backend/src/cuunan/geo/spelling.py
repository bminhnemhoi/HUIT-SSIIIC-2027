"""Viết lại các cách gõ hay gặp của một địa danh về cách ghi của danh bạ, trước khi đọc câu.

Người dân gõ "Cư Mgar", "Cưmgar", "EASUP", "Ban Mê Thuột"; danh bạ ghi "Cư M'gar", "Ea Súp", "Buôn Ma Thuột". Viết lại
ngay trong câu thì mọi bước sau (đọc tên, chấm điểm, thư viện địa chỉ) thấy cùng một tên, không bước nào phải biết các
cách gõ này. Chỉ thêm dấu nháy và khoảng trắng; dấu thanh người gửi gõ được giữ nguyên, vì bước đọc câu dùng dấu đó để phân
biệt tên gần giống.

Chỉ tên của địa bàn được viết lại, và chỉ khi chuỗi gõ liền không phải một tiếng Việt.
"""

from __future__ import annotations

import re
from collections.abc import Container, Iterable
from itertools import pairwise

from cuunan.nlp.normalize import fold, has_diacritics, to_nfc_clean

_APOSTROPHES = "'’‘`´"
_WORD = re.compile(rf"[^\W_]+(?:[{_APOSTROPHES}][^\W_]+)*")
_APOSTROPHE = re.compile(f"[{_APOSTROPHES}]")
# Tiếng mở đầu của địa danh Tây Nguyên hay bị gõ dính với tiếng sau. Không áp dụng cho tên Việt: "hoaan" có thể là "hòa an"
# mà cũng có thể là "hoa an".
_JOINED_AFTER = frozenset({"ea", "ia", "cu", "chu", "krong", "buon", "dlie"})
_MIN_JOINED = 4  # "eao" (Ea Ô) quá ngắn để chắc là tên
# Tên khác của cùng một nơi, không suy ra được từ cách ghi của danh bạ
_OTHER_NAMES = {
    "Buôn Ma Thuột": ("ban me thuot", "buon me thuot", "buon ma thuoc", "bmt"),
    "Krông Pắc": ("krong pach", "krong pak"),
    "M'Đrắk": ("ma drak", "madrak"),
}
_LONGEST = max(len(alias.split()) for aliases in _OTHER_NAMES.values() for alias in aliases)


class Respeller:
    def __init__(self, names: Iterable[str], words: Container[str] = frozenset()) -> None:
        """``names``: tên trơn còn dấu của danh bạ. ``words``: các tiếng có thật (đã gấp), không bao giờ bị tách."""
        self._cuts: dict[str, tuple[tuple[int, str], ...]] = {}
        names = {to_nfc_clean(name) for name in names if name}
        for name in names:
            parts = name.split()
            for part in parts:
                self._learn(part, words, shortest=3)  # "mta" (Cư M'ta): không tiếng Việt nào mở đầu bằng "mt"
            if len(parts) > 1 and fold(parts[0]) in _JOINED_AFTER:
                self._learn(name, words, shortest=_MIN_JOINED)
        self._other = {
            alias: official
            for official, aliases in _OTHER_NAMES.items()
            if official in names
            for alias in aliases
        }

    def _learn(self, name: str, words: Container[str], *, shortest: int) -> None:
        cuts, at = [], 0
        for ch in name:
            if ch.isalnum():
                at += 1
            else:
                cuts.append((at, " " if ch.isspace() else "'"))
        key = _key(name)
        if cuts and len(key) >= shortest and key not in words:
            self._cuts.setdefault(key, tuple(cuts))

    def fix(self, text: str) -> str:
        text = to_nfc_clean(text)
        found = list(_WORD.finditer(text))
        keys = [_key(m.group()) for m in found]
        accented = has_diacritics(text)
        out, done, k = [], 0, 0
        while k < len(found):
            size, new = self._other_name(keys, found, text, k, accented=accented) or (1, None)
            if new is None and keys[k] in self._cuts:
                new = _cut(_APOSTROPHE.sub("", found[k].group()), self._cuts[keys[k]])
            if new is not None:
                out += [text[done : found[k].start()], new]
                done = found[k + size - 1].end()
            k += size
        return "".join([*out, text[done:]])

    def _other_name(
        self, keys: list[str], found: list[re.Match[str]], text: str, k: int, *, accented: bool
    ) -> tuple[int, str] | None:
        for size in range(min(_LONGEST, len(keys) - k), 0, -1):
            official = self._other.get(" ".join(keys[k : k + size]))
            run = found[k : k + size]
            if official and all(text[a.end() : b.start()].isspace() for a, b in pairwise(run)):
                return size, official if accented else _without_accents(official)
        return None


def _key(word: str) -> str:
    return "".join(ch for ch in fold(word) if ch.isalnum())


def _cut(word: str, cuts: tuple[tuple[int, str], ...]) -> str:
    pieces, last = [], 0
    for at, mark in cuts:
        pieces += [word[last:at], mark]
        last = at
    return "".join([*pieces, word[last:]])


def _without_accents(name: str) -> str:
    return " ".join(fold(part).capitalize() for part in name.split())
