"""Máy khách dịch vụ bản đồ trực tuyến. Chỉ ``GeoService`` được tạo chúng (sau cổng chế độ + POL-007)."""

from cuunan.geo.online.goong import GoongClient, GoongError

__all__ = ["GoongClient", "GoongError"]
