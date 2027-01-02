"""F23 T006 (GĐ1): bộ định tuyến giả lập dạng lưới cho kiểm thử, và biến cấu hình của định tuyến tránh ngập.

Bộ giả lập theo cổng ``cuunan.geo.routing.Router`` (cùng cổng mà lời gọi dịch vụ định tuyến thật của T013 theo):
Dijkstra trên lưới tổng hợp, bỏ cạnh cắt đa giác bị loại, có chế độ chậm, chế độ lỗi và chế độ quá hạn. Mặc định
``CUUNAN_ROUTER=none`` giữ hành vi GĐ0.
"""

from __future__ import annotations

import pytest

from cuunan.config import Settings
from cuunan.domain.models import ClosureLayer, ClosurePolygon
from cuunan.geo.closures import crosses
from cuunan.geo.coords import haversine_m
from cuunan.geo.routing import RouteNotFoundError, RouterError, RouterTimeoutError
from tests.conftest import T0
from tests.fakes.grid_router import GridRouter

# Bức tường ngập dọc kinh tuyến 109.25, chừa một lối ở phía bắc (vĩ độ trên 12.92)
WALL = [(109.248, 12.86), (109.252, 12.86), (109.252, 12.92), (109.248, 12.92), (109.248, 12.86)]
WEST, EAST = (12.88, 109.23), (12.88, 109.27)


def _layer(rings):
    polys = [
        ClosurePolygon(closure_id=f"Z-{k}", kind="vung_ngap", rings=[r], source="synthetic")
        for k, r in enumerate(rings)
    ]
    return ClosureLayer.build("lop-test", polys, created_at=T0)


def test_route_without_closures_is_close_to_straight():
    r = GridRouter().route(WEST, EAST, exclude=[])
    straight = haversine_m(*WEST, *EAST)
    assert r.coords[0] == WEST
    assert r.coords[-1] == EAST
    assert straight <= r.meters <= straight * 1.3
    assert r.seconds == pytest.approx(r.meters / (20.0 / 3.6), rel=0.01)  # đường bộ 20 km/h


def test_route_avoids_excluded_polygon():
    router = GridRouter()
    plain = router.route(WEST, EAST, exclude=[])
    around = router.route(WEST, EAST, exclude=[WALL])
    assert crosses(_layer([WALL]), plain.coords)  # tuyến thẳng cắt tường
    assert not crosses(_layer([WALL]), around.coords)  # tuyến tránh không cắt
    assert around.meters > plain.meters * 1.5  # phải vòng lên phía bắc
    assert router.calls == 2


def test_no_path_when_destination_is_sealed():
    box = [(109.26, 12.87), (109.28, 12.87), (109.28, 12.89), (109.26, 12.89), (109.26, 12.87)]
    with pytest.raises(RouteNotFoundError):
        GridRouter().route(WEST, EAST, exclude=[box])  # điểm đến nằm trong vùng bị loại


@pytest.mark.parametrize(
    ("mode", "error"), [("loi", RouterError), ("qua_han", RouterTimeoutError)], ids=["loi", "qua-han"]
)
def test_failure_modes_raise_typed_errors(mode, error):
    with pytest.raises(error):
        GridRouter(mode=mode).route(WEST, EAST, exclude=[])
    assert issubclass(RouterTimeoutError, RouterError)
    assert issubclass(RouteNotFoundError, RouterError)


def test_slow_mode_waits_then_answers():
    waited: list[float] = []
    router = GridRouter(mode="cham", delay_s=0.5, sleep=waited.append)
    assert router.route(WEST, EAST, exclude=[]).meters > 0
    assert waited == [0.5]


def test_routing_settings_default_keep_gd0_behaviour(monkeypatch):
    for name in ("ROUTER", "ROUTER_URL", "ROUTER_TIMEOUT_S", "CLOSURE_TOLERANCE_M", "BOAT_SPEED_KMH"):
        monkeypatch.delenv(f"CUUNAN_{name}", raising=False)
    s = Settings(_env_file=None)
    assert s.router == "none"
    assert s.router_url.startswith("http://127.0.0.1")  # chỉ dịch vụ cục bộ, không gọi ra Internet
    assert s.router_timeout_s > 0
    assert s.closure_tolerance_m == 5.0
    assert s.boat_speed_kmh == 12.0  # khớp tốc độ ca nô của ước lượng GĐ0
    monkeypatch.setenv("CUUNAN_ROUTER", "valhalla")
    assert Settings(_env_file=None).router == "valhalla"
    monkeypatch.setenv("CUUNAN_ROUTER", "google")
    with pytest.raises(ValueError):
        Settings(_env_file=None)


@pytest.mark.parametrize(
    ("url", "ok"),
    [
        ("http://127.0.0.1:8002", True),
        ("http://localhost:8002/", True),
        ("http://routing:8002", True),  # tên dịch vụ trong docker compose
        ("http://192.168.1.20:8002", True),
        ("https://valhalla.example.com", False),
        ("http://8.8.8.8:8002", False),
        ("ftp://127.0.0.1", False),
    ],
)
def test_router_url_must_stay_local(monkeypatch, url, ok):
    monkeypatch.setenv("CUUNAN_ROUTER_URL", url)
    if ok:
        assert not Settings(_env_file=None).router_url.endswith("/")
    else:
        with pytest.raises(ValueError, match="CUUNAN_ROUTER_URL"):
            Settings(_env_file=None)
