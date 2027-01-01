"""Dữ liệu đường thật (F23, F14 T028): tệp mạng đường, bảng thời gian S1, và một lần đề xuất trọn kịch bản S1.

Đường là dữ liệu OpenStreetMap; đội, tin và vùng ngập của S1, S3 là dữ liệu tổng hợp.
"""

from __future__ import annotations

import itertools
import json
import statistics
from datetime import UTC, datetime
from pathlib import Path

import pytest
from shapely.geometry import shape

from cuunan.config import LlmProvider, OperatingMode, get_settings
from cuunan.dispatch import plan_dispatch
from cuunan.dispatch.flood import prefetch_routes
from cuunan.dispatch.matrix import load_road_table
from cuunan.domain.enums import TeamMode
from cuunan.geo.closures import containing, crosses, layer_from_flood_geojson
from cuunan.geo.coords import haversine_m
from cuunan.geo.road_router import CLASSES, LocalRoadRouter
from cuunan.geo.routing import OutsideRoadDataError, RouteNotFoundError
from cuunan.replay import ReplayRunner, load_scenario
from cuunan.replay.scenario import settings_for
from cuunan.service import CommandCenter
from tests.test_dispatch import _inc
from tests.test_flood_routing import _road

DATA = Path(__file__).resolve().parents[2] / "data"
ROADS = DATA / "reference" / "road_graph"
TABLE = DATA / "reference" / "travel_time" / "travel_times.json"
S1, S3 = "S1-dong-dak-lak-2025-11", "S3-lu-mien-trung-2025-10"
# Nơi duy nhất trong nhãn không có đường nào trong vòng 5 km (vùng núi, 6,2 km): thiếu dữ liệu, cặp đó về ước lượng.
NO_ROAD = {S1: set(), S3: {(16.004362, 107.597858)}}


@pytest.fixture(scope="module")
def router() -> LocalRoadRouter:
    return LocalRoadRouter(ROADS, timeout_s=60.0)


def _places(scenario_id: str):
    """``(mọi căn cứ, căn cứ đội đường bộ, tọa độ trong nhãn, lớp ngập)`` của một kịch bản."""
    scenario = load_scenario(DATA, scenario_id)
    settings = settings_for(get_settings(), scenario)
    teams = json.loads(settings.reference_file("teams.json").read_text(encoding="utf-8"))["teams"]
    flood = json.loads(settings.reference_file("flood_zones.geojson").read_text(encoding="utf-8"))
    bases = {(t["base_lat"], t["base_lon"]): t["mode"] for t in teams}
    places = sorted({(r["lat"], r["lon"]) for r in scenario.labels.values() if r.get("lat") is not None})
    layer = layer_from_flood_geojson(flood, scenario_id, created_at=datetime(2026, 12, 31, tzinfo=UTC))
    return list(bases), [b for b, mode in bases.items() if mode == "duong_bo"], places, layer


def test_road_files_say_where_they_come_from(router):
    assert router.regions
    readme = (ROADS / "README.md").read_text(encoding="utf-8")
    assert "© OpenStreetMap contributors" in readme
    assert "Open Database License" in readme
    for path, meta in router.regions.items():
        assert meta["license"] == "ODbL-1.0"
        assert meta["attribution"] == "© OpenStreetMap contributors"
        assert meta["version"] == f"{path.stem}-osm-{meta['osm_date']}"
        assert meta["version"] in readme
        assert meta["classes"] == list(CLASSES)
    assert sum(p.stat().st_size for p in router.regions) < 5_000_000


@pytest.mark.parametrize("scenario_id", [S1, S3])
def test_every_road_base_reaches_every_labelled_place(router, scenario_id):
    _, bases, places, _ = _places(scenario_id)
    assert len(bases) >= 2
    assert len(places) >= 40
    ratios = []
    for a, b in itertools.product(bases, places):
        if b in NO_ROAD[scenario_id]:
            with pytest.raises(OutsideRoadDataError):
                router.route(a, b, exclude=())
            continue
        r = router.route(a, b, exclude=())
        assert (r.coords[0], r.coords[-1]) == (a, b)
        assert r.seconds > 0
        ratios.append(r.meters / haversine_m(*a, *b))
    # Đường thật luôn dài hơn đường chim bay, nhưng không dài gấp mấy lần: tệp hỏng hay đọc sai thì con số này vọt lên.
    assert min(ratios) >= 0.99
    assert 1.1 < statistics.median(ratios) < 2.0


def test_the_province_file_covers_every_commune(router):
    """Điểm ngoài vùng có dữ liệu đường không bao giờ được giao cho xe, nên hộp phải phủ trọn địa bàn, không chỉ S1."""
    [meta] = [m for p, m in router.regions.items() if p.stem == "dak-lak"]
    south, west, north, east = meta["bbox"]
    communes = json.loads((DATA / "reference" / "communes.geojson").read_text(encoding="utf-8"))["features"]
    assert len(communes) == 102
    for f in communes:
        w, s, e, n = shape(f["geometry"]).bounds
        assert south < s < n < north, f["properties"]
        assert west < w < e < east, f["properties"]


