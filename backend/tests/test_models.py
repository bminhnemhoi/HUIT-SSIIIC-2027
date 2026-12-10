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


# --- F01 T013 (AC-F01-03, AC-F01-11): vùng hoạt động Đắk Lắk truyền qua ngữ cảnh kiểm tra của Pydantic.
@pytest.mark.xfail(
    strict=True,
    reason="chờ F01 T016 (Vai B, nhánh fix/gd0-an-toan): chưa có OperatingArea và kiểm vùng hoạt động",
)
def test_out_of_area_coordinates_rejected_with_ask_back():
    from cuunan.domain.models import OperatingArea  # type: ignore[attr-defined]

    ctx = {
        "operating_area": OperatingArea(
            boxes=((12.15, 13.75, 107.45, 109.50),), buffer_km=10.0, label="Đắk Lắk"
        )
    }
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
    ha_noi = {"raw_text": text, "lat": 21.0285, "lon": 105.8542, "resolution": LocationResolution.TOA_DO}
    with pytest.raises(ValidationError, match="hỏi lại người dân"):
        ExtractedRequest.model_validate({**base, "location": ha_noi}, context=ctx)
    hoa_thinh = {"raw_text": text, "lat": 12.8896, "lon": 109.2570, "resolution": LocationResolution.TOA_DO}
    ok = ExtractedRequest.model_validate({**base, "location": hoa_thinh}, context=ctx)
    assert ok.location.lat == 12.8896
