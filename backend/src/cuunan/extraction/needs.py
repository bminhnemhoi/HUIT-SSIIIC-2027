"""Ai đang cần giúp trong vài giờ: người bệnh cần thuốc hay y tế, người yếu cần được đưa đi, nhà bị nước cắt đường ra.

Ba dấu hiệu này không phải nguy hiểm tính mạng (luật ``R_TINH_MANG_*`` lo phần đó) nhưng cũng không phải P3
(eval/HUONG-DAN-GAN-NHAN.md): không có chúng thì tin "hết thuốc huyết áp, nhà ngập" có điểm U thấp vì nói rất ít và nằm cuối
hàng. ``triage/scoring.py`` đặt sàn P2 cho từng dấu hiệu; mô hình ngôn ngữ không có trường này.

Đọc theo từng câu, trên dạng gấp. Từ cần dấu ("thuốc" và "thuộc", "sốt" và "sót", "chở" và "cho") thì lọc trên bản gốc trước.
"""

from __future__ import annotations

import re
from collections.abc import Collection
from dataclasses import dataclass

from cuunan.domain.enums import Vulnerable
from cuunan.extraction.drugs import OTHER_NAMES, VITAL_NAMES
from cuunan.nlp.normalize import normalize_for_match


@dataclass(frozen=True)
class Needs:
    care: bool = False  # cần thuốc, cần y tế, đang ốm, hoặc nói tới chuyện không muốn sống
    moving: bool = False  # người khó tự đi cần được đưa đi, hoặc nhà tự nói chỗ đang ở không còn an toàn
    cut_off: bool = False  # có người ở đó và nước, sạt lở đã cắt đường ra


