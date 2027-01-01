"""F23 (ADR-0010): bộ định tuyến cục bộ nối vào phương án, ``/health`` và trạng thái định tuyến.

Mạng đường vẽ tay (tổng hợp) quanh căn cứ đội và vùng ngập của ``conftest``; không dùng tệp đường thật.
"""

from __future__ import annotations

from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from cuunan.api import main as api
from cuunan.config import Settings
from cuunan.dispatch.flood import NOT_APPLIED, OUTSIDE_DATA
from cuunan.domain.enums import Channel, TeamMode, TeamStatus
from cuunan.geo.closures import crosses
from cuunan.geo.road_router import LocalRoadRouter
from cuunan.service import CommandCenter
from tests.test_center_flow import MSG_A
from tests.test_flood_routing import _boat, _layer, _p, _road, _solve
from tests.test_road_router import CUT_AB, NODES, write_network

# Từ căn cứ đội dân quân (13.08, 109.29) xuống phía nam, xuyên qua vùng ngập Z-TEST-1 quanh tâm xã Hòa Thịnh
TOWN = {
    "n": (13.08, 109.29),
    "s": (12.94, 109.29),
    "x": (12.94, 109.262),
    "t": (12.8896, 109.257),
    "z": (12.80, 109.257),
}
TOWN_ROADS = [({"highway": "primary"}, "nsxtz")]


@pytest.fixture
def local_center(settings, clock):
    write_network(
        settings.data_dir / "reference" / "road_graph", TOWN_ROADS, TOWN, "thu", (12.7, 109.1, 13.2, 109.4)
    )
    s = settings.model_copy(update={"router": "local"})
    return CommandCenter(s, use_configured_client=False, clock=clock)


@pytest.fixture
def client(settings, monkeypatch) -> Iterator[TestClient]:
    monkeypatch.setattr(api, "get_settings", lambda: settings)
    with TestClient(api.app) as c:
        yield c


def _only_the_truck(center):
    for tid, t in list(center.store.teams.items()):
        if t.mode != TeamMode.DUONG_BO:
            center.store.teams[tid] = t.model_copy(update={"status": TeamStatus.DANG_LAM_NHIEM_VU})


def test_setting_accepts_local(monkeypatch):
    monkeypatch.setenv("CUUNAN_ROUTER", "local")
    assert Settings(_env_file=None).router == "local"


def test_a_proposal_follows_the_road_to_the_edge_of_the_flood(local_center, commander):
    iid = local_center.ingest(MSG_A, Channel.ZALO, phone="0900000123").incident_id
    _only_the_truck(local_center)
    plan = local_center.propose_dispatch(commander)
    [a] = plan["assignments"]
    assert (a["incident_id"], a["route_source"], a["access_point_only"]) == (iid, "tranh_ngap", True)
    assert plan["travel_time_source"] == "tranh-ngap:local:thu-osm-2026-01-01"
    assert plan["closures_snapshot"].startswith("lop-chan@")
    [route] = local_center.plan_routes(plan["plan_id"], commander)["features"]
    line = [(lat, lon) for lon, lat in route["geometry"]["coordinates"]]
    assert len(line) >= 3
    assert not crosses(local_center.closures, line)
    status = local_center.routing_status()
    assert (status["router"], status["reachable"], status["note_vi"]) == ("local", True, None)
    assert status["graph_version"] == "local:thu-osm-2026-01-01"


def test_missing_road_file_estimates_and_says_why(settings, clock, commander):
    s = settings.model_copy(update={"router": "local"})
    center = CommandCenter(s, use_configured_client=False, clock=clock)
    center.ingest(MSG_A, Channel.ZALO, phone="0900000123")
    _only_the_truck(center)
    before = center.routing_status()
    assert before["reachable"] is False
    assert before["note_vi"].startswith("thiếu tệp mạng đường")
    plan = center.propose_dispatch(commander)
    [a] = plan["assignments"]
    assert a["route_source"] == "uoc_luong"
    assert plan["closures_snapshot"] == NOT_APPLIED + "thiếu tệp mạng đường trong road_graph/"
    assert plan["fallback_pairs"] == 1
    assert "khong tranh duoc vung ngap" in plan["travel_time_source"]


