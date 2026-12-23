"""Bước "Vị trí": từ văn bản ra ``Location`` có độ phân giải và độ tin cậy trung thực.

Thứ tự ưu tiên: tọa độ hay ghim GPS trong tin → Plus Code trong tin (mã ngắn khôi phục quanh tâm xã) → vị trí
gửi kèm tin → đơn vị hành chính (tâm xã). Tất định; LLM chỉ được gợi ý chuỗi địa chỉ, không tự bịa tọa độ.

Mỗi vị trí có tọa độ đều mang hai thông tin trung thực (hợp đồng C2 với web):

* ``uncertainty_m``: bán kính nơi người cần cứu có thể đang ở. Ghim GPS hay link bản đồ: 50 m (GPS điện
  thoại ngoài trời sai 5–20 m; link có thể chỉ là tâm khung bản đồ người gửi đang xem). Plus Code: nửa
  đường chéo ô của mã, tối thiểu 15 m (mã 10 ký tự có ô rộng khoảng 14 m). Tâm xã: cỡ cả xã
  (``OperatingArea.radius_of``), kể cả khi tin có số nhà hay tên thôn, vì tọa độ vẫn là tâm xã. Chưa có
  danh bạ cấp thôn nên chưa có bán kính cỡ thôn.
* ``in_area``: tọa độ có nằm trong địa bàn hoạt động không (``geo/area.py``).

Mã Plus Code ngắn chỉ có nghĩa quanh một điểm tham chiếu, ở đây là tâm xã nêu trong cùng tin. Google Maps
chỉ bỏ 4 ký tự đầu khi địa danh tham chiếu cách tâm ô dưới 0,3° (đặc tả OLC, hàm ``shorten``), tức
khoảng 33 km. Vì vậy điểm khôi phục được phải nằm trong tầm của xã đó: tối đa 3 lần bán kính cỡ xã, ít
nhất 5 km, không quá 33 km. Hệ số 3 vì xã không tròn, và vì tâm dùng có thể là tâm xã CŨ: trên 286 xã cũ
của Đắk Lắk mới, tâm xã cũ cách tâm xã mới tới 1,31 lần bán kính ở phân vị 95. Xa hơn thì mã và tên xã
mâu thuẫn: không dùng tọa độ của mã, giữ vị trí cấp xã và hạ độ tin cậy để người trực gọi lại. Mã chỉ còn
2 ký tự trước dấu + có cửa sổ khôi phục ±0,025° (khoảng 2,7 km), hẹp hơn tầm một xã, nên tâm xã không
phân định được ô nào; mã như vậy (kể cả số như "25+") không được dùng làm tọa độ.
"""

from __future__ import annotations

import math
import re

from cuunan.domain.enums import LocationResolution as R
from cuunan.domain.models import Location, ReportedLocation, in_vietnam
from cuunan.geo import pluscode
from cuunan.geo.admin import AdminMatch, AdminResolver
from cuunan.geo.area import OperatingArea
from cuunan.geo.coords import find_coordinates, haversine_m
from cuunan.nlp.hamlet import HamletToken, hamlet_tokens
from cuunan.nlp.normalize import fold

_HOUSE_NO = re.compile(r"\b(so nha|sn|nha so)\s*\d+|\b\d+\s*/\s*\d+\b")

GPS_UNCERTAINTY_M = 50.0  # ghim GPS hoặc link bản đồ trong tin
PLUS_CODE_MIN_UNCERTAINTY_M = 15.0  # Plus Code 10 ký tự trở lên
# Tầm của một xã khi kiểm mã Plus Code ngắn (xem docstring của module)
SHORT_CODE_RADIUS_FACTOR = 3.0
SHORT_CODE_MIN_M = 5_000.0
SHORT_CODE_MAX_M = 33_000.0
PLUS_CODE_CONFLICT_CONFIDENCE = 0.3  # mã chỉ ra chỗ ngoài xã người dân nêu
_M_PER_DEG = 111_320.0
# Vị trí người dân gửi kèm tin có độ chính xác kém hơn mức này thì không dùng: vòng như vậy rộng hơn cả một xã, tâm xã
# theo lời người dân đáng tin hơn (bằng trần của ``Location.accuracy_m``).
MAX_DEVICE_ACCURACY_M = 5000
MIN_COMMUNE_SCORE = 1.0  # điểm bằng chứng tối thiểu của bộ giải để coi là người dân đã nêu xã


