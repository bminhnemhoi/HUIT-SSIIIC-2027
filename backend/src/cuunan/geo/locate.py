"""Bước "Vị trí": từ văn bản ra ``Location`` có độ phân giải và độ tin cậy trung thực.

Thứ tự ưu tiên: tọa độ/ghim GPS → Plus Code (mã ngắn khôi phục quanh tâm xã) → đơn vị
hành chính (tâm xã). Tất định; LLM chỉ được gợi ý chuỗi địa chỉ, không tự bịa tọa độ.

Mỗi vị trí có tọa độ đều mang hai thông tin trung thực (hợp đồng C2 với web):

* ``uncertainty_m``: bán kính nơi người cần cứu có thể đang ở. Ghim GPS hay link bản đồ: 50 m (GPS điện
  thoại ngoài trời sai 5–20 m; link có thể chỉ là tâm khung bản đồ người gửi đang xem). Plus Code: 15 m
  (ô của mã 10 ký tự rộng khoảng 14 m). Tâm xã: cỡ cả xã (``OperatingArea.radius_of``), kể cả khi tin có
  số nhà hay tên thôn, vì tọa độ vẫn là tâm xã. Chưa có danh bạ cấp thôn nên chưa có bán kính cỡ thôn.
* ``in_area``: tọa độ có nằm trong địa bàn hoạt động không (``geo/area.py``).
"""

from __future__ import annotations

import re

from cuunan.domain.enums import LocationResolution as R
from cuunan.domain.models import Location
from cuunan.geo import pluscode
from cuunan.geo.admin import AdminResolver
from cuunan.geo.coords import find_coordinates
from cuunan.nlp.normalize import fold

_HAMLET = re.compile(r"\b(thon|xom|ap|khu pho|kp|to dan pho|buon|plei|lang)\s+[\w ]{2,25}", re.I)
_HOUSE_NO = re.compile(r"\b(so nha|sn|nha so)\s*\d+|\b\d+\s*/\s*\d+\b")

GPS_UNCERTAINTY_M = 50.0  # ghim GPS hoặc link bản đồ trong tin
PLUS_CODE_UNCERTAINTY_M = 15.0  # Plus Code 10 ký tự


def locate(text: str, resolver: AdminResolver, hint: str | None = None) -> Location:
    """``hint``: chuỗi địa chỉ do LLM tách (nếu có) — chỉ dùng như một nguồn thêm để giải."""
    folded = fold(text)
    admin = resolver.resolve(hint) if hint else None
    if admin is None or admin.score < 2:
        alt = resolver.resolve(text)
        if alt is not None and (admin is None or alt.score > admin.score):
            admin = alt
    base = {
        "raw_text": (hint or text)[:300],
        "commune_code": admin.ward_code if admin else None,
        "commune_name": admin.ward if admin else None,
        "province_name": admin.province if admin else None,
        "old_admin_text": admin.old_text if admin else None,
    }

    area = resolver.area

    coords = find_coordinates(text)
    if coords is not None:
        lat, lon = coords
        return Location(
            **base,
            lat=lat,
            lon=lon,
            resolution=R.TOA_DO,
            confidence=0.9,
            uncertainty_m=GPS_UNCERTAINTY_M,
            in_area=area.contains(lat, lon),
        )

    code = pluscode.find_plus_code(text)
    if code is not None:
        try:
            if pluscode.is_full(code):
                lat, lon = pluscode.decode(code)
            elif admin is not None:
                lat, lon = pluscode.recover(code, admin.lat, admin.lon)
            else:
                lat = lon = None  # mã ngắn mà không biết xã → không đoán
            if lat is not None and lon is not None:
                return Location(
                    **base,
                    lat=lat,
                    lon=lon,
                    plus_code=code,
                    resolution=R.TOA_DO,
                    confidence=0.85,
                    uncertainty_m=PLUS_CODE_UNCERTAINTY_M,
                    in_area=area.contains(lat, lon),
                )
        except ValueError:
            pass

    if admin is None or admin.score < 1:
        return Location(**base, resolution=R.KHONG_RO, confidence=0.0)

    # Có xã. Có số nhà/thôn thì độ phân giải tốt hơn, NHƯNG tọa độ vẫn là tâm xã cho tới khi
    # có gazetteer cấp thôn hoặc người trực kéo ghim — độ tin cậy phản ánh đúng điều đó.
    conf = min(0.35 + 0.1 * admin.score, 0.7)
    if _HOUSE_NO.search(folded):
        res = R.SO_NHA
    elif _HAMLET.search(folded):
        res = R.THON_TO
    else:
        res = R.XA
    if res != R.XA:
        conf = min(conf, 0.5)
    return Location(
        **base,
        lat=admin.lat,
        lon=admin.lon,
        resolution=res,
        confidence=round(conf, 2),
        uncertainty_m=round(area.radius_of(admin.ward_code)),
        in_area=area.contains(admin.lat, admin.lon),
    )
