"""Gộp trùng: nhiều tin về CÙNG một hộ/điểm nguy hiểm → một sự vụ.

Thực tế lũ 11/2025: một hộ bị 2–3 người thân ở xa báo, mỗi người một chi tiết. Gộp sai thì bỏ
sót hộ; không gộp thì đội chạy hai lần. Bộ gộp này MINH BẠCH: trả về điểm và lý do để người trực
thấy vì sao hai tin bị gộp, và có thể tách lại (mỗi lần tách là một nhãn cho vòng học).

Tín hiệu (không dùng văn phong, dấu hay ngôn ngữ — tránh thiên lệch với người viết không dấu):
  * khác xã đã giải được → không gộp, kể cả cùng số liên lạc (một người báo hộ mình rồi báo nhà người
    thân ở xã khác là hai sự vụ);
  * cùng ``contact_ref`` (SĐT đã băm) → gộp chắc chắn;
  * cùng có tọa độ chính xác mà xa hơn bán kính → không gộp;
  * khóa hộ có loại (thôn/khu phố, "bà H.", mốc "gần chợ", tuổi "84 tuổi", quan hệ "ông bà ngoại"),
    độ giống văn bản, số người, nhóm dễ tổn thương. Mỗi loại khóa có trọng số công khai (KEY_WEIGHTS).
    Tên thôn trùng tên đơn vị hành chính ("Buôn Ma Thuột") không là khóa hộ;
  * độ giống văn bản chỉ tính khi cả hai bên có đủ từ phân biệt hộ (MIN_TEXT_TOKENS): hai tin "cứu với"
    giống hệt nhau nhưng không nói gì về hộ;
  * hai bên cùng nêu tên người mà không tên nào khớp ("ông Tư" và "bà Năm") → trừ điểm (PERSON_MISMATCH_PENALTY).
"""

from __future__ import annotations

import re
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import datetime, timedelta

from cuunan.domain.enums import IncidentState, LocationResolution
from cuunan.domain.models import ExtractedRequest, Incident, Location
from cuunan.geo.coords import haversine_m
from cuunan.nlp.normalize import fold, has_diacritics, jaccard, tokens

_PRECISE = {LocationResolution.TOA_DO, LocationResolution.SO_NHA}
_OPEN = set(IncidentState) - {IncidentState.RESOLVED}

