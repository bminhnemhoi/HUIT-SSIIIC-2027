"""Phiên bản của phương án như người chỉ huy đang xem (F14, contracts/dispatch-api.md).

Phương án đã lập không bị tính lại, nhưng điều kiện của nó có thể đổi trong lúc chờ duyệt: lớp chặn đường đổi, sự vụ
được ghim lại hay báo thêm người, sự vụ rời hàng chờ duyệt. Lệnh, số phút và số người trên màn hình khi đó không còn
đúng. Bản duyệt gửi kèm phiên bản đã xem; khác phiên bản đang có thì không áp dụng (409), người duyệt tải lại rồi quyết.
"""

from __future__ import annotations

from collections.abc import Mapping

from cuunan.domain.models import DispatchPlan, Incident, Strict
from cuunan.geo.coords import haversine_m
from cuunan.ledger import inputs_hash

PLAN_CHANGED_VI = "phương án đã thay đổi từ lúc anh/chị mở xem (vị trí, số người hoặc đường ngập); tải lại phương án, xem lại rồi duyệt"


class ProposedPlan(Strict):
    """Dữ kiện của phương án lúc lập, để biết phương án đang chờ đã khác lúc lập ở đâu. Số người đã có trong từng lệnh
    (``people_total``); tọa độ chỉ ở kho, ra màn hình là số mét đã dời."""

    version: str
    at: dict[str, tuple[float, float]]  # sự vụ → (vĩ độ, kinh độ) các lệnh đã dựa vào

    @classmethod
    def of(cls, plan: DispatchPlan, incidents: Mapping[str, Incident], version: str) -> ProposedPlan:
        found = {a.incident_id: _place(incidents.get(a.incident_id)) for a in plan.assignments}
        return cls(version=version, at={iid: place for iid, place in found.items() if place is not None})


def _place(inc: Incident | None) -> tuple[float, float] | None:
    if inc is None or inc.location.lat is None or inc.location.lon is None:
        return None
    return inc.location.lat, inc.location.lon


def moved_since(proposed: ProposedPlan, incidents: Mapping[str, Incident]) -> dict[str, int | None]:
    """Sự vụ đã đổi chỗ từ lúc lập → số mét đã dời (ít nhất 1); ``None``: không còn vị trí."""
    out: dict[str, int | None] = {}
    for iid, before in proposed.at.items():
        now = _place(incidents.get(iid))
        if now != before:
            out[iid] = max(1, round(haversine_m(*before, *now))) if now is not None else None
    return out


def plan_version(
    plan: DispatchPlan, incidents: Mapping[str, Incident], closures_now: str | None = None
) -> str:
    """Băm của phương án và dữ kiện các lệnh dựa vào. Lời diễn giải không tính: đổi câu chữ không đổi lệnh nào.

    ``closures_now``: lớp chặn đang dùng khi đã khác lớp phương án đã xét. Cờ ``closures_changed`` chỉ bật một lần, nên vùng
    chặn vẽ thêm sau đó chỉ thấy được ở đây."""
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
    return inputs_hash({"plan": shown, "incidents": facts, "closures": closures_now})[:16]
