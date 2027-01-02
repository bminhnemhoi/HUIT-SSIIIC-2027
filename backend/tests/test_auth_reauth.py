"""F26 T017 (AC-F26-16, FR-013): duyệt điều động đòi xác thực lại khi chạy ở chế độ đăng nhập.

Vai B viết thay Vai C ngày 19/12/2026 để T023 có kiểm thử đỏ trước; mời Vai C rà. Hợp đồng ở
``specs/026-auth-rbac/contracts/auth-api.md`` mục ``POST /api/auth/reauth``.
"""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from cuunan.api import main as api
from cuunan.config import Settings
from tests.intake_helpers import post_incident
from tests.test_auth_login import PASSWORD, ledger_actions, login, login_settings, write_default_accounts
from tests.test_center_flow import MSG_A

NEED_REAUTH = "Cần xác thực lại trước khi duyệt điều động"


@pytest.fixture
def client(settings: Settings, tmp_path: Path, monkeypatch) -> Iterator[TestClient]:
    write_default_accounts(tmp_path / "accounts.json")
    configured = login_settings(settings, tmp_path)
    monkeypatch.setattr(api, "get_settings", lambda: configured)
    with TestClient(api.app) as c:
        yield c


def proposed_plan(client: TestClient) -> tuple[str, str]:
    iid = post_incident(client, MSG_A)["incident_id"]
    plan = client.post("/api/dispatch/propose")
    assert plan.status_code == 200
    return plan.json()["plan_id"], iid


def test_dispatch_approval_requires_reauth(client: TestClient):
    assert login(client, "chi-huy-a").status_code == 200
    plan_id, iid = proposed_plan(client)
    decision = {"approve": [iid]}

    bare = client.post(f"/api/dispatch/{plan_id}/decision", json=decision)
    assert bare.status_code == 403
    assert bare.json()["detail"] == NEED_REAUTH

    wrong = client.post("/api/auth/reauth", json={"password": "sai-mat-khau", "plan_id": plan_id})
    assert wrong.status_code == 401
    assert wrong.json()["detail"] == "Mật khẩu không đúng"

    grant = client.post("/api/auth/reauth", json={"password": PASSWORD, "plan_id": plan_id})
    assert grant.status_code == 200
    token = grant.json()["reauth_token"]
    assert grant.json()["expires_at"]

    ok = client.post(f"/api/dispatch/{plan_id}/decision", json=decision, headers={"X-Reauth-Token": token})
    assert ok.status_code == 200
    assert ok.json()["status"] == "DA_DUYET"

    [entry] = [e for e in ledger_actions(client) if e.action == "AUTH:XAC_THUC_LAI"]
    assert (entry.actor_id, entry.payload) == ("chi-huy-a", {"plan_id": plan_id})
    assert token not in str(entry.payload)
    assert PASSWORD not in str(entry.payload)


def test_a_reauth_token_is_single_use_and_bound_to_its_plan(client: TestClient):
    login(client, "chi-huy-a")
    plan_id, iid = proposed_plan(client)
    token = client.post("/api/auth/reauth", json={"password": PASSWORD, "plan_id": "plan-khac"}).json()[
        "reauth_token"
    ]
    other_plan = client.post(
        f"/api/dispatch/{plan_id}/decision", json={"approve": [iid]}, headers={"X-Reauth-Token": token}
    )
    assert other_plan.status_code == 403
    assert other_plan.json()["detail"] == NEED_REAUTH

    token = client.post("/api/auth/reauth", json={"password": PASSWORD, "plan_id": plan_id}).json()[
        "reauth_token"
    ]
    first = client.post(
        f"/api/dispatch/{plan_id}/decision", json={"approve": [iid]}, headers={"X-Reauth-Token": token}
    )
    assert first.status_code == 200
    again = client.post(
        f"/api/dispatch/{plan_id}/decision", json={"reject": [iid]}, headers={"X-Reauth-Token": token}
    )
    assert again.status_code == 403


def test_only_a_commander_can_reauthenticate(client: TestClient):
    login(client, "truc-xa-a")
    r = client.post("/api/auth/reauth", json={"password": PASSWORD, "plan_id": "plan-bat-ky"})
    assert r.status_code == 403
    assert "Người chỉ huy" in r.json()["detail"]
    assert not [e for e in ledger_actions(client) if e.action == "AUTH:XAC_THUC_LAI"]


def test_reauth_failures_count_towards_the_lock(client: TestClient):
    login(client, "chi-huy-a")
    for _ in range(3):
        client.post("/api/auth/reauth", json={"password": "sai-mat-khau", "plan_id": "plan-bat-ky"})
    locked = client.post("/api/auth/reauth", json={"password": PASSWORD, "plan_id": "plan-bat-ky"})
    assert locked.status_code == 423
