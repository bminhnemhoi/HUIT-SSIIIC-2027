"""F23 T037: dịch vụ định tuyến thật (Valhalla cục bộ) có tránh vùng chặn không, kiểm lại bằng phép giao hình học.

Kiểm thử với dịch vụ thật tự bỏ qua khi không có dịch vụ ở ``CUUNAN_ROUTER_URL`` (mặc định ``127.0.0.1:8002``). Khi
``cuunan.geo.valhalla`` (T013) đã có thì dùng đúng bộ nối đó, chưa có thì dùng lời gọi tối thiểu theo mục 8 của
``contracts/routing-api.md``. Các kiểm thử còn lại chạy ở mọi máy: chúng giữ cho phép kiểm và lời gọi tối thiểu không
sai mà không ai biết. Đa giác chặn là dữ liệu tổng hợp.
"""

from __future__ import annotations

import importlib
import json
from collections.abc import Sequence
from datetime import UTC, datetime
from urllib.parse import urlsplit

import httpx
import pytest

from cuunan.config import get_settings
from cuunan.domain.models import ClosureLayer, ClosurePolygon
from cuunan.geo.closures import crosses
from cuunan.geo.coords import haversine_m
from cuunan.geo.routing import LatLon, LonLat, Route, RouteNotFoundError, Router, RouterError

from .netguard import is_local_host

# Ba cặp điểm trong khung dữ liệu đường của T004 (108.6,12.6,109.5,13.8); chưa thử được với ô đường thật.
PAIRS: list[tuple[LatLon, LatLon]] = [
    ((13.095, 109.300), (13.060, 109.220)),
    ((13.095, 109.300), (12.980, 109.330)),
    ((13.050, 109.250), (13.200, 109.280)),
]
HALF = 0.0015  # nửa cạnh của ô vuông chặn, khoảng 160 m
NEAR_M = 1000.0  # đầu và cuối tuyến được phép lệch tới đoạn đường gần nhất


class MinimalCaller:
    """``POST /route`` của Valhalla, chỉ đủ cho kiểm thử này."""

    name = "valhalla-toi-thieu"

    def __init__(self, url: str, transport: httpx.BaseTransport | None = None) -> None:
        self.client = httpx.Client(base_url=url, timeout=10.0, transport=transport, trust_env=False)

    def route(self, origin: LatLon, dest: LatLon, *, exclude: Sequence[Sequence[LonLat]]) -> Route:
        body = {
            "locations": [{"lat": p[0], "lon": p[1]} for p in (origin, dest)],
            "costing": "auto",
            "exclude_polygons": [[list(p) for p in ring] for ring in exclude],
        }
        r = self.client.post("/route", json=body)
        if r.status_code == 400 and r.json().get("error_code") == 442:  # "No path could be found for input"
            raise RouteNotFoundError("không có đường")
        if r.status_code != 200:
            raise RouterError(f"dịch vụ trả mã {r.status_code}")
        trip = r.json()["trip"]
        coords = [p for leg in trip["legs"] for p in decode_polyline6(leg["shape"])]
        return Route(tuple(coords), trip["summary"]["length"] * 1000, trip["summary"]["time"], self.name)


def decode_polyline6(text: str) -> list[LatLon]:
    values, shift, value = [], 0, 0
    for ch in text:
        b = ord(ch) - 63
        value |= (b & 0x1F) << shift
        shift += 5
        if b < 0x20:
            values.append(~(value >> 1) if value & 1 else value >> 1)
            shift = value = 0
    lat = lon = 0
    out = []
    for dlat, dlon in zip(values[::2], values[1::2], strict=True):
        lat, lon = lat + dlat, lon + dlon
        out.append((lat / 1e6, lon / 1e6))
    return out


def _square(center: LatLon) -> list[LonLat]:
    lat, lon = center
    a, b, c, d = lon - HALF, lat - HALF, lon + HALF, lat + HALF
    return [(a, b), (c, b), (c, d), (a, d), (a, b)]


