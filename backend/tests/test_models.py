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
    from cuunan.geo.area import operating_area

    # Địa bàn Đắk Lắk dựng từ danh bạ đơn vị hành chính như lúc chạy (F01 T013), không dựng khung tay trong kiểm thử.
    area = operating_area(["Đắk Lắk"])
    assert area.boxes, "không nạp được địa bàn Đắk Lắk từ danh bạ đơn vị hành chính"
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


# ------------------------------------------------------------------ F01 T043: kiểm kê 15 hợp đồng (AC-F01-25)
# Mỗi hợp đồng của hiến pháp: lớp trong mã, một mẫu hợp lệ, và một thay đổi giữ đúng cấu trúc nhưng sai nghĩa.
# ``VerifiedIncident`` do ``Incident`` đảm nhận; ``SitRep`` và ``CAPAlert`` chờ F17 (data-model.md mục 4).
def _contracts() -> dict[str, tuple[type | None, dict, dict]]:
    from datetime import timedelta

    from cuunan.domain import models as m
    from cuunan.domain.enums import Role, TeamMode, Verdict

    loc = {
        "raw_text": "thôn Mỹ Xuân",
        "lat": 12.8896,
        "lon": 109.257,
        "resolution": LocationResolution.TOA_DO,
    }
    ev = {
        "type": EvidenceType.GOI_LAI,
        "detail": "x",
        "source": "y",
        "at": T0,
        "callback_result": CallbackResult.XAC_NHAN,
    }
    assignment = {"incident_id": "inc-1", "team_id": "doi-1", "mode": TeamMode.DUONG_BO, "eta_minutes": 12.0}
    return {
        "RawMessage": (
            m.RawMessage,
            {"channel": Channel.ZALO, "received_at": T0, "text": "cứu"},
            {"received_at": datetime(2025, 11, 19, 21)},
        ),
        "ExtractedRequest": (
            m.ExtractedRequest,
            {
                "report_id": "m1",
                "channel": Channel.ZALO,
                "received_at": T0,
                "hazards": [Hazard.NUOC_DANG],
                "location": Location(),
                "extraction_confidence": 0.7,
                "source": ResultSource.RULES,
                "model_version": "t",
            },
            {"says_already_safe": True, "hazards": [Hazard.MAC_KET], "reporter_is_victim": True},
        ),
        "Location": (m.Location, loc, {"lon": None}),
        "EvidenceItem": (m.EvidenceItem, ev, {"callback_result": None}),
        "VerifiedIncident": (
            m.Incident,
            {"report_ids": ["m1"], "location": Location(), "first_reported_at": T0, "last_update_at": T0},
            {"last_update_at": T0 - timedelta(hours=1)},
        ),
        "TriageDecision": (
            m.TriageDecision,
            {
                "incident_id": "inc-1",
                "urgency": 50,
                "credibility": 0.5,
                "actionability": 0.5,
                "criteria": {},
                "category": Priority.P2,
                "abstained": False,
                "rationale_vi": "x",
                "evidence_ids": ["ev-1"],
                "ruleset_version": "r",
                "model_version": "m",
            },
            {"category": Priority.P1},
        ),
        "Team": (
            m.Team,
            {
                "team_id": "doi-1",
                "name": "Đội 1",
                "mode": TeamMode.CA_NO,
                "capacity": 6,
                "lat": 12.9,
                "lon": 109.2,
            },
            {"lat": 1.0, "lon": 1.0},
        ),
        "Assignment": (m.Assignment, assignment, {"team_id": "  "}),
        "DispatchPlan": (
            m.DispatchPlan,
            {
                "solver": "greedy",
                "solver_version": "1",
                "assignments": [m.Assignment(**assignment)],
                "created_at": T0,
            },
            {"status": "DA_DUYET"},
        ),
        "CitizenMessage": (
            m.CitizenMessage,
            {
                "ticket_code": "AB12CD",
                "contact_ref": None,
                "channel": Channel.SMS,
                "template_id": "TIEP_NHAN",
                "body_vi": "Đã nhận.",
            },
            {"body_vi": "Gọi lại cho bà ở số 0900000123"},
        ),
        "ProposedAction": (
            m.ProposedAction,
            {
                "action": "GIAO_NHIEM_VU",
                "actor_kind": ActorKind.HUMAN,
                "actor_id": "chi-huy-a",
                "actor_role": Role.CHI_HUY,
                "incident_id": "inc-1",
            },
            {"incident_id": None},
        ),
        "PolicyVerdict": (
            m.PolicyVerdict,
            {"rule_id": "POL-001", "verdict": Verdict.CHO_PHEP, "reason_vi": "được"},
            {"rule_id": "R_TINH_MANG"},
        ),
        "DecisionLogEntry": (
            m.DecisionLogEntry,
            {
                "seq": 0,
                "at": T0,
                "actor_kind": ActorKind.SYSTEM,
                "actor_id": "he-thong",
                "action": "INGEST",
                "ruleset_version": "r",
                "prev_hash": "0" * 64,
                "hash": "a" * 64,
            },
            {"prev_hash": "khong-phai-bam"},
        ),
        "SitRep": (m.SitRep, _sitrep().model_dump(), {"fingerprint": "b" * 64}),
        "CAPAlert": (m.CAPAlert, _cap_alert(), {"sender": "cuunan@example.com"}),
    }


