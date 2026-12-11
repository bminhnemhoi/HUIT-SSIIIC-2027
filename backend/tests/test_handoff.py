"""F12 US6 — thẻ chuyển giao đến đúng nơi (AC-F12-20; ``specs/012-operator-console``, research R12).

Bảng luật nơi nhận là cố định theo ``Hazard``; hệ thống KHÔNG tự gửi gì ra ngoài. Lệnh ghi nhận chỉ nhận tác nhân là
người (``truc_xa``, ``chi_huy``) và ghi đúng một ``HANDOFF:GHI_NHAN`` cho mỗi cặp (sự vụ, nơi nhận, mã người).
"""

from __future__ import annotations

from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from cuunan.api import main as api
from cuunan.auth.permissions import RoleDeniedError
from cuunan.domain.enums import ActorKind, Channel, Hazard, Role
from cuunan.domain.state_machine import Actor
from cuunan.service.center import NotFoundError
from cuunan.service.handoff import AGENCIES, HandoffService, suggest_agencies
from tests.test_api import CHI_HUY, DOI, QUAN_TRI, TRUC

CAP_CUU = "ba e kho tho lam, can xe cap cuu gap o thon 2 Hoa Thinh"
TRUC_XA = Actor(ActorKind.HUMAN, "truc-xa-b", Role.TRUC_XA)
CHI_HUY_A = Actor(ActorKind.HUMAN, "chi-huy-a", Role.CHI_HUY)
LOG = "HANDOFF:GHI_NHAN"


def handoffs(center, incident_id: str):
    return [e for e in center.ledger.for_incident(incident_id) if e.action == LOG]


@pytest.fixture
def incident_id(center) -> str:
    return center.ingest(CAP_CUU, Channel.ZALO).incident_id


# ------------------------------------------------------------------ bảng luật
def test_handoff_suggests_agency_by_hazard():
    assert suggest_agencies([Hazard.CAP_CUU_Y_TE]) == ["TRAM_Y_TE_XA", "CAP_CUU_115"]
    assert suggest_agencies([Hazard.THIEU_NHU_YEU_PHAM]) == ["UBND_XA"]
    for rescue in (Hazard.NUOC_DANG, Hazard.MAC_KET, Hazard.SAT_LO):
        assert suggest_agencies([rescue]) == []  # đội cứu hộ của xã lo, không chuyển giao
    assert suggest_agencies([Hazard.KHAC]) == []  # cán bộ chọn tay từ danh mục
    assert suggest_agencies([]) == []
    # nhiều nguy hiểm: gộp theo thứ tự bảng luật, không trùng
    both = suggest_agencies([Hazard.THIEU_NHU_YEU_PHAM, Hazard.NUOC_DANG, Hazard.CAP_CUU_Y_TE])
    assert both == ["TRAM_Y_TE_XA", "CAP_CUU_115", "UBND_XA"]


def test_catalog_has_the_unified_emergency_number_and_labels():
    assert set(AGENCIES) == {
        "TRAM_Y_TE_XA",
        "CAP_CUU_115",
        "CUU_HOA_114",
        "CONG_AN_113",
        "TONG_DAI_112",
        "UBND_XA",
    }
    assert AGENCIES["TONG_DAI_112"].tel == "112"
    assert all(a.label_vi for a in AGENCIES.values())
    # số quốc gia có nút gọi; đơn vị của xã thì số do xã nhập sau, hệ thống không đoán
    assert AGENCIES["TRAM_Y_TE_XA"].tel is None


def test_every_suggested_code_is_in_the_catalog():
    for hazard in Hazard:
        assert set(suggest_agencies([hazard])) <= set(AGENCIES)


def test_suggestion_for_a_real_incident(center, incident_id):
    svc = HandoffService(center)
    assert center.incident(incident_id).hazards == [Hazard.CAP_CUU_Y_TE]
    assert svc.suggestion(incident_id)["suggested"] == ["TRAM_Y_TE_XA", "CAP_CUU_115"]
    with pytest.raises(NotFoundError):
        svc.suggestion("inc-khong-co")


