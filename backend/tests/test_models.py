from datetime import datetime

import pytest
from pydantic import ValidationError

from cuunan.domain.enums import (
    ActorKind,
    CallbackResult,
    Channel,
    EvidenceType,
    Hazard,
    LocationResolution,
    Priority,
    ResultSource,
)
from cuunan.domain.models import (
    CitizenMessage,
    DispatchPlan,
    EvidenceItem,
    ExtractedRequest,
    Location,
    RawMessage,
    TriageDecision,
)
from tests.conftest import T0


def _triage(**kw):
    base = {
        "incident_id": "inc-1",
        "urgency": 50,
        "credibility": 0.5,
        "actionability": 0.5,
        "criteria": {},
        "category": Priority.P2,
        "abstained": False,
        "rule_hits": [],
        "rationale_vi": "x",
        "evidence_ids": ["ev-1"],
        "ruleset_version": "r",
        "model_version": "m",
    }
    return TriageDecision(**{**base, **kw})


class TestLocation:
    def test_lat_without_lon_rejected(self):
        with pytest.raises(ValidationError, match="cùng có"):
            Location(lat=13.0, resolution=LocationResolution.TOA_DO)

    def test_outside_vietnam_rejected(self):
        with pytest.raises(ValidationError, match="ngoài lãnh thổ"):
            Location(lat=35.0, lon=139.0, resolution=LocationResolution.TOA_DO)

    def test_coordinates_with_unknown_resolution_rejected(self):
        with pytest.raises(ValidationError):
            Location(lat=13.0, lon=109.0, resolution=LocationResolution.KHONG_RO)

    def test_usable_requires_sub_commune_resolution(self):
        assert not Location(lat=13.0, lon=109.0, resolution=LocationResolution.XA).usable
        assert Location(lat=13.0, lon=109.0, resolution=LocationResolution.TOA_DO).usable

    def test_radius_and_area_verdict_need_coordinates(self):
        with pytest.raises(ValidationError, match="chưa có tọa độ"):
            Location(uncertainty_m=50)
        with pytest.raises(ValidationError, match="chưa có tọa độ"):
            Location(in_area=False)
        with pytest.raises(ValidationError):
            Location(lat=13.0, lon=109.0, resolution=LocationResolution.TOA_DO, uncertainty_m=-1)

    def test_out_of_area_coordinates_are_not_usable(self):
        far = Location(lat=21.03, lon=105.85, resolution=LocationResolution.TOA_DO, in_area=False)
        assert not far.usable


class TestExtractedRequest:
    def _req(self, **kw):
        base = {
            "report_id": "m1",
            "channel": Channel.ZALO,
            "received_at": T0,
            "hazards": [Hazard.NUOC_DANG],
            "location": Location(),
            "extraction_confidence": 0.7,
            "source": ResultSource.RULES,
            "model_version": "t",
        }
        return ExtractedRequest(**{**base, **kw})

    def test_missing_location_and_contact_are_flagged(self):
        r = self._req()
        assert "location" in r.missing_fields
        assert "contact" in r.missing_fields

    def test_out_of_area_location_counts_as_missing(self):
        """F01 tiêu chí 3: tọa độ ngoài địa bàn thì hỏi lại người dân, như khi chưa có vị trí."""
        far = Location(
            lat=21.0285, lon=105.8542, resolution=LocationResolution.TOA_DO, confidence=0.9, in_area=False
        )
        assert "location" in self._req(location=far).missing_fields
        near = far.model_copy(update={"lat": 12.89, "lon": 109.26, "in_area": True})
        assert "location" not in self._req(location=near).missing_fields

    def test_hazards_required(self):
        with pytest.raises(ValidationError):
            self._req(hazards=[])

    def test_people_count_bounds(self):
        with pytest.raises(ValidationError):
            self._req(people_count=0)

    def test_victim_cannot_be_trapped_and_safe(self):
        with pytest.raises(ValidationError, match="mâu thuẫn"):
            self._req(hazards=[Hazard.MAC_KET], says_already_safe=True, reporter_is_victim=True)

    def test_extra_fields_forbidden(self):
        with pytest.raises(ValidationError):
            self._req(made_up_field=1)

    def test_raw_message_requires_timezone(self):
        with pytest.raises(ValidationError, match="múi giờ"):
            RawMessage(channel=Channel.WEB, received_at=datetime(2025, 11, 19, 21, 0), text="cuu")


