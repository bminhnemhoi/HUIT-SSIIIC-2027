"""F15 T016 (AC-F15-03, AC-F15-12, AC-F15-13): chỉ đội đang được giao và bàn trực xem được số của người báo.

Số không nằm trên thẻ. Mỗi lần xem là một lời gọi riêng, có một bản ghi ``CONTACT:XEM`` chỉ mang mã thẻ và mã tin.
"""

from __future__ import annotations

import json
from datetime import datetime, timedelta

import pytest

from cuunan.domain.enums import Channel, SenderKind
from cuunan.service import PlanDecision
from tests.test_api import client  # noqa: F401  (fixture)
from tests.test_auth_login import ledger_actions, login
from tests.test_center_flow import MSG_A
from tests.test_rbac_team_scope import (  # noqa: F401  (fixture)
    _approved_incident,
    _leader_of,
    teams_client,
)

PHONE = "0900000123"  # số trong MSG_A
OTHER_PHONE = "0900000124"
CALL_DESK = "Gọi qua bàn trực"


def _card_id(client, iid: str) -> str:  # noqa: F811
    return client.app.state.center.store.active_card_ids[iid]


def _entries(client, action: str) -> list:  # noqa: F811
    return [e for e in ledger_actions(client) if e.action == action]


def _as_leader(client, team_id: str, *, own: bool) -> str:  # noqa: F811
    client.post("/api/auth/logout")
    user = _leader_of(client, team_id, own=own)
    assert login(client, user).status_code == 200
    return user


@pytest.mark.parametrize("accepted", [False, True], ids=["ASSIGNED", "EN_ROUTE"])
def test_assigned_team_sees_contact(teams_client, accepted):  # noqa: F811
    iid, team_id = _approved_incident(teams_client)
    card_id = _card_id(teams_client, iid)
    leader = _as_leader(teams_client, team_id, own=True)
    if accepted:
        body = {"incident_id": iid, "status": "nhan"}
        assert teams_client.post(f"/api/teams/{team_id}/status", json=body).status_code == 200

    r = teams_client.get(f"/api/cards/{card_id}/contact")
    assert r.status_code == 200, r.text
    assert r.headers["cache-control"] == "no-store"
    body = r.json()
    assert (body["card_id"], body["phone"]) == (card_id, PHONE)
    left = datetime.fromisoformat(body["valid_until"]) - teams_client.app.state.center.now()
    assert timedelta(0) < left <= timedelta(minutes=5)

    (seen,) = _entries(teams_client, "CONTACT:XEM")
    assert (seen.actor_id, seen.incident_id) == (leader, iid)
    report_id = teams_client.app.state.center.incident(iid).requests[0].report_id
    assert seen.payload == {"card_id": card_id, "report_id": report_id}
    whole = json.dumps([e.model_dump(mode="json") for e in ledger_actions(teams_client)], ensure_ascii=False)
    assert PHONE not in whole
    assert "pii://" not in whole  # nhật ký không xóa được: không giữ cả khóa liên lạc (F02 quy tắc 2)


def test_every_view_is_recorded(teams_client):  # noqa: F811
    iid, team_id = _approved_incident(teams_client)
    card_id = _card_id(teams_client, iid)
    _as_leader(teams_client, team_id, own=True)
    for _ in range(3):
        assert teams_client.get(f"/api/cards/{card_id}/contact").status_code == 200
    assert len(_entries(teams_client, "CONTACT:XEM")) == 3


def test_other_team_cannot_see_contact(teams_client):  # noqa: F811
    iid, team_id = _approved_incident(teams_client)
    card_id = _card_id(teams_client, iid)
    other = _as_leader(teams_client, team_id, own=False)
    r = teams_client.get(f"/api/cards/{card_id}/contact")
    assert r.status_code == 403
    assert r.json()["code"] == "CONTACT:SAI_DOI"
    assert PHONE not in r.text
    (denied,) = _entries(teams_client, "AUTH:TU_CHOI")
    assert (denied.actor_id, denied.incident_id) == (other, iid)
    assert (denied.payload["op"], denied.payload["reason"]) == ("card.contact", "pham_vi_doi")
    assert _entries(teams_client, "CONTACT:XEM") == []


def test_old_team_loses_contact(teams_client):  # noqa: F811
    """Đội A báo không tiếp cận được, sự vụ về hàng chờ: đội A mở lại thẻ cũ thì không còn thấy số."""
    iid, team_id = _approved_incident(teams_client)
    card_id = _card_id(teams_client, iid)
    _as_leader(teams_client, team_id, own=True)
    for status, note in (("nhan", ""), ("khong_tiep_can", "nước chảy xiết")):
        body = {"incident_id": iid, "status": status, "note": note}
        assert teams_client.post(f"/api/teams/{team_id}/status", json=body).status_code == 200
    r = teams_client.get(f"/api/cards/{card_id}/contact")
    assert r.status_code == 403
    assert r.json()["code"] == "CONTACT:THE_THU_HOI"
    assert PHONE not in r.text
    assert _entries(teams_client, "CONTACT:XEM") == []
    assert _entries(teams_client, "AUTH:TU_CHOI")[-1].payload["chi_tiet"] == "the_thu_hoi"


