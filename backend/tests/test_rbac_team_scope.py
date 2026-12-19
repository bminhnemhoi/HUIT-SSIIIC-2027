"""F26 T008 (AC-F26-11, research R7): đội trưởng chỉ thấy sự vụ giao cho đội mình, ở chế độ đăng nhập.

Vai B viết thay Vai C ngày 19/12/2026 để T010 có kiểm thử đỏ trước; mời Vai C rà. Số liên lạc của sự vụ chỉ hiện trong
chi tiết sự vụ, nên chặn chi tiết của đội khác là chặn luôn số liên lạc (khớp AC-F15-03). Đội trưởng cũng chỉ báo tiến độ
được cho đội của mình (phạm vi ``doi_minh`` của ``team.update``).
"""

from __future__ import annotations

import json
from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from cuunan.api import main as api
from cuunan.config import Settings
from cuunan.domain.enums import Channel, Role
from tests.test_auth_login import (
    PASSWORD,
    ledger_actions,
    login,
    login_settings,
    make_account,
    write_accounts,
)
from tests.test_center_flow import MSG_A

OUT_OF_SCOPE = "Sự vụ này không thuộc xã (hoặc đội) bạn phụ trách"


def _team_ids(settings: Settings) -> list[str]:
    raw = json.loads(settings.reference_file("teams.json").read_text(encoding="utf-8"))
    items = raw["teams"] if isinstance(raw, dict) else raw
    return [t.get("team_id") or t["id"] for t in items]


@pytest.fixture
def teams_client(settings: Settings, tmp_path: Path, monkeypatch) -> Iterator[TestClient]:
    leaders = [
        make_account(f"doi-truong-{i}", Role.DOI_TRUONG, team_id=team_id)
        for i, team_id in enumerate(_team_ids(settings))
    ]
    write_accounts(tmp_path / "accounts.json", make_account("chi-huy-a", Role.CHI_HUY), *leaders)
    configured = login_settings(settings, tmp_path)
    monkeypatch.setattr(api, "get_settings", lambda: configured)
    with TestClient(api.app) as c:
        yield c


def _approved_incident(client: TestClient) -> tuple[str, str]:
    """Một sự vụ đã duyệt điều động; trả mã sự vụ và mã đội được giao."""
    iid = client.app.state.center.ingest(MSG_A, Channel.ZALO).incident_id  # pyright: ignore
    assert login(client, "chi-huy-a").status_code == 200
    plan = client.post("/api/dispatch/propose").json()
    token = client.post("/api/auth/reauth", json={"password": PASSWORD, "plan_id": plan["plan_id"]}).json()
    r = client.post(
        f"/api/dispatch/{plan['plan_id']}/decision",
        json={"approve": [iid]},
        headers={"X-Reauth-Token": token["reauth_token"]},
    )
    assert r.status_code == 200
    team_id = client.app.state.center.incident(iid).assigned_team_id  # pyright: ignore
    assert team_id
    return iid, team_id


def _leader_of(client: TestClient, team_id: str, *, own: bool) -> str:
    book = client.app.state.auth  # pyright: ignore
    for i in range(20):
        account = book.account(f"doi-truong-{i}")
        if account is not None and (account.team_id == team_id) is own:
            return account.user_id
    raise AssertionError("không có đội trưởng phù hợp")


def test_team_leader_sees_only_own_team(teams_client: TestClient):
    iid, team_id = _approved_incident(teams_client)
    teams_client.post("/api/auth/logout")

    other = _leader_of(teams_client, team_id, own=False)
    assert login(teams_client, other).status_code == 200
    assert iid not in {row["incident_id"] for row in teams_client.get("/api/incidents").json()}
    r = teams_client.get(f"/api/incidents/{iid}")
    assert r.status_code == 403
    assert r.json()["detail"] == OUT_OF_SCOPE
    denial = [e for e in ledger_actions(teams_client) if e.action == "AUTH:TU_CHOI"][-1]
    assert (denial.actor_id, denial.payload["reason"]) == (other, "phạm vi đội")
    teams_client.post("/api/auth/logout")

    own = _leader_of(teams_client, team_id, own=True)
    assert login(teams_client, own).status_code == 200
    assert iid in {row["incident_id"] for row in teams_client.get("/api/incidents").json()}
    assert teams_client.get(f"/api/incidents/{iid}").status_code == 200


def test_team_leader_reports_progress_only_for_own_team(teams_client: TestClient):
    iid, team_id = _approved_incident(teams_client)
    teams_client.post("/api/auth/logout")

    other = _leader_of(teams_client, team_id, own=False)
    login(teams_client, other)
    body = {"incident_id": iid, "status": "nhan"}
    r = teams_client.post(f"/api/teams/{team_id}/status", json=body)
    assert r.status_code == 403
    assert r.json()["detail"] == OUT_OF_SCOPE
    teams_client.post("/api/auth/logout")

    login(teams_client, _leader_of(teams_client, team_id, own=True))
    assert teams_client.post(f"/api/teams/{team_id}/status", json=body).status_code == 200
