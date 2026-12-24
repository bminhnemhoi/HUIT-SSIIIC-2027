"""F08 US8: tin chỉ nêu xã thì chỉ ra nơi có nhà nên tìm trước, và nói rõ khi không giúp được."""

from __future__ import annotations

import csv
import math

import pytest
from fastapi.testclient import TestClient

import cuunan.api.main as api
from cuunan.config import Settings
from cuunan.domain.enums import Channel
from cuunan.geo.admin import AdminResolver
from cuunan.geo.grid import cell_center, cell_of
from cuunan.geo.locate import locate
from cuunan.geo.search_area import (
    Clue,
    HouseMap,
    area_km2,
    cell_weights,
    clue_of,
    search_area,
    split_by_share,
)
from tests.test_api import CHI_HUY, DOI

THINH = "22276"  # Xã Hòa Thịnh
HOUSES = Settings(_env_file=None).reference_file("nha-theo-o.csv")
OLD = "nhà ngập tới mái, xã Hòa Thịnh huyện Tây Hòa Phú Yên"
NEW = "cứu với, xã Hòa Thịnh tỉnh Đắk Lắk"
HAMLET = "thôn Mỹ Điền xã Hòa Thịnh huyện Tây Hòa Phú Yên"
SPLIT = "xã Hòa Trị huyện Phú Hòa Phú Yên"  # nay chia cho hai xã mới


@pytest.fixture(scope="module")
def resolver() -> AdminResolver:
    return AdminResolver.for_area(Settings(_env_file=None))


@pytest.fixture(scope="module")
def houses() -> HouseMap:
    found = HouseMap.load(HOUSES)
    assert found is not None
    return found


# --- Công thức


def test_more_houses_and_nearer_come_first():
    here = cell_of(13.0, 109.2)
    near, far = (here[0] + 1, here[1]), (here[0] + 10, here[1])
    w = cell_weights({here: 0, near: 10, far: 10}, *cell_center(here), 1_500)
    assert here not in w  # ô không có nhà
    assert w[near] > w[far]
    assert cell_weights({far: 100}, *cell_center(here), 1_500)[far] > w[far]


def test_first_part_holds_half_of_the_weight():
    cells = {(0, k): v for k, v in enumerate([40.0, 20.0, 15.0, 10.0, 8.0, 7.0])}
    first, then = split_by_share(cells)
    assert first == ((0, 0), (0, 1))  # 60 trên 100: ô đầu mới 40 nên cần thêm một ô
    assert then == ((0, 2), (0, 3), (0, 4))  # 93 trên 100


# --- Tin nêu gì thì tìm từ đâu


@pytest.mark.parametrize(
    ("text", "clue"),
    [
        (NEW, Clue.XA_MOI),
        (OLD, Clue.XA_CU),
        (HAMLET, None),
        ("nước dâng nhanh quá cứu với", None),
        ("ghim 12.8896, 109.2570 xã Hòa Thịnh", None),
    ],
)
def test_clue_follows_what_the_message_names(resolver, text, clue):
    assert clue_of(locate(text, resolver)) is clue


@pytest.mark.parametrize(("text", "most"), [(NEW, 0.12), (OLD, 0.06)])
def test_first_part_is_a_small_piece_of_the_commune(resolver, houses, text, most):
    loc = locate(text, resolver)
    area = search_area(loc, resolver, houses)
    circle = math.pi * (resolver.area.radius_of(THINH) / 1000) ** 2
    assert area_km2(area.first) < most * circle
    assert set(area.first).isdisjoint(area.then)
    assert all(resolver.area.commune_at(p.lat, p.lon).code == THINH for p in area.places)
    assert all(p.houses > 0 for p in area.places)
    assert [p.share for p in area.places] == sorted((p.share for p in area.places), reverse=True)


def test_a_known_hamlet_keeps_its_own_circle(resolver, houses):
    assert search_area(locate(HAMLET, resolver), resolver, houses) is None


def test_split_commune_searches_both_halves(resolver, houses):
    loc = locate(SPLIT, resolver)
    codes = {loc.commune_code, *(code for code, _ in resolver.resolve(SPLIT).also)}
    area = search_area(loc, resolver, houses)
    found = {
        c.code for cell in (*area.first, *area.then) if (c := resolver.area.commune_at(*cell_center(cell)))
    }
    assert len(codes) == 2
    assert codes <= found


