"""Gộp trùng: nhiều tin về CÙNG một hộ/điểm nguy hiểm → một sự vụ.

Thực tế lũ 11/2025: một hộ bị 2–3 người thân ở xa báo, mỗi người một chi tiết. Gộp sai thì bỏ
sót hộ; không gộp thì đội chạy hai lần. Bộ gộp này MINH BẠCH: trả về điểm và lý do để người trực
thấy vì sao hai tin bị gộp, và có thể tách lại (mỗi lần tách là một nhãn cho vòng học).

Tín hiệu (không dùng văn phong, dấu hay ngôn ngữ — tránh thiên lệch với người viết không dấu):
  * cùng ``contact_ref`` (SĐT đã băm) KHÔNG tự nó là lý do gộp (F09 research R3, issue #13 mục 6.2): tình nguyện
    viên, người thân dùng một số báo cho nhiều nhà. Chỉ gộp khi có bằng chứng dương là cùng hộ (khóa hộ chung, kể cả
    cùng tên người được nêu: "bà Tư" và "ông Nguyễn Văn Tư") hoặc gần nhau, hoặc khi số đó chỉ có một sự vụ đang mở
    và: tin mới không nêu thôn hay tên người (tin cập nhật; "bà nội", "mẹ tôi 70 tuổi" là nói thêm về chính hộ mình),
    hoặc sự vụ chưa nêu hộ nào mà chưa có vị trí điều đội được, hay tin mới nói rõ là sửa vị trí ("Em gửi nhầm vị trí,
    nhà ở thôn …"), hay sự vụ mới biết tới xã và tin mới chỉ nêu một thôn của xã đó (``place_reply``). Còn lại gắn cờ ``CUNG_SO_KHAC_HO``: tin nêu một hộ cho sự vụ đã có vị trí có thể là nhà khác;
  * khác xã đã giải được → không gộp, kể cả cùng số liên lạc (một người báo hộ mình rồi báo nhà người
    thân ở xã khác là hai sự vụ; cùng số thì gắn cờ để người trực xem);
  * cùng số mà tin mới nêu rõ một hộ khác ("nhà hàng xóm", "nhà thứ hai"), một bên là tin cả nhóm hộ còn bên kia là
    tin một hộ, hoặc hai ghim chính xác cách nhau quá cỡ một hộ (HOUSEHOLD_RADIUS_M) → không tự gộp, gắn cờ;
  * cùng có tọa độ chính xác mà xa hơn bán kính → không gộp;
  * hai bên đều nêu thôn mà khác thôn → không gộp, không cờ (chặn cứng, R2). So TÊN theo tiền tố từ, bỏ chữ chỉ loại
    đơn vị ("làng Mỹ Xuân", "buôn Ea Bar" là "thôn Mỹ Xuân", "thôn Ea Bar"); đơn vị số chỉ so với đơn vị số cùng loại
    ("thôn 3" và "thôn 5"); tổ, đội số và thôn có tên không so được ("tổ 5" nằm trong một thôn);
  * khóa hộ có loại (thôn/khu phố, "bà H.", mốc "gần chợ", tuổi "84 tuổi", quan hệ "ông bà ngoại"),
    độ giống văn bản, số người, nhóm dễ tổn thương. Mỗi loại khóa có trọng số công khai (KEY_WEIGHTS).
    Tên thôn trùng tên đơn vị hành chính ("Buôn Ma Thuột") không là khóa hộ;
  * độ giống văn bản chỉ tính khi cả hai bên có đủ từ phân biệt hộ (MIN_TEXT_TOKENS): hai tin "cứu với"
    giống hệt nhau nhưng không nói gì về hộ. Chỉ tính lời của người gửi: nhãn máy ghi ("[Tin thoại không tải được]") và
    câu do nút bấm của biểu mẫu viết ra ("Mắc kẹt, không ra được") giống nhau ở mọi hộ (``cuunan.nlp.own_words``);
  * khóa hộ lấy từ cả nội dung lẫn ô địa chỉ của biểu mẫu;
  * đủ điểm gộp mà chỉ nhờ cùng xã, cùng thôn hay cùng mốc ("gần chợ"), cùng nhóm trẻ em, người già → gắn cờ, không gộp:
    một thôn có hàng trăm hộ, và hai nhà tả cùng trận lũ thì câu chữ giống nhau. Muốn gộp hai tin khác số phải có một điều
    riêng của hộ (cùng người, cùng số nhà, cùng tuổi, cùng nhóm hiếm hơn, hai ghim cách nhau cỡ một nhà), một bài dài chép
    lại, hoặc hai điều mà hàng xóm cũng có thể có (``_tells_household``). Chưa rõ xã mà chỉ trùng tên
    thôn, mốc hay quan hệ ("mẹ con") thì không đủ: xã nào cũng có "thôn 3";
  * hai bên cùng nêu số nhà (``fusion/house_number.py``) mà khác số, hoặc cùng số nhưng khác đường → không tự gộp, gắn cờ
    ``KHAC_NGUOI`` với lý do nói rõ hai số nhà; áp dụng cả khi hai tin cùng một số liên lạc;
  * điểm mà nhà nào cũng có không đủ để gắn cờ (``_flag_basis``): mốc khi chưa rõ hai tin cùng nơi, và nhóm trẻ em, người
    già khi không có gì riêng hơn đi kèm;
  * hai bên cùng nêu tên người mà không tên nào khớp ("ông Tư" và "bà Năm"; so tên gọi, bỏ danh xưng), hoặc cùng nêu
    tuổi người cùng lứa mà không tuổi nào gần nhau ("bà cụ 80 tuổi" và "ông cụ 92 tuổi") → không tự gộp; đủ ngưỡng cờ
    thì gắn cờ ``KHAC_NGUOI`` (mâu thuẫn mềm, R2: có thể vẫn cùng hộ);
  * ngưỡng cờ ≤ điểm < ngưỡng gộp → sự vụ mới kèm cờ ``VUNG_BIEN``;
  * tin đến sau cửa sổ gộp nhưng còn trong cửa sổ cờ (``flag_window_min``) → chỉ gắn cờ, không gộp dù đủ điểm: tin cũ
    đăng lại sau khi hộ đã được cứu là lúc người trực cần thấy sự vụ cũ nhất;
  * tin tự nói là báo tiếp ("hồi sáng có nhắn", "báo lại") hoặc báo đã xong, cùng xã với sự vụ → cộng FOLLOW_UP_WEIGHT,
    chỉ để gắn cờ tới FOLLOW_UP_FLAGS sự vụ khớp nhất, không bao giờ đủ để tự gộp. Sự vụ phải kể về một hộ: thông báo cho
    cả vùng thì không có gì để báo tiếp;
  * giống theo nghĩa (``fusion/semantic.py``, khi bật) → cộng tới SEMANTIC_WEIGHT cho cặp cùng xã hoặc gần nhau, chỉ để
    gắn cờ tới SEMANTIC_FLAGS sự vụ khớp nhất. Hai nhà cạnh nhau tả cùng cảnh ngập là chuyện thường, nên giống nghĩa
    không bao giờ tự gộp.

Tin mới chỉ được so với sự vụ cùng khối (``_same_block``): cùng xã, hoặc vùng bất định của hai vị trí chạm nhau, trong
cửa sổ cờ. Vị trí chưa rõ thì không chia khối được và vẫn so hết. Cùng số liên lạc thì so mọi sự vụ của số đó.
"""

from __future__ import annotations

import re
from collections.abc import Iterable
from dataclasses import dataclass, field, replace
from datetime import datetime, timedelta
from enum import StrEnum
from itertools import pairwise

from cuunan.domain.enums import IncidentState, LocationResolution, Vulnerable
from cuunan.domain.models import PURGED_TEXT, ExtractedRequest, Incident, Location
from cuunan.fusion.evidence import count_independent_sources, count_sources
from cuunan.fusion.house_number import (
    both_give_an_address,
    house_conflict,
    house_keys,
    same_alley,
    same_house,
    same_street,
)
from cuunan.fusion.named_people import people, person_keys, shared_people
from cuunan.fusion.other_house import SELF as SELF_HOUSE
from cuunan.fusion.other_house import houses_of_the_household, names_another_house, relatives_named
from cuunan.fusion.place_reply import adds_nothing_else, is_place_reply, only_names_a_place
from cuunan.fusion.reasons import Reason
from cuunan.fusion.reasons import ReasonCode as R
from cuunan.fusion.semantic import SemanticMatcher, Signature
from cuunan.geo.coords import haversine_m
from cuunan.geo.place_note import at_commune_centre
from cuunan.geo.precision import is_precise
from cuunan.nlp.hamlet import hamlet_tokens
from cuunan.nlp.normalize import fold, jaccard, normalize_for_match, tokens
from cuunan.nlp.own_words import own_words

