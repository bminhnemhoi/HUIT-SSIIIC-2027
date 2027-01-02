"""Bộ định tuyến đường bộ chạy ngay trong tiến trình, trên mạng đường OpenStreetMap dựng sẵn (F23, ADR-0010).

Theo cổng ``cuunan.geo.routing.Router``, thay cho Valhalla ở nơi không chạy được Docker: ``CUUNAN_ROUTER=local``. Mạng đường
là các tệp ``data/reference/road_graph/*.npz`` do ``data/tools/build_road_graph.py`` dựng một lần (ODbL 1.0); lúc chạy không
gọi mạng nào. Tệp chỉ được đọc ở lần hỏi đầu tiên.

Cách tìm đường: thời gian đi ngắn nhất (Dijkstra) từ một điểm đi tới mọi nút, giữ lại cho các điểm đến sau, nên một căn cứ
hỏi sáu mươi sự vụ chỉ tốn một lần tìm. Cùng đầu vào thì cùng tuyến.

- **Vùng chặn**: xét hình thật của từng đoạn đường, không chỉ hai đầu. Đoạn nào chạm vùng (nới ``clearance_m``) thì không đi
  qua được, nhưng phần khô ở mỗi đầu vẫn dùng được để tới một điểm nằm trên đó.
- **Nối vào đường**: điểm hỏi nối thẳng vào chỗ gần nhất trên đường còn tới được. Chỗ đó chỉ được xa hơn con đường khô gần
  nhất ``snap_m`` mét: làng có đường nhưng bị cô lập thì phải báo không tới được, không cho đội "đi bộ" qua sông từ bờ bên
  kia. Quãng nối không cắt vùng chặn và tính theo tốc độ đi bộ, vì ở đó bản đồ không có đường cho xe.
- **Một chiều** áp dụng cho xe, không áp dụng cho người đi bộ.
- **Không xét**: cấm rẽ, tải trọng và bề rộng cầu, cổng chắn, đường đang hỏng mà chưa ai vẽ vùng chặn.
"""

from __future__ import annotations

import heapq
import itertools
import json
import logging
import math
import threading
import time
import zipfile
import zlib
from collections import OrderedDict
from collections.abc import Iterator, Sequence
from dataclasses import dataclass
from functools import cached_property
from pathlib import Path
from typing import Any

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry
from shapely.ops import substring

from cuunan.domain.enums import TeamMode
from cuunan.domain.planar import project, unproject
from cuunan.geo.coords import EARTH_R_M
from cuunan.geo.routing import (
    LatLon,
    LonLat,
    OutsideRoadDataError,
    RoadDataMissingError,
    Route,
    RouteNotFoundError,
    RouterTimeoutError,
)

log = logging.getLogger(__name__)

# Loại đường trong tệp: số thứ tự là mã. Đường nhánh nối gộp vào loại của đường chính, trừ lối lên xuống cao tốc.
CLASSES = (
    "motorway",
    "motorway_link",
    "trunk",
    "primary",
    "secondary",
    "tertiary",
    "unclassified",
    "residential",
    "living_street",
    "service",
    "track",
    "path",
)
# Cờ của một đoạn. MAIN: nằm trong phần mạng mà xe đi tới được và quay về được từ mọi nơi khác của phần đó.
ONEWAY, BRIDGE, TUNNEL, UNPAVED, MAIN = 1, 2, 4, 8, 16

# GIẢ ĐỊNH của đội, chưa có số đo [Mục tiêu]: tốc độ (km/h) của xe cứu hộ ban đêm trong mưa lũ, thấp hơn tốc độ ngày
# thường. Mốc neo là 20 km/h của ước lượng cũ (``dispatch.solver.SPEED_KMH``), đặt cho đường liên thôn. Loại đường vắng mặt
# là phương tiện đó không đi được. "path" gồm lối mòn, ngõ xe máy, vỉa hè: xe chở người bị nạn không vào.
SPEED_KMH: dict[TeamMode, dict[str, float]] = {
    TeamMode.DUONG_BO: {
        "motorway": 60.0,
        "motorway_link": 40.0,
        "trunk": 40.0,
        "primary": 35.0,
        "secondary": 30.0,
        "tertiary": 25.0,
        "unclassified": 20.0,
        "residential": 15.0,
        "living_street": 10.0,
        "service": 10.0,
        "track": 8.0,
    },
    TeamMode.DI_BO: dict.fromkeys((c for c in CLASSES if not c.startswith("motorway")), 3.5),
}
UNPAVED_FACTOR = 0.7  # đường đất, sỏi: xe chậm lại; người đi bộ thì không
OFF_ROAD_KMH = 3.5  # quãng nối từ đường tới điểm hỏi

