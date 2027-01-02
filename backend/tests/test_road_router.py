"""F23 (ADR-0010): bộ định tuyến cục bộ trên mạng đường dựng sẵn, và công cụ dựng mạng đường.

Chạy trên một mạng nhỏ vẽ tay, đi qua đúng công cụ ``data/tools/build_road_graph.py`` như dữ liệu thật. Tệp thật được kiểm ở
``test_road_data.py``.
"""

from __future__ import annotations

import importlib.util
import itertools
import json
import time
from pathlib import Path

import numpy as np
import pytest
import shapely

from cuunan.domain.enums import TeamMode
from cuunan.geo.closures import crosses, layer_from_flood_geojson
from cuunan.geo.coords import haversine_m
from cuunan.geo.road_router import OFF_ROAD_KMH, SPEED_KMH, UNPAVED_FACTOR, LocalRoadRouter
from cuunan.geo.routing import (
    OutsideRoadDataError,
    RoadDataMissingError,
    RouteNotFoundError,
    RouterTimeoutError,
)
from tests.conftest import T0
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


def test_a_place_with_no_road_nearby_is_walked_to_up_to_a_limit(folder):
    """Tâm xã giữa rừng: tới con đường gần nhất rồi đi bộ, có tính giờ. Quá 5 km thì coi là thiếu dữ liệu đường."""
    router = LocalRoadRouter(folder)
    forest = (13.0301, 109.165)  # cạnh g-h, đường rời đã bị bỏ lúc dựng tệp; mạng chính cách 2,7 km
    r = router.route(NODES["a"], forest, exclude=())
    assert r.coords[-2] == pytest.approx((13.0301, 109.14), abs=2e-4)  # chỗ nối nằm trên e-c
    by_road = router.route(NODES["a"], r.coords[-2], exclude=())
    assert r.seconds - by_road.seconds == pytest.approx(
        haversine_m(*r.coords[-2], *forest) / OFF_ROAD_KMH * 3.6, rel=0.01
    )
    with pytest.raises(OutsideRoadDataError):
        router.route(NODES["a"], (13.0301, 109.19), exclude=())


# Ngõ b-f như trên; a-p-q là đường ở phía bên kia, cách đầu trong của ngõ chừng 170 m tới 780 m tùy vĩ độ của p, q
MOUTH = [(109.115, 13.003), (109.125, 13.003), (109.125, 13.005), (109.115, 13.005), (109.115, 13.003)]


def _across(folder: Path, lat: float) -> LocalRoadRouter:
    nodes = {**NODES, "p": (lat, 109.10), "q": (lat, 109.13)}
    ways = [
        ({"highway": "primary"}, "abc"),
        ({"highway": "residential"}, "bf"),
        ({"highway": "tertiary"}, "apq"),
    ]
    return LocalRoadRouter(write_network(folder, ways, nodes))


def test_a_village_cut_off_from_its_road_is_not_reached_on_foot_from_the_far_side(tmp_path):
    """Đầu ngõ ngập. Đường bên kia chỉ cách nhà 780 m, nhưng giữa hai bên có thể là sông: báo không tới được."""
    router, house = _across(tmp_path / "g", 13.026), (13.019, 109.1202)
    assert router.route(NODES["a"], house, exclude=()).meters == pytest.approx(
        _length("a", "b") + haversine_m(*NODES["b"], *house), rel=0.01
    )
    with pytest.raises(RouteNotFoundError):
        router.route(NODES["a"], house, exclude=[MOUTH])


