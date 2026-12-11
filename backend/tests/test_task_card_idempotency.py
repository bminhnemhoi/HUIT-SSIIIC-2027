from tests.test_team_buttons import _assigned


def test_rerun_keeps_one_card(center, commander):
    incident_id, _ = _assigned(center, commander)
    (plan_id,) = center.store.plans
    payload = {"approve": [incident_id], "actor_id": commander.actor_id, "role": commander.role.value}

    center.apply_plan_decision(plan_id, payload)

    assert len(center.store.cards) == 1
    assert center.store.plans[plan_id].status == "DA_DUYET"
    assert sum(e.action == "CARD:TAO" for e in center.ledger.for_incident(incident_id)) == 1
