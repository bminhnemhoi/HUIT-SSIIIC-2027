"""Thẻ chuyển giao: gợi ý nơi nhận và ghi nhận "Đã chuyển" (F12 T051, ``contracts/operator-console-api.md`` mục 3).

Hệ thống không gửi gì ra ngoài: người trực tự gọi rồi bấm ghi nhận. Đọc gợi ý như đọc chi tiết sự vụ (không đòi danh
tính ở GĐ0); ghi nhận cần ``X-Actor-Id``, ``X-Actor-Role`` (401 khi thiếu) và vai ``truc_xa`` hoặc ``chi_huy`` (403).
"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter
from pydantic import BaseModel, ConfigDict

from cuunan.api.deps import ActorDep, CenterDep
from cuunan.service.handoff import Agency, HandoffService

router = APIRouter(tags=["chuyển giao"])


class HandoffIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    chosen: Agency  # ngoài danh mục: 422


@router.get("/api/incidents/{incident_id}/handoff")
def get_handoff(incident_id: str, center: CenterDep) -> dict[str, Any]:
    """``suggested`` theo bảng luật cố định (có thể rỗng: chọn tay từ ``catalog``); ``recorded`` là các lần đã ghi."""
    return HandoffService(center).suggestion(incident_id)


@router.post("/api/incidents/{incident_id}/handoff")
def post_handoff(incident_id: str, body: HandoffIn, center: CenterDep, actor: ActorDep) -> dict[str, Any]:
    """Ghi đúng một ``HANDOFF:GHI_NHAN`` cho mỗi cặp (sự vụ, nơi nhận, mã người); lặp lại thì ``created: false``."""
    card, created = HandoffService(center).record(incident_id, body.chosen, actor)
    return {**card.model_dump(mode="json"), "created": created}
