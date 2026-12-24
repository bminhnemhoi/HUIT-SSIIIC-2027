"""F13 sửa trường trên sự vụ (GĐ1, AC-F13-25, FR-021): số người, nhóm dễ tổn thương, loại nguy hiểm.

Trường nghe không chắc của F20 (cờ "đọc lại") chỉ được gỡ cờ ở đây hoặc khi ghim vị trí: sửa giá trị, hoặc xác nhận giá trị
đang có sau khi đọc lại với người gọi (``confirmed``). Xác nhận cũng là một ``EDIT_FIELDS``, với ``from`` bằng ``to``.

Người sửa GIÁ TRỊ TRÊN SỰ VỤ; tin gốc và các ``ExtractedRequest`` không đổi (bằng chứng ban đầu còn nguyên). Mỗi trường
đổi ghi đúng một bản ghi ``EDIT_FIELDS`` {field, from, to, reason} do người đó ký, rồi sự vụ xếp lại bằng ``_retriage``:
nhánh giữ P1 và nhánh giữ quyết định của người nằm sẵn ở đó, nên việc sửa không bao giờ hạ P1 (bất biến 4, I3). Lý do
đi qua bộ che của nhật ký (không số điện thoại, không tên) như mọi lý do tự do khác.

Giới hạn đã biết: tin báo "đã an toàn" làm bước xếp mức nhìn sự vụ qua các tin còn lại (``triage.scoring._active_view``),
khi đó nhóm và nguy hiểm tính từ các tin ấy chứ không từ giá trị người sửa. Số người thì luôn lấy từ sự vụ.
"""

from __future__ import annotations

from collections.abc import Collection
from typing import TYPE_CHECKING, Any

from cuunan.domain.enums import ActorKind, Hazard, IncidentState, Vulnerable
from cuunan.domain.models import Incident, RereadField
from cuunan.domain.state_machine import Actor
from cuunan.nlp.normalize import strip_invisible

if TYPE_CHECKING:
    from cuunan.service.center import CommandCenter

OP = "incident.edit_fields"
MAX_PEOPLE = 500  # cùng ngưỡng với ``ExtractedRequest.people_count``
# Trường của sự vụ → cờ "đọc lại" mà lần sửa gỡ được. Phiếu không giữ tuổi, chỉ giữ nhóm suy ra từ tuổi.
_FLAGS: dict[str, tuple[RereadField, ...]] = {
    "people_count": ("people_count",),
    "vulnerable": ("vulnerable", "age"),
    "hazards": ("hazard",),
}
CLOSED = frozenset({IncidentState.RESOLVED, IncidentState.REJECTED})


def _unique[T](items: list[T]) -> list[T]:
    return list(dict.fromkeys(items))


class FieldEditService:
    def __init__(self, center: CommandCenter) -> None:
        self._c = center

    def edit(
        self,
        incident_id: str,
        actor: Actor,
        reason: str,
        *,
        people_count: int | None = None,
        vulnerable: list[Vulnerable] | None = None,
        hazards: list[Hazard] | None = None,
        confirmed: Collection[RereadField] = (),
    ) -> dict[str, Any]:
        """Đặt lại các trường được nêu (``None`` là không đụng tới); ``vulnerable`` và ``hazards`` thay cả danh sách.

        ``confirmed``: trường có cờ "đọc lại" mà người trực đã đọc lại với người gọi và thấy đúng (F20 AC-F20-16)."""
        c = self._c
        with c.store.lock:
            inc = c.incident(incident_id)
            c.check_role(OP, actor, incident_id, "sửa trường của sự vụ")
            if inc.state in CLOSED:
                raise ValueError(f"sự vụ đã đóng ({inc.state.value}), không sửa trường được")
            if not strip_invisible(reason).strip():
                raise ValueError("phải ghi lý do khi sửa trường của sự vụ")
            if people_count is not None and not 1 <= people_count <= MAX_PEOPLE:
                raise ValueError(f"số người phải từ 1 đến {MAX_PEOPLE}")
            wanted: dict[str, Any] = {}
            if people_count is not None:
                wanted["people_count"] = people_count
            if vulnerable is not None:
                wanted["vulnerable"] = _unique(vulnerable)
            if hazards is not None:
                wanted["hazards"] = _unique(hazards)
            changes = {k: (getattr(inc, k), v) for k, v in wanted.items() if getattr(inc, k) != v}
            edited: set[RereadField] = {flag for k in changes for flag in _FLAGS[k]}
            confirmed = [f for f in dict.fromkeys(confirmed) if f not in edited]
            if closed := set(confirmed) - c.voice.open_flags(inc):
                raise ValueError(f"trường không có cờ đọc lại đang mở: {', '.join(sorted(closed))}")
            if not changes and not confirmed:
                raise ValueError("không có trường nào thay đổi")

            kept = {f: (value := self._value_of(inc, f), value) for f in confirmed}
            for field, (_, new) in changes.items():
                setattr(inc, field, new)
                if isinstance(new, list):
                    c.confirm_claims(inc, field, new)
            for field, (old, new) in {**changes, **kept}.items():
                c.ledger.append(
                    actor_kind=ActorKind.HUMAN,
                    actor_id=actor.actor_id,
                    action="EDIT_FIELDS",
                    incident_id=incident_id,
                    payload={
                        "field": field,
                        "from": _plain(old),
                        "to": _plain(new),
                        "reason": reason,
                        "role": actor.role.value if actor.role else None,
                        **({"confirmed": True} if field in kept else {}),
                    },
                    at=c.now(),
                )
            c.voice.settle_flags(inc, edited, "corrected")
            c.voice.settle_flags(inc, confirmed, "confirmed")
            c._retriage(inc)
            return c._view(inc, detail=True, viewer=actor.actor_id)

    @staticmethod
    def _value_of(inc: Incident, field: RereadField) -> Any:
        """Giá trị sự vụ đang giữ của một trường có cờ. Vị trí chỉ ghi mã xã: nhật ký không giữ tọa độ hay địa chỉ."""
        match field:
            case "people_count":
                return inc.people_count
            case "location":
                return inc.location.commune_code
            case "hazard":
                return inc.hazards
            case "vulnerable" | "age":
                return inc.vulnerable


def _plain(value: Any) -> Any:
    """Giá trị ghi vào nhật ký: số hoặc danh sách mã chuỗi."""
    return [v.value for v in value] if isinstance(value, list) else value
