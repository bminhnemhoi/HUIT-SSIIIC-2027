"""F38 qua HTTP: không lộ danh tính (AC-F38-08), hàng rà soát tách khỏi hàng sự vụ (AC-F38-02)."""

from __future__ import annotations

from collections.abc import Iterator
from datetime import timedelta

import pytest
from fastapi.testclient import TestClient

from cuunan.api import main as api
from cuunan.domain.enums import ActorKind, Channel, Role
from cuunan.domain.households import HouseholdState, StatusSource
from cuunan.domain.state_machine import Actor
from cuunan.nlp.normalize import PHONE
from tests.test_api import TRUC
from tests.test_household_review import OUT, hh

REVIEW_KEYS = {
    "household_id",
    "commune_code",
    "thon",
    "members",
    "flags",
    "state",
    "silent_minutes",
    "reason_vi",
    "suggestion",
    "open_check_request_id",
    "open_check_incident_id",
    "basis",  # F40: vùng ngập thật hay danh sách theo dõi mô phỏng
    "simulated_stage_delta_cm",
}
MAP_KEYS = {
    "household_id",
    "thon",
    "members",
    "state",
    "cannot_self_move",
    "location_resolution",
    "outside_image",
}
TRUC_ACTOR_B = Actor(ActorKind.HUMAN, "truc-b", Role.TRUC_XA)
P1_TEXT = "Cứu với nước ngập tới mái ở thôn Mỹ Phú xã Hòa Thịnh huyện Tây Hòa Phú Yên, có bà 85 tuổi liệt"


@pytest.fixture
def client(settings, monkeypatch) -> Iterator[TestClient]:
    monkeypatch.setattr(api, "get_settings", lambda: settings)
    with TestClient(api.app) as c:
        yield c


def _seed(client):
    center = api.app.state.center
    now = center.now()
    center.households.load(
        [
            hh(
                "A",
                cannot_self_move=True,
                contact_ref="ref-0ff3fca07aca0785",
                vulnerable=["nam_liet", "nguoi_gia"],
            ),
            hh("B", lives_alone=True, last_contact_at=now - timedelta(hours=2)),
            hh("C", single_storey=True, vulnerable=["tre_so_sinh"]),
            hh("D", at=OUT),
        ]
    )
    center.households.record_status("C", HouseholdState.DA_SO_TAN, StatusSource.DIEM_SO_TAN, "to-truong", now)
    return center