def test_small_commune_keeps_the_circle(resolver, houses):
    small = next(c for c, r in resolver.area.commune_radius_m.items() if r < 2_500)
    name = resolver.area.communes.get(small).name
    loc = locate(f"{name}, tỉnh Đắk Lắk", resolver)
    assert loc.commune_code == small
    assert search_area(loc, resolver, houses) is None


# --- Tệp dữ liệu


def test_missing_or_broken_file_means_no_suggestion(tmp_path):
    assert HouseMap.load(tmp_path / "khong-co.csv") is None
    broken = tmp_path / "hong.csv"
    broken.write_text("commune_code,row,cells\n22276,7000,abc\n", encoding="utf-8")
    assert HouseMap.load(broken) is None


def test_file_names_its_source_and_covers_every_commune(resolver):
    lines = HOUSES.read_text(encoding="utf-8").splitlines()
    assert "Microsoft" in lines[0]
    assert "CDLA-Permissive-2.0" in lines[0]
    rows = list(csv.DictReader(lines[1:]))
    assert {r["commune_code"] for r in rows} == set(resolver.area.commune_radius_m)


def test_cells_lie_in_their_commune(resolver, houses):
    commune = resolver.area.communes.get(THINH)
    # Ranh trong repo đã đơn giản hóa 60 m so với ranh dùng để gán ô
    assert all(commune.distance_m(*cell_center(c)) <= 100 for c in houses.of([THINH]))


# --- API


@pytest.fixture
def client(settings, monkeypatch):
    real = settings.model_copy(
        update={"data_dir": Settings(_env_file=None).data_dir}
    )  # cần ranh xã và số nhà thật
    monkeypatch.setattr(api, "get_settings", lambda: real)
    with TestClient(api.app) as c:
        yield c


def _incident(client, text):
    center = client.app.state.center
    msg = center.ingest(text, Channel.WEB)
    return center.store.msg_to_incident[msg.msg_id]


def test_api_returns_places_and_shapes(client):
    incident = _incident(client, "Cứu! 3 người kẹt trên mái, " + NEW)
    body = client.get(f"/api/incidents/{incident}/search-area", headers=CHI_HUY).json()
    assert body["available"] is True
    assert body["clue"] == "xa_moi"
    assert body["places"][0]["name_vi"]
    assert "không phải vị trí đã xác minh" in body["note_vi"]
    assert "3 trong 10 nhà nằm ngoài" in body["note_vi"]  # con số đo được, không hứa hơn
    parts = {f["properties"]["part"]: f["geometry"] for f in body["geojson"]["features"]}
    assert set(parts) == {"tim_truoc", "tim_tiep"}
    for (ring,) in parts["tim_truoc"]["coordinates"]:
        assert ring[0] == ring[-1]
        assert len(ring) == 5
    drawn = sum(
        (r[2][1] - r[0][1]) * (r[1][0] - r[0][0]) * 111.32**2 * math.cos(math.radians(r[0][1]))
        for (r,) in parts["tim_truoc"]["coordinates"]
    )
    assert drawn == pytest.approx(body["first_km2"], abs=0.1)


def test_asking_changes_nothing(client):
    center = client.app.state.center
    incident = _incident(client, "Cứu! 3 người kẹt trên mái, " + NEW)
    before = center.incident(incident).model_dump(), center.ledger.head
    assert client.get(f"/api/incidents/{incident}/search-area", headers=DOI).json()["available"] is True
    assert (center.incident(incident).model_dump(), center.ledger.head) == before


@pytest.mark.parametrize(
    ("text", "why"),
    [
        ("3 người kẹt trên mái, ghim 12.8896, 109.2570", "Đã có tọa độ"),
        ("3 người kẹt trên mái cứu", "Chưa biết xã"),
        ("3 người kẹt trên mái, " + HAMLET, "điểm của thôn"),
    ],
)
def test_api_says_why_there_is_no_area(client, text, why):
    body = client.get(f"/api/incidents/{_incident(client, text)}/search-area", headers=CHI_HUY).json()
    assert body["available"] is False
    assert why in body["why_not_vi"]
    assert body["geojson"] is None


def test_api_unknown_incident_is_404(client):
    assert client.get("/api/incidents/inc-khong-co/search-area", headers=DOI).status_code == 404
