from datetime import timedelta

import pytest
from pydantic import ValidationError

from cuunan.config import Settings
from cuunan.domain.enums import (
    CallbackResult,
    Channel,
    EvidenceType,
    Hazard,
    LocationResolution,
    Priority,
    ResultSource,
    Vulnerable,
    WaterTrend,
)
from cuunan.domain.models import (
    ILLUSTRATIVE_FLOOD_VI,
    OUT_OF_AREA_VI,
    EvidenceItem,
    ExtractedRequest,
    Incident,
    Location,
    TriageDecision,
)
from cuunan.fusion import callback_evidence
from cuunan.service import CommandCenter
from cuunan.triage import sort_key, triage
from cuunan.triage.scoring import ILLUSTRATIVE_ZONE_RULE, LIFE_RULES, WEIGHTS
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


def _safe(hazards: list[Hazard], vulnerable: list[Vulnerable]) -> Incident:
    inc = _inc(hazards, vulnerable)
    inc.requests[0].says_already_safe = True
    return inc


def test_frail_person_safe_but_short_of_medicine_is_p2():
    """Đã tới chỗ an toàn nhưng người yếu còn thiếu thuốc men, đồ dùng: P2 để có người ghé, không chìm cuối hàng P3."""
    needs = _run(_safe([Hazard.THIEU_NHU_YEU_PHAM], [Vulnerable.NGUOI_GIA]))
    assert (needs.category, needs.abstained) == (Priority.P2, False)
    assert "R_AN_TOAN_CON_THIEU" in needs.rule_hits
    assert "xếp P2 để có người ghé" in needs.rationale_vi


@pytest.mark.parametrize(
    ("hazards", "vulnerable"),
    [([Hazard.THIEU_NHU_YEU_PHAM], []), ([Hazard.KHAC], [Vulnerable.NGUOI_GIA])],
    ids=["nguoi-khoe-xin-do-an", "nguoi-gia-khong-thieu-gi"],
)
def test_other_safe_reports_stay_p3(hazards, vulnerable):
    d = _run(_safe(hazards, vulnerable))
    assert d.category == Priority.P3
    assert "R_AN_TOAN_CON_THIEU" not in d.rule_hits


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


def _zone(*, illustrative: bool) -> EvidenceItem:
    return EvidenceItem(
        type=EvidenceType.VUNG_NGAP, detail="Z1", source="lớp ngập", at=T0, illustrative=illustrative
    )


def _lost_contact_elderly() -> Incident:
    inc = _inc([Hazard.KHAC], [Vulnerable.NGUOI_GIA])
    inc.requests[0] = inc.requests[0].model_copy(update={"contact_lost": True})
    return inc


def test_illustrative_zone_keeps_the_p1_floor_but_says_it_is_illustrative():
    """Sàn P1 thà xếp thừa còn hơn bỏ sót, nên lớp minh họa vẫn được tính là dấu hiệu ở trong vùng nước.

    Nhưng quyết định phải nói rõ căn cứ đó chỉ là dữ liệu tổng hợp và cần gọi lại xác minh.
    """
    inc = _lost_contact_elderly()
    inc.evidence.append(_zone(illustrative=True))
    d = _run(inc)
    assert d.category == Priority.P1
    assert "R_TINH_MANG_MAT_LIEN_LAC_VUNG_NGAP" in d.rule_hits
    assert ILLUSTRATIVE_ZONE_RULE in d.rule_hits
    assert not ILLUSTRATIVE_ZONE_RULE.startswith("R_TINH_MANG")  # không tự thành căn cứ P1
    assert ILLUSTRATIVE_FLOOD_VI in d.rationale_vi
    assert "gọi lại" in d.rationale_vi


def test_observed_zone_needs_no_illustrative_note():
    inc = _lost_contact_elderly()
    inc.evidence.append(_zone(illustrative=False))
    d = _run(inc)
    assert d.category == Priority.P1
    assert ILLUSTRATIVE_ZONE_RULE not in d.rule_hits
    assert ILLUSTRATIVE_FLOOD_VI not in d.rationale_vi