_OPEN = set(IncidentState) - {IncidentState.RESOLVED}
_M_PER_DEG_LAT = 110_500  # cận dưới của độ dài một độ vĩ: lọc nhanh, không loại nhầm
# Địa chỉ thật nêu xã bên cạnh: 92% vẫn cách tâm xã đó dưới 3 lần bán kính tương đương, 59% dưới 1 lần (F08 R-06)
COMMUNE_REACH = 3.0

_WORD = re.compile(r"\w+", re.UNICODE)
_HAMLET_WORDS = {
    "thon",
    "xom",
    "ap",
    "buon",
    "lang",
    "khom",
    "doi",
    "to",
    "kp",
    "khu",
}  # không phải tên người
_TEAM_NUMBERED = {"doi", "to"}  # "đội 3", "tổ 5": đơn vị trong thôn, chỉ nhận khi theo sau là số
MAX_HAMLETS = 9  # tin danh sách sơ tán nêu nhiều thôn
_LANDMARK_PREP = {"gan", "canh", "sat", "ben", "truoc", "sau"}
_LANDMARKS = {"cho", "cau", "truong", "tram", "dam", "cong", "chua", "mieu", "dinh", "muong", "kenh", "ben"}
_AGE = re.compile(r"\b(\d{1,3}) tuoi\b")
# "83 với 79 tuổi", "3 và 8 tuổi": cả hai tuổi; "bé 9 tháng"
_AGE_PAIR = re.compile(r"\b(\d{1,3})(?: tuoi)? (?:voi|va) (\d{1,3}) tuoi\b")
_AGE_MONTHS = re.compile(r"\b(?:be|chau|con|tre)(?: nho| gai| trai| moi| duoc)* (\d{1,2}) thang\b")
_PREGNANT = re.compile(r"\bbau (\d{1,2}) thang\b")
_KIN = re.compile(
    r"\b(ong ba (?:noi|ngoai)|(?:ong|ba|me|ma|bo|cha) (?:noi|ngoai)|ba ma|bo me|ba me|chi dau|em gai|"
    r"em trai|vo con|me con|ba chau|nha ngoai|nha noi)\b"
)
# Người mẹ viết "2 mẹ con", anh chị của họ viết "chị em với bé 4 tuổi", "em gái tôi và cháu": một quan hệ, hai người kể
_SISTER_AND_CHILD = re.compile(
    r"\b(?:chi|em gai)(?: em| toi| tui| minh| ay)? (?:voi|va) (?:(?:hai|ba|\d) )?(?:be|chau|con|dua)\b"
)
_BEDRIDDEN = re.compile(r"\bnam (?:liet|mot cho)\b|\bliet (?:giuong|nua nguoi)\b")
# Tin cùng số nêu rõ một hộ KHÁC hộ đã báo ("nhà hàng xóm", "nhà bên cạnh", "nhà thứ hai", "hộ khác"): mâu thuẫn R3.
# "hàng xóm" đứng một mình không tính: "hàng xóm đã sang giúp" vẫn là tin về chính hộ đó.
_OTHER_HOUSEHOLD = re.compile(
    r"\b(?:nha|ho) (?:hang xom|ben canh|ke ben|sat vach|khac|thu (?:hai|ba|tu|nam|\d{1,2}))\b"
)
# Bán kính cỡ một hộ cho luật R3 (cùng số): sai số GPS điện thoại ở hai phía. Hai ghim chính xác của cùng một số cách
# nhau xa hơn là hai nơi (tình nguyện viên ghim từng nhà trong thôn), không phải tin cập nhật. Bán kính gộp
# (``radius_m``, 800 m) là cỡ "cùng điểm nguy hiểm" cho tin khác số, quá rộng để làm bằng chứng cùng hộ.
HOUSEHOLD_RADIUS_M = 100.0
# Tin về CẢ NHÓM hộ (danh sách sơ tán, "khoảng 20 hộ") không gộp vào sự vụ của MỘT hộ và ngược lại
_GROUP = re.compile(r"\b(\d{1,3}) ho\b|\bdanh sach\b|\bnhieu ho\b|\bca xom\b|\bcac ho\b")
GROUP_MISMATCH_PENALTY = 0.4
COUNT_MISMATCH_PENALTY = 0.2
# Trọng số theo loại khóa (cộng một lần cho mỗi loại có khóa chung). ``ten:`` (tên đầy đủ "ông Tư") không cộng
# điểm, chỉ dùng để thấy hai tin nói về hai người khác nhau (cờ KHAC_NGUOI) hoặc cùng một người (bằng chứng R3).
# ``nha:`` (số nhà) chỉ cộng khi hai tin còn cùng thôn, cùng đường hay cùng xã: xã nào cũng có nhà số 6.
KEY_WEIGHTS = {"thon": 0.35, "nha": 0.35, "nguoi": 0.35, "moc": 0.3, "tuoi": 0.3, "than": 0.15, "hem": 0.15}
SHARED_GROUP_WEIGHT = 0.1
# Nhà nào cũng có: tự nó không cho thấy hai tin là một hộ
_COMMON_GROUPS = frozenset({Vulnerable.TRE_EM, Vulnerable.NGUOI_GIA})
# Độ giống văn bản đủ điểm gộp nhưng tự nó không nói là một nhà: hai nhà cùng thôn tả cùng trận lũ giống nhau 0,8 (research
# R2d). Từ COPY_SIM trở lên là câu chép lại, và bài chép lại dài từ COPY_WORDS từ chung là cùng một bài chia sẻ [Mục tiêu]
COPY_SIM, COPY_WORDS = 0.85, 20
REPOST_SIM = 0.4  # một bên là tin chia sẻ lại: câu chữ giống từ mức này là chép của nhau [Mục tiêu]
# Loại khóa hộ → loại lý do ghi vào nhật ký
_KEY_CODES = {
    "thon": R.CUNG_THON,
    "nha": R.CUNG_SO_NHA,
    "hem": R.CUNG_HEM,
    "nguoi": R.CUNG_NGUOI_DUOC_NEU,
    "ten": R.CUNG_NGUOI_DUOC_NEU,
    "moc": R.CUNG_MOC,
    "tuoi": R.CUNG_TUOI,
    "than": R.CUNG_QUAN_HE,
}
# Từ không phân biệt hộ: chỗ SĐT đã che ("[SĐT]") và lời kêu cứu
_NOT_HOUSEHOLD_WORDS = frozenset(
    {"sdt", "so", "dien", "thoai", "cuu", "sos", "help", "giup", "dum", "khan", "cap", "gap"}
)
# Tin tự nói là báo tiếp về một việc đã báo
_FOLLOW_UP = re.compile(
    r"\b(?:nhan|bao|goi|dang) (?:hoi|luc|hom|khi|ban) (?:nay|nai|sang|trua|chieu|toi|qua|truoc)\b"
    r"|\b(?:hoi|luc|hom|khi|ban) (?:nay|nai|sang|trua|chieu|toi|qua|truoc)(?: \w+){0,2} (?:nhan|bao|goi|nho)\b"
    r"|\b(?:bao lai|nhan lai|cap nhat|bao tiep|nhan tiep)\b"
)
FOLLOW_UP_WEIGHT = 0.15
FOLLOW_UP_FLAGS = (
    1  # mỗi tin báo tiếp chỉ gắn cờ tới sự vụ khớp nhất nhờ điểm cộng thêm, để hàng cờ không ngập
)
# Độ giống theo nghĩa (0..1, đã trừ mức nền) nhân trọng số này (F09 data-model mục 3) [Mục tiêu], chưa hiệu chỉnh
SEMANTIC_WEIGHT = 0.4
SEMANTIC_FLAGS = 1  # như FOLLOW_UP_FLAGS: mỗi tin chỉ gắn cờ tới sự vụ khớp nhất nhờ điểm cộng thêm
MIN_TEXT_TOKENS = 4  # dưới mức này, độ giống văn bản không là bằng chứng cùng hộ


