"""Bước "Vị trí": từ văn bản ra ``Location`` có độ phân giải và độ tin cậy trung thực.

Thứ tự ưu tiên: tọa độ/ghim GPS → Plus Code (mã ngắn khôi phục quanh tâm xã) → đơn vị
hành chính (tâm xã). Tất định; LLM chỉ được gợi ý chuỗi địa chỉ, không tự bịa tọa độ.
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

    coords = find_coordinates(text)
    if coords is not None:
        return Location(**base, lat=coords[0], lon=coords[1], resolution=R.TOA_DO, confidence=0.9)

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
                    **base, lat=lat, lon=lon, plus_code=code, resolution=R.TOA_DO, confidence=0.85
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
    return Location(**base, lat=admin.lat, lon=admin.lon, resolution=res, confidence=round(conf, 2))
