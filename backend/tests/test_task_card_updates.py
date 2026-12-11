from tests.test_team_buttons import _assigned


def test_card_shows_changed_fields(center, commander, operator):
    incident_id, _ = _assigned(center, commander)
    (original,) = center.store.cards.values()
    center.set_location(incident_id, original.lat + 0.0001, original.lon + 0.0001, operator)
    updated = center.store.cards[original.card_id]

    assert updated.version == original.version + 1
    assert {"lat", "lon"}.issubset(updated.changed_fields)
    assert sum(e.action == "CARD:CAP_NHAT" for e in center.ledger.for_incident(incident_id)) == 1


def test_field_completion_revokes_active_card(center, commander, team_lead):
    incident_id, team_id = _assigned(center, commander)
    (original,) = center.store.cards.values()
    center.team_update(team_id, incident_id, "nhan", team_lead)
    center.team_update(team_id, incident_id, "da_an_toan", team_lead)

    assert center.store.cards[original.card_id].status == "thu_hoi"
    assert sum(e.action == "CARD:THU_HOI" for e in center.ledger.for_incident(incident_id)) == 1
