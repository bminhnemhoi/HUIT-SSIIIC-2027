"""F23 (ADR-0010): bộ định tuyến cục bộ trên mạng đường dựng sẵn, và công cụ dựng mạng đường.

Phần đầu chạy trên một mạng nhỏ vẽ tay, đi qua đúng công cụ ``data/tools/build_road_graph.py`` như dữ liệu thật. Phần sau chạy
trên tệp thật ``data/reference/road_graph/`` với lớp ngập minh họa của S1 (dữ liệu tổng hợp).
"""

from __future__ import annotations

import importlib.util
import itertools
import json
from pathlib import Path

import numpy as np
import pytest

from cuunan.domain.enums import TeamMode
from cuunan.geo.closures import crosses
from cuunan.geo.coords import haversine_m
from cuunan.geo.road_router import OFF_ROAD_KMH, SPEED_KMH, UNPAVED_FACTOR, LocalRoadRouter
from cuunan.geo.routing import (
    OutsideRoadDataError,
    RoadDataMissingError,
    RouteNotFoundError,
    RouterTimeoutError,
)
from tests.test_flood_routing import _layer

ROOT = Path(__file__).resolve().parents[2]
BBOX = (12.9, 109.0, 13.1, 109.2)


def _tool():
    path = ROOT / "data" / "tools" / "build_road_graph.py"
    spec = importlib.util.spec_from_file_location("build_road_graph", path)
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


TOOL = _tool()

#   d ------- e        a-b-c là đường ngắn (primary); a-d-e-c đường vòng phía bắc (tertiary)
#   |         |        b-f là ngõ cụt; g-h là đường rời, không nối với phần còn lại
#   a -- b -- c        c-k-a một chiều phía nam (secondary), chỉ đi từ c về a
#    \__ k __/
NODES = {
    "a": (13.00, 109.10),
    "b": (13.00, 109.12),
    "c": (13.00, 109.14),
    "d": (13.04, 109.10),
    "e": (13.04, 109.14),
    "f": (13.02, 109.12),
    "g": (13.03, 109.16),
    "h": (13.03, 109.17),
    "k": (12.98, 109.12),
}
WAYS = [
    ({"highway": "primary"}, "abc"),
    ({"highway": "tertiary"}, "adec"),
    ({"highway": "residential"}, "bf"),
    ({"highway": "residential"}, "gh"),
    ({"highway": "secondary", "oneway": "yes"}, "cka"),
]
CUT_AB = [(109.108, 12.995), (109.112, 12.995), (109.112, 13.005), (109.108, 13.005), (109.108, 12.995)]
CUT_BC = [(x + 0.02, y) for x, y in CUT_AB]


def write_network(folder: Path, ways=WAYS, nodes=NODES, name="thu", bbox=BBOX) -> Path:
    number = {n: k for k, n in enumerate(nodes)}
    lines = []
    for tags, path in ways:
        kept = TOOL.classify(tags)
        if kept is not None:
            lines.append((*kept, [(number[n], *nodes[n]) for n in path]))
    TOOL.REGIONS[name] = bbox
    data, stats = TOOL.build(name, lines)
    folder.mkdir(parents=True, exist_ok=True)
    meta = {"version": f"{name}-osm-2026-01-01", **stats}
    np.savez_compressed(folder / f"{name}.npz", meta=np.array(json.dumps(meta)), **data)
    return folder


@pytest.fixture
def folder(tmp_path):
    return write_network(tmp_path / "road_graph")


def _length(*names, nodes=NODES):
    return sum(haversine_m(*nodes[x], *nodes[y]) for x, y in itertools.pairwise(names))


def test_shortest_time_wins_and_the_line_is_the_road(folder):
    r = LocalRoadRouter(folder).route(NODES["a"], NODES["c"], exclude=())
    assert r.meters == pytest.approx(_length("a", "b", "c"), rel=0.001)
    assert r.seconds == pytest.approx(r.meters / (SPEED_KMH[TeamMode.DUONG_BO]["primary"] / 3.6), rel=0.001)
    assert (r.coords[0], r.coords[-1]) == (NODES["a"], NODES["c"])
    assert r.source == "local:thu-osm-2026-01-01"


