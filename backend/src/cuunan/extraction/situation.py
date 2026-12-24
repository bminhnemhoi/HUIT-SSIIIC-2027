"""Tin tình hình: người đang ở điểm tránh trú, và thông báo chung không nêu ai cần giúp.

Hai loại tin này nhắc tới nước lên, người già, trẻ nhỏ nên từng từ một giống tin gặp nạn, nhưng không phải P1
(eval/HUONG-DAN-GAN-NHAN.md):

- ``shelter``: nhóm người đang ở trường học, nhà văn hóa, điểm sơ tán. Nước chưa vào thì việc cần lo là tiếp tế; nước tới gần thì
  chỗ đó sắp không còn an toàn; nước đã vào mà không có tầng trên thì họ phải đi ngay.
- ``general_notice``: báo đường, cảnh báo, dặn bà con, không có người, nhà hay số người cụ thể nào.

Có dấu hiệu một người cụ thể đang gặp nạn thì cả hai đều trả về "không", tin đi theo luật chung.
"""

from __future__ import annotations

import re
from enum import StrEnum

from cuunan.nlp.normalize import normalize_for_match


class Shelter(StrEnum):
    KHONG = "khong"  # không phải tin về người ở điểm tránh trú
    AN_TOAN = "an_toan"  # nước chưa tới
    NUOC_TOI_GAN = "nuoc_toi_gan"  # nước đang lên hoặc sát nền
    CO_TANG_TREN = "co_tang_tren"  # nước tới gần hoặc đã vào, còn tầng trên để lên
    DA_NGAP = "da_ngap"  # nước đã vào, không có tầng trên


_NOT_PLACE = re.compile(r"\btrưởng\b|\btrường\s+(?:hợp|kỳ)\b")  # "trưởng thôn", "trường hợp"
_PUBLIC = (
    r"(truong|nha van hoa|hoi truong|nha cong dong|nha sinh hoat|uy ban|tru so|nha tho|diem (tranh lu|tranh tru|tranh|so tan|tam tru)"
    r"|khu (tranh lu|so tan|tam tru)|noi so tan)"
)
_STAY = r"(tranh lu|tranh tru|tam tru|tam lanh|tru|tru an|o nho|o tam|ngu tam|ngu nho|lanh nan|so tan)"
_PEOPLE = r"(\d+|hai|ba|bon|may|nhieu|vai|gan|hon|khoang|chung)( \w+){0,2} (nguoi|ho|ba con|chau|em|hoc sinh|gia dinh|me con)"
# "ở nhà gần trường", "chỗ trú ở trường còn xa": không phải đang ở trường
_NEAR = r"( (?!(nha|gan|canh|sau|truoc|ben|xom|thon|khu|duong|ngo|doi|xa|den|toi|qua|khong|chua|di|muon|can)\b)\w+){0,3}"
_AT_SHELTER = re.compile(
    rf"\b(dang|con|hien|tam|van)( (dang|tam|phai|cung|o))? (o|{_STAY}|so tan|tru){_NEAR} {_PUBLIC}\b"
    rf"|\b(tranh lu|tranh tru|tam tru|tam lanh|o nho|o tam|ngu tam|ngu nho|lanh nan){_NEAR} {_PUBLIC}\b"
    rf"|\b{_PUBLIC}( \w+){{0,14}} (co|con|chua|dang|hien|hien co) {_PEOPLE}\b"
    rf"|\b{_PUBLIC}( \w+){{0,14}} {_PEOPLE}( \w+){{0,4}} {_STAY}\b"
    rf"|\bdiem (tranh lu|tranh tru|tranh|so tan|tam tru)( \w+){{0,12}} {_PEOPLE}\b"
)
_FAR = re.compile(
    r"\b(con xa|xa lam|qua xa|khong (toi|den|qua|ra) duoc|chua (toi|den|qua|ra) duoc|o dau|cho nao)\b"
)
# Nước trong nhà ai đó: tin không chỉ nói về điểm tránh trú
_HOME_FLOODED = re.compile(
    r"\b(nuoc|ngap|(?<!tranh )lu)( \w+){0,4} (nha(?! (van hoa|tho|cong dong|sinh hoat|truong))|giuong|bep"
    r"|(toi|den|ngang|qua) (gac|dau goi|goi|banh xe|nguc|co|bung)|tang (1|mot|tret))\b"
)
_SENTENCES = re.compile(r"(?<=[.;!?…])\s+|\n+")
_WATER = r"(nuoc|lu)"
_HEARSAY = re.compile(
    r"\b(neu|lo|phong khi|de phong|so|co the|du bao|nghe noi|nghe bao)( \w+){0,5} (len|dang)( lai)?\b"
)
_CLOSE = re.compile(
    rf"\b{_WATER}( \w+){{0,3}} (len|dang)\b|\bcon len\b|\blen deu\b|\b{_WATER}( \w+){{0,2}} (cach|sat|mep|ngang|gan)( \w+){{0,2}} (nen|san|cua|them)\b"
    rf"|\b{_WATER}( \w+){{0,2}} (toi|den)( \w+)? {_PUBLIC}\b"
)
_INSIDE = re.compile(
    rf"\b{_WATER}( \w+){{0,3}} (vo|vao|tran|tran vo|tran vao|ngap)( \w+){{0,2}} ({_PUBLIC}|phong|lop|nen|trong)\b"
    rf"|\b{_PUBLIC}( \w+){{0,6}} (bi |da |dang )*(ngap|vo nuoc|vao nuoc)\b"
)
_NOT_INSIDE = re.compile(
    r"\b(chua|khong)( \w+)? (ngap|vo|vao|toi|len|tran)\b|\bngap (duong|san|ngoai|xung quanh|het duong)\b"
)
_UPPER_FLOOR = re.compile(
    r"\b(co|con|len|tren)( \w+){0,2} (lau|gac|tang (2|3|hai|ba|tren))\b|\b(hai|ba|2|3) tang\b"
)
_SOMEONE_OUTSIDE = re.compile(
    r"\b(con|van|chi con|rieng)( \w+){0,6} (o nha|trong nha|ngoai do|ben do|chua ra|chua toi|chua den|chua qua)\b"
    r"|\b(ba|me|ma|ong|cu|noi|ngoai|bac|chu|di|con|chau)( \w+){0,3} o nha\b"
)


