"""F15 T032, F26 T010: quyền và trạng thái của đội khi một sự vụ có đội chính và đội hỗ trợ (F14 T027).

Đội hỗ trợ được xem sự vụ nên qua được phạm vi ``doi_minh``. Tiến độ và dấu hộ vẫn chỉ do đội chính báo: đội của người bấm
lấy từ tài khoản, không lấy từ ``team_id`` trong yêu cầu.
"""

from __future__ import annotations

import pytest

from cuunan.domain.enums import IncidentState, TeamStatus
from tests.test_auth_login import ledger_actions, login
from tests.test_household_review import hh, load
from tests.test_rbac_team_scope import (  # noqa: F401  (fixture)
    _approved_incident,
    _leader_of,
    teams_client,
)

S = IncidentState


def _press(client, team: str, iid: str, status: str, note: str = ""):
    return client.post(f"/api/teams/{team}/status", json={"incident_id": iid, "status": status, "note": note})


def _switch(client, user: str) -> None:
    client.post("/api/auth/logout")
    assert login(client, user).status_code == 200


def _denied(client) -> list:
    return [e for e in ledger_actions(client) if e.action == "AUTH:TU_CHOI"]


def _with_support(client) -> tuple[str, str, str, str]:
    """Sự vụ đã giao, thêm một đội hỗ trợ; trả mã sự vụ, đội chính, đội hỗ trợ, đội trưởng đội hỗ trợ."""
    iid, lead = _approved_incident(client)
    helper = _leader_of(client, lead, own=False)
    support = client.app.state.auth.account(helper).team_id
    center = client.app.state.center
    center.incident(iid).support_team_ids = [support]
    center.store.teams[support] = center.store.teams[support].model_copy(
        update={"status": TeamStatus.DANG_LAM_NHIEM_VU}
    )
    return iid, lead, support, helper


@pytest.mark.parametrize("status", ["nhan", "da_toi", "da_an_toan", "khong_tiep_can"])
def test_support_leader_cannot_press_as_the_lead_team(teams_client, status):  # noqa: F811
    iid, lead, support, helper = _with_support(teams_client)
    center = teams_client.app.state.center
    if status != "nhan":
        _switch(teams_client, _leader_of(teams_client, lead, own=True))
        assert _press(teams_client, lead, iid, "nhan").status_code == 200
    _switch(teams_client, helper)
    before = center.incident(iid).state

    r = _press(teams_client, lead, iid, status, "cầu sập")
    assert r.status_code == 403, r.json().get("state")
    assert r.json()["code"] == "TEAM:DOI_HO_TRO"
    inc = center.incident(iid)
    assert (inc.state, inc.assigned_team_id, inc.support_team_ids) == (before, lead, [support])
    assert inc.arrived_at is None
    assert {center.store.teams[t].status for t in (lead, support)} == {TeamStatus.DANG_LAM_NHIEM_VU}
    (denied,) = _denied(teams_client)
    assert (denied.actor_id, denied.incident_id) == (helper, iid)
    assert (denied.payload["op"], denied.payload["reason"]) == ("team.update", "pham_vi_doi")


def test_support_leader_cannot_use_the_lead_card_for_households(teams_client):  # noqa: F811
    iid, lead, _, helper = _with_support(teams_client)
    center = teams_client.app.state.center
    card_id = center.store.active_card_ids[iid]
    household = "H-0007"
    load(center, hh(household))
    link = teams_client.post(f"/api/incidents/{iid}/household-link", json={"household_id": household})
    assert link.status_code == 200, link.text
    before = center.households.current_state(household, center.now())

    _switch(teams_client, helper)
    listed = teams_client.get(f"/api/cards/{card_id}/households", params={"team_id": lead})
    marked = teams_client.post(f"/api/cards/{card_id}/households/{household}/checked", json={"team_id": lead})
    assert (listed.status_code, marked.status_code) == (403, 403)
    assert center.households.current_state(household, center.now()) == before
    assert [(e.actor_id, e.payload["op"], e.payload["reason"]) for e in _denied(teams_client)] == [
        (helper, "household.mark_checked", "pham_vi_doi")
    ] * 2
    assert teams_client.get(f"/api/cards/{card_id}/contact").status_code == 403


@pytest.mark.parametrize("status", ["da_toi", "da_an_toan", "khong_tiep_can"])
def test_unrelated_leader_cannot_report_progress(teams_client, status):  # noqa: F811
    iid, lead = _approved_incident(teams_client)
    _switch(teams_client, _leader_of(teams_client, lead, own=True))
    assert _press(teams_client, lead, iid, "nhan").status_code == 200
    _switch(teams_client, _leader_of(teams_client, lead, own=False))

    assert _press(teams_client, lead, iid, status, "cầu sập").status_code == 403
    center = teams_client.app.state.center
    inc = center.incident(iid)
    assert (inc.state, inc.assigned_team_id, inc.arrived_at) == (S.EN_ROUTE, lead, None)
    assert center.store.teams[lead].status == TeamStatus.DANG_LAM_NHIEM_VU
    assert [e.payload["reason"] for e in _denied(teams_client)] == ["pham_vi_doi"]


@pytest.mark.parametrize(("status", "state"), [("da_an_toan", S.RESOLVED), ("khong_tiep_can", S.TRIAGED)])
def test_support_team_is_freed_with_the_lead_unless_it_has_other_work(teams_client, status, state):  # noqa: F811
    iid, lead, support, _ = _with_support(teams_client)
    center = teams_client.app.state.center
    center.store.incidents["inc-viec-khac"] = center.incident(iid).model_copy(
        update={"incident_id": "inc-viec-khac", "assigned_team_id": support, "support_team_ids": []},
        deep=True,
    )
    _switch(teams_client, _leader_of(teams_client, lead, own=True))
    assert _press(teams_client, lead, iid, "nhan").status_code == 200
    assert _press(teams_client, lead, iid, status, "cầu sập").status_code == 200
    assert center.incident(iid).state == state
    assert center.store.teams[lead].status == TeamStatus.SAN_SANG
    assert center.store.teams[support].status == TeamStatus.DANG_LAM_NHIEM_VU

    del center.store.incidents["inc-viec-khac"]
    center.free_team(support)
    assert center.store.teams[support].status == TeamStatus.SAN_SANG
