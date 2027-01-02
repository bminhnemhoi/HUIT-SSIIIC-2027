"""F15 T007 (contracts/task-card-api.md mục 2): ``GET /api/teams/{team_id}/cards``."""

from __future__ import annotations

from datetime import timedelta

from tests.test_auth_login import ledger_actions, login
from tests.test_rbac_team_scope import (  # noqa: F401  (fixture)
    _approved_incident,
    _leader_of,
    teams_client,
)


def _login_leader(client, team_id: str, *, own: bool) -> None:
    client.post("/api/auth/logout")
    assert login(client, _leader_of(client, team_id, own=own)).status_code == 200


def _not_reached(client, team_id: str, iid: str) -> None:
    for status, note in (("nhan", ""), ("khong_tiep_can", "nước chảy xiết")):
        body = {"incident_id": iid, "status": status, "note": note}
        assert client.post(f"/api/teams/{team_id}/status", json=body).status_code == 200


def test_team_lists_its_own_active_cards(teams_client):  # noqa: F811
    iid, team_id = _approved_incident(teams_client)
    _login_leader(teams_client, team_id, own=True)
    r = teams_client.get(f"/api/teams/{team_id}/cards")
    assert r.status_code == 200, r.text
    (card,) = r.json()
    assert (card["incident_id"], card["team_id"], card["status"]) == (iid, team_id, "hieu_luc")
    assert card["plus_code"]
    assert card["has_contact"] is True
    assert "0900000123" not in r.text
    assert "pii://" not in r.text


def test_other_team_is_refused_and_recorded(teams_client):  # noqa: F811
    _, team_id = _approved_incident(teams_client)
    _login_leader(teams_client, team_id, own=False)
    r = teams_client.get(f"/api/teams/{team_id}/cards")
    assert r.status_code == 403
    assert r.json() == {
        "code": "TEAM:KHONG_DUNG_DOI",
        "message_vi": "Thẻ này của đội khác. Liên hệ bàn trực nếu cần.",
    }
    (denied,) = [e for e in ledger_actions(teams_client) if e.action == "AUTH:TU_CHOI"]
    assert denied.payload["op"] == "card.read"
    assert denied.payload["reason"] == "pham_vi_doi"


def test_desk_lists_every_team(teams_client):  # noqa: F811
    iid, team_id = _approved_incident(teams_client)  # đang đăng nhập bằng chỉ huy
    assert [c["incident_id"] for c in teams_client.get(f"/api/teams/{team_id}/cards").json()] == [iid]
    others = [t for t in teams_client.app.state.center.store.teams if t != team_id]
    assert teams_client.get(f"/api/teams/{others[0]}/cards").json() == []
    assert teams_client.get("/api/teams/doi-khong-co/cards").status_code == 404
    teams_client.post("/api/auth/logout")
    assert teams_client.get(f"/api/teams/{team_id}/cards").status_code == 401


def test_revoked_card_is_only_a_notice(teams_client):  # noqa: F811
    """Đội cũ biết thẻ đã thu hồi và vì sao, nhưng không còn thấy nhà ở đâu, có ai (FR-007)."""
    iid, team_id = _approved_incident(teams_client)
    _login_leader(teams_client, team_id, own=True)
    _not_reached(teams_client, team_id, iid)
    assert teams_client.get(f"/api/teams/{team_id}/cards").json() == []
    url = f"/api/teams/{team_id}/cards?include_revoked=true"
    (card,) = teams_client.get(url).json()
    assert (card["status"], bool(card["revoked_reason"]), bool(card["ticket_code"])) == (
        "thu_hoi",
        True,
        True,
    )
    for name in ("lat", "lon", "plus_code", "address_new", "address_old", "raw_place_text", "people_count"):
        assert card[name] is None, name
    for name in ("vulnerable", "hazards", "households"):
        assert card[name] == [], name
    assert card["rationale_vi"] is None

    center = teams_client.app.state.center
    (stored,) = center.store.cards.values()
    assert stored.plus_code  # chỉ bản trả cho đội bị lược, thẻ trong kho giữ nguyên
    late = stored.updated_at - timedelta(hours=25)
    center.store.cards[stored.card_id] = stored.model_copy(update={"updated_at": late})
    assert teams_client.get(url).json() == []  # quá 24 giờ thì thôi nhắc