def test_flooded_stretch_forces_the_way_round(folder):
    r = LocalRoadRouter(folder).route(NODES["a"], NODES["c"], exclude=[CUT_AB])
    assert r.meters == pytest.approx(_length("a", "d", "e", "c"), rel=0.001)
    assert not crosses(_layer(CUT_AB), r.coords)


def test_a_road_is_closed_by_its_real_shape_not_by_its_ends(tmp_path):
    """Đoạn a-c uốn xuống phía nam rồi quay lại: hai đầu khô, chỉ chỗ uốn nằm trong vùng ngập."""
    nodes = {**NODES, "m": (12.97, 109.115), "n": (12.97, 109.125)}
    ways = [({"highway": "primary"}, "amnc"), ({"highway": "tertiary"}, "adec")]
    router = LocalRoadRouter(write_network(tmp_path / "g", ways, nodes))
    dip = [(109.117, 12.968), (109.123, 12.968), (109.123, 12.972), (109.117, 12.972), (109.117, 12.968)]
    assert not crosses(_layer(dip), [NODES["a"], NODES["c"]])  # đường thẳng giữa hai đầu không chạm vùng
    free, around = (router.route(NODES["a"], NODES["c"], exclude=x) for x in ((), [dip]))
    assert free.meters == pytest.approx(_length("a", "m", "n", "c", nodes=nodes), rel=0.001)
    assert crosses(_layer(dip), free.coords)
    assert around.meters == pytest.approx(_length("a", "d", "e", "c"), rel=0.001)


def test_dry_end_of_a_closed_road_still_leads_to_a_house_on_it(folder):
    """Đoạn a-b ngập ở quãng giữa: nhà nằm trước chỗ ngập vẫn tới được từ a, nhà sau chỗ ngập thì phải đi vòng qua b."""
    router = LocalRoadRouter(folder)
    before, after = (13.0001, 109.105), (13.0001, 109.115)
    near = router.route(NODES["a"], before, exclude=[CUT_AB])
    far = router.route(NODES["a"], after, exclude=[CUT_AB])
    assert near.meters == pytest.approx(haversine_m(*NODES["a"], *before), abs=15)
    assert far.meters == pytest.approx(
        _length("a", "d", "e", "c", "b") + haversine_m(*NODES["b"], *after), abs=15
    )
    assert not crosses(_layer(CUT_AB), near.coords)
    assert not crosses(_layer(CUT_AB), far.coords)


def test_no_dry_road_is_a_typed_error_not_a_guess(folder):
    router = LocalRoadRouter(folder)
    with pytest.raises(RouteNotFoundError):
        router.route(NODES["a"], NODES["b"], exclude=[CUT_AB, CUT_BC])
    with pytest.raises(RouteNotFoundError):  # căn cứ nằm trong vùng ngập
        router.route((13.0, 109.11), NODES["b"], exclude=[CUT_AB])


def test_a_car_obeys_one_way_and_a_walker_does_not(folder):
    """Chặn đường ngắn và đường vòng: chỉ còn c-k-a, một chiều từ c về a."""
    north = [(109.095, 13.02), (109.145, 13.02), (109.145, 13.03), (109.095, 13.03), (109.095, 13.02)]
    closed = [CUT_AB, north]
    car, foot = LocalRoadRouter(folder), LocalRoadRouter(folder, mode=TeamMode.DI_BO)
    back = car.route(NODES["c"], NODES["a"], exclude=closed)
    assert back.meters == pytest.approx(_length("c", "k", "a"), rel=0.001)
    with pytest.raises(RouteNotFoundError):
        car.route(NODES["a"], NODES["c"], exclude=closed)
    assert foot.route(NODES["a"], NODES["c"], exclude=closed).meters == pytest.approx(back.meters, rel=0.001)


