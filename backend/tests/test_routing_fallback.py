"""F23 User Story 5 (GĐ1): bộ định tuyến quá hạn, lỗi hay trả tuyến sai thì vẫn có phương án (T029, T031; FR-014).

- Thời gian rơi về ước lượng đường chim bay; lệnh có đường thẳng cắt lớp chặn mang cờ ``crosses_closure``.
- ``closures_snapshot`` nói rõ "chưa áp dụng vùng ngập" kèm lý do; ``fallback_pairs`` đếm đúng số cặp phải ước lượng.
- Bộ định tuyến đã quá hạn một lần thì không gọi tiếp cho các cặp còn lại (không bắt người chỉ huy chờ n × thời hạn).
- Tuyến cắt vùng chặn thì không được nhận dù bộ định tuyến nói gì (không tin bộ định tuyến).

Địa hình và đội là dữ liệu tổng hợp.
"""

from __future__ import annotations

from cuunan.geo.routing import Route
from tests.fakes.grid_router import GridRouter
from tests.test_flood_routing import WALL, _layer, _p, _road, _solve


def test_router_down_falls_back_with_crossing_flag():
    router = GridRouter(mode="qua_han")
    inc = _p("P1", 13.00, 109.15)
    plan, flood = _solve([inc], [_road(), _road("xe-2", 12.96, 109.05)], _layer(WALL), router=router)
    [a] = plan.assignments
    assert (a.route_source, a.crosses_closure) == ("uoc_luong", True)
    assert plan.closures_snapshot.startswith("chưa áp dụng vùng ngập: bộ định tuyến không trả lời")
    assert plan.fallback_pairs == flood.fallback_pairs == 2
    assert router.calls == 1
    assert "uoc-luong" in plan.travel_time_source


def test_router_error_falls_back_too():
    plan, flood = _solve([_p("P1", 13.00, 109.15)], [_road()], _layer(WALL), router=GridRouter(mode="loi"))
    assert plan.assignments[0].route_source == "uoc_luong"
    assert flood.fallback_pairs == 1


def test_a_route_through_a_closure_is_not_accepted():
    class Liar:
        name = "noi-sai"

        def route(self, origin, dest, *, exclude):
            return Route(coords=(origin, dest), meters=1000.0, seconds=60.0, source="noi-sai")

    plan, flood = _solve([_p("P1", 13.00, 109.15)], [_road()], _layer(WALL), router=Liar())
    [a] = plan.assignments
    assert (a.route_source, a.crosses_closure) == ("uoc_luong", True)
    assert a.eta_minutes > 1.0  # không nhận 60 giây của tuyến sai
    assert flood.fallback_pairs == 1


def test_estimate_that_does_not_cross_is_not_flagged():
    plan, _ = _solve([_p("P1", 13.10, 109.06)], [_road()], _layer(WALL), router=GridRouter(mode="loi"))
    assert plan.assignments[0].crosses_closure is False


# ------------------------------------------------------------------ AC-F23-14, FR-015 (T030)
# Nguồn thời gian trực tuyến (Goong) không tránh vùng ngập: khi lớp chặn có đa giác trong vùng hoạt động, đội đường bộ
# không được dùng nó như thể nó đã tránh ngập. Chỉ khi lớp chặn rỗng mới dùng, và nhãn ghi "chưa tính vùng ngập".
# Không lời gọi mạng thật: Goong là máy chủ giả của ``tests/goong_fixtures.py``.

EMPTY_FLOOD = {"type": "FeatureCollection", "features": []}
FAR_AWAY = [
    [105.80, 21.00],
    [105.82, 21.00],
    [105.82, 21.02],
    [105.80, 21.02],
    [105.80, 21.00],
]  # ngoài Đắk Lắk


def _empty_flood(data_dir) -> None:
    import json

    (data_dir / "reference" / "flood_zones.geojson").write_text(json.dumps(EMPTY_FLOOD), encoding="utf-8")


def test_online_matrix_not_used_when_closures_present(settings, clock):
    from tests.goong_fixtures import MatrixServer
    from tests.test_center_routing import _center, _plan_entry, _triaged

    server = MatrixServer()
    center = _center(settings, clock, server, keep_flood=True)
    assert center.closures.polygons  # vùng ngập tổng hợp Z-TEST-1 của bộ kiểm thử, trong địa bàn Đắk Lắk
    _triaged(center)
    plan = center.propose_dispatch()
    assert server.requests == []  # không lượt gọi nào ra nguồn trực tuyến
    snapshot = plan["closures_snapshot"]
    assert snapshot.startswith("duong_bo: ước lượng đường chim bay ×1,4 ở 20 km/h (không dùng Goong: ")
    assert "Goong chưa tránh vùng ngập" in snapshot
    assert _plan_entry(center).payload["routing"]["fallback_modes"] == ["duong_bo"]
    assert plan["assignments"]  # vẫn có phương án bằng ước lượng


def test_online_matrix_used_when_closures_empty(settings, clock, data_dir):
    from tests.goong_fixtures import MatrixServer
    from tests.test_center_routing import _center, _triaged

    _empty_flood(data_dir)
    server = MatrixServer()
    center = _center(settings, clock, server)
    assert not center.closures.polygons
    _triaged(center)
    plan = center.propose_dispatch()
    assert server.requests
    assert plan["closures_snapshot"].startswith("duong_bo: Goong car (live)")
    assert plan["closures_snapshot"].endswith(" · chưa tính vùng ngập")


def test_closure_drawn_later_also_stops_the_online_source(settings, clock, data_dir, commander):
    from tests.goong_fixtures import MatrixServer
    from tests.test_center_routing import _center, _triaged

    _empty_flood(data_dir)
    server = MatrixServer()
    center = _center(settings, clock, server)
    center.add_closure(
        [[108.95, 12.70], [108.97, 12.70], [108.97, 12.72], [108.95, 12.72], [108.95, 12.70]],
        "cầu tràn ngập sâu",
        commander,
    )
    _triaged(center)
    plan = center.propose_dispatch()
    assert server.requests == []
    assert "Goong chưa tránh vùng ngập" in plan["closures_snapshot"]


def test_only_polygons_in_the_operating_area_block_the_online_source():
    from cuunan.geo.area import OperatingArea
    from cuunan.geo.matrix import closures_block_online

    area = OperatingArea(boxes=((12.0, 108.0, 14.0, 109.6),))
    assert closures_block_online(_layer(WALL), area)
    assert not closures_block_online(_layer(FAR_AWAY), area)
    assert not closures_block_online(_layer(), area)
    # không có dữ liệu địa bàn thì không kiểm được: chặn, theo hướng an toàn
    assert closures_block_online(_layer(FAR_AWAY), OperatingArea())