def test_illustrative_note_only_when_a_rule_depends_on_the_zone():
    inc = _inc([Hazard.NUOC_DANG], [Vulnerable.NAM_LIET], WaterTrend.DANG_LEN)  # tin tự nói đang ở trong nước
    inc.evidence.append(_zone(illustrative=True))
    d = _run(inc)
    assert "R_TINH_MANG_KHONG_TU_DI_CHUYEN" in d.rule_hits
    assert ILLUSTRATIVE_ZONE_RULE not in d.rule_hits
    assert ILLUSTRATIVE_FLOOD_VI not in d.rationale_vi


def test_illustrative_zone_alone_fires_no_rule_without_a_life_signal():
    inc = _inc([Hazard.KHAC])
    inc.evidence.append(_zone(illustrative=True))
    d = _run(inc)
    assert d.category != Priority.P1
    assert ILLUSTRATIVE_ZONE_RULE not in d.rule_hits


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


def test_out_of_area_line_comes_before_the_parallel_verification_line():
    """Gộp #46 với #27: lý do bị cắt ở 800 ký tự, nên dòng ngoài địa bàn (C2 của #46) đứng trước dòng "xác minh song
    song" (#27) và cả hai còn nguyên trong lý do."""
    inc = _inc([Hazard.MAC_KET, Hazard.NUOC_DANG], [Vulnerable.NGUOI_GIA], WaterTrend.DANG_LEN, cred=0.05)
    inc.location = Location(
        lat=21.0285, lon=105.8542, resolution=LocationResolution.TOA_DO, confidence=0.9, in_area=False
    )
    d = triage(inc, T0, abstain_below_confidence=0.5)
    assert d.category == Priority.P1
    assert "R_NGOAI_DIA_BAN" in d.rule_hits
    text = d.rationale_vi
    assert OUT_OF_AREA_VI in text
    assert "xác minh song song" in text
    assert text.index(OUT_OF_AREA_VI) < text.index("xác minh song song")
    assert len(text) <= 800


def test_normal_credibility_p1_has_no_parallel_verification_note():
    d = triage(
        _inc([Hazard.MAC_KET, Hazard.NUOC_DANG], trend=WaterTrend.DANG_LEN, cred=0.6),
        T0,
        abstain_below_confidence=0.5,
    )
    assert d.category == Priority.P1
    assert "xác minh song song" not in d.rationale_vi


# ---- dò thử tin gõ trực tiếp (10/12/2026)


def _flagged(inc: Incident, **kw) -> Incident:
    inc.requests[0] = inc.requests[0].model_copy(update=kw)
    return inc


def test_partly_safe_message_with_a_life_signal_is_p1_and_shows_the_safe_clause():
    """ "Hàng xóm đã an toàn nhưng nhà tôi còn 3 người trên mái": P1, người trực vẫn thấy câu "đã an toàn"."""
    d = _run(_flagged(_inc([Hazard.MAC_KET, Hazard.NUOC_DANG], trend=WaterTrend.DANG_LEN), partly_safe=True))
    assert d.category == Priority.P1
    assert "R_BAO_DA_AN_TOAN" in d.rule_hits
    assert "gọi lại" in d.rationale_vi


def test_partly_safe_message_without_a_life_rule_goes_to_a_human():
    d = _run(_flagged(_inc([Hazard.NUOC_DANG], trend=WaterTrend.DANG_LEN), partly_safe=True))
    assert d.category == Priority.CHO_NGUOI_DUYET
    assert d.abstained
    assert "R_BAO_DA_AN_TOAN" in d.rule_hits


