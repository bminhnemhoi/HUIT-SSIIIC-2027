"""Hàng rà soát hộ, độ phủ và đề nghị cử người kiểm tra (F12 T047, ``contracts/operator-console-api.md`` mục 3).

Mọi điểm cần danh tính (``X-Actor-Id``, ``X-Actor-Role``): 401 khi thiếu, 403 kèm mã thao tác khi vai không phải
``truc_xa`` hoặc ``chi_huy``. Không điểm nào tạo sự vụ hay gửi gì ra ngoài; trả lời không có họ tên, số điện thoại,
khóa liên lạc.
"""

from __future__ import annotations

from typing import Annotated, Any

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, ConfigDict, Field

from cuunan.api.deps import ActorDep, CenterDep, require
from cuunan.domain.state_machine import Actor

router = APIRouter(tags=["rà soát hộ"])


class CheckRequestIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    note: str = Field("", max_length=200)  # lý do ngắn; không ghi họ tên hay số điện thoại


@router.get("/api/households/review")
def review(
    center: CenterDep,
    actor: ActorDep,
    page: int = Query(1, ge=1),
    size: int = Query(200, ge=1, le=500),
) -> dict[str, Any]:
    """Hộ trong vùng ngập chưa rõ tình trạng hoặc mất liên lạc, xếp theo thứ tự rà soát. ``total`` là số hộ cả hàng."""
    return center.households.review_page(actor, page, size)


@router.get("/api/households/coverage")
def coverage(center: CenterDep, actor: ActorDep) -> dict[str, Any]:
    """``known`` hộ đã rõ tình trạng trên ``in_flood`` hộ trong vùng ngập; ``ratio`` rỗng khi chưa có hộ trong vùng."""
    return center.households.coverage_view(actor)


@router.get("/api/households/map")
def household_map(center: CenterDep, actor: ActorDep) -> dict[str, Any]:
    """Tầng hộ (F38 AC-F38-08, AC-F38-18): GeoJSON điểm của hộ trong vùng ngập, tô theo trạng thái; không danh tính."""
    return center.households.map_view(actor)


class EpisodeCloseIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    note: str = Field("", max_length=200)  # lý do ngắn; không ghi họ tên hay số điện thoại


@router.post("/api/households/episode:close")
def close_episode(
    center: CenterDep,
    actor: Annotated[Actor, Depends(require("household.episode_close", enforce="service"))],
    body: EpisodeCloseIn | None = None,
) -> dict[str, Any]:
    """Người chỉ huy đóng đợt (F38 AC-F38-15): đợt mới bắt đầu với mọi hộ "chưa rõ"; lịch sử đợt cũ giữ nguyên."""
    closed = center.households.close_episode(actor, body.note if body else "")
    return {"episode_id": closed, "next_episode_id": center.households.episode.episode_id}


@router.post("/api/households/{household_id}/check-request")
def check_request(
    household_id: str,
    center: CenterDep,
    actor: Annotated[Actor, Depends(require("household.check_request", enforce="service"))],
    body: CheckRequestIn | None = None,
) -> dict[str, Any]:
    """ "Đề nghị cử người kiểm tra": chỉ tạo đề nghị ``CHO_CHI_HUY``. Gọi lại khi đề nghị còn chờ thì trả đề nghị đó
    (``created: false``). Không tạo sự vụ; người chỉ huy giao nhiệm vụ theo luồng F14 (POL-004)."""
    req, created = center.households.request_check(household_id, actor, (body.note if body else ""))
    return {**req.model_dump(mode="json"), "created": created}
