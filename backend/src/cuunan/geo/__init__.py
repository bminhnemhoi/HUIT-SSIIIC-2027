"""Công cụ vị trí: địa giới cũ → mới, Plus Code, tọa độ, vùng ngập."""

from cuunan.geo import offline_guard  # noqa: F401  # chặn định vị trực tuyến ẩn trong vietnamadminunits
from cuunan.geo.admin import AdminMatch, AdminResolver, get_resolver
from cuunan.geo.coords import FloodLayer, find_coordinates, haversine_m
from cuunan.geo.locate import locate

__all__ = [
    "AdminMatch",
    "AdminResolver",
    "FloodLayer",
    "find_coordinates",
    "get_resolver",
    "haversine_m",
    "locate",
]
