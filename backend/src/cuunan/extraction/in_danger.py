"""Người đang ở dưới nước hay trong đám cháy, kể bằng câu ngắn bình thường (F07 T052).

"Có người đang chới với dưới nước", "ảnh níu cành cây giữa dòng, đầu cứ chìm xuống", "cháy nhà, còn người bên trong". Các mẫu
"bị nước cuốn", "mắc kẹt" không khớp những câu này. ``scenes.py`` lo ba cảnh dài hơn (lật ghe, bị đè, trôi về phía nguy hiểm).

Có thêm ``without_aspect``: "đang", "vừa", "vẫn" chen giữa người và động từ ("có người ĐANG bị nước cuốn") làm trượt mẫu viết
sát; người gọi dò thêm một lần trên bản đã bỏ các chữ này.
"""

from __future__ import annotations

import re
from collections.abc import Callable
from enum import StrEnum

from cuunan.extraction.scenes import KIN_ACCENTED, WHO, only_real_people
from cuunan.nlp.normalize import normalize_for_match


class Danger(StrEnum):
    XE_DUOI_NUOC = "xe_duoi_nuoc"  # xe có người bị nước đẩy, cuốn
    BI_VUI = "bi_vui"
    CON_NGUOI_KHONG_RO = "con_nguoi_khong_ro"  # "nghe có tiếng kêu", "không biết còn ai ở trong"
    DUOI_NUOC = "duoi_nuoc"
    CHAY_CO_NGUOI = "chay_co_nguoi"
    CHAY = "chay"  # có đám cháy, chưa rõ còn ai trong đó: người trực gọi lại và báo 114


_ASPECT = re.compile(
    r"\b(?:đang|vừa mới|vừa|mới|vẫn còn|vẫn|cứ|đều|lại)\s+(?=(?:đang\s+|vừa\s+)?(?:bị|mắc|kẹt|chìm|trôi|nước|lũ|bám|đứng|ngồi|ở)\b)"
    r"|\b(?:dang|vua moi|vua|moi|van con|van|cu|deu|lai)\s+(?=(?:bi|mac|ket|chim|troi|bam|dung|ngoi)\b)"
)
# "thằng bé trước nhà bị nước cuốn": chỗ đứng chen giữa người và chuyện xảy ra
_WHERE = re.compile(
    r"\b(?:trước|cạnh|kế|gần|sát|bên|ở|truoc|canh|ke|gan|sat|ben|o)\s+(?:nhà|xóm|nha|xom)(?:\s+(?:em|tôi|tui|mình|bên|dưới|trên|toi|minh|ben|duoi|tren))?\s+(?=(?:đang |vừa |mới |dang |vua |moi )?(?:bị|bi|mắc|kẹt|chìm|trôi|mac|ket|chim|troi)\b)"
)

_WATER = r"(nuoc|lu|lut|song|suoi|kenh|kinh|muong|ho|ao|bien|dong|cong|dap|tran)"
_AMID_WATER = rf"(giua( dong)? {_WATER}|duoi {_WATER}|trong (dong )?(nuoc|lu)|giua dong|theo dong)"
_HOLD = r"(bam|niu|vin|om|du|ghi|quo|giu)"
_TO_HOLD = r"(cay|canh( cay)?|nhanh( cay)?|goc( cay)?|cot( dien)?|tru( dien)?|coc|lan can|thanh cau|phao|be|day|bui|khuc go|thung|can)"
_STRUGGLING = re.compile(
    rf"{WHO}( (?!(nha|xe|ghe|do)\b)\w+){{0,5}} (choi voi|lop ngop|vung vay|dang duoi|sap chim|chim (nghim|dan|xuong|mat|luon|roi|han|duoi)|chim$|duoi suc)\b"
    rf"|{WHO}( \w+){{0,4}} (keu cuu|vay tay|la lon|keu la)( \w+){{0,4}} {_AMID_WATER}\b"
    r"|\bdau( \w+){0,2} chim (xuong|roi)?( \w+)?( noi len)?\b|\bchim xuong( roi)?( lai)? noi len\b|\b(tay|dau)( \w+){0,2} (ngoi|nho|nhap nho|gio)( \w+)? len( \w+){0,4} (mat tieu|mat hut|chim|khong thay)\b|\bngoi len hup xuong\b"
)
_HOLDING_ON = re.compile(
    rf"\b{_HOLD}( (chat|vao|vo|lay|duoc|theo|tam|mot|cai|may|vo duoc|vao duoc|tren))* {_TO_HOLD}\b"
)
_TIRING = re.compile(
    rf"\b{_AMID_WATER}\b|\b(duoi (suc|lam|qua)|het (suc|hoi)|sap (buong|tuot|troi|chim|het suc|khong chiu)|nuoc( \w+)? (cuon|xiet|chay|keo|manh)|bi (cuon|troi))\b"
)