_ACCENTED_WORD = re.compile(r"(?<!\w)[0-9A-Za-z_]*[^\W\x00-\x7f]\w*")
_SENTENCE = re.compile(r"[.;!?…]+(?=\s|$)|\n+")
# Từ có dấu mà dạng gấp trùng với từ cần dò
_NOT_MEDICINE = re.compile(
    r"\bthuộc\b|\bhết\s+thuốc\s+chữa\b(?!\s+(?:bệnh|cho|trị|tim))|\bthuốc\s+(?:lá|lào|nổ|nhuộm|trừ|diệt|sâu|chuột|tẩy|khử|xịt\s+(?:muỗi|côn\s+trùng|ruồi|kiến|gián))\b"
    r"|\bthuoc\s+(?:la|no|nhuom|tru|diet|sau|chuot|tay|khu|xit\s+(?:muoi|con\s+trung|ruoi|kien|gian))\b(?!\s+(?:khuan|vuc))"
)
_NOT_FEVER = re.compile(
    r"\bsót\b|\bsọt\b|\bsốt\s+(?:ruột|đất|giá|vé|cà|me)\b|\b(?:nước|cơn)\s+sốt\s+(?:cà|giá|đất)\b"
)
_MEDICINE = (
    r"(thuoc(?! (xa|phuong|huyen|thi (xa|tran)|tinh|thon|to|khu|ap|dia|dien|thanh pho|quan|quyen|loai|ve|doi|nhom)\b)|insulin"
    rf"|khang sinh|(lo|binh|ong|chai) xit|oresol|bong bang|bang gac|dich truyen|dich loc|{VITAL_NAMES}|{OTHER_NAMES})"
)
_AMOUNT = r"(\d+|mot|hai|ba|bon|nam|vai|may|it|nua|duoc|du(?= (\d+|mot|hai|ba|bon|nam|may|vai|den|toi|mai|hom|trong)\b)|dung|chung)"
# "Em còn dư 2 hộp thuốc ho, nhà nào cần thì qua lấy": đang cho, không phải đang xin
_OFFER = re.compile(
    r"\b(du|con du)( \w+){0,2} (\d+|may|vai|it|hai|ba|nhieu)\b|\b(tang|cho chu khong ban|cho khong)\b"
)
_WHO_NEEDS = re.compile(r"\b(ai|nha nao|ba con( nao)?|nguoi nao)( \w+){0,2} (can|thieu|het)\b")
# Lời cảm ơn, báo xong việc mà không xin gì thêm
_THANKS = re.compile(
    r"\b(khong can (gui|cap|them)( them)?|cam on|doi on|yen tam|do lo|khoi (cu|lo|can|tim)|gach ten|bao tin vui|khong can( \w+)? (don|xe|ai|nua))\b"
)
# "Không cần thêm nước, bà đang ốm phải đi khám": lời cảm ơn nói về gạo nước, người ốm vẫn cần khám
_STILL_ILL = re.compile(
    r"\b(sot|om|benh|dau|tieu chay|non)( \w+){0,3} (\d+|may|hai|ba|bon|nam) (ngay|hom|bua)\b(?! truoc)(?!( \w+){0,4} (do|khoi|khoe|het)\b)|\b(chua|khong)( \w+){0,2} (di )?kham( duoc)?\b|\bphai (di )?kham\b|\bdang (sot|om|benh|dau)\b"
)
# "Hồi sáng tôi nhắn xin insulin cho má": lời xin đã qua
_ASKED_BEFORE = re.compile(r"\b(hoi|hom|luc)( \w+){1,4} (nhan|bao|dang|goi)( \w+){0,2} (xin|can|nho|hoi)\b")
_STILL_ASKS = re.compile(r"\b(xin(?! (loi|cam on))|can(?! nua)|nho|giup|thieu|lam sao|gap|voi)\b")
# "không cần thuốc", "chưa hết thuốc", "có thuốc rồi": không thiếu
_NOT_SHORT = re.compile(
    r"\b(khong|chua|khoi|chang)( co)?( ai)? (can|thieu|het|phai xin)\b|\bai (can|thieu)\b(?=( \w+){1,8} (thi|cu) )|\bcon du( \w+){1,2} thang\b|\b(co|du|con nhieu|con du) (thuoc|insulin)( men)? (roi|ca|het|dung)\b"
)
# Lời xin, lời nói còn ít. Lời báo hết, mất, hỏng, để quên do ``medicine.py`` đọc.
_SHORT_OF_MEDICINE = re.compile(
    rf"\b(can|thieu|xin|khong du|con it|con {_AMOUNT})( \w+){{0,4}} {_MEDICINE}\b"
    rf"|\b{_MEDICINE}( \w+){{0,6}} (con {_AMOUNT}|chi {_AMOUNT}|khong mua)\b"
)
# Thuốc thông thường nằm trong danh sách xin tiếp tế ("cần đèn sạc với thuốc cảm") mà không nói ai ốm thì là đồ dùng. "Hết",
# "thiếu" thuốc thì vẫn là cần thuốc: có người đang dùng.
_COMMON_MEDICINE = re.compile(
    r"\b(can|xin)( (?!(het|thieu)\b)\w+){0,10} thuoc (cam|nho mat|tieu chay|dau dau|dau bung|sat trung|ngoai da|bo|muoi|xuc mieng|ho|say xe)\b"
)
# Người xin nói rõ là không gấp: lời "xin", "cần" thuốc thành đồ dùng. Đang ốm hoặc đã hết thuốc thì vẫn là cần y tế
_NOT_URGENT = re.compile(r"\bkhong( can)? (gap|voi)\b")
_ASKING = re.compile(r"\b(xin|can)\b")
_MEDICINE_NAME = re.compile(
    r"\bthuoc( \w+)? (tieu chay|ha sot|sot|cam sot|non|dau bung|chong mat|chong non)\b"
)
_MEDICAL_STAFF = r"(nguoi )?(y te|bac si|y ta|dieu duong|y si)"
_WANTS_CARE = re.compile(
    # tiêm phòng sau khi bị thương, bị cắn: cần trong ngày
    r"\b(phai|can|chac)( \w+){0,2} khau( \w+){0,3} mui\b|\bvet( \w+)? ho (mieng|hoac)\b"
    r"|\b(can|cho hoi|hoi|tim|kiem|xin|nho|phai|muon|o dau|cho nao)( \w+){0,5} (tiem|chich)( \w+){0,3} (uon van|dai|ngua|phong)\b"
    r"|\bchua (tiem|chich) (uon van|ngua|dai)\b|\b(cho nao|o dau)( \w+){0,2} (tiem|chich)( \w+)? duoc\b"
    # vết thương nhẹ, trật khớp, đau răng cần người xem
    r"|\b(chua|can|khong)( \w+){0,2} thay bang\b|\b(ai|nguoi|nho)( \w+){0,4} (bang bo|bang lai|bang giup|kham (rang|giup|gium))\b|"
    rf"\b(can|nho|xin|cho|moi|goi|kiem|co)( \w+){{0,4}} {_MEDICAL_STAFF}\b( \w+){{0,4}} (kham|xem|coi|toi|den|ghe|giup|gium|ho|vo|vao|qua|gap|voi|duoc khong)\b"
    r"|\b(can|phai|nho|xin|muon|cho|dua|cho toi|bao gio|duong nao)( \w+){0,6} (di kham|tai kham|nhap vien|di vien|di benh vien|toi (benh )?vien"
    r"|len (benh )?vien|ra (benh )?vien|vo (benh )?vien|chay than|loc mau|thay bang|chich thuoc|tiem thuoc|truyen dich|hoa tri|xa tri)\b"
    r"|\b(chay than|loc mau|hoa tri|xa tri|tai kham|mo bat con|mo de|lich mo)( \w+){0,6} (mai|hom nay|toi nay|toi lich|den lich|lich|toi hen|den ngay)\b"
    r"|\b(mai|hom nay|toi nay|toi lich|den lich|toi hen|den ngay)( \w+){0,5} (chay than|loc mau|hoa tri|xa tri|tai kham|mo bat con|mo de)\b"
)
# Đang ốm. "Hết sốt", "hạ sốt", "không ai bị sốt", "dễ bị tiêu chảy sau lũ" thì không
_NOT_ILL = re.compile(
    r"\b(het|ha|do|giam|khoi|khong|chua|chang)( con)?( (ai|co ai|nguoi nao))?( bi)? (sot|tieu chay|non oi|chong mat|oi)\b"
    r"|\b(de phong|phong|phong chong|tranh|de bi|co the bi|nguy co|neu bi|khi bi|tranh bi)( \w+){0,3} (sot|tieu chay|benh|nhiem trung|dich)\b"
)
_ILL = re.compile(
    r"\b(bi|dang|con|van|nong|ho|phat|len con|chau|be|con em|ba|me|ma|ong|cu|noi|ngoai|em) sot\b(?! (lai|ten|so))"
    r"|\bsot (cao|nong|ret|li bi|xuat huyet|ca dem|suot|may|\d+|hai|ba|tu|hoai|mai|qua)\b"
    r"|\b(di ngoai|di cau|di long)( \w+)? \d+( \d+)? lan\b"
    r"|\b(tieu chay|ia chay|non oi|oi mua|kiet suc|met la|chong mat|nhiem trung|lo loet|phat ban|ngo doc nhe|vet thuong"
    r"|tro benh|benh tro|benh nang (len|them)|dau bung|dau rang|ho sot|ho ra)\b"
)
# Khủng hoảng sau lũ: người thật phải gọi lại. "Mệt muốn chết" là nói quá nên không nhận "muốn chết" một mình
_DESPAIR = re.compile(
    r"\bkhông\s+(?:còn\s+)?(?:muốn|thiết)\s+sống\b|\bsống\s+(?:chi|làm\s+(?:chi|gì))\b|\bchết\s+(?:cho\s+rồi|quách)\b|\btự\s+tử\b"
    r"|\bnghĩ\s+quẩn\b|\bkhong (?:con )?(?:muon|thiet) song\b|\bsong (?:chi|lam (?:chi|gi)) (?:nua|cho|them)\b|\bnghi quan\b"
)

