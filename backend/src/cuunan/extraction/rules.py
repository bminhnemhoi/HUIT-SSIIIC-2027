"""Bộ trích xuất bằng QUY TẮC: chạy không cần mạng, không cần mô hình, kết quả tất định.

Vai trò: (1) phương án dự phòng khi LLM lỗi/không có (chế độ OFFLINE tối thiểu); (2) đường cơ
sở để đo LLM có thật sự tốt hơn không (eval/); (3) lưới an toàn — dấu hiệu nguy hiểm tính mạng
mà quy tắc bắt được thì luôn được hợp nhất vào kết quả LLM (không để LLM "bỏ sót" trẻ sơ sinh).
Mọi mẫu chạy trên dạng đã gấp (không dấu, chữ thường, đã giải teencode), trừ vài mẫu cần dấu để khỏi nhầm
("tới cổ" và "tôi có" cùng dạng gấp "toi co"): các mẫu đó chạy trên bản gốc NFC chữ thường (``_DIACRITIC_*``).
Có thêm một bộ từ tiếng Anh tối thiểu (trapped, injured, newborn...) cho tin của người nước ngoài hoặc người
gõ tiếng Anh; bộ từ này chỉ THÊM dấu hiệu nguy hiểm, không có từ "đã an toàn" tiếng Anh (không làm hạ mức).
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field

from cuunan.domain.enums import Hazard, SenderKind, Vulnerable, WaterTrend
from cuunan.nlp.normalize import normalize_for_match, strip_invisible


def _rx(*patterns: str) -> re.Pattern[str]:
    return re.compile("|".join(rf"(?:{p})" for p in patterns))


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
        r"\b(tren|len|leo len|treo len|ngoi tren|dung tren) (mai|noc)\b",  # leo lên mái là vì nước
        r"\b(bam|om|du) (vao |lay )?(cay|cot|than cay|canh cay|mai|noc)\b",
        # tiếng Anh
        r"\bflood(ed|ing|s)?\b",
        r"\b(water|flood)( \w+){0,2} (rising|coming up|getting higher)\b",
        r"\brising water\b",
        r"\bon( \w+)? roof(top)?\b",
    ),
    Hazard.MAC_KET: _rx(
        r"\bmac ket\b",
        r"\bket (lai|tren|trong|o|ben trong|duoi|ben duoi)\b",
        r"\bbi ket\b",
        # trên MÁI/NÓC/CÂY là phơi ra ngoài nước; trên GÁC/LẦU là chỗ trú trong nhà — không tính kẹt
        r"\b(tren|len|leo len|treo len|ngoi tren|dung tren) (mai|noc|cay)\b",
        r"\b(toi|den|ngap|qua|ngap toi|ngap den|len toi) (mai|noc)\b",
        r"\b(bam|om|du) (vao |lay )?(cay|cot|than cay|canh cay)\b",
        r"\bkhong (ra|thoat|chay) (duoc|ra duoc|kip)\b",
        r"\bkhong (the )?(ra ngoai|thoat ra|di ra) duoc\b",
        r"\bchay( \w+){0,4} khong kip\b",
        r"\bco lap\b",
        r"\bchia cat\b",
        r"\bkhong co (ghe|thuyen|xuong)\b",
        # nước tới ngực thì không lội ra được, như tới mái ("tới cổ", "quá đầu" cần dấu: xem _DIACRITIC_DEEP)
        r"\b(toi|den|ngang|ngap|qua) nguc\b",
        # NGƯỜI bị nước cuốn: ở trong dòng nước, như "bám cây". Phải có chủ ngữ là người: "ghe tui bị nước cuốn
        # mất" (S1-0046), "con bò", "xe của em" không phải người kẹt; "nước cuồn cuộn" cũng gấp thành "cuon".
        r"(?<!cua )(?<!con )\b(nguoi|ong|ba|anh|chi|em|chau|con|em be|be nho|dua nho|dua be|me|bo|cha|vo|chong"
        r"|thang)( (toi|em|tui|minh|noi|ngoai|nho|gai|trai|lon|be|ta))* (bi )?(nuoc|lu|dong nuoc) cuon\b(?! cuon)",
        r"\bmat tich\b",
        r"\bchua tim thay\b",
        r"\bbi (de|vui|chon vui)\b(?! (nghi|xuat|cap|bai))",  # bị đè, bị vùi
        # tiếng Anh
        r"\b(trapped|stuck|stranded)\b",
        r"\b(cannot|can not|cant|can toi) (get|go) out\b",
        r"\bon( \w+)? roof(top)?\b",
        r"\b(swept away|missing)\b",
    ),
    Hazard.SAT_LO: _rx(
        # sạt lở chỉ chặn đường là cô lập, không phải tai nạn tại chỗ
        r"\bsat lo\b(?! (duong|chan duong|quoc lo|tuyen|ta luy))",
        r"\blo dat\b",
        r"\bsut lun\b",
        r"\bdat da (tran|do)\b",
        r"\bnut (nha|tuong|dat)\b",
        r"\bvui lap\b",
        r"\b(dat|da|doi|nui|ta luy)( \w+){0,3} (sat|lo|sut|do) (xuong|vao|lap|de)\b",
        r"\bvui (\w+ ){0,2}(nha|nguoi)\b",
        r"\bsup\b",
        r"\b(sap|do) (nha|vach|tuong|mai)\b",
        r"\b(nha|vach|tuong)( \w+){0,2} (sap|do) (roi|xuong|mot|het|1)\b",
        # "nhà (tôi) bị sập/đổ"; "đã sập" cần dấu ("đã sắp ngập" cùng dạng gấp): xem _DIACRITIC_COLLAPSE
        r"\b(nha|vach|tuong|mai|tran)( \w+){0,2} bi (sap|do)\b",
        r"\b(house|roof|wall)( \w+){0,2} (collapsed|fell)\b",
        r"\blandslide\b",
    ),
    Hazard.CAP_CUU_Y_TE: _rx(
        r"\bcap cuu\b",
        r"\bbi thuong\b",
        r"\b(chay|ra|mat) mau\b",
        r"\bbang huyet\b",
        r"\bkho tho\b",
        r"\bnoi khong ra hoi\b",
        r"\b(ngat|bat tinh|co giat|lim)\b",
        r"\bsot cao\b",
        r"\bchuyen da\b",
        r"\bdau (bung )?(de|sanh|sinh)\b",
        r"\bvo oi\b",
        r"\b(vua|moi|dang|nghi la|hinh nhu) (bi )?(dau tim|dot quy|tai bien|nhoi mau)\b",
        r"\bgay (chan|tay|xuong)\b",
        r"\bhet thuoc\b",
        r"\b(lo|bo|tre) (lich )?(loc mau|chay than)\b",
        r"\bsap (sinh|sanh)\b",
        r"\b(duoi nuoc|chet duoi|sac nuoc)\b",  # "ngạt nước" đã nằm trong "ngat"
        # tiếng Anh
        r"\b(injured|injury|bleeding|unconscious|fainted|drown(ing|ed|s)?|heart attack|seizure)\b",
        r"\b(not breathing|(cannot|can not|cant|can toi) breathe|broken (leg|arm|bone))\b",
        r"\b(in labou?r|water broke|waters broke)\b",
    ),
    Hazard.THIEU_NHU_YEU_PHAM: _rx(
        r"\bhet (do an|gao|nuoc uong|sua|luong thuc|thuc an|mi)\b",
        r"\b(thieu|can|xin) (\w+ ){0,3}(do an|nuoc uong|nuoc sach|mi tom|mi|gao|sua|luong thuc|nhu yeu pham|thuc pham|do kho|chan|mung|man|ao am|nen|den pin)\b",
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
        r"\b(be|em be|chau|con|tre)( nho)? (\d+([.,]\d+)?|ruoi|mot|hai|ba) (thang|tuan|ngay)( tuoi)?\b",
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
        r"\b(ba|ong|cu) (gia|lon tuoi|cao tuoi)\b",
        r"\b(ba|ong) (noi|ngoai|cu|co)\b",
        r"\bcu (ong|ba)\b",
        r"\b(ong ba|bo me) (gia|lon tuoi|yeu)\b",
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
        r"\bpregnant\b",
    ),
    Vulnerable.KHUYET_TAT: _rx(
        r"\bkhuyet tat\b",
        r"\btat nguyen\b",
        r"\bxe lan\b",
        # "mù" — KHÔNG khớp "bà mụ" (cùng dạng gấp "mu")
        r"\bmu (mat|loa|hai mat)\b",
        r"\bkhiem thi\b",
        r"\b(diec|cam diec)\b",
        r"\bthieu nang\b",
        r"\bbai nao\b",
        r"\b(wheelchair|disabled|disability|blind|deaf)\b",
    ),
    Vulnerable.BENH_NEN: _rx(
        r"\bbenh nen\b",
        r"\b(benh )?tim( mach)?\b(?! (duoc|thay|kiem|cho|giup|nguoi))",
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
        r"\bnam mot cho\b",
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
    r"\b(moi nguoi|ca nha|ai cung|nha toi|nha em)( \w+){0,3} (deu )?(khoe|on|an toan|khong sao)\b",
    r"\bchua can cuu\b",
    r"\bda lien lac duoc\b",
)

_CONTACT_LOST = _rx(
    r"\b(mat|khong|chua|chua the) lien lac( duoc)?\b",
    r"\b(goi|dien)( ve)?( hoai| mai| nhieu lan| ca dem)? (khong|chua) (duoc|ai bat|bat may|nghe|lien lac)\b",
    r"\bkhong (ai )?bat may\b",
    r"\bthue bao\b",
    r"\bluc duoc luc khong\b",
)
# Tin chia sẻ lại / lan truyền: người gửi không ở hiện trường, không phải người thân trực tiếp
_RESHARE = _rx(
    r"\bshare (manh|giup|gium|di|cho|nhieu|lien)\b",
    r"\b(chia se|dang|share) lai\b",
    r"\b(xem|coi) (video|clip|anh|hinh)\b",
    r"\b(video|clip|anh|hinh) nay\b",
    r"\bai biet o dau\b",
    r"\bsuu tam\b",
)
# Phủ định và giả định: "không ai bị thương", "lỡ đêm nay chuyển dạ" — không phải nguy hiểm hiện tại
_NEGATED = re.compile(
    r"\b(khong|chua|chang)( co)?( ai| nguoi nao| nguoi| ghi nhan( ai| nguoi( nao)?)?)?( bi)? "
    r"(thuong|chay mau|kho tho|ngat|bat tinh|sot|mac ket|ket|duoi nuoc|chet duoi)\b"
)
_HEDGED = re.compile(r"\b(lo|neu|phong khi|so|nhu)( \w+){0,3} (chuyen da|sanh|sinh|vo oi)\b")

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
_DIACRITIC_DEEP = re.compile(
    r"\b(?:nước|ngập)(?:\s+(?:đã|đang|lên|dâng|ngập|vô|vào|rồi))*\s+(?:tới|đến|ngang|quá|qua|lên)\s+(?:cổ|đầu)\b"
    r"|\bngập\s+(?:cổ|đầu)\b"
)
# "nhà đã sập/đổ": dạng gấp "da sap" cũng là "đã sắp (ngập)", "da do" cũng là "đã đỡ (hơn)"
_DIACRITIC_COLLAPSE = re.compile(r"\b(?:nhà|vách|tường|mái|trần)(?:\s+\w+){0,2}\s+đã\s+(?:sập|đổ)\b")

# Vế sau từ nối đối lập: "hàng xóm đã an toàn NHƯNG nhà tôi còn 3 người trên mái". "nhung" cũng là "những"; đọc
# nhầm chỉ làm xét thêm một vế, không bao giờ làm hạ mức.
_CONTRAST = re.compile(r"\b(?:nhung|tuy nhien|rieng|ma con|but|however)\b")
_LIFE_HAZARDS = (Hazard.MAC_KET, Hazard.CAP_CUU_Y_TE, Hazard.SAT_LO)
_RISING = WATER_TREND[-1][1]

# Lời kêu cứu. "cứu" trong "cứu trợ", "đã được cứu", "đội cứu hộ", "không cần cứu" không phải lời kêu cứu;
# "không gấp lắm" ngược nghĩa với "gấp lắm".
_HELP = _rx(
    r"\bsos\b",
    r"\bcu+u+\b",
    r"\bkhan cap\b",
    r"\bgap lam\b",
    r"\b(help|rescue|emergency|mayday)\b",
)
_NOT_HELP = _rx(
    r"\bcuu tro\b",
    r"\b(da|duoc|vua|moi) (duoc )?cuu\b",
    r"\b(khong|chua) (can )?(cuu|ho tro|giup)( nua)?\b",
    r"\b(khong|chua) (gap|khan cap)( lam| qua)?\b",
    r"\b(doi|luc luong|nhom|xe|tau|ca no) cuu (ho|nan|thuong)\b",
    r"\bcuu ho cuu nan\b",
    r"\bnghien cuu\b",
)
_PREGNANT_PAIN = re.compile(r"(?<!khong )(?<!chua )(?<!het )\bdau bung\b")


def _nfc_lower(text: str) -> str:
    return unicodedata.normalize("NFC", strip_invisible(text)).lower()


def _danger_after_contrast(t: str) -> bool:
    """Có vế nào sau từ nối đối lập còn báo nguy hiểm tính mạng hoặc nước đang lên không."""
    for clause in _CONTRAST.split(t)[1:]:
        c = _HEDGED.sub(" ", _NEGATED.sub(" ", clause))
        if any(HAZARD_PATTERNS[h].search(c) for h in _LIFE_HAZARDS) or _RISING.search(clause):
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
    # tin có câu "đã an toàn" nhưng vế sau từ nối đối lập vẫn báo nguy hiểm: không tính là tin đã an toàn
    partly_safe: bool = False
    asks_for_help: bool = False  # "cứu với", "SOS", "khẩn cấp", "help"
    contact_lost: bool = False
    is_reshare: bool = False
    hits: list[str] = field(default_factory=list)


def analyse(text: str) -> RuleFindings:
    t = normalize_for_match(text)
    orig = _nfc_lower(text)
    f = RuleFindings()
    t_hz = _HEDGED.sub(" ", _NEGATED.sub(" ", t))
    for hz, rx in HAZARD_PATTERNS.items():
        if rx.search(t_hz):
            f.hazards.append(hz)
            f.hits.append(f"hazard:{hz.value}")
    if _DIACRITIC_DEEP.search(orig):
        _add_hazard(f, Hazard.NUOC_DANG)
        _add_hazard(f, Hazard.MAC_KET)
    if _DIACRITIC_COLLAPSE.search(orig):
        _add_hazard(f, Hazard.SAT_LO)
    for vu, rx in VULNERABLE_PATTERNS.items():
        if rx.search(t):
            f.vulnerable.append(vu)
            f.hits.append(f"vulnerable:{vu.value}")
    ages = [int(m.group(1)) for m in _AGE.finditer(t)]
    ages += [int(m.group(3)) for m in _AGE_SHORT.finditer(t)]
    for age in ages:
        if age >= 60 and Vulnerable.NGUOI_GIA not in f.vulnerable:
            f.vulnerable.append(Vulnerable.NGUOI_GIA)
        elif 1 <= age < 16 and Vulnerable.TRE_EM not in f.vulnerable:
            f.vulnerable.append(Vulnerable.TRE_EM)
    # thai phụ đau bụng giữa vùng nước: có thể chuyển dạ sớm hoặc biến chứng, cần cấp cứu
    if Vulnerable.THAI_PHU in f.vulnerable and _PREGNANT_PAIN.search(t_hz):
        _add_hazard(f, Hazard.CAP_CUU_Y_TE)
    # trẻ sơ sinh đã bao hàm trẻ em — giữ cả hai cho bộ lọc giao diện
    if Vulnerable.TRE_SO_SINH in f.vulnerable and Vulnerable.TRE_EM in f.vulnerable:
        f.vulnerable.remove(Vulnerable.TRE_EM)

    counts = [int(m.group(1)) for m in _COUNT.finditer(t)]
    counts += [int(m.group(3)) for m in _FAMILY.finditer(t)]
    counts += [_COUNT_WORDS[m.group(1)] for m in _COUNT_WORD.finditer(t)]
    counts = [c for c in counts if 1 <= c <= 500]
    if counts:
        f.people_count = max(counts)

    for trend, rx in WATER_TREND:
        if rx.search(t):
            f.water_trend = trend
            break
    f.says_already_safe = bool(_SAFE.search(t))
    if f.says_already_safe and _danger_after_contrast(t):
        # "mẹ đã được cứu, nhưng bố vẫn còn kẹt": người khác đã an toàn, người trong tin vẫn nguy hiểm
        f.says_already_safe, f.partly_safe = False, True
    rel, vic = bool(_RELATIVE.search(t)), bool(_VICTIM.search(t))
    if rel and not vic:
        f.sender_kind, f.reporter_is_victim = SenderKind.NGUOI_THAN, False
    elif vic and not rel:
        f.sender_kind, f.reporter_is_victim = SenderKind.NAN_NHAN, True
    f.asks_for_help = bool(_HELP.search(_NOT_HELP.sub(" ", t)))
    f.contact_lost = bool(_CONTACT_LOST.search(t))
    f.is_reshare = bool(_RESHARE.search(t))
    if not f.hazards:
        f.hazards.append(Hazard.KHAC)
    return f


def _add_hazard(f: RuleFindings, hz: Hazard) -> None:
    if hz not in f.hazards:
        f.hazards.append(hz)
        f.hits.append(f"hazard:{hz.value}")