def test_the_way_round_avoids_every_flood_zone(router):
    """Cặp nào của S1 có tuyến ngắn nhất cắt vùng ngập thì hoặc có đường vòng khô, hoặc báo không tới được."""
    _, bases, places, layer = _places(S1)
    exclude = [p.rings[0] for p in layer.polygons]
    found = {"vong": 0, "khong_toi": 0}
    for a, b in itertools.product(bases, places):
        if containing(layer, *a) or containing(layer, *b):
            continue
        free = router.route(a, b, exclude=())
        try:
            r = router.route(a, b, exclude=exclude)
        except RouteNotFoundError:
            assert crosses(layer, free.coords)
            found["khong_toi"] += 1
            continue
        assert not crosses(layer, r.coords)
        assert r.seconds >= free.seconds - 1e-6  # tránh nước không bao giờ nhanh hơn
        found["vong"] += crosses(layer, free.coords)
    assert found["vong"] > 0


def test_the_travel_table_covers_s1_and_matches_the_road_files(router):
    table = load_road_table(TABLE)
    assert table is not None
    bases, road_bases, places, _ = _places(S1)
    at = {p: table.index_of(p) for p in [*bases, *places]}
    assert None not in at.values()
    assert set(table.seconds) == {TeamMode.DUONG_BO, TeamMode.DI_BO}  # ca nô không đi theo đường bộ
    [version] = [m["version"] for m in router.regions.values() if m["version"].startswith("dak-lak-")]
    assert table.version == f"s1-{version}"
    assert "ODbL" in table.license
    readme = (TABLE.parent / "README.md").read_text(encoding="utf-8")
    assert table.version in readme
    assert "© OpenStreetMap contributors" in readme
    cells = table.seconds[TeamMode.DUONG_BO]
    for a, b in itertools.product(road_bases, places[::7]):
        route = router.route(a, b, exclude=())
        assert cells[at[a]][at[b]] == pytest.approx(route.seconds, abs=1)
        assert table.points[at[b] or 0].off_road_m >= round(route.off_road_m) - 1
    # Có nơi trong nhãn cách đường xe chạy gần nhất hơn 4 km: màn hình phải nói, không để phút trong bảng nói thay
    assert sum(table.points[at[b] or 0].off_road_m > 500 for b in places) >= 10


def test_a_plan_without_the_router_uses_the_table_and_says_so():
    table = load_road_table(TABLE)
    assert table is not None
    _, [base, *_], [place, *_], _ = _places(S1)
    inc = _inc("P1", *place)
    plan = plan_dispatch([inc], [_road("xe-1", *base)], datetime(2026, 12, 31, tzinfo=UTC), road=table)
    [a] = plan.assignments
    want = table.seconds[TeamMode.DUONG_BO][table.index_of(base) or 0][table.index_of(place) or 0]
    assert a.eta_minutes == pytest.approx(want / 60, abs=0.1)
    assert plan.travel_time_source == f"bang-theo-duong:{table.version}"
    assert "chua tranh vung ngap" in plan.closures_snapshot


def test_the_flood_route_wins_over_the_table(router):
    """Có cả hai nguồn: phương án dùng đường vòng tránh ngập và ghi đúng nguồn đó, không dùng thời gian của bảng."""
    table = load_road_table(TABLE)
    assert table is not None
    _, bases, places, layer = _places(S1)
    exclude = [p.rings[0] for p in layer.polygons]
    [base, place] = next(
        (a, b)
        for a, b in itertools.product(bases, places)
        if containing(layer, *b) is None and crosses(layer, router.route(a, b, exclude=()).coords)
    )
    team, inc = _road("xe-1", *base), _inc("P1", *place)
    flood = prefetch_routes(router, layer, [team], [inc])
    now = datetime(2026, 12, 31, tzinfo=UTC)
    [a] = plan_dispatch([inc], [team], now, road=table, flood=flood).assignments
    by_table = table.seconds[TeamMode.DUONG_BO][table.index_of(base) or 0][table.index_of(place) or 0]
    detour = router.route(base, place, exclude=exclude).seconds
    assert detour > by_table + 60
    assert a.eta_minutes == pytest.approx(detour / 60, abs=0.1)
    assert a.off_road_m == round(router.route(base, place, exclude=exclude).off_road_m)
    source = plan_dispatch([inc], [team], now, road=table, flood=flood).travel_time_source
    assert source.startswith("tranh-ngap:local:dak-lak-osm-")
    assert "bang-theo-duong" not in source