# "Xin ghe đưa bà ra trường": phải đi bằng ghe thì đường đã ngập, dù tin không nói tới nước
_WATER = re.compile(
    r"\b(nuoc|ngap|lu|lut|xa lu)\b|\b(xin|can|nho|co|kiem|cho|goi)( \w+){0,3} (ghe|thuyen|ca ?no|xuong (may|ba la|cuu ho|cuu nan))\b"
)
_CUT_WAY = re.compile(r"\b(nuoc|ngap|lu|lut|sat|lo|dut|cat|water|flood)\b")
# Người khó tự đi mà bộ từ vựng nhóm dễ tổn thương không có; giữ ở đây để không đổi luật tính mạng
_HARD_TO_MOVE = re.compile(
    r"\b(di lai|di dung|di)( \w+)? (kho|kho khan|khong vung|cham lam|khong noi)\b|\b(cut|teo|dau|yeu)( \w+)? (chan|tay|goi)\b"
    r"|\bmoi (mo|ra vien|xuat vien|sinh|sanh)\b|\b(lan|lu lan|mat tri nho|tam than|bi mu|mat mu|mu loa)\b"
)
_FRAIL = frozenset(Vulnerable)
# Nhờ đưa đi. Dạng gấp của các động từ này trùng nhiều từ thường ("đứa", "đội", "đợi", "đơn", "cho"): câu gõ có dấu thì đọc
# đúng chữ trên bản gốc rồi đổi thành ``qqmove``; câu gõ không dấu thì động từ phải có người hay hướng đi theo sau.
_MOVE_ACCENTED = re.compile(
    r"\b(?:đưa|chở|đón|rước|dời|di\s+dời|sơ\s+tán|di\s+tản|chuyển|khiêng|cõng|bồng|bế|cáng|dìu|dắt)\b"
)
_MOVE_PLAIN = re.compile(
    r"\b(?<!may )(?<!hai )(?<!ba )(?<!\d )(dua|cho|don|ruoc|doi|di doi|so tan|di tan|khieng|cong|bong|cang)"
    r" (?=(ba|ong|me|ma|cha|bo|cu|noi|ngoai|vo|chong|chau|em|be|con|nguoi|co|chu|bac|di|ra|len|qua|gium|giup)\b(?! hoi\b))"
)
_MOVE = "qqmove"
_WANTED = r"(xin|nho|can|muon|mong|giup|gium|dum|ho|duoc khong|nen|ai|co (doi|ghe|xe|xuong|thuyen)|cho nha)"
_ASKS_TO_BE_MOVED = re.compile(
    rf"\b{_WANTED}\b( \w+){{0,14}} {_MOVE}\b|\b{_MOVE}\b( \w+){{0,14}} (giup|gium|dum|ho|voi|duoc khong|som|truoc khi|khi mo|cho kip|kip)\b"
)
_MOVED_ALREADY = re.compile(rf"\b(da|vua|moi)( duoc)? {_MOVE}\b")
_THINGS = re.compile(
    rf"\b{_MOVE}( (het|duoc|may|cai|tam))* (do dac|do|do dung|tai san|lua|gao|xe|may|tu lanh|tivi|ga|heo|vit|trau|hang)\b"
)
_ALONE = re.compile(r"\b(o|song|con)( \w+){0,2} (mot|1) minh\b|\bmay (bua|ngay|hom) (nay|ni|ray)\b")
# Tự nói chỗ đang ở không an toàn, hoặc xin chỗ an toàn
_NOT_SAFE_HERE = re.compile(
    r"\b(khong|chua|chang)( con)?( (duoc|thay|ai))? an toan\b|\bkhong on (roi|nua|lam)\b"
    r"|\b(can|tim|xin|kiem|dua)( \w+){0,5} (cho|noi)( \w+)? an toan\b|\b(cho|noi) nao an toan\b"
)
_SAFE_QUESTION = re.compile(r"\bco an toan khong\b")

