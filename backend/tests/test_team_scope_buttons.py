"""F15 T017 (AC-F15-11): đội trưởng đội B không bấm được nút cho việc của đội A, và nhật ký ghi lần thử.

Đội của người bấm lấy từ tài khoản đăng nhập, không lấy từ mã đội người gọi tự gửi (F15 research R5).
"""

from __future__ import annotations

import pytest

from cuunan.domain.enums import IncidentState
from tests.test_auth_login import ledger_actions, login
from tests.test_rbac_team_scope import (  # noqa: F401  (fixture)
    _approved_incident,
    _leader_of,
    teams_client,
)


@pytest.mark.parametrize("claimed", ["doi_a", "doi_b"])
def test_other_team_leader_cannot_accept(teams_client, claimed):  # noqa: F811
    """Dù đội B khai mã đội A hay mã đội mình trên đường dẫn thì cũng bị từ chối."""
    iid, team_a = _approved_incident(teams_client)
    teams_client.post("/api/auth/logout")
    other = _leader_of(teams_client, team_a, own=False)
    account = teams_client.app.state.auth.account(other)
    team = team_a if claimed == "doi_a" else account.team_id
    assert login(teams_client, other).status_code == 200

    r = teams_client.post(f"/api/teams/{team}/status", json={"incident_id": iid, "status": "nhan"})
    assert r.status_code == 403
    (denied,) = [e for e in ledger_actions(teams_client) if e.action == "AUTH:TU_CHOI"]
    assert (denied.actor_id, denied.incident_id) == (other, iid)
    assert (denied.payload["op"], denied.payload["reason"]) == ("team.update", "pham_vi_doi")
    incident = teams_client.app.state.center.incident(iid)
    assert (incident.state, incident.assigned_team_id) == (IncidentState.ASSIGNED, team_a)


def test_other_team_leader_cannot_list_households_of_a_card(teams_client):  # noqa: F811
    """Danh sách hộ trên thẻ (T028) cũng xét đội của tài khoản, không tin ``team_id`` trong yêu cầu."""
    iid, team_a = _approved_incident(teams_client)
    card_id = teams_client.app.state.center.store.active_card_ids[iid]
    teams_client.post("/api/auth/logout")
    login(teams_client, _leader_of(teams_client, team_a, own=False))
    r = teams_client.get(f"/api/cards/{card_id}/households", params={"team_id": team_a})
    assert r.status_code == 403
    assert [e.payload["reason"] for e in ledger_actions(teams_client) if e.action == "AUTH:TU_CHOI"] == [
        "pham_vi_doi"
    ]
    teams_client.post("/api/auth/logout")
    login(teams_client, _leader_of(teams_client, team_a, own=True))
    r = teams_client.get(f"/api/cards/{card_id}/households", params={"team_id": team_a})
    assert r.status_code == 200