def test_the_road_file_is_read_on_the_first_question_only():
    """Mở máy chủ và xem ``/health`` không phải chờ nạp mạng đường; không hỏi tuyến thì không tốn bộ nhớ."""
    fresh = LocalRoadRouter(ROADS)
    assert fresh.missing() is None
    assert "dak-lak" in fresh.name
    assert not fresh._loaded
    _, [base, *_], [place, *_], _ = _places(S1)
    fresh.route(base, place, exclude=())
    assert [p.stem for p in fresh._loaded] == ["dak-lak"]  # chỉ nạp vùng được hỏi


def test_another_province_does_not_borrow_the_dak_lak_table():
    """S3 ở Huế, Đà Nẵng, Quảng Nam: bảng Đắk Lắk không phủ điểm nào ở đó nên không được đứng tên nguồn thời gian."""
    base = get_settings().model_copy(update={"mode": OperatingMode.OFFLINE, "llm_provider": LlmProvider.NONE})
    for scenario_id, has_table in ((S1, True), (S3, False)):
        settings = settings_for(base, load_scenario(DATA, scenario_id))
        center = CommandCenter(settings, use_configured_client=False)
        assert (center._road_table() is not None) is has_table


def _replayed_s1(tmp: Path, router: str) -> CommandCenter:
    settings = get_settings().model_copy(
        update={
            "mode": OperatingMode.OFFLINE,
            "llm_provider": LlmProvider.NONE,
            "persist_ledger": False,
            "llm_cache_path": tmp / "llm.json",
            "state_dir": tmp / "state",
            "router": router,
        }
    )
    center = CommandCenter(settings, use_configured_client=False)
    status = ReplayRunner(center).run_sync(load_scenario(settings.data_dir, S1))
    assert not status.errors
    return center


@pytest.fixture(scope="module")
def s1_center(tmp_path_factory) -> CommandCenter:
    return _replayed_s1(tmp_path_factory.mktemp("s1"), "local")


def test_s1_without_the_router_takes_every_road_time_from_the_table(tmp_path, operator):
    """Cấu hình Chung kết hiện tại. Tin chỉ nêu tên xã được đặt ở tâm xã, nên bảng phải có cả tâm xã, không chỉ tọa độ nhãn."""
    plan = _replayed_s1(tmp_path, "none").propose_dispatch(operator)
    assert plan["travel_time_source"].startswith("bang-theo-duong:s1-dak-lak-osm-")
    assert plan["travel_time_source"].endswith(
        "+uoc-luong(ca_no)"
    )  # chỉ ca nô phải ước lượng, không điểm nào thiếu
    assert "chua tranh vung ngap" in plan["closures_snapshot"]
    by_road = [a["route_source"] for a in plan["assignments"] if a["mode"] == "duong_bo"]
    assert by_road
    assert set(by_road) == {"bang_luu_san"}


def test_s1_orders_follow_real_roads_and_move_when_a_road_closes(s1_center, operator):
    plan = s1_center.propose_dispatch(operator)
    assert plan["travel_time_source"].startswith("tranh-ngap:local:dak-lak-osm-")
    assert "uoc-luong" not in plan["travel_time_source"]
    assert plan["fallback_pairs"] == 0
    by_road = {a["route_ref"]: a for a in plan["assignments"] if a["mode"] == "duong_bo"}
    assert by_road
    assert {a["route_source"] for a in by_road.values()} == {"tranh_ngap"}
    lines = {
        f["properties"]["route_ref"]: [(lat, lon) for lon, lat in f["geometry"]["coordinates"]]
        for f in s1_center.plan_routes(plan["plan_id"], operator)["features"]
    }
    for ref in by_road:
        assert len(lines[ref]) > 10  # đường thật uốn theo bản đồ, không phải đoạn thẳng
        assert not crosses(s1_center.closures, lines[ref])
    boats = [a for a in plan["assignments"] if a["mode"] == "ca_no"]
    assert boats
    assert {a["route_source"] for a in boats} == {"mat_nuoc"}

    # Người trực vẽ một vùng chặn ngang giữa tuyến dài nhất: lần đề xuất sau không còn tuyến nào đi qua đó
    longest = max((lines[ref] for ref in by_road), key=len)
    lat, lon = longest[len(longest) // 2]
    d = 0.003
    ring = [
        [lon - d, lat - d],
        [lon + d, lat - d],
        [lon + d, lat + d],
        [lon - d, lat + d],
        [lon - d, lat - d],
    ]
    s1_center.add_closure(ring, "kiểm thử: cầu tràn", operator)
    assert crosses(s1_center.closures, longest)
    again = s1_center.propose_dispatch(operator)
    assert again["closures_snapshot"] != plan["closures_snapshot"]
    for f in s1_center.plan_routes(again["plan_id"], operator)["features"]:
        if f["properties"]["mode"] == "duong_bo":
            line = [(lat, lon) for lon, lat in f["geometry"]["coordinates"]]
            assert not crosses(s1_center.closures, line)