def test_speed_follows_the_road_class_surface_and_the_last_stretch_is_walked(tmp_path):
    ways = [
        ({"highway": "primary"}, "abc"),
        ({"highway": "residential", "surface": "dirt"}, "bf"),
        ({"highway": "tertiary"}, "adec"),
    ]
    router = LocalRoadRouter(write_network(tmp_path / "g", ways))
    house = (13.02, 109.121)  # cuối ngõ b-f, cách đường chừng 108 m về phía đông
    r = router.route(NODES["b"], house, exclude=())
    lane = SPEED_KMH[TeamMode.DUONG_BO]["residential"] * UNPAVED_FACTOR
    walk = haversine_m(*NODES["f"], *house)
    want = _length("b", "f") / lane * 3.6 + walk / OFF_ROAD_KMH * 3.6
    assert r.seconds == pytest.approx(want, rel=0.002)
    assert r.meters == pytest.approx(_length("b", "f") + walk, rel=0.002)


def test_a_point_joins_the_nearest_road_it_can_reach_within_the_limit(folder):
    router = LocalRoadRouter(folder)
    beside_the_loose_road = (
        13.0301,
        109.165,
    )  # cạnh g-h, đường rời không xe nào tới được; mạng chính cách 2,7 km
    with pytest.raises(RouteNotFoundError):
        router.route(NODES["a"], beside_the_loose_road, exclude=())
    far = LocalRoadRouter(folder, snap_m=3000).route(NODES["a"], beside_the_loose_road, exclude=())
    assert far.coords[-1] == beside_the_loose_road
    assert far.coords[-2] == pytest.approx((13.0301, 109.14), abs=2e-4)  # chỗ nối nằm trên e-c


def test_a_cut_off_lane_is_skipped_for_the_next_road(folder):
    """Nhà sát ngõ b-f nhưng đầu ngõ ngập: xe không vào được ngõ thì nối từ đường e-c xa hơn, không báo "không có đường"."""
    mouth = [(109.115, 13.003), (109.125, 13.003), (109.125, 13.005), (109.115, 13.005), (109.115, 13.003)]
    house = (13.018, 109.121)
    router = LocalRoadRouter(folder, snap_m=3000)
    assert router.route(NODES["a"], house, exclude=()).coords[-2] == pytest.approx((13.018, 109.12), abs=2e-4)
    assert router.route(NODES["a"], house, exclude=[mouth]).coords[-2] == pytest.approx(
        (13.018, 109.14), abs=2e-4
    )


def test_the_last_stretch_never_crosses_the_flood(folder):
    house = (13.006, 109.133)  # hai đường gần nhất ở hai phía: b-f cách 1,4 km, e-c cách 760 m
    strip = [(109.115, 13.002), (109.145, 13.002), (109.145, 13.004), (109.115, 13.004), (109.115, 13.002)]
    router = LocalRoadRouter(folder)
    assert router.route(NODES["a"], house, exclude=()).coords[-1] == house
    got = router.route(NODES["a"], house, exclude=[strip])
    assert not crosses(_layer(strip), got.coords)  # nối từ ngõ b-f hoặc e-c, không vượt dải ngập


def test_two_junctions_rounded_to_the_same_point_do_not_break_the_route(tmp_path):
    """Nút a và q cách nhau 0,3 m: trong tệp chúng trùng tọa độ, và đoạn dài 0 giữa chúng là đoạn gần điểm đi nhất."""
    nodes = {**NODES, "q": (13.000002, 109.100002)}
    ways = [({"highway": "tertiary"}, "aq"), ({"highway": "primary"}, "qbc")]
    router = LocalRoadRouter(write_network(tmp_path / "g", ways, nodes))
    assert router.route(NODES["a"], NODES["c"], exclude=()).meters == pytest.approx(
        _length("a", "b", "c"), abs=2
    )
    assert router.route(NODES["c"], NODES["a"], exclude=()).meters == pytest.approx(
        _length("a", "b", "c"), abs=2
    )


