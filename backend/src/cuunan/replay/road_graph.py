"""Bộ định tuyến trên một mạng đường nhỏ ghi trong tệp, theo cổng ``cuunan.geo.routing.Router`` (F23 T035, T036).

Chỉ dùng để so sánh các cách điều động (``cuunan-routing-compare``) khi chưa có dịch vụ định tuyến và dữ liệu đường thật.
Sản phẩm không chọn được bộ này: ``CUUNAN_ROUTER`` nhận ``none``, ``local`` (mạng đường thật, ``geo/road_router.py``) hoặc
``valhalla``.

Mỗi đoạn đường được chia thành mẩu không quá ``PIECE_M`` mét. Mẩu nào chạm vùng bị loại, hoặc cách mép không quá
``clearance_m``, thì bị bỏ. Điểm đầu nối thẳng vào mẩu gần nhất còn đi được, điểm cuối vào mẩu gần nhất tới được từ đó;
đường nối dài quá ``snap_m`` hoặc cắt vùng bị loại thì coi là không có đường. Mọi mẩu và đường nối đi cùng một tốc độ.
"""

from __future__ import annotations

import heapq
import itertools
import json
import math
from collections.abc import Iterable, Mapping, Sequence
from pathlib import Path

from cuunan.domain.planar import XY, point_in_ring, project, segment_distance, unproject
from cuunan.geo.coords import haversine_m
from cuunan.geo.routing import LatLon, LonLat, Route, RouteNotFoundError

PIECE_M = 400.0
SNAP_TRIES = 12  # số mẩu gần nhất được thử khi đường nối tới mẩu gần hơn bị vùng ngập cắt


