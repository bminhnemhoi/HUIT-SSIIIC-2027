"""Đưa "thoát ra không được", "không thể thoát ra" về "không thoát ra được" trước khi bộ quy tắc đọc (F07).

Các luật về mắc kẹt, mất liên lạc, đi viện, khó thở viết theo trật tự "không … được". Người dân thường nói ngược lại, thay "được"
bằng "nổi", hay nói "không thể …", "không kịp …"; trước 02/01/2027 chỉ riêng cách nói đó làm tin rơi từ P1 xuống P2, P3. Đổi một
lần ở đây thì mọi luật sẵn có tự áp đúng mức của câu tương đương, không phải viết thêm mẫu cho từng luật.

Xét từng vế để "ra ngoài, không được tin gì" không thành một câu. Chủ ngữ là xe, ghe, con vật thì để nguyên. Chuyện không tự
leo, tự đi được nằm ở ``cannot_move``.
"""

from __future__ import annotations

import re
from collections.abc import Iterator

from cuunan.nlp.normalize import fold

CLAUSE_END = re.compile(r"([.,;:!?…()\n]+)")
# "nói" cùng dạng gấp với "nổi": có dấu thì theo dấu, không dấu thì nhìn từ đứng sau
NOT_SPEECH = r"(?! (?:gi|cho|ai|voi|mot|la|loi|nang|dung|that|ra|xau|chuyen|them)\b)"
# "không được tin gì", "không được bao xa": không phải không làm nổi
NOT_A_THING_GIVEN = r"(?! (?:tin|ai|bao|cuu|ho|an|ngu|gi|may|cho|xa)\b)"
OTHER_WORDS = frozenset(
    {
        "dùng",
        "đừng",
        "dừng",
        "đúng",
        "đụng",
        "dựng",
        "buộc",
        "nói",
        "nội",
        "nơi",
        "thơ",
        "thờ",
        "thợ",
        "thỏ",
        "thọ",
        "dạy",
        "đẩy",
        "đây",
        "dây",
        "đầy",
        "dày",
        "dầy",
        "đậy",
    }
)

_SAME = dict.fromkeys(("ko", "k", "kg", "khg", "hk", "hong", "hok", "hem", "chang"), "khong") | {
    "dc": "duoc",
    "dk": "duoc",
}
_SOMEONE = r"(?:ong|ba|cu|me|ma|cha|bo|tia|noi|ngoai|chong|vo|anh|chi|em|chau|con|toi|tui|minh|di|chu|bac|co|cau|mo|nguoi|be|nha)"
_A_PERSON = re.compile(rf"\b{_SOMEONE}\b")
_SOMEONE_LAST = re.compile(rf"\b{_SOMEONE}\s*$")
_A_THING = re.compile(
    r"\b(?:xe(?! lan)|ghe|xuong|thuyen|tau|ca no|cano|may|con (?:meo|cho|ga|vit|heo|lon|bo|trau|de|khi))\b"
)
# Động từ tự nó đã nói chuyện thoát thân, đi viện, liên lạc hay thở
_CLEAR = (
    r"thoat(?: (?:ra|khoi|ngoai|nha))*|(?:di )?ra ngoai|di ra|(?:loi|boi) (?:ra|vo|vao|qua)(?: (?:ngoai|bo|duong|nha))?"
    r"|(?:di|toi|len|vao|vo|ra) (?:benh )?vien|lien lac(?: lai)?|tho"
)
# "ra", "chạy" một mình còn đi với nhiều thứ khác ("rút tiền ra không được", "không kịp chạy đồ"): đứng trước thì phải ngay sau
# người hoặc ở đầu vế, đứng sau thì phải hết vế
_BARE = r"chay(?: (?:ra|thoat))?|ra"
_VERB = rf"(?P<verb>{_CLEAR}|(?P<bare>{_BARE}))"
_ENDS = r"(?= (?:nua|roi|luon|duoc|noi|ma|vi|het|dau)\b|$)"
_ABLE = rf"(?:noi\b{NOT_SPEECH}|duoc\b{NOT_A_THING_GIVEN})"
# "thoát ra không được", "thoát ra chưa được", "ra không kịp"
_VERB_FIRST = re.compile(rf"\b{_VERB} (?P<neg>khong|chua) (?:(?P<kip>kip)\b|{_ABLE})")
_OTHER_FORMS = (
    re.compile(rf"\bkhong (?:the|(?:co )?cach nao|lam sao)(?: ma)? {_VERB}{_ENDS}(?: {_ABLE})?"),
    # "không kịp thở" là nói bận rộn, nên "thở" không có ở đây
    re.compile(rf"\bkhong (?P<kip>kip) (?!tho\b){_VERB}{_ENDS}"),
    re.compile(rf"\bkhong {_VERB} noi\b{NOT_SPEECH}"),
    re.compile(rf"\bhet (?P<verb>{_CLEAR}) (?:duoc|noi\b{NOT_SPEECH})\b"),
)


def folded_line(words: list[str]) -> str:
    """Dạng gấp của một vế, chữ tắt của "không", "được" viết đủ; số từ giữ nguyên để chỉ ngược về từ gốc."""
    return " ".join([_SAME.get(w, w) for w in map(fold, words)])


def about_a_thing(before: str) -> bool:
    """Xe, ghe, con vật đứng trước động từ mà không có người nào chen giữa."""
    ends = [m.end() for m in _A_THING.finditer(before)]
    return bool(ends) and not _A_PERSON.search(before, ends[-1])


def spans(rx: re.Pattern[str], line: str) -> Iterator[tuple[int, int, str, re.Match[str]]]:
    """(từ đầu, từ cuối, phần đứng trước, chỗ khớp) của mỗi chỗ ``rx`` khớp trên ``folded_line`` của một vế."""
    for m in rx.finditer(line):
        yield line.count(" ", 0, m.start()), line.count(" ", 0, m.end()), line[: m.start()], m


def _in_usual_order(clause: str) -> str:
    words = clause.split()
    if len(words) < 2:
        return clause
    # gấp dấu là phần tốn thời gian nhất, nên chỉ gấp lại khi vế vừa đổi; mẫu nào cũng cần một trong ba chữ này
    line = folded_line(words)
    if not ("khong" in line or "chua" in line or "het" in line):
        return clause
    for rx in (_VERB_FIRST, *_OTHER_FORMS):
        found = list(spans(rx, line))
        for first, last, before, m in reversed(found):
            part = m.groupdict()
            if OTHER_WORDS & {w.lower() for w in words[first : last + 1]} or about_a_thing(before):
                continue
            if rx is _VERB_FIRST and part["bare"] and before.strip() and not _SOMEONE_LAST.search(before):
                continue
            start = first + m.string.count(" ", m.start(), m.start("verb"))
            words[first : last + 1] = [
                "chưa" if part.get("neg") == "chua" else "không",
                *words[start : start + part["verb"].count(" ") + 1],
                "kịp" if part.get("kip") else "được",
            ]
        if found:
            line = folded_line(words)
    if words == clause.split():
        return clause
    lead, tail = clause[: len(clause) - len(clause.lstrip())], clause[len(clause.rstrip()) :]
    return lead + " ".join(words) + tail


def usual_order(text: str) -> str:
    parts = CLAUSE_END.split(text)
    parts[::2] = map(_in_usual_order, parts[::2])
    return "".join(parts)
