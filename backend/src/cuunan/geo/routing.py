"""Cổng bộ định tuyến đường bộ tránh vùng chặn (F23 GĐ1).

Lời gọi dịch vụ định tuyến thật (Valhalla cục bộ, ``geo/valhalla.py``, T013 của Vai D) và bộ giả lập dạng lưới trong
kiểm thử (``tests/fakes/grid_router.py``, T006) cùng theo cổng này, nên bộ giải và kiểm thử không phụ thuộc dịch vụ thật.

- ``route(origin, dest, exclude=...)``: tuyến từ ``origin`` tới ``dest`` (``(vĩ độ, kinh độ)``), tránh các vòng ngoài
  trong ``exclude`` (mỗi vòng là ``[(kinh độ, vĩ độ), ...]`` khép kín, như ``exclude_polygons`` của Valhalla).
- Lỗi luôn là ngoại lệ có kiểu, không bao giờ trả tuyến rỗng: ``RouterTimeoutError`` (quá hạn), ``RouteNotFoundError``
  (không có đường, ví dụ điểm đến bị vùng chặn bao kín), ``RouterError`` (mọi lỗi khác). Bên gọi quyết định dự phòng
  (F23 US5); tuyến trả về vẫn phải qua ``geo.closures.crosses`` trước khi được gọi là "tránh ngập" (không tin bộ định
  tuyến).
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Protocol

LatLon = tuple[float, float]
LonLat = tuple[float, float]


class RouterError(RuntimeError):
    """Bộ định tuyến không trả được tuyến dùng được."""


class RouterTimeoutError(RouterError):
    """Quá ``CUUNAN_ROUTER_TIMEOUT_S``."""


class RouteNotFoundError(RouterError):
    """Không có đường giữa hai điểm khi tránh các vùng chặn."""


@dataclass(frozen=True, slots=True)
class Route:
    coords: tuple[LatLon, ...]  # đường gấp khúc, điểm đầu là origin, điểm cuối là dest
    meters: float
    seconds: float
    source: str  # tên và phiên bản mạng đường, ví dụ "valhalla:dak-lak-osm-2026-12-15" hay "luoi-gia-lap"


class Router(Protocol):
    name: str

    def route(self, origin: LatLon, dest: LatLon, *, exclude: Sequence[Sequence[LonLat]]) -> Route: ...


__all__ = ["LatLon", "LonLat", "Route", "RouteNotFoundError", "Router", "RouterError", "RouterTimeoutError"]
