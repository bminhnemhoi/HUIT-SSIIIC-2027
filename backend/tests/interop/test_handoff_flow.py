"""F36 T072, T074, T079, T081, bản cắt gọn (AC-F36-04, 21, 25): chưa có người chỉ huy duyệt thì bàn 113 mô phỏng không nhận gì.

Duyệt chỉ ở hàng "Chờ người có thẩm quyền" sẵn có. Việc không thuộc 113 thì bản xem trước từ chối và nói số phải gọi.
"""

from __future__ import annotations

import re
from datetime import timedelta

import pytest

from cuunan.auth.permissions import RoleDeniedError
from cuunan.domain.enums import ActorKind, Hazard, IncidentState, Role
from cuunan.domain.state_machine import Actor
from cuunan.interop.models import HandoffBody, HandoffKind
from cuunan.interop.service import CALL_FIRST_VI, CLOSED_VI, STALE_VI, HandoffRefusedError
from cuunan.policy import PolicyViolationError
from tests.interop.conftest import actions, desk_of

THEFT = HandoffKind.TROM_CUOP


def test_desk_receives_nothing_before_approval(center, clock, operator, incident_id):
    svc = center.interop
    card, created = svc.propose(incident_id, THEFT, operator)
    assert created
    assert card.state == "cho_duyet"
    for _ in range(5):
        svc.pump()
        center.tick()
        clock.advance(minutes=3)
    assert desk_of(center).book == {}
    assert svc.card(card.handoff_id, operator).acceptance_code is None
    assert actions(center) == ["INTEROP:HANDOFF_PROPOSED"]
    (item,) = center.pending_actions()
    assert (item.action.action, item.status, item.requested_by) == (
        "GUI_DOI_TAC",
        "CHO",
        f"human:{operator.actor_id}",
    )
    # Hàng chờ không giữ bản chép nào của thân thẻ hay vị trí
    assert not {"body", "lat", "lon", "location"} & set(item.action.payload)


def test_handoff_sent_only_after_approval_and_policy(center, clock, operator, commander, incident_id):
    svc = center.interop
    card = svc.propose(incident_id, THEFT, operator)[0]
    center.decide_pending(card.action_id, True, "đã gọi 113", commander)
    assert desk_of(center).book == {}, "duyệt chỉ ghi thẻ, chưa gửi trong giao dịch duyệt"
    assert svc.pump() == 1
    sent = svc.card(card.handoff_id, operator)
    assert (sent.state, sent.acceptance_code, sent.approved_by) == (
        "da_gui",
        "MP-113-000001",
        commander.actor_id,
    )
    for _ in range(3):
        svc.pump()
        clock.advance(seconds=5)
    (entry,) = desk_of(center).book.values()
    assert entry.deliveries == 1
    assert entry.body == card.body
    assert actions(center)[:5] == [
        "INTEROP:HANDOFF_PROPOSED",
        "INTEROP:HANDOFF_APPROVED",
        "INTEROP:DELIVERY_ATTEMPT",
        "INTEROP:HANDOFF_SENT",
        "INTEROP:HANDOFF_ACK",
    ]
    approved = next(e for e in center.ledger if e.action == "INTEROP:HANDOFF_APPROVED")
    assert (approved.actor_id, approved.approver_id) == (commander.actor_id, commander.actor_id)
    assert approved.payload["policy"] == ["POL-019"]
    assert center.ledger.verify()


def test_duty_officer_cannot_approve(center, operator, incident_id):
    card = center.interop.propose(incident_id, THEFT, operator)[0]
    with pytest.raises(RoleDeniedError):
        center.decide_pending(card.action_id, True, "tự duyệt", operator)
    center.interop.pump()
    assert desk_of(center).book == {}
    assert center.interop.card(card.handoff_id, operator).state == "cho_duyet"


def test_commander_proposing_still_needs_the_queue(center, commander, incident_id):
    """Một đường duyệt duy nhất: người chỉ huy tự đề xuất cũng phải duyệt ở hàng chờ, không gửi thẳng."""
    card = center.interop.propose(incident_id, THEFT, commander)[0]
    center.interop.pump()
    assert card.state == "cho_duyet"
    assert desk_of(center).book == {}


@pytest.mark.parametrize("role", [Role.DOI_TRUONG, Role.QUAN_TRI, None])
def test_other_roles_can_neither_preview_nor_propose(center, incident_id, role):
    who = Actor(ActorKind.HUMAN, "nguoi-khac", role)
    with pytest.raises(RoleDeniedError):
        center.interop.preview(incident_id, THEFT, who)
    with pytest.raises(RoleDeniedError):
        center.interop.propose(incident_id, THEFT, who)
    assert center.pending_actions() == []


@pytest.mark.parametrize("kind", [ActorKind.SYSTEM, ActorKind.MODEL])
def test_machine_cannot_propose(center, incident_id, kind):
    with pytest.raises(RoleDeniedError):
        center.interop.propose(incident_id, THEFT, Actor(kind, "may", Role.CHI_HUY))
    assert center.store.partner_handoffs == {}


