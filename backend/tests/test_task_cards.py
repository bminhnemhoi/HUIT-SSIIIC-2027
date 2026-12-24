import json

import pytest

from cuunan.cards.builder import TaskCard, revoke_card, revoked_notice, update_card
from cuunan.cards.channel import card_message
from cuunan.domain.enums import Channel, SenderKind
from cuunan.domain.models import DRILL_LINE_VI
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


@pytest.mark.parametrize(
    ("change", "drill"),
    [
        ({}, True),
        (
            {"cap_status": "Actual"},
            False,
        ),  # một trong hai tự khai là thật thì không ghi: lệnh thật bị coi là tập là hại
        ({"data_synthetic": False}, False),
        ({"cap_status": "Actual", "data_synthetic": False}, False),
    ],
    ids=["dien_tap", "cau_hinh_Actual", "du_lieu_that", "van_hanh_that"],
)
def test_drill_banner_only_in_drill_room(center, commander, change, drill):
    """F15 T035 (FR-014): thẻ mang cờ diễn tập, và tin gửi đội trưởng qua kênh có dòng đầu, cả khi thẻ đổi hay thu hồi."""
    center.settings = center.settings.model_copy(update=change)
    incident_id, _ = _assigned(center, commander)
    (card,) = center.store.cards.values()
    moved = center.incident(incident_id).model_copy(update={"people_count": 9})
    later = center.now()
    versions = [card, update_card(card, moved, later), revoke_card(card, "đội khác nhận", later)]
    for shown in [*versions, revoked_notice(versions[-1])]:
        assert shown.drill is drill
        lines = card_message(shown).splitlines()
        assert (lines[0] == DRILL_LINE_VI) is drill
        assert "\n".join(lines).count("DIỄN TẬP") == int(drill)
    assert center.store.cards[card.card_id].drill is drill


def test_a_card_stored_before_the_drill_flag_still_loads(center, commander):
    _assigned(center, commander)
    (card,) = center.store.cards.values()
    old = {k: v for k, v in card.model_dump(mode="json").items() if k != "drill"}
    assert TaskCard.model_validate_json(json.dumps(old)).drill is False
