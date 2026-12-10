from datetime import timedelta

import pytest

from cuunan.domain.enums import (
    Channel,
    EvidenceType,
    Hazard,
    LocationResolution,
    Priority,
    ResultSource,
    Vulnerable,
    WaterTrend,
)
from cuunan.domain.models import EvidenceItem, ExtractedRequest, Incident, Location
from cuunan.triage import triage
from cuunan.triage.scoring import LIFE_RULES, WEIGHTS
from tests.conftest import T0

LOC = Location(
    lat=12.89,
    lon=109.25,
    commune_code="22276",
    commune_name="Xã Hòa Thịnh",
    resolution=LocationResolution.XA,
    confidence=0.6,
)


def _inc(
    hazards, vulnerable=(), trend=WaterTrend.KHONG_RO, people=None, conf=0.7, safe=False, cred=0.5
) -> Incident:
    req = ExtractedRequest(
        report_id="m1",
        channel=Channel.ZALO,
        received_at=T0,
        hazards=list(hazards),
        vulnerable=list(vulnerable),
        water_trend=trend,
        people_count=people,
        location=LOC,
        extraction_confidence=conf,
        source=ResultSource.RULES,
        model_version="t",
        says_already_safe=safe,
    )
    return Incident(
        report_ids=["m1"],
        requests=[req],
        location=LOC,
        hazards=list(hazards),
        vulnerable=list(vulnerable),
        water_trend=trend,
        people_count=people,
        first_reported_at=T0,
        last_update_at=T0,
        credibility=cred,
    )


def _run(inc, minutes=0):
    return triage(inc, T0 + timedelta(minutes=minutes), abstain_below_confidence=0.5)


def test_weights_sum_to_one():
    assert sum(WEIGHTS.values()) == pytest.approx(1.0)


@pytest.mark.parametrize(
    ("hazards", "vulnerable", "trend", "rule"),
    [
        ([Hazard.MAC_KET, Hazard.NUOC_DANG], [], WaterTrend.DANG_LEN, "R_TINH_MANG_MAC_KET_NUOC_LEN"),
        ([Hazard.NUOC_DANG], [Vulnerable.TRE_SO_SINH], WaterTrend.KHONG_RO, "R_TINH_MANG_TRE_SO_SINH_NUOC"),
        ([Hazard.NUOC_DANG], [Vulnerable.NAM_LIET], WaterTrend.DUNG, "R_TINH_MANG_KHONG_TU_DI_CHUYEN"),
        ([Hazard.CAP_CUU_Y_TE], [], WaterTrend.KHONG_RO, "R_TINH_MANG_CAP_CUU_Y_TE"),
    ],
)
def test_life_rules_set_p1_floor(hazards, vulnerable, trend, rule):
    d = _run(_inc(hazards, vulnerable, trend))
    assert d.category == Priority.P1
    assert rule in d.rule_hits


def test_p1_floor_holds_even_with_low_confidence_and_credibility():
    d = _run(_inc([Hazard.CAP_CUU_Y_TE], conf=0.2, cred=0.05))
    assert d.category == Priority.P1
    assert not d.abstained


def _with_second_report(inc: Incident, **kw) -> Incident:
    second = inc.requests[0].model_copy(update={"report_id": "m2", **kw})
    inc.requests.append(second)
    inc.report_ids.append("m2")
    return inc


def test_p1_kept_when_someone_says_already_safe():
    """Tin thứ hai nói "đã an toàn" không được tự hạ P1 (bất biến I3): giữ P1 chờ gọi lại."""
    inc = _with_second_report(_inc([Hazard.MAC_KET, Hazard.NUOC_DANG]), says_already_safe=True)
    d = _run(inc)
    assert d.category == Priority.P1
    assert "R_BAO_DA_AN_TOAN" in d.rule_hits
    assert "gọi lại" in d.rationale_vi


def test_single_already_safe_report_is_p3_not_dispatched():
    d = _run(_inc([Hazard.NUOC_DANG], [Vulnerable.NGUOI_GIA], WaterTrend.DANG_LEN, safe=True))
    assert d.category == Priority.P3
    assert not any(h.startswith("R_TINH_MANG") for h in d.rule_hits)


def test_reshare_with_life_signal_goes_to_human_not_p1():
    inc = _inc([Hazard.MAC_KET, Hazard.NUOC_DANG])
    inc.requests[0] = inc.requests[0].model_copy(update={"is_reshare": True})
    d = _run(inc)
    assert d.category == Priority.CHO_NGUOI_DUYET
    assert d.abstained
    assert "R_TIN_LAN_TRUYEN" in d.rule_hits
    assert "R_TINH_MANG_MAC_KET_NUOC_LEN" in d.rule_hits  # người duyệt vẫn thấy dấu hiệu tính mạng


