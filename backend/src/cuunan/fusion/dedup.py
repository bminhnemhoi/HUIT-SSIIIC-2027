"""Gộp trùng: nhiều tin về CÙNG một hộ/điểm nguy hiểm → một sự vụ.

Thực tế lũ 11/2025: một hộ bị 2–3 người thân ở xa báo, mỗi người một chi tiết. Gộp sai thì bỏ
sót hộ; không gộp thì đội chạy hai lần. Bộ gộp này MINH BẠCH: trả về điểm và lý do để người trực
thấy vì sao hai tin bị gộp, và có thể tách lại (mỗi lần tách là một nhãn cho vòng học).

Tín hiệu (không dùng văn phong, dấu hay ngôn ngữ — tránh thiên lệch với người viết không dấu):
  * cùng ``contact_ref`` (SĐT đã băm) → gộp chắc chắn;
  * khác xã đã giải được, hoặc cùng có tọa độ chính xác mà xa hơn bán kính → không gộp;
  * khóa hộ (thôn/xóm + tên chủ hộ kiểu "nhà bà H."), độ giống văn bản, số người, nhóm dễ tổn thương.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import datetime, timedelta

from cuunan.domain.enums import IncidentState, LocationResolution
from cuunan.domain.models import ExtractedRequest, Incident
from cuunan.geo.coords import haversine_m
from cuunan.nlp.normalize import fold_words, jaccard, tokens

_HAMLET = re.compile(r"\b(thon|xom|ap|buon|khu pho|kp|to|doi|lang)\s+((?:\d+)|(?:[a-z]+(?: [a-z]+)?))")
_HOUSEHOLD = re.compile(r"\bnha\s+(?:cua\s+)?(ong|ba|chi|anh|co|chu|bac|di|cau|thim|mo|em)\s+([a-z]{1,8})\b")
_PRECISE = {LocationResolution.TOA_DO, LocationResolution.SO_NHA}
_OPEN = set(IncidentState) - {IncidentState.RESOLVED}


def household_keys(text: str) -> set[str]:
    t = fold_words(text)
    keys = {f"{m.group(1)} {m.group(2)}" for m in _HAMLET.finditer(t)}
    keys |= {f"nha {m.group(1)} {m.group(2)}" for m in _HOUSEHOLD.finditer(t)}
    return keys


@dataclass(frozen=True, slots=True)
class MatchResult:
    incident_id: str
    score: float
    reasons: tuple[str, ...]


@dataclass(slots=True)
class _Profile:
    text_tokens: set[str]
    keys: set[str]


class Deduplicator:
    def __init__(self, radius_m: float, window_min: int, threshold: float) -> None:
        self.radius_m = radius_m
        self.window = timedelta(minutes=window_min)
        self.threshold = threshold
        self._profiles: dict[str, _Profile] = {}  # incident_id → hồ sơ văn bản gộp

    def remember(self, incident_id: str, text: str) -> None:
        p = self._profiles.setdefault(incident_id, _Profile(set(), set()))
        p.text_tokens |= tokens(text)
        p.keys |= household_keys(text)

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
        if req.contact_ref and req.contact_ref in _contacts(inc):
            return MatchResult(inc.incident_id, 1.0, ("cùng số liên lạc (đã băm)",))
        a, b = req.location, inc.location
        if a.commune_code and b.commune_code and a.commune_code != b.commune_code:
            return None
        reasons: list[str] = []
        score = 0.0
        if a.resolution in _PRECISE and b.resolution in _PRECISE and a.lat is not None and b.lat is not None:
            d = haversine_m(a.lat, a.lon or 0, b.lat, b.lon or 0)
            if d > self.radius_m:
                return None
            score += 0.25
            reasons.append(f"cách nhau {d:.0f} m")
        elif a.commune_code and a.commune_code == b.commune_code:
            score += 0.1
            reasons.append(f"cùng {b.commune_name}")
        prof = self._profiles.get(inc.incident_id, _Profile(set(), set()))
        shared_keys = household_keys(text) & prof.keys
        if shared_keys:
            score += 0.4
            reasons.append("cùng " + ", ".join(sorted(shared_keys)))
        sim = jaccard(tokens(text), prof.text_tokens)
        if sim > 0.15:
            score += 0.5 * sim
            reasons.append(f"văn bản giống {sim:.2f}")
        if req.people_count and inc.people_count and req.people_count == inc.people_count:
            score += 0.1
            reasons.append(f"cùng {req.people_count} người")
        vul = set(req.vulnerable) & set(inc.vulnerable)
        if vul:
            score += 0.1
            reasons.append("cùng nhóm " + ", ".join(sorted(v.value for v in vul)))
        return MatchResult(inc.incident_id, round(min(score, 1.0), 3), tuple(reasons))


def _contacts(inc: Incident) -> set[str]:
    return {r.contact_ref for r in inc.requests if r.contact_ref}


def merge_into(inc: Incident, req: ExtractedRequest, now: datetime) -> Incident:
    """Hợp nhất trường: lấy vị trí tốt hơn, số người lớn hơn, hợp các nhóm/nguy hiểm."""
    inc.requests = [*inc.requests, req]
    inc.report_ids = [*inc.report_ids, req.report_id]
    better = _rank(req.location.resolution) < _rank(inc.location.resolution) or (
        req.location.resolution == inc.location.resolution
        and req.location.confidence > inc.location.confidence
    )
    if better:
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


def _rank(res: LocationResolution) -> int:
    return list(LocationResolution).index(res)
