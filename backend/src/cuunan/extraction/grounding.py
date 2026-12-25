"""Căn cứ trong tin cho giá trị chỉ do mô hình đọc ra (F07 AC-F07-21, AC-F07-22; F18 T062).

Lời nhắc yêu cầu mô hình chỉ trích điều tin NÓI RA, nhưng mô hình nhỏ vẫn bịa: ``qwen3:1.7b`` gắn "trẻ sơ sinh" cho 76/77
tin S1, kể cả tin không nhắc trẻ con. Ở đây mỗi nhóm có một bộ từ RỘNG, rộng hơn nhiều bộ từ của luật: tin không có từ
nào trong đó thì không thể đang nói tới nhóm ấy. Thiếu căn cứ không chứng minh là sai (cách nói lạ, gõ sai), nên kết quả
chỉ dùng để đánh dấu và để chuyển cho người xem, không dùng để kết luận là không có nguy hiểm.
"""

from __future__ import annotations

import re
from collections.abc import Iterable

from cuunan.domain.enums import Hazard, Vulnerable, WaterTrend
from cuunan.extraction.rules import RuleFindings
from cuunan.nlp.normalize import fold_words, normalize_for_match, to_nfc_clean


def _any(words: str) -> re.Pattern[str]:
    return re.compile(rf"\b(?:{words})\b")


# Chạy trên dạng gấp (không dấu, đã giải teencode), như luật.
_ANCHORS: dict[str, re.Pattern[str]] = {
    f"vulnerable:{Vulnerable.TRE_SO_SINH}": _any(
        # phải có dấu hiệu dưới 12 tháng: "2 đứa nhỏ" là trẻ em, không phải trẻ sơ sinh; "bầu 7 tháng" là thai phụ
        r"so sinh|sinh|sanh|duoi (?:1|mot) tuoi|(?<!bau )\d+(?:[.,]\d+)? (?:thang|tuan|ngay)(?: ruoi)? tuoi"
        r"|(?<!bau )\d+ thang(?! \d)|thang ruoi|o cu|sua|bim|bu|con do|tron con vuong|newborn|infants?|bab(?:y|ies)|(?:months?|weeks?) old"
    ),
    f"vulnerable:{Vulnerable.TRE_EM}": _any(
        r"be|tre|nhoc|dua|chau|con|em|tuoi|hoc sinh|bab(?:y|ies)|child|children|kids?|boys?|girls?|toddlers?|son|daughter"
    ),
    f"vulnerable:{Vulnerable.NGUOI_GIA}": _any(
        r"gia|cu|ong|ba|noi|ngoai|tuoi|bo me|cha me|me|old|elderly|senior|grand\w*"
    ),
    f"vulnerable:{Vulnerable.THAI_PHU}": _any(
        r"bau|thai|sinh|sanh|chuyen da|vo oi|san phu|tron con vuong|pregnant|labou?r|birth"
    ),
    f"vulnerable:{Vulnerable.KHUYET_TAT}": _any(
        r"tat|mu|diec|cam|xe lan|khiem|nang|nao|liet|chan|tay|wheelchair|disab\w*|blind|deaf"
    ),
    f"vulnerable:{Vulnerable.BENH_NEN}": _any(
        r"benh|thuoc|tim|huyet ap|tieu duong|duong huyet|than|mau|hen|suyen|ung thu|kinh|dot quy|tai bien|insulin"
        r"|sick|ill|illness|disease|medic\w*|diabet\w*|heart"
    ),
    f"vulnerable:{Vulnerable.NAM_LIET}": _any(
        r"liet|nam mot cho|nam yen|nam giuong|nam tai cho|khong (?:\w+ )?(?:di|day|dung|ngoi|nhuc nhich)|xe lan|yeu"
        r"|paraly\w*|bed\w*|walk|move"
    ),
    f"hazards:{Hazard.NUOC_DANG}": _any(
        r"nuoc|ngap|lu|lut|song|suoi|mua|trieu|mai|noc|ghe|thuyen|flood\w*|water|rain\w*|river|boat"
    ),
    f"hazards:{Hazard.MAC_KET}": _any(
        r"ket|mai|noc|cay|gac|lau|tang|gieng|co lap|chia cat|bao vay|bao quanh|cuon|troi|mat tich|ghe|thuyen|xuong"
        r"|khong (?:\w+ ){0,2}(?:ra|di|thoat|chay|xuong|qua|roi|toi)|trapped|stuck|stranded|roof\w*|swept|missing|out"
    ),
    f"hazards:{Hazard.SAT_LO}": _any(
        r"sat|lo|sap|nut|vui|sut|sup|lun|nui|doi|dat da|dat do|ta luy|landslides?|collaps\w*|mud\w*|buried"
    ),
    f"hazards:{Hazard.CAP_CUU_Y_TE}": _any(
        r"cap cuu|thuong|mau|tho|ngat|benh|sot|dau|gay|thuoc|giat|lim|sinh|sanh|chuyen da|vo oi|y te|bac si|duoi|yeu"
        r"|hospital|doctor|injur\w*|bleed\w*|breath\w*|unconscious|pain|drown\w*|medic\w*|labou?r"
    ),
    f"water_trend:{WaterTrend.DANG_LEN}": _any(
        r"len|dang|ngap|toi|den|cao|sau|them|tran|xiet|ris(?:e|es|ing)|higher|deeper"
    ),
    "contact_lost:true": _any(
        r"lien lac|goi|dien|may|song|nghe|pin|tin|tin tuc|phone|contact|call\w*|reach\w*|answer\w*"
    ),
}
# Số người: một con số đếm người, bằng chữ số hay bằng chữ, hoặc cách gọi đã là một nhóm ("vợ chồng", "mẹ con"). Số nhà,
# số thôn, tuổi, giờ, mét không phải số người. "Ba em" là cha em nên "ba", "năm" chỉ tính khi đứng trước từ đếm người.
_NUMBER = r"(?:\d{1,3}|mot|hai|ba|bon|tu|nam|sau|bay|tam|chin|muoi|chuc|tram|vai|may|nhieu)"
_COUNTED = r"(?:nguoi|mang|dua|khach|hanh khach|hoc sinh|cong nhan|nhan khau|khau|thanh vien|be|tre|cu|me con|cha con|bo con|ba chau|ong chau|anh em|chi em)"
_NOT_A_COUNT = (
    r"(?<!thon )(?<!xom )(?<!ap )(?<!to )(?<!khu )(?<!pho )(?<!kp )(?<!so )(?<!duong )(?<!hem )(?<!ngo )(?<!kiet )(?<!quan )(?<!phuong )"
    r"(?<!km )(?<!tang )(?<!lau )(?<!ngay )(?<!luc )(?<!thang )(?<!cap )(?<!gio )(?<!nam )(?<!den )"
)
_UNIT = r"(?:tuoi|thang|tuan|ngay|gio|phut|tieng|h|met|m|cm|km|cay|lit|kg|ky|do|trieu|nghin|ngan|dong|k|can|phong|tang|lan|con|bao|thung|goi|chiec|cai|xe|ghe)"
_PEOPLE_COUNTED = re.compile(
    rf"\b{_NUMBER}(?: \w+)? {_COUNTED}\b|\b(?:mot|hai|bon|sau|bay|tam|chin|muoi|vai|may) (?:em|con|chau|ong|ba|anh|chi|co|chu)\b"
    rf"|{_NOT_A_COUNT}(?<![\d.,/])\b\d{{1,3}}\b(?![.,/]?\d)(?! {_UNIT}\b)"
    r"|\b(?:vo chong|me con|cha con|bo con|ong ba|ba me|bo me|cha me|ba chau|ong chau|ca hai|ca ba|mot minh)\b"
    r"|\b(?:two|three|four|five|six|seven|eight|nine|ten|dozen|couple|both of|alone)\b"
)
_BIRTH = re.compile(r"\bđẻ\b")  # dạng gấp trùng "để": chỉ nhận khi gõ có dấu