_WORD = re.compile(r"\w+", re.UNICODE)
# Đơn vị dưới xã nhận TÊN (chữ hoa ở bản gốc, hoặc chữ thường nếu cả tin không dấu) hoặc SỐ.
_HAMLET_NAMED = {"thon", "xom", "ap", "buon", "lang", "khom"}
_HAMLET_NUMBERED = {"doi", "to", "kp", "khu"}  # "đội 3", "tổ 5", "KP 4" — chỉ nhận khi theo sau là số
_KP_GLUED = re.compile(r"^(?:kp|k)(\d{1,2})$")  # "KP4", "kp1"
_TITLES = {"ong", "ba", "anh", "chi", "co", "chu", "bac", "cu", "di", "cau", "thim", "mo", "o"}
_LANDMARK_PREP = {"gan", "canh", "sat", "ben", "truoc", "sau"}
_LANDMARKS = {"cho", "cau", "truong", "tram", "dam", "cong", "chua", "mieu", "dinh", "muong", "kenh", "ben"}
_NAME_STOP = {
    "khong", "ko", "kip", "roi", "nuoc", "nha", "co", "da", "dang", "bi", "gan", "o", "voi", "va", "la",
    "cua", "minh", "toi", "tui", "em", "anh", "chi", "xa", "phuong", "huyen", "tinh", "ngap", "len", "cuu",
}  # fmt: skip
_AGE = re.compile(r"\b(\d{1,3}) tuoi\b")
_PREGNANT = re.compile(r"\bbau (\d{1,2}) thang\b")
_KIN = re.compile(
    r"\b(ong ba (?:noi|ngoai)|(?:ong|ba|me|ma|bo|cha) (?:noi|ngoai)|ba ma|bo me|ba me|chi dau|em gai|"
    r"em trai|vo con|me con|ba chau|nha ngoai|nha noi)\b"
)
# Tin về CẢ NHÓM hộ (danh sách sơ tán, "khoảng 20 hộ") không gộp vào sự vụ của MỘT hộ và ngược lại
_GROUP = re.compile(r"\b(\d{1,3}) ho\b|\bdanh sach\b|\bnhieu ho\b|\bca xom\b|\bcac ho\b")
GROUP_MISMATCH_PENALTY = 0.4
COUNT_MISMATCH_PENALTY = 0.2
PERSON_MISMATCH_PENALTY = 0.35
# Trọng số theo loại khóa (cộng một lần cho mỗi loại có khóa chung). ``ten:`` (tên đầy đủ "ông Tư") không cộng
# điểm, chỉ dùng để thấy hai tin nói về hai người khác nhau.
KEY_WEIGHTS = {"thon": 0.35, "nguoi": 0.35, "moc": 0.3, "tuoi": 0.3, "than": 0.15}
# Từ không phân biệt hộ: chỗ SĐT đã che ("[SĐT]") và lời kêu cứu
_NOT_HOUSEHOLD_WORDS = frozenset(
    {"sdt", "so", "dien", "thoai", "cuu", "sos", "help", "giup", "dum", "khan", "cap", "gap"}
)
MIN_TEXT_TOKENS = 4  # dưới mức này, độ giống văn bản không là bằng chứng cùng hộ
_NOT_NAME = _NAME_STOP | _TITLES | _HAMLET_NAMED | _HAMLET_NUMBERED | {"thi", "tran", "pho", "thanh", "tp"}


def household_keys(text: str, admin_names: frozenset[str] = frozenset()) -> set[str]:
    """Khóa nhận diện HỘ trong một tin, có tiền tố loại: ``thon:``, ``nguoi:``, ``ten:``, ``moc:``, ``tuoi:``, ``than:``.

    Chạy trên văn bản GỐC để còn chữ hoa ("nhà bà H.", "thôn Mỹ Xuân"); chỉ nhận tên đơn vị viết
    thường khi cả tin không dấu — tránh khóa rác kiểu "hàng xóm ko kịp" → "xom ko kip". Tên trùng một
    đơn vị hành chính trong ``admin_names`` (đã gấp, ví dụ "buon ma thuot") không phải tên thôn/buôn.
    """
    orig = _WORD.findall(text)
    folded = [fold(w) for w in orig]
    lower_ok = not has_diacritics(text)
    keys: set[str] = set()
    n = len(orig)
    for i, f in enumerate(folded):
        glued = _KP_GLUED.match(f)
        if glued:
            keys.add(f"thon:khu pho {int(glued.group(1))}")
            continue
        kind = f
        j = i + 1
        if f == "khu" and i + 1 < n and folded[i + 1] == "pho":
            kind, j = "kp", i + 2
        elif f == "khu":
            continue
        if kind not in _HAMLET_NAMED and kind not in _HAMLET_NUMBERED:
            continue
        if kind == "xom" and i > 0 and folded[i - 1] == "hang":  # "hàng xóm"
            continue
        if j < n and orig[j].isdigit():
            label = "khu pho" if kind == "kp" else kind
            keys.add(f"thon:{label} {int(orig[j])}")
            continue
        if kind in _HAMLET_NUMBERED:
            continue
        name: list[str] = []
        while j < n and len(name) < 3:
            w, fw = orig[j], folded[j]
            if (w[:1].isupper() or (lower_ok and fw not in _NAME_STOP and len(fw) > 1)) and not w.isdigit():
                name.append(fw)
                j += 1
            else:
                break
        if name and f"{kind} {' '.join(name)}" not in admin_names:
            keys.add(f"thon:{kind} {' '.join(name)}")
    for i, f in enumerate(folded[:-1]):
        nxt = orig[i + 1]
        if f in _TITLES and len(nxt) == 1 and nxt.isupper():  # "bà H.", "ông T."
            keys.add(f"nguoi:{f} {nxt.lower()}")
        elif f in _TITLES:
            full = _proper_name(orig, folded, i + 1)  # "ông Tư", "bà Nguyễn Thị Năm"
            if full and f"{f} {full}" not in admin_names:
                keys.add(f"ten:{f} {full}")
        if f in _LANDMARK_PREP and folded[i + 1] in _LANDMARKS:
            keys.add(f"moc:{folded[i + 1]}")
    t = " ".join(folded)
    keys |= {f"tuoi:{m.group(1)}" for m in _AGE.finditer(t) if 1 <= int(m.group(1)) <= 120}
    keys |= {f"tuoi:bau{m.group(1)}" for m in _PREGNANT.finditer(t)}
    keys |= {f"than:{m.group(1)}" for m in _KIN.finditer(t)}
    return keys