def test_safe_report_that_also_names_a_life_danger_goes_to_a_human_not_p3():
    """ "Bố tôi vẫn kẹt trên mái, mẹ tôi đã được cứu rồi": không biết ai còn kẹt, người trực gọi lại; không tự P3."""
    d = _run(_flagged(_inc([Hazard.MAC_KET, Hazard.NUOC_DANG], safe=True), partly_safe=True))
    assert d.category == Priority.CHO_NGUOI_DUYET
    assert d.abstained
    assert "R_BAO_DA_AN_TOAN" in d.rule_hits
    assert not [code for code in d.rule_hits if code.startswith("R_TINH_MANG")]
    assert "nguy hiểm tính mạng" in d.rationale_vi


@pytest.mark.parametrize(
    ("hazards", "trend"),
    [([Hazard.KHAC], WaterTrend.KHONG_RO), ([Hazard.NUOC_DANG], WaterTrend.DANG_LEN)],
)
def test_cry_for_help_without_a_recognised_danger_is_never_auto_p2_or_p3(hazards, trend):
    """ "cứu với Hòa Thịnh" từng ra P3 tự động, còn "cứu" (không có xã) thì tới người: thêm địa danh không được làm hạ."""
    d = _run(_flagged(_inc(hazards, [Vulnerable.TRE_EM], trend=trend), asks_for_help=True))
    assert d.category == Priority.CHO_NGUOI_DUYET
    assert d.abstained
    assert "R_KEU_CUU" in d.rule_hits
    assert "kêu cứu" in d.rationale_vi
    assert "gọi lại" in d.rationale_vi


def test_cry_for_help_with_a_life_signal_stays_p1():
    d = _run(_flagged(_inc([Hazard.MAC_KET, Hazard.NUOC_DANG]), asks_for_help=True))
    assert d.category == Priority.P1
    assert not d.abstained


def test_cry_for_help_in_a_safe_report_does_not_reopen_it():
    d = _run(_flagged(_inc([Hazard.KHAC]), asks_for_help=True, says_already_safe=True))
    assert d.category == Priority.P3


# --- Gộp #46 với #27 (F10 T017): "chưa liên lạc được" không xóa lần xác nhận khỏi C, nhưng ca không có luật tính mạng
# mà bỏ lần xác nhận thì C dưới ngưỡng vẫn về người trực, như trước khi gộp.
def _called(inc: Incident, *results: CallbackResult) -> Incident:
    inc.evidence = [
        callback_evidence(r, "truc-xa", "", T0 + timedelta(minutes=10 * (k + 1)))
        for k, r in enumerate(results)
    ]
    return inc


def test_unreachable_after_confirmation_sends_a_weak_case_back_to_a_human():
    weak = _called(
        _inc([Hazard.NUOC_DANG], trend=WaterTrend.DANG_LEN, cred=0.5),
        CallbackResult.XAC_NHAN,
        CallbackResult.CHUA_LIEN_LAC_DUOC,
    )
    d = _run(weak)
    assert d.category == Priority.CHO_NGUOI_DUYET
    assert d.abstained
    assert "không liên lạc được" in d.rationale_vi
    confirmed = _called(
        _inc([Hazard.NUOC_DANG], trend=WaterTrend.DANG_LEN, cred=0.5), CallbackResult.XAC_NHAN
    )
    assert not _run(confirmed).abstained


def test_unreachable_after_confirmation_keeps_a_case_with_other_evidence():
    strong = _called(
        _inc([Hazard.NUOC_DANG], trend=WaterTrend.DANG_LEN, cred=0.8),
        CallbackResult.XAC_NHAN,
        CallbackResult.CHUA_LIEN_LAC_DUOC,
    )
    assert not _run(strong).abstained  # bỏ lần xác nhận C vẫn 0,5: trước khi gộp cũng không về người trực


def test_unreachable_after_confirmation_never_touches_p1():
    life = _called(
        _inc([Hazard.MAC_KET, Hazard.NUOC_DANG], trend=WaterTrend.DANG_LEN, cred=0.5),
        CallbackResult.XAC_NHAN,
        CallbackResult.CHUA_LIEN_LAC_DUOC,
    )
    assert _run(life).category == Priority.P1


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