# "cháy" gấp lại trùng "chạy", "chảy": chỉ nhận khi có dấu, hoặc cụm không dấu rõ nghĩa
_FIRE = re.compile(
    r"\bcháy\b(?!\s+(?:hàng|máy|nắng|túi|vé|da|bóng|cầu chì|hết tiền|bo|nguồn|pin|motor|mô tơ|giáo án|kèo|phố))|\bhoả hoạn\b|\bhỏa hoạn\b|\bbốc (?:cháy|lửa)\b"
    r"|\bnổ\s+(?:bình\s+)?(?:ga|gas)\b|\b(?:chay nha|nha chay|boc chay|hoa hoan|lua chay|chay lon|phat hoa|no (?:binh )?gas?)\b(?! (?:lu|lut|bao|ra|di|ve|qua))"
)
_FIRE_OVER = re.compile(
    r"\b(da|vua) (dap|tat)( \w+)?( (tat|xong|duoc|roi))?|\b(tat|dap) (roi|xong|duoc roi|het)\b|\bphong (chay|hoa)|\bdiem chay\b|\bpccc\b|\bnguy co\b|\bde phong\b|\bneu\b|\bkhong ai (bi|sao|trong)\b"
)
_FIRE_LONG_AGO = re.compile(
    r"\b(nam (ngoai|kia|truoc)|thang truoc|tuan truoc|hom (truoc|kia)|hoi (truoc|nam))\b"
)
_CAUGHT = re.compile(
    rf"\b(mac ket|ket|bong|phong|ngat|chua ra|khong ra|o trong|ben trong|trong nha|trong do|trong phong|tren lau|tren gac|tren tang|gac xep|keu cuu|bi thuong|cuu|khong (xuong|ra|thoat)( \w+)? duoc|khong( co)? (loi|duong) (ra|thoat)|(ngat|sac) khoi|khoi( \w+){{0,2}} (nhieu|kin|day|den))\b|\bcon( \w+)? (nguoi|{WHO})\b"
)


