"""Lớp thiên tai cho bản đồ: ngập, mưa, bão, sông. Chỉ đọc, chỉ để xem; không ảnh hưởng ưu tiên hay điều động."""

from __future__ import annotations

import threading
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Request

from cuunan.api.deps import CenterDep, require
from cuunan.hazard.frames import BadBBoxError, parse_bbox
from cuunan.hazard.models import HazardsOut
from cuunan.hazard.service import HazardService

router = APIRouter(tags=["tham chiếu"])
_lock = threading.Lock()


def get_hazards(request: Request, center: CenterDep) -> HazardService:
    """Một dịch vụ cho mỗi ``CommandCenter``, tạo ở lần gọi đầu; chế độ đọc theo từng lượt (F19)."""
    state = request.app.state
    with _lock:
        owner, service = getattr(state, "hazards", (None, None))
        if owner is not center or service is None:
            service = HazardService(center.settings, lambda: center.mode)
            state.hazards = (center, service)
        return service


@router.get("/api/hazards", dependencies=[Depends(require("console.read", read=True))])
def hazards(
    service: Annotated[HazardService, Depends(get_hazards)],
    bbox: Annotated[str, Query(max_length=100, description="tây,nam,đông,bắc (độ, WGS84)")],
) -> HazardsOut:
    """Bốn lớp thiên tai trong khung. Trả ngay bản đang có; nguồn ngoài được làm mới ở nền."""
    try:
        return service.layers(parse_bbox(bbox))
    except BadBBoxError as exc:
        raise HTTPException(422, str(exc)) from None