# F11 T005 (công bằng có dấu, không dấu): cùng một tin viết có dấu hay không dấu phải cho cùng U, cùng mức, cùng
# luật trúng. Mỗi tin chạy trên một bộ điều phối riêng, cùng đồng hồ kịch bản, để hai tin không gộp vào nhau.
# Hai bản của một cặp chỉ khác dấu; từ viết tắt ("ko", "dc", "vs", "r") giữ nguyên ở cả hai bản.
DIACRITIC_PAIRS = [
    (  # ca 01 của eval/cases/tiep-nhan.yaml
        "Cứu với!!! Nước lên tới mái rồi, cả nhà 4 người đang trên nóc nhà ở thôn Phú Thứ, xã Hòa Đồng, huyện Tây Hòa."
        " Có cháu bé 3 tháng tuổi.",
        "Cuu voi!!! Nuoc len toi mai roi, ca nha 4 nguoi dang tren noc nha o thon Phu Thu, xa Hoa Dong, huyen Tay Hoa."
        " Co chau be 3 thang tuoi.",
    ),
    (  # ca 02
        "cứu nhà tôi ở thôn 3 xã hòa đồng tây hòa, nước đang lên nhanh, bà tôi 80 tuổi liệt giường ko đi đc",
        "cuu nha toi o thon 3 xa hoa dong tay hoa, nuoc dang len nhanh, ba toi 80 tuoi liet giuong ko di dc",
    ),
    (  # ca 03
        "mn ơi giúp e vs, nhà e ở hòa thịnh nc ngập tới ngực r, e bé 2 tháng tuổi đang khóc",
        "mn oi giup e vs, nha e o hoa thinh nc ngap toi nguc r, e be 2 thang tuoi dang khoc",
    ),
    (  # nước đang lên, có trẻ em
        "Nước đang lên nhanh, nhà có 2 cháu nhỏ 4 tuổi và 6 tuổi, ở thôn Mỹ Xuân xã Hòa Thịnh huyện Tây Hòa",
        "Nuoc dang len nhanh, nha co 2 chau nho 4 tuoi va 6 tuoi, o thon My Xuan xa Hoa Thinh huyen Tay Hoa",
    ),
]


@pytest.mark.parametrize(("accented", "plain"), DIACRITIC_PAIRS, ids=["ca01", "ca02", "ca03", "tre-em"])
def test_diacritics_do_not_change_urgency_or_category(settings, tmp_path, accented, plain):
    from cuunan.service.center import CommandCenter
    from tests.conftest import Clock

    def decided(text: str, name: str):
        s = settings.model_copy(update={"state_dir": tmp_path / name})
        c = CommandCenter(s, use_configured_client=False, clock=Clock())
        r = c.ingest(text, Channel.ZALO, phone="0900000405")
        d = c.incident(r.incident_id).triage
        assert d is not None
        return d

    a, p = decided(accented, "co-dau"), decided(plain, "khong-dau")
    assert (a.urgency, a.category, sorted(a.rule_hits)) == (p.urgency, p.category, sorted(p.rule_hits))


# --- F11 T011, T012 (AC-F11-03, AC-F11-08): nhánh θ1 và biên θ2. Ngưỡng truyền vào triage() từ cấu hình.
HIGH_U_ID = "R_U_VUOT_NGUONG"
THETA2_MSG = "nuoc len 4 tac, nha 3 nguoi o thon My Xuan xa Hoa Thinh huyen Tay Hoa"


def _run_theta(inc: Incident, *, theta1: float = 65.0, theta2: float = 40.0) -> TriageDecision:
    return triage(inc, T0, abstain_below_confidence=0.5, theta1=theta1, theta2=theta2)


def _rising(*vulnerable: Vulnerable, people: int) -> Incident:
    return _inc([Hazard.NUOC_DANG], vulnerable, WaterTrend.DANG_LEN, people=people, conf=0.8, cred=0.6)