class TestTriageDecision:
    def test_system_p1_requires_life_rule(self):
        with pytest.raises(ValidationError, match="R_TINH_MANG"):
            _triage(category=Priority.P1)

    def test_system_p1_with_life_rule_ok(self):
        assert _triage(category=Priority.P1, rule_hits=["R_TINH_MANG_CAP_CUU_Y_TE"]).category == Priority.P1

    def test_human_p1_without_rule_needs_reason(self):
        with pytest.raises(ValidationError, match="lý do"):
            _triage(category=Priority.P1, decided_by=ActorKind.HUMAN)
        assert _triage(category=Priority.P1, decided_by=ActorKind.HUMAN, override_reason="gọi lại xác nhận")

    def test_abstained_must_wait_for_human(self):
        with pytest.raises(ValidationError):
            _triage(abstained=True, category=Priority.P2)

    def test_evidence_required(self):
        with pytest.raises(ValidationError):
            _triage(evidence_ids=[])


def test_dispatch_plan_needs_approver_once_decided():
    with pytest.raises(ValidationError, match="approver_id"):
        DispatchPlan(solver="vroom", solver_version="x", assignments=[], status="DA_DUYET", created_at=T0)


def test_callback_evidence_consistency():
    with pytest.raises(ValidationError):
        EvidenceItem(type=EvidenceType.GOI_LAI, detail="x", source="y", at=T0)
    with pytest.raises(ValidationError):
        EvidenceItem(
            type=EvidenceType.MUA, detail="x", source="y", at=T0, callback_result=CallbackResult.XAC_NHAN
        )


def test_citizen_message_ticket_format_and_automated_label():
    with pytest.raises(ValidationError):
        CitizenMessage(ticket_code="ab", contact_ref=None, channel=Channel.SMS, template_id="T", body_vi="x")
    m = CitizenMessage(
        ticket_code="ABC234", contact_ref=None, channel=Channel.SMS, template_id="T", body_vi="x"
    )
    assert m.automated is True


# --- F01 T013 (AC-F01-03, AC-F01-11): vùng hoạt động Đắk Lắk. Đã làm ở #46 (hợp đồng C2, geo/area.py), nên bỏ xfail.
# Bản chốt khác bản nháp spec: validator không từ chối tọa độ ngoài địa bàn. geo/locate.py đặt ``Location.in_area``
# bằng ``OperatingArea.contains``; tọa độ được giữ để người trực thấy, tin bị coi là thiếu vị trí (hỏi lại người dân)
# và vị trí không dùng để điều đội. Chỉ tọa độ ngoài lãnh thổ Việt Nam mới bị validator chặn.
def test_out_of_area_coordinates_flagged_with_ask_back():
    from cuunan.geo.area import OperatingArea

    # khung bao: vĩ độ nhỏ, kinh độ nhỏ, vĩ độ lớn, kinh độ lớn
    area = OperatingArea(boxes=((12.15, 107.45, 13.75, 109.50),))
    base = {
        "report_id": "m1",
        "channel": Channel.ZALO,
        "received_at": T0,
        "hazards": [Hazard.NUOC_DANG],
        "extraction_confidence": 0.7,
        "source": ResultSource.RULES,
        "model_version": "t",
    }
    text = "cuu voi nha o thon My Xuan xa Hoa Thinh huyen Tay Hoa Phu Yen"

    def located(lat: float, lon: float) -> ExtractedRequest:
        loc = {
            "raw_text": text,
            "lat": lat,
            "lon": lon,
            "resolution": LocationResolution.TOA_DO,
            "confidence": 0.9,
            "uncertainty_m": 50.0,
            "in_area": area.contains(lat, lon),
        }
        return ExtractedRequest.model_validate({**base, "location": loc})

    ha_noi = located(21.0285, 105.8542)
    assert ha_noi.location.in_area is False
    assert ha_noi.location.lat == 21.0285  # giữ ghim để người trực xác minh, không tự đoán vị trí khác
    assert "location" in ha_noi.missing_fields  # hỏi lại người dân như khi chưa có vị trí
    assert not ha_noi.location.usable
    hoa_thinh = located(12.8896, 109.2570)
    assert hoa_thinh.location.in_area is True
    assert "location" not in hoa_thinh.missing_fields
    assert hoa_thinh.location.usable
    with pytest.raises(ValidationError, match="hỏi lại người dân"):
        located(1.3521, 103.8198)  # ngoài lãnh thổ Việt Nam
