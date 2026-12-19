"""F13 đánh giá độc lập (GĐ1): lệnh ghi mức độc lập, chốt mức cuối và thống kê bất đồng (``contracts/human-review-api.md``).

Router riêng để không đụng ``main.py``. Danh tính demo như mọi lệnh ghi (``X-Actor-Id``, ``X-Actor-Role``); vai và luật do
``CommandCenter`` kiểm (``blind.assess``: ``truc_xa``, ``chi_huy``; ``stats.disagreement``: ``chi_huy``, ``quan_tri``).
"""

from __future__ import annotations

from typing import Annotated, Any, Literal

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from cuunan.api.deps import ActorDep, CenterDep, require
from cuunan.domain.enums import Priority
from cuunan.domain.state_machine import Actor

router = APIRouter(tags=["danh-gia-doc-lap"])


class BlindAssessmentIn(BaseModel):
    priority: Literal["P1", "P2", "P3"]


class BlindModeIn(BaseModel):
    on: bool
    reason: str = Field(default="", max_length=500)


class BlindFinalIn(BaseModel):
    keep: Literal["own", "system"] = Field(
        description="own: giữ mức độc lập của mình; system: theo đề xuất của máy"
    )
    reason: str = Field(
        default="", max_length=500, description="Bắt buộc khi giữ mức thấp hơn P1 của máy (POL-001)"
    )


@router.get("/api/blind-assessment/mode", dependencies=[Depends(require("console.read", read=True))])
def blind_mode(center: CenterDep) -> dict[str, Any]:
    """Trạng thái chế độ: ``on``, ``since``, ``changed_by_role``, ``source`` (cấu hình hay công tắc). Không cần danh tính."""
    return center.blind.mode()


@router.post("/api/blind-assessment/mode")
def set_blind_mode(
    body: BlindModeIn,
    center: CenterDep,
    actor: Annotated[Actor, Depends(require("blind.mode", enforce="service"))],
) -> dict[str, Any]:
    """Bật/tắt lúc đang chạy (``blind.mode``: chỉ người chỉ huy). Lý do rỗng hoặc chỉ ký tự vô hình: 409."""
    return center.blind.set_mode(body.on, body.reason, actor)


@router.post("/api/incidents/{incident_id}/blind-assessment")
def blind_assessment(
    incident_id: str,
    body: BlindAssessmentIn,
    center: CenterDep,
    actor: Annotated[Actor, Depends(require("blind.assess", enforce="service"))],
) -> dict[str, Any]:
    """Ghi mức độc lập; trả chi tiết có đề xuất của máy (lúc này mới hiện) và khối ``blind``."""
    return center.blind.assess(incident_id, Priority(body.priority), actor)


@router.post("/api/incidents/{incident_id}/blind-assessment/final")
def blind_final(
    incident_id: str,
    body: BlindFinalIn,
    center: CenterDep,
    actor: Annotated[Actor, Depends(require("blind.assess", enforce="service"))],
) -> dict[str, Any]:
    """Chốt mức cuối: giữ mức của mình hoặc theo máy; ghi ``BLIND_REVEAL``."""
    return center.blind.finalize(incident_id, body.keep, body.reason, actor)


@router.get("/api/stats/disagreement", dependencies=[Depends(require("stats.disagreement", read=True))])
def disagreement(center: CenterDep, actor: ActorDep) -> dict[str, Any]:
    """Bất đồng người–máy, chỉ tổng hợp kèm cỡ mẫu ``n``; không có cột theo cán bộ. Có ``base_accuracy`` hoặc "chưa đo"."""
    center.check_role("stats.disagreement", actor, None, "xem thống kê bất đồng")
    return center.blind.stats()
