"""Tên xã, phường, huyện đã nhập đi TRƯỚC 1/7/2025 mà người dân vẫn dùng: "phường Thắng Lợi", "xã An Hải", huyện Nam Đông.

``vietnamadminunits`` giữ các tên này ở cột tên gọi khác của đơn vị đã nhận chúng, viết liền và không dấu: dòng của
Phường Thành Công (Buôn Ma Thuột) có ``["phuongthangloi", "thangloi"]``. Mô-đun này tách chúng lại thành từng tiếng để so
với câu của người dân. Tách theo tần suất của từng tiếng trong chính tên các đơn vị hành chính, nên "anhai" ra "an hai"
chứ không ra "anh ai".
"""

from __future__ import annotations

import json
import math
import re
from collections import Counter
from collections.abc import Iterable, Mapping
from functools import cache

MAX_SYLLABLES = 5
MAX_SYLLABLE_LETTERS = 7  # "nghieng" là tiếng dài nhất
_WARD_KEY = re.compile(r"^(phuong|xa|thitran)(.+)$")
_DISTRICT_KEY = re.compile(r"^(huyen|quan|thixa|thanhpho)(.+)$")


def ward_names(alias_json: str | None, syllables: Mapping[str, int]) -> list[tuple[str, str]]:
    """``[(loại đơn vị, tên trơn)]`` đã gấp của các xã nhập vào đơn vị này: ``[("phuong", "thang loi")]``."""
    units = {"phuong": "phuong", "xa": "xa", "thitran": "thi tran"}
    found = (_WARD_KEY.match(key) for key in _keys(alias_json))
    named = [(units[m.group(1)], split(m.group(2), syllables)) for m in found if m]
    return list(dict.fromkeys((unit, name) for unit, name in named if name))


def district_names(alias_json: str | None, syllables: Mapping[str, int]) -> list[str]:
    """Tên trơn đã gấp của các huyện nhập vào huyện này: ``["nam dong"]`` ở dòng của huyện Phú Lộc."""
    found = (_DISTRICT_KEY.match(key) for key in _keys(alias_json))
    return list(dict.fromkeys(name for m in found if m and (name := split(m.group(2), syllables))))


def syllable_counts(folded_names: Iterable[str]) -> Counter[str]:
    return Counter(word for name in folded_names for word in name.split() if not word.isdigit())


def split(key: str, syllables: Mapping[str, int]) -> str | None:
    """Tách "thangloi" thành "thang loi": lấy cách tách có tích tần suất các tiếng lớn nhất."""
    if key.isdigit():
        return str(int(key))
    if not key.isalpha():
        return None
    total = sum(syllables.values()) or 1

    @cache
    def best(rest: str, left: int) -> tuple[float, str] | None:
        if not rest:
            return 0.0, ""
        if left == 0:
            return None
        options = []
        for size in range(1, min(len(rest), MAX_SYLLABLE_LETTERS) + 1):
            tail = best(rest[size:], left - 1)
            if tail is None:
                continue
            word = rest[:size]
            count = syllables.get(word, 0)
            # tiếng lạ ("blang", "kpam"): càng dài càng khó tin, để "eablang" không bị giữ nguyên một khối
            weight = math.log(count / total) if count else math.log(0.1 / total) - size * math.log(12)
            options.append((weight + tail[0], f"{word} {tail[1]}".strip()))
        return max(options) if options else None

    found = best(key, MAX_SYLLABLES)
    return found[1] if found else None


def _keys(alias_json: str | None) -> list[str]:
    if not alias_json:
        return []
    try:
        keys = json.loads(alias_json)
    except ValueError:
        return []
    return [k for k in keys if isinstance(k, str)]