def ungrounded(
    vulnerable: Iterable[Vulnerable],
    hazards: Iterable[Hazard],
    water_trend: WaterTrend,
    contact_lost: bool,
    rules: RuleFindings,
    text: str,
    *,
    people_count: int | None = None,
) -> tuple[str, ...]:
    """Các giá trị ``trường:giá trị`` của mô hình mà luật không thấy VÀ tin không có từ nào làm căn cứ.

    ``people_count`` (F18 T062): luật không đếm được ai mà tin cũng không có con số nào đếm người thì số đó do mô hình nghĩ
    ra. Số 1 không đánh dấu: người gửi tự nhắn "tôi đang kẹt" là một người."""
    claims = [f"vulnerable:{v}" for v in vulnerable if v not in rules.vulnerable]
    claims += [f"hazards:{h}" for h in hazards if h not in rules.hazards]
    if water_trend != rules.water_trend:
        claims.append(f"water_trend:{water_trend}")
    if contact_lost and not rules.contact_lost:
        claims.append("contact_lost:true")
    folded = normalize_for_match(text)
    birth = bool(_BIRTH.search(to_nfc_clean(text).lower()))
    out = []
    for claim in claims:
        anchor = _ANCHORS.get(claim)
        if anchor is None or anchor.search(folded):
            continue
        if birth and claim in {f"vulnerable:{Vulnerable.TRE_SO_SINH}", f"vulnerable:{Vulnerable.THAI_PHU}"}:
            continue
        out.append(claim)
    if (people_count or 0) > 1 and rules.people_count is None and not _PEOPLE_COUNTED.search(folded):
        out.append(f"people_count:{people_count}")
    return tuple(out)


# Từ chỉ cấp hành chính và từ nối: mô hình hay viết lại ("p." → "phường"), không phải tên riêng nên không cần căn cứ.
_ADMIN_WORDS = frozenset(
    [
        "xa",
        "phuong",
        "thi",
        "tran",
        "huyen",
        "quan",
        "tinh",
        "thanh",
        "pho",
        "tp",
        "tx",
        "tt",
        "thon",
        "ap",
        "khu",
        "to",
        "kp",
        "khoi",
        "xom",
        "buon",
        "lang",
        "duong",
        "so",
        "nha",
        "o",
        "tai",
        "gan",
        "viet",
        "nam",
        "cu",
        "moi",
        "va",
    ]
)


def address_grounded(hint: str, text: str) -> bool:
    """Mọi từ riêng trong đoạn địa chỉ mô hình chép ra đều có trong tin (so ở dạng gấp, cả trước và sau teencode)."""
    said = set(normalize_for_match(text).split()) | set(fold_words(text).split())
    names = set(fold_words(hint).split()) - _ADMIN_WORDS
    return names <= said
