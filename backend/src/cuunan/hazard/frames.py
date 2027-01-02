"""Khung bản đồ. Khung người dùng xem được nới ra khung chuẩn, để nhiều người xem dùng chung một lượt gọi nguồn."""

from __future__ import annotations

import math
from dataclasses import dataclass

BBox = tuple[float, float, float, float]  # tây, nam, đông, bắc

# Khung hợp lệ: đất liền và Biển Đông gồm Hoàng Sa, Trường Sa
LIMIT: BBox = (100.0, 4.0, 120.0, 25.0)
NATIONAL: BBox = (102.0, 6.5, 117.5, 23.5)
# Ảnh radar chỉ được xử lý gần đất liền: ngoài khung này lớp ngập là "không quan sát"
NATIONAL_FLOOD: BBox = (102.0, 8.0, 110.0, 23.5)
AREA_MAX_SPAN = 0.5  # rộng hơn thì xem bản cả nước
_SNAP = 0.25


class BadBBoxError(ValueError):
    """Khung sai; câu lỗi dành cho người dùng."""


@dataclass(frozen=True, slots=True)
class Frame:
    bbox: BBox
    national: bool

    @property
    def key(self) -> str:
        return "ca-nuoc" if self.national else "_".join(f"{v:.2f}" for v in self.bbox)


NATIONAL_FRAME = Frame(NATIONAL, True)


def parse_bbox(raw: str) -> BBox:
    try:
        w, s, e, n = (float(v) for v in raw.split(","))
    except ValueError:
        raise BadBBoxError("bbox phải gồm 4 số: tây,nam,đông,bắc") from None
    if not all(map(math.isfinite, (w, s, e, n))) or w >= e or s >= n:
        raise BadBBoxError("bbox sai thứ tự: cần tây < đông và nam < bắc")
    if w < LIMIT[0] or s < LIMIT[1] or e > LIMIT[2] or n > LIMIT[3]:
        raise BadBBoxError("bbox phải nằm trong khung Việt Nam và Biển Đông: 100,4,120,25")
    return (w, s, e, n)


def frame_for(bbox: BBox) -> Frame:
    w, s, e, n = bbox
    if e - w > AREA_MAX_SPAN or n - s > AREA_MAX_SPAN:
        return NATIONAL_FRAME
    down, up = (lambda v: math.floor(v / _SNAP) * _SNAP), (lambda v: math.ceil(v / _SNAP) * _SNAP)
    return Frame((down(w), down(s), up(e), up(n)), False)


def lattice(bbox: BBox, step: float) -> list[tuple[float, float]]:
    """Các điểm (kinh độ, vĩ độ) cách nhau ``step`` độ, gồm cả hai mép khung."""
    w, s, e, n = bbox
    nx, ny = round((e - w) / step), round((n - s) / step)
    return [(round(w + i * step, 4), round(s + j * step, 4)) for j in range(ny + 1) for i in range(nx + 1)]