_CAR = r"(o ?to|oto|xe( (khach|tai|may|bus|buyt|ban tai|hoi|con|\d+ cho|cho \w+))?|taxi|container)"
_CAR_IN_WATER = re.compile(
    rf"\b{_CAR}\b( \w+){{0,12}} ((bi )?(nuoc|lu|dong nuoc)( \w+){{0,2}} (day|cuon|cuon troi|xo|quat|dun|keo)|(bi )?(cuon|troi|day (ra|khoi|xuong)|chim|nghieng dan)|(lui|lao|rot|roi|lat|nhao|te|gat|truot|phong|sup) (xuong|vao|vo)|chet may giua)\b"
)
_ABOARD = re.compile(
    rf"\b(ben trong|trong xe|tren xe|o trong|ngoi trong|trong do|trong cabin)( \w+){{0,3}} (co|con|nguoi|\d+|hai|ba|bon|may)\b|\b(co|con|cho)( \w+){{0,4}} (nguoi|em be|chau|khach|hoc sinh|be)( \w+){{0,4}} (ben trong|trong xe|tren xe|o trong|trong do|trong cabin)\b"
    rf"|\bdap (cua|kinh)|\bcua( \w+){{0,2}} khong mo\b|\bkhong mo( duoc)? cua\b|\bket( \w+){{0,2}} (trong|o) (ca ?bin|xe|ghe lai)|\b{WHO}( \w+){{0,3}} (ket|mac ket)( \w+){{0,2}} (trong|tren) (xe|o to|cabin)\b|\bco (nguoi|tai xe|hai|ba|\d+)( \w+){{0,3}} (chua|khong) (ra|thoat)\b"
)
# "xe tải bị đất gạt xuống vực, lái xe còn kẹt trong ca bin"
_WRECK = re.compile(
    r"\b(ket|mac ket|ben)( \w+){0,2} (trong|o) (ca ?bin|xe|ghe lai)\b( \w+){0,8} (bep|dum|vuc|lat)\b|\b(vuc|lat|bep|dat)\b( \w+){0,10} ket( \w+){0,2} (trong|o) (ca ?bin|xe|ghe lai)\b"
)
_FLOOD_TOOK_HOUSES = re.compile(r"\b(lu|nuoc|lu ong|lu quet)( \w+){0,5} (cuon|quet|keo)( \w+){0,3} nha\b")
_ALL_OUT = re.compile(
    r"\b(nguoi|tai xe|ai|ca nha|moi nguoi|deu|hai vo chong|me con)( \w+){0,3} (an toan|khong sao|len bo|thoat|ra (duoc|kip|ngoai)|nhay ra|on)\b|\bkhong( co)? (ai|nguoi)( \w+)? (trong|tren|o|bi|sao)\b"
)
_KNOCKED_DOWN = re.compile(
    rf"{WHO}( \w+){{0,8}} bi (nuoc|lu|dong nuoc|song)( \w+)? (quat|danh|xo|hat|day)( \w+)? (nga|te|nhao)\b|\btroi( \w+)? ca nguoi\b"
)
_EARTH = r"(dat da|dat|qua doi|doi|nui|ta luy|vach nui|bun|da|nha|lan|tuong|mai|ham|tran|san|gac)"
_CAME_DOWN = re.compile(
    rf"\b{_EARTH}( \w+){{0,6}} (chon|vui|lap|sap|xap|sup|up xuong|up vao|do ap|do xuong|tran xuong|tran vao|ap xuong|ap vao|lo|truot|do)\b|\b(chon|vui)( \w+)? (luon|ca|mat|lap)\b"
)
_FROM_BELOW = re.compile(
    r"\btieng( \w+)? (khoc|keu|ren|la|go|cuu|nguoi)( \w+){0,4} (trong|duoi|ben|tu|o cho|goc)\b|\bnghe( \w+)? (ren|khoc|keu|la)\b|\b(\d+|hai|ba|bon|nam|sau|bay|tam|chin|muoi) nguoi( \w+){0,2} (o |con )?trong (do|day|ay|no)\b|\b(dem|con|van|dang)( \w+){0,2} thieu( \w+){0,2} (nguoi|anh em|dua|chau|em|cong nhan)\b"
    rf"|\b{WHO}( \w+){{0,2}} (luc do|dang|con|van|chua ra)( \w+){{0,5}} (trong (do|ay|day|no|dong|bep|phong)|ben trong|o trong|ben duoi|duoi do|duoi ay|duoi dong)\b"
)
_NO_ANSWER = re.compile(r"\b(goi|keu|hoi)( \w+){0,2} khong( thay)?( ai)? (thua|tra loi|len tieng|dap)\b")
_MISSING = re.compile(
    r"\b(thieu|mat tich|khong thay|chua thay)( \w+){0,2} (nguoi|anh em|dua|chau|em|cong nhan)\b"
)
_MAYBE_SOMEONE = re.compile(
    r"\bkhong (biet|ro)( \w+){0,2} (co|con)( \w+)? (ai|nguoi)\b(?! (giup|cho|ban|nhan|lam|biet|cuu))|\bnghe( \w+){0,3} tieng( \w+)? (nguoi|keu|khoc|la|ren|cuu|go)\b"
)


