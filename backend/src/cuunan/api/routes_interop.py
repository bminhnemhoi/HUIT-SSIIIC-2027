"""Chuyển việc an ninh sang bàn 113 mô phỏng (F36, contracts/console-api.md mục 1, bản cắt gọn 24/12/2026).

Mọi điểm cần danh tính; lớp dịch vụ kiểm vai và phạm vi. KHÔNG có đường duyệt nào ở đây: người chỉ huy duyệt ở
``POST /api/policy/pending/{action_id}/decision`` như mọi hành động chờ duyệt khác. Mọi trả lời mang ``simulated: true``.
"""

from __future__ import annotations

from typing import Annotated, Any

from fastapi import APIRouter, Depends, Request, Response
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict

from cuunan.api.deps import CenterDep, require
from cuunan.domain.state_machine import Actor
from cuunan.interop.models import HandoffIn, HandoffOut, HandoffPreview, HandoffTargetsOut
from cuunan.interop.service import PROPOSE_OP, SIMULATOR_OP, HandoffRefusedError
from cuunan.interop.sim import DeskMode

router = APIRouter(prefix="/api/interop", tags=["liên thông 113 (mô phỏng)"])

DeskActor = Annotated[Actor, Depends(require(PROPOSE_OP))]


class DeskModeIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    mode: DeskMode


async def handoff_refused(_: Request, exc: Exception) -> Response:
    """Việc không thuộc 113: 409 kèm số phải gọi, để màn hình dựng nút gọi mà không đọc số từ câu chữ."""
    assert isinstance(exc, HandoffRefusedError)
    return JSONResponse({"detail": str(exc), "message_vi": str(exc), "call": exc.call}, status_code=409)


@router.get("/handoff-targets")
def handoff_targets(center: CenterDep, _: DeskActor) -> HandoffTargetsOut:
    """Nơi nhận duy nhất (bàn 113 mô phỏng), danh sách loại việc để người chọn, tên các trường sẽ gửi."""
    return center.interop.targets()


@router.post("/handoffs/preview")
def preview(
    body: HandoffIn,
    center: CenterDep,
    actor: Annotated[Actor, Depends(require(PROPOSE_OP, enforce="service"))],
) -> HandoffPreview:
    """Đúng từng trường sẽ gửi. Việc không thuộc 113 thì ``can_send`` sai, kèm lý do và số phải gọi. Chỉ đọc."""
    return center.interop.preview(body.incident_id, body.kind, actor, body.adapter)


@router.post("/handoffs", status_code=202)
def propose(
    body: HandoffIn,
    center: CenterDep,
    actor: Annotated[Actor, Depends(require(PROPOSE_OP, enforce="service"))],
    response: Response,
) -> HandoffOut:
    """Lập thẻ và đưa vào hàng "Chờ người có thẩm quyền" (202); chưa gửi gì. Thẻ đúng nội dung đó đã có: 200, trả thẻ đó."""
    card, created = center.interop.propose(body.incident_id, body.kind, actor, body.adapter)
    if not created:
        response.status_code = 200
    return card


@router.get("/handoffs")
def handoffs(center: CenterDep, actor: DeskActor, incident_id: str | None = None) -> list[HandoffOut]:
    """Các thẻ, cũ trước; ``incident_id`` để lấy thẻ của một sự vụ. Sự vụ ngoài phạm vi thì không hiện."""
    return center.interop.cards(actor, incident_id)


@router.get("/handoffs/{handoff_id}")
def handoff(handoff_id: str, center: CenterDep, actor: DeskActor) -> HandoffOut:
    return center.interop.card(handoff_id, actor)


@router.get("/desk")
def desk(center: CenterDep, actor: DeskActor) -> dict[str, Any]:
    """Bàn 113 mô phỏng: chế độ đang chạy và đúng những thẻ nó đã nhận."""
    return center.interop.desk_view(actor)


@router.put("/desk")
def set_desk(
    body: DeskModeIn,
    center: CenterDep,
    actor: Annotated[Actor, Depends(require(SIMULATOR_OP, enforce="service"))],
) -> dict[str, Any]:
    """Diễn tập lúc bàn kia hỏng: ``trung``, ``het_gio``, ``mat_ket_noi``, ``tu_choi``, ``sai_khuon``, hoặc trở lại bình thường."""
    return center.interop.set_desk_mode(body.mode, actor)
