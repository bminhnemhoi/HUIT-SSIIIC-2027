"""Sa bàn nước dâng (F40, ``contracts/sandbox-api.md``). Mọi điểm chỉ dành cho bàn trực; vị trí hộ không bao giờ ở tệp tĩnh.

Chưa có gói dữ liệu trên máy: 503 kèm mã ``sandbox_data_missing`` và câu hướng dẫn dựng.
"""

from __future__ import annotations

from typing import Annotated, Any

from fastapi import APIRouter, Depends, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field

from cuunan.api.deps import ActorDep, CenterDep, require
from cuunan.domain.state_machine import Actor
from cuunan.sandbox.dataset import SandboxDataError
from cuunan.sandbox.models import Delta, FloodStageResult, SimulatedWatch, WatchPreview

router = APIRouter(prefix="/api/sandbox", tags=["sa bàn nước dâng"])
_READ = [Depends(require("sandbox.view", read=True))]
CommanderDep = Annotated[Actor, Depends(require("sandbox.watch", enforce="service"))]


async def sandbox_unavailable(_: Request, exc: Exception) -> JSONResponse:
    code = exc.code if isinstance(exc, SandboxDataError) else "sandbox_data_missing"
    return JSONResponse({"code": code, "message_vi": str(exc), "detail": str(exc)}, status_code=503)


class DeltaIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    delta_cm: Delta


class WatchIn(DeltaIn):
    preview_token: str = Field(min_length=1, max_length=64)


@router.get("/meta", dependencies=_READ)
def meta(center: CenterDep, actor: ActorDep) -> dict[str, Any]:
    """Gói dữ liệu, mực nền theo lớp ngập hiện hành và thang của thanh mực nước."""
    return center.sandbox.meta(actor)


@router.get("/households", dependencies=_READ)
def households(center: CenterDep, actor: ActorDep) -> dict[str, Any]:
    """GeoJSON điểm của hộ thuộc xã người gọi kèm HAND, theo HAND tăng dần. Không danh tính."""
    return center.sandbox.households(actor)


@router.get("/curves", dependencies=_READ)
def curves(center: CenterDep, actor: ActorDep) -> dict[str, Any]:
    """Diện tích và số nóc nhà ước tính theo bước 10 cm; trình duyệt tra bảng này khi kéo thanh."""
    return center.sandbox.curves(actor)


@router.get("/stage", dependencies=_READ)
def stage(center: CenterDep, actor: ActorDep, delta_cm: Delta) -> FloodStageResult:
    """Kết quả ở một mực, do máy chủ tính: nguồn đúng để đối chiếu với con số trên giao diện."""
    return center.sandbox.stage(delta_cm, actor)


@router.get("/watch", dependencies=_READ)
def watch(center: CenterDep, actor: ActorDep) -> SimulatedWatch | None:
    center.sandbox.require_data()
    return center.sandbox.active_watch(actor)


@router.post("/watch:preview")
def watch_preview(center: CenterDep, actor: CommanderDep, body: DeltaIn) -> WatchPreview:
    """Đếm hộ sẽ thêm, hộ bỏ qua vì đã rõ và hộ đã ở hàng rà soát. Không ghi gì."""
    return center.sandbox.preview(body.delta_cm, actor)


@router.post("/watch", status_code=201)
def create_watch(center: CenterDep, actor: CommanderDep, body: WatchIn) -> SimulatedWatch:
    """Người chỉ huy chốt danh sách theo bản vừa xem. 409 khi tình hình đã đổi hoặc không có hộ nào để thêm."""
    return center.sandbox.create_watch(body.delta_cm, body.preview_token, actor)


@router.delete("/watch", status_code=204)
def clear_watch(center: CenterDep, actor: CommanderDep) -> None:
    center.sandbox.clear_watch(actor)