def test_expired_request_never_sends(center, clock, operator, commander, incident_id):
    svc = center.interop
    card = svc.propose(incident_id, THEFT, operator)[0]
    assert card.expires_at == clock() + timedelta(minutes=30)
    clock.advance(minutes=30)
    assert svc.card(card.handoff_id, operator).state == "het_han"
    with pytest.raises(ValueError, match="không còn chờ"):
        center.decide_pending(card.action_id, True, "duyệt muộn", commander)
    svc.pump()
    assert desk_of(center).book == {}
    assert [e.action for e in center.ledger].count("POLICY_QUEUE:HET_HAN") == 1
    # Đề xuất lại được, và là một mục mới
    again, created = svc.propose(incident_id, THEFT, operator)
    assert created
    assert again.action_id != card.action_id


def test_rejected_request_never_sends(center, operator, commander, incident_id):
    card = center.interop.propose(incident_id, THEFT, operator)[0]
    center.decide_pending(card.action_id, False, "chưa đủ căn cứ", commander)
    center.interop.pump()
    assert center.interop.card(card.handoff_id, operator).state == "tu_choi_duyet"
    assert desk_of(center).book == {}


# ------------------------------------------------------------------ xem trước
def test_preview_lists_exact_fields_and_needs_approver(center, operator, commander, incident_id):
    seen = center.interop.preview(incident_id, THEFT, operator)
    assert seen.can_send
    assert [f.name for f in seen.fields] == list(HandoffBody.model_fields)
    where = next(f for f in seen.fields if f.name == "location")
    assert re.search(r"sai số khoảng \d\.\d{3} m\)$", where.value_vi), "số nghìn viết theo lối Việt"
    assert center.store.partner_handoffs == {}, "xem trước không ghi gì"
    assert center.pending_actions() == []
    card = center.interop.propose(incident_id, THEFT, operator)[0]
    center.decide_pending(card.action_id, True, "được", commander)
    center.interop.pump()
    (entry,) = desk_of(center).book.values()
    assert entry.body == seen.body == card.body


@pytest.mark.parametrize(
    ("kind", "number"),
    [(HandoffKind.CHAY, "114"), (HandoffKind.SAP_NHA, "114"), (HandoffKind.CAP_CUU_Y_TE, "115")],
)
def test_not_a_security_case_is_refused_with_the_number_to_call(center, operator, incident_id, kind, number):
    seen = center.interop.preview(incident_id, kind, operator)
    assert (seen.can_send, seen.call, seen.body, seen.fields) == (False, number, None, [])
    assert f"gọi {number}" in (seen.refusal_vi or "")
    with pytest.raises(HandoffRefusedError) as info:
        center.interop.propose(incident_id, kind, operator)
    assert info.value.call == number
    assert center.store.partner_handoffs == {}


def test_incident_that_needs_an_ambulance_is_refused_with_115(center, operator, incident_id):
    inc = center.incident(incident_id)
    inc.hazards = [*inc.hazards, Hazard.CAP_CUU_Y_TE]
    seen = center.interop.preview(incident_id, THEFT, operator)
    assert (seen.can_send, seen.call) == (False, "115")
    with pytest.raises(HandoffRefusedError, match="115"):
        center.interop.propose(incident_id, THEFT, operator)


def test_real_mode_is_refused_with_a_clear_reason(center, operator, incident_id):
    seen = center.interop.preview(incident_id, THEFT, operator, "real")
    assert not seen.can_send
    assert "Chưa có kết nối thật tới 113" in (seen.refusal_vi or "")
    with pytest.raises(PolicyViolationError, match="Chưa có kết nối thật tới 113") as info:
        center.interop.propose(incident_id, THEFT, operator, "real")
    assert info.value.decision.reason_codes == ["PARTNER_REAL_DESK_REFUSED"]
    assert center.store.partner_handoffs == {}
    assert center.pending_actions() == []
    assert [e.action for e in center.ledger].count("POLICY:CHAN") == 1


def test_real_mode_is_refused_even_when_a_simulated_card_exists(center, operator, incident_id):
    """Không trả lại thẻ mô phỏng cho người đang xin gửi thật: họ sẽ tưởng 113 thật đã có thẻ."""
    center.interop.propose(incident_id, THEFT, operator)
    with pytest.raises(PolicyViolationError, match="Chưa có kết nối thật tới 113"):
        center.interop.propose(incident_id, THEFT, operator, "real")


def test_live_operation_refuses_the_simulated_desk(center, operator, incident_id):
    """Đang vận hành thật mà gửi vào bàn mô phỏng thì người trực tưởng 113 đã biết: từ chối."""
    center.settings = center.settings.model_copy(update={"cap_status": "Actual"})
    assert not center.interop.preview(incident_id, THEFT, operator).can_send
    with pytest.raises(PolicyViolationError, match="gọi 113"):
        center.interop.propose(incident_id, THEFT, operator)
    assert center.store.partner_handoffs == {}


