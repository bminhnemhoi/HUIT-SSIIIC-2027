"""Lệnh của người ở GĐ1 của F13: nút dừng tự động hóa (US6). Trả sự vụ ESCALATED về hàng chờ xã (US7) dùng lệnh của F01.

Hợp đồng: ``specs/013-human-review-override/contracts/human-review-api.md``. Quyền kiểm ở máy chủ: dừng
(``truc_xa``, ``chi_huy``), bật lại (chỉ ``chi_huy``, luật ``POL-024``).
"""

from __future__ import annotations

from typing import Annotated, Any

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from cuunan.api.deps import ActorDep, CenterDep, require
from cuunan.domain.state_machine import Actor

router = APIRouter()


class ReasonIn(BaseModel):
    reason: str = Field(
        max_length=500
    )  # khoảng trắng và ký tự vô hình do máy chủ từ chối, có thông báo tiếng Việt


@router.get("/api/automation", dependencies=[Depends(require("console.read", read=True))])
def automation_state(center: CenterDep) -> dict[str, Any]:
    return center.automation.state()


@router.post("/api/automation/stop")
def automation_stop(
    body: ReasonIn,
    center: CenterDep,
    actor: Annotated[Actor, Depends(require("automation.stop", enforce="service"))],
) -> dict[str, Any]:
    return center.automation.stop(body.reason, actor)


@router.post("/api/automation/resume")
def automation_resume(body: ReasonIn, center: CenterDep, actor: ActorDep) -> dict[str, Any]:
    return center.automation.resume(body.reason, actor)
