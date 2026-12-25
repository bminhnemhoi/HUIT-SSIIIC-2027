"""Số người kể theo quan hệ ("2 mẹ con", "hai ông bà") hoặc cộng nhiều nhóm ("3 người và 1 em bé") (F07 T054).

Bộ đề xuất đội giữ chỗ trên xuồng theo số này; chưa rõ thì chỉ giữ MỘT chỗ. Vì vậy đọc sót "8 sinh viên trên gác" là
thiếu bảy chỗ. Ngược lại, một con số thiếu mà hiện như đã đủ còn tệ hơn chữ "chưa rõ": "nhà có 2 cháu nhỏ" chưa nói có mấy
người lớn, nên không được đọc thành 2 người.

Quy tắc: chỉ nhận con số do người gửi nói. Quan hệ không kèm số ("vợ chồng em", "ba má tui") chỉ được tính khi đứng đầu một
phép cộng có số. "Trong đó", "gồm", "có" là kể lại người đã tính, không cộng.
"""

from __future__ import annotations

import re

from cuunan.nlp.normalize import fold

MAX_STATED = 500
# Không dấu thì "bon" còn là "bọn", "sau" là "phía sau", "nam" là "nằm": các chữ số này chỉ nhận khi viết có dấu.
# "Ba" còn là cha ("ba mẹ con đang kẹt", "ba cháu"): chỉ nhận trước các chữ không đi được với nghĩa cha.
_WORDS = {"bốn": "4", "năm": "5", "sáu": "6", "bảy": "7", "tám": "8", "chín": "9", "mười": "10"}
_WORD_NUMBER = re.compile(
    rf"(?<![0-9] )(?<!mấy )(?<!mỗi )(?<!cả )(?<!hằng )(?<!nhiều )(?<!bao )\b({'|'.join(_WORDS)})\b"
    r"|\b(ba)\b(?= (?:đứa|chị em|anh em|cha con|bố con|người lớn|sinh viên|cụ|khách))"
)
# "ông Bảy vợ chồng già", "chị Hai mẹ con": tên gọi theo thứ tự sinh, không phải số người ("ong ba" không dấu là ông bà)
_BORN_NTH = re.compile(
    r"\b(?!(?:ong|ba) ba\b)(anh|chị|chi|chú|chu|bác|bac|ông|ong|bà|ba|cô|co|dì|di|cậu|cau|thím|thim|mợ|mo|dượng|duong|cụ|út|ut)"
    r" (hai|ba|tư|tu|bốn|bon|năm|nam|sáu|sau|bảy|bay|tám|tam|chín|chin|mười|muoi)\b"
)
# "ở thôn 5 mẹ con tôi kẹt": số của nơi chốn, ngày giờ
_NUMBER_OF_A_PLACE = re.compile(
    r"\b(thon|xom|to|kp|khu pho|khu|khom|doi|ap|buon|lang|so|hem|ngo|ngach|duong|lau|tang|cap|km|quan|phuong|xa|huyen|lop|ngay"
    r"|thang|nam|luc|cay|tuoi)( so)? \d+\b"
)
_SMALL = {"mot": 1, "hai": 2}

_N = r"(?P<n>\d{1,3}|hai)"
_KIN = (
    r"(?:(?:me|ma|cha|bo|ba) con|ong ba|vo chong|vc|(?:ba|ong|chu|bac|cau|co|di|duong|me) chau|(?:chi|anh) em"
    r"|(?:ba|bo|cha) (?:me|ma)|bo me)"
)
# Một nhóm tự đứng được: con số là tổng số người của nhóm
_GROUP = re.compile(rf"\b{_N} (?:{_KIN}|sinh vien|sv|cong nhan|du khach|tourists)\b(?! (?:cuu ho|dan quan))")
_ALL_OF_US = re.compile(rf"\b{_N} dua\b(?! (?:nho|con|chau|be|tre|em|lon))")
_ADULTS = re.compile(rf"\b{_N} nguoi lon\b")
_PEOPLE = re.compile(rf"\b{_N} (?:nguoi|nhan khau|em hoc sinh|hoc sinh|hs)\b(?! (?:nua|khac)\b)")
_PAIR = re.compile(r"\b(?:vo chong|vc|ong ba|(?:ba|bo) (?:me|ma)|bo me)\b")