# ------------------------------------------------------------------ dữ liệu đổi giữa chừng
def _other_people_count(center, incident_id, operator, people: int) -> None:
    center.fields.edit(incident_id, operator, "đã hỏi lại", people_count=people)


def test_change_after_proposal_blocks_approval_and_a_new_card_replaces_the_old(
    center, operator, commander, incident_id
):
    svc = center.interop
    old = svc.propose(incident_id, THEFT, operator)[0]
    _other_people_count(center, incident_id, operator, 7)
    assert svc.card(old.handoff_id, operator).data_drift == ["people_count"]
    with pytest.raises(ValueError, match="đề xuất lại") as info:
        center.decide_pending(old.action_id, True, "duyệt", commander)
    assert str(info.value) == STALE_VI
    new, created = svc.propose(incident_id, THEFT, operator)
    assert created
    assert (new.card_version, new.body.people_count, new.data_drift) == (2, 7, [])
    assert svc.card(old.handoff_id, operator).state == "het_han"
    assert svc.card(old.handoff_id, operator).replaced_by == new.handoff_id
    assert [p.action_id for p in center.pending_actions() if p.status == "CHO"] == [new.action_id]
    center.decide_pending(new.action_id, True, "duyệt", commander)
    svc.pump()
    (entry,) = desk_of(center).book.values()
    assert entry.body is not None
    assert entry.body.people_count == 7


def test_data_drift_flag(center, operator, commander, incident_id):
    """Vị trí đổi sau khi gửi: thẻ báo lệch, hệ thống không tự gửi lại; gửi bản mới thì phải đề xuất và duyệt lại."""
    svc = center.interop
    card = svc.propose(incident_id, THEFT, operator)[0]
    center.decide_pending(card.action_id, True, "duyệt", commander)
    svc.pump()
    assert svc.card(card.handoff_id, operator).data_drift == []
    inc = center.incident(incident_id)
    inc.location = inc.location.model_copy(update={"lat": 12.9111, "lon": 109.2222})
    for _ in range(3):
        svc.pump()
    after = svc.card(card.handoff_id, operator)
    assert (after.state, after.data_drift, after.body) == ("da_gui", ["location"], card.body)
    assert len(desk_of(center).book) == 1
    new, created = svc.propose(incident_id, THEFT, operator)
    svc.pump()
    assert (created, new.state, new.card_version) == (True, "cho_duyet", 2)
    assert len(desk_of(center).book) == 1


def test_double_submit_one_proposal(center, operator, commander, incident_id):
    svc = center.interop
    first, _ = svc.propose(incident_id, THEFT, operator)
    second, created = svc.propose(incident_id, THEFT, commander)
    assert not created
    assert second.handoff_id == first.handoff_id
    assert len(center.pending_actions()) == 1
    center.decide_pending(first.action_id, True, "duyệt", commander)
    svc.pump()
    after, created = svc.propose(incident_id, THEFT, operator)  # đã gửi, dữ liệu chưa đổi: không gửi lần hai
    assert not created
    assert after.state == "da_gui"
    assert len(desk_of(center).book) == 1


def test_another_kind_replaces_the_waiting_card(center, operator, incident_id):
    svc = center.interop
    old = svc.propose(incident_id, THEFT, operator)[0]
    new = svc.propose(incident_id, HandoffKind.DANH_NHAU, operator)[0]
    assert new.body.security_kind == "danh_nhau"
    assert svc.card(old.handoff_id, operator).state == "het_han"
    assert len([p for p in center.pending_actions() if p.status == "CHO"]) == 1


def test_closed_incident_is_neither_proposed_nor_sent(center, operator, commander, incident_id):
    svc = center.interop
    card = svc.propose(incident_id, THEFT, operator)[0]
    center.decide_pending(card.action_id, True, "duyệt", commander)
    closed = center.incident(incident_id).model_copy(update={"state": IncidentState.REJECTED})
    center.store.incidents[incident_id] = closed
    svc.pump()
    after = svc.card(card.handoff_id, operator)
    assert (after.state, after.call_hint_vi) == ("that_bai", "Chưa gửi được, hãy gọi 113")
    assert desk_of(center).book == {}
    with pytest.raises(ValueError) as info:
        svc.propose(incident_id, THEFT, operator)
    assert str(info.value) == CLOSED_VI
    assert svc.preview(incident_id, THEFT, operator).refusal_vi == CLOSED_VI


def test_every_answer_reminds_to_call(center, operator, incident_id):
    assert center.interop.preview(incident_id, THEFT, operator).call_hint_vi == CALL_FIRST_VI
    assert center.interop.propose(incident_id, THEFT, operator)[0].call_hint_vi == CALL_FIRST_VI


def test_unknown_incident_or_card_is_not_found(center, operator):
    from cuunan.service.center import NotFoundError

    with pytest.raises(NotFoundError):
        center.interop.preview("inc-khong-co", THEFT, operator)
    with pytest.raises(NotFoundError):
        center.interop.propose("inc-khong-co", THEFT, operator)
    with pytest.raises(NotFoundError):
        center.interop.card("hf-khong-co", operator)