def household_keys(
    text: str, admin_names: frozenset[str] = frozenset(), *, address_box: bool = False
) -> set[str]:
    """Khóa nhận diện HỘ trong một tin, có tiền tố loại: ``thon:``, ``nha:``, ``hem:``, ``duong:`` (số nhà, xem
    ``house_number``), ``nguoi:``, ``ten:`` (xem ``named_people``), ``moc:``, ``tuoi:``, ``than:``.

    Chạy trên văn bản GỐC để còn chữ hoa ("nhà bà H.", "thôn Mỹ Xuân"). Tên thôn do bộ tách chung nhận ra
    (``cuunan.nlp.hamlet``, cùng bộ với bước định vị). Tên trùng một đơn vị hành chính trong ``admin_names`` (đã gấp, ví dụ
    "buon ma thuot") không phải tên thôn/buôn. ``address_box``: ô địa chỉ của biểu mẫu.
    """
    if text.isupper():
        text = (
            text.lower()
        )  # tin gõ IN HOA: chữ hoa không báo tên riêng, và các bộ tách coi từ in hoa là chữ viết tắt
    folded = [fold(m.group()) for m in _WORD.finditer(text)]
    keys = {f"thon:{h.key}" for h in hamlet_tokens(text, MAX_HAMLETS) if h.key not in admin_names}
    for f, nxt in pairwise(folded):
        if f in _TEAM_NUMBERED and nxt.isdigit() and len(nxt) <= 3:
            keys.add(f"thon:{f} {int(nxt)}")
        if f in _LANDMARK_PREP and nxt in _LANDMARKS:
            keys.add(f"moc:{nxt}")
    keys |= person_keys(text, admin_names) | house_keys(text, address_box=address_box)
    # Dùng dạng chuẩn hóa (giải "80t" → "80 tuoi", "2th" → "2 thang", teencode) để khóa tuổi/tháng bất biến dấu (F09 T037).
    t = normalize_for_match(text)
    keys |= {f"tuoi:{m.group(1)}" for m in _AGE.finditer(t) if 1 <= int(m.group(1)) <= 120}
    keys |= {f"tuoi:{a}" for m in _AGE_PAIR.finditer(t) for a in m.groups() if 1 <= int(a) <= 120}
    keys |= {f"tuoi:{m.group(1)}thang" for m in _AGE_MONTHS.finditer(t)}
    keys |= {f"tuoi:bau{m.group(1)}" for m in _PREGNANT.finditer(t)}
    keys |= {f"than:{m.group(1)}" for m in _KIN.finditer(t)}
    if _SISTER_AND_CHILD.search(t):
        keys.add("than:me con")
    return keys


@dataclass(frozen=True, slots=True)
class MatchResult:
    incident_id: str
    score: float
    reasons: tuple[str, ...]


class MatchKind(StrEnum):
    """Quyết định của bộ gộp cho một tin mới (F09 data-model mục 2)."""

    GOP = "GOP"  # gộp vào ``target``
    CO = "CO"  # sự vụ mới kèm cờ "có thể trùng" tới ``candidates``
    MOI = "MOI"  # sự vụ mới, không cờ


class FlagKind(StrEnum):
    CUNG_SO_KHAC_HO = "CUNG_SO_KHAC_HO"  # cùng số liên lạc nhưng không có bằng chứng cùng hộ
    # F32 AC-F32-13: câu trả lời điểm danh của một hộ, trong khi hộ đó đã gắn với một sự vụ mở khác (người thân báo trước)
    CUNG_HO = "CUNG_HO"
    KHAC_NGUOI = "KHAC_NGUOI"  # đủ điểm gộp nhưng hai tin nêu hai người khác nhau (mâu thuẫn mềm, R2)
    VUNG_BIEN = "VUNG_BIEN"  # ngưỡng cờ ≤ điểm < ngưỡng gộp


@dataclass(frozen=True, slots=True)
class FlagCandidate:
    """Sự vụ cần gắn cờ "có thể trùng"; người trực quyết. Lưu cờ (DuplicateCandidate, DEDUP_FLAG) là F09 T003, T017."""

    incident_id: str
    score: float
    reasons: tuple[str, ...]
    kind: FlagKind
    # Cặp vùng biên thuần (không mâu thuẫn, còn trong cửa sổ gộp, cùng xã hoặc gần nhau): mô hình được phân xử (T044)
    adjudicable: bool = False


@dataclass(frozen=True, slots=True)
class MatchDecision:
    kind: MatchKind
    target: MatchResult | None = None
    # Cờ tới các sự vụ KHÁC sự vụ được gộp (khi GOP) hoặc mọi ứng viên cờ (khi CO).
    candidates: tuple[FlagCandidate, ...] = ()
    compared: int = 0  # số sự vụ đã so (cùng khối, cộng cùng số liên lạc): AC-F09-23


# Loại lý do nói được điều gì riêng về hộ, để nhóm trẻ em, người già đi kèm mới có nghĩa
_ABOUT_THE_HOME = frozenset(
    {
        R.GAN_NHAU,
        R.CUNG_THON,
        R.CUNG_SO_NHA,
        R.CUNG_HEM,
        R.CUNG_MOC,
        R.CUNG_NGUOI_DUOC_NEU,
        R.CUNG_TUOI,
        R.CUNG_QUAN_HE,
        R.CUNG_SO_NGUOI,
    }
)
CONTACT_REASON = Reason("cùng số liên lạc (đã băm)", R.CUNG_SO_LIEN_LAC)
NOT_SPECIFIC = Reason("chưa có chi tiết riêng nào cho thấy là cùng một nhà", R.THIEU_BANG_CHUNG)


# Khóa số nhà có luật so riêng (``house_number``), không so bằng chuỗi như các khóa khác
_HOUSE_KINDS = ("nha:", "hem:", "duong:")


def _hamlets(keys: set[str]) -> set[str]:
    return {k.split(":", 1)[1] for k in keys if k.startswith("thon:")}


# Khóa NÊU MỘT HỘ: thôn, người được nêu tên. Quan hệ ("bà nội", "vợ con tôi"), tuổi, "đang bầu 8 tháng", mốc ("gần
# trường học") trong tin cùng số là người gửi nói thêm về chính hộ mình, không phải nêu một hộ khác (luật R3).
_IDENTITY_KINDS = ("thon:", "nguoi:", "ten:")


def _identity(keys: set[str]) -> set[str]:
    return {k for k in keys if k.startswith(_IDENTITY_KINDS)}


def _names_a_house(keys: set[str]) -> bool:
    return any(k.startswith(("nha:", "hem:")) for k in keys)


_ADDRESS_CONFLICTS = frozenset({R.KHAC_SO_NHA, R.KHAC_DUONG})
# Tin nói rõ là sửa vị trí đã gửi ("Em gửi nhầm vị trí", "sửa lại địa chỉ", "vị trí đúng là …")
_CORRECTION = re.compile(
    r"\b(?:gui nham|ghi nham|nhan nham|nham vi tri|nham dia chi|sua lai|dinh chinh|vi tri dung|dia chi dung)\b"
)


def _folded_words(text: str) -> str:
    return " ".join(fold(w) for w in _WORD.findall(text))


def _undispatchable(loc: Location) -> bool:
    """Vị trí chưa điều đội được: chưa rõ, hoặc tọa độ ngoài địa bàn (sự vụ chờ ở NEED_INFO)."""
    return loc.resolution == LocationResolution.KHONG_RO or loc.in_area is False


def _word_prefix(a: str, b: str) -> bool:
    """ "thon my xuan" và "thon my xuan hoa" là một thôn (tin không dấu viết liền tên xã sau tên thôn)."""
    wa, wb = a.split(), b.split()
    n = min(len(wa), len(wb))
    return wa[:n] == wb[:n]


def _hamlet_parts(hamlet: str) -> tuple[str, list[str]]:
    """Loại đơn vị và tên hoặc số: "thon my xuan" → ("thon", ["my", "xuan"]), "khu pho 4" → ("khu pho", ["4"])."""
    words = hamlet.split()
    if words[:2] == ["khu", "pho"]:
        return "khu pho", words[2:]
    return words[0], words[1:]


def _hamlet_match(x: str, y: str) -> bool | None:
    """Hai khóa thôn là một nơi (True), hai nơi (False), hay không so được (None).

    Đơn vị có tên so theo TÊN, bỏ chữ chỉ loại đơn vị: "làng Mỹ Xuân", "xóm Mỹ Xuân" và "thôn Mỹ Xuân" là một nơi (người
    dân gọi lẫn; ở Đắk Lắk "buôn" và "thôn" cũng vậy). Đơn vị số chỉ so với đơn vị số cùng loại. Tổ, đội số với thôn có
    tên không so được: tổ nằm trong thôn, và thôn đổi tên thành số sau sáp nhập.
    """
    kx, nx = _hamlet_parts(x)
    ky, ny = _hamlet_parts(y)
    if not nx or not ny:
        return None
    if nx[0].isdigit() and ny[0].isdigit():
        return nx == ny if kx == ky else None
    if nx[0].isdigit() or ny[0].isdigit():
        return None
    return _word_prefix(" ".join(nx), " ".join(ny))


