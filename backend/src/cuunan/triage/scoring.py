"""Triage (tầng L1): quy tắc tất định + điểm đa tiêu chí. LLM KHÔNG xếp mức ưu tiên (bất biến 2).

Lý do thiết kế: LLM áp phân loại START chỉ đúng 63,9%, phân loại thừa 32,9% và dao động 25 điểm
theo cách viết prompt (báo cáo mục 5.2, [104]). Vì vậy:

* **Sàn P1** — quy tắc ``R_TINH_MANG_*`` đọc từ TRƯỜNG đã trích (không đọc văn bản tự do); chỉ
  cần một quy tắc kích hoạt là P1, bất kể điểm U hay độ tin cậy C.
* **Điểm khẩn cấp U** (0–100, trọng số minh họa, sẽ hiệu chỉnh cùng cán bộ xã):

      U = 100·(0,30·L + 0,20·V + 0,15·W + 0,15·R + 0,10·N + 0,10·I)

  L nguy hiểm tính mạng · V nhóm dễ tổn thương · W thời gian chờ · R nguy cơ xấu đi ·
  N số người (log) · I mức cô lập.
* **Từ chối tự quyết** — không có dấu hiệu tính mạng mà dữ liệu bất định → ``CHO_NGUOI_DUYET``.
* **Công bằng** — công thức không dùng văn phong, dấu, kênh hay việc người báo là người thân.
"""

from __future__ import annotations

import math
from collections.abc import Callable
from datetime import datetime

from cuunan import RULESET_VERSION
from cuunan.domain.enums import Hazard, LocationResolution, Priority, Vulnerable, WaterTrend
from cuunan.domain.models import Incident, TriageDecision

WEIGHTS = {"L": 0.30, "V": 0.20, "W": 0.15, "R": 0.15, "N": 0.10, "I": 0.10}
CRITERIA_VI = {
    "L": "nguy hiểm tính mạng",
    "V": "nhóm dễ tổn thương",
    "W": "thời gian chờ",
    "R": "nguy cơ xấu đi",
    "N": "số người",
    "I": "mức cô lập",
}
P2_MIN_U = 40.0
WAIT_SATURATE_MIN = 360.0
TRIAGE_MODEL_VERSION = "mcda-v1"

H, V = Hazard, Vulnerable

# (mã, điều kiện, diễn giải). Mỗi luật là một hàm thuần trên Incident.
LifeRule = tuple[str, Callable[[Incident], bool], str]
LIFE_RULES: tuple[LifeRule, ...] = (
    (
        "R_TINH_MANG_MAC_KET_NUOC_LEN",
        lambda i: (
            H.MAC_KET in i.hazards and H.NUOC_DANG in i.hazards and i.water_trend != WaterTrend.DANG_RUT
        ),
        "mắc kẹt trong khi nước chưa rút",
    ),
    (
        "R_TINH_MANG_TRE_SO_SINH_NUOC",
        lambda i: V.TRE_SO_SINH in i.vulnerable and (H.NUOC_DANG in i.hazards or H.MAC_KET in i.hazards),
        "có trẻ sơ sinh trong vùng nước",
    ),
    (
        "R_TINH_MANG_KHONG_TU_DI_CHUYEN",
        lambda i: bool({V.NAM_LIET, V.KHUYET_TAT} & set(i.vulnerable)) and H.NUOC_DANG in i.hazards,
        "người không tự di chuyển được khi nước dâng",
    ),
    ("R_TINH_MANG_CAP_CUU_Y_TE", lambda i: H.CAP_CUU_Y_TE in i.hazards, "cần cấp cứu y tế"),
    (
        "R_TINH_MANG_SAT_LO",
        lambda i: H.SAT_LO in i.hazards and (H.MAC_KET in i.hazards or bool(i.people_count)),
        "sạt lở có người ở hiện trường",
    ),
    (
        "R_TINH_MANG_NGUOI_GIA_NUOC_LEN",
        lambda i: (
            V.NGUOI_GIA in i.vulnerable and H.NUOC_DANG in i.hazards and i.water_trend == WaterTrend.DANG_LEN
        ),
        "người già khi nước đang lên",
    ),
)


def _life(i: Incident) -> float:
    hz = set(i.hazards)
    if hz & {H.MAC_KET, H.CAP_CUU_Y_TE, H.SAT_LO}:
        return 1.0
    if H.NUOC_DANG in hz:
        return 0.8 if i.water_trend == WaterTrend.DANG_LEN else 0.5
    if hz == {H.THIEU_NHU_YEU_PHAM}:
        return 0.2
    return 0.3


def _vulnerable(i: Incident) -> float:
    vs = set(i.vulnerable)
    if vs & {V.TRE_SO_SINH, V.NAM_LIET, V.THAI_PHU}:
        return 1.0
    if vs & {V.NGUOI_GIA, V.KHUYET_TAT, V.BENH_NEN}:
        return 0.8
    return 0.7 if V.TRE_EM in vs else 0.0


