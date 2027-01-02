"""Bộ trích xuất bằng QUY TẮC: chạy không cần mạng, không cần mô hình, kết quả tất định.

Vai trò: (1) phương án dự phòng khi LLM lỗi/không có (chế độ OFFLINE tối thiểu); (2) đường cơ
sở để đo LLM có thật sự tốt hơn không (eval/); (3) lưới an toàn — dấu hiệu nguy hiểm tính mạng
mà quy tắc bắt được thì luôn được hợp nhất vào kết quả LLM (không để LLM "bỏ sót" trẻ sơ sinh).
Mọi mẫu chạy trên dạng đã gấp (không dấu, chữ thường, đã giải teencode), trừ vài mẫu cần dấu để khỏi nhầm
("tới cổ"/"tôi có", "đuối nước"/"dưới nước", "sập"/"sắp", "bị đè"/"bị để" cùng dạng gấp): các mẫu đó chạy trên bản
gốc NFC chữ thường (``_DIACRITIC_DEEP``, ``_DROWNING``, ``_PINNED``, ``_COLLAPSE``), còn từ gõ không dấu chỉ khớp
cụm không mơ hồ.
Có thêm một bộ từ tiếng Anh tối thiểu (trapped, injured, newborn...) cho tin của người nước ngoài hoặc người
gõ tiếng Anh; bộ từ này chỉ THÊM dấu hiệu nguy hiểm, không có từ "đã an toàn" tiếng Anh (không làm hạ mức).
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field
from functools import cache

from cuunan.domain.enums import Hazard, SenderKind, Vulnerable, WaterTrend
from cuunan.extraction.cannot_move import cannot_move
from cuunan.extraction.casual_typing import spell_out
from cuunan.extraction.chat_layout import typed_runs, usual_breaks, with_guessed_breaks
from cuunan.extraction.closed import (
    clauses_without_commas,
    closing_covers,
    closing_signals,
    open_part,
    someone_still_in_danger,
)
from cuunan.extraction.headcount import stated_total
from cuunan.extraction.in_danger import Danger, read_danger, without_aspect, without_place
from cuunan.extraction.landslide_signs import landslide_signs
from cuunan.extraction.life_threat import LifeThreat, life_threat, without_past_crisis
from cuunan.extraction.medical import Medical, read_medical, something_happened, without_denied_flood
from cuunan.extraction.medicine import Supply, read_supply
from cuunan.extraction.needs import read_needs
from cuunan.extraction.people import common_people
from cuunan.extraction.scenes import (
    FLOCK,
    NOT_SUBJECT,
    Scene,
    half_told,
    laid_up,
    read_scenes,
    without_warnings,
)
from cuunan.extraction.scenes import PERSON as _PERSON
from cuunan.extraction.scenes import PERSON_MODS as _PERSON_MODS
from cuunan.extraction.settled import (
    NOT_A_PLACE,
    doubtful,
    lying_outside,
    without_long_ago,
    without_prevention,
    without_settled,
)
from cuunan.extraction.situation import Shelter, general_notice, read_shelter, without_advice
from cuunan.extraction.transcript import read_turns, strip_call_annotations
from cuunan.extraction.unresponsive import BREATHLESS_FOR_FUN, unresponsive
from cuunan.extraction.word_order import usual_order
from cuunan.nlp.normalize import folding_each_text_once, normalize_for_match, strip_invisible

_NOT_SUBJECT = r"\b" + NOT_SUBJECT  # hỏi ranh giới từ trước: loại nhanh các vị trí giữa từ
# "(?<!tung )\bnhoi mau": hai phép kiểm này không ăn ký tự nào nên đổi chỗ được mà không đổi nghĩa
_LOOKBEHIND_THEN_WORD = re.compile(r"^((?:\(\?<[!=][^()]*\))+)\\b")


def _rx(*patterns: str) -> re.Pattern[str]:
    """Ghép các mẫu thành một. Đưa ``\\b`` lên đầu mỗi mẫu để ``re`` tự gộp: kiểm đầu từ MỘT lần cho mọi nhánh thay vì mỗi
    nhánh một lần ở từng ký tự. Mẫu cấp cứu có hơn 60 nhánh mà tin dài phải đọc xong trong 50 ms (AC-F06-03)."""
    word_first = (_LOOKBEHIND_THEN_WORD.sub(r"\\b\1", p) for p in patterns)
    return re.compile("|".join(f"(?:{p})" for p in word_first))


_PERSON_EN = (
    r"(person|people|persons|man|woman|men|women|child|children|kids?|boy|girl|baby|son|daughter|father|mother|dad"
    r"|mom|mum|husband|wife|brother|sister|grand\w*|uncle|aunt|neighbou?r|family|someone|somebody|he|she|they)"
)
# "chưa tìm thấy chỗ bán gạo" là tìm đồ, không phải tìm người
_NOT_FOUND_THING = (
    r"(?! (cho|noi|duong|gi|tiem|cua hang|quan|tram|xe|ghe|thuyen|do|gao|nuoc|thuoc|pin|sac|xang|dien|song|mang"
    r"|wifi)\b)"
)


# "trên cây xăng" không phải người bám trên cây; "cây cầu", "cây số" cần dấu ("cây cau", "trên cây sợ quá"): _LOOK_ALIKE
_TREE = r"cay\b(?! (xang|quat|atm)\b)"

# "cây đổ đè lên mái bếp": cây ở trên mái, không phải người
_FELL_ONTO = (
    r"(?<!de )(?<!do )(?<!nga )(?<!roi )(?<!rot )(?<!sap )(?<!dap )(?<!bay )"
    # chằng chống nhà: "phủ bạt lên mái", "chất bao cát lên mái", "lợp tôn lên mái"
    r"(?<!phu bat )(?<!che bat )(?<!tam bat )(?<!cang bat )(?<!keo bat )(?<!bao cat )(?<!bo cat )(?<!lop ton )(?<!tam ton )"
)
_FLOODED_AWAY = rf"{_NOT_SUBJECT}\b{_PERSON}{_PERSON_MODS}( (truot|te|nga|hut|sa)( chan)?)? (bi )?(nuoc|lu|nuoc lu|dong nuoc|dong lu) cuon\b(?! cuon)"
_PERSON_IN_FLOOD = re.compile(
    _FLOODED_AWAY + r"(?! (mat |troi )*(xe|ghe|do|nha|cua|heo|lon|ga|vit|trau|lua|dep|dien thoai)\b)"
)

HAZARD_PATTERNS: dict[Hazard, re.Pattern[str]] = {
    Hazard.NUOC_DANG: _rx(
        r"\bnuoc (len|dang|ngap|toi|tran|vao|vo|cao|sau|xiet|cuon|bao quanh|menh mong)",
        r"\bnuoc da (len|ngap|vo|vao|toi|tran)\b",
        r"\bnuoc( \w+){1,3} (len|dang|ngap|tran|vo|vao) ",  # "nước sông Ba lên", "nước sông Kỳ Lộ lên"
        r"\b(suoi|song)( \w+){0,2} (dang|tran|len)\b",
        r"\bngap\b",
        r"\blut\b",
        r"\blu (ve|len|qua|lon|ong|cuon)\b",
        r"\blu\b.*\bnuoc\b",
        r"\bxa lu\b",
        r"\b(vo|vao|ngap|len|toi|den|ngang) (toi |den |ngang |qua )?(nua nha|giuong|nguc|bung|dau goi|cua so)\b",
        rf"{_FELL_ONTO}\b(tren|len|leo len|treo len|ngoi tren|dung tren)( duoc)? (mai|noc)\b",  # leo lên mái là vì nước
        r"\b(bam|om|du)( (vao|lay|duoc|chat))* (cay|cot|(than|canh|ngon|goc) cay|(tru|coc) dien|coc (tre|go)|mai|noc)\b",
        rf"\b(o|ngoi|dung|leo|treo|tru|du)( \w+)? (tren|len) (ngon |canh |nhanh )?{_TREE}",
        # tiếng Anh
        r"\bflood(ed|ing|s)?\b",
        r"\b(water|flood)( \w+){0,2} (rising|coming up|getting higher)\b",
        r"\brising water\b",
        r"\bon( \w+)? roof(top)?\b",
    ),
    Hazard.MAC_KET: _rx(
        r"\bmac ket\b",
        r"\bket (lai|tren|trong|o|ben trong|duoi|ben duoi)\b",
        r"\bket nha\b(?! (tho|hang|nghi|tro|ga|may|xe|xuong|toi (o|ngay)))",
        r"\bbi ket\b",
        # trên MÁI/NÓC/CÂY là phơi ra ngoài nước; trên GÁC/LẦU là chỗ trú trong nhà — không tính kẹt
        rf"{_FELL_ONTO}\b(tren|len|leo len|treo len|ngoi tren|dung tren)( duoc)? (mai|noc)\b",
        rf"\b(tren|len) (ngon |canh |nhanh )?{_TREE}",
        r"\b(toi|den|ngap|qua|ngap toi|ngap den|len toi) (mai|noc)\b",
        r"\b(bam|om|du)( (vao|lay|duoc|chat))* (cay|cot|(than|canh|ngon|goc) cay|(tru|coc) dien|coc (tre|go))\b",
        r"\b(bam|om) (duoc |vao |lay |chat )?(tru (dien|cong|cau)|lan can|goc cay|bui tre|thanh cau|day phao)\b",
        r"\bket thang may\b",
        r"\bkhong (ra|thoat|chay)( (ra|khoi|ngoai|nha))* (duoc|kip)\b",
        r"\bkhong (the )?(ra ngoai|thoat ra|di ra) duoc\b",
        r"\bchua (thoat|chay) ra (ngoai )?(duoc|kip)\b",
        r"\bchay( \w+){0,4} khong kip\b",
        r"\bco lap\b",
        r"\bchia cat\b",
        r"\bkhong co (ghe|thuyen|xuong)\b",
        # nước tới ngực thì không lội ra được, như tới mái ("tới cổ", "quá đầu" cần dấu: xem _DIACRITIC_DEEP)
        r"\b(toi|den|ngang|ngap|qua) nguc\b",
        # NGƯỜI bị nước cuốn: ở trong dòng nước, như "bám cây". Phải có chủ ngữ là người: "ghe tui bị nước cuốn
        # mất" (S1-0046), "con bò", "xe của em", "đồ đạc nhà chị" không phải người kẹt; "nước cuồn cuộn" cũng gấp
        # thành "cuon". "Thằng bé nhà tôi bị nước cuốn": "nhà tôi" đứng sau chủ ngữ là định ngữ.
        _FLOODED_AWAY,
        # mất tích, chưa tìm thấy: phải nói về người ("con chó nhà tôi mất tích", "chưa tìm thấy chỗ bán gạo" thì không)
        rf"{_NOT_SUBJECT}\b{_PERSON}( \w+){{0,6}} mat tich\b",
        r"\bmat tich (\d+ |mot |hai |ba |bon |nam )?(nguoi|chau|be|em)\b",
        rf"{_NOT_SUBJECT}\b{_PERSON}( \w+){{0,6}} chua tim thay\b{_NOT_FOUND_THING}",
        rf"\bchua tim thay (duoc )?(xac )?{_PERSON}\b",
        r"\bkhong (boi|loi) (ra|vo|vao|qua)( \w+)? duoc\b",
        r"\bbi (vui|chon vui)\b",  # bị vùi; "bị đè" cần dấu ("bị để lại" cùng dạng gấp): xem _PINNED
        # tiếng Anh
        r"\b(trapped|stuck|stranded)\b(?! (ket xe|in traffic|giao thong))",
        r"\b(cannot|can not|cant|can toi) (get|go) out\b",
        r"\bon( \w+)? roof(top)?\b",
        r"\bswept away\b",
        rf"\b{_PERSON_EN}( \w+){{0,3}} missing\b",
        r"\bmissing (person|people|persons|child|children|kids?|boy|girl|baby)\b",
    ),
    Hazard.SAT_LO: _rx(
        # sạt lở chỉ chặn đường là cô lập, không phải tai nạn tại chỗ
        r"\bsat lo\b(?! (duong|chan duong|quoc lo|tuyen|ta luy))",
        r"\blo (dat|nui)\b",
        # "trụt", "đất lở" (Quảng Nam, Huế); "đất lở lấp đường" là cô lập, không phải tai nạn tại chỗ
        r"\b(dat|nui|doi|da|ta luy)( \w+){0,2} trut\b(?! (duong|chan|lap duong))",
        r"\btrut (dat|nui|doi)\b",
        r"\b(dat|nui) lo\b(?! (duong|chan|lap duong|lang))",
        r"\bsut lun\b",
        r"\bdat da (tran|do)\b",
        r"\bnut (nha|tuong|dat)\b",
        r"\b(nha|vach|tuong)( \w+){0,2} (bi )?nut\b",  # "tường nhà bị nứt"
        r"\bvui lap\b",
        r"\bbi (chon )?vui\b(?! dap)",
        r"\b(dat|da|doi|nui|ta luy)( \w+){0,3} (sat|lo|sut|do) (xuong|vao|lap|de)\b",
        r"\bvui (\w+ ){0,2}(nha|nguoi)\b",
        r"\bsup\b",
        # nhà sập/đổ cần dấu ("sắp hết", "đồ nhà", "bị dơ" cùng dạng gấp): xem _COLLAPSE
        r"\b(house|roof|wall)( \w+){0,2} (collapsed|fell)\b",
        r"\blandslide\b",
    ),
    Hazard.CAP_CUU_Y_TE: _rx(
        # lớp sơ cấp cứu, chốt cấp cứu dời chỗ: nói về cơ sở, không phải lời gọi
        r"\b(?<!so )(?<!chot )(?<!lop )cap cuu\b(?! so \d)",
        r"\bbi thuong\b",
        r"\b(chay|ra|mat) ((rat |qua )?nhieu )?mau\b(?! (len|le|ve|di (ba|moi|em|anh|chi|ca|nha|thoi))\b)",
        r"\bmau (chay|ra|phun|tuon)( \w+)? (nhieu|khong ngung|khong cam|hoai|lai lang|xoi xa)\b",
        r"\b(bang|ra) huyet\b",
        # Từ vựng cấp cứu phổ thông (các lý do gọi 115 hay gặp), không rút từ kịch bản nào
        r"\b(dau|tuc) nguc\b",
        r"\bbi (dien giat|giat dien)\b",
        r"\bdien giat( \w+)? (ngat|chet|nga|te|bat|nam|bong)\b",
        r"\bngo doc\b",
        r"\b(hap hoi|nguy kich|ha than nhiet)\b",
        r"\b(ngung|ngung han|khong con|khong thay) (tho|tim dap)\b",
        r"\bbat dong\b(?! san)",
        r"\bmeo mieng\b",
        r"\b(say|dong|doa say) thai\b",
        r"\b(con go|ri oi|ra nuoc oi)\b",
        r"\bsot( \w+){0,3} (40|41)\b",
        r"\blen con (hen|suyen|dau tim|dong kinh|co giat)\b",
        r"\bchan thuong\b",
        r"\bkho tho\b",
        r"\btho (kho (lam|qua|khan)|(rat|qua) kho)\b",
        r"\bnoi khong ra hoi\b",
        r"\btho (doc|rit|gap|khong noi|khong duoc|khong ra hoi|thoi thop|hon hen)\b",
        r"\bngop( tho)?\b",
        # rối loạn ý thức; "gọi không trả lời" thì không tính, đó thường là điện thoại không ai bắt máy
        r"\b(lo mo|me man|me sang(?! (nha|ben|truong|tram|cho|o|nay|som|gio|day|do|kia)\b)|hon me|li bi|am u)\b",
        r"\b(lay|goi) (hoai |mai )?khong (tinh|day)\b",
        r"\bnong ham hap\b",
        r"\b(ngat|bat tinh|(?<!thuoc chong )(?<!vien chong )(?<!uong chong )(?<!tri chong )(?<!ngua chong )(?!(?<=thuoc )co giat (?:cua|cho(?! (?:toi|den)\b)) )co giat|lim)\b",
        # cách nói thường ngày về thở, tim, não, sinh nở, ngộ độc (chỉ các cụm mà dạng gấp không mơ hồ)
        r"\bkhong tho( (duoc|noi|nua|ra)\b|$)",
        r"\btho het noi\b",
        r"\bthoi thop\b",
        r"\b(suy ho hap|xuat huyet|sui bot mep)\b",
        r"\b(ngung|ngung han) tim\b(?! (kiem|nguoi|thay))",
        r"(?<!tung )(?<!tung bi )(?<!su )(?<!chung )\bnhoi mau( co tim)?\b(?! ((tu |hoi )?nam|\d+ nam|may nam|truoc day)\b)",
        r"\b(dot quy|tai bien) (roi(?! (nam|liet))|(luc |hoi |tu )?(sang|trua|chieu|toi|dem|khuya|hom) (nay|qua)|hoi nay"
        r"|luc nay)\b",
        r"\b(tut (huyet ap|duong)|ha duong huyet|huyet ap tut)\b",
        r"\bnam im( \w+){0,3} (goi|lay|hoi|keu)( \w+){0,2} (khong|chang)\b",
        # "gửi đơn lên xã không thấy phản ứng" không phải người bất tỉnh
        r"\bkhong con phan ung\b",
        r"\b(lay|goi|keu|hoi|cham)( \w+){0,3} khong (thay |co )?phan ung\b",
        r"\btro da\b",
        r"\b(vo|be) nuoc oi\b",
        r"\b(uong|an) nham\b(?! (gi|chi|nhi)\b)",  # "ăn nhằm gì"
        r"\buong( \w+)? thuoc (tru sau|diet co|diet chuot|chuot)\b",
        r"\bdau( bung| dau)? (du doi|quan quai)\b",
        r"\blanh tim\b",
        # cần đi viện, hoặc không đi viện được vì nước
        r"\bcan( \w+){0,4} (di|toi|vao|vo|nhap|len|ra) (benh )?vien\b(?! (tham|nuoi|lay|thay|kham)\b)",
        # "tới ngày thay băng mà không lên viện được" thì cần y tá tới nhà, chưa phải cấp cứu
        r"(?<!thay bang ma )(?<!thay bang )(?<!tai kham ma )(?<!tai kham )(?<!cat chi ma )(?<!cat chi )\bkhong( \w+){0,4} (di|toi|vao|vo|len|ra) (benh )?vien( \w+)? (duoc|kip)\b",
        r"\bsot cao\b",
        r"\bchuyen da\b",
        r"\bdau (bung )?(de|sanh|sinh)\b",
        r"\bvo oi\b",
        r"\b(vua|moi|dang|nghi la|hinh nhu) (bi )?(dau tim|dot quy|tai bien|nhoi mau)\b",
        r"\bgay (chan|tay|xuong|co xuong|dui|cang|lung|suon|cot song)\b",
        r"\bbi (phong|bong) (nang|nuoc|lua|dien|hoi|dau)\b",
        r"\b(lo|bo|tre|qua) ((lich|buoi|ca|cu|lan|hen|ky|dot|ngay) )?(loc mau|chay than)\b",
        r"\b(chua|khong)( (di|duoc|the|den|toi|ra|kip|dua|cho|co|vien))+ (loc mau|chay than)\b",
        # bệnh nhân sống nhờ máy thở, máy xông mà mất điện
        r"\bmay (tho|tao oxy|oxy|xong|khi dung)\b( \w+){0,8} (cup|mat|het) (dien|pin)\b",
        r"\b(cup|mat|het) (dien|pin)\b( \w+){0,8} may (tho|tao oxy|oxy|xong|khi dung)\b",
        r"\b(may (tho|tao oxy|oxy|xong|khi dung)|tho (may|oxy|oxi|o xy))\b( \w+){0,8} dien (bi |da )?(cup|mat|cat|ngat)\b",
        r"\bdien (bi |da )?(cup|mat|cat|ngat)\b( \w+){0,8} (may (tho|tao oxy|oxy|xong|khi dung)|tho (may|oxy|oxi|o xy))\b",
        r"\btho (may|oxy|oxi|o xy|binh oxy)\b( \w+){0,8} (cup|mat|het) (dien|pin|binh)\b",
        r"\b(cup|mat|het) (dien|pin)\b( \w+){0,8} tho (may|oxy|oxi|o xy|binh oxy)\b",
        r"\bsap (sinh|sanh)\b",
        # đuối nước cần dấu ("dưới nước" cùng dạng gấp): xem _DROWNING; "ngạt nước" đã nằm trong "ngat"
        # tiếng Anh
        r"\b(injured|injury|bleeding|unconscious|fainted|drown(ing|ed|s)?|heart attack|seizure)\b",
        r"\b(not breathing|(cannot|can not|cant|can toi) breathe|broken (leg|arm|bone))\b",
        r"\b(in labou?r|water broke|waters broke)\b",
    ),
    Hazard.THIEU_NHU_YEU_PHAM: _rx(
        r"\bhet (do an|gao|nuoc uong|sua|luong thuc|thuc an|mi)\b",
        r"\b(thieu|can|xin) (\w+ ){0,3}(do an|nuoc uong|nuoc sach|mi tom|mi|gao|sua|luong thuc|nhu yeu pham|thuc pham|do kho|chan|mung|man|ao am|nen|den pin)\b",
        # thuốc men, đồ cho trẻ. Hết thuốc sống còn là cấp cứu (``medicine.py``); "cần ca nô tới ấp 3 thuộc xã..." không phải "thuốc"
        r"\b(thieu|can|xin|khong co|khong con|sap het|het)( \w+){0,4} thuoc\b"
        r"(?! (xa|phuong|huyen|thi|tinh|thon|to|khu|ap|dia|dien|thanh pho|quan|quyen|loai|ve|la\b))",
        r"\b(thieu|can|xin|het)( \w+){0,2} (bim|ta giay|bang ve sinh)\b",
        # "đói" — KHÔNG khớp "đội" (cùng dạng gấp "doi"): chỉ nhận khi có từ đi kèm rõ nghĩa
        r"\bdoi (va |voi )?(lanh|ret|khat|bung|lam|qua|meo|la)\b",
        r"\b(bi|dang|rat|chiu|vua) doi\b",
        r"\bnhu yeu pham\b",
        r"\bcuu tro\b",
        r"\bchua (an|co gi an)\b",
        r"\bkhong con gi (an|de an)\b",
    ),
}

VULNERABLE_PATTERNS: dict[Vulnerable, re.Pattern[str]] = {
    Vulnerable.TRE_SO_SINH: _rx(
        r"\bso sinh\b",
        r"\b(?<!bau )(?<!thai )(be|em be|chau|con|tre)( nho)? (\d+([.,]\d+)?|ruoi|mot|hai|ba) (thang|tuan|ngay)( tuoi)?\b",
        # có chữ đứng giữa: "bé nhà em 4 tháng", "cháu nhỏ nhất 8 tháng", "đứa út 3 tháng"; "con em đi làm 3 tháng" thì không
        r"\b(?<!bau )(?<!thai )(be|chau|dua|con)( (gai|trai|nho|ut|be|nhat|dau|nha|em|toi|tui|minh|chau|anh|chi|moi|duoc|la|cua)){1,5}"
        r" (\d+([.,]\d+)?|ruoi|mot|hai|ba|bon|nam|sau|bay|tam|chin|muoi) (thang|tuan)\b(?! (nay|roi|truoc|nua|moi ve|chua ve|gao|mi|do an|luong)\b)",
        r"\b(be|chau)( \w+)? (moi|duoc|moi duoc) (\d+|may|mot|hai|ba) ngay\b(?! (nay|roi|khong|chua))",
        r"\b((be|chau|con|tre)( \w+)? (con|dang) bu( me| sua| binh)?|bu me)\b",
        r"\b(moi|chua|vua|sap) day thang\b",
        r"\b(\d+([.,]\d+)?|mot|hai|ba) (thang|tuan|ngay) tuoi\b",
        r"\b(sinh|sanh) (duoc )?(\d+([.,]\d+)?|mot|hai|ba) (thang|tuan|ngay)\b",
        r"\b(moi|vua|da) (sinh|sanh|de)\b",
        r"\bdang o cu\b",
        r"\bthang ruoi\b",
        r"\b(newborn|new born|infant)\b",
        r"\b\d+ (day|week|month)s? old\b",
    ),
    Vulnerable.TRE_EM: _rx(
        r"\btre (em|nho|con)\b",
        r"\b(con|chau|em) nho\b",
        r"\b(be|em be|dua nho|may dua)\b",
        r"\b\d+ (chau|dua nho|be|tre)\b",
        r"\b(be|chau|con) \d{1,2} tuoi\b",
        r"\bhoc sinh\b",
        r"\b(baby|babies|child|children|kids?|toddlers?)\b",
    ),
    Vulnerable.NGUOI_GIA: _rx(
        r"\bnguoi (gia|lon tuoi|cao tuoi)\b",
        r"(?<!danh )\bgia (yeu|roi)\b",  # "tui già rồi leo không nổi"; "đánh giá rồi" thì không
        r"\b(ba|ong|cu) (gia|lon tuoi|cao tuoi)\b",
        r"\b(ba|ong) (noi|ngoai|cu|co)\b",
        r"\bcu (ong|ba)\b",
        r"\b(ong ba|bo me) (gia|lon tuoi|yeu)\b",
        # kể bằng chân yếu thay cho tuổi: "chân bà yếu lắm", "ông bà ở nhà một mình, chân yếu"
        r"\bchan (ong|ba|cu|me|ma|noi|ngoai|bo|cha|tia)( \w+)? yeu\b(?! tay\b)",
        r"\b(ong|ba|cu|me|ma|noi|ngoai|bo|cha|tia)( \w+){0,6} chan (cang |tay )?yeu\b(?! tay\b)",
        r"\b(elderly|grand(ma|pa|mother|father|parents?))\b",
        r"\bold (man|woman|lady|people)\b",
    ),
    Vulnerable.THAI_PHU: _rx(
        r"\bmang thai\b",
        r"\bco bau\b",
        r"\bthai phu\b",
        r"\bsan phu\b",
        r"\bbau \d+ thang\b",
        r"\bsap (sinh|sanh)\b",
        r"\bchuyen da\b",
        r"\bvo oi\b",
        r"\b(vua|moi|da) (sinh|sanh)\b",  # sản phụ sau sinh
        r"\b(ba bau|dang bau|co thai|bau bi|mang bau)\b",
        r"\b(tro da|(vo|be) nuoc oi)\b",
        r"\bpregnant\b",
    ),
    Vulnerable.KHUYET_TAT: _rx(
        r"\bkhuyet tat\b",
        r"\btat nguyen\b",
        r"\bxe lan\b",
        # "mù" — KHÔNG khớp "bà mụ" (cùng dạng gấp "mu")
        r"\bmu (mat|loa|(ca )?(hai|2) mat)\b",
        # "ba cháu không thấy đường" là khiếm thị; "trời tối em không thấy đường về" thì không
        r"\b(ong|ba|me|ma|cha|bo|cu|chong|vo|anh|chi|noi|ngoai)( (toi|em|tui|minh|chau|con|noi|ngoai))?"
        r" khong thay duong\b(?! (ve|di|ra|vo|vao|dau|mo|nao))",
        r"\bkhiem thi\b",
        r"\b(diec|cam diec)\b",
        r"\bthieu nang\b",
        r"\bbai nao\b",
        r"\b(wheelchair|disabled|disability|blind|deaf)\b",
    ),
    Vulnerable.BENH_NEN: _rx(
        r"\bbenh nen\b",
        r"\btieu duong\b",
        r"\b(cao )?huyet ap\b",
        r"\b(suy|chay) than\b",
        r"\bloc mau\b",
        r"\bhen suyen\b",
        r"\bung thu\b",
        r"\bdong kinh\b",
        r"\b(tai bien|dot quy)\b",
        r"\bthuoc (tim|huyet ap|tieu duong)\b",
    ),
    Vulnerable.NAM_LIET: _rx(
        r"\bnam liet\b",
        r"\bliet (giuong|nua nguoi|hai chan|chan)\b",
        r"\bbai liet\b",
        r"\bkhong (di lai|di|tu di|dung day) (duoc|noi)\b",
        r"\bnam (mot|1) cho\b",
        r"\bbi liet\b",
        r"\bliet\b(?! (ke|si))",
        r"\b(paraly[sz]ed|bedridden|bed ridden)\b",
        r"\b(cannot|can not|cant|can toi) walk\b",
    ),
}

_AGE = re.compile(r"\b(\d{1,3}) tuoi\b")
# Tuổi viết tắt "ông 85t", "bà ngoại 90t": chỉ nhận khi có danh xưng người lớn tuổi đứng trước
_AGE_SHORT = re.compile(r"\b(ong|ba|cu|me|bo|cha|noi|ngoai)( \w+){0,2} (\d{2,3})t\b")
_COUNT = re.compile(r"\b(\d{1,3}) (nguoi|nhan khau|mang|nguoi lon|ng|people|persons)\b")
_COUNT_WORDS = {"hai": 2, "ba": 3, "bon": 4, "nam": 5, "sau": 6, "bay": 7, "tam": 8, "chin": 9, "muoi": 10}
_COUNT_WORD = re.compile(r"\b(hai|ba|bon|nam|sau|bay|tam|chin|muoi) (nguoi|nhan khau|mang)\b")
_FAMILY = re.compile(r"\b(gia dinh|nha|ho) (co )?(\d{1,2}) (nguoi|nhan khau|thanh vien)\b")

WATER_TREND: list[tuple[WaterTrend, re.Pattern[str]]] = [
    (WaterTrend.DANG_RUT, _rx(r"\bnuoc (dang |da |bat dau )?(rut|xuong|giam)\b")),
    (WaterTrend.DUNG, _rx(r"\bnuoc (dung|khong len (nua|them))\b", r"\bkhong len (nua|them)\b")),
    (
        WaterTrend.DANG_LEN,
        _rx(
            r"\bnuoc (dang |van |tiep tuc |con )?(len|dang)( nhanh| tiep| them| qua| hoai| moi)?\b",
            r"\bnuoc( \w+){1,3} (len|dang) (nhanh|qua|hoai|tiep|them|lien)\b",
            r"\b(van|con) (dang )?len\b",
            r"\b(suoi|song)( \w+){0,2} (dang|len)( len)?( lan \d)?\b",
            r"\blen (nhanh|tiep|them|tung|qua nhanh|lan \d)\b",
            r"\bngap (them|sau them|toi|den)\b",
            r"\btoi (mai|noc|nguc|dau goi|bung|tran|giuong|nua nha)\b",
            r"\b(water|flood)( \w+){0,2} (rising|coming up|getting higher)\b",
            r"\b(rising water|rising (fast|quickly))\b",
        ),
    ),
]
_NOT_YET = re.compile(r"\bchua can (cuu|giup)\b")
_SAFE = _rx(
    r"\bda (duoc )?(cuu|so tan|dua (ra|di|ve)|ra ngoai|an toan|ve nha|lien lac duoc)\b",
    r"\b(dung|khong can|thoi) (share|chia se|dang|dang lai)\b",
    r"\bkhong can (cuu|ho tro) nua\b",
    r"\bcam on .* da (cuu|giup|dua)\b",
    r"\bxin go bai\b",
    r"\b(go|xoa) (bai|giup|gium)\b",
    r"\bda (o|len|qua|sang|vo|vao|toi|den) (nha van hoa|truong|uy ban|nha lau|nha hang xom|cho cao|cho kho|tram y te|noi an toan|diem so tan)\b",
    r"\bda (dua|chuyen|cong|cho|boi ghe dua)( \w+){0,6} (qua|sang|len|ra|toi|den|vo|vao) (nha|truong|cho|uy ban|tram|diem)\b",
    r"\b(on|an toan|khong sao) roi\b",
    # "làm ơn", "cảm ơn", "đội ơn" cùng dạng gấp với "ổn"
    r"\b(moi nguoi|ca nha|ai cung|nha toi|nha em)( \w+){0,3} (deu )?"
    r"(khoe|(?<!lam )(?<!cam )(?<!doi )(?<!mang )on(?! (ao|dinh))|an toan|khong sao(?! chep))\b",
    _NOT_YET.pattern,
    r"\bvot duoc (ca|het|du)( \w+){0,3} roi\b",
    r"\bda xuong (ghe|thuyen|xuong|ca no) (du|het)\b",
    r"\bda (duoc )?(cang|khieng|bong)( \w+){0,8} (benh vien|phong benh|tram y te|tram xa|truong|nha van hoa|uy ban)\b",
    r"\bda don (qua|sang) (nha|truong|uy ban|tram)\b",
    r"\b(xin )?rut (lai )?(loi|yeu cau|tin)\b",
    r"\bkhoi (can )?(cuu|toi|qua|den)( \w+)? nua\b",
    r"\bkhong can (ai|cuu|cuu ho)( \w+)? (toi|den|qua|dau)\b",
    r"\b(nhan|bao|goi|bam) nham\b(?! (so|nguoi|xa))",
    r"\bda lien lac duoc\b",
    r"\b(tim thay|vot duoc)( \w+){0,3} binh an\b",  # "đã tìm thấy, còn sống": xem _FOUND_ALIVE
)

# Cụm có chữ "an toàn", "ổn", "đã lên nhà lầu"... mà KHÔNG báo là người đã an toàn. Bỏ các cụm này trước khi dò ``_SAFE``:
# đọc nhầm một tin đang gặp nạn thành "đã an toàn" là mất luật tính mạng và rơi xuống P3.
_SAFE_WORD = r"(on|an toan|binh an|khoe)"
_NOT_SAFE = _rx(
    # phủ định: "không ổn rồi", "chưa an toàn", "không còn an toàn nữa", "không có ai khỏe để bơi"
    r"\b(khong|chua|chang|het)( (con|duoc|he|ai|co|thay|cho|noi|nao|dam|chac|biet|that|hoan toan|may))*"
    rf" {_SAFE_WORD}\b",
    # câu hỏi: "có an toàn không", "ổn không ạ", "đã được cứu chưa ạ"; "khỏe, không cần gì" thì không phải câu hỏi
    rf"\b{_SAFE_WORD}( het| ca)? khong\b(?! (can|co|sao|ai|gi|phai|bi|thieu|lo|he)\b)",
    r"\b(da|duoc)( (?!roi)\w+){1,7} (hay )?chua\b(?! (can|co|ai|bi|phai|thay|biet|ngap|an|ve|lien lac|vao|vo|toi)\b)",
    # lời mong, chỗ đang tìm, việc đang nhờ: "mong cả nhà an toàn", "cần chỗ an toàn", "đưa tới chỗ an toàn giúp em"
    rf"\b(mong|cau|chuc|hy vong|uoc)( \w+){{0,6}} {_SAFE_WORD}\b",
    r"(?<!da )(?<!duoc )\b(can|tim|xin|muon|kiem|dua|cho|giup)( \w+){0,5} (cho|noi|diem|vung|khu)( \w+)? an toan\b"
    r"(?! roi)",
    # chủ ngữ là nước, bùn đất: "nước đã lên nhà lầu", "lũ đã tới trường"
    r"\b(nuoc|lu|lut|bun|dat)( (lu|song|suoi|bien|dap|dang|gio|hien|nay|lon|cuon|cung|da))* da \w+( toi| den)?\b",
    # đồ đạc, vật nuôi được đưa đi
    r"\bda (dua|chuyen|khieng|don|keo|cho|cong)( \w+)? (do dac|do dung|do|tai san|xe|heo|lon|vit|trau|lua|tu lanh|tivi)\b",
)
# "đừng dâng nữa" cùng dạng gấp với "đừng đăng nữa", "gõ giúp" với "gỡ giúp": bỏ trên bản còn dấu
_NOT_SAFE_ACCENTED = re.compile(r"\b(?:đừng|thôi)\s+dâng\b|\bgõ\b|\bdạ\b|\bv[iy] da\b")
# Còn người chưa được giúp: "nhà em thì chưa", "vẫn chưa có ai tới", "còn 5 hộ chưa đi được"
_STILL_WAITING = _rx(
    r"\b(van|thi|con) chua\b(?= (co|thay|duoc|ai|doi|ghe|toi|den|cuu|dua|di|ra)\b|$)",
    r"\bcon (lai )?(\d+|mot|hai|ba|bon|may|nhieu|vai) (nguoi|ho|nha|gia dinh|chau|dua|em|be|ong|ba|cu|hoc sinh"
    r"|benh nhan)( \w+){0,3} (chua|khong|trong|o lai|ket|tren)\b",
)

_CONTACT_LOST = _rx(
    r"\b(mat|khong|chua|chua the) lien lac( duoc)?\b",
    r"\b(goi|dien)( ve)?( hoai| mai| nhieu lan| ca dem)? (khong|chua) (duoc|ai bat|bat may|nghe|lien lac)\b",
    # "gọi cho chị Hai ở xóm dưới hoài không được"; gọi thợ, gọi tổng đài không được thì không phải mất liên lạc với người thân
    r"\bgoi (cho |dien cho |dien |ve cho |ve )?(ba|me|ma|bo|cha|ong|anh|chi|em|chau|con|co|chu|bac|di|cau|vo|chong|noi|ngoai)\b"
    r"( (?!(tho|xe|ghe)\b)\w+){0,6} (khong|chua) (duoc\b(?! thi)|ai bat|bat may|nghe)",
    r"\bkhong (ai )?bat may\b",
    r"(?<!xe )\b(may|dien thoai) (da )?tat\b",
    r"\bthue bao\b",
    r"\bluc duoc luc khong\b",
    r"\bmat (song|tin tuc|tin)( voi| cua)? (nha|ba|me|ma|bo|cha|ong|anh|chi|em|chau|con|co|chu|bac|di|cau|vo|chong|noi|ngoai)\b",
    r"\b(nhan|nhan tin|goi|dien|hoi)( \w+){0,4} (khong|chua)( co)? ai (tra loi|nghe|bat|rep)\b",
)
# Người đi ra ngoài giữa vùng lũ rồi chưa về: cũng là mất liên lạc. "Chồng em đi làm chưa về" thì không, nên phải có nước lớn
_NOT_BACK = re.compile(
    rf"({_NOT_SUBJECT}\b{_PERSON}( \w+){{0,18}} (chua|khong)( thay)?|\bdi( \w+){{0,16}} (chua|khong) thay)"
    r" (ve|quay ve|quay lai|tro ve)\b(?! (viec|chuyen|que))"
)
_BIG_WATER = re.compile(
    r"\b(nuoc|lu|dong|song|suoi)( \w+){0,4} (xiet|lon|manh|du|cuon cuon)\b|\b(vung|cho|khu|xom|thon|duong) (do |no |nay )?(dang |bi )?ngap\b"
)
# Tin chia sẻ lại / lan truyền: người gửi không ở hiện trường, không phải người thân trực tiếp
_RESHARE = _rx(
    r"\bshare (manh|gap|giup|gium|di|cho|nhieu|lien)\b",
    r"\b(chia se|dang|share) lai\b",
    r"\b(xem|coi) (video|clip|anh|hinh)\b",
    r"\b(video|clip|anh|hinh) nay\b",
    r"\bai biet o dau\b",
    r"\bsuu tam\b",
    # chép từ nơi khác: "bài ni em thấy bên nhóm khác", "chép lại, không biết ai đăng đầu"
    r"\b(bai|tin)( \w+){0,4} (thay|doc|lay|copy|chep|luom)( duoc)? (ben|tren|trong|tu|o) (nhom|trang|group|mang|face|fb|zalo)\b",
    r"\b(chep|copy) (lai|tu)\b",
    r"\bkhong biet ai (dang|viet)\b",
)
_BOAT_WORD = r"(?:ghe|xuồng|thuyền|đò|ca\s*nô|thúng)"
# Phủ định và giả định: "không ai bị thương", "lỡ đêm nay chuyển dạ" — không phải nguy hiểm hiện tại
_SYMPTOM = (
    r"(thuong|chan thuong|chay mau|kho tho|tho (gap|doc|rit)|ngat|bat tinh|sot|mac ket|ket|duoi nuoc|chet duoi|ngop( tho)?|me man|lo mo"
    r"|(dau|tuc) nguc|dien giat|ngo doc|nguy kich|xiu|dot quy|tai bien|nhoi mau|co giat)"
)
_NEGATED = re.compile(
    # "không ai đau ngực khó thở gì hết": kể liền không có "hay", chỉ nhận khi có "gì", "hết" khép lại
    rf"\b(khong|chua|chang)( co)? ai( bi)?( {_SYMPTOM})+ (gi|het|ca)\b"
    r"|\b(khong|chua|chang)( co)?( ai| nguoi nao| nguoi| ghi nhan( ai| nguoi( nao)?)?)?( bi| thay| con| can| phai)* "
    rf"{_SYMPTOM}( (hay|hoac|va)( bi)? {_SYMPTOM})*\b"
    # "không ai cần cấp cứu"; còn "chưa thấy cấp cứu tới", "không cấp cứu kịp" là đang cần
    r"|\b(khong|chua|chang)( co)?( ai| nguoi nao)?( (can|phai|den muc))+( (di|goi|dua di))? cap cuu\b"
)
_HEDGED = re.compile(r"\b(lo|neu|phong khi|so|nhu)( \w+){0,3} (chuyen da|sanh|sinh|vo oi)\b")
# F06, ca lỗi đã biết ngày 17/12 (eval/cases/loi-da-biet.yaml). Ba dạng câu nói tới mái nhà mà không ai đang ở đó:
# - phủ định có từ chỉ mức: "chưa phải lên mái", "không cần lên mái", "nước chưa tới mái". Không nhận "không lên mái
#   được", "không leo lên mái": đó là người kẹt trong nhà, nguy hiểm hơn;
# - giả định: "nếu đêm nay nước lên tới mái thì...". Vế giả định dừng ở "thì", "sẽ" hay ở từ cầu cứu, nên "nếu không
#   ai cứu thì cả nhà trên mái chết mất" vẫn giữ vế sau;
# - chuyện đã qua: "hồi năm ngoái nước lên tới mái". Dạng gấp không còn dấu câu, nên vế quá khứ dừng sau tám từ hoặc ở
#   từ chỉ hiện tại ("nay", "bây giờ", "đang", "vẫn", "lại"...): "năm ngoái lụt rồi nay lại ngập tới mái" vẫn là P1.
_NOT_YET_ROOF = re.compile(
    r"\b(khong|chua|chang)(( (can|phai|den muc|toi muc|den noi|toi noi))+ (len|tren|toi|den)"
    r"| (toi|den|ngap toi|ngap den|len toi|len den)) (mai|noc)\b"
)
_HYPOTHETICAL = re.compile(
    r"\b(neu|gia su|phong khi|trong truong hop)(?: (?!(thi|se|cuu|giup|dang)\b)\w+){1,8}"
)
_PAST = re.compile(
    rf"(?<!hon )(?<!nhu )(?<!bang )(?<!giong )(?<!qua )\b(nam (ngoai|truoc){NOT_A_PLACE}|nam roi|nam (19|20)\d\d|hoi (do|truoc{NOT_A_PLACE})"
    rf"|(?<!chi )(?<!co )(?<!ba )(?<!em )(?<!be )lan truoc{NOT_A_PLACE}|(dot|tran lu) truoc{NOT_A_PLACE})"
    r"(?: (?!(nay|bay gio|hien|gio|dang|van|con|lai|cuu|giup)\b)\w+){0,8}"
)


def _not_happening_now(t: str) -> str:
    """Xóa các vế không nói về nguy hiểm đang xảy ra (phủ định mức, giả định, chuyện đã qua) trước khi dò nguy hiểm."""
    return _PAST.sub(" ", _HYPOTHETICAL.sub(" ", _NOT_YET_ROOF.sub(" ", t)))


_RELATIVE = _rx(
    r"\b(nha|gia dinh|ba con|ho hang) (cua )?(ba|me|ong|bo|cha|chi|anh|em|co|di|chu|bac|cau|mo|thim|ba noi|ba ngoai|ong noi|ong ngoai|ban) (toi|em|minh|tui|chau|con)\b",
    r"\b(ba|me|bo|cha|ong|ba noi|ba ngoai|ong noi|ong ngoai) (toi|em|minh|tui) (dang )?(o|bi|mac|ket)\b",
    r"\b(toi|em|minh|tui|con|chau) (dang )?o (sai gon|ha noi|tp hcm|hcm|sg|xa|nuoc ngoai|binh duong|dong nai|da nang)\b",
    r"\bkhong lien lac duoc\b",
    r"\bmat lien lac\b",
    r"\bnguoi nha (toi|em|minh)\b",
    r"\bnho (moi nguoi|cac anh|anh em) (cuu|giup) (gia dinh|nha|ba|me|ong)\b",
    r"\bbao ho\b",
)
_VICTIM = _rx(
    r"\b(nha|gia dinh) (toi|em|minh|tui|chung toi|chung em) (dang|bi|da|co)\b",
    r"\b(chung toi|chung em|tui|toi|em|minh) (dang|bi) (ket|mac ket|ngap|o tren|tren)\b",
    r"\b(het|sap het|con) pin\b",
    r"\bpin (yeu|con \d+)\b",
    r"\bcuu (toi|em|tui|chung toi|chung em|minh|nha toi|nha em) (voi|vs|di)?\b",
    r"\b(dang|con) (o|ngoi|dung) tren (mai|noc|gac)\b",
)

# Mẫu cần DẤU (chạy trên bản gốc NFC chữ thường): dạng gấp của chúng trùng với cụm thông dụng khác.
# "nước lên tới cổ" / "ngập quá đầu": người không lội ra được. Dạng gấp "toi co" cũng là "tôi có", "den dau" là
# "đến đâu", nên chỉ nhận khi có dấu và có "nước"/"ngập" đứng trước ("chạy đến đầu thôn" không phải nước sâu).
# Từ ghép không phải độ sâu tới cổ/quá đầu: "cổ chân", "cổ tay", "đầu gối", "đầu ngõ", "đầu thôn", "đầu năm"...
_NECK_MARKED = r"cổ(?!\s+(?:chân|tay))|cằm|miệng(?!\s+(?:cống|giếng|hố|hầm|bể|mương|hang|cầu))"
_NECK = rf"(?:{_NECK_MARKED}|vai)"
_HEAD = (
    r"đầu(?!\s+(?:gối|ngõ|hẻm|kiệt|làng|xóm|thôn|ấp|bản|phố|đường|cầu|dốc|hồi|tiên|năm|tháng|tuần|buổi|mùa|nguồn"
    r"|sông|suối|kênh|mương|cống|đập|đê|bờ|hàng|ruộng|vườn|bãi|khu|tổ|xã|lối|ngách|cổng|bên|kia|này|đó))"
)
_DIACRITIC_DEEP = re.compile(
    r"\b(?:nước|ngập)(?:\s+(?:đã|đang|lên|dâng|ngập|vô|vào|rồi|cao|sâu))*\s+(?:tới|đến|ngang|quá|qua|lên)\s+"
    rf"(?:{_NECK}|{_HEAD})\b|\bngập\s+(?:{_NECK}|{_HEAD})\b"
    # "cổ", "đầu" có dấu thì hết mơ hồ, nên các từ đứng trước gõ thiếu dấu vẫn nhận ("nuoc dang tới cổ"). "vai" thì không:
    # "ngap toi vai nha" là "tới vài nhà"
    r"|\b(?:nước|nuoc|nc|ngập|ngap)(?:\s+(?:đã|da|đang|dang|lên|len|dâng|ngập|ngap|vô|vo|vào|vao|rồi|roi|cao|sâu|sau))*"
    r"\s+(?:tới|toi|đến|den|ngang|quá|qua|lên|len)\s+"
    rf"(?:{_NECK_MARKED}|{_HEAD})\b|\bngap\s+(?:{_NECK_MARKED}|{_HEAD})\b"
)
# Cũng các độ sâu đó khi gõ KHÔNG dấu. "co" còn là "có", "dau" còn là "đâu", "cam" còn là "cám (ơn)", nên giữa "nuoc" và
# "toi" chỉ được có từ chỉ nước lên ("nuoc uong toi co roi" thì không), và sau đó phải hết vế hoặc là "roi", "luon"...
# "nuoc toi dau roi" thường là câu hỏi: chỉ tính khi tin kêu cứu hay kể có người ở đó.
_UP_TO = r"(?:nước|nuoc|nc|ngập|ngap)(?:\s+(?:da|dang|len|ngap|vo|vao|roi|cao|sau|gan|sap))*\s+(?:tới|toi|đến|den|ngang|quá|qua)"
_ENDS = r"(?=\s*(?:[,.;:!?…\n]|$)|\s+(?:roi|r|rui|rùi|rồi|luon|lun|luôn|het|cuu|ma)\b|\s+(?:xa|xã|thon|thôn|phuong|phường|ap|ấp|xom|xóm|huyen|huyện)\s+\w)"
_NECK_PLAIN = re.compile(
    rf"\b{_UP_TO}\s+(?:co|cam|vai|mieng){_ENDS}"
    rf"|\b(?:nuoc|nc|ngap)(?:\s+(?:da|dang|len|ngap|vo|vao|roi|cao|sau))*\s+(?:qua\s+dau{_ENDS}|(?:toi|den|ngang|qua)\s+dau\s+nguoi\b)"
)
_TO_THE_HEAD_PLAIN = re.compile(rf"\b{_UP_TO}\s+dau{_ENDS}")
_PEOPLE_THERE = re.compile(
    r"\b(cuu|\d+ (nguoi|me con|cha con|ba chau|dua|chau)|(hai|ba|may) (me con|cha con|ba chau)|em be|me em|chau be)\b"
)
# Đuối nước: dạng gấp "duoi nuoc" cũng là "dưới nước" (lúa ngâm dưới nước), "chet duoi" cũng là "chết dưới (đáy)".
# Có dấu thì đọc "đuối nước", "chết đuối", "sặc nước"; gõ không dấu thì chỉ nhận cụm không mơ hồ ("bi duoi nuoc").
_DROWNING = re.compile(
    r"\b(?:đuối\s+nước|chết\s+đuối|sặc\s+nước)\b|\b(?:bi|suyt) duoi nuoc\b|\bsac nuoc\b"
    r"|\bchet duoi\b(?! (?:day|gam|dat|bun|cau|chan|goc|tang|mai|lop|nuoc|song|ao|ho)\b)"
)
_DROWN_WORDS = r"(?:đuối\s+nước|chết\s+đuối|sặc\s+nước|duoi\s+nuoc|chet\s+duoi|sac\s+nuoc)"
# Người bị đè (dưới nhà sập, cây đổ): kẹt và có vật sập đổ. Dạng gấp "bi de" cũng là "bị để (lại)": có dấu thì đọc
# "bị đè", gõ không dấu thì loại "bi de lai/o/vao". "cây đổ đè lên ông tôi" cần người sau "đè lên" ("đỡ đẻ" cùng dạng gấp).
_PINNED = re.compile(r"\bbị\s+đè\b|\bbi de\b(?! (?:lai|nghi|xuat|cap|bai|y|o|dang|vao|ra|doa)\b)")
_FELL_ON_PERSON = re.compile(rf"\b(do|sap|nga) de (len|trung|vao|ngang) (\w+ )?{_PERSON}\b")
# "còn kẹt dưới đống đổ nát": bị vùi, không cần nói thêm vì sao nhà sập
_UNDER_RUBBLE = re.compile(
    r"\b(ket|vui|chon)( \w+){0,2} (duoi|trong)( \w+)? (do nat|dong gach|gach da|khoi be tong|xa nha)\b"
)
# Người rơi xuống nước: nguy cơ đuối nước. Dạng gấp "roi" cũng là "rồi" ("rồi xuống sông tắm"), nên đọc động từ trên bản
# có dấu, hoặc từ gõ không dấu không mơ hồ; vế phải có người làm chủ ngữ ("xe máy rớt xuống mương" thì không).
_INTO_WATER = r"(?:sông|suối|nước|dòng|hố|mương|kênh|ao|hồ|lũ|vực|cống)"
_FELL_IN = re.compile(rf"\b(?:té|rơi|ngã|trượt|rớt|lọt)\s+(?:\w+\s+)?xuống\s+{_INTO_WATER}\b")
_FELL_IN_PLAIN = re.compile(
    r"\b(te|nga|truot|rot|lot)( \w+)? xuong (song|suoi|nuoc|dong|ho|muong|kenh|ao|lu|vuc|cong)\b"
)
_HAS_PERSON = re.compile(rf"{_NOT_SUBJECT}\b{_PERSON}\b")
# Người bị cuốn trôi mà không nói "nước"/"lũ" ("ông tôi bị cuốn trôi theo dòng lũ", "lũ cuốn trôi ông tôi"): người đó
# đang ở trong dòng nước, như "bị nước cuốn"
_WASHED_AWAY = re.compile(
    r"\btrôi mất (?:luôn )?(?:ông|bà|bố|mẹ|má|cha|ba|tía|vợ|chồng|anh|chị|em|con|cháu|bé|(?:\d+|một|hai|ba|bốn|mấy) (?:người|đứa|em|cháu))\b(?! (?:bò|chó|mèo|heo|lợn|gà|vịt|trâu|dê|xe|ghe|xuồng)\b)"
)
_SWEPT_PERSON = _rx(
    rf"{_NOT_SUBJECT}\b{_PERSON}{_PERSON_MODS} (bi |da bi |vua bi )?cuon (troi|di|mat)\b",
    rf"{_NOT_SUBJECT}\b{_PERSON}{_PERSON_MODS} bi cuon roi\b(?! (theo|vao|hut|phim|truyen|game))",
    # "có người bị cuốn rồi", "xe chở 20 người bị cuốn": đếm được người thì không phải mê phim, mê trò chơi
    r"\b(co|\d+|hai|ba|bon|may)( \w+)? (nguoi|em be|dua nho|hoc sinh|hanh khach) (vua |moi |da )?bi cuon\b(?! (hut|vao|theo|cuon))",
    rf"\b(nuoc|lu|dong nuoc|dong lu|vo dap|vo de)( \w+)? cuon (troi |di |mat ){{0,2}}(?!\w+ con (bo|cho|meo|heo|lon|ga|vit|trau|de|ca)\b)((\d+|hai|ba|bon|may) (nguoi|em|chau|hoc sinh)|{_PERSON})\b"
    # "xe bị nước cuốn, người đã lên bờ": người đứng sau là vế khác và đã an toàn
    r"(?! (da |deu |thi )*(len|vao|vo) bo\b| (da |deu |van |thi )*(an toan|khong sao|on|thoat)\b)",
)
# Người bị trôi, bị cuốn, mất tích nói theo cách khác
_SOMEONE = (
    rf"({_NOT_SUBJECT}\b{_PERSON}{_PERSON_MODS}|\b(\d+|hai|ba|bon|nam|nhieu|may|mot) (nguoi|dua|chau|em|ba con)"
    r"|\b(dua nho|con nho|dua be|ba chau|me con|cha con|ong chau|vo chong|ca nha|hanh khach))"
)
# "mẹ em bị trôi hai con heo", "chị bị trôi mất tin nhắn": thứ bị trôi là đồ vật, vật nuôi đứng ngay sau
_LOST_THING = (
    r"(?!( (mat|het|sach|luon))*( (\d+|may|hai|ba|bon|cai|chiec))* (con (bo|cho|meo|heo|lon|ga|vit|trau|de|ca)|do dac|do dung"
    r"|tin nhan|bai|binh luan|dep|heo|trau|vit)\b)(?!( (mat|het|sach|luon|cai|chiec|\d+|may|hai|ba|bon))+ (do|xe|ghe|xuong|thuyen"
    r"|lua|ga|bo|nha|chuong|dien thoai|vi)\b)"
)
# Không có chữ "nước" thì "bị cuốn" còn là mê phim, mê trò chơi: phải có chữ chỉ dòng nước hay lời kêu cứu trong vế
_FLOWING = re.compile(
    r"\b(nuoc|lu|lut|ngap|song|suoi|ngam|muong|kenh|ho ga|(mieng|xuong) cong|(cau|qua) tran|(qua|duoi) cau|cuu|ghe)\b"
)
_NOT_TO_BE_FOUND = (
    r" (dau\b(?! (bung|dau|nguc|lung|don|nua|gi))|ve\b(?! (viec|chuyen|vu|van de|cai|gi|dien|gao|tien)\b))"
)
_DRIFTED = _rx(
    rf"{_SOMEONE}( (vua|moi|da))* bi ((nuoc|lu) (troi|cuon)|troi)\b(?! cuon){_LOST_THING}",
    rf"{_SOMEONE}( (vua|moi|da))* bi (nuoc|lu|dong nuoc) (keo|hut|day|danh)( \w+)? (di|troi|ra|xuong|mat|vao)\b",
    rf"(?<!do ){_SOMEONE} troi (xuong|theo|ra|qua|giua) (song|suoi|dong|nuoc|bien|cong|kenh|lu)\b",
    rf"{_SOMEONE}( \w+){{0,3}} mat tich\b",
    # xe đang chở người bị lũ cuốn
    r"\b(xe|tau|do) (khach|buyt|do|o to|tai|dua ruoc|cap cuu)( \w+){0,4} (cuon|troi)\b(?! (mua|toi|nang|sang|bao|gio|lanh|chay))",
    # người đi giữa vùng lũ rồi không thấy đâu
    # "không thấy con tôi đâu"; "không thấy chị đâu" chỉ tính khi tin nói tới nước (_CARRIED_OFF)
    rf"\b(khong|chua) (thay|tim thay|tim duoc|tim ra) {_PERSON}( (toi|em|tui|minh|noi|ngoai|nho|gai|trai|be))+{_NOT_TO_BE_FOUND}",
    # "tìm không ra người sửa điện" là tìm thợ
    rf"\btim (khong|hoai khong|mai khong) (ra|thay|duoc) (?!nguoi\b(?! (nha|than))){_PERSON}\b",
)
# Mẫu nào của ``_DRIFTED`` và ``_CARRIED_OFF`` cũng cần một trong các từ này: tin không có thì khỏi dò hai bộ mẫu nặng đó
_DRIFT_WORD = re.compile(r"\b(troi|cuon|keo|hut|day|danh|mat tich|dau|ve|tim)\b")
_NOT_LOST_THING = re.compile(_LOST_THING)
_CARRIED_OFF = _rx(
    rf"{_SOMEONE}( (vua|moi|da))* bi cuon\b(?! cuon){_LOST_THING}",
    rf"\b(khong|chua) (thay|tim thay|tim duoc|tim ra) {_PERSON}( (?!(noi|tra|tra loi)\b)\w+)?{_NOT_TO_BE_FOUND}",
    # "cháu không thấy đâu", "thằng nhỏ đâu không thấy", "mấy đứa nhỏ, giờ không thấy đứa nào"
    rf"{_SOMEONE}( (gio|nay|luc nay))* (khong|chua) thay dau\b(?! (la|co|vao|duong|nua dau))",
    rf"{_SOMEONE}( (gio|nay))* dau (roi )?(khong|chua) thay\b(?! (ve viec|duong))",
    r"\b(khong|chua) thay (dua|nguoi|chau|em) nao\b(?! (toi|den|vao|ra|tra|noi|giup|cuu|can|bi|xuong|o|di|qua|lam|goi))",
)
# "bò" cùng dạng gấp với "bố": gõ có dấu thì bỏ hẳn, gõ không dấu chỉ bỏ "trau bo"
_CATTLE, _CATTLE_PLAIN = re.compile(r"\b(con |trau )?bo\b"), re.compile(r"\btrau bo\b")
_NO_ONE_MISSING = re.compile(r"\b(khong|chua)( co)? (ai|nguoi nao)( bi)? (mat tich|troi|cuon)\b")
_WENT_OUT = re.compile(
    rf"{_NOT_SUBJECT}\b{_PERSON}{_PERSON_MODS}( \w+){{0,2}} ((cheo|boi|loi|chay|di) (ghe|thuyen|qua (cau|suoi|song|tran|ngam)"
    r"|ra (song|suoi|dong nuoc))|(cheo|boi) xuong)( \w+){0,8} (chua|khong) (thay )?(ve|quay lai|tro lai|toi)\b"
)
# "thằng Tí", "bé Na": một tiếng tên riêng đứng giữa danh xưng và "bị cuốn". "bè cá", "cầu gỗ" không phải người nên cần dấu.
_NOT_A_NAME = r"(?!(?:nhà|xe|gà|vịt|heo|bò|chó|trâu|đồ|lúa|máy|con|cá|nha|heo|cho|trau|lua|may)\b)"
# "Cô", "chú", "dì", "cậu", "bác", "cụ" không cần tên, và cũng cần dấu ("có", "chủ", "đi", "cầu", "bắc", "củ").
_SWEPT_NAMED = re.compile(
    rf"\b(?:(?:thằng|bé|ông|bà|anh|chị)\s+|(?:chú|bác|cô|cậu|dì|cụ|mợ|thím|dượng|ngoại|nội|mệ)\s+(?!bị\b)){_NOT_A_NAME}\w+\s+"
    r"(?:đã\s+|vừa\s+)?bị\s+(?:(?:nước\s+|lũ\s+)?(?:cuốn|trôi)|(?:nước|lũ)\s+(?:kéo|hút))\b"
    r"|\b(?:chú|bác|cô|cậu|dì|cụ|mợ|thím|dượng|ngoại|nội|mệ)\s+(?:đã\s+|vừa\s+)?bị\s+(?:(?:nước\s+|lũ\s+)?(?:cuốn|trôi)|(?:nước|lũ)\s+(?:kéo|hút))\b"
    rf"|\b(?:thang|ong|anh|chi) {_NOT_A_NAME}\w+ (?:da |vua )?bi (?:nuoc |lu )?(?:cuon|troi)\b"
)
# "Con em trôi mất rồi", "mẹ trôi rồi, chưa tìm thấy": người, không cần chữ "bị". Người phải đứng đầu vế: "xe con em trôi mất
# rồi", "thuốc của mẹ trôi mất rồi" là đồ đạc.
_KIN_ADRIFT = re.compile(
    r"(?:^|[.,;:!?…\n]\s*|\b(?:cứu|thấy|ơi|và|giờ|nãy|qua|nay|có)\s+)(?:(?:ông|bà|ba|bố|mẹ|má|mạ|cha|tía|vợ|chồng|con|cháu|bé|em|chú|bác|cô|cậu|dì|nội|ngoại|thằng (?:bé|nhỏ|cu)|(?:\d+|hai|ba|mấy) (?:người|đứa|cháu|mẹ con|bà cháu))"
    r"(?:\s+(?:nội|ngoại|gái|trai|út|hai|ba|tư|nhỏ|tôi|em|tui|mình|cháu|con|nhà)){0,3})\s+(?:(?:đang|đã|vừa|mới|bị|lại)\s+)*trôi\s+(?:mất|rồi|đi|luôn|xa|tuốt|theo|xuống|ra)\b"
    r"|(?:^|[.,;:!?\n]\s*)(?:con|me|bo|chong|vo) (?:em|toi|tui|minh|gai em|trai em) (?:bi |da |dang )?troi (?:mat|di|luon|theo) (?:roi|nuoc|song|lu)\b"
)
_SANK = re.compile(rf"\b{_BOAT_WORD}(?:\s+\w+){{0,4}}\s+chìm\b|\bchìm\s+{_BOAT_WORD}\b")
_SANK_PLAIN = re.compile(r"\b(ghe|xuong|thuyen|ca ?no)( (bi|da|em|toi|tui|cua|nha))* chim\b")
_NOBODY_ABOARD = re.compile(r"\b(khong|chua)( co)? (ai|nguoi)( nao)? (tren|o tren|trong)\b")
# Ghe buộc ở bến chìm là mất của; phải thấy có người dưới nước hay trên ghe
_ABOARD = re.compile(
    r"\b(boi|bam|giua (song|dong|suoi)|cuu(?! (ho )?(ghe|xuong|thuyen|do|may)\b)|(\d+|hai|ba|bon|nam|may|nhieu) (nguoi|chau|em|ba con)|me con|hanh khach)\b"
)
# Phủ định cho các mẫu chạy trên bản có dấu: "không ai bị đuối nước", "may không ai bị đè"
_NOT_HURT = re.compile(
    r"\b(?:không|chưa|chẳng|khong|chua|chang)(?:\s+(?:có|co))?(?:\s+(?:ai|người\s+nào|người|nguoi\s+nao|nguoi))?"
    rf"(?:\s+(?:bị|bi))?\s+(?:{_DROWN_WORDS}|(?:đè|de|xỉu|xiu)\b)"
)
# Vật nuôi làm chủ ngữ đầu vế ("Gà vịt nhà tôi chết đuối hết"): không phải người. Gõ không dấu chỉ nhận tên con vật
# không trùng từ khác ("bo" cũng là "bố", "ca" cũng là "cả") hoặc có "con" đứng trước.
_ANIMAL = (
    r"(?:gà|vịt|ngan|ngỗng|heo|lợn|bò|trâu|dê|chó|mèo|cá|chim|gia\s+súc|gia\s+cầm|vật\s+nuôi"
    r"|ga|vit|ngong|trau|meo|gia\s+suc|gia\s+cam|vat\s+nuoi|con\s+(?:bo|cho|ca|de|lon))"
)
_ANIMAL_DROWNED = re.compile(
    rf"(?:^|[^\w\s])\s*(?:\w+\s+){{0,2}}{_ANIMAL}\b(?:\s+\w+){{0,4}}?\s+(?:bị\s+|bi\s+)?{_DROWN_WORDS}"
)

# Nhà sập/đổ: dạng gấp "sap" cũng là "sắp" ("nhà tôi sắp hết gạo"), "do" cũng là "đồ" ("đồ nhà"), "dơ" ("tường bị dơ"),
# "đỡ" ("đã đỡ hơn"). Có dấu thì đọc "sập", "sụp", "đổ", trừ "đổ bê tông", "đổ rác"...; từ gõ không dấu đọc bằng
# _COLLAPSE_PLAIN trên dạng gấp chỉ còn các từ đó (_plain_words), loại "đã sắp ngập", "đã sắp hết".
_POURED = r"(?!\s*(?:bê\s*tông|betong|móng|nước|rác|đất|cát|xăng|dầu|sơn|đầy|mưa|bùn))"
_COLLAPSE = re.compile(
    r"\b(?:nhà|vách|tường|mái|trần|trường(?!\s+hợp)|lớp học|phòng học)(?:\s+\w+){0,2}\s+(?:đã\s+|bị\s+|vừa\s+|bắt\s+đầu\s+)?(?:sập|sụp|đổ)\b"
    rf"{_POURED}|\b(?:sập|sụp)\s+(?:(?:một|1|nửa|hết|cả|luôn)\s+)?(?:nhà|vách|tường|mái|góc\s+nhà)\b"
)
_COLLAPSE_PLAIN = _rx(
    r"\bsap (mot |1 |ca |nua |het )?(goc |buc |mang )?(nha|vach|tuong|mai)\b(?! (nay|mot)\b)",
    r"\b(nha|vach|tuong)( \w+){0,2} (sap (roi|xuong|mot|1)|do (xuong|mot|1))\b",
    r"\b(nha|vach|tuong|mai|tran|truong(?! hop))( \w+){0,2} (bi|da) (sap|do)\b"
    r"(?! (be tong|mong|nuoc|rac|dat|ngap|toi|den|het|xong|vo|vao|len|hon|nhieu|bot)\b)",
)
# Gõ không dấu "nha sap" còn là "nhà sắp": chỉ đọc là sập khi tin nói luôn có người kẹt bên trong
_COLLAPSE_AND_TRAPPED = re.compile(
    r"\b(nha|vach|tuong)( \w+){0,2} sap (?!(ngap|toi|den|het|can|troi|duoc|mua|di|ve|cuoi|xong)\b)(\w+ ){0,6}(ket|kep)( lai)? (o )?(ben )?(trong|duoi)\b"
)
# Nhà sập, đất lở mà tin nói còn người bên trong, hoặc nhà bị vùi: có người bị kẹt dù không ai đếm được mấy người
_LANDSLIDE = re.compile(
    r"\b((sat|lo)( lo)? (dat|nui|doi|da|ta luy)|(dat|nui|doi|da|ta luy)( \w+){0,2} (sat|lo|sut|trut|truot)|sat lo)\b"
)
_BURIED = re.compile(
    r"\b(chon|vui|lap)( (lap|vui|mat|ca|luon|het))?( (\d+|may|mot|hai|ba|bon|nam))? (can |ngoi )?(nha|ho)\b"
    r"(?! (kho|ve sinh|bep|xe|tam|bat|van hoa))"
)
# "nhà bị đất vùi", "ba người bị bùn lấp": cùng một chuyện, kể từ phía bị vùi
_BURIED_BY_EARTH = re.compile(
    rf"\b(nha|ho|{_PERSON})( (toi|em|tui|minh|ong|ba|chi|anh|nho|noi|ngoai))* bi (dat|nui|bun|da|cat)( \w+)? (vui|lap|chon)\b"
)
_SOMEONE_INSIDE = re.compile(
    r"\b(?<!khong )(?<!chua )(co|con|nghe)( (?!(khong|chua)\b)\w+){0,2} (nguoi|ai|hoc sinh|em|chau|dua|tieng keu|tieng la|tieng khoc)( \w+){0,3}"
    r" (trong|ben duoi|o duoi)\b"
    rf"|{_PERSON}( (toi|em|tui|minh|nho|noi|ngoai))*( (con|dang|bi|van))* mac( lai| ket)?( o)?( ben)? (trong|duoi)\b"
    rf"|\bket (lai )?(ma (toi|tui|em|con)|{_PERSON})\b|\b(chua|khong) (co )?(ai|nguoi nao) (thoat|chay|ra) (ra )?(duoc|kip)\b"
)
# "người trong xóm" là người của xóm; "người ở trong, xã Hòa Thịnh" là người trong nhà, đọc dấu phẩy ở bản gốc vì dạng gấp
# đã bỏ dấu câu và hầu hết tin kết thúc bằng địa chỉ
_IN_THE_AREA = re.compile(
    r"\btrong\s+(?:xóm|xom|khu|nhóm|nhom|xã|xa|thôn|thon|huyện|huyen|vùng|vung|tỉnh|tinh)\b"
)
_IN_THE_AREA_FOLDED = re.compile(r"\btrong (xom|khu|nhom|xa|thon|huyen|vung|tinh)\b")
# Người bám dây giữa dòng. Không dấu thì "bam day" là "bấm đây", chỉ nhận khi tin nói sắp tuột tay.
_ON_A_ROPE = re.compile(
    r"\b(?:bám|nắm|níu|giữ)\s+(?:được\s+|vào\s+|chặt\s+|lấy\s+|sợi\s+)*dây\b|\b(?:bam|nam|niu)\s+(?:vao\s+|duoc\s+)?day\b.*\btuot\s+tay\b"
)
_LOSING_GRIP = re.compile(r"\b(tuot|moi|ra roi) tay\b")
_ACCENTED_WORD = re.compile(r"(?<!\w)[0-9A-Za-z_]*[^\W\x00-\x7f]\w*")


# Bệnh tim: dạng gấp "tim" cũng là "tìm" ("đang tìm hai cháu", "tìm ghe") và "tím" ("tím tái"), nên có dấu thì đọc đúng
# chữ "tim"; "thót tim", "trái tim" không phải bệnh.
_NOT_HEART = re.compile(r"\b(?:thót|trái|con|đứng|rớt|đau|thot|trai)\s+tim\b|\btim\s+(?:đập|đen|đỏ)\b")
_HEART = re.compile(
    r"\btim( mach)?\b(?! (duoc|thay|kiem|cho|giup|nguoi|ghe|xuong|thuyen|duong|nha|hai|ba|\d|chau|con|be|em|ong|me|ra|o|tai|toi))"
)
# Cần dấu: "tím tái" ("tìm tại"), "sắp đẻ" ("sập đê"), "bị bỏng" ("bị bong gân"), "xỉu" ("chờ xíu"), "bể ối" ("bé ơi"),
# "thuốc sâu" ("uống thuốc sau khi ăn")
_MEDICAL_ACCENTED = re.compile(
    r"\btím\s+(?:tái|môi|ngắt|người)\b|\bmôi\s+tím\b|\bbị\s+(?:bỏng|phỏng)\b|\buống\s+(?:\w+\s+)?thuốc\s+sâu\b"
)
_LABOUR_ACCENTED = re.compile(r"\b(?:sắp|rặn)\s+đẻ\b|\bđẻ\s+rơi\b|\bv[ởỡ]\s+ối\b|\bb[ểễ]\s+ối\b")
# "xỉu" còn là lời nói quá: "cười xỉu", "ngon xỉu", "muốn xỉu luôn", "em xỉu". Phải là té, bị, sắp xỉu, hoặc nói ai xỉu
_FAINTED = re.compile(
    r"\b(?:bị|té|ngã|ngất|sắp|vừa|mới|đã|nằm|lăn\s+ra)\s+xỉu\b|\bxỉu\s+(?:tại|giữa|mất|hồi|từ|lúc)\b|\b(?<!cười )(?<!ngon )(?<!đẹp )xỉu\s+rồi\b"
    r"|\b(?:ông|bà|ba|má|mẹ|bố|cha|vợ|chồng|cụ|nội|ngoại|cháu|bé)(?:\s+(?:em|tôi|tui|mình|nội|ngoại|cháu|con))?\s+xỉu\b"
)
_FAINTED_PLAIN = re.compile(r"\b(bi|sap|vua|ngat|te|nga) xiu\b")
_LABOUR_PLAIN = re.compile(
    r"\b(vo|chi|em|dau|bau|gai|di|co|mo|thim)( (em|toi|tui|anh|minh|chau|nho|bau))? (sap|ran) de\b"
)
# Cụm gõ CÓ DẤU mà dạng gấp trùng với một từ cấp cứu, thai phụ hay trẻ sơ sinh: "ngắt điện" ("ngất"), "trời âm u" ("ám ủ"),
# "động thái" ("động thai"), "câu chuyện đã qua" ("chuyển dạ"), "đi đâu để tránh" ("đau đẻ"), "vợ ơi" ("vỡ ối")... Bỏ trước
# khi gấp: các từ này gặp trong rất nhiều tin thường, mỗi lần đọc nhầm là một P1 giả.
_LOOK_ALIKE = re.compile(
    r"\bng[ắặá]t\b|\bâm\s+u\b|\bđộng\s+thái\b|\bchuy[ệể]n\s+đ[ãá]\b|\bv[ợô]\s+ơi\b|\blò\s+mò\b|\bcòn\s+g[ỗỡ]\b"
    r"|\b(?:đâu|đầu|dầu|dấu|đậu)(?=\s+(?:để|đê|sinh)\b)|\bthợ\b|\bmẹ(?=\s+s[aáàả]ng\b)|\bbất\s+đồng\b"
    r"|\bcây\s+(?:cầu|số|nước)\b(?!\s+(?:chảy|xiết|lên|dâng|ngập|lớn|cứu))"
    # "không tính tiền", "không dạy thêm" trùng "không tỉnh", "không dậy"
    r"|\b(?:không|chưa)\s+(?:dạy|tính)\b"
    r"|\bbà\s+con\s+nhớ\b"  # "con nhỏ"
    r"|\btrời\b|\bm[àẫầ]u\b|\bcòn\s+được\b|\bhết\s+thuốc\s+chữa\b(?!\s+(?:bệnh|cho|trị))"
)
# "công việc ngập đầu", "chết chìm trong công việc": không có nước nào
_DROWNING_IN_WORK = re.compile(
    r"\b(?:chết\s+)?chìm\s+(?:\w+\s+)?trong\s+(?:công\s+việc|nợ|bài\s+vở|deadline)\b"
    r"|\b(?:việc|bài\s+tập|bài\s+vở|deadline|đơn\s+hàng|nợ)\s+(?:\w+\s+)?ngập\s+(?:đầu|mặt|cổ)\b"
)
_QUICKLY = re.compile(r"\bmau\b(?!\s+(?:chảy|nhiều))")  # "chảy mau nhiều lắm" là "máu" gõ thiếu dấu
# Hố ga, miệng cống khi phố ngập: không cần chữ "xuống" ("lọt hố ga", "bị hút vào cống")
_INTO_DRAIN = re.compile(
    r"\b(?:lọt|sụp|rơi|ngã|té|hụt\s+chân|bị\s+hút|bị\s+cuốn)\s+(?:\w+\s+){0,2}(?:hố\s+ga|miệng\s+cống|nắp\s+cống|cống)\b"
)
# Ghe xuồng lật: người đang ở dưới nước. Dạng gấp "lat" cũng là "lát" ("lát ghe vô"): có dấu thì đọc "lật", gõ không dấu
# chỉ nhận "bị lật", "lật úp", "lật chìm".
_BOAT = r"(?:ghe|xuồng|thuyền|đò|ca\s*nô|thúng)"
_CAPSIZED = re.compile(rf"\b{_BOAT}(?:\s+\w+){{0,5}}\s+lật\b|\blật\s+(?:úp\s+)?{_BOAT}\b")
_CAPSIZED_PLAIN = re.compile(r"\b(ghe|xuong|thuyen|do|ca ?no|thung)( \w+){0,2} (bi lat|lat (up|chim))\b")
# Rắn cắn: dạng gấp "can" cũng là "cần" ("rắn vô nhà cần người bắt")
# "Uống thuốc cỏ" gấp lại thành "uống thuốc có" nên phải còn dấu; tên hoạt chất thì không lẫn với chữ nào
_WEEDKILLER = re.compile(
    r"\b(?:uống|nuốt|hớp|tu)(?:\s+\w+){0,2}\s+(?:thuốc\s+(?:cỏ|cháy|rầy|sâu|chuột|khai hoang|xịt cỏ)|xăng|dầu hỏa|axit|a xít)\b"
)
_WEEDKILLER_PLAIN = re.compile(
    r"\b(uong|nuot|hop)( \w+){0,2} (thuoc (ray|chuot|khai hoang|xit co)|paraquat|diquat|gramoxone|glyphosate)\b"
)
# Ngạt khí: máy phát, bếp than chạy trong chỗ kín rồi người trong nhà nhức đầu, ói, lơ mơ
_FUMES = re.compile(r"\b(may phat|may no|bep than|than to ong|(dot|suoi|u|quat) than)\b")
_SHUT_IN = re.compile(r"\btrong (nha|bep|phong|buong)\b|\bkin (cua|mit)\b|\bdong (kin|cua|het cua)\b")
_POISONED = re.compile(
    r"\b(nhuc dau|dau dau|(bi|dang|deu|non) oi|oi (mua|ra)|non mua|buon non|chong mat|lo mo|la di|la nguoi|mo mat|choang|quay quay|kho tho)\b"
)


def _fumes_indoors(t: str) -> bool:
    return any(
        _SHUT_IN.search(t[max(0, m.start() - 50) : m.end() + 50])
        and _POISONED.search(t[m.end() : m.end() + 200])
        for m in _FUMES.finditer(t)
    )


_SNAKEBITE = re.compile(r"\brắn(?:\s+\w+){0,3}\s+cắn\b|\bbị\s+rắn(?:\s+\w+){0,3}\s+(?:cắt|táp|mổ|phập)\b")
_SNAKEBITE_PLAIN = re.compile(
    r"\bbi ran( \w+){0,2} (can|tap|cat(?! (dien|nuoc)))\b|\bran (doc |luc )?can (vo|vao|trung|chan|tay)\b"
)
# Nước ngang người (đùi tới bụng) hoặc phải đứng, ngồi lên giường, bàn: người lớn khỏe còn lội được, người khó tự sơ tán
# và trẻ em thì không, kể cả khi tin không nói nước đang lên.
_WAIST_DEEP = re.compile(
    r"\b(nuoc|ngap)(?: (?!chua|khong|cach)\w+){0,4} (toi|den|ngang|qua|ngap) (that |tren )?(bung|lung(?! chung)|hong|dui|mong|ron)\b"
)
# "đường ra quốc lộ ngập ngang bụng": đường ngập, không phải chỗ người đang ở
_ROAD_DEEP = re.compile(
    r"\b(duong|quoc lo|tinh lo|ngam|cau|hem|ngo)( \w+){0,5} ngap( \w+)? (toi|den|ngang|qua)?( \w+)?"
)
# Nước tới chỗ trú cao nhất trong nhà (gác, "tra" là gác ở Huế, trần, mặt bàn): không còn đường lên nữa. Phải có "nước"
# đứng trước ("tôi trả" cùng dạng gấp với "tới tra"); "nước chưa tới gác" thì không
_AT_REFUGE = re.compile(
    r"\bnuoc(?: (?!chua|khong|cach)\w+){0,4} (toi|den|tan|ngang|qua|sat|me|ngap) (san |mat |tan )?(tra|gac|tran|ban)\b"
)
# Nước quá đầu người, tới mái hay lút nhà: không còn chỗ đứng. "Lút đầu gối" thì chưa; "tới mai" là ngày mai.
_OVERHEAD = _rx(
    r"\b(nuoc|ngap)( (?!(chua|khong|cach)\b)\w+){0,4} lut (het |qua |ca |mat )?(dau|nha|mai|noc)\b(?! goi)",
    r"\b(qua|cao hon|sau hon|khoi|hon) dau (nguoi|nguoi lon)\b",
    r"\b(nuoc|ngap)( (?!(chua|khong|cach)\b)\w+){0,4} (toi|den|sat|gan|cham) (sat |cham )?(mai|noc)\b(?! (moi|se|tu)\b)",
    r"\bnuoc( (?!(chua|khong|cach)\b)\w+){0,2} (phu|lap|trum|lem|liem|map me|mem)( (kin|het|qua|toi|gan|sat))* (mai|noc)\b",
)
_TOMORROW = re.compile(
    r"\b(?:sáng|ngày|trưa|chiều|tối|đêm)\s+mai\b|\b(?:ngay|sang|trua|chieu) mai (?=moi|se)"
    # "nghỉ đến mai", "cúp điện tới mai mới có"
    r"|\b(?:nghỉ|cúp|cắt|mất\s+điện|hoãn|dời|hẹn|chờ|đợi|nghi|cup|cat\s+dien|mat\s+dien)(?:\s+(?!(?:nước|nuoc|ngập|ngap|lũ)\b)\w+){0,3}"
    r"\s+(?:đến|tới|den|toi)\s+mai\b(?!\s+(?:nhà|nha|ngói|ngoi|tôn|ton)\b)"
)
# Tin gõ có dấu thì mái nhà là "mái": "gạo ăn được tới mai" là ngày mai. Riêng "nước tới mai", "leo tới mai" có thể là gõ
# sót dấu nên vẫn đọc là mái nhà.
_TILL_MAI = re.compile(r"\b(?:đến|tới)\s+mai\b(?!\s+(?:nhà|ngói|tôn)\b)")
_MAY_BE_ROOF = re.compile(r"\b(?:nước|ngập|lũ|dâng|lên|leo|trèo|trên)\b")


def _drop_till_tomorrow(m: re.Match[str]) -> str:
    before = " ".join(m.string[max(0, m.start() - 40) : m.start()].split()[-4:])
    return m.group() if _MAY_BE_ROOF.search(before) else " qqq "


# "xà nhà" cần dấu ("xã nhà", "xa nhà" cùng dạng gấp); gõ không dấu chỉ nhận khi có người đu, bám, ôm
_ROOF_BEAM = re.compile(
    r"\b(?:nước|ngập)(?:\s+(?!(?:chưa|không|cách)\b)\w+){0,4}\s+(?:tới|đến|sát|chạm|ngang)\s+xà\b(?!\s+(?:phòng|bông|lách|cừ))"
    r"|\b(?:đu|bám|ôm|ngồi|leo|trèo|đứng|ở)\s+(?:\w+\s+){0,2}xà\s+(?:nhà|ngang)\b|\b(?:du|bam|om) (?:tren |vao |len )?xa nha\b"
)
# Phải phá mái mà chui ra; "gió phá mái tôn bay" thì không
_THROUGH_ROOF = re.compile(
    r"\b(?:dỡ|giở|gỡ|phá|cạy|đục|đập|khoét)\s+(?:\w+\s+)?(?:mái|nóc|ngói|tôn|trần)\b(?:\s+\w+){0,3}\s+(?:chui|leo|trèo|thoát)\b(?!\s+(?:vào|vô|nước|nắng|khí))"
)
_NO_REFUGE = re.compile(
    r"\b(khong con|khong co|het|chang con) (cho|noi)( nao)?( cao( hon)?)?( (de|ma))?( (?!(xe|do|heo|bo|trau|ga|vit|lua)\b)\w+)?"
    r" (leo|treo|tranh|tru|chay|lanh|dung)\b"
    # "không có đường tránh" là báo đường cho xe
    r"|\b(khong con|khong co|het|chang con) duong( nao)?( (de|ma))? (leo|treo|chay|thoat)\b(?! xe)"
)
# Người ngâm mình trong nước nhiều giờ (hạ thân nhiệt, đuối sức). Phải có người làm chủ ngữ: "lúa ngâm trong nước" thì không.
_IN_WATER_FOR_HOURS = re.compile(
    rf"({_NOT_SUBJECT}\b{_PERSON}{_PERSON_MODS}|\b(ba chau|me con|cha con|ong chau|vo chong|ca nha))"
    r"( (dang|phai|bi|cu|da|van|con))* (ngam|dam|dung|boi)( minh| nguoi)? (trong|duoi|giua) (dong )?nuoc\b"
    r"( \w+){0,3} (dem|gio|tieng|sang gio|qua|hom)\b"
)
# "kê đồ lên nóc tủ": đồ đạc, không phải người
_LIFTED_THINGS = re.compile(r"\b(ke|chat|don|cat|khieng)( \w+){0,4} (len|tren) noc tu\b")
_ON_FURNITURE = re.compile(r"\b(dung|ngoi|leo) (het )?(len|tren) (mat )?(giuong|ban|tu|noc tu)\b")
# Chỗ đứng cuối cùng: trần nhà, cột điện giữa vùng nước; đứng trên bàn, tủ khi nước còn lên hay nhà không có gác. "treo
# quạt lên trần" cùng dạng gấp với "trèo", "nước leo lên tràn vào nhà" cùng dạng gấp với "trần"
_LAST_STAND = _rx(
    r"\b(ngoi|dung|leo|chui|tron|tru|nam)( \w+){0,2} (tren|len) tran\b(?! (duong|ra|vo|vao|qua|bo|lan))",
    r"\b(ngoi|dung|leo|chui|tru|du|bam|om)( \w+){0,2} (tren|len|vao) (cot|tru) dien\b(?! (de |ma )?(sua|noi|keo|go))",
    r"\b(du|bam|om) (chat )?(cot|tru) dien\b",
)
_CLIMBED_TO_CEILING = re.compile(r"\btrèo(?:\s+\w+){0,2}\s+(?:lên|trên)\s+(?:trần|(?:cột|trụ)\s+điện)\b")
_WATER = re.compile(r"\b(nuoc|lu|ngap|lut)\b")
_FAST_WATER = re.compile(
    r"\b(nuoc|dong)( \w+){0,2} xiet\b"
)  # chỉ tính khi đã có người kẹt: "đường nước xiết, đừng qua"
_STANDING_ON = re.compile(r"\b(dung|leo)( het)? (len|tren) (ban|tu|noc tu)\b|\bdung( het)? tren giuong\b")
_OVER_KNEES = re.compile(
    r"\bnuoc( (?!(chua|khong|cach)\b)\w+){0,4} (qua|toi|den|tren|ngang)( \w+)? (goi|dau goi)\b"
)
_NO_UPSTAIRS = re.compile(r"\bkhong( co| con)?( \w+)? (gac|lau|tang|cho (nao )?cao)\b")
# "nước trong phòng đã 1,2 m", "ngập 1m5": trên một mét
_METRES = re.compile(
    r"\b(?:nước|ngập|nuoc|ngap)(?: (?!cách|cach|còn|con)\w+){0,5} (?:1[.,][1-9]\d? ?(?:m|mét|met)|1 ?m ?[1-9]\d?|[2-9](?:[.,]\d+)? ?(?:m|mét|met))\b"
)
_WINDOW_DEEP = re.compile(
    r"\b(nuoc|ngap)( (?!(chua|khong|cach)\b)\w+){0,4} (toi|den|ngang|qua)( \w+)? (cua so|bung|nguc|giuong|ban)\b"
)
# Ghe, bè đang trôi mà có người trên đó. "bàn ghế trôi", "bé", "bè lục bình" không phải ghe chở người
_ADRIFT = re.compile(
    r"(?<!bàn )(?<!ban )\b(?:ghe|xuồng|thuyền|thuyen|đò|bè(?!\s+lục)|nhà\s+bè|nha\s+be|nhà\s+nổi|ca\s*nô|ca\s*no|phà|thúng)"
    r"(?:\s+\w+){0,5}\s+(?:trôi|troi)\b"
)
_ON_IT = re.compile(
    r"\btren (ghe|xuong|thuyen|do|be|nha be|nha noi|ca no|pha|thung)( \w+){0,2} (\d+|hai|ba|bon|nam|may|nguoi)\b"
    r"|(?<!nha )(?<!nha em )(?<!nha toi )(?<!nha tui )(?<!nha minh )\b(co|cho|con) (\d+|hai|ba|bon|nam|may) (nguoi|chau|em|dua|hanh khach)\b"
)
# Đất đá ập vào nhà (không có chữ "sạt lở") mà còn người bên trong
_SLID_INTO_HOUSE = re.compile(
    r"\b(?:đất|núi|đồi|đá|bùn)(?:\s+\w+){0,4}\s+(?:ập|tràn|đổ|trùm|phủ|ụp)(?:\s+\w+)?\s+(?:xuống|vào|vô|lên)(?:\s+\w+)?\s+(?:nhà|bếp|phòng)\b"
    r"|\b(?:dat|nui|doi|bun)(?: \w+){0,4} ap(?: \w+)? (?:xuong|vao|vo)(?: \w+)? (?:nha|bep|phong)\b"
)
_STILL_INSIDE = re.compile(
    rf"{_PERSON}( (toi|em|tui|minh|nho|noi|ngoai))*( (van|dang|con))+( (o|nam|ket))?( ben)? trong\b"
    r"|\btrong( nha)?( van)? (con|co) (\d+|hai|ba|bon|nam|may)? ?(nguoi|chau|em|dua)\b"
    r"|\b(\d+|hai|ba|bon|nam|sau|may) (nguoi|chau|em|dua)( (be|nho|van|dang|con|bi))* (o|nam|ket)( ben| o)? trong\b"
)
# Nhà nghiêng, lung lay mà tin nói sắp đổ: chưa có chữ "sập"
_ABOUT_TO_FALL = re.compile(
    r"\bnha( (dang|em|toi|tui|minh|da|no|lai|bi))* (nghieng|lung lay|rung lac|rung chuyen)( \w+){0,4} sap (do|sap|troi|cuon|nga)\b"
)
# Trú trên gác mà nước vẫn tới người: chỗ cao nhất đã ngập
_WET_UPSTAIRS = re.compile(
    r"\btren (gac|lau)( \w+)? ma nuoc( \w+){0,2} (toi|den|ngap|ngang) (mat ca|chan|dau goi|bung|that lung|nguc)\b"
)
_OUTBUILDING = re.compile(r"\b((tuong|hang|bo) rao|nha (kho|xe|bat|ve sinh)|chuong|quan)\b")
# "leo không nổi", "không leo gác được": có gác cũng không lên được
_CANNOT_CLIMB = re.compile(
    r"\bkhong (leo|treo)( \w+){0,3} (duoc|noi)\b|\b(leo|treo)( \w+){0,2} khong (duoc|noi|kip)\b"
)


# Còn trú trên gác, lầu, tầng trên, "tra" (gác ở Huế) khi nhà ngập: chưa phải chỗ cao nhất bị nước tới (P1) nhưng không ra
# được, nên không phải P3. "Trà Tân", "ở lâu" cần dấu; "kê đồ lên gác" là đồ đạc; "không có gác" không khớp.
_FLOOR_UP = (
    r"(gac|lau(?! (lam|qua|roi|nay)\b)|san thuong|tang (2|hai|3|ba|tren|thuong)"
    r"|tra(?! (tan|bong|xuan|phong|hiep|my|tap|don|giang|leng|linh|vinh|cu|on|loi)\b))"
)
_FLOOR_WORD = re.compile(r"\b(?:gác|gac|lầu|lau|tầng|tang|thượng|thuong|tra|upstairs)\b")
_UPSTAIRS = re.compile(rf"\b(tren|len|o) {_FLOOR_UP}\b|\bupstairs\b")
# Phải đưa người yếu lên gác, lên lầu thì nhà đang ngập, dù tin không nói tới nước: "đã đưa ngoại lên gác rồi"
_CARRIED_UPSTAIRS = re.compile(
    rf"\b(dua|cong|khieng|bong|be|diu|chuyen|doi) (duoc )?(ba|ong|me|ma|cha|bo|cu|noi|ngoai|em|chau|con|chi|vo|chong|nguoi|bac|co|chu|di)"
    rf"\b( \w+){{0,4}} len {_FLOOR_UP}\b(?! (ngu|choi|hoc)\b)"
)
_NOT_UPSTAIRS = re.compile(r"\btr[àảãáạ]\b|\blâu\b|\btặng\b|\b(?:đứa|đội|đợi|đói|đồi|chuyện|công)\b")
_BELONGINGS_UP = re.compile(
    r"\b(ke|chat|don|dua|de|khieng|chuyen|bo|keo)( (het|duoc|xong|tam|may|cai))*"
    rf" (do dac|do|tai san|lua|gao|xe|may|tu lanh|tivi|ga|heo|vit|cho|sach vo)( \w+){{0,4}} (len|tren) {_FLOOR_UP}\b"
)
# Chỉ đồ đạc ở trên gác, không phải người: "đồ đạc còn trên gác từ tuần trước" (S3-0115)
_THINGS_UP = re.compile(
    r"(?<!va )(?<!voi )(?<!cung )(?<!lan )\bdo dac( (da|con|van|dang|de|ke|chat|dua|don|chuyen|khieng|het|o)){0,4}"
    rf" (len|tren) {_FLOOR_UP}\b"
)
_FLOOD_WORD = re.compile(r"\b(nuoc|ngap|lu|lut|water|flood(ed|ing)?)\b")
_NOT_FLOODED = re.compile(r"\b(khong|chua) (bi )?ngap\b")


def _plain_words(orig: str) -> str:
    """Dạng gấp chỉ giữ các từ gõ không dấu (từ có dấu thay bằng "qqq"), cho mẫu mà dạng gấp của từ có dấu mơ hồ."""
    return normalize_for_match(_ACCENTED_WORD.sub(" qqq ", orig))


# Câu hỏi có/không về thương tích ("có ai bị thương hay cần cấp cứu không" của tổng đài viên) không báo nguy hiểm
_HURT = (
    r"(thuong|chan thuong|cap cuu|mac ket|ket|kho tho|ngop( tho)?|ngat|bat tinh|chay mau|sot( cao)?|(dau|tuc) nguc"
    r"|co giat|tinh|me man)"
)
_ASKED = re.compile(
    rf"\bco( ai)?( (bi|can|dang|con))? {_HURT}( (hay|hoac|va)( (bi|can|dang|con))? {_HURT})*( gi)? khong\b"
)

# Tin vừa báo "đã an toàn" vừa báo nguy hiểm: chia tin thành vế theo thứ tự. Ranh giới câu đọc trên bản gốc còn dấu câu
# (dấu chấm, chấm phẩy, chấm than, chấm hỏi đứng trước khoảng trắng hay cuối tin, không cắt "1.2m"; xuống dòng), rồi cắt
# ở từ nối mở vế mới: "hàng xóm đã an toàn NHƯNG/MÀ nhà tôi còn 3 người trên mái", "mẹ đã được cứu, CÒN bố vẫn kẹt",
# "bố tôi THÌ vẫn kẹt", "CHỈ CÒN ông nội ở nhà". Nhận cả dạng không dấu; cắt thừa ("con" là con cái, "nhung" gõ không
# dấu cũng là "những") chỉ làm xét thêm một vế, không bao giờ làm hạ mức.
_SENTENCE_END = re.compile(r"[.;!?…]+(?=\s|$)|\n+")
_CONTRAST = re.compile(
    r"\b(?:nh[ưu]ng|tuy\s+(?:nhi[êe]n|v[ậa]y)|ri[êe]ng|c[òo]n|m[àa]|th[ìi]|song|c[óo]\s+đi[ềe]u|co\s+dieu|but|however)\b"
)
# Cắt TRƯỚC từ nối, giữ lại từ nối: gõ không dấu thì "con" còn là "con tôi", cắt mất là mất người đang gặp nạn
_BEFORE_CONTRAST = re.compile(rf"(?={_CONTRAST.pattern})")
_LIFE_HAZARDS = (Hazard.MAC_KET, Hazard.CAP_CUU_Y_TE, Hazard.SAT_LO)
# cùng nhóm với triage/scoring.py: người khó tự sơ tán, ở trong nước là nguy hiểm tính mạng
_CANNOT_SELF_EVACUATE = {
    Vulnerable.NGUOI_GIA,
    Vulnerable.NAM_LIET,
    Vulnerable.TRE_SO_SINH,
    Vulnerable.THAI_PHU,
    Vulnerable.KHUYET_TAT,
    Vulnerable.BENH_NEN,
}
_RISING = WATER_TREND[-1][1]
# Người đang mong nước rút thì nước chưa rút: "chờ nước rút", "bao giờ nước rút", "nước rút chưa". Đọc thành "đang rút" là
# người trên mái mất luật tính mạng.
_AWAITING_FALL = _rx(
    r"\b(cho|doi|mong|cau|hong|khi nao|luc nao|bao gio|chung nao|den khi|toi khi|neu|coi)( cho)? nuoc( \w+)? (rut|xuong|giam)\b",
    r"\bnuoc( co)? (rut|xuong|giam) (khong|chua)\b",
)
_RISES_AGAIN = _rx(
    r"\bnuoc( \w+){0,3} (len|dang) (lai|nhanh|tiep|them|nua|cao|hoai|tro lai)\b",
    r"\b(gio|nay|lai|roi|bat dau|tiep tuc)( \w+)? len (lai|nhanh|tiep|them|nua|cao|hoai|tro lai)\b",
    r"\bdang (cao|nhanh)\b",
)
_MAY_RISE = re.compile(
    r"\b(neu|lo|phong khi|de phong|so|co the|du bao|nghe noi)( \w+){0,5} (len|dang)( lai)?\b"
)
# "nếu nước lên tiếp thì...", "phòng khi nước dâng": giả định, không phải nước đang lên
_IF_RISING = re.compile(r"\b(neu|lo|phong khi|de phong|so)( \w+){0,2} (len|dang)\b")

# Lời kêu cứu. "cứu" trong "cứu trợ", "đã được cứu", "đội cứu hộ", "không cần cứu" không phải lời kêu cứu;
# "không gấp lắm" ngược nghĩa với "gấp lắm".
_HELP = _rx(
    r"\bsos\b",
    r"\bcu+u+\b",
    r"\bkhan cap\b",
    r"\bgap lam\b",
    r"\b(help|rescue|emergency|mayday)\b",
    # "giúp tôi với"; "share giúp với", "báo giúp với" là nhờ việc khác
    r"(?<!share )(?<!se )(?<!bao )\bgiup( (toi|em|tui|chung toi|chung em|minh|con|chau|me con|nha toi|nha em"
    # người lớn tuổi xưng "bà", "ông", "ngoại" với người trực
    r"|(ong ba|ong|ba|me|ma|co|chu|bac|cau|cu)( (gia|con|chau|nay))?|noi|ngoai|(gia dinh|vo chong|ba chau|ong chau)( (toi|em|tui|gia|nay))?))?"
    r" (voi|vs)\b",
)
# "gọi đội cứu hộ tới giúp": đọc trước khi bỏ "đội cứu hộ" (_NOT_HELP); "đừng gọi", "không cần gọi" thì không
_CALL_RESCUE = re.compile(
    r"(?<!dung )(?<!khong )(?<!can )(?<!chua )\bgoi( giup| gium| dum| ngay)?( (doi|luc luong|nguoi|ben|tong dai))? "
    r"cuu (ho|nan)\b"
)
_NOT_HELP = _rx(
    r"\b(dung|khong|chua) (can )?goi( \w+){0,3} cuu (ho|nan)\b",
    r"\btong dai cuu (ho|nan)\b",
    r"\bcuu tro\b",
    r"\b(da|duoc|vua|moi) (duoc )?cuu\b",
    r"\b(khong|chua) (can )?(cuu|ho tro|giup)( nua)?\b",
    r"\b(khong|chua) (gap|khan cap)( lam| qua)?\b",
    r"\b(doi|luc luong|nhom|xe|tau|ca no) cuu (ho|nan|thuong)\b",
    r"\bcuu ho cuu nan\b",
    r"\b(nghien|tra) cuu\b",
)
# "cựu (chiến binh)", "cửu", "cừu", "cưu (mang)" cùng dạng gấp "cuu" với "cứu": bỏ trước khi gấp
_NOT_CUU = re.compile(r"\bc(?:ưu|ừu|ửu|ữu|ựu)\b")
_PREGNANT_PAIN = re.compile(r"(?<!khong )(?<!chua )(?<!het )\b(dau bung|bung dau)\b")


# "Ôn nhà tui té xuống lụt": "ôn" là ông ở Huế, gấp lại lại thành "ổn"
_GRANDFATHER_IN_HUE = re.compile(
    r"\bôn(?= (?:nhà|nội|ngoại|em|tui|tôi|mệ|đi|bị|té|đang|ở|nằm|già|cụ|đau|mệt|xỉu)\b)", re.IGNORECASE
)
# Đồ bị cuốn cùng dạng gấp với người: "chậu" và "cháu", "bè" và "bé", "bờ" và "bố", "vỏ" và "vợ", "bã" và "bà"
_SWEPT_THINGS = re.compile(
    r"(\b(?:cuốn|trôi)(?:\s+(?:trôi|đi|mất|hết|luôn|cả|mấy|hai|ba|bốn|\d+|cái|chiếc))*\s+)(?:chậu|bè|bờ|vỏ|vó|bã|mạ(?=\s+non))\b",
    re.IGNORECASE,
)
_NUOC_IN_DIALECT = re.compile(r"\bnác\b", re.IGNORECASE)  # tiếng Nghệ Tĩnh, Quảng Bình
# "còn sống" có chữ "còn" (cắt vế) và "sống" (cùng dạng gấp với "sông"): đổi sang từ không mơ hồ
_FOUND_ALIVE = re.compile(
    r"(\b(?:tìm\s+thấy|tim\s+thay|vớt\s+được|vot\s+duoc)(?:\W+\w+){0,3}?\W+)(?:(?:vẫn|van)\s+)?(?:còn|con)\s+(?:sống|song)\b",
    re.IGNORECASE,
)


# "Không, có người bị thương" là trả lời "không" rồi kể tiếp; "đi tản không, có ghe không" là hai câu hỏi. Dạng gấp bỏ dấu câu
# nên thành "không có người bị thương", "không có ghe": chèn một từ chặn ở chỗ ngắt câu.
_NO_THEN_THERE_IS = re.compile(
    r"\b(không|khong|hông|hong|hổng|ko|kg|k)(\s*[,.;:?!…]+\s*)(?=(?:có|co)\b)", re.IGNORECASE
)
_BLANKS = re.compile(r"[^\S\n]+")
_NO_NGHE_TINH = re.compile(r"\bnỏ\b", re.IGNORECASE)  # tiếng "không" của Nghệ Tĩnh


def _nfc_lower(text: str) -> str:
    return unicodedata.normalize("NFC", strip_invisible(text)).lower()


# Có người lên cao hay ở gần cột điện mà không phải vì nước: lời dặn ("đừng bám vào cột điện"; "không bám được" thì không
# phải lời dặn), người đang sửa mái, thợ điện, vật nuôi. Đọc trên bản còn dấu: "đừng" cùng dạng gấp với "đứng".
_NOT_TAKING_REFUGE = re.compile(
    r"\b(?<!đang )(?<!dang )(?:không|khong|đừng|dung|cấm|tránh|chớ)(?:\s+(?:nên|nen|được|duoc|có|co|lại|lai|ai))*"
    r"\s+(?:chạm|cham|bám|bam|ôm|om|đu|dựa|dua|sờ|so|leo|đứng|đến|den|tới|toi|đụng)"
    r"(?:\s+(?:tay|gần|gan|vào|vao|lên|len|lấy|lay|trên|tren|sát|sat|các|cac|mấy|may))*"
    r"\s+(?:cột|cot|trụ|tru|cọc|coc|cây|cay|dây|day|tủ|tu)\b(?!(?:\s+\w+){0,2}\s+(?:được|duoc|nổi|noi|nữa|nua|kịp|kip)\b)"
    r"|\b(?:thợ|tho|công\s+nhân|cong\s+nhan|nhân\s+viên|nhan\s+vien|điện\s+lực|dien\s+luc)(?:\s+\w+){0,5}\s+(?:leo|trèo|treo)"
    r"(?:\s+\w+)?\s+(?:cột|cot|trụ|tru)\s+(?:điện|dien)\b"
    r"|\b(?:trên|lên)\s+(?:mái|nóc)(?:\s+(?!(?:nước|ngập|lũ)\b)\w+){0,3}\s+(?:sửa|lợp|chống\s+dột|chằng|ngắm|phơi)\b"
    r"|\b(?:trái|quả|tổ|lá|hoa)(?:\s+\w+)?\s+trên\s+cây\b"
    r"|\bcon\s+(?:chó|mèo|gà|vịt|heo|bò|trâu|dê)\b(?:\s+(?!(?:với|và|cùng|ông|bà|ba|mẹ|má|người|anh|chị|cháu)\b)\w+){0,5}"
    r"\s+(?:trên|lên)\s+(?:mái|nóc|cây|ngọn)\b"
)


def _at_last_stand(t: str, orig: str) -> bool:
    if "tràn" in orig and "trần" not in orig:
        t = t.replace(" tran", " qqq")
    return bool(_LAST_STAND.search(t) or _CLIMBED_TO_CEILING.search(orig))


def _named_person_swept(orig: str, t_hz: str) -> bool:
    """ "Thằng Tí bị cuốn", "cô bị nước cuốn"; "chị Lan bị cuốn vào bộ phim", "anh Tuấn bị trôi mất chiếc xe" thì không."""
    for m in _KIN_ADRIFT.finditer(orig):
        if _NOT_LOST_THING.match(f" {normalize_for_match(orig[m.end() : m.end() + 40])}"):
            return True
    for m in _SWEPT_NAMED.finditer(orig):
        after = f" {normalize_for_match(orig[m.end() : m.end() + 40])}"
        in_water = m.group().endswith("trôi") or after.startswith((" troi", " di", " mat"))
        if _NOT_LOST_THING.match(after) and (in_water or _FLOWING.search(t_hz)):
            return True
    return False


# "mắc kẹt trong xe giữa nước lũ": có nước dù không câu nào nói nước lên
_AMID_FLOOD = re.compile(
    r"\b(giua|trong|duoi|tren) (dong |bien |con |vung )?(nuoc|lu|song|suoi|ngap)\b|\bgiua dong\b"
)


def _just_happening(orig: str) -> bool:
    """ "Có người ĐANG bị nước cuốn", "em tôi VỪA bị lũ cuốn trôi": bỏ chữ chỉ thì rồi dò lại các mẫu về người bị cuốn."""
    bare = without_aspect(orig)
    if bare == orig:
        return False
    t_hz = _happening_now(FLOCK.sub(" ", _LIFTED_THINGS.sub(" ", normalize_for_match(bare))))
    people = _NO_ONE_MISSING.sub(" ", (_CATTLE if "bò" in bare else _CATTLE_PLAIN).sub(" ", t_hz))
    return bool(
        _SWEPT_PERSON.search(t_hz)
        or _PERSON_IN_FLOOD.search(people)
        or (
            _DRIFT_WORD.search(people)
            and (_DRIFTED.search(people) or (_FLOWING.search(t_hz) and _CARRIED_OFF.search(people)))
        )
        or _named_person_swept(bare, t_hz)
    )


def _happening_now(t: str) -> str:
    """Dạng gấp đã bỏ câu hỏi, vế phủ định, giả định và chuyện đã qua."""
    return _not_happening_now(_HEDGED.sub(" ", _NEGATED.sub(" ", _ASKED.sub(" ", t))))


def _fell_on_person(orig: str, t_hz: str) -> bool:
    if not _FELL_ON_PERSON.search(t_hz):
        return False
    return bool(_FELL_ON_PERSON.search(_happening_now(normalize_for_match(without_warnings(orig)))))


@dataclass(frozen=True)
class _Open:
    """Phần tin chưa xong chuyện, đọc một lần rồi dùng chung cho cả lần phân tích."""

    text: str  # ``without_settled``
    danger: set[Danger]  # người dưới nước, xe bị cuốn, bị vùi: đọc trên cả tin
    danger_open: set[Danger]  # như trên, chỉ đọc trên phần chưa xong chuyện
    supply: Supply  # hết thuốc, hết ôxy, lỡ buổi chạy thận


def _without_figures(orig: str) -> str:
    for figure in (BREATHLESS_FOR_FUN, _DROWNING_IN_WORK):
        orig = figure.sub(" qqq ", orig)
    return without_prevention(orig)


def _read_open(orig: str, whole: str) -> _Open:
    orig = _without_figures(orig)
    text = without_settled(orig)
    danger = read_danger(common_people(orig), _happening_now)
    danger_open = danger if text == orig else read_danger(common_people(text), _happening_now)
    supply = read_supply(without_settled(orig, keep_recovered=True), whole, open_text=text)
    return _Open(text, danger, danger_open, supply)


def _scan(
    t: str, orig: str, *, whole: bool = True, seen: _Open | None = None
) -> tuple[list[Hazard], list[Vulnerable]]:
    """Dấu hiệu nguy hiểm và nhóm dễ tổn thương của một đoạn tin (cả tin hoặc một vế).

    ``t`` là dạng gấp của đoạn, ``orig`` là bản NFC chữ thường của cùng đoạn (cho các mẫu cần dấu). ``whole``: còn phải soát lại
    dấu hiệu cấp cứu trên phần tin chưa xong chuyện (``without_settled``); lần soát lại đó gọi với ``whole=False``.
    ``seen``: phần đó khi người gọi đã đọc rồi.
    """
    t = without_past_crisis(t)
    orig = _without_figures(orig)
    clean = orig
    if "qqq" in orig or any(
        rx.search(orig) for rx in (_LOOK_ALIKE, _QUICKLY, _TOMORROW, _TILL_MAI, _NOT_TAKING_REFUGE)
    ):
        clean = _TOMORROW.sub(" qqq ", _LOOK_ALIKE.sub(" qqq ", _NOT_TAKING_REFUGE.sub(" qqq ", orig)))
        if len(_ACCENTED_WORD.findall(orig)) >= 3:  # tin gõ có dấu: "mau" là nhanh, không phải "máu"
            clean = "".join(
                run if run.isascii() else _TILL_MAI.sub(_drop_till_tomorrow, _QUICKLY.sub(" qqq ", run))
                for run in typed_runs(clean)
            )
        t = normalize_for_match(clean)
    said, said_t = orig, t
    if (known := common_people(clean)) != clean:
        # từ đây chỉ dò nguy hiểm; trẻ em, người già, phần đã xong chuyện vẫn đọc trên lời gốc ``said``
        t = normalize_for_match(known)
        orig, t = common_people(orig), t if clean != orig else without_past_crisis(t)
    plain_words = cache(_plain_words)  # chỉ sống trong lần gọi này: không giữ lại lời tin nào
    unaccented = plain_words(orig)
    t_hz = without_denied_flood(_happening_now(FLOCK.sub(" ", _LIFTED_THINGS.sub(" ", t))))
    hazards = [hz for hz, rx in HAZARD_PATTERNS.items() if rx.search(t_hz)]
    if (
        _DIACRITIC_DEEP.search(orig)
        or _NECK_PLAIN.search(orig)
        or (_TO_THE_HEAD_PLAIN.search(orig) and _PEOPLE_THERE.search(t_hz))
    ):
        _add(hazards, Hazard.NUOC_DANG, Hazard.MAC_KET)
    if (
        (_WATER.search(t_hz) and _OVERHEAD.search(t_hz))
        or _IN_WATER_FOR_HOURS.search(t_hz)
        or _ROOF_BEAM.search(orig)
        or _THROUGH_ROOF.search(orig)
        or (Hazard.NUOC_DANG in hazards and _NO_REFUGE.search(t_hz))
    ):
        _add(hazards, Hazard.NUOC_DANG, Hazard.MAC_KET)
    if (
        (_WATER.search(t_hz) and _at_last_stand(t_hz, orig))
        or (
            _STANDING_ON.search(t_hz)
            and Hazard.NUOC_DANG in hazards
            and _water_trend(t_hz) == WaterTrend.DANG_LEN
        )
        or (Hazard.MAC_KET in hazards and _FAST_WATER.search(t_hz))
        or (_NO_UPSTAIRS.search(t_hz) and (_WINDOW_DEEP.search(t_hz) or _METRES.search(orig)))
        or _WET_UPSTAIRS.search(t_hz)
        or (_ADRIFT.search(orig) and _ON_IT.search(t_hz) and not _NOBODY_ABOARD.search(t_hz))
    ):
        _add(hazards, Hazard.NUOC_DANG, Hazard.MAC_KET)
    slid_in = bool(_SLID_INTO_HOUSE.search(orig))
    collapsed = bool(
        _COLLAPSE.search(orig)
        or _COLLAPSE_PLAIN.search(unaccented)
        or _COLLAPSE_AND_TRAPPED.search(unaccented)
        or _ABOUT_TO_FALL.search(t_hz)
    )
    slide = bool(_LANDSLIDE.search(t_hz))
    # mẫu chậm nhất trong hàm này với tin dài: chỉ dò khi có sập, lở
    indoors = _IN_THE_AREA_FOLDED.sub(" ", t_hz) if _IN_THE_AREA.search(orig) else t_hz
    inside = (slid_in or slide or collapsed) and _SOMEONE_INSIDE.search(indoors)
    if slid_in and (_STILL_INSIDE.search(indoors) or inside):
        _add(hazards, Hazard.SAT_LO, Hazard.MAC_KET)
    if collapsed:
        _add(hazards, Hazard.SAT_LO)
    if (
        (slide and _BURIED.search(t_hz))
        or _BURIED_BY_EARTH.search(t_hz)
        or ((slide or collapsed) and inside)
        or (collapsed and _STILL_INSIDE.search(indoors) and not _OUTBUILDING.search(t_hz))
    ):
        _add(hazards, Hazard.SAT_LO, Hazard.MAC_KET)
    if _ON_A_ROPE.search(orig) and (_FLOWING.search(t_hz) or _LOSING_GRIP.search(t_hz)):
        _add(hazards, Hazard.NUOC_DANG, Hazard.MAC_KET)
    o_hz = _NOT_HURT.sub(" ", orig)
    fell_in = _INTO_DRAIN.search(o_hz) or _FELL_IN.search(orig) or _FELL_IN_PLAIN.search(unaccented)
    if _DROWNING.search(_ANIMAL_DROWNED.sub(" ", o_hz)) or (fell_in and _HAS_PERSON.search(t)):
        _add(hazards, Hazard.CAP_CUU_Y_TE)
    if _PINNED.search(o_hz) or _fell_on_person(orig, t_hz) or _UNDER_RUBBLE.search(t_hz):
        _add(hazards, Hazard.MAC_KET, Hazard.SAT_LO)
    people = _NO_ONE_MISSING.sub(" ", (_CATTLE if "bò" in orig else _CATTLE_PLAIN).sub(" ", t_hz))
    if _SWEPT_PERSON.search(t_hz) or _WASHED_AWAY.search(orig):
        _add(hazards, Hazard.NUOC_DANG, Hazard.MAC_KET)
    if (
        (
            _DRIFT_WORD.search(people)
            and (_DRIFTED.search(people) or (_FLOWING.search(t_hz) and _CARRIED_OFF.search(people)))
        )
        or _WENT_OUT.search(t_hz.replace(" xuong", " ghe") if "xuồng" in orig else t_hz)
        or _named_person_swept(orig, t_hz)
        or (
            (_SANK.search(orig) or _SANK_PLAIN.search(unaccented))
            and _ABOARD.search(t)
            and not _NOBODY_ABOARD.search(t)
        )
    ):
        _add(hazards, Hazard.NUOC_DANG, Hazard.MAC_KET)
    danger = seen.danger if seen else read_danger(orig, _happening_now)
    if _just_happening(orig) or danger & {Danger.DUOI_NUOC, Danger.XE_DUOI_NUOC}:
        _add(hazards, Hazard.NUOC_DANG, Hazard.MAC_KET)
    if Danger.BI_VUI in danger:
        _add(hazards, Hazard.SAT_LO, Hazard.MAC_KET)
    if Hazard.MAC_KET in hazards and _AMID_FLOOD.search(t_hz):
        _add(hazards, Hazard.NUOC_DANG)
    if (_CAPSIZED.search(orig) or _CAPSIZED_PLAIN.search(unaccented)) and not laid_up(t):
        _add(hazards, Hazard.NUOC_DANG, Hazard.MAC_KET)
    scenes = read_scenes(without_place(orig), t, _happening_now, hazards)
    if Scene.BI_DE in scenes:
        _add(hazards, Hazard.MAC_KET, Hazard.SAT_LO)
    if scenes & {Scene.LAT_GHE, Scene.TROI_VE}:
        _add(hazards, Hazard.NUOC_DANG, Hazard.MAC_KET)
    plain = plain_words(o_hz)
    if (
        _MEDICAL_ACCENTED.search(o_hz)
        or _FAINTED.search(o_hz)
        or unresponsive(o_hz)
        or _FAINTED_PLAIN.search(plain)
    ):
        _add(hazards, Hazard.CAP_CUU_Y_TE)
    if _SNAKEBITE.search(orig) or _SNAKEBITE_PLAIN.search(unaccented):
        _add(hazards, Hazard.CAP_CUU_Y_TE)
    vulnerable = [vu for vu, rx in VULNERABLE_PATTERNS.items() if rx.search(said_t)]
    if cannot_move(said, said_t):
        _add(vulnerable, Vulnerable.NAM_LIET)
    if _WEEDKILLER.search(orig) or _WEEDKILLER_PLAIN.search(unaccented) or _fumes_indoors(t_hz):
        _add(hazards, Hazard.CAP_CUU_Y_TE)
    if (_LABOUR_ACCENTED.search(orig) or _LABOUR_PLAIN.search(plain)) and "me tron con vuong" not in t:
        _add(hazards, Hazard.CAP_CUU_Y_TE)
        _add(vulnerable, Vulnerable.THAI_PHU)
    if _HEART.search(plain_words(_NOT_HEART.sub(" ", orig))):
        _add(vulnerable, Vulnerable.BENH_NEN)
    for age in ages(t):
        if age >= 60:
            _add(vulnerable, Vulnerable.NGUOI_GIA)
        elif 1 <= age < 16:
            _add(vulnerable, Vulnerable.TRE_EM)
    # thai phụ đau bụng giữa vùng nước: có thể chuyển dạ sớm hoặc biến chứng, cần cấp cứu
    if Vulnerable.THAI_PHU in vulnerable and _PREGNANT_PAIN.search(t_hz):
        _add(hazards, Hazard.CAP_CUU_Y_TE)
    if whole:
        still_open = seen.text if seen else without_settled(said)
        if Hazard.CAP_CUU_Y_TE in hazards and still_open != said:
            again, _ = _scan(normalize_for_match(still_open), still_open, whole=False)
            if Hazard.CAP_CUU_Y_TE not in again:
                hazards.remove(Hazard.CAP_CUU_Y_TE)
        if Hazard.CAP_CUU_Y_TE not in hazards and (
            read_medical(common_people(still_open)) == Medical.CO
            or (seen.supply if seen else read_supply(still_open)) == Supply.LIFE
        ):
            _add(hazards, Hazard.CAP_CUU_Y_TE)
    frail = bool((_CANNOT_SELF_EVACUATE | {Vulnerable.TRE_EM}) & set(vulnerable))
    if _AT_REFUGE.search(t_hz):
        _add(hazards, Hazard.NUOC_DANG, Hazard.MAC_KET)
    if _WAIST_DEEP.search(_ROAD_DEEP.sub(" ", t_hz)):
        _add(hazards, Hazard.NUOC_DANG)
        if frail:
            _add(hazards, Hazard.MAC_KET)
    if frail and _ON_FURNITURE.search(t_hz) and _OVER_KNEES.search(t_hz):
        _add(hazards, Hazard.NUOC_DANG, Hazard.MAC_KET)
    if frail and Hazard.NUOC_DANG in hazards and (_ON_FURNITURE.search(t_hz) or _CANNOT_CLIMB.search(t_hz)):
        _add(hazards, Hazard.MAC_KET)
    # trẻ sơ sinh đã bao hàm trẻ em — giữ cả hai cho bộ lọc giao diện
    if Vulnerable.TRE_SO_SINH in vulnerable and Vulnerable.TRE_EM in vulnerable:
        vulnerable.remove(Vulnerable.TRE_EM)
    return hazards, vulnerable


def _sheltering_upstairs(orig: str) -> bool:
    if not _FLOOR_WORD.search(orig):
        return False
    t = _BELONGINGS_UP.sub(" ", normalize_for_match(_NOT_UPSTAIRS.sub(" qqq ", orig)))
    if _NOT_FLOODED.search(t):
        return False
    return bool((_FLOOD_WORD.search(t) and _UPSTAIRS.search(t)) or _CARRIED_UPSTAIRS.search(t))


def _water_trend(t: str) -> WaterTrend:
    """Nước đang lên, đứng hay rút theo lời tin; câu sau cùng thắng khi nước rút rồi lên lại."""
    t = _AWAITING_FALL.sub(" ", t)
    for trend, rx in WATER_TREND:
        if (said := rx.search(t)) is None:
            continue
        if trend != WaterTrend.DANG_LEN and _RISES_AGAIN.search(_MAY_RISE.sub(" ", t[said.end() :])):
            return WaterTrend.DANG_LEN
        return trend
    return WaterTrend.KHONG_RO


def _life_danger(hazards: list[Hazard], vulnerable: list[Vulnerable]) -> bool:
    """Dấu hiệu mà luật tính mạng đọc: kẹt, cấp cứu, sập/sạt lở, hoặc người khó tự sơ tán ở trong nước."""
    if any(h in hazards for h in _LIFE_HAZARDS):
        return True
    return Hazard.NUOC_DANG in hazards and bool(_CANNOT_SELF_EVACUATE & set(vulnerable))


def _is_p1(hazards: list[Hazard]) -> bool:
    """Dấu hiệu đủ thành P1 trong ``triage/scoring.py``: cấp cứu, hoặc kẹt mà có nước lên hay sập, sạt lở."""
    return Hazard.CAP_CUU_Y_TE in hazards or (
        Hazard.MAC_KET in hazards and (Hazard.NUOC_DANG in hazards or Hazard.SAT_LO in hazards)
    )


def life_danger(text: str) -> bool:
    """Tin có dấu hiệu nguy hiểm tính mạng theo luật (F05 T022: chạy trước khi xếp sau tin gửi lặp)."""
    findings = analyse(text)
    return findings.life_threat_stated or _life_danger(findings.hazards, findings.vulnerable)


def _clauses(orig: str) -> list[str]:
    """Các vế của tin theo thứ tự (bản NFC chữ thường): cắt ở ranh giới câu rồi ở từ nối."""
    return [c for s in _SENTENCE_END.split(orig) for c in _CONTRAST.split(s) if c.strip()]


def _safe_text(orig: str) -> str:
    """Dạng gấp của tin đã bỏ các cụm không báo an toàn (``_NOT_SAFE``), để dò ``_SAFE``."""
    return _NOT_SAFE.sub(" qqq ", normalize_for_match(_NOT_SAFE_ACCENTED.sub(" qqq ", orig)))


def _says_done(t_safe: str) -> bool:
    return bool(_SAFE.search(t_safe) or closing_signals(t_safe))


def _done_clause(raw: str) -> bool:
    return _says_done(_safe_text(raw))


def _done_and_danger(raw: str) -> bool:
    # một nửa dấu hiệu cũng tính: "em bé mới sinh, | nước vào nhà hàng xóm đã an toàn hết rồi"
    return _done_clause(raw) and any(_scan(normalize_for_match(raw), raw))


def _clause_in_danger(raw: str) -> bool:
    """Riêng vế này có kể nguy hiểm tính mạng không, kể cả "trường ngập rồi, 20 học sinh còn trong lớp" (situation.py)."""
    return _life_danger(*_scan(normalize_for_match(raw), raw)) or read_shelter(raw) == Shelter.DA_NGAP


def _who_is_done(orig: str) -> tuple[bool, bool]:
    """Tin có từ nguy hiểm và có câu báo đã xong: (còn người khác đang gặp nạn, chắc chắn là cùng một ca đã xong).

    Tách tin theo câu, từ nối và dấu phẩy thành các vế báo đã xong và các vế còn lại."""
    parts = [
        p
        for s in _SENTENCE_END.split(orig)
        for c in _BEFORE_CONTRAST.split(s)
        for v in c.split(",")
        for p in (clauses_without_commas(v, _done_clause) if _done_and_danger(v) else [v])
        if p.strip()
    ]
    done = [_says_done(_safe_text(p)) for p in parts]
    closing = ". ".join(p for p, d in zip(parts, done, strict=True) if d)
    others = ". ".join(p for p, d in zip(parts, done, strict=True) if not d)
    if not closing:
        return False, False
    if any(h in _scan(normalize_for_match(closing), closing)[0] for h in _LIFE_HAZARDS):
        # nguy hiểm và câu báo xong nằm chung một vế, không có gì để tách
        return False, not others and closing_covers(
            closing, closing, max(people_counts(normalize_for_match(closing)), default=None)
        )
    if not _clause_in_danger(others):
        return False, True
    counts = [max(people_counts(normalize_for_match(x)), default=None) for x in (others, closing)]
    if someone_still_in_danger(others, closing, counts[0], counts[1]):
        return True, False
    after = ". ".join(p for p, d in list(zip(parts, done, strict=True))[done.index(True) :] if not d)
    in_danger_after = bool(after) and _clause_in_danger(after)
    return False, not in_danger_after and closing_covers(others, closing, counts[0])


def _safe_for_some_only(t_safe: str, asks_for_help: bool) -> bool:
    """Tin báo "đã an toàn" mà vẫn kêu cứu, còn người chưa được giúp, hoặc SAU đó mất liên lạc hay nước còn lên."""
    said = _SAFE.search(t_safe)
    after = t_safe[said.end() :] if said else ""
    return bool(
        asks_for_help
        or _STILL_WAITING.search(t_safe)
        or _CONTACT_LOST.search(after)
        or _RISING.search(_IF_RISING.sub(" ", after))
    )


def _danger_after_safe(orig: str) -> bool:
    """Có vế nào SAU vế báo "đã an toàn" đầu tiên còn báo nguy hiểm tính mạng hoặc nước đang lên không."""
    clauses = _clauses(orig)
    folded = [normalize_for_match(c) for c in clauses]
    first = next((k for k in range(len(clauses)) if _says_done(_safe_text(" ".join(clauses[: k + 1])))), 0)
    for c, t in zip(clauses[first + 1 :], folded[first + 1 :], strict=True):
        if _life_danger(*_scan(t, c)) or _RISING.search(_IF_RISING.sub(" ", t)):
            return True
    return False


@dataclass
class RuleFindings:
    hazards: list[Hazard] = field(default_factory=list)
    vulnerable: list[Vulnerable] = field(default_factory=list)
    people_count: int | None = None
    water_trend: WaterTrend = WaterTrend.KHONG_RO
    says_already_safe: bool = False
    sender_kind: SenderKind = SenderKind.KHONG_RO
    reporter_is_victim: bool | None = None
    # tin vừa báo "đã an toàn" vừa báo nguy hiểm tính mạng, không bao giờ là tin chỉ-an-toàn. Nguy hiểm ở câu/vế SAU câu
    # an toàn ("mẹ đã được cứu, còn bố vẫn kẹt"): says_already_safe=False, luật tính mạng đọc tin. Nguy hiểm ở TRƯỚC
    # ("hôm qua kẹt trên mái, giờ đã an toàn"): vẫn là tin đã an toàn nhưng không tự xếp P3, người trực gọi lại
    partly_safe: bool = False
    asks_for_help: bool = False  # "cứu với", "SOS", "khẩn cấp", "help"
    life_threat_stated: bool = False  # tin nói thẳng có người nguy hiểm tính mạng, sắp chết (life_threat.py)
    life_threat_unclear: bool = (
        False  # nhắc nguy hiểm tính mạng, hoặc kể cảnh nguy hiểm theo cách luật chưa biết
    )
    contact_lost: bool = False
    is_reshare: bool = False
    sheltering_upstairs: bool = False  # còn người trú trên gác, lầu, tra trong nhà ngập
    landslide_signs: bool = False  # vết nứt, đồi núi kêu, nước suối đục bất thường phía trên chỗ có người ở
    needs_care: bool = False  # cần thuốc, cần y tế, đang ốm (needs.py)
    needs_moving: bool = False  # người khó tự đi cần được đưa đi, chỗ đang ở không còn an toàn (needs.py)
    cut_off: bool = False  # có người ở đó và nước, sạt lở đã cắt đường ra (needs.py)
    at_shelter: bool = (
        False  # người trong tin đang ở điểm tránh trú, nước chưa vào hoặc còn tầng trên (situation.py)
    )
    general_notice: bool = False  # thông báo chung, không nêu người hay nhà nào đang cần giúp (situation.py)
    told_as_over: bool = (
        False  # từ nguy hiểm chỉ nằm trong câu kể chuyện đã xong, tin cũ, diễn tập (closed.py)
    )
    hits: list[str] = field(default_factory=list)


def people_counts(t: str) -> list[int]:
    """Các số người nêu trong văn bản đã chuẩn hóa (``normalize_for_match``), theo thứ tự nghe được."""
    found = {m.start(1): int(m.group(1)) for m in _COUNT.finditer(t)}
    found |= {m.start(3): int(m.group(3)) for m in _FAMILY.finditer(t)}
    found |= {m.start(1): _COUNT_WORDS[m.group(1)] for m in _COUNT_WORD.finditer(t)}
    return [found[at] for at in sorted(found) if 1 <= found[at] <= 500]


def ages(t: str) -> list[int]:
    """Các tuổi nêu trong văn bản đã chuẩn hóa, theo thứ tự nghe được."""
    found = {m.start(1): int(m.group(1)) for m in _AGE.finditer(t)}
    found |= {m.start(3): int(m.group(3)) for m in _AGE_SHORT.finditer(t)}
    return [found[at] for at in sorted(found)]


def _read_situation(f: RuleFindings, orig: str) -> None:
    """Điểm tránh trú và thông báo chung, sau khi mọi dấu hiệu về một người cụ thể đã đọc xong."""
    shelter = read_shelter(orig)
    if shelter == Shelter.DA_NGAP and f.water_trend != WaterTrend.DANG_RUT:
        # chỗ trú chung đã ngập mà không có tầng trên: cả nhóm không còn chỗ, phải đi ngay
        _add(f.hazards, Hazard.NUOC_DANG, Hazard.MAC_KET)
    elif shelter in (Shelter.NUOC_TOI_GAN, Shelter.CO_TANG_TREN):
        f.needs_moving = True
    someone = (
        f.asks_for_help
        or f.contact_lost
        or f.landslide_signs
        or Hazard.MAC_KET in f.hazards
        or Hazard.CAP_CUU_Y_TE in f.hazards
    )
    f.at_shelter = (
        shelter in (Shelter.AN_TOAN, Shelter.CO_TANG_TREN) and not someone and Hazard.SAT_LO not in f.hazards
    )
    if f.at_shelter and shelter == Shelter.AN_TOAN and f.water_trend == WaterTrend.DANG_LEN:
        f.water_trend = WaterTrend.KHONG_RO  # chỉ là "nghe nói nước lên lại"
    f.general_notice = (
        not someone
        and shelter == Shelter.KHONG
        and f.people_count is None
        and not (f.needs_care or f.cut_off or f.sheltering_upstairs)
        and not (f.vulnerable and _scan(normalize_for_match(told := without_advice(orig)), told)[1])
        and general_notice(orig, f.needs_moving)
    )
    if f.general_notice:
        f.needs_moving = False


def _read_done(f: RuleFindings, orig: str, t_safe: str) -> None:
    """Đặt ``says_already_safe`` và ``partly_safe`` sau khi mọi dấu hiệu khác đã đọc xong."""
    signals = closing_signals(t_safe)
    if f.life_threat_stated:
        # "mẹ em nguy kịch lúc nãy, giờ đã an toàn, nhưng ba em nguy hiểm tính mạng": câu an toàn không che người này
        f.partly_safe = bool(_SAFE.search(t_safe) or signals)
        return
    danger = _life_danger(f.hazards, f.vulnerable)
    still_needs = (
        f.asks_for_help
        or f.contact_lost
        or f.cut_off
        or f.needs_moving
        or f.sheltering_upstairs
        or f.landslide_signs
        or f.water_trend == WaterTrend.DANG_LEN
        or bool(_STILL_WAITING.search(t_safe))
    )
    # "4 người đã lên gác, chưa cần cứu ngay": chưa xin cứu là lời hẹn, không phải đã an toàn (S5-0005)
    upstairs = f.sheltering_upstairs and _UPSTAIRS.search(_THINGS_UP.sub(" ", t_safe))
    safe = _SAFE.search(_NOT_YET.sub(" qqq ", t_safe) if upstairs else t_safe)
    # Một dấu hiệu "đã xong" kiểu mới (closed.py) chỉ đủ khi tin không kể nguy hiểm hay việc còn chờ. Có từ nguy hiểm thì cần
    # hai loại khác nhau ("đã cáng xuống thuyền" và "quay đầu nhường ca khác"), không thì giữ mức cao.
    f.says_already_safe = bool(safe or (signals and not danger and not still_needs) or len(signals) >= 2)
    if not f.says_already_safe:
        return
    other_in_danger, same_case_done = _who_is_done(orig) if danger else (False, False)
    if other_in_danger or _danger_after_safe(orig):
        # "mẹ đã được cứu, còn bố vẫn kẹt": người khác đã an toàn, người trong tin vẫn nguy hiểm
        f.says_already_safe, f.partly_safe = False, True
    elif _safe_for_some_only(t_safe, f.asks_for_help):
        f.partly_safe = True
    elif danger:
        # "hôm qua kẹt trên mái, giờ đã an toàn": người trực gọi lại, trừ khi hai loại dấu hiệu cùng nói một ca đã xong
        f.partly_safe = len(signals) < 2 or not same_case_done


@folding_each_text_once()
def analyse(text: str) -> RuleFindings:
    first = _analyse(text)
    if _is_p1(first.hazards) or (broken := with_guessed_breaks(text)) == text:
        return first
    # tin viết liền không dấu câu: đọc lại với dấu ngắt đoán. Chỗ ngắt là đoán nên lượt này không tự xếp P1, chỉ đưa người đọc
    second = _analyse(broken)
    if _is_p1(second.hazards) and not second.says_already_safe:
        first.life_threat_unclear, first.told_as_over = True, False
        first.hits.append("doc_lai:khong_dau_cau")
    return first


def _analyse(text: str) -> RuleFindings:
    # F20: chú thích của tổng đài không phải lời người gọi; câu hỏi của tổng đài viên chỉ tính khi người gọi xác nhận
    text = read_turns(strip_call_annotations(text))
    text = _BLANKS.sub(
        " ", usual_breaks(unicodedata.normalize("NFC", text))
    )  # hai dấu cách, dấu cách cứng: nhiều mẫu chỉ nhận đúng một dấu cách
    text, unread_glued = spell_out(unicodedata.normalize("NFC", text))
    text = usual_order(text)
    text = lying_outside(_NO_NGHE_TINH.sub("không", text))
    text = _NO_THEN_THERE_IS.sub(r"\1 qqq\2", text)
    text = _SWEPT_THINGS.sub(r"\1thau", _GRANDFATHER_IN_HUE.sub("ông", text))
    text = _FOUND_ALIVE.sub(r"\1bình an", _NUOC_IN_DIALECT.sub("nước", text))
    whole = _nfc_lower(text)
    t_whole = normalize_for_match(text)
    # câu kể chuyện đã xong, tin cũ, tin đồn, diễn tập, lời mời giúp: không phải nguy hiểm của lúc này
    orig = open_part(whole)
    recent = without_long_ago(orig)
    if recent != orig:
        orig = recent
    t = t_whole if orig == whole else normalize_for_match(orig)
    seen = _read_open(orig, whole)
    hazards, vulnerable = _scan(t, orig, seen=seen)
    f = RuleFindings(hazards=hazards, vulnerable=vulnerable)
    f.told_as_over = (
        orig != whole and _life_danger(*_scan(t_whole, whole)) and not _life_danger(hazards, vulnerable)
    )
    f.hits = [f"hazard:{h.value}" for h in hazards] + [f"vulnerable:{v.value}" for v in vulnerable]

    f.people_count = max((*people_counts(t), stated_total(orig) or 0), default=0) or None

    f.water_trend = _water_trend(
        normalize_for_match(_TILL_MAI.sub(_drop_till_tomorrow, _TOMORROW.sub(" qqq ", orig)))
        if "mai" in orig
        else t
    )
    if f.water_trend == WaterTrend.KHONG_RO and _WAIST_DEEP.search(_ROAD_DEEP.sub(" ", t)):
        f.water_trend = (
            WaterTrend.DANG_LEN
        )  # "nước ngang bụng", "tới thắt lưng" cũng như "tới bụng" trong WATER_TREND
    # câu hỏi của tổng đài viên "có ai cần cấp cứu không" không phải lời kêu cứu
    t_help = _ASKED.sub(" ", normalize_for_match(_NOT_CUU.sub(" ", orig)))
    f.asks_for_help = bool(_CALL_RESCUE.search(t_help) or _HELP.search(_NOT_HELP.sub(" ", t_help)))
    if unread_glued:  # chữ dính có cụm kêu cứu mà không tách chắc được: người trực đọc
        f.asks_for_help = True
        f.hits.append("chu_dinh:keu_cuu")
    known = common_people(orig)
    threat = life_threat(known)
    f.life_threat_stated, f.life_threat_unclear = threat == LifeThreat.CO, threat == LifeThreat.CHUA_RO
    t_safe = _safe_text(orig)
    rel, vic = bool(_RELATIVE.search(t)), bool(_VICTIM.search(t))
    if rel and not vic:
        f.sender_kind, f.reporter_is_victim = SenderKind.NGUOI_THAN, False
    elif vic and not rel:
        f.sender_kind, f.reporter_is_victim = SenderKind.NAN_NHAN, True
    big_water = bool(_BIG_WATER.search(t))
    f.contact_lost = bool(_CONTACT_LOST.search(t) or (big_water and _NOT_BACK.search(t)))
    if f.contact_lost and big_water and f.water_trend != WaterTrend.DANG_RUT:
        _add(f.hazards, Hazard.NUOC_DANG)
    f.is_reshare = bool(_RESHARE.search(t_whole))
    f.sheltering_upstairs = f.water_trend != WaterTrend.DANG_RUT and _sheltering_upstairs(orig)
    f.landslide_signs = landslide_signs(orig)
    needs = read_needs(orig, f.vulnerable)
    # đọc cả phần đã bị coi là xong chuyện: bỏ nhầm vế báo hết thuốc thì vẫn còn sàn P2
    short = seen.supply != Supply.NONE or (seen.text != orig and read_supply(orig) != Supply.NONE)
    f.needs_care, f.needs_moving, f.cut_off = needs.care or short, needs.moving, needs.cut_off
    _read_situation(f, orig)
    _read_done(f, orig, t_safe)
    if (
        not f.life_threat_stated
        and not f.says_already_safe
        and not _is_p1(f.hazards)  # đã là P1 thì khỏi dò cảnh kể dở
        and half_told(known, t if known == orig else normalize_for_match(known), _happening_now)
    ):
        f.life_threat_unclear = True
        f.hits.append("canh:ke_do")
    if seen.supply == Supply.UNSURE and not f.life_threat_stated and not _is_p1(f.hazards):
        f.life_threat_unclear = True
        f.hits.append("thuoc:chua_ro")
    still_open, danger = seen.text, seen.danger_open
    fire = danger & {Danger.CHAY_CO_NGUOI, Danger.CHAY}
    if Danger.CHAY_CO_NGUOI in fire and f.says_already_safe:
        # "đã đưa ra 7 người, còn mẹ già trên gác xép": người đã ra không che người còn trong đám cháy
        f.says_already_safe, f.partly_safe = False, True
    if fire and not f.says_already_safe:
        # cháy là việc của 114, nhưng tin đã tới bàn trực thì không được nằm ở P3
        f.life_threat_stated = f.life_threat_stated or Danger.CHAY_CO_NGUOI in fire
        f.life_threat_unclear = not f.life_threat_stated
        f.hits.extend(f"canh:{d.value}" for d in fire)
    if (
        not (f.life_threat_stated or f.life_threat_unclear or f.says_already_safe or f.told_as_over)
        and not _is_p1(f.hazards)
        and (
            (read_medical(common_people(still_open)) == Medical.CHUA_RO and not f.needs_care)
            or Danger.CON_NGUOI_KHONG_RO in danger
            or (
                not (f.hazards or f.asks_for_help or _reads_as_something(f))
                and something_happened(common_people(still_open))
            )
        )
    ):
        f.life_threat_unclear = True
        f.hits.append("y_te:chua_ro")
    if (
        not (f.life_threat_stated or f.life_threat_unclear or f.says_already_safe or f.told_as_over)
        and not _is_p1(f.hazards)
        and seen.text != orig
        and doubtful(_without_figures(orig))
    ):
        # luật bỏ vế đã gạt một người có dấu hiệu nặng mà lý do bỏ không chắc: để người trực đọc
        f.life_threat_unclear = True
        f.hits.append("bo_qua:khong_chac")
    if not f.hazards:
        f.hazards.append(Hazard.KHAC)
    return f


def _reads_as_something(f: RuleFindings) -> bool:
    """Tin đã có một dấu hiệu khác để xếp mức: không cần lưới "có người bị một chuyện chưa rõ"."""
    return (
        f.needs_care
        or f.needs_moving
        or f.cut_off
        or f.sheltering_upstairs
        or f.landslide_signs
        or f.at_shelter
        or f.general_notice
    )


def _add[T](items: list[T], *new: T) -> None:
    for x in new:
        if x not in items:
            items.append(x)