# Câu lý do ở kho sự vụ cho người trực đọc: có thôn, mốc, tuổi, quan hệ, nhưng không ghi tên người (ADR-0008). Nhật ký
# quyết định không xóa được nên chỉ nhận loại lý do (``fusion/reasons.py``).
PERSON_REASON = "người được nêu"
GROUP_REASON = "một bên là tin cả nhóm hộ, một bên là tin một hộ"


def _is_person_key(key: str) -> bool:
    return key.startswith(("nguoi:", "ten:"))


def _shared_plain_keys(new: set[str], old: set[str]) -> set[str]:
    """Khóa chung giống hệt nhau, trừ người (so tên gọi) và số nhà (so theo luật riêng)."""
    return {k for k in new & old if not _is_person_key(k) and not k.startswith(_HOUSE_KINDS)}


def _same_address(new: set[str], old: set[str], near: bool) -> tuple[set[str], str | None]:
    """(số nhà hay hẻm chung để hiện, loại khóa). Số giống nhau chỉ có nghĩa khi hai tin ở cùng xã, cùng thôn hay cùng
    đường: xã nào cũng có nhà số 6."""
    if not both_give_an_address(new, old):
        return set(), None
    if not (near or same_street(new, old) or _same_hamlet(new, old)):
        return set(), None
    if house := same_house(new, old):
        return house, "nha"
    alley = same_alley(new, old)
    return alley, "hem" if alley else None


def _same_hamlet(new: set[str], old: set[str]) -> bool:
    return any(_hamlet_match(x, y) for x in _hamlets(new) for y in _hamlets(old))


def _shared_household_keys(new: set[str], old: set[str]) -> set[str]:
    """Giá trị khóa hộ chung để ghi lý do, trừ tên người (xem ``shared_people``)."""
    shared = {k.split(":", 1)[1] for k in _shared_plain_keys(new, old)}
    shared |= {min(x, y, key=len) for x in _hamlets(new) for y in _hamlets(old) if _hamlet_match(x, y)}
    return shared


def _shared_key_codes(new: set[str], old: set[str]) -> set[R]:
    """Loại lý do ứng với ``_shared_household_keys``."""
    codes = {_KEY_CODES[k.split(":", 1)[0]] for k in _shared_plain_keys(new, old)}
    if _same_hamlet(new, old):
        codes.add(R.CUNG_THON)
    return codes


def _hamlet_conflict(new: set[str], old: set[str]) -> Reason | None:
    """Chặn cứng (R2): hai bên đều nêu thôn, có cặp so được mà không cặp so được nào là một nơi."""
    hn, ho = _hamlets(new), _hamlets(old)
    related = [m for x in hn for y in ho if (m := _hamlet_match(x, y)) is not None]
    if related and not any(related):
        return Reason(f"khác thôn ({', '.join(sorted(hn))} và {', '.join(sorted(ho))})", R.KHAC_THON)
    return None


def _person_conflict(new: set[str], old: set[str]) -> Reason | None:
    """Mâu thuẫn mềm (R2): hai bên đều nêu người mà không chung người nào. Có thể vẫn cùng hộ (vợ và chồng)."""
    pn, po = people(new), people(old)
    if pn and po and not shared_people(new, old):
        return Reason(f"khác {PERSON_REASON} ở hai tin (không ghi tên)", R.KHAC_NGUOI_DUOC_NEU)
    return None


# Tuổi cùng lứa: người già (từ 60) với người già, trẻ (tới 15) với trẻ. Lệch quá AGE_TOLERANCE năm là hai người.
_AGE_STAGES = ((60, 120), (0, 15))
AGE_TOLERANCE = 2


def _ages(keys: set[str]) -> set[int]:
    return {int(k[5:]) for k in keys if k.startswith("tuoi:") and k[5:].isdigit()}


def _close_ages(new: set[str], old: set[str]) -> bool:
    """Tuổi cùng lứa lệch không quá AGE_TOLERANCE năm ("cụ 80 tuổi", "cụ 81 tuổi"): người thân hay nhớ lệch một, hai tuổi."""
    an, ao = _ages(new), _ages(old)
    return any(
        lo <= x <= hi and lo <= y <= hi and abs(x - y) <= AGE_TOLERANCE
        for lo, hi in _AGE_STAGES
        for x in an
        for y in ao
    )


def _age_conflict(new: set[str], old: set[str]) -> Reason | None:
    """Mâu thuẫn mềm (tin khác số): hai bên nêu tuổi người CÙNG LỨA mà không cặp tuổi nào gần nhau. "Bà cụ 80 tuổi" và
    "ông cụ 92 tuổi" cùng thôn có thể là hai nhà cạnh nhau (hoặc hai ông bà một nhà: người trực quyết). Tuổi khác lứa
    ("cháu 3 tuổi", "bà 80 tuổi") là hai người của cùng một hộ, mỗi người thân báo một chi tiết: không mâu thuẫn."""
    an, ao = _ages(new), _ages(old)
    for lo, hi in _AGE_STAGES:
        sn = {a for a in an if lo <= a <= hi}
        so = {a for a in ao if lo <= a <= hi}
        if sn and so and all(abs(x - y) > AGE_TOLERANCE for x in sn for y in so):
            ages = f"{', '.join(map(str, sorted(sn)))} và {', '.join(map(str, sorted(so)))}"
            return Reason(f"khác tuổi được nêu ({ages})", R.KHAC_TUOI)
    return None


def _household_conflict(new: set[str], old: set[str], near: bool) -> Reason | None:
    """Mâu thuẫn mềm về hộ (F09 data-model mục 4): khác số nhà, hoặc khác người được nêu. Cùng số nhà ở cùng chỗ thì hai
    người là hai người của một nhà ("anh Sơn số 8", "chị Hiền số 8")."""
    if conflict := house_conflict(new, old):
        return conflict
    return None if _same_address(new, old, near)[1] == "nha" else _person_conflict(new, old)


def is_group_report(text: str) -> bool:
    return bool(_GROUP.search(_folded_words(text)))


@dataclass(frozen=True, slots=True)
class _ContactSignals:
    """Tín hiệu của tin mới cho luật R3: khóa hộ, cụm nêu một hộ khác (nếu có), tin cả nhóm hộ hay không."""

    keys: set[str]
    other_household: str | None
    group: bool


@dataclass(slots=True)
class _Profile:
    text_tokens: set[str]
    keys: set[str]
    group: bool = False
    signatures: list[Signature] = field(default_factory=list)  # một dấu nghĩa cho mỗi tin; rỗng khi tắt
    # Khóa thôn chỉ biết từ câu trả lời "thôn nào": cho biết sự vụ ở đâu, không cho biết là nhà ai
    place_keys: set[str] = field(default_factory=set)
    houses: set[str] = field(default_factory=set)  # nhà của ai: nhà mình, "nhà chị gái em" (other_house.py)
    relatives: set[str] = field(default_factory=set)
    bedridden: bool = False


