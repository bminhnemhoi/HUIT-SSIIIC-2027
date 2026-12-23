"""Bán kính bất định và cờ "chính xác" của một vị trí (F08 T016, research R-04, data-model mục 3).

Độ phân giải nói người dân MÔ TẢ chỗ ở kỹ đến đâu, không nói tọa độ đúng đến đâu: "số nhà 12" vẫn mang tọa độ tâm
xã, còn vị trí thiết bị mang nhãn ``toa_do`` có thể sai tới 5 km. Mọi nơi so khoảng cách phải hỏi hai hàm này thay vì
đọc ``resolution``. Hàm thuần, không đọc mạng.
"""

from __future__ import annotations

from cuunan.domain.enums import LocationResolution
from cuunan.domain.models import Location

# Dùng khi vị trí không ghi bán kính (dữ liệu lưu trước khi có ``Location.uncertainty_m``)
POINT_UNCERTAINTY_M = 100.0  # [Mục tiêu] ghim GPS, link bản đồ
CENTROID_UNCERTAINTY_FLOOR_M = 3000.0  # [Mục tiêu] tọa độ là tâm xã


def uncertainty_m(loc: Location) -> float | None:
    """Bán kính (m) nơi người cần cứu có thể đang ở; ``None`` khi không có tọa độ."""
    if loc.lat is None:
        return None
    if loc.uncertainty_m is not None:
        return loc.uncertainty_m
    return (
        POINT_UNCERTAINTY_M if loc.resolution == LocationResolution.TOA_DO else CENTROID_UNCERTAINTY_FLOOR_M
    )


def is_precise(loc: Location, radius_m: float) -> bool:
    """Tọa độ là một điểm thật và sai số không quá ``radius_m``. Tâm xã không bao giờ chính xác (AC-F08-17)."""
    if loc.resolution != LocationResolution.TOA_DO:
        return False
    metres = uncertainty_m(loc)
    return metres is not None and metres <= radius_m
