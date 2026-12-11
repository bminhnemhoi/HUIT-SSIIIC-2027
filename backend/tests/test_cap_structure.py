"""F17 T006, T018 (AC-F17-02 phần cấu trúc, AC-F17-12): cấu trúc CAP 1.2 kiểm bằng thư viện chuẩn.

Thứ tự phần tử và danh sách giá trị cho phép lấy từ đặc tả OASIS CAP 1.2 (mục 3.2). Kiểm lược đồ XSD chính thức thuộc
T007 (test_cap_schema.py).
"""

from __future__ import annotations

import re
import xml.etree.ElementTree as ET

from cuunan.domain.enums import Channel, SenderKind
from cuunan.reports import CAP_NS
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
    return ET.fromstring(center.export_cap(commander))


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


def test_cap_radius_from_location_uncertainty(center, commander):
    """T018: bán kính circle là bán kính bất định của bước xác định vị trí, đổi ra km; không lấy bảng cố định."""
    alert = _cap(center, commander)
    by_ticket = {i.ticket_code: i for i in center.store.incidents.values() if i.ticket_code}
    areas = alert.findall(f"{Q}info/{Q}area")
    assert areas
    for area in areas:
        ticket = (area.findtext(f"{Q}areaDesc") or "").rsplit("mã ", 1)[-1]
        inc = by_ticket[ticket]
        assert inc.location.uncertainty_m is not None
        radius = float((area.findtext(f"{Q}circle") or "").split()[-1])
        assert radius == round(inc.location.uncertainty_m / 1000, 3)
