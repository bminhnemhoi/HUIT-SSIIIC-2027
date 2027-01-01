"""F04 T049: thẻ mô tả kịch bản cho màn Diễn tập. Chỉ đọc, cùng quyền với ``GET /api/replay``."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends

from cuunan.api.deps import CenterDep, require
from cuunan.replay.catalog import scenario_cards

router = APIRouter(tags=["dien-tap"])


@router.get("/api/replay/scenarios", dependencies=[Depends(require("replay.read", read=True))])
def replay_scenarios(center: CenterDep) -> list[dict[str, Any]]:
    """Mỗi kịch bản phát được: vai trò tập (``phat_trien``, ``hieu_chuan``), câu cảnh báo về nhãn, khoảng giờ kịch bản và
    số tin theo kênh gốc mô phỏng. Không có tập giữ riêng, không có lời văn hay nhãn của tin."""
    return scenario_cards(center.settings.data_dir)
