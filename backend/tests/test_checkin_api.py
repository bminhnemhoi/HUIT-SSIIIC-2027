"""F32 T014, T043: điểm HTTP của đợt điểm danh (contracts/checkin-api.md)."""

from __future__ import annotations

from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from cuunan.api import main as api
from tests.test_api import TRUC
from tests.test_checkin_rounds import homes

CHI = {"X-Actor-Id": "chi-huy-a", "X-Actor-Role": "chi_huy"}
BODY = {"area": {"kind": "thon", "thon": ["Thôn 1"]}, "event_kind": "mua_lu", "deadline_minutes": 60}


@pytest.fixture
def client(settings, monkeypatch, checkin_template) -> Iterator[TestClient]:
    monkeypatch.setattr(api, "get_settings", lambda: settings)
    with TestClient(api.app) as c:
        yield c


def test_checkin_http_flow(client):
    """Soạn (cán bộ trực), xem trước, duyệt (chỉ người chỉ huy), theo dõi, đóng, tổng kết, qua HTTP."""
    center = api.app.state.center
    assert client.post("/api/checkins", json=BODY).status_code == 401
    r = client.post("/api/checkins", headers=TRUC, json=BODY)
    assert r.status_code == 409, r.text  # sổ hộ trống
    assert r.json()["code"] == "CHECKIN:SO_HO_TRONG"
    center.households.load(homes(3))
    r = client.post("/api/checkins", headers=TRUC, json=BODY)
    assert r.status_code == 201, r.text
    rid = r.json()["round_id"]
    assert r.json()["state"] == "nhap"
    [hamlet] = client.get("/api/checkins/areas", headers=TRUC).json()  # không bị hiểu là một mã đợt
    assert (hamlet["commune_code"], hamlet["thon"], hamlet["households"]) == ("22276", "Thôn 1", 3)
    p = client.get(f"/api/checkins/{rid}/preview", headers=TRUC)
    assert p.status_code == 200
    assert len(p.json()["recipients"]) == 3
    assert client.get("/api/checkins/DDZZZZZZ/preview", headers=TRUC).status_code == 404
    denied = client.post(f"/api/checkins/{rid}:approve", headers=TRUC)
    assert denied.status_code == 403
    assert center.checkin.outbox(rid) == []
    ok = client.post(f"/api/checkins/{rid}:approve", headers=CHI)
    assert ok.status_code == 200, ok.text
    assert ok.json()["round"]["state"] == "da_duyet"
    assert ok.json()["queued"] == 3
    d = client.get(f"/api/checkins/{rid}", headers=TRUC).json()
    assert d["round"]["state"] == "dang_cho"  # bộ nối giả lập giao ngay sau khi duyệt
    assert d["counts"]["da_gui"] == 3
    assert d["counts"]["chua_tra_loi"] == 3
    rows = client.get("/api/checkins", headers=TRUC).json()
    assert [row["round"]["round_id"] for row in rows] == [rid]
    assert client.get(f"/api/checkins/{rid}/summary", headers=TRUC).status_code == 409
    assert client.post(f"/api/checkins/{rid}:close", headers=TRUC).status_code == 403
    closed = client.post(f"/api/checkins/{rid}:close", headers=CHI)
    assert closed.status_code == 200
    assert closed.json()["close_reason"] == "chi_huy_dong"
    s = client.get(f"/api/checkins/{rid}/summary", headers=TRUC)
    assert s.status_code == 200
    assert sorted(s.json()["no_reply"]) == ["H-0000", "H-0001", "H-0002"]


def test_checkin_http_errors(client):
    center = api.app.state.center
    center.households.load(homes(2))
    bad_kind = client.post("/api/checkins", headers=TRUC, json={**BODY, "event_kind": "dong_dat"})
    assert bad_kind.status_code == 400
    assert "loại sự kiện" in bad_kind.json()["message_vi"]
    open_ring = {"kind": "polygon", "polygon": [[109.22, 12.86], [109.30, 12.86], [109.30, 12.92]]}
    assert client.post("/api/checkins", headers=TRUC, json={**BODY, "area": open_ring}).status_code == 400
    rid = client.post("/api/checkins", headers=TRUC, json=BODY).json()["round_id"]
    assert (
        client.post(f"/api/checkins/{rid}:cancel", headers=TRUC, json={"reason": "đổi vùng"}).status_code
        == 403
    )
    cancelled = client.post(f"/api/checkins/{rid}:cancel", headers=CHI, json={"reason": "đổi vùng"})
    assert cancelled.status_code == 200
    assert cancelled.json()["state"] == "da_huy"
    assert client.post(f"/api/checkins/{rid}:approve", headers=CHI).status_code == 409
    sim = client.post(f"/api/checkins/{rid}/simulator", headers=TRUC, json={"seed": 1})
    assert sim.status_code == 409