# ------------------------------------------------------------------ ghi nhận
def test_handoff_record_is_human_only_and_logged_once(center, incident_id):
    svc = HandoffService(center)
    inc = center.incident(incident_id)
    before = (inc.state, inc.triage.category, len(center.store.outbox), center.store.last_seq)
    card, created = svc.record(incident_id, "TRAM_Y_TE_XA", TRUC_XA)
    assert created
    assert (card.incident_id, card.chosen, card.actor_id, card.actor_role) == (
        incident_id,
        "TRAM_Y_TE_XA",
        "truc-xa-b",
        Role.TRUC_XA,
    )
    again, created2 = svc.record(incident_id, "TRAM_Y_TE_XA", TRUC_XA)  # bấm hai lần cùng nơi nhận
    assert not created2
    assert again.at == card.at
    (entry,) = handoffs(center, incident_id)
    assert (entry.actor_kind, entry.actor_id) == (ActorKind.HUMAN, "truc-xa-b")
    assert entry.payload["incident_id"] == incident_id
    assert entry.payload["chosen"] == "TRAM_Y_TE_XA"
    # mức, trạng thái, hộp thư đi, luồng sự kiện: không đổi
    inc = center.incident(incident_id)
    assert (inc.state, inc.triage.category, len(center.store.outbox), center.store.last_seq) == before
    assert center.ledger.verify()


def test_handoff_key_is_incident_agency_and_actor(center, incident_id):
    svc = HandoffService(center)
    svc.record(incident_id, "TRAM_Y_TE_XA", TRUC_XA)
    svc.record(incident_id, "CAP_CUU_115", TRUC_XA)  # nơi nhận khác: một bản ghi mới
    svc.record(incident_id, "TRAM_Y_TE_XA", CHI_HUY_A)  # người khác: một bản ghi mới
    chosen = [(e.actor_id, e.payload["chosen"]) for e in handoffs(center, incident_id)]
    assert chosen == [
        ("truc-xa-b", "TRAM_Y_TE_XA"),
        ("truc-xa-b", "CAP_CUU_115"),
        ("chi-huy-a", "TRAM_Y_TE_XA"),
    ]


def test_handoff_accepts_the_unified_emergency_number_even_if_not_suggested(center, incident_id):
    card, created = HandoffService(center).record(incident_id, "TONG_DAI_112", TRUC_XA)
    assert created
    assert card.chosen == "TONG_DAI_112"


@pytest.mark.parametrize(
    "actor",
    [
        Actor(ActorKind.SYSTEM, "supervisor"),
        Actor(ActorKind.MODEL, "llm", Role.CHI_HUY),
        Actor(ActorKind.HUMAN, "doi-truong-c", Role.DOI_TRUONG),
        Actor(ActorKind.HUMAN, "quan-tri-d", Role.QUAN_TRI),
        Actor(ActorKind.HUMAN, "khong-vai"),
    ],
    ids=["he_thong", "mo_hinh", "doi_truong", "quan_tri", "khong_vai"],
)
def test_handoff_refuses_non_human_and_other_roles(center, incident_id, actor):
    with pytest.raises(RoleDeniedError):
        HandoffService(center).record(incident_id, "TRAM_Y_TE_XA", actor)
    assert handoffs(center, incident_id) == []


def test_handoff_refuses_a_code_outside_the_catalog(center, incident_id):
    with pytest.raises(ValueError, match="nơi nhận"):
        HandoffService(center).record(incident_id, "BO_QUOC_PHONG", TRUC_XA)
    assert handoffs(center, incident_id) == []


def test_handoff_for_an_unknown_incident_is_not_found(center):
    with pytest.raises(NotFoundError):
        HandoffService(center).record("inc-khong-co", "TRAM_Y_TE_XA", TRUC_XA)


def test_recorded_handoffs_are_listed_for_the_card(center, incident_id):
    svc = HandoffService(center)
    svc.record(incident_id, "CAP_CUU_115", CHI_HUY_A)
    listed = svc.suggestion(incident_id)["recorded"]
    assert [(r["chosen"], r["actor_id"], r["actor_role"]) for r in listed] == [
        ("CAP_CUU_115", "chi-huy-a", "chi_huy")
    ]


