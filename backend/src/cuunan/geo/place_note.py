"""Điểm trên bản đồ là chỗ người gặp nạn, là điểm của thôn, hay chỉ là tâm xã (F08 T050).

``resolution`` nói tin nêu tới đâu; nó không nói tọa độ đúng tới đâu. Tin ghi "thôn 2 xã Hòa Thịnh" có nhãn cấp thôn, nhưng
danh bạ chưa có điểm của thôn 2 thì tọa độ là tâm xã, cách nơi cần cứu có thể tới bảy cây số. Đội đi thực địa mà chỉ thấy
nhãn và một mã Plus Code sẽ tưởng đó là đúng chỗ. Câu ở đây nói thẳng điểm đó là gì và nhắc lại tên thôn người gửi nêu.
"""

from __future__ import annotations

from cuunan.domain.enums import LocationResolution
from cuunan.domain.models import Location

# Từ bán kính này trở lên, vị trí là suy ra từ địa danh, không phải tọa độ đo hay ghim tay (web: ESTIMATED_FROM_M)
ESTIMATED_FROM_M = 250.0


def at_commune_centre(loc: Location) -> bool:
    return loc.lat is not None and (loc.commune_centre or loc.resolution == LocationResolution.XA)


def about_vi(distance_m: float) -> str:
    if distance_m < 1_000:
        return f"khoảng {round(distance_m / 100) * 100} m"
    return f"khoảng {distance_m / 1000:.0f} km"


def place_note_vi(loc: Location, *, named: bool = True) -> str | None:
    """Câu cho người trực và đội; ``None`` khi chưa có tọa độ hoặc điểm là tọa độ đo, ghim, nhà theo sổ hộ.

    ``named=False``: bỏ tên thôn, cho người xem không được đọc lời của người gửi.
    """
    hamlet = loc.hamlet_vi if named else None
    radius = loc.uncertainty_m
    if loc.lat is None or radius is None or radius < ESTIMATED_FROM_M:
        return None
    if at_commune_centre(loc):
        commune = loc.commune_name or "xã"
        told = f" Tin nêu: {hamlet}." if hamlet else ""
        return (
            f"Điểm này là tâm {commune[0].lower()}{commune[1:]}, sai số {about_vi(radius)}, không phải chỗ người gặp nạn."
            f"{told}"
        )
    what = f"vị trí {hamlet or 'của thôn'} trên bản đồ" if loc.hamlet_vi else "vị trí ước lượng"
    return f"Điểm này là {what}, sai số {about_vi(radius)}."