def locate(
    text: str, resolver: AdminResolver, hint: str | None = None, *, reported: ReportedLocation | None = None
) -> Location:
    """``hint``: chuỗi địa chỉ do LLM tách (nếu có) — chỉ dùng như một nguồn thêm để giải.

    ``reported``: vị trí người dân gửi kèm tin (ghim hay vị trí thiết bị, F05). Đứng sau tọa độ và Plus Code người
    gửi ghi trong tin, vì đó là chỗ người gửi chỉ rõ cần cứu; đứng trước tâm xã. Bán kính bất định là độ chính xác
    thiết bị báo (F08 AC-F08-25), không có thì như ghim GPS. Xã vẫn theo lời người dân cho tới khi có lớp ranh giới
    (F08 T027).
    """
    folded = fold(text)
    admin = resolver.resolve(hint) if hint else None
    if admin is None or admin.score < 2:
        alt = resolver.resolve(text)
        if alt is not None and (admin is None or alt.score > admin.score):
            admin = alt
    if admin is not None and admin.score < MIN_COMMUNE_SCORE:
        admin = None  # chỉ trùng tên với huyện hay tỉnh: người dân chưa nêu xã, không được gắn xã ở nhánh nào (T036)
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
            plus_code=pluscode.encode(lat, lon),  # F08: đội đọc được qua điện thoại, không cần tọa độ dài
            resolution=R.TOA_DO,
            confidence=0.9,
            uncertainty_m=GPS_UNCERTAINTY_M,
            in_area=area.contains(lat, lon),
        )

    code = pluscode.find_plus_code(text)
    conflict = False
    if code is not None:
        point, conflict = _plus_code_point(code, admin, area)
        if point is not None:
            lat, lon = point
            return Location(
                **base,
                lat=lat,
                lon=lon,
                plus_code=pluscode.expand(code, lat, lon),  # mã ngắn chỉ có nghĩa khi đi kèm tên xã
                resolution=R.TOA_DO,
                confidence=0.85,
                uncertainty_m=_cell_radius_m(code, lat),
                in_area=area.contains(lat, lon),
            )

    if reported is not None and _usable_report(reported):
        accuracy = max(1, round(reported.accuracy_m)) if reported.accuracy_m is not None else None
        return Location(
            **base,
            lat=reported.lat,
            lon=reported.lon,
            plus_code=pluscode.encode(reported.lat, reported.lon),
            resolution=R.TOA_DO,
            confidence=0.9,
            uncertainty_m=float(accuracy) if accuracy is not None else GPS_UNCERTAINTY_M,
            in_area=area.contains(reported.lat, reported.lon),
            accuracy_m=accuracy,
        )

    if admin is None:
        return Location(**base, resolution=R.KHONG_RO, confidence=0.0)

    # Có xã. Có số nhà/thôn thì độ phân giải tốt hơn, NHƯNG tọa độ vẫn là tâm xã cho tới khi
    # có gazetteer cấp thôn hoặc người trực kéo ghim — độ tin cậy phản ánh đúng điều đó.
    conf = min(0.35 + 0.1 * admin.score, 0.7)
    if _HOUSE_NO.search(folded):
        res = R.SO_NHA
    elif hamlets_in(text, resolver):
        res = R.THON_TO
    else:
        res = R.XA
    if res != R.XA:
        conf = min(conf, 0.5)
    if conflict:
        conf = min(conf, PLUS_CODE_CONFLICT_CONFIDENCE)
    return Location(
        **base,
        lat=admin.lat,
        lon=admin.lon,
        resolution=res,
        confidence=round(conf, 2),
        uncertainty_m=round(area.radius_of(admin.ward_code)),
        in_area=area.contains(admin.lat, admin.lon),
    )


def hamlets_in(text: str, resolver: AdminResolver) -> list[HamletToken]:
    """Thôn, buôn, khu phố người gửi nêu; "Buôn Ma Thuột", xã "Buôn Triết" là đơn vị hành chính, không phải buôn."""
    found = hamlet_tokens(text, max_tokens=4)
    return [h for h in found if h.key not in resolver.admin_names]


def _usable_report(rep: ReportedLocation) -> bool:
    """Trong lãnh thổ và đủ chính xác (dưới 1 m làm tròn lên 1 m)."""
    if not in_vietnam(rep.lat, rep.lon):
        return False
    return rep.accuracy_m is None or round(rep.accuracy_m) <= MAX_DEVICE_ACCURACY_M


def _plus_code_point(
    code: str, admin: AdminMatch | None, area: OperatingArea
) -> tuple[tuple[float, float] | None, bool]:
    """(điểm, mâu thuẫn). Điểm là None khi không dùng được mã; mâu thuẫn khi mã chỉ ra chỗ ngoài xã."""
    try:
        if pluscode.is_full(code):
            point = pluscode.decode(code)
            return (point if in_vietnam(*point) else None), False  # như tọa độ ngoài lãnh thổ: bỏ qua
        if admin is None:
            return None, False  # mã ngắn mà không biết xã → không đoán
        reach = SHORT_CODE_RADIUS_FACTOR * area.radius_of(admin.ward_code)
        limit = min(max(reach, SHORT_CODE_MIN_M), SHORT_CODE_MAX_M)
        window = pluscode.recovery_half_window_deg(code) * _M_PER_DEG * math.cos(math.radians(admin.lat))
        if window <= limit:
            return None, False  # mã quá ngắn: tâm xã không phân định được ô nào
        lat, lon = pluscode.recover(code, admin.lat, admin.lon)
    except ValueError:  # ký tự ngoài bảng mã
        return None, False
    if haversine_m(lat, lon, admin.lat, admin.lon) > limit:
        return None, True
    return (lat, lon), False


def _cell_radius_m(code: str, lat: float) -> float:
    """Nửa đường chéo ô của mã (m), tối thiểu ``PLUS_CODE_MIN_UNCERTAINTY_M``."""
    d_lat, d_lon = pluscode.cell_size_deg(code)
    half = math.hypot(d_lat * _M_PER_DEG, d_lon * _M_PER_DEG * math.cos(math.radians(lat))) / 2
    return round(max(half, PLUS_CODE_MIN_UNCERTAINTY_M))
