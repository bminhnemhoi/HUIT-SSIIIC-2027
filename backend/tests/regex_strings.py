"""Sinh chuỗi khớp một biểu thức chính quy, cho các kiểm thử cần thử MỌI nhánh của một mẫu thay vì vài câu tự nghĩ ra.

Chỉ hỗ trợ những phần mà mẫu trong ``cuunan/extraction`` dùng. Chuỗi sinh ra luôn được thử lại bằng chính mẫu đó, nên các điều
kiện nhìn trước, nhìn sau không cần dựng: chuỗi nào không khớp thì bỏ."""

import random
import re
from re import _constants as sc  # type: ignore[attr-defined]
from re import _parser as sp  # type: ignore[attr-defined]
from typing import Any

_ANY_OF = {sc.CATEGORY_WORD: "a", sc.CATEGORY_DIGIT: "4", sc.CATEGORY_SPACE: " ", sc.CATEGORY_NOT_SPACE: "a", sc.CATEGORY_NOT_WORD: " "}  # fmt: skip


def _one_of(members: list[Any], rng: random.Random) -> str:
    if members[0][0] is sc.NEGATE:
        return "a"
    op, value = rng.choice(members)
    if op is sc.LITERAL:
        return chr(value)
    return chr(rng.randint(*value)) if op is sc.RANGE else _ANY_OF[value]


def _spell(tree: Any, rng: random.Random, groups: dict[int, str]) -> str:
    out: list[str] = []
    for op, value in tree:
        if op is sc.LITERAL:
            out.append(chr(value))
        elif op in (sc.NOT_LITERAL, sc.ANY):
            out.append("a")
        elif op is sc.IN:
            out.append(_one_of(value, rng))
        elif op is sc.BRANCH:
            out.append(_spell(rng.choice(value[1]), rng, groups))
        elif op is sc.SUBPATTERN:
            groups[value[0]] = _spell(value[3], rng, groups)
            out.append(groups[value[0]])
        elif op in (sc.MAX_REPEAT, sc.MIN_REPEAT, sc.POSSESSIVE_REPEAT):
            low, high, inner = value
            out += [_spell(inner, rng, groups) for _ in range(rng.randint(low, min(high, low + 2)))]
        elif op is sc.GROUPREF:
            out.append(groups.get(value, ""))
        elif op is sc.AT and value is sc.AT_BOUNDARY:
            out.append(" ")
        elif op not in (sc.AT, sc.ASSERT, sc.ASSERT_NOT):
            raise NotImplementedError(op)
    return "".join(out)


def strings_matching(pattern: re.Pattern[str], count: int, seed: int = 1) -> list[str]:
    """Tối đa ``count`` chuỗi khác nhau khớp ``pattern``; cùng ``seed`` thì cùng kết quả."""
    rng, tree = random.Random(seed), sp.parse(pattern.pattern, pattern.flags)
    found: dict[str, None] = {}
    for _ in range(count * 4):
        text = re.sub(r"\s+", " ", _spell(tree, rng, {})).strip()
        if pattern.search(text):
            found[text] = None
            if len(found) == count:
                break
    return list(found)