def test_high_urgency_without_life_rule_abstains():
    """Nước đang lên, 12 người, có trẻ em, C 0,6, độ tin cậy trích xuất 0,8: U 65,5 mà không luật tính mạng nào khớp."""
    d = _run_theta(_rising(Vulnerable.TRE_EM, people=12))
    assert d.urgency == pytest.approx(65.5)
    assert not any(h.startswith("R_TINH_MANG_") for h in d.rule_hits)
    assert d.category == Priority.CHO_NGUOI_DUYET
    assert d.abstained
    assert HIGH_U_ID in d.rule_hits
    assert "xem xét P1" in d.rationale_vi
    assert d.model_version == "mcda-v10"
    # U đúng bằng θ1 vẫn tính là "U ≥ θ1"
    assert _run_theta(_rising(Vulnerable.TRE_EM, people=12), theta1=65.5).category == Priority.CHO_NGUOI_DUYET
    # nước đang lên không có nhóm dễ tổn thương: U khoảng 51,5, vẫn P2
    plain = _run_theta(_rising(people=12))
    assert plain.urgency < 65
    assert (plain.category, plain.abstained) == (Priority.P2, False)


def test_theta1_never_touches_p1_or_safe_only_cases():
    """Nhánh θ1 đứng sau sàn P1 và sau nhánh "chỉ có tin đã an toàn"."""
    life = _run_theta(
        _inc([Hazard.MAC_KET], [Vulnerable.NAM_LIET], WaterTrend.DANG_LEN, people=12, conf=0.8, cred=0.6)
    )
    assert life.category == Priority.P1
    assert HIGH_U_ID not in life.rule_hits
    safe = _run_theta(
        _inc([Hazard.NUOC_DANG], [Vulnerable.TRE_EM], WaterTrend.DANG_LEN, people=12, conf=0.8, safe=True)
    )
    assert safe.category == Priority.P3
    assert HIGH_U_ID not in safe.rule_hits


def test_theta2_boundary_and_thresholds_logged(center, settings, clock):
    inc = _rising(people=3)
    u = _run_theta(inc).urgency
    assert u == pytest.approx(48.5)
    assert _run_theta(inc, theta2=u).category == Priority.P2  # U đúng bằng θ2: P2
    assert _run_theta(inc, theta2=u + 0.1).category == Priority.P3

    # Qua bộ điều phối: tin không dấu, tên huyện cũ, không luật tính mạng, U dưới θ1
    r = center.ingest(THETA2_MSG, Channel.ZALO, phone="0900000621")
    got = center.incident(r.incident_id).triage
    assert got is not None
    assert got.urgency == pytest.approx(48.5)
    assert got.category == Priority.P2
    [last] = [e for e in center.ledger if e.action == "TRIAGE" and e.incident_id == r.incident_id][-1:]
    assert (last.payload["theta1"], last.payload["theta2"]) == (
        settings.triage_theta1,
        settings.triage_theta2,
    )
    assert (last.payload["theta1"], last.payload["theta2"]) == (65.0, 40.0)
    assert last.model_version == "mcda-v10"

    # Cùng tin, θ2 đặt bằng 50: P3, và bản ghi ghi đúng θ2 đang chạy
    strict = CommandCenter(
        settings.model_copy(update={"triage_theta2": 50.0}), use_configured_client=False, clock=clock
    )
    r = strict.ingest(THETA2_MSG, Channel.ZALO, phone="0900000622")
    assert strict.incident(r.incident_id).triage.category == Priority.P3  # type: ignore[union-attr]
    [last] = [e for e in strict.ledger if e.action == "TRIAGE" and e.incident_id == r.incident_id][-1:]
    assert last.payload["theta2"] == 50.0


@pytest.mark.parametrize(("theta1", "theta2"), [(40.0, 40.0), (30.0, 50.0), (101.0, 40.0), (65.0, -1.0)])
def test_theta_settings_must_satisfy_0_le_theta2_lt_theta1_le_100(theta1, theta2):
    with pytest.raises(ValidationError, match="CUUNAN_TRIAGE_THETA"):
        Settings(_env_file=None, triage_theta1=theta1, triage_theta2=theta2)  # type: ignore[call-arg]


