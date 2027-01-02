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

from collections.abc import Collection, Mapping
from typing import TYPE_CHECKING, Any

from cuunan.domain.enums import ActorKind, Hazard, IncidentState, Vulnerable
from cuunan.domain.models import RereadField
from cuunan.domain.state_machine import Actor
from cuunan.nlp.normalize import strip_invisible

if TYPE_CHECKING:
    from cuunan.service.center import CommandCenter

OP = "incident.edit_fields"
MAX_PEOPLE = 500  # cùng ngưỡng với ``ExtractedRequest.people_count``
# Cờ "đọc lại" → trường của sự vụ ghi vào nhật ký, để chạy lại tin (F03) giữ giá trị người trực đã sửa hay xác nhận. Phiếu
# không giữ tuổi, chỉ giữ nhóm suy ra từ tuổi. Vị trí chỉ ghi mã xã: nhật ký không giữ tọa độ hay địa chỉ.
_FIELD_OF: dict[RereadField, str] = {
    "people_count": "people_count",
    "location": "location",
    "hazard": "hazards",
    "vulnerable": "vulnerable",
    "age": "vulnerable",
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
        marks: Mapping[RereadField, str] | None = None,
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
            edited: set[RereadField] = {flag for flag, field in _FIELD_OF.items() if field in changes}
            confirmed = [f for f in dict.fromkeys(confirmed) if f not in edited]
            if closed := set(confirmed) - c.voice.open_flags(inc):
                raise ValueError(f"trường không có cờ đọc lại đang mở: {', '.join(sorted(closed))}")
            if marks is not None:  # API luôn gửi, kể cả rỗng; ``None`` chỉ dành cho lời gọi trong tiến trình
                now = c.voice.reread_marks(inc)
                if any(marks.get(f) != now[f] for f in confirmed):
                    raise ValueError(
                        "thông tin đã đổi sau khi bạn đọc lại với người gọi; xem giá trị mới rồi xác nhận lại"
                    )
            if not changes and not confirmed:
                raise ValueError("không có trường nào thay đổi")

            for field, (_, new) in changes.items():
                setattr(inc, field, new)
                if isinstance(new, list):
                    c.confirm_claims(inc, field, new)
            said: list[tuple[str, Any, Any, RereadField | None]] = [
                (field, _plain(old), _plain(new), None) for field, (old, new) in changes.items()
            ]
            for flag in confirmed:
                field = _FIELD_OF[flag]
                same = _plain(getattr(inc, field)) if field != "location" else inc.location.commune_code
                said.append((field, same, same, flag))
            for field, old, new, flag in said:
                c.ledger.append(
                    actor_kind=ActorKind.HUMAN,
                    actor_id=actor.actor_id,
                    action="EDIT_FIELDS",
                    incident_id=incident_id,
                    payload={
                        "field": field,
                        "from": old,
                        "to": new,
                        "reason": reason,
                        "role": actor.role.value if actor.role else None,
                        **({"confirmed": flag} if flag else {}),
                    },
                    at=c.now(),
                )
            c.voice.settle_flags(inc, edited, "corrected")
            c.voice.settle_flags(inc, confirmed, "confirmed")
            c._retriage(inc)
            return c._view(inc, detail=True, viewer=actor.actor_id)


def _plain(value: Any) -> Any:
    """Giá trị ghi vào nhật ký: số hoặc danh sách mã chuỗi."""
    return [v.value for v in value] if isinstance(value, list) else value