def _cap_alert() -> dict:
    return {
        "identifier": "cuunan-20251119T210000",
        "sender": "ban-truc.dien-tap",
        "sent": T0,
        "status": "Exercise",
        "msg_type": "Alert",
        "references": [],
        "area_count": 0,
        "xml": "<alert/>",
    }


def _sitrep():
    """F17 data-model mục 2: một bản nháp dựng từ kho trống, dấu vết tính từ nội dung."""
    from cuunan.domain.models import SitRep
    from cuunan.reports import sitrep_numbers

    return SitRep.build(
        report_id="rp-1",
        created_at=T0,
        created_by="truc-b",
        numbers=sitrep_numbers([], [], T0),
        text_vi="BÁO CÁO NHANH",
        text_source="mau",
        template_id="mau-doi",
        mode="OFFLINE",
        cap=_cap_alert(),
    )


CONTRACT_NAMES = list(_contracts())


def _contract(name: str):
    return _contracts()[name]


def test_contract_inventory():
    assert len(CONTRACT_NAMES) == 15
    assert all(cls is not None for cls, *_ in _contracts().values())  # SitRep, CAPAlert có từ F17 T004


@pytest.mark.parametrize("name", CONTRACT_NAMES)
def test_contract_forbids_unknown_fields(name):
    cls, valid, _ = _contract(name)
    assert cls.model_config.get("extra") == "forbid"
    cls(**valid)
    with pytest.raises(ValidationError, match="Extra inputs are not permitted"):
        cls(**valid, truong_la="x")


@pytest.mark.parametrize("name", CONTRACT_NAMES)
def test_contract_rejects_well_formed_but_wrong_meaning(name):
    cls, valid, wrong = _contract(name)
    with pytest.raises(ValidationError):
        cls(**{**valid, **wrong})


def test_proposed_action_accepts_mode_change():
    """AC-F01-27 (F01 T052, phần DOI_CHE_DO): đề xuất đổi chế độ của người chỉ huy được nhận; loại hành động không có
    trong danh sách vẫn bị từ chối. Kênh ``ra_soat`` (AC-F01-28) chờ F38 câu hỏi Q3."""
    from cuunan.domain.enums import Role
    from cuunan.domain.models import ProposedAction

    change = ProposedAction(
        action="DOI_CHE_DO",
        actor_kind=ActorKind.HUMAN,
        actor_id="cb-chihuy-01",
        actor_role=Role.CHI_HUY,
        payload={
            "from_mode": "ONLINE",
            "to_mode": "OFFLINE",
            "direction": "ha",
            "reason": "mất mạng diện rộng",
        },
    )
    assert change.action == "DOI_CHE_DO"
    with pytest.raises(ValidationError, match="action"):
        ProposedAction(
            action="XOA_NHAT_KY",  # type: ignore[arg-type]
            actor_kind=ActorKind.HUMAN,
            actor_id="cb-chihuy-01",
            actor_role=Role.CHI_HUY,
        )


def test_channel_has_household_review():
    """AC-F01-28 (F01 T052; F38 câu hỏi Q3, Vai A duyệt 22/12/2026): kênh ``ra_soat`` cho sự vụ mở từ rà soát hộ.

    Tin kênh ``ra_soat`` dựng được ``RawMessage``; từ vựng kênh của lõi miền, lược đồ lưu trữ, kiểu dữ liệu của giao
    diện (viết tay và sinh từ OpenAPI) và nhãn tiếng Việt là cùng một tập, nên thêm kênh ở một nơi mà quên nơi khác thì đỏ.
    """
    import re
    from pathlib import Path

    root = Path(__file__).resolve().parents[2]

    def values(path: str, pattern: str, item: str) -> set[str]:
        text = (root / path).read_text(encoding="utf-8")
        m = re.search(pattern, text, re.S)
        assert m, f"không thấy từ vựng kênh trong {path}"
        return set(re.findall(item, m.group(1), re.M))

    msg = RawMessage(channel="ra_soat", received_at=T0, text="kiểm tra hộ theo sổ")
    assert msg.channel is Channel.RA_SOAT
    core = {c.value for c in Channel}
    assert "ra_soat" in core
    storage = values("infra/db/schema.sql", r"CREATE TYPE channel AS ENUM \(([^)]*)\)", r"'([a-z_]+)'")
    web_types = values("web/src/lib/api/types.ts", r"export type Channel = ([^;]+);", r'"([a-z_]+)"')
    generated = values("web/src/lib/api/schema.d.ts", r"\bChannel: ([^;]+);", r'"([a-z_]+)"')
    labels = values(
        "web/src/lib/vocab.ts", r"CHANNEL_VI: Record<Channel, string> = \{([^}]*)\}", r"^\s*([a-z_]+):"
    )
    assert core == storage == web_types == generated == labels