def test_a_base_on_a_cut_off_lane_leaves_by_the_road_behind_it(tmp_path):
    """Căn cứ nằm sát ngõ đã ngập đầu ra, nhưng sau lưng 170 m có đường khác: xe đi được, không kẹt cả đội."""
    router, base = _across(tmp_path / "g", 13.0205), (13.019, 109.1202)
    r = router.route(base, NODES["a"], exclude=[MOUTH])
    assert r.coords[1] == pytest.approx((13.0205, 109.1202), abs=2e-4)
    walk = haversine_m(*base, *r.coords[1])
    road = r.meters - walk
    assert r.seconds == pytest.approx(
        walk / OFF_ROAD_KMH * 3.6 + road / SPEED_KMH[TeamMode.DUONG_BO]["tertiary"] * 3.6, rel=0.01
    )
    assert not crosses(_layer(MOUTH), r.coords)


def test_a_cut_off_lane_is_skipped_for_the_next_road(folder):
    """Nhà sát ngõ b-f nhưng đầu ngõ ngập: xe không vào được ngõ thì nối từ đường e-c xa hơn, không báo "không có đường"."""
    house = (13.018, 109.121)
    router = LocalRoadRouter(folder, snap_m=3000)
    assert router.route(NODES["a"], house, exclude=()).coords[-2] == pytest.approx((13.018, 109.12), abs=2e-4)
    assert router.route(NODES["a"], house, exclude=[MOUTH]).coords[-2] == pytest.approx(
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


def test_a_dry_house_at_the_edge_of_the_water_is_reached_a_few_metres_short(folder):
    """Nhà khô cách mép vùng ngập 3 m: xe dừng lùi ra ngoài khoảng an toàn, không báo "không tới được". Nhà trong vùng thì có."""
    house = (13.002, 109.108 - 3 / 108_350)
    r = LocalRoadRouter(folder).route(NODES["a"], house, exclude=[CUT_AB])
    assert haversine_m(*r.coords[-1], *house) < 10
    assert not crosses(_layer(CUT_AB), r.coords, 5.0)
    back = LocalRoadRouter(folder).route(house, NODES["a"], exclude=[CUT_AB])
    assert back.meters == pytest.approx(r.meters, abs=1)
    for inside in ((13.002, 109.1081), (13.002, 109.11)):
        with pytest.raises(RouteNotFoundError):
            LocalRoadRouter(folder).route(NODES["a"], inside, exclude=[CUT_AB])


def test_a_busy_machine_answers_later_but_keeps_the_flood_route(folder, monkeypatch):
    """Đồng hồ chạy vọt (máy đang bận việc khác) không làm mất tuyến; chỉ lần tìm tốn quá nhiều giờ CPU mới bị ngắt."""
    monkeypatch.setattr("cuunan.geo.road_router._CHECK_EVERY", 1)
    want = LocalRoadRouter(folder).route(NODES["a"], NODES["b"], exclude=[CUT_AB])
    wall = itertools.count(0, 100)
    monkeypatch.setattr(time, "monotonic", lambda: next(wall))
    assert LocalRoadRouter(folder).route(NODES["a"], NODES["b"], exclude=[CUT_AB]) == want
    cpu = itertools.count(0, 100)
    monkeypatch.setattr(time, "thread_time", lambda: next(cpu))
    with pytest.raises(RouterTimeoutError):
        LocalRoadRouter(folder).route(NODES["a"], NODES["b"], exclude=[CUT_AB])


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
    router = LocalRoadRouter(folder)
    assert router.missing() is None
    # Thiếu dữ liệu ở đầu nào thì cũng là ước lượng: báo "không tới được" thì một P1 ở xa mất đội xe duy nhất
    for ends in (((21.0, 105.8), NODES["c"]), (NODES["a"], (21.0, 105.8))):
        with pytest.raises(OutsideRoadDataError):
            router.route(*ends, exclude=())


def _damaged(good: bytes) -> dict[str, bytes]:
    middle = bytearray(good)
    middle[len(good) // 3 : len(good) // 3 + 400] = bytes(400)
    return {
        "chữ thường": b"khong phai npz",
        "0 byte": b"",
        "cụt nửa sau": good[: len(good) // 2],
        "cụt byte cuối": good[:-1],
        "hỏng giữa tệp": bytes(middle),
    }


@pytest.mark.parametrize("kind", ["chữ thường", "0 byte", "cụt nửa sau", "cụt byte cuối", "hỏng giữa tệp"])
def test_a_damaged_file_is_skipped_and_named_and_the_other_still_works(folder, tmp_path, kind):
    """Chép tệp lúc đầy ổ thì tệp bị cụt hay trống: máy chủ vẫn phải lên, và người trực biết tệp nào hỏng."""
    far = {n: (lat, lon + 1) for n, (lat, lon) in NODES.items()}
    write_network(folder, WAYS, far, "xa", (12.9, 110.0, 13.1, 110.2))
    path = folder / "thu.npz"
    path.write_bytes(_damaged(path.read_bytes())[kind])
    router = LocalRoadRouter(folder)
    router.missing()  # máy chủ gọi ngay lúc dựng, không được ném lỗi
    with pytest.raises(RoadDataMissingError, match=r"hỏng: thu\.npz$"):
        router.route(NODES["a"], NODES["c"], exclude=())
    assert router.missing() == "tệp mạng đường hỏng: thu.npz"
    assert router.route(far["a"], far["c"], exclude=()).source == "local:xa-osm-2026-01-01"


def test_no_road_nearby_is_missing_data_unless_a_closure_took_the_road(folder):
    """Ea Sô, Bông Krang, Liên Sơn Lắk: tâm xã cách đường gần nhất trong OpenStreetMap hơn 5 km."""
    router = LocalRoadRouter(folder)
    wild = (12.92, 109.18)  # trong hộp dữ liệu, cách mọi đường hơn 5 km
    for ends in ((NODES["a"], wild), (wild, NODES["a"])):
        with pytest.raises(OutsideRoadDataError):
            router.route(*ends, exclude=[CUT_AB])
    all_near = [(109.11, 12.97), (109.15, 12.97), (109.15, 13.05), (109.11, 13.05), (109.11, 12.97)]
    with pytest.raises(RouteNotFoundError):  # có đường cách 2,7 km, nhưng vùng chặn phủ hết
        router.route(NODES["a"], (13.03, 109.165), exclude=[all_near])


def test_a_slow_search_times_out(folder, monkeypatch):
    monkeypatch.setattr("cuunan.geo.road_router._CHECK_EVERY", 1)
    with pytest.raises(RouterTimeoutError):
        LocalRoadRouter(folder, timeout_s=0.0).route(NODES["a"], NODES["c"], exclude=())


def test_the_satellite_flood_layer_is_cut_piece_by_piece_within_the_time_limit():
    """Lớp vệ tinh của S1 có hàng trăm mảnh. Cắt mỗi đoạn đường với cả lớp mất hơn một phút, nên mọi tuyến đều quá hạn và
    phương án âm thầm về ước lượng. Cắt theo mảnh phải kịp hạn mặc định và cho đúng phần khô như cắt cả lớp."""
    reference = ROOT / "data" / "reference"
    fc = json.loads((reference / "flood_zones_emsr848.geojson").read_text(encoding="utf-8"))
    rings = [p.rings[0] for p in layer_from_flood_geojson(fc, "s1", created_at=T0).polygons]
    router = LocalRoadRouter(reference / "road_graph")
    net = router._network((13.0019, 109.244), (12.985, 109.33))
    started = time.thread_time()
    closed = net.close(rings, router.clearance_m)
    assert time.thread_time() - started < router.timeout_s * 2  # cách cũ: hơn 20 lần hạn

    edges = sorted(closed.dry)[::150]
    for e, whole in zip(edges, shapely.intersection(net.lines[edges], closed.zone), strict=True):
        along = shapely.line_locate_point(net.lines[e], shapely.points(shapely.get_coordinates(whole)))
        head, tail = closed.dry[e]
        assert head == pytest.approx(along.min(), abs=1e-3)
        assert tail == pytest.approx(net.length[e] - along.max(), abs=1e-3)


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
