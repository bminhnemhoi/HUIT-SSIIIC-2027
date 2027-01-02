"""F17 T006, T018 (AC-F17-02 phần cấu trúc, AC-F17-12): cấu trúc CAP 1.2 kiểm bằng thư viện chuẩn.

Thứ tự phần tử và danh sách giá trị cho phép lấy từ đặc tả OASIS CAP 1.2 (mục 3.2). Kiểm lược đồ XSD chính thức thuộc
T007 (test_cap_schema.py).
"""

from __future__ import annotations

import itertools
import re
import xml.etree.ElementTree as ET

from cuunan.domain.enums import Channel, SenderKind
from cuunan.reports import CAP_NS
from tests.report_data import signed_cap
from tests.test_center_flow import MSG_A, MSG_B

Q = f"{{{CAP_NS}}}"
ALERT_ORDER = ["identifier", "sender", "sent", "status", "msgType", "source", "scope", "restriction", "addresses",
               "code", "note", "references", "incidents", "info"]  # fmt: skip
INFO_ORDER = ["language", "category", "event", "responseType", "urgency", "severity", "certainty", "audience",
              "eventCode", "effective", "onset", "expires", "senderName", "headline", "description", "instruction",
              "web", "contact", "parameter", "resource", "area"]  # fmt: skip
AREA_ORDER = ["areaDesc", "polygon", "circle", "geocode", "altitude", "ceiling"]
REQUIRED_ALERT = ["identifier", "sender", "sent", "status", "msgType", "scope"]
REQUIRED_INFO = ["category", "event", "urgency", "severity", "certainty"]
ALLOWED = {
    "status": {"Actual", "Exercise", "System", "Test", "Draft"},
    "msgType": {"Alert", "Update", "Cancel", "Ack", "Error"},
    "scope": {"Public", "Restricted", "Private"},
    "category": {
        "Geo",
        "Met",
        "Safety",
        "Security",
        "Rescue",
        "Fire",
        "Health",
        "Env",
        "Transport",
        "Infra",
        "CBRNE",
        "Other",
    },
    "responseType": {
        "Shelter",
        "Evacuate",
        "Prepare",
        "Execute",
        "Avoid",
        "Monitor",
        "Assess",
        "AllClear",
        "None",
    },
    "urgency": {"Immediate", "Expected", "Future", "Past", "Unknown"},
    "severity": {"Extreme", "Severe", "Moderate", "Minor", "Unknown"},
    "certainty": {"Observed", "Likely", "Possible", "Unlikely", "Unknown"},
}


def _local(el: ET.Element) -> str:
    assert el.tag.startswith(Q), el.tag
    return el.tag[len(Q) :]


def _in_order(children: list[str], order: list[str]) -> bool:
    positions = [order.index(c) for c in children]
    return positions == sorted(positions)


def _cap(center, commander) -> ET.Element:
    center.ingest(MSG_A, Channel.ZALO, sender_kind=SenderKind.NAN_NHAN)
    center.ingest(MSG_B, Channel.SMS)
    return ET.fromstring(signed_cap(center, commander))


def test_cap_required_elements_in_order(center, commander):
    alert = _cap(center, commander)
    assert _local(alert) == "alert"
    names = [_local(c) for c in alert]
    assert set(REQUIRED_ALERT) <= set(names)
    assert _in_order(names, ALERT_ORDER), names
    infos = alert.findall(f"{Q}info")
    assert infos
    for info in infos:
        inames = [_local(c) for c in info]
        assert set(REQUIRED_INFO) <= set(inames)
        assert _in_order(inames, INFO_ORDER), inames
        for area in info.findall(f"{Q}area"):
            anames = [_local(c) for c in area]
            assert anames[0] == "areaDesc"
            assert _in_order(anames, AREA_ORDER), anames
    for el in alert.iter():
        name = _local(el)
        if name in ALLOWED:
            assert el.text in ALLOWED[name], (name, el.text)


