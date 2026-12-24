"""Thẻ gửi bàn 113 mô phỏng theo đúng các rào sẵn có: xã của tài khoản (F26), đánh giá độc lập (F13), hạn lưu (F28)."""

from __future__ import annotations

import pytest

from cuunan.auth.permissions import ScopeDeniedError
from cuunan.auth.scope import UserScope
from cuunan.domain.enums import ActorKind, Channel, IncidentState, Role, SenderKind
from cuunan.domain.models import state_unlocked
from cuunan.domain.state_machine import Actor
from cuunan.interop.models import HandoffKind
from cuunan.service import CommandCenter
from tests.interop.conftest import actions, desk_of
from tests.test_auth_scope import HOA_THINH, MSG_HOA_THINH, SON_THANH

THEFT = HandoffKind.TROM_CUOP
ADMIN = Actor(ActorKind.HUMAN, "quan-tri-d", Role.QUAN_TRI)


def _send(center, incident_id, operator, commander):
    card = center.interop.propose(incident_id, THEFT, operator)[0]
    center.decide_pending(card.action_id, True, "duyệt", commander)
    center.interop.pump()
    return card.handoff_id


def test_another_commune_neither_sees_nor_proposes(center, report, operator, commander):
    incident_id = report(center, MSG_HOA_THINH)
    assert center.incident(incident_id).location.commune_code == HOA_THINH
    handoff_id = _send(center, incident_id, operator, commander)
    center.scope_of = lambda _: UserScope(frozenset({SON_THANH}))
    svc = center.interop
    assert svc.cards(operator) == []
    assert svc.desk_view(operator)["received"] == []
    for call in (
        lambda: svc.card(handoff_id, operator),
        lambda: svc.preview(incident_id, THEFT, operator),
        lambda: svc.propose(incident_id, THEFT, operator),
    ):
        with pytest.raises(ScopeDeniedError):
            call()
    center.scope_of = lambda _: UserScope(frozenset({HOA_THINH}))
    assert [h.handoff_id for h in svc.cards(operator)] == [handoff_id]


def test_blind_assessment_hides_the_level_everywhere_on_the_card(settings, clock, operator, commander):
    """Người chưa tự đánh giá thấy thẻ có mức, nhưng không thấy mức nào (F13): kể cả ở sổ của bàn mô phỏng."""
    center = CommandCenter(
        settings.model_copy(update={"blind_assessment": True}), use_configured_client=False, clock=clock
    )
    incident_id = center.ingest(
        "Cứu với, nhà tôi ở xã Hòa Thịnh, huyện Tây Hòa, Phú Yên bị kẹt trên mái, có kẻ lạ vào cướp đồ",
        Channel.ZALO,
        sender_kind=SenderKind.NAN_NHAN,
    ).incident_id
    assert incident_id is not None
    inc = center.incident(incident_id)
    assert center.blind.hides(inc, operator.actor_id)
    seen = center.interop.preview(incident_id, THEFT, operator)
    assert seen.hidden_fields == ["priority"]
    assert seen.body is not None
    assert seen.body.priority is None
    assert next(f for f in seen.fields if f.name == "priority").value_vi == "đang che, chờ bạn đánh giá"
    handoff_id = _send(center, incident_id, operator, commander)
    view = center.interop.card(handoff_id, operator)
    assert (view.body.priority, view.hidden_fields) == (None, ["priority"])
    assert center.interop.desk_view(operator)["received"] == []
    # Bàn kia vẫn nhận đủ mức: chỉ người chưa đánh giá là bị che
    (entry,) = desk_of(center).book.values()
    assert entry.body is not None
    assert inc.triage is not None
    assert entry.body.priority == inc.triage.category


def test_retention_forgets_the_place_but_keeps_who_approved(center, clock, report, operator, commander):
    incident_id = report(center)
    _send(center, incident_id, operator, commander)
    inc = center.incident(incident_id)
    with state_unlocked():
        inc.state = IncidentState.RESOLVED
    inc.last_update_at = center.now()
    clock.advance(days=31)
    center.retention.apply(ADMIN)
    assert center.store.partner_handoffs == {}
    (entry,) = desk_of(center).book.values()
    assert (entry.body, entry.acceptance_code) == (None, "MP-113-000001")
    assert center.interop.desk_view(commander)["received"] == []
    assert "INTEROP:HANDOFF_APPROVED" in actions(center)
    # Mã đã cấp không cấp lại cho thẻ khác
    other = report(center, "Có đám đánh nhau ở điểm sơ tán xã Sơn Thành, huyện Tây Hòa, Phú Yên", None)
    _send(center, other, operator, commander)
    assert [e.acceptance_code for e in desk_of(center).book.values()] == ["MP-113-000001", "MP-113-000002"]
