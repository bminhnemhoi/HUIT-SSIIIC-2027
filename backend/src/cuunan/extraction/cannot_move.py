"""Người không tự leo, tự đi được, kể theo trật tự từ thường nói: "đi không nổi", "leo lên gác không được", "không leo lên được"
(F07).

Đọc từng vế một để "leo lên gác, không được tin gì" không thành một câu. "Noi" gõ không dấu còn là "nói" ("bỏ đi không nói
gì") nên có dấu thì theo dấu, không dấu thì nhìn từ đứng sau. Xe, ghe hay con vật đứng trước động từ mà không có người nào
chen giữa thì không phải chuyện người.
"""

from __future__ import annotations

import re

from cuunan.extraction.word_order import (
    CLAUSE_END,
    NOT_A_THING_GIVEN,
    NOT_SPEECH,
    OTHER_WORDS,
    about_a_thing,
    folded_line,
    spans,
)
from cuunan.nlp.normalize import has_diacritics

_WHERE = r"(?: (?:len|xuong|ra|qua|toi|vo|vao|day|vung|noc|mai|gac|lau|tang|tren|cho|cao|cau|thang|ghe|ban|giuong|nha|be)){0,4}"
_MOVE = r"(?:di lai|di dung|tu di|nhac chan|dung day|dung vung|dung len|ngoi day|leo|treo|buoc|let|nhuc nhich|cu dong)"
_CANNOT = re.compile(
    rf"\b(?:di(?: (?:ra|vo|len|xuong|qua))?|dung|day|{_MOVE}{_WHERE}) khong noi\b{NOT_SPEECH}"
    rf"|\b{_MOVE}{_WHERE} khong duoc\b{NOT_A_THING_GIVEN}"
    rf"|\bkhong {_MOVE}{_WHERE} (?:duoc|noi)\b"
    r"|\b(?:di|dung) khong vung\b|\bphai co nguoi (?:cong|khieng|bong|diu)\b"
)


def cannot_move(said: str, said_folded: str) -> bool:
    """``said``: lời gốc chữ thường còn dấu câu. ``said_folded``: dạng gấp của cùng lời, đã bỏ chuyện đã qua."""
    if not _CANNOT.search(said_folded):
        return False
    for clause in CLAUSE_END.split(said)[::2]:
        words = clause.split()
        for first, last, before, _ in spans(_CANNOT, folded_line(words)):
            typed = set(words[first : last + 1])
            if typed & OTHER_WORDS or ("treo" in typed and has_diacritics(clause)):
                continue
            if not about_a_thing(before):
                return True
    return False
