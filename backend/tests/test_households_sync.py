"""F38 US4: trạng thái hộ theo sự vụ gắn kèm (AC-F38-14, AC-F38-28, AC-F38-29; contracts/check-incident.md)."""

from __future__ import annotations

from cuunan.domain.enums import ActorKind, CallbackResult, Channel, IncidentState, Role
from cuunan.domain.households import HouseholdState, StatusSource
from cuunan.domain.models import ReportedLocation
from cuunan.domain.state_machine import Actor
from cuunan.service import PlanDecision, ReviewDecision
from tests.test_household_review import hh, load

S = HouseholdState
TRUC_ACTOR = Actor(ActorKind.HUMAN, "truc-xa-b", Role.TRUC_XA)
TEXT = "Cứu với, nước lên tới mái, nhà có bà 85 tuổi nằm liệt"


def _pinned(center, lat, lon) -> str:
    r = center.ingest(
        TEXT, Channel.WEB, reported_location=ReportedLocation(lat=lat, lon=lon, accuracy_m=10, source="pin")
    )
    return r.incident_id


def _assign(center, iid, commander) -> str:
    if center.incident(iid).state == IncidentState.REVIEW:
        center.review(iid, ReviewDecision(action="giu_muc", reason="đã xem, cần cứu"), commander)
    plan = center.propose_dispatch()
    center.decide_plan(plan["plan_id"], PlanDecision(approve=[iid]), commander)
    team = center.incident(iid).assigned_team_id
    assert team is not None
    return team


def _reject(center, iid, commander, reason) -> None:
    """Đường bác bỏ thật: gọi lại báo thông tin sai đưa sự vụ vào hàng duyệt, người chỉ huy bác bỏ."""
    if center.incident(iid).state != IncidentState.REVIEW:
        center.record_callback(
            iid, CallbackResult.SAI_THONG_TIN, "người nghe máy nói không có ai kẹt", TRUC_ACTOR
        )
    center.review(iid, ReviewDecision(action="bac_bo", reason=reason), commander)


def test_household_follows_linked_incident(center, commander, team_lead, clock):
    svc = load(
        center,
        hh("H-DOI", at=(12.8800, 109.2400)),
        hh("H-GOI", at=(12.9000, 109.2800)),
        hh("H-BAC", at=(12.8700, 109.2700)),
    )
    by_team = _pinned(center, 12.8800, 109.2400)
    by_call = _pinned(center, 12.9000, 109.2800)
    rejected = _pinned(center, 12.8700, 109.2700)
    assert {svc.current_state(h) for h in ("H-DOI", "H-GOI", "H-BAC")} == {S.CAN_HO_TRO}

    team = _assign(center, by_team, commander)
    center.team_update(team, by_team, "nhan", team_lead)
    center.team_update(team, by_team, "da_an_toan", team_lead)
    last = svc.history("H-DOI")[-1]
    assert (last.state, last.source, last.incident_id) == (S.DA_KIEM_TRA, StatusSource.DOI_DANH_DAU, by_team)

    center.record_callback(by_call, CallbackResult.DA_AN_TOAN, "đã được hàng xóm đưa đi", TRUC_ACTOR)
    last = svc.history("H-GOI")[-1]
    assert (last.state, last.source) == (S.O_LAI_AN_TOAN, StatusSource.SU_VU_DONG)
    assert last.expires_at is not None
    assert last.expires_at > clock()  # hạn hiệu lực mới

    _reject(center, rejected, commander, "tin trùng, đã xác minh không có người")
    assert center.incident(rejected).state == IncidentState.REJECTED
    last = svc.history("H-BAC")[-1]
    assert (last.state, last.source) == (S.CHUA_RO, StatusSource.SU_VU_DONG)


def test_close_keeps_card_checked_state(center, commander, team_lead):
    svc = load(center, hh("H-0007", at=(12.8800, 109.2400)))
    iid = _pinned(center, 12.8800, 109.2400)
    team = _assign(center, iid, commander)
    center.team_update(team, iid, "nhan", team_lead)
    svc.mark_checked_by_team("H-0007", iid, team, team_lead)
    events = len(svc.history("H-0007"))
    center.team_update(team, iid, "da_an_toan", team_lead)
    assert len(svc.history("H-0007")) == events  # đóng sự vụ không thêm sự kiện thứ hai
    assert svc.current_state("H-0007") == S.DA_KIEM_TRA


def test_rejected_incident_keeps_card_checked_state(center, commander, team_lead):
    """AC-F38-29: H-0007 đã có dấu của đội, H-0009 chưa; sự vụ bị bác bỏ, chỉ H-0009 về "chưa rõ"."""
    svc = load(center, hh("H-0007", at=(12.8800, 109.2400)), hh("H-0009", at=(12.8803, 109.2403)))
    iid = _pinned(center, 12.8800, 109.2400)
    if not any(link.household_id == "H-0009" for link in svc.links_for(iid)):
        svc.link_manual(iid, "H-0009", TRUC_ACTOR)
    if not any(link.household_id == "H-0007" for link in svc.links_for(iid)):
        svc.link_manual(iid, "H-0007", TRUC_ACTOR)
    team = _assign(center, iid, commander)
    center.team_update(team, iid, "nhan", team_lead)
    svc.mark_checked_by_team("H-0007", iid, team, team_lead)
    center.team_update(team, iid, "khong_tiep_can", team_lead, "đường ngập sâu")
    _reject(center, iid, commander, "đội đã kiểm tra tận nơi, không còn ai")
    assert center.incident(iid).state == IncidentState.REJECTED
    seven = svc.history("H-0007")[-1]
    assert (seven.state, seven.source) == (S.DA_KIEM_TRA, StatusSource.DOI_DANH_DAU)
    nine = svc.history("H-0009")[-1]
    assert (nine.state, nine.source) == (S.CHUA_RO, StatusSource.SU_VU_DONG)