_CHILD = r"(?:(?:em|chau|con|dua|tre) (?:be|nho|con|em|chau)|dua (?:be|nho|con|chau)|tre|be|chau|dua|em be|tre em|tre so sinh)"
_OTHERS = (
    rf"(?:nguoi(?: gia| lon| benh)?|{_CHILD}|cu(?: gia| ong| ba)?|(?:ong|ba) cu|thay co|co giao|khach|ba bau"
    r"|hoc sinh|sinh vien|nguoi than)"
)
# "với bé 5 tuổi", "và bà cụ 80 tuổi", "với ba tui": một người, không nói số
_ONE = (
    r"(?:(?:mot |1 )?(?:em be|be|chau (?:be|nho)|dua (?:con|chau|be|nho|em)|con (?:nho|trai|gai|moi)|tre so sinh"
    r"|(?:ba|ong) (?:cu|gia|noi|ngoai|lao)|cu (?:ong|ba|gia)|(?:me|ma|ba|bo|cha|ong|ngoai|noi) (?:gia|toi|tui|em|tao|minh)))"
)
_AND = r",? ?(?:voi|va|cung|cong)"
_ADDED = re.compile(
    rf"\s*(?:{_AND}\s+(?:(?P<n>\d{{1,2}}|mot|hai) {_OTHERS}\b|(?P<pair>vo chong|ong ba)\b)"
    rf"|(?:,? ?(?:voi|va|cung)) (?P<one>{_ONE})\b)"
)
# "người lớn" và "trẻ em" không bao giờ gồm nhau: liền nhau, hay chỉ cách dấu phẩy, vẫn là cộng
_CHILDREN = re.compile(rf",? (?:va |voi )?(?P<n>\d{{1,2}}|mot|hai) {_CHILD}\b")
_WHOSE = r"(?: (?:nha|toi|tui|em|anh|chi|minh|gia|tre|con|lon|nho|trai|gai|noi|ngoai|em trai|em gai))"
_OWNER = re.compile(rf"{_WHOSE}{{0,3}}")
_AND_OTHERS = re.compile(
    r"\b(?:me|ba|ong|bo|ma|cha|chi|anh|em|con|chau|vo|chong|toi|tui|minh)\b[^.;!?]{0,30}?\b(?:cung|voi|va)"
    rf"(?: voi)? {_N} nguoi (?:nua|khac)\b"
)
_ANY = re.compile(
    r"\b(?:con|ba|chong|vc|chau|em|sinh vien|sv|cong nhan|khach|tourists|dua|nguoi|hoc sinh|hs|me|ma)\b"
)


def _number(word: str) -> int:
    return int(word) if word.isdigit() else _SMALL[word]


def _sum_from(t: str, at: int, base: int, *, only_counted: bool = False) -> tuple[int, bool]:
    """Cộng các nhóm nối tiếp nhau bằng "với", "và", "cùng" kể từ ``at``. Trả thêm: có cộng được nhóm nào nói số không.

    ``only_counted``: "4 người với bé 9 tháng" có thể đã tính cả bé, nên sau "N người" chỉ cộng nhóm có nói số."""
    total, counted = base, False
    for _ in range(4):
        owner = _OWNER.match(t, at)
        ends = [owner.end(), at] if owner else [at]
        added = next((m for e in ends if (m := _ADDED.match(t, e))), None)
        if added is None or (only_counted and not added["n"]):
            break
        if added["n"]:
            total, counted = total + _number(added["n"]), True
        else:
            total += 2 if added["pair"] else 1
        at = added.end()
    return total, counted


def stated_total(orig: str) -> int | None:
    """Tổng số người mà tin (chữ thường, còn dấu) kể theo nhóm; ``None`` khi không có cách kể nào ở đây."""
    counted = _BORN_NTH.sub(r"\1 qqq", orig)
    t = fold(_WORD_NUMBER.sub(lambda m: _WORDS[m[1]] if m[1] else "3", counted))
    if _ANY.search(t) is None:
        return None
    t = _NUMBER_OF_A_PLACE.sub(r"\1 qqq", t)
    totals: list[int] = []
    for rx in (_GROUP, _ALL_OF_US):
        totals += [_sum_from(t, m.end(), _number(m["n"]))[0] for m in rx.finditer(t)]
    for m in _PEOPLE.finditer(t):
        base = _number(m["n"])
        total, _ = _sum_from(t, m.end(), base, only_counted=True)
        if total > base:
            totals.append(total)
    for m in _ADULTS.finditer(t):
        if children := _CHILDREN.match(t, m.end()):
            totals.append(_number(m["n"]) + _number(children["n"]))
    for m in _PAIR.finditer(t):
        total, counted = _sum_from(t, m.end(), 2)
        if counted:
            totals.append(total)
    totals += [_number(m["n"]) + 1 for m in _AND_OTHERS.finditer(t)]
    return max((n for n in totals if 1 <= n <= MAX_STATED), default=None)