def test_same_question_same_route_in_any_order(folder):
    asks = [("a", "c"), ("a", "f"), ("e", "b"), ("c", "d")]
    one, two = LocalRoadRouter(folder), LocalRoadRouter(folder)
    first = {q: one.route(NODES[q[0]], NODES[q[1]], exclude=[CUT_BC]) for q in asks}
    again = {q: two.route(NODES[q[0]], NODES[q[1]], exclude=[CUT_BC]) for q in reversed(asks)}
    assert first == again
    assert one.route(NODES["a"], NODES["c"], exclude=()) == two.route(NODES["a"], NODES["c"], exclude=())


def test_missing_data_outside_data_and_timeout_are_different_errors(folder, tmp_path):
    empty = LocalRoadRouter(tmp_path / "khong-co")
    assert empty.missing()
    with pytest.raises(RoadDataMissingError):
        empty.route(NODES["a"], NODES["c"], exclude=())
    broken = tmp_path / "hong"
    broken.mkdir()
    (broken / "x.npz").write_bytes(b"khong phai npz")
    assert LocalRoadRouter(broken).missing()
    router = LocalRoadRouter(folder)
    assert router.missing() is None
    with pytest.raises(OutsideRoadDataError):  # căn cứ ngoài vùng: riêng cặp đó ước lượng
        router.route((21.0, 105.8), NODES["c"], exclude=())
    with pytest.raises(RouteNotFoundError):  # sự vụ ngoài vùng: không bao giờ ra lệnh
        router.route(NODES["a"], (21.0, 105.8), exclude=())


def test_a_slow_search_times_out(folder, monkeypatch):
    monkeypatch.setattr("cuunan.geo.road_router._CHECK_EVERY", 1)
    with pytest.raises(RouterTimeoutError):
        LocalRoadRouter(folder, timeout_s=0.0).route(NODES["a"], NODES["c"], exclude=())


def test_the_tool_merges_plain_bends_and_keeps_bridges_and_junctions():
    cls = TOOL.CLASSES.index("tertiary")
    at = {k: (13.0 + 0.01 * (k % 2), 109.0 + 0.01 * k) for k in range(6)}

    def way(flag, *refs):
        return (cls, flag, [(r, *at[r]) for r in refs])

    edges, _ = TOOL.split([way(0, 0, 1, 2), way(0, 2, 3), way(TOOL.BRIDGE, 3, 4), way(0, 4, 5)])
    merged = sorted((flag, run) for _, flag, run in TOOL.merge(edges))
    assert merged == [(0, [0, 1, 2, 3]), (0, [4, 5]), (TOOL.BRIDGE, [3, 4])]
    # hai đường một chiều đâm vào nhau không phải là một đường
    head_on, _ = TOOL.split([way(TOOL.ONEWAY, 0, 1), way(TOOL.ONEWAY, 2, 1)])
    assert len(TOOL.merge(head_on)) == 2
    along, _ = TOOL.split([way(TOOL.ONEWAY, 1, 2), way(TOOL.ONEWAY, 0, 1)])
    assert [run for _, _, run in TOOL.merge(along)] == [[0, 1, 2]]


@pytest.mark.parametrize(
    ("tags", "want"),
    [
        ({"highway": "primary_link"}, ("primary", 0)),
        ({"highway": "motorway"}, ("motorway", TOOL.ONEWAY)),
        ({"highway": "tertiary", "junction": "roundabout"}, ("tertiary", TOOL.ONEWAY)),
        (
            {"highway": "residential", "bridge": "yes", "surface": "gravel"},
            ("residential", TOOL.BRIDGE | TOOL.UNPAVED),
        ),
        ({"highway": "track"}, ("track", TOOL.UNPAVED)),
        ({"highway": "service", "motor_vehicle": "no"}, ("path", 0)),
        ({"highway": "footway"}, ("path", 0)),
        ({"highway": "service", "access": "no"}, None),
        ({"highway": "construction"}, None),
        ({"highway": "pedestrian", "area": "yes"}, None),
    ],
)
def test_the_tool_reads_osm_tags(tags, want):
    got = TOOL.classify(tags)
    assert (got and (TOOL.CLASSES[got[0]], got[1])) == want