class Deduplicator:
    def __init__(
        self,
        radius_m: float,
        window_min: int,
        threshold: float,
        flag_threshold: float = 0.35,
        *,
        admin_names: Iterable[str] = (),
        flag_window_min: int | None = None,
        semantic: SemanticMatcher | None = None,
    ) -> None:
        if not 0 <= flag_threshold <= threshold <= 1:
            raise ValueError(f"cần 0 ≤ ngưỡng cờ ({flag_threshold}) ≤ ngưỡng gộp ({threshold}) ≤ 1")
        self.radius_m = radius_m
        self.window = timedelta(minutes=window_min)
        # Cửa sổ gắn cờ, không ngắn hơn cửa sổ gộp; không khai thì bằng cửa sổ gộp
        self.flag_window = timedelta(minutes=max(window_min, flag_window_min or 0))
        self.threshold = threshold
        self.flag_threshold = flag_threshold
        self.admin_names = frozenset(admin_names)  # tên đơn vị hành chính (gấp): không phải tên thôn
        self.semantic = semantic  # None: chỉ so từ ngữ và khóa hộ
        self._profiles: dict[str, _Profile] = {}  # incident_id → hồ sơ văn bản gộp
        # Cặp sự vụ người đã tách (F09 mục 5): không gộp, không gắn cờ với nhau nữa (AC-F09-16)
        self._no_reflag: set[frozenset[str]] = set()
        self._retired: set[str] = set()  # sự vụ đã bị gộp tay vào sự vụ khác: không nhận tin mới nữa

    def retire(self, incident_id: str) -> None:
        self._retired.add(incident_id)
        self._profiles.pop(incident_id, None)

    def rebuild(self, incident_id: str, said: Iterable[tuple[str, str | None]]) -> None:
        """Dựng lại hồ sơ so khớp của sự vụ từ (nội dung, ô địa chỉ) của các tin còn lại (sau khi tách, F09 R5)."""
        self._profiles.pop(incident_id, None)
        for text, address in said:
            self.remember(incident_id, text, address)

    def forbid_pair(self, a: str, b: str) -> None:
        self._no_reflag.add(frozenset((a, b)))

    def pair_allowed(self, a: str, b: str) -> bool:
        return frozenset((a, b)) not in self._no_reflag

    def remember(self, incident_id: str, text: str, address: str | None = None) -> None:
        if text == PURGED_TEXT:  # nội dung đã xóa theo hạn lưu: câu thay thế không phải lời của người gửi
            return
        p, new = self._profiles.setdefault(incident_id, _Profile(set(), set())), self._profile(text, address)
        folded = _folded_words(text)  # một lần: hàm này chạy dưới khóa kho, danh bạ có hàng nghìn tên
        if p.text_tokens and only_names_a_place(text, [n for n in self.admin_names if n in folded]):
            p.place_keys |= new.keys - p.keys
        p.text_tokens |= new.text_tokens
        p.keys |= new.keys
        p.group = p.group or new.group
        p.signatures += new.signatures
        p.houses |= new.houses
        p.relatives |= new.relatives
        p.bedridden = p.bedridden or new.bedridden

    def _profile(self, text: str, address: str | None = None) -> _Profile:
        """Hồ sơ của một tin, tính một lần rồi so với mọi sự vụ trong khối. ``address``: ô địa chỉ của biểu mẫu, chỉ cho
        khóa hộ; hai nhà cùng xã có địa chỉ gần giống nhau nên ô này không tính vào độ giống văn bản."""
        said = own_words(text)
        signatures = [self.semantic.signature(said)] if self.semantic is not None else []
        keys = household_keys(text, self.admin_names)
        if address:
            keys |= household_keys(address, self.admin_names, address_box=True)
        return _Profile(
            tokens(said),
            keys,
            is_group_report(text),
            signatures,
            houses=houses_of_the_household(text),
            relatives=relatives_named(text),
            bedridden=bool(_BEDRIDDEN.search(normalize_for_match(text))),
        )

    def best_match(self, req: ExtractedRequest, text: str, incidents: list[Incident]) -> MatchResult | None:
        """Sự vụ được GỘP, hoặc ``None`` (sự vụ mới). Cờ "có thể trùng" xem ``decide``."""
        decision = self.decide(req, text, incidents)
        return decision.target if decision.kind == MatchKind.GOP else None

    def decide(
        self, req: ExtractedRequest, text: str, incidents: list[Incident], address: str | None = None
    ) -> MatchDecision:
        open_ = [i for i in incidents if i.state in _OPEN and i.incident_id not in self._retired]
        same = [i for i in open_ if req.contact_ref and req.contact_ref in _contacts(i)]
        new = self._profile(text, address)
        merges: list[MatchResult] = []
        flags: list[FlagCandidate] = []
        follow_ups: list[FlagCandidate] = []
        semantics: list[FlagCandidate] = []
        follow_up = self._follow_up(req, text)
        if same:
            merges, flags = self._same_contact(req, text, same, new)
        # Cặp cùng số đã xét theo R3 ở trên, kể cả khi khác xã (đứng trước chặn cứng)
        same_ids = {i.incident_id for i in same}
        block = [i for i in open_ if i.incident_id not in same_ids and self._same_block(req, i)]
        compared = len(same) + len(block)
        for inc in block:
            assessed = self._assess(req, new, inc)
            if assessed is None:
                continue  # đã đóng, ngoài cửa sổ, hoặc chặn cứng: không gộp, không cờ
            m, soft = assessed
            late = req.received_at - inc.last_update_at
            vague = False
            if late > self.window:
                ago = Reason(f"tin trước cách {late.total_seconds() / 3600:.0f} giờ", R.TIN_TRUOC_DA_LAU)
                m = replace(m, reasons=(*m.reasons, ago))
            elif m.score >= self.threshold and soft is None:
                if self._tells_household(req, new, inc):
                    merges.append(m)
                    continue
                vague = True
                m = replace(m, score=self.threshold, reasons=(*m.reasons, NOT_SPECIFIC))
            basis = m if vague else self._flag_basis(m, req, inc)
            kind = FlagKind.KHAC_NGUOI if soft else FlagKind.VUNG_BIEN
            reasons = (*m.reasons, soft) if soft else m.reasons
            # Hai câu bấm sẵn giống hệt nhau thì mô hình cũng không có gì để phân xử
            near = (
                soft is None and not vague and late <= self.window and self._near(req.location, inc.location)
            )
            if basis.score >= self.flag_threshold:
                flags.append(FlagCandidate(m.incident_id, m.score, reasons, kind, adjudicable=near))
            elif near and (raised := self._semantic_flag(basis, new, inc)) is not None:
                semantics.append(raised)
            elif (
                follow_up
                and soft is None
                and _same_commune(req.location, inc.location)
                and self._about_a_home(inc)
                and m.score + FOLLOW_UP_WEIGHT >= self.flag_threshold
            ):
                score = round(m.score + FOLLOW_UP_WEIGHT, 3)
                follow_ups.append(FlagCandidate(m.incident_id, score, (*reasons, follow_up), kind))
        flags += sorted(follow_ups, key=lambda f: -f.score)[:FOLLOW_UP_FLAGS]
        flags += sorted(semantics, key=lambda f: -f.score)[:SEMANTIC_FLAGS]
        if merges:
            best = max(merges, key=lambda m: m.score)
            others = tuple(f for f in flags if f.incident_id != best.incident_id)
            return MatchDecision(MatchKind.GOP, best, others, compared)
        if flags:
            return MatchDecision(MatchKind.CO, None, tuple(flags), compared)
        return MatchDecision(MatchKind.MOI, compared=compared)

    def _tells_household(self, req: ExtractedRequest, new: _Profile, inc: Incident) -> bool:
        """Đủ điểm rồi, nhưng có gì riêng về hộ không: một điều chỉ hộ đó có, một bài chép lại, hoặc hai điều yếu hơn.
        Câu chữ giống nhau không tính: không liệt kê hết được từ mà nhà nào trong vùng ngập cũng nói."""
        prof = self._profiles.get(inc.incident_id, _Profile(set(), set()))
        near = self._near(req.location, inc.location)
        _, address = _same_address(new.keys, prof.keys, near)
        kinds = {k.split(":", 1)[0] for k in _shared_plain_keys(new.keys, prof.keys)}
        if shared_people(new.keys, prof.keys) or address == "nha" or "tuoi" in kinds:
            return True
        apart = _distance_m(req.location, inc.location, HOUSEHOLD_RADIUS_M)
        if apart is not None and apart <= HOUSEHOLD_RADIUS_M:
            return True
        if not _enough_words(new.text_tokens, prof.text_tokens):
            return False
        # "Làng Mỹ Xuân" và "thôn Mỹ Xuân" là một nơi: từ chỉ loại không làm hai câu khác nhau
        copied = jaccard(new.text_tokens - _HAMLET_WORDS, prof.text_tokens - _HAMLET_WORDS) >= COPY_SIM
        if copied and len(new.text_tokens & prof.text_tokens) >= COPY_WORDS:
            return True
        if not near:
            return False
        groups = set(req.vulnerable) & set(inc.vulnerable)
        same_count = bool(req.people_count and req.people_count == inc.people_count)
        # Tin chia sẻ lại vốn là bản chép của một tin khác, nên câu chữ giống nhau ở đây có nghĩa
        reposted = req.is_reshare or any(r.is_reshare for r in inc.requests)
        reposted = reposted and jaccard(new.text_tokens, prof.text_tokens) >= REPOST_SIM
        if (
            groups - _COMMON_GROUPS
            or (new.bedridden and prof.bedridden)
            or (groups and (same_count or reposted))
        ):
            return True
        # Mỗi điều sau hàng xóm cũng có thể có; trùng hai điều thì hiếm
        coincidences = (
            "moc" in kinds or address == "hem",
            same_count,
            "than" in kinds,
            _close_ages(new.keys, prof.keys),
            copied or reposted,
        )
        return sum(coincidences) >= 2

    def _flag_basis(self, m: MatchResult, req: ExtractedRequest, inc: Incident) -> MatchResult:
        """Điểm để gắn cờ, bỏ phần mà nhà nào cũng có. Chỉ hạ khi phần còn lại dưới ngưỡng cờ; cặp vẫn đủ thì giữ nguyên
        điểm cho người trực thấy."""
        codes = {c for r in m.reasons if isinstance(r, Reason) for c in r.codes}
        anywhere = 0.0
        if R.CUNG_MOC in codes and not self._near(req.location, inc.location):
            codes.discard(R.CUNG_MOC)
            anywhere += KEY_WEIGHTS["moc"]
        group = set(req.vulnerable) & set(inc.vulnerable)
        if group and group <= _COMMON_GROUPS and not codes & _ABOUT_THE_HOME:
            anywhere += SHARED_GROUP_WEIGHT
        rest = round(max(m.score - anywhere, 0.0), 3)
        return m if rest >= self.flag_threshold else replace(m, score=rest)

    def _about_a_home(self, inc: Incident) -> bool:
        """Sự vụ có kể về một hộ. Thông báo cho cả vùng ("bà con dọn đồ lên cao") thì không: không số người, không khóa hộ,
        không ai xin cứu."""
        prof = self._profiles.get(inc.incident_id, _Profile(set(), set()))
        return bool(
            any(
                not k.startswith("duong:") for k in prof.keys
            )  # "đường Lê Lợi ngập" là tin chung, không phải một hộ
            or prof.houses
            or inc.people_count
            or set(inc.vulnerable) - _COMMON_GROUPS
            or any(
                r.asks_for_help or r.contact_lost or r.reporter_is_victim or r.says_already_safe
                for r in inc.requests
            )
        )

    def _same_block(self, req: ExtractedRequest, inc: Incident) -> bool:
        """Bước lọc rẻ trước khi chấm điểm (T045). Chỉ bỏ cặp chắc chắn không cùng chỗ hoặc ngoài cửa sổ cờ."""
        if req.received_at - inc.last_update_at > self.flag_window:
            return False
        return not _apart(req.location, inc.location, self.radius_m)

    def _near(self, a: Location, b: Location) -> bool:
        """Có bằng chứng hai tin ở cùng một vùng nhỏ: cùng xã, hoặc hai ghim chính xác trong bán kính gộp (cặp ghim xa
        hơn đã bị chặn cứng ở ``_assess``)."""
        return _same_commune(a, b) or _distance_m(a, b, self.radius_m) is not None

    def _semantic_flag(self, m: MatchResult, new: _Profile, inc: Incident) -> FlagCandidate | None:
        """Cặp mà từ ngữ bỏ sót nhưng nghĩa giống: đưa lên vùng biên, không bao giờ thành ứng viên gộp (T043)."""
        prof = self._profiles.get(inc.incident_id)
        if self.semantic is None or prof is None or not _enough_words(new.text_tokens, prof.text_tokens):
            return None
        sims = [self.semantic.similarity(x, y) for x in new.signatures for y in prof.signatures]
        best = max(sims, key=lambda s: s.score, default=None)
        if best is None or best.score == 0:
            return None
        score = round(m.score + SEMANTIC_WEIGHT * best.score, 3)
        if score < self.flag_threshold:
            return None
        how = "mô hình nhúng trên máy" if best.source == "nhung" else "so chuỗi ký tự"
        alike = f"{best.score:.2f}".replace(".", ",")
        why = Reason(f"giống nghĩa {alike} ({how})", R.GIONG_NGHIA)
        capped = min(score, self.threshold)  # điểm hiện cho người trực không vượt ngưỡng tự gộp
        return FlagCandidate(m.incident_id, capped, (*m.reasons, why), FlagKind.VUNG_BIEN, adjudicable=True)

    @staticmethod
    def _follow_up(req: ExtractedRequest, text: str) -> Reason | None:
        """Lý do coi tin là báo tiếp về việc đã báo, hoặc ``None``."""
        if _FOLLOW_UP.search(_folded_words(text)):
            return Reason("tin nói là báo tiếp", R.BAO_TIEP)
        return Reason("tin báo đã an toàn", R.BAO_AN_TOAN) if req.says_already_safe else None

    def _same_contact(
        self, req: ExtractedRequest, text: str, same: list[Incident], new: _Profile
    ) -> tuple[list[MatchResult], list[FlagCandidate]]:
        """Luật cùng số liên lạc (F09 research R3): bằng chứng dương thì gộp; tin cập nhật thì gộp khi số chỉ có một
        sự vụ đang mở; còn lại gắn cờ tới mọi sự vụ của số đó."""
        new_keys = new.keys
        folded = _folded_words(text)
        other = _OTHER_HOUSEHOLD.search(folded)
        signals = _ContactSignals(new_keys, other.group() if other else None, bool(_GROUP.search(folded)))
        positive: list[tuple[int, Incident, list[Reason]]] = []
        conflicts: dict[str, Reason] = {}
        for inc in same:
            evidence, conflict = self._contact_evidence(req, signals, inc)
            if not conflict and (house := self._another_house(text, folded, inc)):
                conflict = Reason(f"tin nêu một hộ khác ({house})", R.NEU_HO_KHAC)
            if conflict:
                conflicts[inc.incident_id] = conflict
            elif evidence:
                positive.append((len(evidence), inc, evidence))
        if positive:
            _, inc, evidence = max(positive, key=lambda t: (t[0], t[1].last_update_at))
            return [MatchResult(inc.incident_id, 1.0, (CONTACT_REASON, *evidence))], []
        only = conflicts.get(same[0].incident_id) if len(same) == 1 else None
        if only is not None and set(only.codes) <= _ADDRESS_CONFLICTS and _CORRECTION.search(folded):
            # "Em ghi nhầm, nhà số 16 mới đúng": số nhà khác vì người gửi tự sửa, không phải vì là nhà khác
            why = Reason("tin này sửa số nhà của sự vụ duy nhất đang mở của số này", R.SUA_VI_TRI)
            return [MatchResult(same[0].incident_id, 1.0, (CONTACT_REASON, why))], []
        new_address = self._tells_of_an_address(req, new_keys, same)
        if len(same) == 1 and same[0].incident_id not in conflicts:
            # Tin cập nhật không nêu hộ nào ("vẫn còn kẹt", "bà nội khó thở") thì không có gì để mâu thuẫn. Tin nêu hộ cho
            # sự vụ chưa nêu hộ chỉ gộp khi sự vụ đó chưa điều đội được, hoặc tin nói rõ là sửa vị trí ("Em gửi nhầm vị
            # trí, nhà ở thôn Mỹ Xuân"): tách ra thì tin có dấu hiệu tính mạng mất vị trí đúng (P1 ngoài địa bàn, vị trí
            # đúng thành sự vụ P3). Sự vụ đã có vị trí thì tin nêu một hộ có thể là tình nguyện viên báo nhà khác: gắn cờ.
            old = same[0]
            old_keys = self._profiles.get(old.incident_id, _Profile(set(), set())).keys
            if not _identity(new_keys) and not new_address:
                why = Reason("tin cập nhật không nêu hộ nào; số này chỉ có một sự vụ đang mở", R.TIN_CAP_NHAT)
                return [MatchResult(old.incident_id, 1.0, (CONTACT_REASON, why))], []
            if not _identity(old_keys) and _undispatchable(old.location):
                said = "sự vụ của số này chưa nêu hộ nào và chưa có vị trí điều đội được, tin này bổ sung"
                why = Reason(said, R.BO_SUNG_VI_TRI)
                return [MatchResult(old.incident_id, 1.0, (CONTACT_REASON, why))], []
            # Sự vụ mới biết tới xã, tin này CHỈ nêu một thôn của xã đó: câu trả lời "thôn nào", không kể về nhà ai khác
            if (
                not _identity(old_keys)
                and len(_identity(new_keys)) == 1
                and req.received_at - old.last_update_at <= self.window
                and is_place_reply(req, text, old)
            ):
                said = "tin chỉ nêu thôn, trong đúng xã của sự vụ duy nhất đang mở của số này"
                why = Reason(said, R.BO_SUNG_VI_TRI)
                return [MatchResult(old.incident_id, 1.0, (CONTACT_REASON, why))], []
            if not _identity(old_keys) and _CORRECTION.search(_folded_words(text)):
                said = "tin này sửa vị trí của sự vụ chưa nêu hộ nào; số này chỉ có một sự vụ đang mở"
                why = Reason(said, R.SUA_VI_TRI)
                return [MatchResult(old.incident_id, 1.0, (CONTACT_REASON, why))], []
        flags = []
        for inc in same:
            if inc.incident_id in conflicts:
                why = conflicts[inc.incident_id]
            elif not _identity(new_keys) and not new_address:
                said = f"tin không nêu hộ nào mà số này có {len(same)} sự vụ đang mở"
                why = Reason(said, R.NHIEU_SU_VU_CUNG_SO)
            else:
                why = Reason("không có bằng chứng cùng hộ hay gần nhau", R.THIEU_BANG_CHUNG)
            assessed = self._assess(req, new, inc)
            flags.append(
                FlagCandidate(
                    inc.incident_id,
                    assessed[0].score if assessed is not None else 0.0,
                    (Reason(f"{CONTACT_REASON} nhưng có thể khác hộ", R.CUNG_SO_LIEN_LAC), why),
                    FlagKind.CUNG_SO_KHAC_HO,
                )
            )
        return [], flags

    def _tells_of_an_address(self, req: ExtractedRequest, new_keys: set[str], same: list[Incident]) -> bool:
        """Số này đã báo một hộ (thôn, tên người, số nhà), và tin mới kể chuyện ở một số nhà chưa từng nhắc: nêu một hộ, không
        phải tin cập nhật. Tin chỉ cho thêm số nhà ("số 14 nha anh") thì vẫn là bổ sung cho hộ đã báo."""
        if not _names_a_house(new_keys) or adds_nothing_else(req):
            return False
        known = (self._profiles.get(i.incident_id, _Profile(set(), set())).keys for i in same)
        return any(_identity(keys) or _names_a_house(keys) for keys in known)

    def _another_house(self, text: str, folded: str, inc: Incident) -> str | None:
        prof = self._profiles.get(inc.incident_id, _Profile(set(), set()))
        houses = prof.houses
        if not houses and not prof.relatives and any(r.reporter_is_victim for r in inc.requests):
            houses = {SELF_HOUSE}
        return names_another_house(text, folded, houses, prof.relatives)

    def _contact_evidence(
        self, req: ExtractedRequest, signals: _ContactSignals, inc: Incident
    ) -> tuple[list[Reason], Reason | None]:
        """(bằng chứng dương là cùng hộ hoặc gần nhau, mâu thuẫn) giữa tin mới và một sự vụ cùng số."""
        a, b = req.location, inc.location
        if a.commune_code and b.commune_code and _apart(a, b, self.radius_m):
            two = f"{a.commune_name or a.commune_code} và {b.commune_name or b.commune_code}"
            return [], Reason(f"khác xã ({two})", R.KHAC_XA)
        if signals.other_household:
            return [], Reason(f"tin nêu một hộ khác ({signals.other_household})", R.NEU_HO_KHAC)
        prof = self._profiles.get(inc.incident_id, _Profile(set(), set()))
        if signals.group != prof.group:
            return [], Reason(GROUP_REASON, R.KHAC_PHAM_VI)
        new_keys = signals.keys
        evidence: list[Reason] = []
        household_m = min(HOUSEHOLD_RADIUS_M, self.radius_m)
        d = _distance_m(a, b, household_m)  # ``merge_into`` giữ vị trí trong địa bàn (_better_location)
        if d is not None:
            if d > household_m:
                return [], Reason(f"hai vị trí chính xác cách nhau {d:.0f} m", R.XA_NHAU)
            evidence.append(Reason(f"cách nhau {d:.0f} m", R.GAN_NHAU))
        old_keys = prof.keys
        # Cùng số liên lạc và cùng số nhà là đủ, không cần thấy lại tên thôn hay tên đường
        conflict = _hamlet_conflict(new_keys, old_keys) or _household_conflict(new_keys, old_keys, near=True)
        if conflict:
            return [], conflict
        if people(new_keys) and not people(old_keys):
            # Người thân báo nhà mình, trả lời "thôn Mỹ Điền", rồi báo "nhà bà Năm thôn Mỹ Điền": trùng thôn đó chưa là cùng hộ
            old_keys = old_keys - prof.place_keys
        shown = sorted(_shared_household_keys(new_keys, old_keys))
        codes = sorted(_shared_key_codes(new_keys, old_keys))
        address, kind = _same_address(new_keys, old_keys, near=True)
        if kind:
            shown += sorted(address)
            codes.append(_KEY_CODES[kind])
        if shared_people(new_keys, old_keys):
            shown.append(PERSON_REASON)
            codes.append(R.CUNG_NGUOI_DUOC_NEU)
        if shown:
            evidence.append(Reason("cùng " + ", ".join(shown), *codes))
        return evidence, None

    def _score(self, req: ExtractedRequest, text: str, inc: Incident) -> MatchResult | None:
        assessed = self._assess(req, self._profile(text), inc)
        return None if assessed is None else assessed[0]

    def _assess(
        self, req: ExtractedRequest, new: _Profile, inc: Incident
    ) -> tuple[MatchResult, Reason | None] | None:
        """(điểm và lý do, mâu thuẫn mềm) của tin với một sự vụ; ``None`` nếu bỏ qua hoặc chặn cứng.

        ``new``: hồ sơ của tin, ``decide`` tính một lần cho mọi sự vụ trong khối.
        """
        if inc.state not in _OPEN:
            return None
        if req.received_at - inc.last_update_at > self.flag_window and req.contact_ref not in _contacts(inc):
            return None
        a, b = req.location, inc.location
        if _apart(a, b, self.radius_m):
            return None
        # Cùng số liên lạc không gộp ở đây: luật R3 (``_same_contact``) xét cặp đó; hàm này chỉ cho điểm cờ.
        prof, new_keys = self._profiles.get(inc.incident_id, _Profile(set(), set())), new.keys
        if _hamlet_conflict(new_keys, prof.keys):
            return None
        reasons: list[Reason] = []
        score = 0.0
        d = _distance_m(a, b, self.radius_m)
        if d is not None:
            if d > self.radius_m:
                return None
            score += 0.25
            reasons.append(Reason(f"cách nhau {d:.0f} m", R.GAN_NHAU))
        elif a.commune_code and a.commune_code == b.commune_code:
            score += 0.15
            reasons.append(Reason(f"cùng {b.commune_name}", R.CUNG_XA))
        near = self._near(a, b)
        plain = _shared_plain_keys(new_keys, prof.keys)
        persons = {k for k in new_keys & prof.keys if _is_person_key(k)}
        kinds = {k.split(":", 1)[0] for k in plain | persons}
        names = {k.split(":", 1)[1] for k in plain}
        prefix_hamlets = (
            _shared_household_keys(new_keys, prof.keys) - names
        )  # "thon my xuan" ~ "thon my xuan hoa"
        if prefix_hamlets:
            kinds.add("thon")
            names |= prefix_hamlets
        address, address_kind = _same_address(new_keys, prof.keys, near)
        if address_kind:
            kinds.add(address_kind)
            names |= address
        for kind in sorted(kinds):
            score += KEY_WEIGHTS.get(kind, 0.0)
        shown = sorted(names) + ([PERSON_REASON] if persons else [])
        if shown:
            codes = dict.fromkeys(_KEY_CODES[kind] for kind in sorted(kinds))
            reasons.append(Reason("cùng " + ", ".join(shown), *codes))
        if _enough_words(new.text_tokens, prof.text_tokens):
            sim = jaccard(new.text_tokens, prof.text_tokens)
            if sim > 0.12:
                score += 0.6 * sim
                alike = f"{sim:.2f}".replace(".", ",")
                reasons.append(Reason(f"văn bản giống {alike}", R.VAN_BAN_GIONG))
        if req.people_count and inc.people_count and req.people_count == inc.people_count:
            score += 0.1
            reasons.append(Reason(f"cùng {req.people_count} người", R.CUNG_SO_NGUOI))
        elif req.people_count and inc.people_count:
            lo, hi = sorted((req.people_count, inc.people_count))
            if hi - lo >= 3 and hi >= 1.5 * lo:
                score -= COUNT_MISMATCH_PENALTY
                two = f"{req.people_count} và {inc.people_count}"
                reasons.append(Reason(f"số người lệch ({two})", R.KHAC_SO_NGUOI))
        if new.group != prof.group:
            score -= GROUP_MISMATCH_PENALTY
            reasons.append(Reason(GROUP_REASON, R.KHAC_PHAM_VI))
        vul = set(req.vulnerable) & set(inc.vulnerable)
        if vul:
            score += SHARED_GROUP_WEIGHT
            both = ", ".join(sorted(v.value for v in vul))
            reasons.append(Reason(f"cùng nhóm {both}", R.CUNG_NHOM_DE_TON_THUONG))
        result = MatchResult(inc.incident_id, round(max(min(score, 1.0), 0.0), 3), tuple(reasons))
        conflict = _household_conflict(new_keys, prof.keys, near)
        if conflict is None and address_kind != "nha":
            conflict = _age_conflict(new_keys, prof.keys)
        return result, conflict


