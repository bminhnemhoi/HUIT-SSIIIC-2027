"""Người không tự leo, tự đi được, kể theo trật tự từ thường nói: "đi không nổi", "leo lên gác không được", "không leo lên được"
(F07).

Đọc từng vế một để "leo lên gác, không được tin gì" không thành một câu. "Noi" gõ không dấu còn là "nói" ("bỏ đi không nói
gì") nên có dấu thì theo dấu, không dấu thì nhìn từ đứng sau. Xe, ghe hay con vật đứng trước động từ mà không có người nào
chen giữa thì không phải chuyện người.
"""

from __future__ import annotations

import re

from cuunan.nlp.normalize import fold, has_diacritics

_CLAUSE = re.compile(r"[.,;:!?…()\n]+")
_SAME = dict.fromkeys(("ko", "k", "kg", "khg", "hk", "hong", "hok", "hem", "chang"), "khong") | {
    "dc": "duoc",
    "đc": "duoc",
    "dk": "duoc",
}

_WHERE = r"(?: (?:len|xuong|ra|qua|toi|vo|vao|day|vung|noc|mai|gac|lau|tang|tren|cho|cao|cau|thang|ghe|ban|giuong|nha|be)){0,4}"
_MOVE = r"(?:di lai|dung day|dung vung|dung len|ngoi day|leo|treo|buoc|let|nhuc nhich|cu dong)"
_NOT_SAID = r"(?! (?:gi|cho|ai|voi|mot|la|loi|nang|dung|that|ra|xau|chuyen|them)\b)"
_NOT_GIVEN = r"(?! (?:tin|ai|bao|cuu|ho|an|ngu|gi|may|cho|xa)\b)"
_CANNOT = re.compile(
    rf"\b(?:di(?: (?:ra|vo|len|xuong|qua))?|dung|{_MOVE}{_WHERE}) khong noi\b{_NOT_SAID}"
    rf"|\b{_MOVE}{_WHERE} khong duoc\b{_NOT_GIVEN}"
    rf"|\bkhong {_MOVE}{_WHERE} (?:duoc|noi)\b"
)
_THING = re.compile(
    r"\b(?:xe(?! lan)|ghe|xuong|thuyen|tau|ca no|cano|may|con (?:meo|cho|ga|vit|heo|lon|bo|trau|de|khi))\b"
)
_SOMEONE = re.compile(
    r"\b(?:ong|ba|cu|me|ma|cha|bo|tia|noi|ngoai|chong|vo|anh|chi|em|chau|con|toi|tui|minh|di|chu|bac|co|cau|mo|nguoi|be)\b"
)
# cùng dạng gấp với "đứng", "bước", "nổi" nhưng là từ khác
_OTHER_WORDS = {"dùng", "đừng", "dừng", "đúng", "đụng", "dựng", "buộc", "nói", "nội", "nơi"}


def cannot_move(said: str, said_folded: str) -> bool:
    """``said``: lời gốc chữ thường còn dấu câu. ``said_folded``: dạng gấp của cùng lời, đã bỏ chuyện đã qua."""
    if not _CANNOT.search(said_folded):
        return False
    for clause in _CLAUSE.split(said):
        raw = clause.split()
        words = [_SAME.get(w, w) for w in map(fold, raw)]
        line = " ".join(words)
        for m in _CANNOT.finditer(line):
            first, last = line.count(" ", 0, m.start()), line.count(" ", 0, m.end())
            typed = set(raw[first : last + 1])
            if typed & _OTHER_WORDS or ("treo" in typed and has_diacritics(clause)):
                continue
            before = line[: m.start()]
            things = [t.end() for t in _THING.finditer(before)]
            if things and not _SOMEONE.search(before, things[-1]):
                continue
            return True
    return False