def read_shelter(orig: str) -> Shelter:
    """``orig``: bản NFC chữ thường của tin."""
    orig = _NOT_PLACE.sub(" qqq ", orig)
    t = normalize_for_match(orig)
    # đọc từng câu: "bà nằm liệt, nước vô nhà. Điểm sơ tán ở trường còn xa lắm" không phải người đang ở điểm sơ tán
    sentences = [normalize_for_match(s) for s in _SENTENCES.split(orig) if s.strip()]
    staying = any(_AT_SHELTER.search(s) and not _FAR.search(s) for s in sentences)
    if not staying and not (_INSIDE.search(t) and re.search(rf"\b{_PEOPLE}\b", t)):
        return Shelter.KHONG
    if not re.search(rf"\b{_PUBLIC}\b", t) or _SOMEONE_OUTSIDE.search(t):
        return Shelter.KHONG
    now = _NOT_INSIDE.sub(" ", _HEARSAY.sub(" ", t))
    inside = any(re.search(rf"\b{_PUBLIC}\b", m.group(0)) for m in _INSIDE.finditer(now))
    if inside and not _UPPER_FLOOR.search(t):
        return Shelter.DA_NGAP
    if _HOME_FLOODED.search(now):
        return Shelter.KHONG
    if not inside and not _CLOSE.search(now):
        return Shelter.AN_TOAN if staying else Shelter.KHONG
    return Shelter.CO_TANG_TREN if _UPPER_FLOOR.search(t) else Shelter.NUOC_TOI_GAN