# Có người ở đó: nhà, xóm, tụi em, mấy người. Tin đường sá không có các từ này
_PEOPLE_HERE = re.compile(
    r"\b((nha|gia dinh) (toi|em|tui|minh|co|con|chung|bac|chu|co|di|ong|ba|anh|chi|ngoai|noi)|quanh nha|trong nha|ca nha|o nha"
    r"|xom (toi|em|tui|minh)|(tui|bon|chung|dam) (em|toi|tui|minh|con)|(day |phong |khu )?tro\b|\d+ (nguoi|ho|nha|sinh vien|cong nhan|em|dua)"
    r"|(hai|ba|bon|nam|may) (nguoi|ho|anh em|chi em|me con|vo chong|ba chau|cha con|ong chau)|ca (xom|thon|ap|ban|lang)"
    r"|ban (em|toi|tui|minh)|ba con|ong|ngoai|noi|we|my|our)\b"
)
_WAY_OUT = r"(duong( (ra|vo|vao|di|xa|sa|xom|thon|lang|ban))*|loi (ra|di)|cau)"
_CUT_OFF = re.compile(
    r"\bnuoc( \w+){0,2} (bao|vay|bua|bao vay|bua vay)\b(?! (gio|lau|nhieu|la))|\bbi( nuoc)? (bao vay|vay)\b"
    r"|\b(quanh|xung quanh|chung quanh)( \w+){0,2} (toan|day|deu|la|menh mong)( \w+)? nuoc\b|\bbon (be|phia|ben)( \w+){0,2} nuoc\b"
    r"|\bnuoc( \w+){0,2} (quanh|bon) (nha|choi|be|phia|ben|xom)\b"
    rf"|\b{_WAY_OUT}( \w+){{0,6}} (dut|bi cat|chia cat|cat dut)\b|\b(dut|cat dut) {_WAY_OUT}\b"
    rf"|\b{_WAY_OUT}\b( \w+){{0,8}} (khong|chua)( ai)? (dam|the|ra|di|loi)\b"
    r"|\bkhong( ai)? dam (loi|xuong|ra|di|buoc)\b|\bkhong len khong xuong\b"
    r"|\b(ra|di ra|loi ra) khong (duoc|noi)\b|\b(khong|chua)( the)? (ra|di ra|loi ra|di dau)( \w+){0,2} duoc\b"
    r"|\bchua ra duoc\b|\b(chua|khong) (dua|qqmove)( \w+){0,2} duoc( \w+){0,2} (ra|di)\b|\bkhong (ai|co ai|xe nao|ghe nao)( \w+){0,2} (vo|vao|toi|den) duoc\b"
    r"|\b(water|flood)( \w+){0,3} (inside|in the house|ground floor|all around)\b"
)
# "đường ra chợ ngập, xe máy không qua được": báo đường, không phải người bị cắt đường
_ROAD_NOTICE = re.compile(
    r"\bxe( \w+){0,2} (khong|dung|chua)( \w+){0,2} (qua|di|chay|vo)\b|\bdi (vong|duong khac)\b"
)


