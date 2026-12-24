"""Phiên bản của phương án như người chỉ huy đang xem (F14, contracts/dispatch-api.md).

Phương án đã lập không bị tính lại, nhưng điều kiện của nó có thể đổi trong lúc chờ duyệt: lớp chặn đường đổi, sự vụ
được ghim lại hay báo thêm người, sự vụ rời hàng chờ duyệt. Lệnh, số phút và số người trên màn hình khi đó không còn
đúng. Bản duyệt gửi kèm phiên bản đã xem; khác phiên bản đang có thì không áp dụng (409), người duyệt tải lại rồi quyết.
"""

from __future__ import annotations

from collections.abc import Mapping

from cuunan.domain.models import DispatchPlan, Incident
from cuunan.ledger import inputs_hash

PLAN_CHANGED_VI = "phương án đã thay đổi từ lúc anh/chị mở xem (vị trí, số người hoặc đường ngập); tải lại phương án, xem lại rồi duyệt"


def plan_version(plan: DispatchPlan, incidents: Mapping[str, Incident]) -> str:
    """Băm của phương án và dữ kiện các lệnh dựa vào. Lời diễn giải không tính: đổi câu chữ không đổi lệnh nào."""
    facts: list[list[object]] = []
    for incident_id in sorted({a.incident_id for a in plan.assignments}):
        inc = incidents.get(incident_id)
        if inc is None:
            facts.append([incident_id])
            continue
        facts.append(
            [incident_id, inc.state.value, inc.location.lat, inc.location.lon, inc.people_count or None]
        )
    shown = plan.model_dump(mode="json", exclude={"explanation"})
    return inputs_hash({"plan": shown, "incidents": facts})[:16]