def test_flood_zone_evidence_counts_as_exposure_for_bedridden():
    inc = _inc([Hazard.KHAC], [Vulnerable.NAM_LIET])
    assert _run(inc).category != Priority.P1
    inc.evidence.append(
        EvidenceItem(type=EvidenceType.VUNG_NGAP, detail="trong vùng ngập Z1", source="lớp ngập", at=T0)
    )
    assert "R_TINH_MANG_KHONG_TU_DI_CHUYEN" in _run(inc).rule_hits


def test_lost_contact_with_elderly_in_flood_zone_is_p1():
    inc = _inc([Hazard.KHAC], [Vulnerable.NGUOI_GIA])
    inc.requests[0] = inc.requests[0].model_copy(update={"contact_lost": True})
    inc.evidence.append(EvidenceItem(type=EvidenceType.VUNG_NGAP, detail="Z1", source="lớp ngập", at=T0))
    d = _run(inc)
    assert d.category == Priority.P1
    assert "R_TINH_MANG_MAT_LIEN_LAC_VUNG_NGAP" in d.rule_hits


def test_receding_water_is_not_exposure():
    inc = _inc([Hazard.NUOC_DANG], [Vulnerable.NAM_LIET], WaterTrend.DANG_RUT)
    assert "R_TINH_MANG_KHONG_TU_DI_CHUYEN" not in _run(inc).rule_hits


def test_abstains_when_uncertain_without_life_signal():
    d = _run(_inc([Hazard.NUOC_DANG], conf=0.3))
    assert d.abstained
    assert d.category == Priority.CHO_NGUOI_DUYET


def test_supplies_only_is_p3():
    d = _run(_inc([Hazard.THIEU_NHU_YEU_PHAM], people=4))
    assert d.category == Priority.P3
    assert "R_CHI_NHU_YEU_PHAM" in d.rule_hits


def test_waiting_time_raises_urgency():
    inc = _inc([Hazard.NUOC_DANG], trend=WaterTrend.DUNG)
    assert _run(inc, minutes=300).urgency > _run(inc, minutes=0).urgency


def test_life_rules_have_unique_codes_with_prefix():
    codes = [c for c, _, _ in LIFE_RULES]
    assert len(codes) == len(set(codes))
    assert all(c.startswith("R_TINH_MANG_") for c in codes)


def test_rationale_cites_formula_and_location_level():
    d = _run(_inc([Hazard.MAC_KET, Hazard.NUOC_DANG], trend=WaterTrend.DANG_LEN))
    assert "U=" in d.rationale_vi
    assert "cấp xã" in d.rationale_vi


def test_low_credibility_life_case_keeps_p1_and_asks_parallel_verification():
    """F11 T006 (AC-F11 sàn P1, #13 mục 6.2): C rất thấp không hạ P1; lý do nói rõ việc xác minh chạy song song."""
    d = triage(
        _inc([Hazard.MAC_KET, Hazard.NUOC_DANG], [Vulnerable.NGUOI_GIA], WaterTrend.DANG_LEN, cred=0.05),
        T0,
        abstain_below_confidence=0.5,
    )
    assert d.category == Priority.P1
    assert d.abstained is False
    assert "xác minh song song" in d.rationale_vi
    assert len(d.rationale_vi) <= 800


def test_normal_credibility_p1_has_no_parallel_verification_note():
    d = triage(
        _inc([Hazard.MAC_KET, Hazard.NUOC_DANG], trend=WaterTrend.DANG_LEN, cred=0.6),
        T0,
        abstain_below_confidence=0.5,
    )
    assert d.category == Priority.P1
    assert "xác minh song song" not in d.rationale_vi


# --- F11 T004 (khóa hành vi, toàn luồng OFFLINE): trẻ sơ sinh, cả nhà trên nóc khi trời tối.
NEWBORN_ROOF_NIGHT = (
    "Nước lên tới mái rồi, trời tối không thấy đường, cả nhà 4 người trên nóc nhà ở thôn Phú Thứ, xã Hòa Đồng, "
    "có cháu bé 3 tháng tuổi"
)


def test_newborn_roof_night_is_p1_with_six_criteria(center):
    assert center.settings.mode.value == "OFFLINE"
    r = center.ingest(NEWBORN_ROOF_NIGHT, Channel.ZALO, phone="0900000401")
    inc = center.incident(r.incident_id)
    assert inc.triage is not None
    assert inc.triage.category == Priority.P1
    assert any(h.startswith("R_TINH_MANG_") for h in inc.triage.rule_hits)
    assert set(inc.triage.criteria) == {"L", "V", "W", "R", "N", "I"}
    assert all(0.0 <= v <= 1.0 for v in inc.triage.criteria.values())