def _worsening(i: Incident) -> float:
    # GĐ0: theo xu hướng nước trong tin. GĐ1: thay bằng CommuneRiskScore từ dự báo (đề án mục 5.1).
    return {WaterTrend.DANG_LEN: 1.0, WaterTrend.DUNG: 0.4, WaterTrend.DANG_RUT: 0.1}.get(i.water_trend, 0.5)


def _people(i: Incident) -> float:
    if not i.people_count:
        return 0.3
    return min(math.log1p(i.people_count) / math.log1p(50), 1.0)


def _isolation(i: Incident) -> float:
    if H.MAC_KET in i.hazards:
        return 1.0
    return 0.6 if H.NUOC_DANG in i.hazards and i.water_trend == WaterTrend.DANG_LEN else 0.2


def criteria(i: Incident, now: datetime) -> dict[str, float]:
    waited = max((now - i.first_reported_at).total_seconds() / 60.0, 0.0)
    return {
        "L": _life(i),
        "V": _vulnerable(i),
        "W": round(min(waited / WAIT_SATURATE_MIN, 1.0), 3),
        "R": _worsening(i),
        "N": round(_people(i), 3),
        "I": _isolation(i),
    }


def actionability(i: Incident) -> float:
    a = {
        LocationResolution.TOA_DO: 0.7,
        LocationResolution.SO_NHA: 0.6,
        LocationResolution.THON_TO: 0.45,
        LocationResolution.XA: 0.3,
        LocationResolution.KHONG_RO: 0.0,
    }[i.location.resolution]
    if any(r.contact_ref for r in i.requests):
        a += 0.3
    return round(min(a, 1.0), 2)


def triage(
    i: Incident,
    now: datetime,
    *,
    abstain_below_confidence: float,
) -> TriageDecision:
    crit = criteria(i, now)
    u = round(100 * sum(WEIGHTS[k] * v for k, v in crit.items()), 1)
    hits = [code for code, cond, _ in LIFE_RULES if cond(i)]
    reasons = [why for code, _, why in LIFE_RULES if code in hits]
    extra: list[str] = []
    contradiction = any(r.says_already_safe for r in i.requests)
    if contradiction:
        extra.append("R_BAO_DA_AN_TOAN")
    if i.location.resolution == LocationResolution.KHONG_RO:
        extra.append("R_THIEU_VI_TRI")
    only_supplies = set(i.hazards) == {H.THIEU_NHU_YEU_PHAM}
    if only_supplies:
        extra.append("R_CHI_NHU_YEU_PHAM")
    min_conf = min((r.extraction_confidence for r in i.requests), default=0.0)

    abstained = False
    if hits:
        category = Priority.P1  # sàn P1: không bao giờ hạ tự động, kể cả khi có tin "đã an toàn"
    elif contradiction or min_conf < abstain_below_confidence or i.credibility < 0.25:
        category, abstained = Priority.CHO_NGUOI_DUYET, True
    elif only_supplies and not i.vulnerable:
        category = Priority.P3
    else:
        category = Priority.P2 if u >= P2_MIN_U else Priority.P3

    parts = ", ".join(f"{CRITERIA_VI[k]} {v:.2f}" for k, v in crit.items() if v > 0)
    lines = [f"{category.value}" + (f" vì {'; '.join(reasons)}." if reasons else ".")]
    lines.append(f"U={u:.0f}/100 ({parts}). C={i.credibility:.2f}.")
    if abstained:
        why = (
            "có tin nói đã an toàn"
            if contradiction
            else ("độ tin cậy trích xuất thấp" if min_conf < abstain_below_confidence else "độ tin cậy thấp")
        )
        lines.append(f"Hệ thống không tự quyết: {why}. Cần người trực xem.")
    elif contradiction:
        lines.append("Có tin nói đã an toàn: giữ P1 cho tới khi người trực gọi lại xác nhận.")
    if i.location.resolution in {LocationResolution.XA, LocationResolution.THON_TO}:
        lines.append(
            f"Vị trí mới ở cấp {'thôn' if i.location.resolution == LocationResolution.THON_TO else 'xã'}: gọi lại để chốt nhà."
        )
    elif i.location.resolution == LocationResolution.KHONG_RO:
        lines.append("Chưa xác định được vị trí: đã gửi mẫu hỏi vị trí.")

    return TriageDecision(
        incident_id=i.incident_id,
        urgency=u,
        credibility=i.credibility,
        actionability=actionability(i),
        criteria=crit,
        category=category,
        abstained=abstained,
        rule_hits=hits + extra,
        rationale_vi=" ".join(lines)[:800],
        evidence_ids=[e.evidence_id for e in i.evidence] or ["ev-none"],
        ruleset_version=RULESET_VERSION,
        model_version=TRIAGE_MODEL_VERSION,
    )


def sort_key(i: Incident) -> tuple[int, float]:
    """Thứ tự hàng đợi: P1 trước, rồi U giảm dần. CHO_NGUOI_DUYET đứng sau P1 để không bị chìm."""
    order = {Priority.P1: 0, Priority.CHO_NGUOI_DUYET: 1, Priority.P2: 2, Priority.P3: 3}
    if i.triage is None:
        return (4, 0.0)
    return (order[i.triage.category], -i.triage.urgency)