class RoadGraphRouter:
    def __init__(
        self,
        nodes: Mapping[str, LatLon],
        edges: Iterable[tuple[str, str]],
        *,
        version: str,
        speed_kmh: float = 20.0,
        clearance_m: float = 10.0,
        snap_m: float = 1000.0,
    ) -> None:
        self.name = f"mang-duong-tong-hop:{version}"
        self.speed_ms = speed_kmh / 3.6
        self.clearance_m = clearance_m
        self.snap_m = snap_m
        self.lat0 = sum(lat for lat, _ in nodes.values()) / len(nodes)
        index = {name: k for k, name in enumerate(nodes)}
        self.xy: list[XY] = [project(lat, lon, self.lat0) for lat, lon in nodes.values()]
        self.pieces: list[tuple[int, int]] = []
        for a, b in edges:
            u, v = index[a], index[b]
            (x1, y1), (x2, y2) = self.xy[u], self.xy[v]
            n = max(1, math.ceil(math.dist(self.xy[u], self.xy[v]) / PIECE_M))
            prev = u
            for k in range(1, n):
                self.xy.append((x1 + (x2 - x1) * k / n, y1 + (y2 - y1) * k / n))
                self.pieces.append((prev, len(self.xy) - 1))
                prev = len(self.xy) - 1
            self.pieces.append((prev, v))
        self._open: dict[tuple[tuple[LonLat, ...], ...], list[tuple[int, int]]] = {}

    @classmethod
    def load(cls, path: Path, *, snap_m: float = 1000.0) -> RoadGraphRouter:
        """Tệp JSON: ``phien_ban``, ``nut`` (tên → ``[vĩ độ, kinh độ]``), ``doan`` (cặp tên nút)."""
        raw = json.loads(path.read_text(encoding="utf-8"))
        nodes = {name: (float(lat), float(lon)) for name, (lat, lon) in raw["nut"].items()}
        return cls(nodes, [(a, b) for a, b in raw["doan"]], version=raw["phien_ban"], snap_m=snap_m)

    def _blocked(self, a: XY, b: XY, rings: list[list[XY]]) -> bool:
        lo_x, hi_x = min(a[0], b[0]) - self.clearance_m, max(a[0], b[0]) + self.clearance_m
        lo_y, hi_y = min(a[1], b[1]) - self.clearance_m, max(a[1], b[1]) + self.clearance_m
        for ring in rings:
            xs, ys = [p[0] for p in ring], [p[1] for p in ring]
            if max(xs) < lo_x or min(xs) > hi_x or max(ys) < lo_y or min(ys) > hi_y:
                continue
            if point_in_ring(a, ring) or point_in_ring(b, ring):
                return True
            if any(segment_distance(a, b, c, d) <= self.clearance_m for c, d in itertools.pairwise(ring)):
                return True
        return False

    def _open_pieces(
        self, exclude: Sequence[Sequence[LonLat]], rings: list[list[XY]]
    ) -> list[tuple[int, int]]:
        key = tuple(tuple(ring) for ring in exclude)
        if key not in self._open:
            self._open[key] = [
                (u, v) for u, v in self.pieces if not self._blocked(self.xy[u], self.xy[v], rings)
            ]
        return self._open[key]

    def _snap(
        self, p: LatLon, pieces: list[tuple[int, int]], rings: list[list[XY]]
    ) -> tuple[XY, tuple[int, int]]:
        """Điểm gần ``p`` nhất trên mạng còn đi được, và mẩu đường chứa điểm đó."""
        at = project(*p, self.lat0)
        feet = ((self._foot(at, piece), piece) for piece in pieces)
        near = sorted((math.dist(at, q), q, piece) for q, piece in feet)
        for distance, q, piece in near[:SNAP_TRIES]:
            if distance > self.snap_m:
                break
            if not self._blocked(at, q, rings):
                return q, piece
        raise RouteNotFoundError("điểm không nối được vào đoạn đường nào còn đi được")

    def _foot(self, p: XY, piece: tuple[int, int]) -> XY:
        a, b = self.xy[piece[0]], self.xy[piece[1]]
        dx, dy = b[0] - a[0], b[1] - a[1]
        length2 = dx * dx + dy * dy
        t = ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / length2 if length2 else 0.0
        t = max(0.0, min(1.0, t))
        return a[0] + t * dx, a[1] + t * dy

    def route(self, origin: LatLon, dest: LatLon, *, exclude: Sequence[Sequence[LonLat]]) -> Route:
        rings = [[project(lat, lon, self.lat0) for lon, lat in ring] for ring in exclude]
        pieces = self._open_pieces(exclude, rings)
        start, first = self._snap(origin, pieces, rings)
        dist, prev = self._from(start, first, pieces)
        # Điểm cuối chỉ nối vào mẩu đường mà đội tới được: mẩu gần hơn nhưng nằm trong khúc bị cô lập thì không dùng.
        goal, last = self._snap(dest, [p for p in pieces if p == first or p[0] in dist], rings)
        middle: list[int] = []
        if first != last:
            middle = [min(last, key=lambda n: dist[n] + math.dist(self.xy[n], goal))]
            while middle[-1] in prev:
                middle.append(prev[middle[-1]])
        line = [start, *(self.xy[n] for n in reversed(middle)), goal]
        coords = (origin, *(unproject(x, y, self.lat0) for x, y in line), dest)
        meters = sum(haversine_m(*a, *b) for a, b in itertools.pairwise(coords))
        return Route(coords=coords, meters=meters, seconds=meters / self.speed_ms, source=self.name)

    def _from(
        self, start: XY, first: tuple[int, int], pieces: list[tuple[int, int]]
    ) -> tuple[dict[int, float], dict[int, int]]:
        """Khoảng cách từ ``start`` (nằm trên mẩu ``first``) tới mọi nút tới được, và nút liền trước (Dijkstra)."""
        links: dict[int, list[tuple[int, float]]] = {}
        for u, v in pieces:
            d = math.dist(self.xy[u], self.xy[v])
            links.setdefault(u, []).append((v, d))
            links.setdefault(v, []).append((u, d))
        dist = {n: math.dist(start, self.xy[n]) for n in first}
        prev: dict[int, int] = {}
        heap = [(d, n) for n, d in dist.items()]
        heapq.heapify(heap)
        while heap:
            d, n = heapq.heappop(heap)
            if d > dist[n]:
                continue
            for m, step in links[n]:
                if d + step < dist.get(m, math.inf):
                    dist[m], prev[m] = d + step, n
                    heapq.heappush(heap, (d + step, m))
        return dist, prev


__all__ = ["RoadGraphRouter"]