@pytest.mark.parametrize("body", [b"", b"PK\x03\x04 cut"], ids=["0-byte", "cut"])
def test_a_damaged_road_file_does_not_stop_the_server(settings, clock, commander, body):
    folder = settings.data_dir / "reference" / "road_graph"
    write_network(folder, TOWN_ROADS, {k: (lat, lon + 2) for k, (lat, lon) in TOWN.items()}, "xa")
    (folder / "thu.npz").write_bytes(body)
    s = settings.model_copy(update={"router": "local"})
    center = CommandCenter(s, use_configured_client=False, clock=clock)
    center.ingest(MSG_A, Channel.ZALO, phone="0900000123")
    _only_the_truck(center)
    status = center.routing_status()
    assert status["reachable"] is True  # vùng của tệp còn lại vẫn có tuyến
    assert status["note_vi"].startswith("tệp mạng đường hỏng: thu.npz")
    plan = center.propose_dispatch(commander)
    assert plan["closures_snapshot"] == NOT_APPLIED + "tệp mạng đường hỏng: thu.npz"
    assert [a["route_source"] for a in plan["assignments"]] == ["uoc_luong"]


def test_a_case_outside_the_road_data_still_gets_a_truck(tmp_path):
    """A Lưới 1 nằm ngoài hộp dữ liệu của S3: trước đây mọi xe bị cấm và P1 mất đội duy nhất."""
    router = LocalRoadRouter(write_network(tmp_path / "g"))
    inc = _p("P1", 13.0, 109.22)
    plan, flood = _solve([inc], [_road("xe-1", *NODES["a"])], _layer(CUT_AB), router=router)
    assert not flood.unreachable
    [a] = plan.assignments
    assert (a.route_source, a.crosses_closure) == ("uoc_luong", True)
    assert flood.snapshot == OUTSIDE_DATA


def test_health_says_which_router_is_in_use(client):
    got = client.get("/health").json()["routing"]
    assert (got["router"], got["reachable"]) == ("none", False)
    assert got["note_vi"].startswith("chưa bật bộ định tuyến")


def test_a_team_outside_the_road_data_is_estimated_and_the_others_are_routed(tmp_path):
    router = LocalRoadRouter(write_network(tmp_path / "g"))
    inside, outside = _road("xe-1", *NODES["a"]), _road("xe-2", 13.0, 109.25)  # khung dữ liệu dừng ở 109.2
    inc = _p("P1", *NODES["c"])
    _, flood = _solve([inc], [inside, outside], _layer(CUT_AB), router=router)
    assert flood.legs[("xe-1", inc.incident_id)].source == "tranh_ngap"
    assert flood.legs[("xe-2", inc.incident_id)].source == "uoc_luong"
    assert flood.label().endswith("+uoc-luong(1 cap)")
    assert not flood.router_down
    _, alone = _solve([inc], [outside], _layer(CUT_AB), router=router)
    assert alone.snapshot == OUTSIDE_DATA


def test_boats_never_ask_the_road_router(tmp_path):
    asked = []

    class Watching(LocalRoadRouter):
        def route(self, origin, dest, *, exclude):
            asked.append(origin)
            return super().route(origin, dest, exclude=exclude)

    router = Watching(write_network(tmp_path / "g"))
    inc = _p("P1", *NODES["c"])
    boat = _boat("ca-no-1", 13.01, 109.11)
    plan, flood = _solve([inc], [boat], _layer(CUT_AB), router=router)
    assert asked == []
    assert not flood.legs
    assert [a.route_source for a in plan.assignments] == ["mat_nuoc"]
