"""Hàng "Cần người xem" (F03 T008, T022; ``specs/003-supervisor-graph/contracts/needs-review-api.md``).

Router riêng để không đụng ``main.py``. Đọc: cán bộ trực, chỉ huy, quản trị. Chạy lại: cán bộ trực, chỉ huy. Lỗi: 401
thiếu danh tính, 403 sai vai, 404 không có mục, 409 mục không còn mở hoặc đang dừng tự động hóa.
"""

from __future__ import annotations

from typing import Annotated, Any, Literal

from fastapi import APIRouter, Depends

from cuunan.api.deps import CenterDep, require
from cuunan.domain.models import NeedsReviewReason
from cuunan.domain.state_machine import Actor

router = APIRouter(tags=["can-nguoi-xem"])


@router.get("/api/needs-review")
def needs_review(
    center: CenterDep,
    actor: Annotated[Actor, Depends(require("needs_review.read"))],
    reason: NeedsReviewReason | None = None,
    status: Literal["mo", "da_chay_lai", "da_dong"] = "mo",
) -> list[dict[str, Any]]:
    """Tin mà mô hình không cho ra kết quả dùng được: lý do, số lần thử lại, văn bản đã che số. Mới nhất trước."""
    with center.store.lock:  # F26 T022, T010: tin của sự vụ ngoài phạm vi thì không hiện
        rows = center.needs_review.rows(actor.actor_id, reason=reason, status=status)
        return [r for r in rows if center.sees(actor, r["incident_id"])]


@router.post("/api/needs-review/{item_id}/rerun")
def rerun(
    item_id: str,
    center: CenterDep,
    actor: Annotated[Actor, Depends(require("needs_review.rerun", enforce="service"))],
) -> dict[str, Any]:
    """Chạy lại luồng tiếp nhận cho tin của mục; cập nhật sự vụ đã có. Vẫn hỏng thì ``new_item_id`` là mục thay thế."""
    return center.needs_review.rerun(item_id, actor)