SNAP_M = 300.0  # chỗ nối được xa hơn con đường khô gần nhất chừng này
# Tin chỉ nêu tên xã được đặt ở tâm xã, có khi giữa rừng (ở Đắk Lắk 5 trong 102 tâm xã cách đường hơn 2 km). Xa hơn mức này
# thì dữ liệu không trả lời được: cặp đó về ước lượng, không phải "không tới được".
FAR_M = 5000.0
_NEAR_M = 1000.0  # vòng tìm đầu tiên, đủ cho gần hết các điểm; chỉ để nhanh
TREES = 32  # số lần tìm giữ lại (mỗi căn cứ một lần, với một lớp chặn)
_CHECK_EVERY = 4096  # số nút xét giữa hai lần xem đồng hồ


# Những gì ``np.load`` ném khi tệp hỏng: tệp cụt ra BadZipFile hay zlib.error, tệp 0 byte ra EOFError
BROKEN_FILE = (OSError, ValueError, KeyError, EOFError, zipfile.BadZipFile, zlib.error)


def _haversine(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """Mét giữa từng cặp dòng ``(vĩ độ, kinh độ)``, cùng công thức với ``geo.coords.haversine_m``."""
    p1, p2 = np.radians(a), np.radians(b)
    d = p2 - p1
    h = np.sin(d[:, 0] / 2) ** 2 + np.cos(p1[:, 0]) * np.cos(p2[:, 0]) * np.sin(d[:, 1] / 2) ** 2
    return 2 * EARTH_R_M * np.arcsin(np.sqrt(h))


def pack(table: np.ndarray) -> np.ndarray:
    """Bảng số nguyên ``(dòng, cột)`` → dạng nén tốt: hiệu của hai dòng liền nhau, mỗi byte của số một mặt ``(cột, 4, dòng)``."""
    step = np.diff(table.astype(np.int64).T, axis=1, prepend=0)
    folded = ((step << 1) ^ (step >> 63)).astype("<u4")  # số âm nhỏ thành số dương nhỏ
    return folded[..., None].view(np.uint8).transpose(0, 2, 1)


def unpack(packed: np.ndarray) -> np.ndarray:
    folded = np.ascontiguousarray(packed.transpose(0, 2, 1)).view("<u4")[..., 0].astype(np.int64)
    return np.cumsum((folded >> 1) ^ -(folded & 1), axis=1).T


@dataclass(frozen=True, slots=True)
class _Spot:
    """Một chỗ trên đường: đoạn, vị trí dọc đoạn (đơn vị của phép chiếu), quãng nối từ điểm hỏi tới đó."""

    edge: int
    along: float
    gap_m: float


@dataclass(frozen=True, slots=True)
class _Closed:
    """Mạng đường khi có vùng chặn. ``dry``: đoạn bị chặn → độ dài phần khô tính từ đầu và từ cuối đoạn."""

    flooded: BaseGeometry | None
    zone: BaseGeometry | None  # ``flooded`` nới thêm ``clearance_m``
    rim: BaseGeometry | None  # đường viền ngay ngoài ``zone``: chỗ khô gần mép nước nhất
    blocked: bytearray
    dry: dict[int, tuple[float, float]]
    stub_edges: np.ndarray
    stubs: np.ndarray  # hình của các phần khô đó


@dataclass(frozen=True, slots=True)
class _Tree:
    """Kết quả một lần tìm từ một điểm đi. ``starts`` là các chỗ lên đường quanh điểm đó: chỗ gần nhất có thể là ngõ cụt đã bị
    ngập hai đầu."""

    starts: list[_Spot]
    exits: dict[
        int, tuple[float, _Spot, float]
    ]  # nút đầu tiên gặp → (giây, lên đường ở đâu, vị trí của nút trên đoạn đó)
    seconds: list[float]  # theo nút, gồm cả quãng nối từ điểm đi
    via: list[int]  # cung đi vào nút; -1 khi đi thẳng từ điểm đi


class RoadNetwork:
    """Một tệp mạng đường đã nạp, cho một phương tiện."""

    def __init__(self, data: Any, meta: dict[str, Any], mode: TeamMode) -> None:
        self.version: str = meta["version"]
        node, inner = unpack(data["node"]) / 1e5, unpack(data["pts"]) / 1e5
        self.u, self.v, inside = unpack(data["edge"]).T
        count = inside + 2
        self.first = np.concatenate(([0], np.cumsum(count)))  # đoạn e có các đỉnh first[e] : first[e + 1]
        ends = np.zeros(self.first[-1], dtype=bool)
        ends[self.first[:-1]] = ends[self.first[1:] - 1] = True
        self.shape = np.empty((self.first[-1], 2))
        self.shape[self.first[:-1]], self.shape[self.first[1:] - 1] = node[self.u], node[self.v]
        self.shape[~ends] = inner
        self.lat0 = float(meta["bbox"][0] + meta["bbox"][2]) / 2
        step = np.zeros(len(self.shape))
        step[1:] = _haversine(self.shape[:-1], self.shape[1:])
        step[self.first[:-1]] = 0.0
        self.meters = np.add.reduceat(step, self.first[:-1])

        kmh = np.array([SPEED_KMH[mode].get(c, 0.0) for c in CLASSES])[data["cls"]]
        flag = data["flag"]
        by_car = mode == TeamMode.DUONG_BO
        if by_car:
            kmh = np.where(flag & UNPAVED, kmh * UNPAVED_FACTOR, kmh)
        self.open = kmh > 0
        seconds = np.where(self.open, self.meters / np.where(self.open, kmh, 1.0) * 3.6, np.inf)
        self.forward = seconds
        self.backward = np.where(flag & ONEWAY, np.inf, seconds) if by_car else seconds
        # Không ghé vào cao tốc giữa chừng, và xe chỉ xuất phát từ phần mạng đi về được.
        fast = np.isin(data["cls"], [CLASSES.index("motorway"), CLASSES.index("motorway_link")])
        self.stops = self.open & ~fast
        self.starts = self.stops & ((flag & MAIN) > 0) if by_car else self.stops

        n, m = len(node), len(self.u)
        tail = np.concatenate((self.u, self.v))
        cost = np.concatenate((self.forward, self.backward))
        order = np.lexsort((np.arange(2 * m), tail))
        order = order[np.isfinite(cost[order])]
        self.head: list[int] = np.concatenate((self.v, self.u))[order].tolist()
        self.cost: list[float] = cost[order].tolist()
        self.arc_edge: list[int] = (order % m).tolist()
        self.arc_back: list[bool] = (order >= m).tolist()
        self.ptr: list[int] = np.searchsorted(tail[order], np.arange(n + 1)).tolist()

        kx = project(0.0, 1.0, self.lat0)[0]
        self.flat = np.column_stack(
            (self.shape[:, 1] * kx, self.shape[:, 0] * project(1.0, 0.0, self.lat0)[1])
        )
        self.lines: Any = shapely.linestrings(self.flat, indices=np.repeat(np.arange(m), count))
        # Hai nút cách nhau dưới 1 m có thể trùng tọa độ sau khi làm tròn: đoạn dài 0, không được đem làm mẫu số
        self.length = np.maximum(shapely.length(self.lines), 1e-6)

    @cached_property
    def index(self) -> shapely.STRtree:
        return shapely.STRtree(self.lines)

    def close(self, exclude: Sequence[Sequence[LonLat]], clearance_m: float) -> _Closed:
        """Những đoạn chạm vùng chặn, và phần khô còn lại ở hai đầu của từng đoạn đó."""
        blocked = bytearray(len(self.lines))
        nothing = _Closed(
            None, None, None, blocked, {}, np.empty(0, dtype=np.int64), np.empty(0, dtype=object)
        )
        if not exclude:
            return nothing
        rings = [[project(lat, lon, self.lat0) for lon, lat in ring] for ring in exclude]
        flooded = shapely.union_all(shapely.polygons([shapely.linearrings(r) for r in rings]))
        zone = flooded.buffer(clearance_m)
        rim = flooded.buffer(clearance_m + 0.5).boundary
        shapely.prepare(zone)
        hit = np.sort(self.index.query(zone, predicate="intersects"))
        hit = hit[self.open[hit]]
        for e in hit.tolist():
            blocked[e] = 1
        if not len(hit):
            return _Closed(flooded, zone, rim, blocked, {}, nothing.stub_edges, nothing.stubs)
        lines = self.lines[hit]
        # Đoạn chìm hẳn thì không còn phần khô. Đoạn còn lại chỉ cắt với những mảnh ngập nó chạm, không với cả lớp: lớp vệ
        # tinh có hàng trăm mảnh, cắt cả lớp mất cả phút. Các mảnh rời nhau nên điểm ướt thu được như nhau.
        sunk = shapely.contains_properly(zone, lines)
        part_wet = np.flatnonzero(~sunk)
        pools = shapely.get_parts(zone)
        pool_of, at_line = shapely.STRtree(lines[part_wet]).query(pools, predicate="intersects")
        line_of = part_wet[at_line]
        wet, pair = shapely.get_coordinates(
            shapely.intersection(lines[line_of], pools[pool_of]), return_index=True
        )
        owner = line_of[pair]
        at = shapely.points(wet)
        head, tail = self.length[hit].copy(), self.length[hit].copy()
        head[sunk] = tail[sunk] = 0.0
        np.minimum.at(head, owner, shapely.line_locate_point(lines[owner], at))
        np.minimum.at(tail, owner, shapely.line_locate_point(shapely.reverse(lines)[owner], at))
        dry: dict[int, tuple[float, float]] = {}
        edges: list[int] = []
        stubs: list[BaseGeometry] = []
        for e, line, a, b in zip(hit.tolist(), lines, head.tolist(), tail.tolist(), strict=True):
            dry[e] = (a, b)
            size = line.length
            for part in ((0.0, a), (size - b, size)):
                if part[1] - part[0] > 1.0:
                    edges.append(e)
                    stubs.append(substring(line, *part))
        return _Closed(
            flooded, zone, rim, blocked, dry, np.array(edges, dtype=np.int64), np.array(stubs, dtype=object)
        )

    def dry_point(self, p: LatLon, closed: _Closed) -> LatLon | None:
        """Chỗ khô để xe đứng cho điểm ``p``: chính nó, hoặc lùi vài mét khi ``p`` khô mà nằm sát mép nước (điểm tiếp cận ở
        mép vùng ngập thường như vậy). ``None``: ``p`` nằm trong vùng chặn."""
        at = shapely.Point(project(*p, self.lat0))
        if closed.zone is None or not closed.zone.intersects(at):
            return p
        if closed.flooded is not None and closed.flooded.intersects(at):
            return None
        x, y = shapely.get_coordinates(shapely.shortest_line(at, closed.rim))[1]
        return unproject(float(x), float(y), self.lat0)

    def has_road(self, p: LatLon, allowed: np.ndarray) -> bool:
        """Quanh ``p`` có đường trong dữ liệu không, kể cả đường đang bị chặn."""
        at = shapely.Point(project(*p, self.lat0))
        return bool(allowed[self.index.query(at, predicate="dwithin", distance=FAR_M)].any())

    def spots(self, p: LatLon, closed: _Closed, allowed: np.ndarray, snap_m: float) -> Iterator[_Spot]:
        """Chỗ còn đi được trên các đoạn quanh ``p``, gần trước, không xa hơn chỗ đầu tiên quá ``snap_m``."""
        at = shapely.Point(project(*p, self.lat0))
        for reach in (_NEAR_M, FAR_M):
            dry = self._dry_spots(at, closed, allowed, reach)
            first = next(dry, None)
            if first is not None and (reach == FAR_M or first.gap_m + snap_m <= reach):
                yield first
                for spot in dry:
                    if spot.gap_m > first.gap_m + snap_m:
                        return
                    yield spot
                return

    def _dry_spots(
        self, at: shapely.Point, closed: _Closed, allowed: np.ndarray, reach: float
    ) -> Iterator[_Spot]:
        near = np.sort(self.index.query(at, predicate="dwithin", distance=reach))
        near = near[allowed[near] & (np.frombuffer(closed.blocked, dtype=np.uint8)[near] == 0)]
        edges, lines = near, self.lines[near]
        if len(closed.stubs):
            edges = np.concatenate((edges, closed.stub_edges))
            lines = np.concatenate((lines, closed.stubs))
        gaps = shapely.distance(lines, at)
        for k in np.lexsort((edges, gaps)).tolist():
            if gaps[k] > reach:
                return
            e = int(edges[k])
            if not allowed[e]:
                continue
            foot: Any = shapely.line_interpolate_point(lines[k], shapely.line_locate_point(lines[k], at))
            if closed.zone is not None and closed.zone.intersects(shapely.LineString([at, foot])):
                continue
            along = float(shapely.line_locate_point(self.lines[e], foot))
            yield _Spot(e, along, float(gaps[k]))

    def _clear(self, closed: _Closed, e: int, a: float, b: float) -> bool:
        """Đi dọc đoạn ``e`` từ vị trí ``a`` tới ``b`` mà không chạm vùng chặn."""
        if not closed.blocked[e]:
            return True
        head, tail = closed.dry[e]
        lo, hi, eps = min(a, b), max(a, b), 0.5
        return hi <= head + eps or lo >= float(self.length[e]) - tail - eps

    def exits(self, starts: list[_Spot], closed: _Closed) -> dict[int, tuple[float, _Spot, float]]:
        """Từ các chỗ lên đường ra tới hai đầu đoạn; nút nào ra được từ nhiều chỗ thì giữ chỗ tới sớm nhất."""
        out: dict[int, tuple[float, _Spot, float]] = {}
        for s in starts:
            e, size = s.edge, float(self.length[s.edge])
            for node, whole, end in ((self.u[e], self.backward[e], 0.0), (self.v[e], self.forward[e], size)):
                t = s.gap_m / OFF_ROAD_KMH * 3.6 + abs(end - s.along) / size * float(whole)
                known = out.get(int(node))
                if (
                    math.isfinite(t)
                    and (known is None or t < known[0])
                    and self._clear(closed, e, s.along, end)
                ):
                    out[int(node)] = (t, s, end)
        return out

    def search(self, starts: list[_Spot], closed: _Closed, deadline: float) -> _Tree:
        seconds, via = [math.inf] * (len(self.ptr) - 1), [-1] * (len(self.ptr) - 1)
        exits = self.exits(starts, closed)
        heap = sorted((t, node) for node, (t, _, _) in exits.items())
        for t, node in heap:
            seconds[node] = t
        ptr, head, cost, arc_edge, blocked = self.ptr, self.head, self.cost, self.arc_edge, closed.blocked
        seen = 0
        while heap:
            d, a = heapq.heappop(heap)
            if d > seconds[a]:
                continue
            seen += 1
            if not seen % _CHECK_EVERY and time.thread_time() >= deadline:
                raise RouterTimeoutError("bộ định tuyến cục bộ quá thời hạn")
            for k in range(ptr[a], ptr[a + 1]):
                b, t = head[k], d + cost[k]
                if t < seconds[b] and not blocked[arc_edge[k]]:
                    seconds[b], via[b] = t, k
                    heapq.heappush(heap, (t, b))
        return _Tree(starts, exits, seconds, via)

    def arrive(self, tree: _Tree, s: _Spot, closed: _Closed) -> tuple[float, int | _Spot, float] | None:
        """``(giây, nút cuối đi qua, vị trí của nút đó trên đoạn)`` để tới chỗ ``s``. Đi dọc một đoạn duy nhất thì thay nút
        bằng chỗ lên đường. ``None``: không tới được."""
        e, size = s.edge, float(self.length[s.edge])
        ways: list[tuple[float, int | _Spot, float]] = []
        for node, whole, end in ((self.u[e], self.forward[e], 0.0), (self.v[e], self.backward[e], size)):
            t = tree.seconds[node] + abs(s.along - end) / size * float(whole)
            if math.isfinite(t) and self._clear(closed, e, end, s.along):
                ways.append((t, int(node), end))
        for start in tree.starts:
            if start.edge == e and self._clear(closed, e, start.along, s.along):
                ahead = s.along - start.along
                t = abs(ahead) / size * float(self.forward[e] if ahead >= 0 else self.backward[e])
                if math.isfinite(t):
                    ways.append((start.gap_m / OFF_ROAD_KMH * 3.6 + t, start, start.along))
        return min(ways, key=lambda w: w[0], default=None)

    def _part(self, e: int, a: float, b: float) -> list[LatLon]:
        """Hình của đoạn ``e`` từ vị trí ``a`` tới ``b`` (có thể ngược chiều)."""
        flat = self.flat[self.first[e] : self.first[e + 1]]
        at = np.concatenate(([0.0], np.cumsum(np.hypot(*np.diff(flat, axis=0).T))))
        lo, hi = min(a, b), max(a, b)
        inner = flat[(at > lo) & (at < hi)]
        ends = [(float(np.interp(q, at, flat[:, 0])), float(np.interp(q, at, flat[:, 1]))) for q in (lo, hi)]
        line = [ends[0], *((float(x), float(y)) for x, y in inner), ends[1]]
        return [unproject(x, y, self.lat0) for x, y in (line if a <= b else reversed(line))]

    def trace(self, tree: _Tree, s: _Spot, node: int | _Spot, end: float) -> list[LatLon]:
        """Hình của tuyến từ chỗ lên đường tới chỗ ``s``."""
        if isinstance(node, _Spot):
            return self._part(s.edge, end, s.along)
        arcs: list[int] = []
        while tree.via[node] >= 0:
            arcs.append(tree.via[node])
            e = self.arc_edge[arcs[-1]]
            node = int(self.v[e] if self.arc_back[arcs[-1]] else self.u[e])
        _, begin, first = tree.exits[node]
        out = self._part(begin.edge, begin.along, first)
        for k in reversed(arcs):
            e = self.arc_edge[k]
            shape = self.shape[self.first[e] : self.first[e + 1]].tolist()
            out += [(lat, lon) for lat, lon in (reversed(shape) if self.arc_back[k] else shape)]
        return out + self._part(s.edge, end, s.along)


class LocalRoadRouter:
    """Cổng ``Router`` trên mọi tệp mạng đường trong một thư mục; mỗi tệp phủ một vùng."""

    def __init__(
        self,
        folder: Path,
        *,
        mode: TeamMode = TeamMode.DUONG_BO,
        timeout_s: float = 3.0,
        clearance_m: float = 10.0,
        snap_m: float = SNAP_M,
    ) -> None:
        self.folder = folder
        self.mode = mode
        self.timeout_s = timeout_s
        self.clearance_m = clearance_m
        self.snap_m = snap_m
        self._broken: list[str] = []  # tên các tệp có mặt mà không đọc được
        self._lock = threading.Lock()  # một lần tìm một lúc; cặp cùng căn cứ chờ rồi dùng chung kết quả
        self._loaded: dict[Path, RoadNetwork] = {}
        self._closed: OrderedDict[tuple[Any, ...], _Closed] = OrderedDict()
        self._trees: OrderedDict[tuple[Any, ...], _Tree] = OrderedDict()

    @cached_property
    def regions(self) -> dict[Path, dict[str, Any]]:
        """Phần mô tả của từng tệp, không nạp mạng đường. Tệp hỏng bị bỏ qua và có ghi log."""
        out: dict[Path, dict[str, Any]] = {}
        for path in sorted(self.folder.glob("*.npz")):
            try:
                with np.load(path) as data:
                    meta = json.loads(str(data["meta"]))
                if meta["classes"] != list(CLASSES):
                    raise ValueError("bảng loại đường của tệp khác với mã đang chạy")
                out[path] = meta
            except BROKEN_FILE:
                self._skip(path)
        return out

    def _skip(self, path: Path) -> None:
        self._broken.append(path.name)
        log.exception("tệp mạng đường hỏng, bỏ qua: %s", path)

    @property
    def name(self) -> str:
        return "local:" + ("+".join(m["version"] for m in self.regions.values()) or "thieu-tep")

    def missing(self) -> str | None:
        """Dữ liệu đường đang thiếu gì, để ``/health`` và phương án nói rõ. Còn vùng khác dùng được thì vẫn nêu tệp hỏng."""
        regions = self.regions
        if self._broken:
            return f"tệp mạng đường hỏng: {', '.join(self._broken)}"
        return None if regions else f"thiếu tệp mạng đường trong {self.folder.name}/"

    def _network(self, origin: LatLon, dest: LatLon) -> RoadNetwork:
        for path, meta in list(self.regions.items()):
            south, west, north, east = meta["bbox"]
            if all(south <= lat <= north and west <= lon <= east for lat, lon in (origin, dest)):
                if path not in self._loaded:
                    try:
                        with np.load(path) as data:
                            self._loaded[path] = RoadNetwork(data, meta, self.mode)
                    except BROKEN_FILE:  # phần mô tả đọc được mà phần mạng đường thì hỏng
                        del self.regions[path]
                        self._skip(path)
                        continue
                return self._loaded[path]
        # Không vùng nào phủ cả hai điểm. Có tệp hỏng thì có thể chính tệp đó phủ, nên nói tệp hỏng, không nói ngoài vùng
        missing = self.missing()
        if missing:
            raise RoadDataMissingError(missing)
        raise OutsideRoadDataError("điểm đi hoặc điểm đến ở ngoài vùng có dữ liệu đường")

    def route(self, origin: LatLon, dest: LatLon, *, exclude: Sequence[Sequence[LonLat]]) -> Route:
        with self._lock:
            net = self._network(origin, dest)
            # Giờ CPU của chính lần hỏi này, không phải giờ đồng hồ: máy đang bận thì trả lời chậm hơn, chứ không bỏ tuyến
            # tránh ngập để về ước lượng. Nhờ vậy cùng đầu vào vẫn cùng tuyến.
            deadline = time.thread_time() + self.timeout_s
            rings = tuple(tuple((float(x), float(y)) for x, y in ring) for ring in exclude)
            closed = self._closed.get((net.version, rings))
            if closed is None:
                closed = net.close(rings, self.clearance_m)
                _keep(self._closed, (net.version, rings), closed, 2)
            begin, end = net.dry_point(origin, closed), net.dry_point(dest, closed)
            if begin is None or end is None:
                raise RouteNotFoundError("điểm đi hoặc điểm đến nằm trong vùng chặn")
            if not net.has_road(origin, net.starts) or not net.has_road(dest, net.stops):
                # Không phải do vùng chặn: OpenStreetMap ở đó không có đường. Báo "không tới được" thì một P1 mất đội xe
                raise OutsideRoadDataError(
                    f"quanh điểm đi hoặc điểm đến không có đường nào trong {FAR_M:.0f} m"
                )
            tree = self._tree(net, begin, rings, closed, deadline)
            for spot in net.spots(end, closed, net.stops, self.snap_m):
                way = net.arrive(tree, spot, closed)
                if way is not None:
                    break
            else:
                raise RouteNotFoundError("các đường quanh điểm đến đều không tới được từ điểm đi")
            line = [begin, *net.trace(tree, spot, *way[1:]), end]
        coords = tuple(p for p, q in itertools.pairwise([*line, None]) if p and p != q) or (origin,)
        if len(coords) == 1:
            coords = (begin, end)
        points = np.array(coords)
        return Route(
            coords=coords,
            meters=float(_haversine(points[:-1], points[1:]).sum()),
            seconds=way[0] + spot.gap_m / OFF_ROAD_KMH * 3.6,
            source=f"local:{net.version}",
            off_road_m=spot.gap_m,
        )

    def _tree(
        self, net: RoadNetwork, origin: LatLon, rings: tuple[Any, ...], closed: _Closed, deadline: float
    ) -> _Tree:
        key = (net.version, origin, rings)
        tree = self._trees.get(key)
        if tree is None:
            starts = list(net.spots(origin, closed, net.starts, self.snap_m))
            if not starts:
                raise RouteNotFoundError("không có đường nào dùng được quanh điểm đi")
            tree = net.search(starts, closed, deadline)
            _keep(self._trees, key, tree, TREES)
        return tree


def _keep(cache: OrderedDict[Any, Any], key: Any, value: Any, size: int) -> None:
    cache[key] = value
    while len(cache) > size:
        cache.popitem(last=False)


__all__ = ["CLASSES", "OFF_ROAD_KMH", "SPEED_KMH", "LocalRoadRouter", "RoadNetwork", "pack"]
