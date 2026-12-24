"""F26 FR-012 với sổ hộ (F38), ở chế độ đăng nhập: người dùng chỉ xem và ghi hộ thuộc xã của tài khoản.

Hộ có ``commune_code`` (mã xã mới). Ngoài phạm vi thì 403 "Hộ này không thuộc xã bạn phụ trách" và một ``AUTH:TU_CHOI``
lý do ``pham_vi_xa`` kèm ``household_id``; tình trạng hộ không đổi. Hàng rà soát, bản đồ hộ và độ phủ chỉ tính hộ trong xã.
Ở chế độ demo không lọc (danh tính tự khai).
"""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from cuunan.api import main as api
from cuunan.config import Settings
from cuunan.domain.enums import ActorKind, Channel, Role
from cuunan.domain.state_machine import Actor
from tests.test_auth_login import ledger_actions, login, login_settings, make_account, write_accounts
from tests.test_auth_scope import HOA_THINH, MSG_HOA_THINH, SON_THANH
from tests.test_household_review import hh

OUT_OF_SCOPE_HOUSEHOLD = "Hộ này không thuộc xã bạn phụ trách"
MINE, THEIRS = "H-HT-1", "H-ST-1"


@pytest.fixture
def scoped(settings: Settings, tmp_path: Path, monkeypatch) -> Iterator[TestClient]:
    truc = make_account("truc-hoa-thinh", Role.TRUC_XA).model_copy(update={"communes": [HOA_THINH]})
    write_accounts(tmp_path / "accounts.json", truc)
    configured = login_settings(settings, tmp_path)
    monkeypatch.setattr(api, "get_settings", lambda: configured)
    with TestClient(api.app) as c:
        c.app.state.center.households.load(  # pyright: ignore
            [hh(MINE, commune_code=HOA_THINH), hh(THEIRS, commune_code=SON_THANH)]
        )
        assert login(c, "truc-hoa-thinh").status_code == 200
        yield c


def _state(client: TestClient, household_id: str):
    history = client.app.state.center.households.history(household_id)  # pyright: ignore
    return history[-1].state if history else None


def test_household_lists_show_own_commune_only(scoped: TestClient):
    review = {row["household_id"] for row in scoped.get("/api/households/review").json()["rows"]}
    assert MINE in review
    assert THEIRS not in review
    mapped = {f["properties"]["household_id"] for f in scoped.get("/api/households/map").json()["features"]}
    assert mapped == {MINE}
    assert scoped.get("/api/households/coverage").json()["in_flood"] == 1


def test_waiting_check_requests_show_own_commune_only(scoped: TestClient):
    center = scoped.app.state.center  # pyright: ignore
    commander = Actor(ActorKind.HUMAN, "chi-huy-a", Role.CHI_HUY)
    for household_id in (MINE, THEIRS):
        center.households.request_check(household_id, commander, "")
    rows = scoped.get("/api/households/check-requests").json()
    assert [row["household_id"] for row in rows] == [MINE]


def test_writing_another_communes_household_is_refused_and_logged(scoped: TestClient):
    before = _state(scoped, THEIRS)
    attempts = (
        (f"/api/households/{THEIRS}/status", {"state": "o_lai_an_toan", "source": "to_truong", "note": ""}),
        (
            "/api/households/status:bulk",
            {"household_ids": [MINE, THEIRS], "state": "da_so_tan", "source": "diem_so_tan"},
        ),
        (f"/api/households/{THEIRS}/check-request", {"note": "chưa liên lạc được"}),
        (f"/api/households/{THEIRS}/check", {"note": "gọi không được"}),
    )
    for path, body in attempts:
        seen = len(ledger_actions(scoped))
        r = scoped.post(path, json=body)
        assert r.status_code == 403, (path, r.text)
        assert r.json()["detail"] == OUT_OF_SCOPE_HOUSEHOLD
        [denial] = ledger_actions(scoped)[seen:]
        assert denial.action == "AUTH:TU_CHOI"
        assert denial.payload["reason"] == "pham_vi_xa"
        assert denial.payload["household_id"] == THEIRS
    assert _state(scoped, THEIRS) == before
    assert _state(scoped, MINE) != "da_so_tan"  # cả lô bị từ chối, không ghi nửa chừng


def test_own_commune_household_can_be_written(scoped: TestClient):
    r = scoped.post(f"/api/households/{MINE}/status", json={"state": "o_lai_an_toan", "source": "to_truong"})
    assert r.status_code == 200, r.text


def test_linking_another_communes_household_to_an_own_incident_is_refused(scoped: TestClient):
    center = scoped.app.state.center  # pyright: ignore
    incident_id = center.ingest(MSG_HOA_THINH, Channel.ZALO).incident_id
    r = scoped.post(f"/api/incidents/{incident_id}/household-link", json={"household_id": THEIRS})
    assert r.status_code == 403, r.text
    assert r.json()["detail"] == OUT_OF_SCOPE_HOUSEHOLD
    assert (
        scoped.post(f"/api/incidents/{incident_id}/household-link", json={"household_id": MINE}).status_code
        == 200
    )