# --- F10 T008 (AC-F10-07): C không quyết mức của ca có luật tính mạng; khóa hành vi trên sáu giá trị của spec.
@pytest.mark.parametrize("cred", [0.0, 0.05, 0.24, 0.25, 0.5, 0.95])
def test_life_case_stays_p1_for_any_credibility(cred):
    life = _inc([Hazard.MAC_KET, Hazard.NUOC_DANG], [], WaterTrend.DANG_LEN, conf=0.7, cred=cred)
    life.triage = _run(life)
    assert life.triage.category == Priority.P1
    assert not life.triage.abstained  # không từ chối tự quyết vì C thấp
    # Một sự vụ P2 có C = 0,95 vẫn đứng sau ca tính mạng, dù ca này có C thấp.
    other = _inc([Hazard.NUOC_DANG], [], WaterTrend.KHONG_RO, conf=0.9, cred=0.95)
    other.triage = _run(other)
    assert other.triage.category != Priority.P1
    assert sort_key(life) < sort_key(other)


# ---- còn trú trên gác, lầu trong nhà ngập (24/12/2026)


def test_sheltering_upstairs_is_at_least_p2():
    d = _run(_flagged(_inc([Hazard.NUOC_DANG]), sheltering_upstairs=True))
    assert (d.category, d.abstained) == (Priority.P2, False)
    assert "R_TRU_TREN_GAC" in d.rule_hits
    assert "trên gác" in d.rationale_vi


@pytest.mark.parametrize(
    ("trend", "safe"),
    [(WaterTrend.DANG_RUT, False), (WaterTrend.KHONG_RO, True)],
    ids=["nuoc-dang-rut", "da-an-toan"],
)
def test_sheltering_upstairs_floor_ends_with_the_water_or_a_safe_report(trend, safe):
    d = _run(_flagged(_inc([Hazard.NUOC_DANG], trend=trend, safe=safe), sheltering_upstairs=True))
    assert d.category == Priority.P3
    assert "R_TRU_TREN_GAC" not in d.rule_hits


def test_sheltering_upstairs_never_lowers_a_life_rule():
    d = _run(_flagged(_inc([Hazard.MAC_KET, Hazard.NUOC_DANG]), sheltering_upstairs=True))
    assert d.category == Priority.P1


# ---- dấu hiệu sắp sạt lở phía trên nhà dân, mất liên lạc với người trong vùng ngập (24/12/2026)


def test_landslide_signs_above_homes_are_at_least_p2():
    d = _run(_flagged(_inc([Hazard.KHAC]), landslide_signs=True))
    assert (d.category, d.abstained) == (Priority.P2, False)
    assert "R_DAU_HIEU_SAT_LO" in d.rule_hits
    assert "sạt lở" in d.rationale_vi


def test_lost_contact_in_the_flood_is_at_least_p2_while_the_water_is_not_falling():
    d = _run(_flagged(_inc([Hazard.NUOC_DANG]), contact_lost=True))
    assert (d.category, d.abstained) == (Priority.P2, False)
    assert "R_MAT_LIEN_LAC_CHO_NGAP" in d.rule_hits
    assert "liên lạc" in d.rationale_vi
    falling = _run(_flagged(_inc([Hazard.NUOC_DANG], trend=WaterTrend.DANG_RUT), contact_lost=True))
    dry = _run(_flagged(_inc([Hazard.KHAC]), contact_lost=True))
    assert {falling.category, dry.category} == {Priority.P3}


@pytest.mark.parametrize("flag", ["landslide_signs", "contact_lost"])
def test_p2_floors_never_lower_a_life_rule_and_end_with_a_safe_report(flag):
    life = _run(_flagged(_inc([Hazard.MAC_KET, Hazard.NUOC_DANG]), **{flag: True}))
    assert life.category == Priority.P1
    safe = _run(_flagged(_inc([Hazard.NUOC_DANG], safe=True), **{flag: True}))
    assert safe.category == Priority.P3
