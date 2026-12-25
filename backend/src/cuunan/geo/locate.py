"""Bước "Vị trí": từ văn bản ra ``Location`` có độ phân giải và độ tin cậy trung thực.

Thứ tự ưu tiên: tọa độ hay ghim GPS trong tin → Plus Code trong tin (mã ngắn khôi phục quanh tâm xã) → vị trí
gửi kèm tin → thôn có tên trong danh bạ → đơn vị hành chính (tâm xã). Tất định; LLM chỉ được gợi ý chuỗi địa chỉ, không tự bịa tọa độ.

Mỗi vị trí có tọa độ đều mang hai thông tin trung thực (hợp đồng C2 với web):

* ``uncertainty_m``: bán kính nơi người cần cứu có thể đang ở. Ghim GPS hay link bản đồ: 50 m (GPS điện
  thoại ngoài trời sai 5–20 m; link có thể chỉ là tâm khung bản đồ người gửi đang xem). Plus Code: nửa
  đường chéo ô của mã, tối thiểu 15 m (mã 10 ký tự có ô rộng khoảng 14 m). Tâm xã: cỡ cả xã
  (``OperatingArea.radius_of``), kể cả khi tin có số nhà hay tên thôn mà danh bạ không có, vì tọa độ vẫn là
  tâm xã. Thôn có tên trong danh bạ: ``HAMLET_RADIUS_M`` quanh điểm thôn (``geo/hamlets.py``).
* ``in_area``: tọa độ có nằm trong địa bàn hoạt động không (``geo/area.py``).

``doubt_vi`` là câu báo người trực khi vị trí còn điều chưa chắc: tin nêu một xã mà tọa độ ở xa xã đó, hoặc xã cũ người
gửi nêu nay đã chia cho nhiều xã mới. Câu báo nói rõ các nơi có thể và điều cần hỏi.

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
from dataclasses import dataclass

from cuunan.domain.enums import LocationResolution as R
from cuunan.domain.models import DOUBT_MAX_CHARS, Location, ReportedLocation, in_vietnam
from cuunan.geo import pluscode
from cuunan.geo.admin import AdminMatch, AdminResolver
from cuunan.geo.area import OperatingArea
from cuunan.geo.boundaries import Commune
from cuunan.geo.coords import find_coordinates, haversine_m
from cuunan.geo.hamlets import HAMLET_RADIUS_M, Hamlet
from cuunan.geo.two_places import two_commune_note
from cuunan.nlp.hamlet import HamletToken, hamlet_tokens
from cuunan.nlp.normalize import fold

_HOUSE_NO = re.compile(r"\b(so nha|sn|nha so)\s*\d+|\b\d+\s*/\s*\d+\b")

GPS_UNCERTAINTY_M = 50.0  # ghim GPS hoặc link bản đồ trong tin
PLUS_CODE_MIN_UNCERTAINTY_M = 15.0  # Plus Code 10 ký tự trở lên
# Tầm của một xã khi kiểm mã Plus Code ngắn (xem docstring của module)
SHORT_CODE_RADIUS_FACTOR = 3.0
SHORT_CODE_MIN_M = 5_000.0
SHORT_CODE_MAX_M = 33_000.0
# Tọa độ cách xã người gửi nêu hơn mức này là mâu thuẫn. Trên 7.720 địa chỉ thật ở 10 tỉnh phát triển, địa chỉ đúng vẫn bị
# báo nhầm 1,0% ở 2 km và 1,9% ở 1 km, vì xã cũ bị chia cho nhiều xã mới và vì người ở sát ranh nêu xã bên cạnh
# (``eval/geo/README.md``).
CONFLICT_M = 2_000.0
# Vòng bất định rộng hơn mức này thì điểm không cho biết xã: trên nhà thật ở Đắk Lắk, xã của tâm vòng đúng 90% khi máy
# sai 1 km và 70% khi sai 3 km.
POINT_NAMES_COMMUNE_M = 1_000.0
CONFLICT_CONFIDENCE = 0.5  # tọa độ người gửi tự ghi, trái với xã trong cùng tin
SPLIT_CONFIDENCE = 0.5  # xã cũ đã bị chia, chưa biết phần nào
UNPLACED_CONFIDENCE = 0.3  # phải bỏ tọa độ hoặc mã, chỉ còn biết xã
_M_PER_DEG = 111_320.0
# Vị trí người dân gửi kèm tin có độ chính xác kém hơn mức này thì không dùng: vòng như vậy rộng hơn cả một xã, tâm xã
# theo lời người dân đáng tin hơn (bằng trần của ``Location.accuracy_m``).
MAX_DEVICE_ACCURACY_M = 5000
MIN_COMMUNE_SCORE = 1.0  # điểm bằng chứng tối thiểu của bộ giải để coi là người dân đã nêu xã


@dataclass(frozen=True, slots=True)
class _Point:
    """Một tọa độ thật (không phải tâm xã) cùng độ bất định của nguồn đã cho ra nó."""

    lat: float
    lon: float
    uncertainty_m: float
    confidence: float = 0.9
    plus_code: str | None = None  # mã người gửi ghi; không có thì sinh từ tọa độ
    accuracy_m: int | None = None  # chỉ có khi thiết bị báo


def locate(
    text: str, resolver: AdminResolver, hint: str | None = None, *, reported: ReportedLocation | None = None
) -> Location:
    """``hint``: chuỗi địa chỉ do LLM tách (nếu có) — chỉ dùng như một nguồn thêm để giải.

    ``reported``: vị trí người dân gửi kèm tin (ghim hay vị trí thiết bị, F05). Đứng sau tọa độ và Plus Code người
    gửi ghi trong tin, vì đó là chỗ người gửi chỉ rõ cần cứu; đứng trước tâm xã. Bán kính bất định là độ chính xác
    thiết bị báo (F08 AC-F08-25), không có thì như ghim GPS.

    Xã của một tọa độ là xã người gửi nêu khi vòng bất định còn chạm xã đó, ngoài ra là xã chứa điểm theo ranh giới chính
    thức (FR-015). Tin nêu một xã ở xa thì ``doubt_vi`` nói rõ để người trực gọi lại: tọa độ hay ghim người gửi tự chọn
    vẫn được giữ; vị trí của chiếc điện thoại thì không, vì người báo hộ thường ở xa nơi cần cứu.
    """
    raw = (hint or text)[:300]
    area = resolver.area
    stated = _stated_commune(text, hint, resolver)

    point, conflict = _written_point(text, stated, area)
    if point is None and reported is not None and _usable_report(reported):
        sent = _reported_point(reported)
        named = _named_commune(sent, stated, area)
        if named is not None and _conflicts(named.off_m, sent) and reported.source == "device":
            conflict = (
                f"Máy gửi tin ở {_place_name(sent, area)}, cách {named.commune.name} (xã nêu trong tin)"
                f" {_about_km(named.off_m)}: tạm lấy xã trong tin, gọi lại để hỏi chỗ cần cứu."
            )
        else:
            point = sent
    if point is not None:
        return _at_point(point, raw, stated, area)
    note = two_commune_note(text, stated, resolver)
    if stated is None:
        return Location(raw_text=raw, resolution=R.KHONG_RO, confidence=0.0, doubt_vi=note)
    found = _at_commune(text, raw, stated, resolver, conflict)
    if note is None:
        return found
    said = f"{found.doubt_vi} {note}" if found.doubt_vi else note
    return found.model_copy(
        update={
            "doubt_vi": said[:DOUBT_MAX_CHARS],
            "confidence": min(found.confidence, SPLIT_CONFIDENCE),
        }
    )


def _stated_commune(text: str, hint: str | None, resolver: AdminResolver) -> AdminMatch | None:
    """Xã người gửi nêu, từ chuỗi địa chỉ gợi ý rồi tới cả tin."""
    admin = resolver.resolve(hint) if hint else None
    if admin is None or admin.score < 2:
        alt = resolver.resolve(text)
        if alt is not None and (admin is None or alt.score > admin.score):
            admin = alt
    # Chỉ trùng tên với huyện hay tỉnh: người dân chưa nêu xã, không được gắn xã ở nhánh nào (T036)
    return admin if admin is not None and admin.score >= MIN_COMMUNE_SCORE else None


def _written_point(
    text: str, stated: AdminMatch | None, area: OperatingArea
) -> tuple[_Point | None, str | None]:
    """Tọa độ hoặc Plus Code ghi trong tin. Vế thứ hai là câu báo khi phải bỏ mã vì nó chỉ ra chỗ ngoài xã."""
    coords = find_coordinates(text)
    if coords is not None:
        return _Point(*coords, GPS_UNCERTAINTY_M), None
    code = pluscode.find_plus_code(text)
    if code is None:
        return None, None
    found, outside = _plus_code_point(code, stated, area)
    if found is not None:
        # mã ngắn chỉ có nghĩa khi đi kèm tên xã, nên lưu mã đầy đủ
        full = pluscode.expand(code, *found)
        return _Point(*found, _cell_radius_m(code, found[0]), 0.85, full), None
    if outside and stated is not None:
        return (
            None,
            f"Mã Plus Code trong tin chỉ ra chỗ ngoài tầm {stated.ward}: không dùng mã, gọi lại hỏi vị trí.",
        )
    return None, None


def _reported_point(reported: ReportedLocation) -> _Point:
    accuracy = max(1, round(reported.accuracy_m)) if reported.accuracy_m is not None else None
    radius = float(accuracy) if accuracy is not None else GPS_UNCERTAINTY_M
    return _Point(reported.lat, reported.lon, radius, accuracy_m=accuracy)


@dataclass(frozen=True, slots=True)
class _Named:
    """Xã người gửi nêu, và khoảng cách (m) từ tọa độ tới xã đó."""

    commune: Commune
    off_m: float


def _named_commune(point: _Point, stated: AdminMatch | None, area: OperatingArea) -> _Named | None:
    """Xã cũ bị chia, hay tên xã có ở hai nơi, thì lấy nơi gần tọa độ nhất. ``None`` khi tin không nêu xã hoặc chưa có
    ranh giới xã đó."""
    if stated is None or area.communes is None:
        return None
    places = (stated,) if stated.twin is None else (stated, stated.twin)
    codes = [code for m in places for code in (m.ward_code, *(c for c, _ in m.also))]
    known = [c for code in codes if (c := area.communes.get(code)) is not None]
    distances = [_Named(c, c.distance_m(point.lat, point.lon)) for c in known]
    return min(distances, key=lambda n: n.off_m, default=None)


def _conflicts(off_m: float, point: _Point) -> bool:
    return off_m > max(CONFLICT_M, point.uncertainty_m)


def _at_point(point: _Point, raw: str, stated: AdminMatch | None, area: OperatingArea) -> Location:
    named = _named_commune(point, stated, area)
    # Vòng sai số còn chạm xã người gửi nêu thì giữ xã đó: tâm vòng rơi sang xã bên chưa phải bằng chứng.
    if named is not None and named.off_m <= point.uncertainty_m:
        found = named.commune
    elif point.uncertainty_m <= POINT_NAMES_COMMUNE_M:
        found = area.commune_at(point.lat, point.lon)
    else:
        found = None
    if found is not None:
        commune = (found.code, found.name, found.province)
    elif stated is not None:  # cũng là ca ngoài khơi, ngoài địa bàn, hoặc chưa có lớp ranh giới
        commune = (stated.ward_code, stated.ward, stated.province)
    else:
        commune = (None, None, None)
    conflict = None
    if named is not None and _conflicts(named.off_m, point):
        conflict = (
            f"Tin nêu {named.commune.name} nhưng tọa độ gửi kèm ở {_place_name(point, area)}, cách"
            f" {_about_km(named.off_m)}: gọi lại xác minh trước khi điều đội."
        )
    return Location(
        raw_text=raw,
        lat=point.lat,
        lon=point.lon,
        plus_code=point.plus_code or pluscode.encode(point.lat, point.lon),  # đội đọc được qua điện thoại
        commune_code=commune[0],
        commune_name=commune[1],
        province_name=commune[2],
        old_admin_text=_old_text_of(commune[0], stated),
        resolution=R.TOA_DO,
        confidence=point.confidence if conflict is None else CONFLICT_CONFIDENCE,
        uncertainty_m=point.uncertainty_m,
        in_area=area.contains(point.lat, point.lon),
        accuracy_m=point.accuracy_m,
        doubt_vi=conflict,
    )


def _old_text_of(commune_code: str | None, stated: AdminMatch | None) -> str | None:
    """Tên cũ người gửi dùng, nếu nó đúng là của xã đã chọn."""
    if stated is None:
        return None
    if stated.ward_code == commune_code:
        return stated.old_text
    return _old_text_of(commune_code, stated.twin)


def _at_commune(
    text: str, raw: str, stated: AdminMatch, resolver: AdminResolver, conflict: str | None
) -> Location:
    """Biết xã, chưa có tọa độ. Danh bạ có đúng một thôn mang tên trong tin thì lấy điểm thôn đó; không thì tọa độ là tâm
    xã dù tin có số nhà hay tên thôn, và độ tin cậy cùng bán kính phản ánh đúng điều đó."""
    codes = (stated.ward_code, *(code for code, _ in stated.also))
    hamlets = resolver.area.hamlets.find(text, codes) if resolver.area.hamlets is not None else []
    named = hamlets_in(text, resolver)
    if len(hamlets) == 1:
        return _at_hamlet(hamlets[0], raw, stated, resolver.area, conflict, named)
    if _HOUSE_NO.search(fold(text)):
        resolution = R.SO_NHA
    elif named:
        resolution = R.THON_TO
    else:
        resolution = R.XA
    confidence = min(0.35 + 0.1 * stated.score, 0.7 if resolution == R.XA else 0.5)
    if stated.also or stated.twin is not None:
        confidence = min(confidence, SPLIT_CONFIDENCE)
    if conflict is not None:
        confidence = min(confidence, UNPLACED_CONFIDENCE)
    doubts = [d for d in (conflict, _twin_note(stated), _split_note(stated)) if d is not None]
    return Location(
        raw_text=raw,
        lat=stated.lat,
        lon=stated.lon,
        commune_code=stated.ward_code,
        commune_name=stated.ward,
        province_name=stated.province,
        old_admin_text=stated.old_text,
        resolution=resolution,
        confidence=round(confidence, 2),
        uncertainty_m=round(resolver.area.radius_of(stated.ward_code)),
        in_area=resolver.area.contains(stated.lat, stated.lon),
        doubt_vi=" ".join(doubts)[:DOUBT_MAX_CHARS] or None,
        hamlet_vi=_hamlets_vi([f"{h.marker} {h.name}" for h in named]),
        commune_centre=True,
    )


def _at_hamlet(
    hamlet: Hamlet,
    raw: str,
    stated: AdminMatch,
    area: OperatingArea,
    conflict: str | None,
    named: list[HamletToken],
) -> Location:
    """Điểm của thôn có tên. Xã cũ bị chia thì xã là phần chứa thôn, và câu báo vẫn nêu cả hai phần."""
    names = {stated.ward_code: stated.ward, **dict(stated.also)}
    confidence = min(0.35 + 0.1 * stated.score, 0.7)
    split = _split_note(stated, names[hamlet.commune_code]) if stated.also else None
    twin = _twin_note(stated)
    if split is not None or twin is not None:
        confidence = min(confidence, SPLIT_CONFIDENCE)
    if conflict is not None:
        confidence = min(confidence, UNPLACED_CONFIDENCE)
    return Location(
        raw_text=raw,
        lat=hamlet.lat,
        lon=hamlet.lon,
        commune_code=hamlet.commune_code,
        commune_name=names[hamlet.commune_code],
        province_name=stated.province,
        old_admin_text=stated.old_text,
        resolution=R.THON_TO,
        confidence=round(confidence, 2),
        uncertainty_m=HAMLET_RADIUS_M,
        in_area=area.contains(hamlet.lat, hamlet.lon),
        doubt_vi=" ".join(d for d in (conflict, twin, split) if d is not None)[:DOUBT_MAX_CHARS] or None,
        # danh bạ có khi chỉ ghi "Mỹ Điền": lấy từ chỉ loại người gửi dùng ("thôn", "xóm")
        hamlet_vi=_hamlets_vi([f"{h.marker} {hamlet.name}" for h in named if h.matches(hamlet.name)])
        or hamlet.name[:80],
    )


def _hamlets_vi(names: list[str]) -> str | None:
    """Viết thường từ chỉ loại ("thôn 2"); tin nêu nhiều thôn thì giữ đủ, theo thứ tự người gửi viết."""
    return ", ".join(dict.fromkeys(n[:1].lower() + n[1:] for n in names if n))[:80] or None


def _twin_note(stated: AdminMatch) -> str | None:
    """Tên xã có ở hai nơi, mà xã đang lấy chỉ hơn nhờ địa bàn ưu tiên: người trực phải thấy nơi kia."""
    if stated.twin is None:
        return None

    def place(m: AdminMatch) -> str:
        return f"{', '.join(m.old_text.split(', ')[:2])} cũ, nay là {m.ward}" if m.old_text else m.ward

    return f"Hai nơi cùng tên: {place(stated)}; và {place(stated.twin)}. Đang lấy nơi đầu theo địa bàn trực: hỏi huyện cũ."


def _split_note(stated: AdminMatch, by_hamlet: str | None = None) -> str | None:
    if not stated.also or stated.old_text is None:
        return None
    old_ward = stated.old_text.split(",")[0]
    names = " và ".join((stated.ward, *(name for _, name in stated.also)))
    if by_hamlet is not None:
        return f"{old_ward} cũ nay chia cho {names}: theo tên thôn thì là {by_hamlet}."
    return f"{old_ward} cũ nay chia cho {names}: hỏi tên thôn để biết xã nào."


def _place_name(point: _Point, area: OperatingArea) -> str:
    if (own := area.commune_at(point.lat, point.lon)) is not None:
        return own.name
    if (other := area.neighbour_at(point.lat, point.lon)) is not None:
        return f"{other.name}, {other.province}"
    return "ngoài ranh giới tỉnh"


def _about_km(distance_m: float) -> str:
    return f"khoảng {distance_m / 1000:.0f} km" if distance_m < 100_000 else "hơn 100 km"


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
