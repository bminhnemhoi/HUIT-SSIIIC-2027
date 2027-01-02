"""F23 T035, T036: bộ định tuyến trên mạng đường nhỏ dùng cho phép so sánh. Mạng đường là dữ liệu tổng hợp."""

from __future__ import annotations

import pytest

from cuunan.geo.closures import crosses
from cuunan.geo.coords import haversine_m
from cuunan.geo.routing import RouteNotFoundError
from cuunan.replay.road_graph import RoadGraphRouter
from tests.test_flood_routing import _layer

# a---b---c   đường thẳng phía nam; a-d-e-c là đường vòng phía bắc
NODES = {
    "a": (13.00, 109.10),
    "b": (13.00, 109.12),
    "c": (13.00, 109.14),
    "d": (13.04, 109.10),
    "e": (13.04, 109.14),
}
EDGES = [("a", "b"), ("b", "c"), ("a", "d"), ("d", "e"), ("e", "c")]
CUT_AB = [(109.108, 12.995), (109.112, 12.995), (109.112, 13.005), (109.108, 13.005), (109.108, 12.995)]
CUT_BC = [(109.128, 12.995), (109.132, 12.995), (109.132, 13.005), (109.128, 13.005), (109.128, 12.995)]


def _router(**kw) -> RoadGraphRouter:
    return RoadGraphRouter(NODES, EDGES, version="thu", **kw)


def test_shortest_road_is_used_when_nothing_is_flooded():
    r = _router().route(NODES["a"], NODES["b"], exclude=())
    assert r.meters == pytest.approx(haversine_m(*NODES["a"], *NODES["b"]), rel=0.01)
    assert r.seconds == pytest.approx(r.meters / (20 / 3.6))
    assert (r.coords[0], r.coords[-1]) == (NODES["a"], NODES["b"])
    assert r.source == "mang-duong-tong-hop:thu"


def test_flooded_piece_forces_the_way_round():
    r = _router().route(NODES["a"], NODES["b"], exclude=[CUT_AB])
    sides = [("a", "d"), ("d", "e"), ("e", "c"), ("c", "b")]
    around = sum(haversine_m(*NODES[x], *NODES[y]) for x, y in sides)
    assert r.meters == pytest.approx(around, rel=0.01)
    assert not crosses(_layer(CUT_AB), r.coords)


def test_no_dry_road_is_an_error_not_a_guess():
    with pytest.raises(RouteNotFoundError):
        _router().route(NODES["a"], NODES["b"], exclude=[CUT_AB, CUT_BC])


def test_house_too_far_from_any_road_has_no_route():
    house = (13.012, 109.12)  # khoảng 1,3 km phía bắc đoạn a-b-c
    with pytest.raises(RouteNotFoundError):
        _router().route(NODES["a"], house, exclude=())
    assert _router(snap_m=2000).route(NODES["a"], house, exclude=()).coords[-1] == house


def test_the_last_stretch_to_the_house_never_crosses_the_flood():
    house = (13.006, 109.12)
    strip = [(109.11, 13.002), (109.13, 13.002), (109.13, 13.004), (109.11, 13.004), (109.11, 13.002)]
    assert _router().route(NODES["a"], house, exclude=())
    with pytest.raises(RouteNotFoundError):
        _router().route(NODES["a"], house, exclude=[strip])
