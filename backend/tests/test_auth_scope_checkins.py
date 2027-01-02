"""F26 FR-012 với vòng điểm danh (F32), ở chế độ đăng nhập: vòng thuộc xã của các hộ trong vùng.

Người dùng chỉ thấy và thao tác trên vòng của xã mình. Ngoài phạm vi thì 403 "Vòng điểm danh này không thuộc xã bạn phụ
trách" và một ``AUTH:TU_CHOI`` lý do ``pham_vi_xa`` kèm ``round_id``. Soạn vòng chỉ xét hộ thuộc xã của người soạn.
"""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from cuunan.api import main as api
from cuunan.config import Settings
from cuunan.domain.enums import Role
from tests.asgi_stream import read_stream
from tests.test_auth_login import ledger_actions, login, login_settings, make_account, write_accounts
from tests.test_auth_scope import HOA_THINH, SON_THANH
from tests.test_household_review import hh

OUT_OF_SCOPE_ROUND = "Vòng điểm danh này không thuộc xã bạn phụ trách"
DRAFT = {"area": {"kind": "thon", "thon": ["Thôn 9"]}, "event_kind": "mua_lu", "deadline_minutes": 60}


@pytest.fixture
def scoped(
    settings: Settings, tmp_path: Path, monkeypatch, checkin_template
) -> Iterator[tuple[TestClient, str]]:
    def commander(user_id: str, *communes: str):
        return make_account(user_id, Role.CHI_HUY).model_copy(update={"communes": list(communes)})

    write_accounts(
        tmp_path / "accounts.json",
        commander("chi-huy-hai-xa", HOA_THINH, SON_THANH),
        commander("chi-huy-hoa-thinh", HOA_THINH),
        make_account("doi-truong-hoa-thinh", Role.DOI_TRUONG, team_id="doi-ca-no-1"),
    )
    configured = login_settings(settings, tmp_path)
    monkeypatch.setattr(api, "get_settings", lambda: configured)
    with TestClient(api.app) as c:
        c.app.state.center.households.load(  # pyright: ignore
            [hh("H-HT-1", commune_code=HOA_THINH), hh("H-ST-9", commune_code=SON_THANH, thon="Thôn 9")]
        )
        login(c, "chi-huy-hai-xa")
        r = c.post("/api/checkins", json=DRAFT)
        assert r.status_code == 201, r.text
        round_id = r.json()["round_id"]
        assert c.app.state.center.checkin._rounds[round_id].commune_code == SON_THANH  # pyright: ignore
        c.post("/api/auth/logout")
        login(c, "chi-huy-hoa-thinh")
        yield c, round_id


def test_another_communes_round_is_hidden_and_refused(scoped):
    client, round_id = scoped
    assert round_id not in {r["round"]["round_id"] for r in client.get("/api/checkins").json()}
    attempts = (
        ("GET", f"/api/checkins/{round_id}", None),
        ("GET", f"/api/checkins/{round_id}/preview", None),
        ("GET", f"/api/checkins/{round_id}/summary", None),
        ("POST", f"/api/checkins/{round_id}:approve", {}),
        ("POST", f"/api/checkins/{round_id}:cancel", {"reason": "thử ngoài phạm vi"}),
        ("POST", f"/api/checkins/{round_id}:close", {}),
        ("POST", f"/api/checkins/{round_id}/simulator", {"seed": 1}),
    )
    for method, path, body in attempts:
        seen = len(ledger_actions(client))
        r = client.request(method, path, json=body)
        assert r.status_code == 403, (path, r.text)
        assert r.json()["detail"] == OUT_OF_SCOPE_ROUND
        [denial] = ledger_actions(client)[seen:]
        assert (denial.action, denial.payload["reason"], denial.payload["round_id"]) == (
            "AUTH:TU_CHOI",
            "pham_vi_xa",
            round_id,
        )
    assert client.app.state.center.checkin._rounds[round_id].state == "nhap"  # pyright: ignore


def test_the_event_stream_skips_rounds_of_another_commune(scoped):
    """Luồng sự kiện theo đúng quyền của ``GET /api/checkins``: vòng của xã mình, và chỉ bàn trực (FR-012)."""
    client, theirs = scoped
    body = read_stream(client, "/api/events", "since=0", seconds=1.5).text
    assert theirs not in body
    mine = client.post("/api/checkins", json={**DRAFT, "area": {"kind": "thon", "thon": ["Thôn 1"]}}).json()[
        "round_id"
    ]
    assert mine in read_stream(client, "/api/events", "since=0", seconds=1.5).text
    client.post("/api/auth/logout")
    login(client, "doi-truong-hoa-thinh")
    assert mine not in read_stream(client, "/api/events", "since=0", seconds=1.5).text


def test_draft_only_counts_own_communes_households(scoped):
    client, _ = scoped
    before = len(client.app.state.center.checkin._rounds)  # pyright: ignore
    r = client.post("/api/checkins", json=DRAFT)  # "Thôn 9" chỉ có ở xã Sơn Thành
    assert r.status_code != 201, r.text
    assert len(client.app.state.center.checkin._rounds) == before  # pyright: ignore


def test_the_hamlet_list_and_the_chosen_commune_stay_inside_the_officers_own_communes(scoped):
    """Danh sách thôn để chọn chỉ có xã của người soạn; nêu mã xã khác thì không mở được đợt, dù trùng tên thôn."""
    client, _ = scoped
    rows = client.get("/api/checkins/areas").json()
    assert [(r["commune_code"], r["thon"], r["households"]) for r in rows] == [(HOA_THINH, "Thôn 1", 1)]
    own = {**DRAFT, "area": {"kind": "thon", "thon": ["Thôn 1"]}}
    refused = client.post("/api/checkins", json={**own, "commune_code": SON_THANH})
    assert refused.status_code == 400, refused.text
    assert refused.json()["message_vi"] == "Sổ hộ của bạn không có hộ nào ở xã đã chọn"
    assert client.post("/api/checkins", json={**own, "commune_code": HOA_THINH}).status_code == 201
