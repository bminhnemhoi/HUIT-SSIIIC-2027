"""Hình học phẳng nhỏ cho lớp chặn đường (F23): chỉ thư viện chuẩn, không thêm phụ thuộc (CC-09 của F23).

Tọa độ được chiếu phẳng quanh một vĩ độ gốc (equirectangular), đơn vị mét. Sai số của phép chiếu này dưới 0,1% trong
phạm vi vài chục km quanh vĩ độ gốc, đủ cho dung sai vài mét của lớp chặn ở cỡ một tỉnh; không dùng cho khoảng cách
hàng trăm km.
"""

from __future__ import annotations

import itertools
import math

M_PER_DEG_LAT = 110_574.0
M_PER_DEG_LON_EQ = 111_320.0
_EPS = 1e-9

XY = tuple[float, float]


def project(lat: float, lon: float, lat0: float) -> XY:
    return lon * M_PER_DEG_LON_EQ * math.cos(math.radians(lat0)), lat * M_PER_DEG_LAT


def unproject(x: float, y: float, lat0: float) -> tuple[float, float]:
    """Ngược của ``project``: trả ``(vĩ độ, kinh độ)``."""
    return y / M_PER_DEG_LAT, x / (M_PER_DEG_LON_EQ * math.cos(math.radians(lat0)))


def _orient(a: XY, b: XY, c: XY) -> float:
    return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])


def _on_segment(a: XY, b: XY, p: XY) -> bool:
    return min(a[0], b[0]) - _EPS <= p[0] <= max(a[0], b[0]) + _EPS and (
        min(a[1], b[1]) - _EPS <= p[1] <= max(a[1], b[1]) + _EPS
    )


def segments_intersect(a: XY, b: XY, c: XY, d: XY) -> bool:
    """Hai đoạn có điểm chung (kể cả chạm đầu mút, chồng thẳng hàng)."""
    d1, d2, d3, d4 = _orient(c, d, a), _orient(c, d, b), _orient(a, b, c), _orient(a, b, d)
    if ((d1 > _EPS and d2 < -_EPS) or (d1 < -_EPS and d2 > _EPS)) and (
        (d3 > _EPS and d4 < -_EPS) or (d3 < -_EPS and d4 > _EPS)
    ):
        return True
    return (
        (abs(d1) <= _EPS and _on_segment(c, d, a))
        or (abs(d2) <= _EPS and _on_segment(c, d, b))
        or (abs(d3) <= _EPS and _on_segment(a, b, c))
        or (abs(d4) <= _EPS and _on_segment(a, b, d))
    )


def point_segment_distance(p: XY, a: XY, b: XY) -> float:
    dx, dy = b[0] - a[0], b[1] - a[1]
    length2 = dx * dx + dy * dy
    if length2 == 0:
        return math.hypot(p[0] - a[0], p[1] - a[1])
    t = max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / length2))
    return math.hypot(p[0] - (a[0] + t * dx), p[1] - (a[1] + t * dy))


def segment_distance(a: XY, b: XY, c: XY, d: XY) -> float:
    if segments_intersect(a, b, c, d):
        return 0.0
    return min(
        point_segment_distance(a, c, d),
        point_segment_distance(b, c, d),
        point_segment_distance(c, a, b),
        point_segment_distance(d, a, b),
    )


def point_in_ring(p: XY, ring: list[XY]) -> bool:
    """Tia ngang (ring khép kín: điểm cuối bằng điểm đầu). Điểm nằm đúng trên mép có thể ra một trong hai phía; nơi
    gọi tự xử lý mép bằng khoảng cách."""
    inside = False
    for (x1, y1), (x2, y2) in itertools.pairwise(ring):
        if (y1 > p[1]) != (y2 > p[1]):
            x_cross = x1 + (p[1] - y1) * (x2 - x1) / (y2 - y1)
            if p[0] < x_cross:
                inside = not inside
    return inside


def ring_self_intersects(ring: list[XY]) -> bool:
    """Hai cạnh không kề nhau của vòng khép kín có điểm chung.

    Quét cạnh theo hoành độ: hai cạnh có khung bao rời nhau thì không cắt, nên không xét. Vùng ngập thật có vòng hàng
    nghìn đỉnh, xét mọi cặp cạnh thì mất nhiều giây."""
    edges = list(itertools.pairwise(ring))
    n = len(edges)
    box = [(min(a[0], b[0]), max(a[0], b[0]), min(a[1], b[1]), max(a[1], b[1])) for a, b in edges]
    order = sorted(range(n), key=lambda k: box[k][0])
    for at, i in enumerate(order):
        _, right, low, high = box[i]
        for k in range(at + 1, n):
            j = order[k]
            if box[j][0] > right + _EPS:
                break
            if box[j][2] > high + _EPS or box[j][3] < low - _EPS:
                continue
            if abs(i - j) in {1, n - 1}:  # cạnh kề nhau chung một đỉnh
                continue
            if segments_intersect(*edges[i], *edges[j]):
                return True
    return False


__all__ = [
    "XY",
    "point_in_ring",
    "point_segment_distance",
    "project",
    "ring_self_intersects",
    "segment_distance",
    "segments_intersect",
    "unproject",
]
