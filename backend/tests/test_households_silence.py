"""F38 US6: tầng vùng im lặng (AC-F38-06; research.md R-05). Ô đông nhà trong vùng ngập mà không có tin có vị trí trong khung
giờ được tô "vùng im lặng"; tính tầng vùng không tạo sự vụ, tin hay bản ghi nào. Vùng ngập của đồ gá: vĩ 12.86–12.92,
kinh 109.22–109.30."""

from __future__ import annotations

import json
from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from cuunan.api import main as api
from cuunan.domain.enums import Channel
from cuunan.domain.models import ReportedLocation
from cuunan.geo.grid import cell_center, cell_id, cell_of
from tests.test_api import TRUC

A = cell_of(12.8800, 109.2500)
B = cell_of(12.9000, 109.2800)
FEW = cell_of(12.8700, 109.2300)
DRY = cell_of(12.9500, 109.2500)  # ngoài vùng ngập
TEXT = "Nước lên nhanh, nhà có ba người, cần thuyền"


def _pin(cell) -> ReportedLocation:
    lat, lon = cell_center(cell)
    return ReportedLocation(lat=lat, lon=lon, accuracy_m=10, source="pin")


def _load(center) -> None:
    center.silence.load_cells(
        {cell_id(A): 35, cell_id(B): 35, cell_id(FEW): 12, cell_id(DRY): 50}, source="tong_hop"
    )


def test_silent_cell_flagged_no_action(center, clock):
    _load(center)
    center.ingest(TEXT, Channel.WEB, reported_location=_pin(A))  # T0: quá khung 6 giờ lúc tính
    clock.advance(hours=6, minutes=30)
    center.ingest(TEXT, Channel.WEB, reported_location=_pin(B))  # trong khung
    clock.advance(minutes=30)
    before = (len(center.ledger), len(center.store.incidents), len(center.store.outbox))
    rows = {c.cell_id: c for c in center.silence.cells()}
    assert (len(center.ledger), len(center.store.incidents), len(center.store.outbox)) == before
    a = rows[cell_id(A)]
    assert a.is_silent
    assert (a.buildings_in_flood, a.located_messages, a.window_hours) == (35, 0, 6)
    assert a.computed_at == clock()
    assert a.buildings_source == "tong_hop"
    b = rows[cell_id(B)]
    assert not b.is_silent
    assert b.located_messages == 1
    assert not rows[cell_id(FEW)].is_silent  # dưới ngưỡng 30 nhà
    assert cell_id(DRY) not in rows  # ô ngoài vùng ngập không thuộc tầng vùng


def test_a_message_placed_at_the_commune_centre_does_not_end_the_silence(center):
    """Tin "nhà số 12 xã Hòa Thịnh" đặt tạm ở tâm xã: không cho biết gì về ô chứa tâm xã, nên ô đó vẫn im lặng."""
    iid = center.ingest("Nhà số 12 xã Hòa Thịnh, nước lên nhanh, cần thuyền", Channel.WEB).incident_id
    loc = center.incident(iid).location
    centre = cell_id(cell_of(loc.lat, loc.lon))
    center.silence.load_cells({centre: 35}, source="tong_hop")
    (row,) = center.silence.cells()
    assert (row.is_silent, row.located_messages) == (True, 0)


def test_silence_cells_api(client):
    center = api.app.state.center
    _load(center)
    r = client.get("/api/silence-cells", headers=TRUC)
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["type"] == "FeatureCollection"
    assert body["buildings_source"] == "tong_hop"
    (feat,) = [f for f in body["features"] if f["properties"]["cell_id"] == cell_id(A)]
    assert feat["geometry"]["type"] == "Polygon"
    assert len(feat["geometry"]["coordinates"][0]) == 5
    assert feat["properties"]["is_silent"] is True
    assert feat["properties"]["buildings_in_flood"] == 35
    doi = {"X-Actor-Id": "doi-c", "X-Actor-Role": "doi_truong"}
    assert client.get("/api/silence-cells", headers=doi).status_code == 403


def test_s1_building_layer_matches_grid():
    """Lớp số nhà tổng hợp của S1 (T001) dùng đúng lưới của ``geo/grid.py`` và nạp được khi mở kịch bản."""
    from cuunan.service.silence import load_cells_file

    path = api.get_settings().data_dir / "scenarios" / "S1-dong-dak-lak-2025-11" / "building_cells.json"
    cells, source = load_cells_file(path)
    assert source == "tong_hop"
    assert len(cells) > 100
    assert all(n >= 1 for n in cells.values())
    households = json.loads((path.parent / "households.json").read_text(encoding="utf-8"))["households"]
    for h in households:
        if h.get("lat") is not None:
            assert cells.get(cell_id(cell_of(h["lat"], h["lon"])), 0) >= 1, h["household_id"]


@pytest.fixture
def client(settings, monkeypatch) -> Iterator[TestClient]:
    monkeypatch.setattr(api, "get_settings", lambda: settings)
    with TestClient(api.app) as c:
        yield c