def _same_commune(a: Location, b: Location) -> bool:
    return a.commune_code is not None and a.commune_code == b.commune_code


def _apart(a: Location, b: Location, radius_m: float) -> bool:
    """Hai vị trí chắc chắn là hai chỗ khác nhau, tính cả độ bất định của từng bên.

    Khác mã xã chỉ đủ khi cả hai bên cùng chỉ biết tới xã. Có bên nào là tọa độ thì so khoảng cách: hai lần đo của một nhà
    sát ranh có thể rơi vào hai xã, và người ở sát ranh hay nêu xã bên cạnh.
    """
    if _same_commune(a, b) or a.doubt_vi or b.doubt_vi:
        return False  # vị trí đang mâu thuẫn: chưa biết bên nào đúng nên không bác được gì
    if a.commune_code and b.commune_code and LocationResolution.TOA_DO not in (a.resolution, b.resolution):
        return True
    if a.lat is None or b.lat is None or a.in_area is False or b.in_area is False:
        return False  # vị trí chưa rõ hay ghim gửi nhầm: không có căn cứ để bỏ
    if a.uncertainty_m is None or b.uncertainty_m is None:
        return False
    reach = radius_m + _reach_m(a) + _reach_m(b)
    if abs(a.lat - b.lat) * _M_PER_DEG_LAT > reach:
        return True
    return haversine_m(a.lat, a.lon or 0, b.lat, b.lon or 0) > reach


