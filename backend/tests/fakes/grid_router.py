"""Bộ định tuyến giả lập dạng lưới (F23 T006): Dijkstra trên lưới tổng hợp, chỉ thư viện chuẩn.

Theo cổng ``cuunan.geo.routing.Router``. Lưới phủ khung bao của hai điểm, nới thêm ``margin_deg``; mỗi nút nối tám nút
quanh nó. Cạnh nào đi vào phần trong của vùng bị loại, hoặc cách mép không quá ``clearance_m``, thì bị bỏ, giống
``exclude_polygons`` của dịch vụ thật. Điểm đầu và điểm cuối nối vào nút gần nhất không bị chặn.

Chế độ: ``thuong``; ``cham`` (gọi ``sleep(delay_s)`` rồi trả lời); ``loi`` (``RouterError``); ``qua_han``
(``RouterTimeoutError``). Đếm số lượt gọi ở ``calls``. Mạng đường là lưới tổng hợp, không phải đường thật.
"""

from __future__ import annotations

import heapq
import itertools
import math
import time
from collections.abc import Callable, Sequence
from typing import Literal

from cuunan.domain.planar import XY, point_in_ring, project, segment_distance
from cuunan.geo.coords import haversine_m
from cuunan.geo.routing import (
    LatLon,
    LonLat,
    Route,
    RouteNotFoundError,
    RouterError,
    RouterTimeoutError,
)

Mode = Literal["thuong", "cham", "loi", "qua_han"]


class GridRouter:
    name = "luoi-gia-lap"

    def __init__(
        self,
        *,
        mode: Mode = "thuong",
        step_deg: float = 0.002,
        margin_deg: float = 0.06,
        speed_kmh: float = 20.0,
        clearance_m: float = 10.0,
        delay_s: float = 0.0,
        sleep: Callable[[float], object] = time.sleep,
    ) -> None:
        self.mode = mode
        self.step = step_deg
        self.margin = margin_deg
        self.speed_ms = speed_kmh / 3.6
        self.clearance_m = clearance_m
        self.delay_s = delay_s
        self.sleep = sleep
        self.calls = 0

    def route(self, origin: LatLon, dest: LatLon, *, exclude: Sequence[Sequence[LonLat]]) -> Route:
        self.calls += 1
        if self.mode == "loi":
            raise RouterError("bộ định tuyến giả lập: lỗi (chế độ loi)")
        if self.mode == "qua_han":
            raise RouterTimeoutError("bộ định tuyến giả lập: quá hạn (chế độ qua_han)")
        if self.mode == "cham":
            self.sleep(self.delay_s)

        lat0 = (origin[0] + dest[0]) / 2
        rings = [[project(lat, lon, lat0) for lon, lat in ring] for ring in exclude]

        def blocked_point(p: XY) -> bool:
            return any(point_in_ring(p, r) for r in rings)

        def blocked_edge(a: XY, b: XY) -> bool:
            if blocked_point(a) or blocked_point(b):
                return True
            return any(
                segment_distance(a, b, c, d) <= self.clearance_m
                for r in rings
                for c, d in itertools.pairwise(r)
            )

        lo_lat, hi_lat = min(origin[0], dest[0]) - self.margin, max(origin[0], dest[0]) + self.margin
        lo_lon, hi_lon = min(origin[1], dest[1]) - self.margin, max(origin[1], dest[1]) + self.margin
        rows = math.ceil((hi_lat - lo_lat) / self.step) + 1
        cols = math.ceil((hi_lon - lo_lon) / self.step) + 1

        def node_ll(i: int, j: int) -> LatLon:
            return (lo_lat + i * self.step, lo_lon + j * self.step)

        xy = {(i, j): project(*node_ll(i, j), lat0) for i in range(rows) for j in range(cols)}
        free = {n for n, p in xy.items() if not blocked_point(p)}

        def attach(p: LatLon) -> tuple[int, int]:
            pxy = project(*p, lat0)
            if blocked_point(pxy):
                raise RouteNotFoundError(f"điểm {p} nằm trong vùng bị loại")
            options = sorted(free, key=lambda n: math.dist(xy[n], pxy))[:9]
            for n in options:
                if not blocked_edge(pxy, xy[n]):
                    return n
            raise RouteNotFoundError(f"điểm {p} không nối được vào mạng đường")

        start, goal = attach(origin), attach(dest)
        dist: dict[tuple[int, int], float] = {start: 0.0}
        prev: dict[tuple[int, int], tuple[int, int]] = {}
        heap: list[tuple[float, tuple[int, int]]] = [(0.0, start)]
        done: set[tuple[int, int]] = set()
        while heap:
            d, n = heapq.heappop(heap)
            if n in done:
                continue
            done.add(n)
            if n == goal:
                break
            i, j = n
            for di, dj in ((-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1)):
                m = (i + di, j + dj)
                if m not in free or m in done or blocked_edge(xy[n], xy[m]):
                    continue
                nd = d + math.dist(xy[n], xy[m])
                if nd < dist.get(m, math.inf):
                    dist[m], prev[m] = nd, n
                    heapq.heappush(heap, (nd, m))
        if goal not in done:
            raise RouteNotFoundError("không có đường tránh được các vùng bị loại")

        path = [goal]
        while path[-1] != start:
            path.append(prev[path[-1]])
        coords = (origin, *(node_ll(*n) for n in reversed(path)), dest)
        meters = sum(haversine_m(*a, *b) for a, b in itertools.pairwise(coords))
        return Route(coords=coords, meters=meters, seconds=meters / self.speed_ms, source=self.name)