def check_avoids(router: Router, pairs: Sequence[tuple[LatLon, LatLon]]) -> int:
    """Chặn giữa tuyến tự do rồi hỏi lại; trả về số cặp có đường vòng. Tuyến nào còn cắt vùng chặn là hỏng."""
    detours = 0
    for origin, dest in pairs:
        free = router.route(origin, dest, exclude=[])
        assert len(free.coords) >= 3, "tuyến phải có hình học, không phải đường thẳng"
        ring = _square(free.coords[len(free.coords) // 2])
        zone = ClosurePolygon(closure_id="T037", kind="vung_ngap", rings=[ring], source="synthetic")
        layer = ClosureLayer.build("t037", [zone], flood_source_version="t037", created_at=datetime.now(UTC))
        assert crosses(layer, free.coords)
        try:
            around = router.route(origin, dest, exclude=[ring])
        except RouteNotFoundError:
            continue
        assert not crosses(layer, around.coords), "dịch vụ trả tuyến còn cắt vùng chặn"
        for asked, got in ((origin, around.coords[0]), (dest, around.coords[-1])):
            assert haversine_m(*asked, *got) <= NEAR_M, "tuyến không tới nơi đã hỏi"
        detours += 1
    return detours


def _live_router() -> Router:
    settings = get_settings()
    url = settings.router_url
    if not is_local_host(urlsplit(url).hostname):
        pytest.fail("CUUNAN_ROUTER_URL phải ở chính máy này: tọa độ sự vụ không được gửi ra ngoài")
    try:
        status = httpx.get(f"{url.rstrip('/')}/status", timeout=1.0, trust_env=False).json()
    except (httpx.HTTPError, ValueError):
        pytest.skip(f"không có dịch vụ định tuyến ở {url}")
    if not isinstance(status, dict) or "version" not in status:
        pytest.skip(f"dịch vụ ở {url} không phải Valhalla")
    try:
        module = importlib.import_module("cuunan.geo.valhalla")
    except ImportError:
        return MinimalCaller(url)
    return module.ValhallaRouter(url, timeout_s=settings.router_timeout_s)


def test_live_service_routes_around_a_closure():
    assert check_avoids(_live_router(), PAIRS) >= 1, "không cặp nào có đường vòng: chọn cặp điểm khác"


class _Fake:
    """Đi thẳng qua giữa; ``obeys`` thì vòng lên phía bắc khi có vùng chặn."""

    name = "gia-lap"

    def __init__(self, obeys: bool) -> None:
        self.obeys = obeys

    def route(self, origin: LatLon, dest: LatLon, *, exclude: Sequence[Sequence[LonLat]]) -> Route:
        lift = 0.05 if exclude and self.obeys else 0.0
        mid = ((origin[0] + dest[0]) / 2 + lift, (origin[1] + dest[1]) / 2)
        return Route((origin, mid, dest), 1000.0, 600.0, self.name)


def test_check_accepts_a_detour_and_rejects_a_router_that_ignores_the_closure():
    assert check_avoids(_Fake(obeys=True), PAIRS) == len(PAIRS)
    with pytest.raises(AssertionError, match="còn cắt vùng chặn"):
        check_avoids(_Fake(obeys=False), PAIRS)


def test_minimal_caller_follows_the_contract():
    seen = []

    def serve(request: httpx.Request) -> httpx.Response:
        seen.append((request.method, request.url.path, json.loads(request.content)))
        if len(seen) > 1:
            return httpx.Response(400, json={"error_code": 442})
        # Chuỗi mẫu trong tài liệu thuật toán polyline của Google (38.5, -120.2 ...), đọc với 6 chữ số thay vì 5
        trip = {"legs": [{"shape": "_p~iF~ps|U_ulLnnqC_mqNvxq`@"}], "summary": {"length": 1.5, "time": 90}}
        return httpx.Response(200, json={"trip": trip})

    router = MinimalCaller("http://127.0.0.1:8002", transport=httpx.MockTransport(serve))
    ring = _square((13.0, 109.0))
    got = router.route((13.0, 109.0), (13.1, 109.1), exclude=[ring])
    assert got.coords == ((3.85, -12.02), (4.07, -12.095), (4.3252, -12.6453))
    assert (got.meters, got.seconds) == (1500, 90)
    method, path, body = seen[0]
    assert (method, path, body["costing"]) == ("POST", "/route", "auto")
    assert body["locations"] == [{"lat": 13.0, "lon": 109.0}, {"lat": 13.1, "lon": 109.1}]
    assert body["exclude_polygons"] == [[list(p) for p in ring]]
    with pytest.raises(RouteNotFoundError):
        router.route((13.0, 109.0), (13.1, 109.1), exclude=[ring])
