"""Lệnh của người ở GĐ1 của F13: nút dừng tự động hóa (US6). Trả sự vụ ESCALATED về hàng chờ xã (US7) dùng lệnh của F01.
Thêm lệnh thu hồi lệnh giao đội (F01 T058, ``service/recall.py``) và ghi kết quả gọi đội im lặng (F29 AC-F29-15).

Hợp đồng: ``specs/013-human-review-override/contracts/human-review-api.md``. Quyền kiểm ở máy chủ: dừng
(``truc_xa``, ``chi_huy``), bật lại (chỉ ``chi_huy``, luật ``POL-024``).
"""

from __future__ import annotations

from typing import Annotated, Any, Literal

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


class RecallIn(ReasonIn):
    team_id: str | None = Field(
        default=None,
        max_length=64,
        description="Đội đang hiện trên màn hình; sự vụ đã sang đội khác thì 409, không rút nhầm lệnh mới",
    )


@router.post("/api/incidents/{incident_id}/recall")
def recall_order(
    incident_id: str,
    body: RecallIn,
    center: CenterDep,
    actor: Annotated[Actor, Depends(require("incident.recall", enforce="service"))],
) -> dict[str, Any]:
    """Người chỉ huy thu hồi lệnh của đội chưa bấm Nhận (ASSIGNED → TRIAGED), bắt buộc có lý do."""
    return center.recall.recall(incident_id, body.reason, actor, team_id=body.team_id)


class TeamContactIn(BaseModel):
    result: Literal["lien_lac_duoc", "khong_lien_lac_duoc"]


@router.post("/api/teams/{team_id}/contact")
def record_team_contact(
    team_id: str,
    body: TeamContactIn,
    center: CenterDep,
    actor: Annotated[Actor, Depends(require("team.contact", enforce="service"))],
) -> dict[str, Any]:
    """Bàn trực ghi đã gọi đội. Gọi được: đóng lần báo im lặng, đội vừa bị thu hồi lệnh lại được đề xuất."""
    return center.team_contact.record_check(team_id, body.result, actor)
