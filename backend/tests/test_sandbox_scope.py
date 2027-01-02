"""Phạm vi xã và vai của sa bàn ở chế độ đăng nhập (F40 AG6, F26 FR-012)."""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from cuunan.api import main as api
from cuunan.config import Settings
from cuunan.domain.enums import Role
from tests.sandbox_helpers import at, write_package
from tests.test_auth_login import login, login_settings, make_account, write_accounts
from tests.test_auth_scope import HOA_THINH, SON_THANH
from tests.test_household_review import hh

MINE, THEIRS = "H-HT-1", "H-ST-1"


@pytest.fixture
def scoped(settings: Settings, tmp_path: Path, monkeypatch) -> Iterator[TestClient]:
    write_accounts(
        tmp_path / "accounts.json",
        make_account("chi-huy-ht", Role.CHI_HUY).model_copy(update={"communes": [HOA_THINH]}),
        make_account("chi-huy-st", Role.CHI_HUY).model_copy(update={"communes": [SON_THANH]}),
        make_account("doi-truong-a", Role.DOI_TRUONG, team_id="DOI-01"),
    )
    configured = login_settings(settings, tmp_path).model_copy(
        update={"sandbox_dir": write_package(tmp_path / "sa-ban")}
    )
    monkeypatch.setattr(api, "get_settings", lambda: configured)
    with TestClient(api.app) as c:
        c.app.state.center.households.load(  # pyright: ignore
            [hh(MINE, at=at(300), commune_code=HOA_THINH), hh(THEIRS, at=at(300), commune_code=SON_THANH)]
        )
        yield c


def _post(client: TestClient, path: str, body: dict):
    return client.post(f"/api/sandbox/{path}", json=body)


def _pin(client: TestClient) -> dict:
    token = _post(client, "watch:preview", {"delta_cm": 50}).json()["preview_token"]
    r = _post(client, "watch", {"delta_cm": 50, "preview_token": token})
    assert r.status_code == 201, r.text
    return r.json()


def test_homes_counts_and_lists_stay_in_the_commune(scoped: TestClient):
    assert login(scoped, "chi-huy-ht").status_code == 200
    homes = scoped.get("/api/sandbox/households").json()["features"]
    assert [f["properties"]["household_id"] for f in homes] == [MINE]
    assert scoped.get("/api/sandbox/stage?delta_cm=50").json()["households"]["mid"] == 1
    mine = _pin(scoped)
    assert (mine["household_ids"], mine["commune_code"]) == ([MINE], HOA_THINH)

    assert login(scoped, "chi-huy-st").status_code == 200
    assert scoped.get("/api/sandbox/watch").json() is None  # danh sách của xã khác không lộ ra
    assert scoped.get("/api/households/review").json()["rows"] == []
    theirs = _pin(scoped)  # không thay danh sách của xã khác
    assert theirs["household_ids"] == [THEIRS]
    assert scoped.delete("/api/sandbox/watch").status_code == 204

    assert login(scoped, "chi-huy-ht").status_code == 200
    assert scoped.get("/api/sandbox/watch").json()["watch_id"] == mine["watch_id"]
    rows = scoped.get("/api/households/review").json()["rows"]
    assert [(r["household_id"], r["basis"]) for r in rows] == [(MINE, "mo_phong")]


def test_team_leads_cannot_open_the_sandbox(scoped: TestClient):
    assert login(scoped, "doi-truong-a").status_code == 200
    for path in ("meta", "households", "curves", "stage?delta_cm=0", "watch"):
        assert scoped.get(f"/api/sandbox/{path}").status_code == 403, path
