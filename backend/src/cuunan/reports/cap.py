"""Xuất cảnh báo theo chuẩn OASIS CAP 1.2 (Common Alerting Protocol).

Dùng để trao đổi tình hình với cấp trên/hệ thống khác theo chuẩn mở thay vì định dạng riêng.
Phạm vi ``Restricted`` (chỉ cơ quan chỉ huy), không phải cảnh báo công cộng. Một ``<area>``
cho mỗi sự vụ P1/P2 đang mở có tọa độ trong địa bàn. Bán kính vòng tròn là bán kính bất định trung
thực của vị trí (``Location.uncertainty_m``); vị trí cũ chưa có số này thì tra theo độ phân giải. Tọa
độ ngoài địa bàn chưa được xác minh nên không đưa vào cảnh báo của địa bàn.
Đặc tả: https://docs.oasis-open.org/emergency/cap/v1.2/CAP-v1.2-os.html
"""

from __future__ import annotations

import math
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


KM_PER_DEG_LAT = 111.32
POLYGON_VERTICES = 32


def polygon_around(lat: float, lon: float, radius_km: float, vertices: int = POLYGON_VERTICES) -> str:
    """Đa giác đều ngoại tiếp vòng tròn bất định (F17 T021, data-model mục 4), dạng ``polygon`` của CAP 1.2.

    Bán kính đỉnh là ``r / cos(π/n)`` để mọi cạnh nằm ngoài vòng tròn: vùng gửi đi không nhỏ hơn vùng bất định. Tính trên
    mặt phẳng tiếp xúc, đổi km sang độ theo vĩ độ. ``n + 1`` cặp "lat,lon", đỉnh đầu lặp lại ở cuối để khép kín.
    """
    vertex_km = radius_km / math.cos(math.pi / vertices)
    km_per_deg_lon = KM_PER_DEG_LAT * math.cos(math.radians(lat))
    points = []
    for k in range(vertices):
        angle = 2 * math.pi * k / vertices
        points.append(
            f"{lat + vertex_km * math.cos(angle) / KM_PER_DEG_LAT:.5f},"
            f"{lon + vertex_km * math.sin(angle) / km_per_deg_lon:.5f}"
        )
    return " ".join([*points, points[0]])


def cap_status_for(
    configured: str, *, synthetic: bool, replaying: bool, approved: bool
) -> tuple[str, str | None]:
    """Trạng thái ghi vào bản CAP và lý do khi khác cấu hình (F17 R5).

    ``Actual`` chỉ khi đủ bốn điều: cấu hình ``Actual``, dữ liệu không tổng hợp, không đang phát lại kịch bản, và bản
    xuất đi từ một báo cáo đã được chỉ huy duyệt. Thiếu một điều thì ghi ``Exercise`` và trả lý do để ghi nhật ký.
    """
    if configured != "Actual":
        return configured, None
    missing = [
        reason
        for bad, reason in (
            (synthetic, "dữ liệu tổng hợp"),
            (replaying, "đang phát lại kịch bản"),
            (not approved, "chưa có bản báo cáo đã duyệt"),
        )
        if bad
    ]
    if missing:
        return "Exercise", "giữ Exercise vì " + ", ".join(missing)
    return "Actual", None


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
    msg_type: str = "Alert",
    references: tuple[str, ...] | list[str] = (),
    note: str | None = None,
) -> str:
    """``status`` theo CAP 1.2: Actual | Exercise | System | Test | Draft. Demo, diễn tập: Exercise.

    ``msg_type``: ``Alert`` cho bản đầu của một đợt, ``Update`` cho các bản sau; ``Update`` phải có ``references`` gồm
    "sender,identifier,sent" của bản trước (CAP 1.2 mục 3.2.1, F17 R5). ``note``: neo nhật ký quyết định (F17 T028).
    """
    if status not in {"Actual", "Exercise", "System", "Test", "Draft"}:
        raise ValueError(f"CAP status không hợp lệ: {status}")
    if msg_type not in {"Alert", "Update"}:
        raise ValueError(f"CAP msgType không hỗ trợ: {msg_type}")
    if (msg_type == "Update") != bool(references):
        raise ValueError("CAP Update cần references của bản trước; Alert thì không có references")
    ET.register_namespace("", CAP_NS)
    q = lambda tag: f"{{{CAP_NS}}}{tag}"  # noqa: E731
    alert = ET.Element(q("alert"))
    for tag, text in (
        ("identifier", identifier),
        ("sender", sender),
        ("sent", _ts(now)),
        ("status", status),
        ("msgType", msg_type),
        ("scope", "Restricted"),
        ("restriction", "Ban Chỉ huy Phòng thủ dân sự và lực lượng cứu nạn"),
    ):
        ET.SubElement(alert, q(tag)).text = text
    if note:  # CAP 1.2: note sau restriction, trước references
        ET.SubElement(alert, q("note")).text = note
    if references:  # CAP 1.2: references đứng sau restriction, các mục cách nhau bằng khoảng trắng
        ET.SubElement(alert, q("references")).text = " ".join(references)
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
        ("senderName", "Bàn điều phối cứu nạn Kairos"),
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
        assert i.location.lat is not None
        assert i.location.lon is not None  # cap_incidents chỉ giữ sự vụ có tọa độ
        area = ET.SubElement(info, q("area"))
        # Mã sự vụ chứ không phải mã phiếu: mã phiếu mở được cổng tra cứu và nút trả lời của người dân (F36 mục 7)
        desc = (
            f"{i.triage.category.value} · {i.location.commune_name or 'chưa rõ xã'} · "
            f"{i.people_count or '?'} người · sự vụ {i.incident_id}"
        )
        ET.SubElement(area, q("areaDesc")).text = desc
        lat, lon, radius = round(i.location.lat, 5), round(i.location.lon, 5), _radius_km(i)
        # CAP 1.2: polygon trước circle
        ET.SubElement(area, q("polygon")).text = polygon_around(lat, lon, radius)
        ET.SubElement(area, q("circle")).text = f"{lat:.5f},{lon:.5f} {radius}"
    ET.indent(alert)
    return '<?xml version="1.0" encoding="UTF-8"?>\n' + ET.tostring(alert, encoding="unicode")
