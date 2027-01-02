"""Bảng bằng chứng của bàn trực (F12 T026): phần chi tiết sự vụ mà dòng hàng đợi không mang.

Chỉ điểm đọc chi tiết gọi hàm này. Danh sách và luồng sự kiện không có văn bản tin (``incident_view`` không đổi).
"""

from __future__ import annotations

import logging
from collections.abc import Mapping
from typing import Any

from cuunan.domain.models import Incident, RawMessage
from cuunan.geo.place_note import place_note_vi
from cuunan.nlp.normalize import replace_phones, strip_invisible
from cuunan.nlp.schema import normalise

PHONE_MASK = "[SĐT]"
log = logging.getLogger(__name__)


def mask_phones(text: str) -> str:
    """Che SĐT còn sót, không ghi gì vào kho PII. Cổng tiếp nhận đã che từ trước; đây là lớp phòng thủ thứ hai."""
    return replace_phones(strip_invisible(text), PHONE_MASK)


def enrich_detail(
    view: dict[str, Any], inc: Incident, messages: Mapping[str, RawMessage], *, show_text: bool = True
) -> dict[str, Any]:
    """Thêm văn bản đã che của từng tin, ``evidence_ids``, ``ruleset_version``, ``model_version`` vào chi tiết.

    ``show_text=False``: không thêm văn bản tin, kể cả tên thôn tin nêu. Nguyên văn (kể cả địa chỉ) chỉ cho bàn trực (F15 FR-006, AC-F15-03).
    """
    for row in view.get("requests", []):
        if not show_text:
            continue
        msg = messages.get(row["report_id"])
        row["text"] = text = mask_phones(msg.text) if msg is not None else ""
        row["normalised"] = normalised_view(text) if text.strip() else None
    if show_text:  # F08 T050
        view["location"] |= {"hamlet": inc.location.hamlet_vi, "place_note_vi": place_note_vi(inc.location)}
    t = inc.triage
    view["evidence_ids"] = list(t.evidence_ids) if t else []
    view["ruleset_version"] = t.ruleset_version if t else None
    view["model_version"] = t.model_version if t else None
    return view


def normalised_view(text: str) -> dict[str, Any] | None:
    """Bản chuẩn hóa của F06 cạnh văn bản tin (``specs/006-vi-text-normalise/contracts/incident-detail-text.md``).

    Vị trí ``start``, ``end`` trỏ vào chính ``text`` đang hiện: ``normalise`` bỏ khoảng trắng đầu, nên cộng lại phần đó.
    Văn bản ở kho đã qua NFC và bỏ ký tự vô hình lúc tiếp nhận, nên ngoài khoảng trắng đầu không có chỗ lệch nào khác.
    Bộ chuẩn hóa lỗi thì trả ``None``: chi tiết sự vụ vẫn mở được, cán bộ trực vẫn đọc được nguyên văn.
    """
    try:
        nt = normalise(text)
    except Exception:
        log.exception("không dựng được bản chuẩn hóa cho chi tiết sự vụ")
        return None
    lead = len(text) - len(text.lstrip())

    def at(part: dict[str, Any]) -> dict[str, Any]:
        return part | {"start": part["start"] + lead, "end": part["end"] + lead}

    return {
        "key_phrases": [at(k.model_dump(mode="json")) for k in nt.key_phrases],
        "address_segments": [at(a.model_dump(mode="json")) for a in nt.address_segments],
        "normaliser_version": nt.normaliser_version,
        "source": nt.source.value,
    }
