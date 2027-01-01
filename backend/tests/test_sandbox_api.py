"""Các điểm đọc của sa bàn (F40 T019; contracts/sandbox-api.md)."""

from __future__ import annotations

from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from cuunan.api import main as api
from tests.sandbox_helpers import at, write_package
from tests.test_api import CHI_HUY, TRUC
from tests.test_household_review import hh

READS = ("meta", "households", "curves", "stage?delta_cm=0", "watch")


@pytest.fixture
def client(settings, tmp_path, monkeypatch) -> Iterator[TestClient]:
    settings.sandbox_dir = tmp_path / "sa-ban"
    monkeypatch.setattr(api, "get_settings", lambda: settings)
    with TestClient(api.app) as c:
        yield c


@pytest.fixture
def ready(client, tmp_path) -> TestClient:
    write_package(tmp_path / "sa-ban")
    api.app.state.center.households.load(
        [
            hh("CAO", at=at(400), contact_ref="ref-0ff3fca07aca0785"),
            hh("THAP", at=at(20), single_storey=True, vulnerable=["nam_liet"]),
            hh("GIUA", at=at(300)),
            hh("XA", at=(13.3, 109.5)),
        ]
    )
    return client


def test_missing_data_503(client):
    """Chưa dựng dữ liệu: 503 có mã và câu hướng dẫn; bàn trực không bị ảnh hưởng."""
    for path in READS:
        r = client.get(f"/api/sandbox/{path}", headers=TRUC)
        assert r.status_code == 503, path
        assert r.json()["code"] == "sandbox_data_missing"
        assert "data/tools/sandbox" in r.json()["message_vi"]
    assert client.get("/api/households/review", headers=TRUC).status_code == 200
    assert client.get("/api/households/coverage", headers=TRUC).status_code == 200


def test_data_built_later_is_picked_up(client, tmp_path):
    assert client.get("/api/sandbox/meta", headers=TRUC).status_code == 503
    write_package(tmp_path / "sa-ban")
    assert client.get("/api/sandbox/meta", headers=TRUC).status_code == 200


def test_sandbox_endpoints(ready):
    meta = ready.get("/api/sandbox/meta", headers=TRUC).json()
    assert meta["delta_range_cm"] == [-100, 300]
    assert (meta["step_cm"], meta["roof_risk_depth_cm"], meta["fit_threshold"]) == (10, 150, 0.5)
    assert meta["dataset"]["attribution"]
    base = meta["baseline"]
    assert base["source"] == "lop_ngap"
    assert base["flood_layer_version"] == api.app.state.center.flood.version
    assert base["stage_abs_cm"] % 10 == 0

    homes = ready.get("/api/sandbox/households", headers=TRUC).json()["features"]
    assert [f["properties"]["household_id"] for f in homes] == ["THAP", "GIUA", "CAO", "XA"]
    assert set(homes[0]["properties"]) == {
        "household_id",
        "thon",
        "hand_cm",
        "method",
        "state",
        "vulnerable_any",
        "cannot_self_move",
        "single_storey",
        "location_resolution",
    }
    assert "ref-0ff3fca07aca0785" not in ready.get("/api/sandbox/households", headers=TRUC).text

    curves = ready.get("/api/sandbox/curves", headers=TRUC).json()
    assert curves["stage_abs_cm"][:3] == [0, 10, 20]
    assert curves["stage_abs_cm"][-1] == base["stage_abs_cm"] + 300 + 150
    assert len(curves["area_km2"]) == len(curves["roofs_est"]) == len(curves["stage_abs_cm"])

    for delta in (-100, 0, 50, 300):
        stage = ready.get(f"/api/sandbox/stage?delta_cm={delta}", headers=TRUC).json()
        level = stage["stage_abs_cm"]
        assert level == max(0, base["stage_abs_cm"] + delta)
        assert stage["area_km2"]["mid"] == curves["area_km2"][level // 10]
        assert stage["households"]["mid"] == sum(
            1 for f in homes if f["properties"]["hand_cm"] is not None and f["properties"]["hand_cm"] <= level
        )
        assert stage["outside_model"] == 1


@pytest.mark.parametrize("delta", ["5", "-110", "310", "abc", ""])
def test_stage_rejects_bad_delta(ready, delta):
    assert ready.get(f"/api/sandbox/stage?delta_cm={delta}", headers=TRUC).status_code == 422
    body = {"delta_cm": int(delta) if delta.lstrip("-").isdigit() else delta}
    assert ready.post("/api/sandbox/watch:preview", json=body, headers=CHI_HUY).status_code == 422


def test_baseline_follows_the_flood_layer_version(ready):
    center = api.app.state.center
    before = ready.get("/api/sandbox/meta", headers=TRUC).json()["baseline"]
    center.flood = type(center.flood)([], "trong")
    after = ready.get("/api/sandbox/meta", headers=TRUC).json()["baseline"]
    assert before["source"] == "lop_ngap"
    assert (after["source"], after["stage_abs_cm"]) == ("chua_hieu_chinh", 0)