# Dò rẻ trước: không có động từ nào ở đây thì mọi mẫu dưới nước, trên xe, bị vùi đều trượt
_WORTH_READING = re.compile(
    r"\b(chim|choi voi|lop ngop|vung vay|duoi suc|dang duoi|vay tay|keu cuu|keu la|la lon|bam|niu|vin|om|du|ghi|quo|giu|xe|o ?to|oto|taxi|container|ca ?bin|ghe lai|cuon|quet|keo|chon|vui|lap|sap|xap|sup|up|do|tran|ap|lo|truot|vuc"
    r"|tieng|thieu|quat|danh|xo|hat|nga|te|ca nguoi|nhao|troi|(hup|noi) (xuong|len)|(ngoi|nho|gio) len|khong (biet|ro))\b"
)


_IN_TROUBLE = re.compile(
    r"\b(choi voi|lop ngop|vung vay|dang duoi|chim|duoi suc|keu cuu|vay tay|la lon|keu la|ngoi len|nho len|gio len)\b"
)
_THROWN = re.compile(r"\b(nga|te|nhao|ca nguoi)\b")


def without_place(orig: str) -> str:
    return _WHERE.sub("", orig)


def without_aspect(orig: str) -> str:
    """Bỏ "đang", "vừa", "trước nhà"... đứng ngay trước chuyện xảy ra. "Sắp" thì giữ: chưa xảy ra."""
    return _ASPECT.sub("", without_place(orig))


def read_danger(orig: str, happening_now: Callable[[str], str]) -> set[Danger]:
    """``orig``: bản NFC chữ thường của tin đã bỏ vế không còn hiệu lực."""
    found: set[Danger] = set()
    plain = normalize_for_match(orig)
    if not (_WORTH_READING.search(plain) or _FIRE.search(orig)):
        return found
    people = happening_now(
        normalize_for_match(only_real_people(KIN_ACCENTED.sub("người", without_aspect(orig))))
    )
    if re.search(rf"\b{_WATER}\b|\bchim\b", people) and (
        (_IN_TROUBLE.search(people) and _STRUGGLING.search(people))
        or (_HOLDING_ON.search(people) and _TIRING.search(people) and re.search(rf"{WHO}\b", people))
    ):
        found.add(Danger.DUOI_NUOC)
    out = bool(_ALL_OUT.search(plain))
    if not out and _WRECK.search(plain):
        found.add(Danger.BI_VUI)
    if (
        not out
        and _FLOOD_TOOK_HOUSES.search(plain)
        and re.search(r"\btieng( \w+){0,2} (keu|la|khoc|ren)\b", plain)
    ):
        found.add(Danger.DUOI_NUOC)
    if not out and (
        (
            _CAR_IN_WATER.search(plain)
            and re.search(rf"\b{_WATER}\b|\bngam\b", plain)
            and _ABOARD.search(plain)
        )
        or (_THROWN.search(people) and _KNOCKED_DOWN.search(people))
    ):
        found.add(Danger.XE_DUOI_NUOC)
    if (
        not out
        and _CAME_DOWN.search(plain)
        and (_FROM_BELOW.search(people) or (_NO_ANSWER.search(plain) and re.search(rf"{WHO}\b", people)))
    ):
        found.add(Danger.BI_VUI)
    if _MAYBE_SOMEONE.search(plain):
        found.add(Danger.CON_NGUOI_KHONG_RO)
    if _FIRE.search(orig) and not _FIRE_LONG_AGO.search(plain):
        if not _FIRE_OVER.search(plain) and _CAUGHT.search(people):
            found.add(Danger.CHAY_CO_NGUOI)
        elif not _FIRE_OVER.search(plain):
            found.add(Danger.CHAY)
    return found


__all__ = ["Danger", "read_danger", "without_aspect", "without_place"]