# ------------------------------------------------------------------ qua HTTP
@pytest.fixture
def client(settings, monkeypatch) -> Iterator[TestClient]:
    monkeypatch.setattr(api, "get_settings", lambda: settings)
    with TestClient(api.app) as c:
        yield c


def _incident_over_http(client: TestClient) -> str:
    return client.post("/api/messages", json={"text": CAP_CUU, "channel": "zalo"}).json()["incident_id"]


def test_get_handoff_returns_suggestion_and_catalog(client):
    iid = _incident_over_http(client)
    r = client.get(f"/api/incidents/{iid}/handoff")  # đọc như chi tiết sự vụ: không đòi danh tính ở GĐ0
    assert r.status_code == 200
    body = r.json()
    assert body["suggested"] == ["TRAM_Y_TE_XA", "CAP_CUU_115"]
    codes = [a["code"] for a in body["catalog"]]
    assert "TONG_DAI_112" in codes
    by_code = {a["code"]: a for a in body["catalog"]}
    assert by_code["CAP_CUU_115"]["tel"] == "115"
    assert by_code["TRAM_Y_TE_XA"]["tel"] is None
    assert body["recorded"] == []
    assert client.get("/api/incidents/inc-khong-co/handoff").status_code == 404


def test_post_handoff_needs_identity_a_desk_role_and_a_known_code(client):
    iid = _incident_over_http(client)
    url = f"/api/incidents/{iid}/handoff"
    assert client.post(url, json={"chosen": "TRAM_Y_TE_XA"}).status_code == 401
    for who in (DOI, QUAN_TRI):
        r = client.post(url, json={"chosen": "TRAM_Y_TE_XA"}, headers=who)
        assert r.status_code == 403
        assert r.json()["op"] == "handoff.record"
    assert client.post(url, json={"chosen": "BO_QUOC_PHONG"}, headers=TRUC).status_code == 422
    assert client.post(url, json={}, headers=TRUC).status_code == 422
    assert (
        client.post(
            "/api/incidents/inc-khong-co/handoff", json={"chosen": "TRAM_Y_TE_XA"}, headers=TRUC
        ).status_code
        == 404
    )
    ledger = client.get("/api/ledger", params={"incident_id": iid}).json()
    assert [e for e in ledger if e["action"] == LOG] == []


def test_post_handoff_logs_once_and_keeps_the_incident_untouched(client):
    iid = _incident_over_http(client)
    before = client.get(f"/api/incidents/{iid}").json()
    outbox = client.get("/api/outbox").json()
    url = f"/api/incidents/{iid}/handoff"
    first = client.post(url, json={"chosen": "TRAM_Y_TE_XA"}, headers=TRUC)
    second = client.post(url, json={"chosen": "TRAM_Y_TE_XA"}, headers=TRUC)
    assert (first.status_code, second.status_code) == (200, 200)
    assert (first.json()["created"], second.json()["created"]) == (True, False)
    card = first.json()
    assert (card["incident_id"], card["chosen"], card["actor_id"], card["actor_role"]) == (
        iid,
        "TRAM_Y_TE_XA",
        "truc-b",
        "truc_xa",
    )
    assert card["suggested"] == ["TRAM_Y_TE_XA", "CAP_CUU_115"]
    ledger = client.get("/api/ledger", params={"incident_id": iid}).json()
    logged = [e for e in ledger if e["action"] == LOG]
    assert len(logged) == 1
    assert logged[0]["actor_id"] == "truc-b"
    after = client.get(f"/api/incidents/{iid}").json()
    assert after["state"] == before["state"]
    assert after["priority"] == before["priority"]
    assert client.get("/api/outbox").json() == outbox  # không gửi gì ra ngoài
    listed = client.get(url).json()["recorded"]
    assert [r["chosen"] for r in listed] == ["TRAM_Y_TE_XA"]
    assert client.post(url, json={"chosen": "CAP_CUU_115"}, headers=CHI_HUY).status_code == 200
    assert (
        len([e for e in client.get("/api/ledger", params={"incident_id": iid}).json() if e["action"] == LOG])
        == 2
    )