def test_cap_language_scope_status(center, commander):
    alert = _cap(center, commander)
    assert alert.findtext(f"{Q}scope") == "Restricted"
    assert alert.findtext(f"{Q}restriction")  # Restricted thì phải có restriction
    # CAP 1.2: thời điểm có múi giờ dạng +07:00, không dùng "Z"
    assert re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d[+-]\d\d:\d\d", alert.findtext(f"{Q}sent") or "")
    assert alert.findtext(f"{Q}status") == "Exercise"  # dữ liệu tổng hợp
    for info in alert.findall(f"{Q}info"):
        assert info.findtext(f"{Q}language") == "vi-VN"


def test_cap_never_carries_a_ticket_code(center, commander):
    """Mã phiếu mở được ``GET /api/tickets/{mã}`` và nút trả lời của người dân, nên không rời hệ thống trong tệp CAP
    (F36 data-model mục 7). Bên nhận hỏi lại bằng mã sự vụ, mã này chỉ bàn trực tra được."""
    alert = _cap(center, commander)
    codes = [i.ticket_code for i in center.store.incidents.values() if i.ticket_code]
    assert codes
    text = ET.tostring(alert, encoding="unicode")
    assert [code for code in codes if code in text] == []
    descs = [d.text or "" for d in alert.iter(f"{Q}areaDesc")]
    assert descs
    assert all(re.search(r" · sự vụ inc-[0-9a-f]+$", d) for d in descs), descs


def test_cap_radius_from_location_uncertainty(center, commander):
    """T018: bán kính circle là bán kính bất định của bước xác định vị trí, đổi ra km; không lấy bảng cố định."""
    alert = _cap(center, commander)
    areas = alert.findall(f"{Q}info/{Q}area")
    assert areas
    for area in areas:
        inc = center.store.incidents[(area.findtext(f"{Q}areaDesc") or "").rsplit("sự vụ ", 1)[-1]]
        assert inc.location.uncertainty_m is not None
        radius = float((area.findtext(f"{Q}circle") or "").split()[-1])
        assert radius == round(inc.location.uncertainty_m / 1000, 3)


def _km(lat0: float, lon0: float, lat: float, lon: float) -> float:
    """Khoảng cách trên mặt phẳng tiếp xúc (data-model mục 4), đủ chính xác cho bán kính vài km."""
    import math

    dy = (lat - lat0) * 111.32
    dx = (lon - lon0) * 111.32 * math.cos(math.radians(lat0))
    return math.hypot(dx, dy)


def test_area_has_polygon_and_circle(center, commander):
    """T019 (AC-F17-02): mỗi area có một polygon 32 đỉnh khép kín, ngoại tiếp vòng bất định, đứng trước circle."""
    import math

    alert = _cap(center, commander)
    areas = alert.findall(f"{Q}info/{Q}area")
    assert areas
    for area in areas:
        assert [_local(c) for c in area] == ["areaDesc", "polygon", "circle"]
        centre, radius = (area.findtext(f"{Q}circle") or "").split()
        lat0, lon0 = map(float, centre.split(","))
        r = float(radius)
        points = [tuple(map(float, p.split(","))) for p in (area.findtext(f"{Q}polygon") or "").split()]
        assert len(points) == 33  # 32 đỉnh, đỉnh đầu lặp ở cuối (CAP 1.2: đa giác khép kín, tối thiểu 4 cặp)
        assert points[0] == points[-1]
        vertex = r / math.cos(math.pi / 32)
        tolerance = 0.002  # tọa độ làm tròn 5 chữ số thập phân, khoảng 1 m
        for lat, lon in points[:-1]:
            assert abs(_km(lat0, lon0, lat, lon) - vertex) < tolerance
        for (a_lat, a_lon), (b_lat, b_lon) in itertools.pairwise(points):
            mid = _km(lat0, lon0, (a_lat + b_lat) / 2, (a_lon + b_lon) / 2)
            assert mid >= r - tolerance  # cạnh nằm ngoài vòng tròn: ngoại tiếp, không cắt bớt vùng bất định
