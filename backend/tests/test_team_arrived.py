"""F15 T010, T011 — hành vi HTTP của các nút hiện trường."""

from datetime import UTC

import pytest

from cuunan.api import main as api
from cuunan.service.center import TeamActionError
from tests.test_api import DOI
from tests.test_api import client as client
from tests.test_team_buttons import _assigned


def test_arrived_records_time_without_state_change(client, commander, team_lead):
    center = api.app.state.center
    iid, team = _assigned(center, commander)
    path = f"/api/teams/{team}/status"
    body = {"incident_id": iid, "status": "da_toi"}

    assert client.post(path, json=body, headers=DOI).status_code == 409
    center.team_update(team, iid, "nhan", team_lead)
    response = client.post(path, json=body, headers=DOI)

    assert response.status_code == 200, response.text
    assert response.json()["state"] == "EN_ROUTE"
    assert response.json()["arrived_at"] == center.incident(iid).arrived_at.isoformat()
    entries = [e for e in center.ledger.for_incident(iid) if e.action == "TEAM:DA_TOI"]
    assert len(entries) == 1
    assert entries[0].payload["team_id"] == team
    assert client.post(path, json=body, headers=DOI).status_code == 409


def test_wrong_state_message_vi(client, commander):
    center = api.app.state.center
    iid, team = _assigned(center, commander)
    before = center.incident(iid).model_dump()
    response = client.post(
        f"/api/teams/{team}/status",
        json={"incident_id": iid, "status": "da_an_toan"},
        headers=DOI,
    )
    assert response.status_code == 409
    assert response.json()["message_vi"] == "Bấm Nhận trước khi báo tiến độ."
    assert center.incident(iid).model_dump() == before


def test_double_tap_once(client, commander):
    center = api.app.state.center
    iid, team = _assigned(center, commander)
    path = f"/api/teams/{team}/status"
    body = {"incident_id": iid, "status": "nhan", "client_action_id": "synthetic-action"}
    first = client.post(path, json=body, headers=DOI)
    assert first.status_code == 200
    after = len(center.ledger)
    second = client.post(path, json=body, headers=DOI)

    assert second.status_code == 200, second.text
    assert second.json() == first.json()
    assert len(center.ledger) == after


def test_cannot_block_without_a_note(client, commander, team_lead):
    center = api.app.state.center
    iid, team = _assigned(center, commander)
    center.team_update(team, iid, "nhan", team_lead)
    response = client.post(
        f"/api/teams/{team}/status",
        json={"incident_id": iid, "status": "khong_tiep_can", "note": " "},
        headers=DOI,
    )

    assert response.status_code == 422
    assert response.json()["code"] == "TEAM:THIEU_GHI_CHU"
    assert center.incident(iid).state.value == "EN_ROUTE"


def test_repeated_arrival_message_shows_vietnam_time(center, clock, commander, team_lead):
    """Đồng hồ máy chủ chạy UTC; đội đọc giờ Việt Nam."""
    iid, team = _assigned(center, commander)
    center.team_update(team, iid, "nhan", team_lead)
    clock.t = clock.t.astimezone(UTC)
    center.team_update(team, iid, "da_toi", team_lead)
    with pytest.raises(TeamActionError, match="Đã ghi giờ tới lúc 21:00"):  # T0 là 21:00 giờ Việt Nam
        center.team_update(team, iid, "da_toi", team_lead)
