"""Xuất cảnh báo theo chuẩn OASIS CAP 1.2 (Common Alerting Protocol).

Dùng để trao đổi tình hình với cấp trên/hệ thống khác theo chuẩn mở thay vì định dạng riêng.
Phạm vi ``Restricted`` (chỉ cơ quan chỉ huy), không phải cảnh báo công cộng. Một ``<area>``
cho mỗi sự vụ P1/P2 đang mở có tọa độ trong địa bàn. Bán kính vòng tròn là bán kính bất định trung
thực của vị trí (``Location.uncertainty_m``); vị trí cũ chưa có số này thì tra theo độ phân giải. Tọa
độ ngoài địa bàn chưa được xác minh nên không đưa vào cảnh báo của địa bàn.
Đặc tả: https://docs.oasis-open.org/emergency/cap/v1.2/CAP-v1.2-os.html
"""

from __future__ import annotations

import xml.etree.ElementTree as ET
from datetime import datetime

from cuunan.domain.enums import IncidentState, LocationResolution, Priority
from cuunan.domain.models import Incident

CAP_NS = "urn:oasis:names:tc:emergency:cap:1.2"
_RADIUS_KM = {
    LocationResolution.TOA_DO: 0.1,
    LocationResolution.SO_NHA: 0.2,
    LocationResolution.THON_TO: 1.0,
    LocationResolution.XA: 3.0,
}
_OPEN = set(IncidentState) - {IncidentState.RESOLVED, IncidentState.REJECTED}


def _radius_km(i: Incident) -> float:
    if i.location.uncertainty_m is not None:
        return round(i.location.uncertainty_m / 1000, 3)
    return _RADIUS_KM.get(i.location.resolution, 3.0)


def _ts(dt: datetime) -> str:
    return dt.isoformat(timespec="seconds")  # CAP yêu cầu dạng 2002-05-24T16:49:00-07:00


def cap_incidents(incidents: list[Incident]) -> list[Incident]:
    """Sự vụ đưa vào cảnh báo (mỗi sự vụ một ``<area>``): P1/P2 đang mở, có tọa độ trong địa bàn."""
    return [
        i
        for i in incidents
        if i.state in _OPEN
        and i.triage
        and i.triage.category in {Priority.P1, Priority.P2}
        and i.location.lat is not None
        and i.location.in_area is not False
    ]


def build_cap(
    incidents: list[Incident],
    *,
    sender: str,
    identifier: str,
    now: datetime,
    area_name: str,
    status: str = "Exercise",
) -> str:
    """``status`` theo CAP 1.2: Actual | Exercise | System | Test | Draft. Demo, diễn tập: Exercise."""
    if status not in {"Actual", "Exercise", "System", "Test", "Draft"}:
        raise ValueError(f"CAP status không hợp lệ: {status}")
    ET.register_namespace("", CAP_NS)
    q = lambda tag: f"{{{CAP_NS}}}{tag}"  # noqa: E731
    alert = ET.Element(q("alert"))
    for tag, text in (
        ("identifier", identifier),
        ("sender", sender),
        ("sent", _ts(now)),
        ("status", status),
        ("msgType", "Update"),
        ("scope", "Restricted"),
        ("restriction", "Ban Chỉ huy Phòng thủ dân sự và lực lượng cứu nạn"),
    ):
        ET.SubElement(alert, q(tag)).text = text
    open_ = cap_incidents(incidents)
    has_p1 = any(i.triage and i.triage.category == Priority.P1 for i in open_)
    info = ET.SubElement(alert, q("info"))
    for tag, text in (
        ("language", "vi-VN"),
        ("category", "Rescue"),
        ("event", "Lũ lụt — yêu cầu cứu nạn"),
        ("responseType", "Evacuate"),
        ("urgency", "Immediate"),
        ("severity", "Extreme" if has_p1 else "Severe"),
        ("certainty", "Likely"),
        ("senderName", "Bàn điều phối cứu nạn [Tên dự án]"),
        ("headline", f"{len(open_)} điểm cần cứu nạn đang mở tại {area_name}"),
        (
            "description",
            "Danh sách điểm cứu nạn P1/P2 đang mở do hệ thống tổng hợp từ tin người dân; "
            "mức ưu tiên do quy tắc + điểm đa tiêu chí, đã/đang được người trực duyệt.",
        ),
    ):
        ET.SubElement(info, q(tag)).text = text
    for i in open_:
        assert i.triage is not None
        area = ET.SubElement(info, q("area"))
        desc = f"{i.triage.category.value} · {i.location.commune_name or 'chưa rõ xã'} · {i.people_count or '?'} người · mã {i.ticket_code}"
        ET.SubElement(area, q("areaDesc")).text = desc
        ET.SubElement(area, q("circle")).text = f"{i.location.lat:.5f},{i.location.lon:.5f} {_radius_km(i)}"
    ET.indent(alert)
    return '<?xml version="1.0" encoding="UTF-8"?>\n' + ET.tostring(alert, encoding="unicode")