def _proper_name(orig: list[str], folded: list[str], j: int) -> str:
    """Tên riêng viết hoa kiểu tiêu đề ngay sau danh xưng, tối đa 3 tiếng. Chữ IN HOA cả từ không tính (tin viết hoa)."""
    name: list[str] = []
    while j < len(orig) and len(name) < 3:
        w, fw = orig[j], folded[j]
        if len(w) < 2 or not w[:1].isupper() or w[1:].isupper() or w.isdigit() or fw in _NOT_NAME:
            break
        name.append(fw)
        j += 1
    return " ".join(name)


def _person_names(keys: set[str]) -> set[str]:
    """Tên gọi (tiếng cuối) hoặc chữ cái đầu của mọi người được nêu tên: {"tu", "h"}."""
    return {k.split(":", 1)[1].split()[-1] for k in keys if k.startswith(("nguoi:", "ten:"))}


def _same_person(a: str, b: str) -> bool:
    """ "Tư" khớp "Tư" và "T."; không xét danh xưng ("bà Tư" là vợ "ông Tư", cùng hộ)."""
    return a[0] == b[0] if len(a) == 1 or len(b) == 1 else a == b


@dataclass(frozen=True, slots=True)
class MatchResult:
    incident_id: str
    score: float
    reasons: tuple[str, ...]


def is_group_report(text: str) -> bool:
    return bool(_GROUP.search(" ".join(fold(w) for w in _WORD.findall(text))))


@dataclass(slots=True)
class _Profile:
    text_tokens: set[str]
    keys: set[str]
    group: bool = False


