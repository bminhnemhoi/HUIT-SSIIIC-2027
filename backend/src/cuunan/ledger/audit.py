"""Kiểm toán bất biến trên nhật ký quyết định (F02 T038, AC-F02-16, data-model.md mục 6).

Chỉ đọc bản ghi, không dựa vào trạng thái trong bộ nhớ, nên chạy được trên tệp xuất của một buổi khác:

- **AG4 / I3**: sự vụ đang ở P1 chỉ được rời P1 qua một bản ghi ``PRIORITY_OVERRIDE`` của người. Bản ghi ``TRIAGE``
  của hệ thống hay mô hình đưa sự vụ từ P1 sang mức khác (kể cả chờ người duyệt) là vi phạm.
- **I1**: bản ghi chuyển sang ``ASSIGNED`` (được giao đội) phải do người thực hiện và có ``approver_id``.
- **I6**: bản ghi chuyển sang ``REJECTED`` (bác bỏ) phải do người thực hiện.

Mục tiêu 0 vi phạm trên phát lại S1 là [Mục tiêu]; số vi phạm đo được in ở ``cuunan-replay --json``.
"""

from __future__ import annotations

import re
from collections.abc import Iterable
from typing import Any

from cuunan.domain.enums import ActorKind, Priority
from cuunan.domain.models import DecisionLogEntry

_TO_STATE = re.compile(r"^STATE:[A-Z_]+->(?P<to>[A-Z_]+)$")
_P1 = Priority.P1.value


def _violation(code: str, entry: DecisionLogEntry, message_vi: str) -> dict[str, Any]:
    return {"code": code, "seq": entry.seq, "incident_id": entry.incident_id, "message_vi": message_vi}


def audit(entries: Iterable[DecisionLogEntry]) -> list[dict[str, Any]]:
    """Mọi vi phạm theo số thứ tự tăng dần; mỗi bản ghi vi phạm nhiều nhất một luật."""
    level: dict[str | None, str] = {}  # mức hiện tại của từng sự vụ theo nhật ký
    found: list[dict[str, Any]] = []
    for e in entries:
        human = e.actor_kind == ActorKind.HUMAN
        if e.action == "TRIAGE":
            category = e.payload.get("category")
            if not isinstance(category, str):
                continue
            previous = level.get(e.incident_id)
            level[e.incident_id] = category
            if previous == _P1 and category != _P1 and not human:
                who = "mô hình" if e.actor_kind == ActorKind.MODEL else "hệ thống"
                found.append(
                    _violation(
                        "AG4",
                        e,
                        f"Mức P1 bị hạ xuống {category} bởi {who}, không có bản ghi đổi mức của người",
                    )
                )
        elif e.action == "PRIORITY_OVERRIDE":
            to = e.payload.get("to")
            if isinstance(to, str):
                level[e.incident_id] = to
            if not human and e.payload.get("from") == _P1 and to != _P1:
                found.append(_violation("AG4", e, f"Mức P1 bị đổi sang {to} bởi tác nhân không phải người"))
        elif m := _TO_STATE.match(e.action):
            to_state = m["to"]
            if to_state == "ASSIGNED" and not (human and e.approver_id):
                found.append(
                    _violation("I1", e, "Giao đội không có người duyệt (thiếu approver_id của chỉ huy)")
                )
            elif to_state == "REJECTED" and not human:
                found.append(_violation("I6", e, "Sự vụ bị bác bỏ không do người thực hiện"))
    return found
