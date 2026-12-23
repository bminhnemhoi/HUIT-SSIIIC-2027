import pytest

from cuunan.domain.enums import Channel, SenderKind
from cuunan.policy import PolicyViolationError
from cuunan.service import PlanDecision
from tests.test_center_flow import MSG_A
from tests.test_team_buttons import _assigned


def test_card_created_once_after_approval(center, commander):
    incident_id, team_id = _assigned(center, commander)
    incident = center.incident(incident_id)
    (card,) = center.store.cards.values()

    assert (card.incident_id, card.team_id, card.ticket_code) == (incident_id, team_id, incident.ticket_code)
    assert card.approver_id == commander.actor_id
    assert card.status == "hieu_luc"
    assert card.version == 1
    assert card.changed_fields == []
    assert card.plus_code
    assert card.has_contact
    assert "0900000123" not in card.model_dump_json()
    entries = center.ledger.for_incident(incident_id)
    assert [e.payload["card_id"] for e in entries if e.action == "CARD:TAO"] == [card.card_id]
    # Một thẻ, một phiên bản: lúc sinh, rồi lúc kênh của đội báo đã nhận (F15 T024)
    events = [e.data for e in center.store.events_since(0) if e.kind == "card.upserted"]
    assert [(e["card_id"], e["version"], e["channel_delivered"]) for e in events] == [
        (card.card_id, 1, None),
        (card.card_id, 1, True),
    ]


def test_no_card_when_blocked(center, operator):
    request = center.ingest(MSG_A, Channel.ZALO, sender_kind=SenderKind.NAN_NHAN)
    plan = center.propose_dispatch()
    assert not center.store.cards
    with pytest.raises(PolicyViolationError):
        center.decide_plan(plan["plan_id"], PlanDecision(approve=[request.incident_id]), operator)
    assert not center.store.cards
    assert any(e.action == "POLICY:CHAN" for e in center.ledger)


def test_card_without_coordinates_keeps_place_text(center, commander):
    from cuunan.cards.builder import build_card
    from cuunan.domain.models import Location

    incident_id, team_id = _assigned(center, commander)
    incident = center.incident(incident_id)
    (plan,) = center.store.plans.values()
    missing = incident.model_copy(update={"location": Location(raw_text="gần nhà văn hóa")})
    card = build_card(missing, plan.assignments[0], plan.plan_id, commander.actor_id, center.now())
    assert card.team_id == team_id
    assert (card.lat, card.lon, card.plus_code) == (None, None, None)
    assert card.raw_place_text == "gần nhà văn hóa"