class TestNewSemanticChecks:
    """T044, T045: các ràng buộc ngữ nghĩa mới, mỗi ràng buộc một ca ngoài ca chung ở trên."""

    def test_a_person_without_a_role_still_reaches_the_policy_gate(self):
        """Không chặn ở hợp đồng: luật chính sách từ chối người không vai và ghi lần chặn (POL-001, POL-005, POL-011)."""
        from cuunan.domain.models import ProposedAction

        ProposedAction(
            action="XUAT_BAO_CAO",
            actor_kind=ActorKind.HUMAN,
            actor_id="khong-ro-danh-tinh",
            payload={"audience": "noi_bo"},
        )

    def test_plan_wide_assignment_check_names_the_plan(self):
        from cuunan.domain.models import ProposedAction

        ProposedAction(
            action="GIAO_NHIEM_VU", actor_kind=ActorKind.HUMAN, actor_id="u", payload={"plan_id": "plan-1"}
        )

    @pytest.mark.parametrize("action", ["GIAO_NHIEM_VU", "DOI_MUC_UU_TIEN", "DAT_TRANG_THAI"])
    def test_incident_actions_name_the_incident(self, action):
        from cuunan.domain.models import ProposedAction

        with pytest.raises(ValidationError, match="incident_id"):
            ProposedAction(action=action, actor_kind=ActorKind.SYSTEM, actor_id="he-thong")

    def test_policy_verdict_has_a_reason(self):
        from cuunan.domain.enums import Verdict
        from cuunan.domain.models import PolicyVerdict

        with pytest.raises(ValidationError):
            PolicyVerdict(rule_id="POL-001", verdict=Verdict.CHAN, reason_vi="   ")

    def test_ledger_hash_is_hex_or_an_unhashed_draft(self):
        from cuunan.domain.models import DecisionLogEntry

        base = {
            "seq": 0,
            "at": T0,
            "actor_kind": ActorKind.SYSTEM,
            "actor_id": "he-thong",
            "action": "INGEST",
            "ruleset_version": "r",
            "prev_hash": "0" * 64,
        }
        DecisionLogEntry(**base, hash="")  # bản nháp trước khi băm (ledger._draft)
        with pytest.raises(ValidationError, match="hash"):
            DecisionLogEntry(**base, hash="ABC")

    def test_citizen_message_uses_a_template_code(self):
        with pytest.raises(ValidationError):
            CitizenMessage(
                ticket_code="AB12CD", contact_ref=None, channel=Channel.SMS, template_id="", body_vi="x"
            )

    def test_assignment_names_incident_and_team(self):
        from cuunan.domain.enums import TeamMode
        from cuunan.domain.models import Assignment

        with pytest.raises(ValidationError):
            Assignment(incident_id="", team_id="doi-1", mode=TeamMode.DI_BO, eta_minutes=5)


