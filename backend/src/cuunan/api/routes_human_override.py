"""Lệnh của người ở GĐ1 của F13: nút dừng tự động hóa (US6) và trả sự vụ ESCALATED về hàng chờ xã (US7).

Hợp đồng: ``specs/013-human-review-override/contracts/human-review-api.md``. Quyền kiểm ở máy chủ: dừng
(``truc_xa``, ``chi_huy``), bật lại (chỉ ``chi_huy``, luật ``POL-TBD-RESUME``), trả về hàng chờ xã (chỉ ``chi_huy``).
"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter
from pydantic import BaseModel, Field

from cuunan.api.deps import ActorDep, CenterDep

router = APIRouter()


class ReasonIn(BaseModel):
    reason: str = Field(
        max_length=500
    )  # khoảng trắng và ký tự vô hình do máy chủ từ chối, có thông báo tiếng Việt


@router.get("/api/automation")
def automation_state(center: CenterDep) -> dict[str, Any]:
    return center.automation.state()


@router.post("/api/automation/stop")
def automation_stop(body: ReasonIn, center: CenterDep, actor: ActorDep) -> dict[str, Any]:
    return center.automation.stop(body.reason, actor)


@router.post("/api/automation/resume")
def automation_resume(body: ReasonIn, center: CenterDep, actor: ActorDep) -> dict[str, Any]:
    return center.automation.resume(body.reason, actor)


@router.post("/api/incidents/{incident_id}/escalation/return")
def escalation_return(incident_id: str, body: ReasonIn, center: CenterDep, actor: ActorDep) -> dict[str, Any]:
    return center.return_escalated(incident_id, body.reason, actor)
