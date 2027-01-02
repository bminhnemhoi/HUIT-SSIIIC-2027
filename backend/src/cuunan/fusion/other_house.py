"""Tin nói về nhà của ai: nhà mình hay nhà người thân (F09 research R3).

Một số điện thoại báo "nhà em kẹt trên mái" rồi báo "nhà chị gái em cũng kẹt": hai nhà, hai đội. Nhà người thân không có tên
người hay thôn thì ``household_keys`` không thấy gì, nên tin thứ hai từng chìm vào sự vụ thứ nhất như một tin cập nhật.
"""

import re

from cuunan.nlp.normalize import fold, to_nfc_clean

SELF = "minh"  # nhà của chính người báo

_OF = r"(?:của )?(?:em|e|tôi|tui|toi|tớ|mình|minh|con|cháu|chau|tụi em|tui em|bọn em|chúng tôi)\b(?! ơi\b| oi\b)"
_RANK = r"(?:(?: (?:ruột|ruot|họ|út|ut|cả|hai|ba|tư|tu|năm|nam|sáu|sau|bảy|bay|tám|tam|chín|chin|mười))?)"
# "nhà cô em" chỉ nhận khi có dấu: gõ không dấu thì trùng "nhà có em"; "nhà chồng em", "nhà mẹ em" thường là nhà mình.
_KIN = (
    r"(?:chị gái|chi gai|em gái|em gai|em trai|anh trai|anh rể|anh re|chị dâu|chi dau|em dâu|em dau|em rể|em re"
    r"|cô|dì|di|chú|chu|bác|bac|cậu|cau|mợ|thím|thim|dượng|duong|bạn"
    r"|(?:ông bà|ong ba|ông|ong|bà|ba)(?: nội| ngoại| noi| ngoai))"
)
_SIDE = r"(?:(?:ông bà|ong ba|ông|ong|bà|ba) )?(?:ngoại|ngoai|nội)"  # "nhà ngoại cũng ngập", không cần "em"
_NOT_MOVED_TO = r"(?<!qua )(?<!sang )(?<!đến )(?<!den )(?<!về )(?<!ve )(?<!tới )(?<!toi )(?<!lên )(?<!len )"
_KIN_HOUSE = re.compile(
    rf"\b{_NOT_MOVED_TO}(?:nhà|nha) (?:(?P<kin>{_KIN}){_RANK} {_OF}|(?P<side>{_SIDE})\b"
    r"|(?P<sibling>chị gái|chi gai|anh trai)\b)"
)
# "chạy qua nhà nội", "sang nhà chị gái em": người báo giờ ở đó, nên về sau "nhà nội cũng ngập" vẫn là hộ này
_MOVED_IN = re.compile(
    rf"\b(?:qua|sang|đến|den|về|ve|tới|toi|lên|len) (?:nhà|nha) (?:(?P<kin>{_KIN}){_RANK} {_OF}|(?P<side>{_SIDE})\b)"
)
_KIN_PERSON = re.compile(rf"\b(?P<kin>{_KIN}){_RANK} {_OF}")
_OWN_HOUSE = re.compile(
    r"\b(?:nhà|nha) (?:(?:em|e)(?! (?:gái|gai|trai|dâu|dau|rể|re|họ|bé|be)\b)|tôi|tui|tớ|mình|minh|cháu|chau|tụi em|tui em"
    r"|bọn em|chúng tôi|(?:hai |2 )?(?:vợ chồng|vo chong|mẹ con|me con))\b"
)
_ALSO = re.compile(
    r"\b(?:cũng|cung) (?:(?:đang|dang|bị|bi|đã|da) )*"
    r"(?:kẹt|ket|mắc|mac|ngập|ngap|nước|nuoc|sập|sap|trên|tren|cần|can|vậy|vay|thế)\b"
)
_LANDMARK = r"(?:cho|truong|chua|dinh|uy ban|ubnd|cong|cau|tram|nha tho|nha van hoa|quan|tiem|cay|benh vien|san|duong|ngo)"
# "nhà đối diện", "nhà sau lưng", "thêm 1 nhà nữa"; "nhà đối diện trường học" là địa chỉ của chính nhà đó
_ANOTHER = re.compile(
    rf"\b(?:nha (?:doi dien|sau lung|gan do)(?! {_LANDMARK}\b)"
    r"|(?:them|con) (?:mot|hai|ba|\d{1,2}) (?:nha|ho|gia dinh)|(?:mot|1) (?:nha|ho|gia dinh) nua)\b"
)


def _text(text: str) -> str:
    return " ".join(to_nfc_clean(text).lower().split())


def _owner(m: re.Match[str]) -> str:
    said = fold(next(g for g in m.groupdict().values() if g))
    for side in ("ngoai", "noi"):
        if said.split()[-1] == side:  # "nhà ngoại", "nhà bà ngoại", "nhà ông bà ngoại" là một nhà
            return side
    return said


def house_owners(text: str) -> set[str]:
    """Chủ của các nhà mà tin nhắc tới: ``SELF`` hoặc người thân ("chi gai", "ngoai")."""
    t = _text(text)
    owners = {_owner(m) for m in _KIN_HOUSE.finditer(t)}
    return owners | {SELF} if _OWN_HOUSE.search(t) else owners


def houses_of_the_household(text: str) -> set[str]:
    """``house_owners`` cùng nhà người thân mà cả nhà đã chạy tới: những nhà mà sự vụ của tin này đang nói về."""
    return house_owners(text) | {_owner(m) for m in _MOVED_IN.finditer(_text(text))}


def relatives_named(text: str) -> set[str]:
    return {_owner(m) for m in _KIN_PERSON.finditer(_text(text))}


def names_another_house(text: str, folded: str, houses: set[str], relatives: set[str]) -> str | None:
    """Nhà mà tin này nhắc tới nhưng sự vụ của ``houses`` (nhà đã nhắc), ``relatives`` (người thân đã nhắc) không phải là
    nhà đó; ``None`` khi cùng nhà hoặc không đủ rõ. ``folded``: chữ không dấu, không dấu câu của ``text``."""
    if another := _ANOTHER.search(folded):
        return another.group()
    known = houses or relatives
    also = bool(_ALSO.search(_text(text)))
    for owner in sorted(house_owners(text) - {SELF}):
        if owner not in known and (houses or also):
            return f"nhà {owner}"
    if also and houses and SELF not in houses and house_owners(text) == {SELF}:
        return "nhà người báo"
    return None