class Deduplicator:
    def __init__(
        self, radius_m: float, window_min: int, threshold: float, *, admin_names: Iterable[str] = ()
    ) -> None:
        self.radius_m = radius_m
        self.window = timedelta(minutes=window_min)
        self.threshold = threshold
        self.admin_names = frozenset(admin_names)  # tên đơn vị hành chính (gấp): không phải tên thôn
        self._profiles: dict[str, _Profile] = {}  # incident_id → hồ sơ văn bản gộp

    def remember(self, incident_id: str, text: str) -> None:
        p = self._profiles.setdefault(incident_id, _Profile(set(), set()))
        p.text_tokens |= tokens(text)
        p.keys |= household_keys(text, self.admin_names)
        p.group = p.group or is_group_report(text)

    def best_match(self, req: ExtractedRequest, text: str, incidents: list[Incident]) -> MatchResult | None:
        best: MatchResult | None = None
        for inc in incidents:
            m = self._score(req, text, inc)
            if m is not None and m.score >= self.threshold and (best is None or m.score > best.score):
                best = m
        return best

    def _score(self, req: ExtractedRequest, text: str, inc: Incident) -> MatchResult | None:
        if inc.state not in _OPEN:
            return None
        if req.received_at - inc.last_update_at > self.window and req.contact_ref not in _contacts(inc):
            return None
        a, b = req.location, inc.location
        if a.commune_code and b.commune_code and a.commune_code != b.commune_code:
            return None
        if req.contact_ref and req.contact_ref in _contacts(inc):
            return MatchResult(inc.incident_id, 1.0, ("cùng số liên lạc (đã băm)",))
        reasons: list[str] = []
        score = 0.0
        if a.resolution in _PRECISE and b.resolution in _PRECISE and a.lat is not None and b.lat is not None:
            d = haversine_m(a.lat, a.lon or 0, b.lat, b.lon or 0)
            if d > self.radius_m:
                return None
            score += 0.25
            reasons.append(f"cách nhau {d:.0f} m")
        elif a.commune_code and a.commune_code == b.commune_code:
            score += 0.15
            reasons.append(f"cùng {b.commune_name}")
        prof = self._profiles.get(inc.incident_id, _Profile(set(), set()))
        keys = household_keys(text, self.admin_names)
        shared_keys = keys & prof.keys
        for kind in sorted({k.split(":", 1)[0] for k in shared_keys}):
            score += KEY_WEIGHTS.get(kind, 0.0)
        if shared_keys:
            reasons.append("cùng " + ", ".join(k.split(":", 1)[1] for k in sorted(shared_keys)))
        mine, theirs = _person_names(keys), _person_names(prof.keys)
        if mine and theirs and not any(_same_person(x, y) for x in mine for y in theirs):
            score -= PERSON_MISMATCH_PENALTY
            reasons.append("khác tên người được nêu")
        words = tokens(text)
        if (
            min(len(words - _NOT_HOUSEHOLD_WORDS), len(prof.text_tokens - _NOT_HOUSEHOLD_WORDS))
            >= MIN_TEXT_TOKENS
        ):
            sim = jaccard(words, prof.text_tokens)
            if sim > 0.12:
                score += 0.6 * sim
                reasons.append(f"văn bản giống {sim:.2f}")
        if req.people_count and inc.people_count and req.people_count == inc.people_count:
            score += 0.1
            reasons.append(f"cùng {req.people_count} người")
        elif req.people_count and inc.people_count:
            lo, hi = sorted((req.people_count, inc.people_count))
            if hi - lo >= 3 and hi >= 1.5 * lo:
                score -= COUNT_MISMATCH_PENALTY
                reasons.append(f"số người lệch ({req.people_count} và {inc.people_count})")
        if is_group_report(text) != prof.group:
            score -= GROUP_MISMATCH_PENALTY
            reasons.append("một bên là tin cả nhóm hộ, một bên là tin một hộ")
        vul = set(req.vulnerable) & set(inc.vulnerable)
        if vul:
            score += 0.1
            reasons.append("cùng nhóm " + ", ".join(sorted(v.value for v in vul)))
        return MatchResult(inc.incident_id, round(max(min(score, 1.0), 0.0), 3), tuple(reasons))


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
    inc.independent_sources = len({r.contact_ref or r.report_id for r in inc.requests})
    inc.last_update_at = max(inc.last_update_at, now)
    if req.reporter_is_victim:
        inc.last_confirmed_at = now
    return inc


def new_incident(req: ExtractedRequest) -> Incident:
    return Incident(
        report_ids=[req.report_id],
        requests=[req],
        location=req.location,
        people_count=req.people_count,
        vulnerable=list(req.vulnerable),
        hazards=list(req.hazards),
        water_trend=req.water_trend,
        first_reported_at=req.received_at,
        last_update_at=req.received_at,
        last_confirmed_at=req.received_at if req.reporter_is_victim else None,
        state=IncidentState.CLUSTERED,
    )


def _better_location(new: Location, cur: Location) -> bool:
    """Vị trí trong địa bàn luôn thắng tọa độ ngoài địa bàn; còn lại: độ phân giải, rồi độ tin cậy."""
    if new.lat is not None and cur.lat is not None and (new.in_area is False) != (cur.in_area is False):
        return cur.in_area is False
    return (_rank(new.resolution), -new.confidence) < (_rank(cur.resolution), -cur.confidence)


def _rank(res: LocationResolution) -> int:
    return list(LocationResolution).index(res)
