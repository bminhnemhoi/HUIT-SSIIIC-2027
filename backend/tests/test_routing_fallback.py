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
