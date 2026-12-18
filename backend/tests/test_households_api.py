"""F38 qua HTTP: không lộ danh tính (AC-F38-08), hàng rà soát tách khỏi hàng sự vụ (AC-F38-02)."""

from __future__ import annotations

from collections.abc import Iterator
from datetime import timedelta

import pytest
from fastapi.testclient import TestClient

from cuunan.api import main as api
from cuunan.domain.enums import Channel
from cuunan.domain.households import HouseholdState, StatusSource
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
}
MAP_KEYS = {"household_id", "thon", "members", "state", "cannot_self_move", "location_resolution"}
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