def _care(s: str, orig: str, not_urgent: bool) -> bool:
    if _ILL.search(_NOT_ILL.sub(" ", _MEDICINE_NAME.sub(" ", s))) or _DESPAIR.search(orig):
        return True
    s = _COMMON_MEDICINE.sub(" ", _NOT_SHORT.sub(" ", s))
    if not_urgent:
        s = _ASKING.sub(" ", s)
    return bool(_SHORT_OF_MEDICINE.search(s) or _WANTS_CARE.search(s))


def _with_moves(raw: str) -> str:
    """Dạng gấp của câu, động từ đưa đi đổi thành ``qqmove``."""
    if len(_ACCENTED_WORD.findall(raw)) >= 2:
        return normalize_for_match(_MOVE_ACCENTED.sub(_MOVE, raw))
    return _MOVE_PLAIN.sub(f"{_MOVE} ", normalize_for_match(raw))


def read_needs(orig: str, vulnerable: Collection[Vulnerable]) -> Needs:
    """``orig``: bản NFC chữ thường của tin; ``vulnerable``: nhóm dễ tổn thương mà bộ quy tắc đã đọc ra."""
    whole = normalize_for_match(orig)
    water = bool(_WATER.search(whole))
    not_urgent = bool(_NOT_URGENT.search(whole))
    offering = bool(_OFFER.search(whole) and _WHO_NEEDS.search(whole))
    thanking = bool(_THANKS.search(whole)) and not _STILL_ASKS.search(
        _ASKED_BEFORE.sub(" ", _THANKS.sub(" ", whole))
    )
    frail = bool(_FRAIL & set(vulnerable)) or bool(_HARD_TO_MOVE.search(whole))
    care = moving = cut_off = False
    for raw in _SENTENCE.split(orig):
        if not raw.strip():
            continue
        medical = normalize_for_match(_NOT_FEVER.sub(" qqq ", _NOT_MEDICINE.sub(" qqq ", raw)))
        polite = (offering or thanking) and not _STILL_ILL.search(medical)
        care = care or (not polite and _care(medical, raw, not_urgent))
        s = _with_moves(raw)
        if water and not moving:
            asked = _MOVED_ALREADY.sub(" ", _THINGS.sub(" ", s))
            moving = (frail and bool(_ASKS_TO_BE_MOVED.search(asked))) or (
                bool(_NOT_SAFE_HERE.search(s)) and not _SAFE_QUESTION.search(s)
            )
        cut_off = cut_off or (bool(_CUT_OFF.search(s)) and not _ROAD_NOTICE.search(s))
    cut_off = cut_off and bool(_CUT_WAY.search(whole) and _PEOPLE_HERE.search(whole))
    # người yếu ở một mình giữa vùng nước, nhiều ngày không ai tới: phải có người ghé
    moving = moving or (water and frail and bool(_ALONE.search(whole)))
    return Needs(care=care, moving=moving, cut_off=cut_off)