_AUDIENCE = r"(ba con|moi nguoi|nguoi dan|cac ho|ho dan|mn|anh em|cac doan|doan( tu thien)?|xe( may| tai| cong)?|ai|nha nao)"
_ADVICE = (
    r"(chu y|luu y|nho|dung|khong nen|nen|chu dong|de phong|canh giac|don|sac|chuan bi|theo doi|khoi lo|yen tam|can than|han che|tranh"
    r"|quay (xe|lai|dau)|di vong|di duong khac|khong (di|qua|len|vo)|di doi)"
)
_NOTICE = re.compile(
    rf"\b(thong bao|canh bao|khuyen cao|cap nhat (tu|tinh hinh|muc nuoc)|tin (canh bao|du bao)|ban tin|du bao)\b"
    rf"|\b{_AUDIENCE}( \w+){{0,8}} {_ADVICE}\b|\b(de nghi|yeu cau|nhac|bao) {_AUDIENCE}\b"
)
_ROAD = re.compile(
    r"\b(duong|cau|deo|doc|ngam|quoc lo|ql|tinh lo|tuyen)\b( \w+){0,14} (ngap|sat|sat lo|lo|dut|sap|cuon|cuon troi|tac|cam|chan|do xuong|chay xiet"
    r"|khong( \w+)? (qua|di|chay)( \w+)? duoc|thong)\b|\b(nui|dat da|ta luy)( \w+){0,3} (lo|do|sat|tran)( \w+){0,3} (deo|duong|quoc lo|cau|doc)\b"
)
_DEEP = re.compile(r"\b(toi|den|ngang|qua|lut)( \w+)? (mai|noc|nguc|bung|co|dau nguoi|cua so|tran|vai)\b")
_SOMEONE = re.compile(
    r"\b\d+ (tuoi|nguoi|ho|nha|me con|chau|em|cu|thang|dua)\b|\b(nha|gia dinh|xom|que|phong|tro) (em|toi|tui|minh|con|chau|chung em|chung toi)\b"
    r"|\b(ba|me|ma|ong|vo|chong|con|anh|chi|em|chau|bac|chu|co|di|cau|noi|ngoai) (em|toi|tui|minh|con|chau|noi|ngoai)\b"
    r"|\b(ba|ong|anh|chi|bac|chu|co|di|cau|thim) (nam|tu|ba|hai|sau|bay|tam|chin|muoi|ut)\b"
    r"|\b(em|tui|toi) (dang|bi|o|can|het)\b|\bco (mot |1 )?(ba|cu|ong|me con|em be|chau be|hai|gia dinh)\b|\bco (mot nguoi|1 nguoi|nguoi (bi|ket|gia|dang|chua|vua|duoi|can|benh|o|mac|chet|mat))\b|\bco lap\b"
    r"|\bnha (bac|chu|co|di|ong|ba|anh|chi|cau|thim|mo)\b"
)
# Sạt lở, sập trúng chỗ có người ở thì không phải chuyện đường sá
_HOUSE_HIT = re.compile(
    r"\b(?:nhà|xóm|thôn|bản|người|trường)(?:\s+\w+){0,4}\s+(?:bị\s+)?(?:vùi|sập|sụp|sạt|lấp|đổ)\b"
    r"|\b(?:vào|trúng|lấp|vùi)(?:\s+\w+)?\s+(?:nhà|xóm|người|hai|ba|\d+)\b"
    r"|\b(?:nha|xom|thon|ban|nguoi|truong)(?: \w+){0,4} bi (?:vui|sap|sat|lap)\b|\b(?:trung|lap|vui)(?: \w+)? (?:nha|xom|nguoi)\b"
)


# "Bà con" là người nghe, không phải "bà" và "con" của người gửi
_NEIGHBOURLY = re.compile(r"\bba con\b(?! (em|toi|tui|minh|nay|kia)\b)")
_STUCK_THERE = re.compile(
    r"\b(chua|khong)( \w+){0,2} (di|ra|thoat|toi|so tan|len)( \w+)? duoc\b|\b(con|van)( \w+){0,3} (nguoi|ho|nha|ket)\b|\bket\b"
)
# Lời dặn cho mọi người thì "đưa người già, trẻ nhỏ đi trước" là lời khuyên, không phải lời nhờ đưa một người đi
_TO_EVERYONE = re.compile(
    r"\b(thong bao|canh bao|khuyen cao|chu y|luu y|chu dong|uu tien|nhac ba con|de nghi)\b"
)


_ADVICE_ABOUT_GROUPS = re.compile(
    r"\b(?:ưu\s+tiên|di\s+dời|sơ\s+tán|đưa|giúp|hỗ\s+trợ|chăm\s+sóc|để\s+ý|canh\s+chừng|trông|dời|chú\s+ý|uu tien|di doi|so tan|dua|giup|ho tro)"
    r"(?:\s+(?:đưa|di\s+dời|các|những|cho|dua|di|doi|cac|nhung))*"
    r"(?:[\s,]+(?:và|hoặc|va|hoac)?\s*(?:người\s+(?:già|cao\s+tuổi|bệnh|khuyết\s+tật|yếu)|trẻ\s+(?:nhỏ|em|con)|phụ\s+nữ(?:\s+(?:mang\s+thai|có\s+thai|có\s+bầu))?|bà\s+bầu"
    r"|nguoi (?:gia|cao tuoi|benh|khuyet tat|yeu)|tre (?:nho|em|con)|phu nu(?: (?:mang thai|co thai|co bau))?|ba bau))+\b"
)


def without_advice(orig: str) -> str:
    """Bỏ lời dặn về cả nhóm ("ưu tiên đưa người già, trẻ nhỏ đi trước"). Sau đó còn người dễ tổn thương nào thì đó là người thật."""
    return _ADVICE_ABOUT_GROUPS.sub(" ", orig)


def general_notice(orig: str, asks_to_move_someone: bool) -> bool:
    """Tin báo chung, không có người hay nhà cụ thể nào đang cần giúp."""
    t = normalize_for_match(_NOT_PLACE.sub(" qqq ", orig))
    if asks_to_move_someone and not _TO_EVERYONE.search(t):
        return False
    who = _NEIGHBOURLY.sub("moi nguoi", t)
    if _SOMEONE.search(who) or _STUCK_THERE.search(who) or _DEEP.search(t) or _HOUSE_HIT.search(orig):
        return False
    return bool(_NOTICE.search(t) or _ROAD.search(t))