def _strings(obj):
    if isinstance(obj, dict):
        for k, v in obj.items():
            yield str(k)
            yield from _strings(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from _strings(v)
    elif obj is not None:
        yield str(obj)


def test_household_views_hide_identity(client):
    _seed(client)
    review = client.get("/api/households/review", headers=TRUC).json()
    assert review["rows"]
    for row in review["rows"]:
        assert set(row) <= REVIEW_KEYS
    fmap = client.get("/api/households/map", headers=TRUC)
    assert fmap.status_code == 200
    body = fmap.json()
    assert body["type"] == "FeatureCollection"
    feats = {f["properties"]["household_id"]: f for f in body["features"]}
    assert set(feats) == {"A", "B", "C"}  # chỉ hộ trong vùng ngập
    for f in body["features"]:
        assert set(f["properties"]) <= MAP_KEYS
        assert f["geometry"]["type"] == "Point"
    assert feats["C"]["properties"]["state"] == "da_so_tan"
    assert feats["A"]["properties"]["cannot_self_move"] is True
    for payload in (review, body):
        for s in _strings(payload):
            assert not PHONE.search(s)
            assert "ref-" not in s  # khóa liên lạc cũng không ra ngoài
    assert client.get("/api/households/map").status_code == 401


def test_review_queue_separate_from_incidents(client):
    center = _seed(client)
    center.ingest(P1_TEXT, Channel.ZALO, phone="0900000123")
    incident_ids = set(center.store.incidents)
    assert incident_ids
    queue = client.get("/api/incidents", headers=TRUC).json()
    items = queue if isinstance(queue, list) else queue.get("items", queue.get("incidents", []))
    queue_ids = {i["incident_id"] for i in items}
    assert queue_ids == incident_ids  # hàng sự vụ chỉ có sự vụ
    assert not any("household_id" in i for i in items)
    review = client.get("/api/households/review", headers=TRUC).json()
    assert {r["household_id"] for r in review["rows"]} == {"A", "B"}
    assert not ({r["household_id"] for r in review["rows"]} & incident_ids)


# ------------------------------------------------------------------ F38 US8: ghi trạng thái hộ (AC-F38-23..25)
def _registry(center, *ids: str):
    center.households.load([hh(i) for i in ids])
    return center.households


def test_record_status_from_team_leader(client):
    svc = _registry(api.app.state.center, "H-1")
    r = client.post(
        "/api/households/H-1/status",
        headers=TRUC,
        json={"state": "o_lai_an_toan", "source": "to_truong", "note": "tổ trưởng gọi được"},
    )
    assert r.status_code == 200, r.text
    ev = svc.history("H-1")[-1]
    assert (ev.state, ev.source, ev.actor_id) == (
        HouseholdState.O_LAI_AN_TOAN,
        StatusSource.TO_TRUONG,
        "truc-b",
    )
    assert ev.expires_at == ev.at + timedelta(hours=6)
    assert r.json()["event_id"] == ev.event_id


def test_bulk_evacuation_reports_unknown_ids(client):
    svc = _registry(api.app.state.center, "H-1", "H-2", "H-3", "H-4")
    r = client.post(
        "/api/households/status:bulk",
        headers=TRUC,
        json={
            "household_ids": ["H-1", "H-2", "H-KHONG-CO", "H-3", "H-4"],
            "state": "da_so_tan",
            "source": "diem_so_tan",
        },
    )
    assert r.status_code == 200, r.text
    body = r.json()
    assert sorted(body["updated"]) == ["H-1", "H-2", "H-3", "H-4"]
    assert body["unknown_ids"] == ["H-KHONG-CO"]
    for hid in ("H-1", "H-2", "H-3", "H-4"):
        ev = svc.history(hid)[-1]
        assert (ev.state, ev.source) == (HouseholdState.DA_SO_TAN, StatusSource.DIEM_SO_TAN)


def test_status_write_requires_role(client):
    svc = _registry(api.app.state.center, "H-1")
    doi = {"X-Actor-Id": "doi-c", "X-Actor-Role": "doi_truong"}
    body = {"state": "da_so_tan", "source": "diem_so_tan", "note": ""}
    denied = client.post("/api/households/H-1/status", headers=doi, json=body)
    assert denied.status_code == 403
    assert (
        "ghi tình trạng hộ" in denied.json()["detail"]
    )  # thông báo tiếng Việt nêu việc bị từ chối và vai cần có
    assert "Cán bộ trực xã" in denied.json()["detail"]
    assert client.post("/api/households/H-1/status", json=body).status_code == 401
    bulk = {"household_ids": ["H-1"], "state": "da_so_tan", "source": "diem_so_tan"}
    assert client.post("/api/households/status:bulk", headers=doi, json=bulk).status_code == 403
    assert svc.history("H-1") == []


def test_safe_stay_conflicts_with_open_incident(client):
    center = api.app.state.center
    svc = _registry(center, "H-1")
    iid, _ = center.create_check_incident("H-1", TRUC_ACTOR_B)
    events = len(svc.history("H-1"))
    r = client.post(
        "/api/households/H-1/status",
        headers=TRUC,
        json={"state": "o_lai_an_toan", "source": "to_truong", "note": ""},
    )
    assert r.status_code == 409
    assert iid in r.json()["detail"]
    assert len(svc.history("H-1")) == events
    # Ghi sai cặp trạng thái và nguồn: 422 kèm lý do, sổ không đổi
    bad = client.post(
        "/api/households/H-1/status", headers=TRUC, json={"state": "da_kiem_tra", "source": "can_bo"}
    )
    assert bad.status_code == 422
    assert len(svc.history("H-1")) == events