def _reach_m(loc: Location) -> float:
    """Chỗ thật có thể cách tọa độ đang giữ bao xa. Biết tới xã thì tọa độ là tâm xã, và bán kính tương đương không chứa hết
    xã: nhà ở sát ranh, kể cả bên kia ranh, vẫn phải lọt vào tầm này."""
    radius = loc.uncertainty_m or 0.0
    return radius if loc.resolution == LocationResolution.TOA_DO else COMMUNE_REACH * radius


def _distance_m(a: Location, b: Location, radius_m: float) -> float | None:
    """Khoảng cách, hoặc ``None`` khi nó không nói lên điều gì ở cỡ ``radius_m`` (F08 T019).

    Cả hai điểm phải được biết tới cỡ đó (``is_precise``): hai số nhà cùng mang tọa độ tâm xã không "cách
    nhau 0 m" (AC-F08-19), hai vị trí điện thoại sai 3 km không "cách nhau 1.500 m". Tọa độ ngoài địa bàn là vị trí gửi
    nhầm: không là bằng chứng gần hay xa, nên tin của hàng xóm có ghim đúng vẫn so được với sự vụ mang ghim sai.
    """
    if a.lat is None or b.lat is None or a.in_area is False or b.in_area is False:
        return None
    if not (is_precise(a, radius_m) and is_precise(b, radius_m)):
        return None
    return haversine_m(a.lat, a.lon or 0, b.lat, b.lon or 0)


