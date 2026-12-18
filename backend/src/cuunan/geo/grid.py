"""Lưới vuông khoảng 200 m (F38 research.md R-04, R-05): chỉ mục tìm hộ gần và ô của tầng vùng im lặng.

Lưới cố định theo độ, không theo điểm gốc của dữ liệu, nên cùng một tọa độ luôn rơi vào cùng một ô ở mọi lần tính và mọi
máy. Cạnh ô theo vĩ độ là 200 m; theo kinh độ là 200 m ở vĩ độ 16° (giữa Việt Nam), nên ô ở Hà Nội hẹp hơn khoảng 4% và ô
ở Cà Mau rộng hơn khoảng 3%. Chỉ dùng thư viện chuẩn (Q4 của F38: không thêm thư viện lưới lục giác).
"""

from __future__ import annotations

import math

CELL_M = 200.0
_M_PER_DEG_LAT = 111_320.0
_REF_LAT = 16.0
DLAT = CELL_M / _M_PER_DEG_LAT
DLON = CELL_M / (_M_PER_DEG_LAT * math.cos(math.radians(_REF_LAT)))
# Cạnh ô ngắn nhất theo kinh độ trong hộp Việt Nam (vĩ 23,4°): dùng để biết cần xét bao nhiêu vòng ô kề
_MIN_EDGE_M = CELL_M * math.cos(math.radians(23.4)) / math.cos(math.radians(_REF_LAT))

Cell = tuple[int, int]


def cell_of(lat: float, lon: float) -> Cell:
    return math.floor(lat / DLAT), math.floor(lon / DLON)


def cell_id(cell: Cell) -> str:
    return f"g200:{cell[0]}:{cell[1]}"


def parse_cell_id(value: str) -> Cell | None:
    parts = value.split(":")
    if len(parts) != 3 or parts[0] != "g200":
        return None
    try:
        return int(parts[1]), int(parts[2])
    except ValueError:
        return None


def cell_center(cell: Cell) -> tuple[float, float]:
    return (cell[0] + 0.5) * DLAT, (cell[1] + 0.5) * DLON


def cells_within(lat: float, lon: float, radius_m: float) -> list[Cell]:
    """Mọi ô có thể chứa điểm cách (lat, lon) không quá ``radius_m``: ô của điểm và các vòng ô kề đủ phủ bán kính."""
    ci, cj = cell_of(lat, lon)
    k = math.ceil(radius_m / _MIN_EDGE_M) if radius_m > 0 else 0
    return [(ci + di, cj + dj) for di in range(-k, k + 1) for dj in range(-k, k + 1)]
