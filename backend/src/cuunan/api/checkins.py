"""Đợt điểm danh an toàn (F32, contracts/checkin-api.md).

Mọi điểm cần danh tính (``X-Actor-Id``, ``X-Actor-Role``): 401 khi thiếu, 403 kèm mã thao tác khi sai vai. Lớp dịch vụ
kiểm vai (``enforce="service"``), nên lời gọi trong máy cũng không vượt được bảng quyền. Trả lời không có khóa liên lạc,
số điện thoại hay nguyên văn câu trả lời. Đây là nơi DUY NHẤT của máy chủ soạn một đợt (R-01 lớp 1): không tick, không bộ
nghe cảnh báo nào mở đợt.
"""

from __future__ import annotations

from typing import Annotated, Any

from fastapi import APIRouter, Depends
from pydantic import BaseModel, ConfigDict, Field

from cuunan.api.deps import CenterDep, require
from cuunan.checkin.models import CheckInArea, CheckInPreview, CheckInRound
from cuunan.domain.state_machine import Actor

router = APIRouter(tags=["điểm danh an toàn"])


class DraftIn(BaseModel):
    """Vùng, loại sự kiện và thời hạn được dịch vụ kiểm (400 kèm lý do tiếng Việt), không phải lớp HTTP (422)."""

    model_config = ConfigDict(extra="forbid")

    area: dict[str, Any]
    event_kind: str = Field(min_length=1, max_length=32)
    deadline_minutes: int
    # Nhiều xã cùng có "Thôn 1": người soạn chọn đích danh xã. Bỏ trống thì lấy xã đông hộ nhất trong vùng
    commune_code: str | None = Field(default=None, max_length=16)


class CancelIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    reason: str = Field(min_length=3, max_length=200)  # lý do ngắn; không ghi họ tên hay số điện thoại


class SimulatorIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    seed: int = Field(ge=0, le=2**31 - 1)


@router.post("/api/checkins", status_code=201)
def draft(
    body: DraftIn,
    center: CenterDep,
    actor: Annotated[Actor, Depends(require("checkin.draft", enforce="service"))],
) -> CheckInRound:
    """Lưu nháp một đợt (cán bộ trực hoặc người chỉ huy). Chưa có danh sách nhận tin, chưa gửi gì."""
    return center.checkin.draft(
        body.area, body.event_kind, body.deadline_minutes, actor, commune_code=body.commune_code
    )


@router.get("/api/checkins")
def rounds(
    center: CenterDep, actor: Annotated[Actor, Depends(require("checkin.view"))]
) -> list[dict[str, Any]]:
    """Mọi đợt, cũ trước, kèm trạng thái bằng chữ, nhãn mô phỏng và số theo kết quả."""
    return center.checkin.details(actor)


@router.get("/api/checkins/areas")
def areas(center: CenterDep, actor: Annotated[Actor, Depends(require("checkin.view"))]) -> list[CheckInArea]:
    """Các thôn có trong sổ hộ của người xem, để chọn nơi điểm danh. Phải đứng trước ``{round_id}``."""
    return center.checkin.areas(actor)


@router.get("/api/checkins/{round_id}")
def detail(
    round_id: str, center: CenterDep, actor: Annotated[Actor, Depends(require("checkin.view"))]
) -> dict[str, Any]:
    center.checkin.round_in_scope(round_id, actor)  # F26 FR-012
    return center.checkin.detail(round_id)


@router.get("/api/checkins/{round_id}/preview")
def preview(
    round_id: str, center: CenterDep, actor: Annotated[Actor, Depends(require("checkin.view"))]
) -> CheckInPreview:
    """Năm nhóm hộ của vùng (AC-F32-06) và hai dạng của tin, để người chỉ huy xem trước khi duyệt."""
    center.checkin.round_in_scope(round_id, actor)  # F26 FR-012
    return center.checkin.preview(round_id)


@router.post("/api/checkins/{round_id}:approve")
def approve(
    round_id: str,
    center: CenterDep,
    actor: Annotated[Actor, Depends(require("checkin.approve", enforce="service"))],
) -> dict[str, Any]:
    """Người chỉ huy duyệt (AC-F32-05). ``round`` là đợt lúc duyệt; tin được giao ngay sau đó (bộ nối giả lập, hoặc kênh
    thật khi có mạng), xem trạng thái mới ở ``GET /api/checkins/{round_id}``."""
    rnd, queued = center.checkin.approve(round_id, actor)
    center.checkin.pump()
    return {"round": rnd.model_dump(mode="json"), "queued": queued}


@router.post("/api/checkins/{round_id}:cancel")
def cancel(
    round_id: str,
    body: CancelIn,
    center: CenterDep,
    actor: Annotated[Actor, Depends(require("checkin.cancel", enforce="service"))],
) -> CheckInRound:
    """Hủy đợt chưa giao tin nào (AC-F32-21); đợt đã giao tin thì 409, chỉ đóng được."""
    return center.checkin.cancel(round_id, body.reason, actor)


@router.post("/api/checkins/{round_id}:close")
def close(
    round_id: str,
    center: CenterDep,
    actor: Annotated[Actor, Depends(require("checkin.close", enforce="service"))],
) -> CheckInRound:
    """Người chỉ huy đóng sớm một đợt đang chờ trả lời."""
    return center.checkin.close(round_id, actor)


@router.get("/api/checkins/{round_id}/summary")
def summary(
    round_id: str, center: CenterDep, actor: Annotated[Actor, Depends(require("checkin.view"))]
) -> dict[str, Any]:
    """Bản tổng kết của đợt đã đóng (AC-F32-22); đợt chưa đóng thì 409."""
    center.checkin.round_in_scope(round_id, actor)  # F26 FR-012
    return center.checkin.summary(round_id)


@router.post("/api/checkins/{round_id}/simulator")
def simulator(
    round_id: str,
    body: SimulatorIn,
    center: CenterDep,
    actor: Annotated[Actor, Depends(require("checkin.simulator", enforce="service"))],
) -> dict[str, int]:
    """Bật bộ giả lập trả lời cho một đợt mô phỏng đang chờ (AC-F32-23); đợt có kênh thật thì 409 (AC-F32-24)."""
    return {"scheduled": center.checkin.start_simulator(round_id, actor, seed=body.seed)}