# ------------------------------------------------------------------ F01 T051: tin gốc dài và vị trí tự gửi (AC-F01-26)
def test_raw_message_keeps_long_text_and_reported_location():
    import re
    from pathlib import Path

    from cuunan.domain import models as m

    base = {"channel": Channel.ZALO, "received_at": T0}
    long_text = ("Cứu " * 2_500)[:-1] + "!"  # không có khoảng trắng ở hai đầu: được nhận nguyên văn
    assert len(long_text) == 10_000
    assert m.RawMessage(**base, text=long_text).text == long_text
    with pytest.raises(ValidationError):
        m.RawMessage(**base, text="x" * 10_001)

    pin = m.ReportedLocation(lat=12.8896, lon=109.2570, accuracy_m=25, source="pin")
    msg = m.RawMessage(**base, text="cứu", reported_location=pin)
    assert msg.reported_location == pin
    assert m.RawMessage.model_validate(msg.model_dump(mode="json")).reported_location == pin
    m.ReportedLocation(lat=12.8896, lon=109.2570, source="device")  # độ chính xác không bắt buộc
    for bad in (
        {"accuracy_m": 0, "source": "pin"},
        {"accuracy_m": 25, "source": "gps"},
        {"lat": 91, "source": "pin"},
    ):
        with pytest.raises(ValidationError):
            m.ReportedLocation(**{"lat": 12.8896, "lon": 109.2570, **bad})
    with pytest.raises(ValidationError, match="Extra inputs"):
        m.ReportedLocation(lat=12.8896, lon=109.2570, source="pin", plus_code="7Q9X+")
    assert m.RawMessage(**base, text="cứu").reported_location is None  # tin cũ, S1: như trước

    schema = (Path(__file__).resolve().parents[2] / "infra" / "db" / "schema.sql").read_text(encoding="utf-8")
    report = schema.split("CREATE TABLE report (", 1)[1].split(");", 1)[0]
    assert re.search(r"^\s*reported_location\s+jsonb\b", report, re.MULTILINE)


# ------------------------------------------------------------------ F18 T027 (AC-F18-11): thiếu ngữ cảnh thì đóng
@pytest.mark.parametrize(
    ("action", "payload", "missing"),
    [
        ("DOI_MUC_UU_TIEN", {"to": "P2"}, "from"),
        ("DOI_MUC_UU_TIEN", {"from": "P1"}, "to"),
        ("DAT_TRANG_THAI", {"reason": "x"}, "to"),
        ("GOI_LLM_DAM_MAY", {}, "text"),
        ("XUAT_BAO_CAO", {"format": "CAP-1.2"}, "audience"),
    ],
)
def test_proposed_action_requires_context_keys(action, payload, missing):
    from cuunan.domain.models import ProposedAction

    with pytest.raises(ValidationError, match=f"thiếu khóa ngữ cảnh.*{missing}"):
        ProposedAction(
            action=action, actor_kind=ActorKind.SYSTEM, actor_id="s", incident_id="inc-1", payload=payload
        )
    ProposedAction(  # đủ khóa thì được; giá trị None vẫn là có khóa (chưa xếp mức thì from là None)
        action=action,
        actor_kind=ActorKind.SYSTEM,
        actor_id="s",
        incident_id="inc-1",
        payload={**payload, missing: None},
    )


# --- F09 T002: cờ "có thể trùng" (DuplicateCandidate) và hai trường mới của Incident (data-model F09 mục 1).
def _candidate(**kw):
    from cuunan.domain.models import DuplicateCandidate

    base = {
        "incident_id": "inc-khac",
        "ticket_code": "K7QH2M",
        "score": 0.5,
        "reasons": ["cùng thôn Mỹ Xuân"],
        "kind": "VUNG_BIEN",
        "msg_id": "msg-1",
        "flagged_at": T0,
    }
    return DuplicateCandidate(**{**base, **kw})


def _incident_with(**kw):
    from cuunan.domain.models import Incident

    return Incident(
        incident_id="inc-nay",
        report_ids=["r1"],
        location=Location(),
        first_reported_at=T0,
        last_update_at=T0,
        **kw,
    )


class TestDuplicateCandidate:
    def test_valid_candidate_and_defaults(self):
        inc = _incident_with()
        assert inc.possible_duplicates == []
        assert inc.split_from is None
        inc = _incident_with(possible_duplicates=[_candidate()], split_from="inc-goc")
        assert inc.possible_duplicates[0].kind == "VUNG_BIEN"

    @pytest.mark.parametrize(
        "wrong",
        [
            {"score": 1.2},
            {"score": -0.1},
            {"reasons": []},
            {"reasons": ["  "]},
            {"kind": "KHAC"},
            {"flagged_at": datetime(2025, 11, 19, 21, 0)},  # thiếu múi giờ
            {"incident_id": ""},
        ],
    )
    def test_candidate_rejects_wrong_meaning(self, wrong):
        with pytest.raises(ValidationError):
            _candidate(**wrong)

    def test_flag_never_points_to_itself(self):
        with pytest.raises(ValidationError, match="chính sự vụ"):
            _incident_with(possible_duplicates=[_candidate(incident_id="inc-nay")])

    def test_one_flag_per_other_incident(self):
        with pytest.raises(ValidationError, match="một cờ"):
            _incident_with(possible_duplicates=[_candidate(), _candidate(score=0.4)])

    def test_split_from_is_not_itself(self):
        with pytest.raises(ValidationError, match="split_from"):
            _incident_with(split_from="inc-nay")