def _enough_words(a: set[str], b: set[str]) -> bool:
    """Hai bên đủ từ phân biệt hộ để độ giống văn bản là bằng chứng: "cứu với" giống "cứu với" không nói gì về hộ."""
    return min(len(a - _NOT_HOUSEHOLD_WORDS), len(b - _NOT_HOUSEHOLD_WORDS)) >= MIN_TEXT_TOKENS


def _contacts(inc: Incident) -> set[str]:
    return {r.contact_ref for r in inc.requests if r.contact_ref}


def merge_into(inc: Incident, req: ExtractedRequest, now: datetime) -> Incident:
    """Hợp nhất trường: lấy vị trí tốt hơn, số người lớn hơn, hợp các nhóm/nguy hiểm."""
    inc.requests = [*inc.requests, req]
    inc.report_ids = [*inc.report_ids, req.report_id]
    if _better_location(req.location, inc.location):
        inc.location = req.location
    if req.people_count and (inc.people_count is None or req.people_count > inc.people_count):
        inc.people_count = req.people_count
    inc.vulnerable = list(dict.fromkeys([*inc.vulnerable, *req.vulnerable]))
    inc.hazards = list(dict.fromkeys([*inc.hazards, *req.hazards]))
    if req.water_trend.value != "khong_ro":
        inc.water_trend = req.water_trend
    inc.independent_sources = count_sources(inc)  # giữ cả người xác nhận tại hiện trường (F10 GĐ1)
    inc.last_update_at = max(inc.last_update_at, now)
    if req.reporter_is_victim:
        inc.last_confirmed_at = now
    return inc


def rebuild_from_requests(
    inc: Incident, reqs: list[ExtractedRequest], now: datetime, *, keep_location: bool
) -> None:
    """Dựng lại trường của sự vụ từ các tin còn lại sau khi tách (F09 R5): vị trí tốt nhất, số người lớn nhất, hợp nhóm
    dễ tổn thương và nguy hiểm. ``keep_location``: sự vụ đang điều động giữ nguyên vị trí đội đang đi tới."""
    kept = {r.report_id for r in reqs}
    fresh = new_incident(reqs[0])
    # F10 GĐ1: nhãn loại nguồn đi theo tin còn lại
    fresh.excluded_reports = {k: v for k, v in inc.excluded_reports.items() if k in kept}
    for r in reqs[1:]:
        merge_into(fresh, r, r.received_at)
    inc.excluded_reports = fresh.excluded_reports
    inc.source_flags = [
        f.model_copy(update={"report_ids": ids})
        for f in inc.source_flags
        if (ids := [i for i in f.report_ids if i in kept])
    ]
    fresh.independent_sources = count_sources(fresh)  # một tin duy nhất còn lại cũng phải áp nhãn
    inc.last_update_at = max(inc.last_update_at, now)
    inc.first_reported_at = fresh.first_reported_at
    inc.requests = fresh.requests
    inc.report_ids = fresh.report_ids
    if not keep_location:
        inc.location = fresh.location
    inc.people_count = fresh.people_count
    inc.vulnerable = fresh.vulnerable
    inc.hazards = fresh.hazards
    inc.water_trend = fresh.water_trend
    inc.independent_sources = count_sources(inc)  # tính cả người xác nhận tại hiện trường còn trên sự vụ
    inc.last_confirmed_at = fresh.last_confirmed_at


def new_incident(req: ExtractedRequest) -> Incident:
    return Incident(
        report_ids=[req.report_id],
        requests=[req],
        independent_sources=count_independent_sources([req]),
        location=req.location,
        people_count=req.people_count,
        vulnerable=list(req.vulnerable),
        hazards=list(req.hazards),
        water_trend=req.water_trend,
        first_reported_at=req.received_at,
        last_update_at=req.received_at,
        last_confirmed_at=req.received_at if req.reporter_is_victim else None,
    )


def _better_location(new: Location, cur: Location) -> bool:
    """Vị trí trong địa bàn luôn thắng tọa độ ngoài địa bàn; điểm có căn cứ thắng tâm xã; rồi độ phân giải, độ tin cậy.

    Tâm xã xét trước nhãn: "nhà số 8 xã Hòa Thịnh" có nhãn mịn hơn "thôn Mỹ Điền", nhưng tọa độ của nó cách nhà vài cây số."""
    if new.lat is not None and cur.lat is not None and (new.in_area is False) != (cur.in_area is False):
        return cur.in_area is False
    if new.lat is not None and cur.lat is not None and at_commune_centre(new) != at_commune_centre(cur):
        return at_commune_centre(cur)
    return (_rank(new.resolution), -new.confidence) < (_rank(cur.resolution), -cur.confidence)


def _rank(res: LocationResolution) -> int:
    return list(LocationResolution).index(res)
