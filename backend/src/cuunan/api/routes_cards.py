"""Thẻ nhiệm vụ của đội (F15, contracts/task-card-api.md mục 2 và 3): danh sách thẻ, xem số liên lạc.

Thẻ không bao giờ mang số điện thoại, chỉ mang cờ ``has_contact``. Số lấy bằng một lời gọi riêng, mỗi lần một bản ghi
``CONTACT:XEM``, và không được lưu ở trình duyệt hay máy chủ trung gian.
"""

from __future__ import annotations

from typing import Annotated, Any

from fastapi import APIRouter, Depends, Response

from cuunan.api.deps import CenterDep, require
from cuunan.api.schemas import ContactReveal
from cuunan.cards.builder import TaskCard
from cuunan.domain.state_machine import Actor

router = APIRouter()


@router.get("/api/teams/{team_id}/cards", response_model=list[TaskCard])
def team_cards(
    team_id: str,
    center: CenterDep,
    actor: Annotated[Actor, Depends(require("card.read", read=True))],
    include_revoked: bool = False,
) -> list[TaskCard]:
    """Thẻ đang hiệu lực của một đội, mới nhất trước. ``include_revoked`` thêm thẻ vừa thu hồi trong 24 giờ; với đội
    trưởng thì thẻ thu hồi chỉ còn mã phiếu và lý do."""
    return center.team_cards(team_id, actor, include_revoked=include_revoked)


@router.get("/api/cards/{card_id}/contact", response_model=ContactReveal)
def card_contact(
    card_id: str,
    center: CenterDep,
    response: Response,
    actor: Annotated[Actor, Depends(require("card.contact", enforce="service"))],
) -> dict[str, Any]:
    """Số của người báo, cho đội đang được giao (``ASSIGNED``, ``EN_ROUTE``) và bàn trực. Đội khác, đội cũ: 403."""
    response.headers["Cache-Control"] = "no-store"
    return center.card_contact(card_id, actor)
