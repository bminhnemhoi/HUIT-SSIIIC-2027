import xml.etree.ElementTree as ET

import pytest
from fastapi.testclient import TestClient

from cuunan.api import main as api
from cuunan.reports import CAP_NS
from tests.test_center_flow import MSG_A

CHI_HUY = {"X-Actor-Id": "chi-huy-a", "X-Actor-Role": "chi_huy"}
TRUC = {"X-Actor-Id": "truc-b", "X-Actor-Role": "truc_xa"}


@pytest.fixture
def client(settings, monkeypatch):
    monkeypatch.setattr(api, "get_settings", lambda: settings)
    with TestClient(api.app) as c:
        yield c


def test_health_and_meta(client):
    h = client.get("/health").json()
    assert h["status"] == "ok"
    assert h["mode"] == "OFFLINE"
    assert h["ledger_valid"] is True
    assert "P1" in client.get("/api/meta").json()["priorities"]


def test_post_message_and_ticket(client):
    r = client.post("/api/messages", json={"text": MSG_A, "channel": "web"})
    assert r.status_code == 201
    body = r.json()
    assert body["priority"] == "P1"
    t = client.get(f"/api/tickets/{body['ticket_code']}").json()
    assert t["status_vi"]
    assert "0900000123" not in client.get(f"/api/incidents/{body['incident_id']}").text


def test_actions_need_identity_and_role(client):
    iid = client.post("/api/messages", json={"text": MSG_A}).json()["incident_id"]
    assert client.post(f"/api/incidents/{iid}/callback", json={"result": "xac_nhan"}).status_code == 401
    plan = client.post("/api/dispatch/propose").json()
    r = client.post(f"/api/dispatch/{plan['plan_id']}/decision", json={"approve": [iid]}, headers=TRUC)
    assert r.status_code == 403
    r = client.post(f"/api/dispatch/{plan['plan_id']}/decision", json={"approve": [iid]}, headers=CHI_HUY)
    assert r.status_code == 200
    assert r.json()["status"] == "DA_DUYET"


def test_reports_and_ledger(client):
    client.post("/api/messages", json={"text": MSG_A})
    s = client.get("/api/reports/sitrep").json()
    assert s["numbers"]["by_priority"]["P1"] == 1
    assert "BÁO CÁO NHANH" in s["text_vi"]
    root = ET.fromstring(client.get("/api/reports/cap.xml").content)
    assert root.tag == f"{{{CAP_NS}}}alert"
    assert root.find(f"{{{CAP_NS}}}info/{{{CAP_NS}}}area/{{{CAP_NS}}}circle") is not None
    assert client.get("/api/ledger/verify").json()["valid"] is True


def test_unknown_incident_404(client):
    assert client.get("/api/incidents/khong-co").status_code == 404


def test_flood_zones_and_clock(client):
    gj = client.get("/api/reference/flood-zones").json()
    assert gj["features"][0]["properties"]["zone_id"] == "Z-TEST-1"
    assert client.get("/health").json()["now"]
