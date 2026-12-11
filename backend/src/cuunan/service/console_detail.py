"""Bảng bằng chứng của bàn trực (F12 T026): phần chi tiết sự vụ mà dòng hàng đợi không mang.

Chỉ điểm đọc chi tiết gọi hàm này. Danh sách và luồng sự kiện không có văn bản tin (``incident_view`` không đổi).
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from cuunan.domain.models import Incident, RawMessage
from cuunan.nlp.normalize import LANDLINE, PHONE, strip_invisible

PHONE_MASK = "[SĐT]"


def mask_phones(text: str) -> str:
    """Che SĐT còn sót, không ghi gì vào kho PII. Cổng tiếp nhận đã che từ trước; đây là lớp phòng thủ thứ hai."""
    return LANDLINE.sub(PHONE_MASK, PHONE.sub(PHONE_MASK, strip_invisible(text)))


def enrich_detail(view: dict[str, Any], inc: Incident, messages: Mapping[str, RawMessage]) -> dict[str, Any]:
    """Thêm văn bản đã che của từng tin, ``evidence_ids``, ``ruleset_version``, ``model_version`` vào chi tiết."""
    for row in view.get("requests", []):
        msg = messages.get(row["report_id"])
        row["text"] = mask_phones(msg.text) if msg is not None else ""
    t = inc.triage
    view["evidence_ids"] = list(t.evidence_ids) if t else []
    view["ruleset_version"] = t.ruleset_version if t else None
    view["model_version"] = t.model_version if t else None
    return view
