"""``GET /api/hazards``: hợp đồng, khung sai, OFFLINE."""

import pytest
from fastapi.testclient import TestClient

from cuunan.api import main as api
from cuunan.config import REPO_ROOT


@pytest.fixture
def client(settings, monkeypatch):
    monkeypatch.setattr(api, "get_settings", lambda: settings)
    with TestClient(api.app) as c:
        yield c


def test_offline_api_answers_without_network(client):
    """Không có bản lưu nào: bốn lớp đều nói rõ là chưa biết. Bộ chặn mạng của conftest bắt mọi lời gọi ra ngoài."""
    r = client.get("/api/hazards", params={"bbox": "109.2,12.85,109.42,13.12"})
    assert r.status_code == 200
    layers = r.json()["layers"]
    assert [x["kind"] for x in layers] == ["flood", "rain", "storm", "river"]
    for x in layers:
        assert set(x) == {
            "kind",
            "status",
            "source",
            "licence",
            "observed_at",
            "fetched_at",
            "note_vi",
            "coverage",
            "data",
        }
        assert (x["status"], x["data"], x["coverage"]) == ("unavailable", None, None)


@pytest.mark.parametrize("bbox", ["109.2,12.85,109.42,13.12", "102,8,110,23.5"])
def test_offline_api_serves_the_repo_snapshot(settings, monkeypatch, bbox):
    monkeypatch.setattr(
        api, "get_settings", lambda: settings.model_copy(update={"data_dir": REPO_ROOT / "data"})
    )
    with TestClient(api.app) as c:
        layers = c.get("/api/hazards", params={"bbox": bbox}).json()["layers"]
    assert {x["kind"]: x["status"] for x in layers} == dict.fromkeys(
        ("flood", "rain", "storm", "river"), "cached"
    )
    flood = layers[0]
    assert flood["coverage"]["features"]
    assert flood["observed_at"] < flood["fetched_at"]


@pytest.mark.parametrize(
    "params", [{}, {"bbox": "1,2,3"}, {"bbox": "109.4,12,109.2,13"}, {"bbox": "0,0,1,1"}]
)
def test_bad_bbox_is_422(client, params):
    assert client.get("/api/hazards", params=params).status_code == 422


def test_reading_hazards_changes_nothing_in_the_ledger(client):
    before = len(client.app.state.center.ledger)
    client.get("/api/hazards", params={"bbox": "109.2,12.85,109.42,13.12"})
    assert len(client.app.state.center.ledger) == before