def test_finished_job_hides_contact(teams_client):  # noqa: F811
    iid, team_id = _approved_incident(teams_client)
    card_id = _card_id(teams_client, iid)
    _as_leader(teams_client, team_id, own=True)
    for status in ("nhan", "da_an_toan"):
        body = {"incident_id": iid, "status": status}
        assert teams_client.post(f"/api/teams/{team_id}/status", json=body).status_code == 200
    r = teams_client.get(f"/api/cards/{card_id}/contact")
    assert (r.status_code, r.json()["code"]) == (403, "CONTACT:THE_THU_HOI")


def test_desk_sees_contact_and_needs_a_role(teams_client):  # noqa: F811
    iid, _ = _approved_incident(teams_client)  # đang đăng nhập bằng chỉ huy
    card_id = _card_id(teams_client, iid)
    assert teams_client.get(f"/api/cards/{card_id}/contact").json()["phone"] == PHONE
    assert teams_client.get("/api/cards/card-khong-co/contact").status_code == 404
    teams_client.post("/api/auth/logout")
    assert teams_client.get(f"/api/cards/{card_id}/contact").status_code == 401


def _demo_card(client, commander, text: str = MSG_A) -> tuple[str, str]:  # noqa: F811
    center = client.app.state.center
    iid = center.ingest(text, Channel.WEB).incident_id
    plan = center.propose_dispatch()
    center.decide_plan(plan["plan_id"], PlanDecision(approve=[iid]), commander)
    return iid, _card_id(client, iid)


def test_demo_identity_is_not_enough_for_a_team(client, commander):  # noqa: F811
    """Chế độ demo: đội là do người gọi tự khai, nên đội trưởng không xem được số (F15 research R1); bàn trực thì xem được."""
    _, card_id = _demo_card(client, commander)
    leader = {"X-Actor-Id": "doi-truong-c", "X-Actor-Role": "doi_truong"}
    r = client.get(f"/api/cards/{card_id}/contact", headers=leader)
    assert (r.status_code, r.json()["code"]) == (403, "CONTACT:CAN_DANG_NHAP")
    assert CALL_DESK in r.json()["message_vi"]
    admin = {"X-Actor-Id": "quan-tri-a", "X-Actor-Role": "quan_tri"}
    assert client.get(f"/api/cards/{card_id}/contact", headers=admin).status_code == 403
    desk = {"X-Actor-Id": "truc-xa-b", "X-Actor-Role": "truc_xa"}
    assert client.get(f"/api/cards/{card_id}/contact", headers=desk).json()["phone"] == PHONE


def test_no_number_left(client, commander):  # noqa: F811
    _, card_id = _demo_card(client, commander, MSG_A.replace(PHONE, "").replace("SĐT", ""))
    desk = {"X-Actor-Id": "truc-xa-b", "X-Actor-Role": "truc_xa"}
    r = client.get(f"/api/cards/{card_id}/contact", headers=desk)
    assert r.status_code == 404
    assert r.json()["message_vi"] == "Người báo không để lại số. Gọi bàn trực để được hỗ trợ."
    assert [e for e in ledger_actions(client) if e.action == "CONTACT:XEM"] == []


def test_number_of_the_person_in_danger_comes_first(client, commander):  # noqa: F811
    """Sự vụ có nhiều người báo: gọi số của chính người gặp nạn trước, không phải số báo sau cùng của người thân."""
    iid, card_id = _demo_card(client, commander)
    center = client.app.state.center
    inc = center.incident(iid)
    victim = inc.requests[0].model_copy(update={"sender_kind": SenderKind.NAN_NHAN})
    relative = victim.model_copy(
        update={
            "report_id": "bao-ho-1",
            "sender_kind": SenderKind.NGUOI_THAN,
            "contact_ref": center.vault.store(OTHER_PHONE),
            "received_at": victim.received_at + timedelta(minutes=5),
        }
    )
    inc.requests = [victim, relative]
    desk = {"X-Actor-Id": "truc-xa-b", "X-Actor-Role": "truc_xa"}
    body = client.get(f"/api/cards/{card_id}/contact", headers=desk).json()
    assert (body["phone"], body["sender_kind"]) == (PHONE, "nan_nhan")
    inc.requests = [victim.model_copy(update={"contact_ref": None}), relative]
    body = client.get(f"/api/cards/{card_id}/contact", headers=desk).json()
    assert (body["phone"], body["sender_kind"]) == (OTHER_PHONE, "nguoi_than")
