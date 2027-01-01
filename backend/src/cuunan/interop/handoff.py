"""Dựng thân thẻ ``handoff/v1`` từ sự vụ (F36 T082, bản cắt gọn): chỉ từ trường có cấu trúc, theo danh sách cho phép."""

from __future__ import annotations

import hashlib
from collections.abc import Callable
from typing import Any

from cuunan.domain.enums import Hazard, LocationResolution, Priority
from cuunan.domain.models import Incident
from cuunan.geo.place_note import at_commune_centre
from cuunan.interop.models import (
    CALL_OF,
    KIND_VI,
    PARTNER_ID,
    SCHEMA_ID,
    FieldOut,
    HandoffBody,
    HandoffKind,
    HandoffLocation,
)
from cuunan.policy.rules.pol_019_gui_doi_tac import SECURITY_KINDS
from cuunan.store.media import VN_TZ

FIELD_VI: dict[str, str] = {
    "incident_id": "Mã sự vụ",
    "security_kind": "Loại việc",
    "priority": "Mức",
    "people_count": "Số người",
    "location": "Vị trí",
    "commune_name": "Xã",
    "first_report_at": "Báo lần đầu",
}
RESOLUTION_VI: dict[LocationResolution, str] = {
    LocationResolution.TOA_DO: "tọa độ",
    LocationResolution.SO_NHA: "số nhà",
    LocationResolution.THON_TO: "thôn, tổ",
    LocationResolution.XA: "chỉ tới xã",
    LocationResolution.KHONG_RO: "không rõ",
}
UNKNOWN_VI = "chưa rõ"


def published_schema() -> dict[str, Any]:
    """Lược đồ JSON công bố ở ``docs/lien-thong/handoff-v1.schema.json``, sinh từ chính hợp đồng trong mã."""
    raw = HandoffBody.model_json_schema()
    place = _plain(raw["$defs"]["HandoffLocation"], raw["$defs"])
    fields = {name: _plain(field, raw["$defs"]) for name, field in raw["properties"].items()}
    fields["location"] = {"anyOf": [place, {"type": "null"}]}
    return {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "title": SCHEMA_ID,
        "description": "Thân thẻ gửi bàn 113 mô phỏng, bản cắt gọn 24/12/2026. Hợp đồng do dự án đặt ra để diễn tập, không "
        "phải chuẩn của tổng đài 113. Mọi khóa luôn có; null là chưa rõ.",
        "type": "object",
        "additionalProperties": False,
        "required": raw["required"],
        "properties": {name: {"description": FIELD_VI[name], **field} for name, field in fields.items()},
    }


def _plain(node: Any, defs: dict[str, Any]) -> Any:
    """Thay ``$ref`` bằng chính phần nó trỏ tới, bỏ tên và chú thích nội bộ của mã."""
    if isinstance(node, list):
        return [_plain(n, defs) for n in node]
    if not isinstance(node, dict):
        return node
    if "$ref" in node:
        return _plain(defs[node["$ref"].rsplit("/", 1)[-1]], defs)
    return {
        k: {name: _plain(v, defs) for name, v in value.items()} if k == "properties" else _plain(value, defs)
        for k, value in node.items()
        if k not in ("title", "description")
    }


def build_body(inc: Incident, kind: HandoffKind) -> HandoffBody:
    """Bảy trường được phép, từng trường một; không chép cả sự vụ rồi bỏ bớt. ``kind`` phải là việc an ninh."""
    loc = inc.location
    place = None
    if loc.lat is not None and loc.lon is not None:
        # tin nêu thôn mà điểm là tâm xã thì bên nhận phải thấy "chỉ tới xã" (F08 T050)
        resolution = LocationResolution.XA if at_commune_centre(loc) else loc.resolution
        place = HandoffLocation(
            lat=loc.lat, lon=loc.lon, resolution=resolution, uncertainty_m=loc.uncertainty_m
        )
    return HandoffBody.model_validate(
        {
            "incident_id": inc.incident_id,
            "security_kind": kind.value,
            "priority": inc.triage.category if inc.triage else None,
            "people_count": inc.people_count,
            "location": place,
            "commune_name": loc.commune_name,
            "first_report_at": inc.first_reported_at,
        }
    )


def refusal(inc: Incident, kind: HandoffKind) -> tuple[str, str] | None:
    """Vì sao không gửi 113 được, kèm số phải gọi; ``None`` khi gửi được. Chỉ từ chối, không bao giờ xếp hộ loại việc."""
    if kind.value not in SECURITY_KINDS:
        number = CALL_OF[kind]
        return f"{KIND_VI[kind]} không thuộc 113: hãy gọi {number}", number
    if Hazard.CAP_CUU_Y_TE in inc.hazards:
        return (
            "Sự vụ có người cần cấp cứu y tế: hãy gọi 115. Nếu có cả việc an ninh, gọi thêm 113",
            "115",
        )
    return None


def idempotency_key(incident_id: str, card_version: int) -> str:
    return hashlib.sha256(f"{incident_id}|{PARTNER_ID}|{card_version}".encode()).hexdigest()


def _place_vi(place: HandoffLocation | None) -> str:
    if place is None:
        return "chưa có tọa độ"
    out = f"{place.lat:.5f}, {place.lon:.5f} ({RESOLUTION_VI[place.resolution]}"
    if place.uncertainty_m is None:
        return out + ")"
    metres = f"{place.uncertainty_m:,.0f}".replace(",", ".")  # 7.118 m, viết theo lối Việt
    return f"{out}, sai số khoảng {metres} m)"


_VALUE_VI: dict[str, Callable[[HandoffBody], Any]] = {
    "incident_id": lambda b: b.incident_id,
    "security_kind": lambda b: KIND_VI[HandoffKind(b.security_kind)],
    "priority": lambda b: "chờ người duyệt" if b.priority == Priority.CHO_NGUOI_DUYET else b.priority,
    "people_count": lambda b: b.people_count,
    "location": lambda b: _place_vi(b.location),
    "commune_name": lambda b: b.commune_name,
    "first_report_at": lambda b: b.first_report_at.astimezone(VN_TZ).strftime("%H:%M ngày %d/%m/%Y"),
}


def describe(body: HandoffBody, hidden: list[str]) -> list[FieldOut]:
    """Từng trường sẽ rời bàn trực, dạng chữ để người duyệt đọc."""
    out = []
    for name in HandoffBody.model_fields:
        value = _VALUE_VI[name](body)
        shown = (
            "đang che, chờ bạn đánh giá" if name in hidden else UNKNOWN_VI if value is None else str(value)
        )
        out.append(FieldOut(name=name, label_vi=FIELD_VI[name], value_vi=shown))
    return out
