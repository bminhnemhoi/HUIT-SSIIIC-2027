"""Máy trạng thái sự vụ: 16 trạng thái, chuyển hợp lệ, và các bất biến I1–I7.

Đây là "supervisor tất định" theo nghĩa hẹp: không bước nào được tự đặt trạng thái — mọi thay
đổi đều qua ``transition()``, nơi kiểm tra bất biến và ghi đúng một dòng nhật ký (I7).
Nguồn: đề án mục 4.6, báo cáo mục 5.5.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta

from cuunan.domain.enums import ActorKind, IncidentState, Priority, Role
from cuunan.domain.models import Incident, state_unlocked
from cuunan.ledger import DecisionLedger

S = IncidentState

ALLOWED: dict[IncidentState, frozenset[IncidentState]] = {
    S.RECEIVED: frozenset({S.NORMALISED}),
    S.NORMALISED: frozenset({S.NEED_INFO, S.CLUSTERED}),
    S.NEED_INFO: frozenset({S.NORMALISED}),
    S.CLUSTERED: frozenset({S.UNCONFIRMED}),
    S.UNCONFIRMED: frozenset({S.CONFIRMED, S.TRIAGED}),
    S.CONFIRMED: frozenset({S.TRIAGED}),
    S.TRIAGED: frozenset({S.REVIEW, S.PROPOSED, S.ESCALATED, S.STALE}),
    S.REVIEW: frozenset({S.TRIAGED, S.REJECTED}),
    S.PROPOSED: frozenset({S.ASSIGNED, S.TRIAGED}),
    S.ASSIGNED: frozenset({S.EN_ROUTE}),
    S.EN_ROUTE: frozenset({S.RESOLVED, S.BLOCKED}),
    S.BLOCKED: frozenset({S.TRIAGED}),
    # Đề nghị cấp trên hỗ trợ không phải ngõ cụt: có đội xã rảnh thì vẫn đề xuất, người dân đã an
    # toàn thì người đóng sự vụ.
    S.ESCALATED: frozenset({S.ASSIGNED, S.PROPOSED, S.RESOLVED}),
    S.STALE: frozenset({S.TRIAGED, S.RESOLVED}),
    S.REJECTED: frozenset({S.TRIAGED}),
    S.RESOLVED: frozenset(),
}

TERMINAL = frozenset({S.RESOLVED})


@dataclass(frozen=True, slots=True)
class Actor:
    kind: ActorKind
    actor_id: str
    role: Role | None = None

    @property
    def is_commander(self) -> bool:
        return self.kind == ActorKind.HUMAN and self.role == Role.CHI_HUY


SYSTEM = Actor(ActorKind.SYSTEM, "supervisor")


class TransitionError(ValueError):
    """Chuyển trạng thái không hợp lệ hoặc vi phạm bất biến."""


def check_invariants(incident: Incident, to: IncidentState, actor: Actor) -> None:
    """Ném TransitionError nếu việc chuyển sang ``to`` vi phạm bất biến I1, I2, I6."""
    if to not in ALLOWED[incident.state]:
        raise TransitionError(f"không được chuyển {incident.state} → {to}")
    # I1: chỉ người chỉ huy đưa sự vụ vào ASSIGNED
    if to == S.ASSIGNED and not actor.is_commander:
        raise TransitionError("I1: chỉ người có vai trò chỉ huy mới phê duyệt giao đội")
    # I2: CONFIRMED chỉ khi có bằng chứng gọi lại thành công
    if to == S.CONFIRMED and not incident.has_successful_callback:
        raise TransitionError("I2: chỉ gọi lại xác nhận thành công mới được đặt CONFIRMED")
    # I6: chỉ người mới bác bỏ sự vụ
    if to == S.REJECTED and actor.kind != ActorKind.HUMAN:
        raise TransitionError("I6: chỉ con người mới được đưa sự vụ vào REJECTED")
    # I4 (bảng chuyển, dòng 19): đề nghị cấp trên hỗ trợ là quyết định của người chỉ huy; hệ thống
    # chỉ cảnh báo (P1 chưa có đội, P1 quá hạn) và giữ sự vụ ở hàng chờ.
    if to == S.ESCALATED and not actor.is_commander:
        raise TransitionError("I4: chỉ người chỉ huy mới đề nghị cấp trên hỗ trợ; hệ thống chỉ cảnh báo")
    if incident.state == S.ESCALATED and to == S.RESOLVED and actor.kind != ActorKind.HUMAN:
        raise TransitionError("chỉ con người mới đóng sự vụ đã đề nghị cấp trên hỗ trợ")


def transition(
    incident: Incident,
    to: IncidentState,
    *,
    actor: Actor,
    ledger: DecisionLedger,
    reason: str,
    at: datetime | None = None,
    idempotency_key: str | None = None,
) -> Incident:
    """Chuyển trạng thái + ghi đúng một dòng nhật ký (I7). Trả về chính sự vụ đã cập nhật.

    ``idempotency_key``: khóa chống lặp của nút có thể chạy lại (F02 D12), do bên gọi đặt trên bước cuối của nút.
    """
    check_invariants(incident, to, actor)
    prev, prev_updated = incident.state, incident.last_update_at
    with state_unlocked():
        incident.state = to
        if at is not None:
            incident.last_update_at = at
    try:
        _record(incident, prev, to, actor, ledger, reason, at, idempotency_key)
    except BaseException:
        # AC-F01-24: không có chuyển nào thành công mà thiếu bản ghi. Trả sự vụ về như trước rồi báo lỗi lên bên gọi.
        with state_unlocked():
            incident.state = prev
            incident.last_update_at = prev_updated
        raise
    return incident


def _record(
    incident: Incident,
    prev: IncidentState,
    to: IncidentState,
    actor: Actor,
    ledger: DecisionLedger,
    reason: str,
    at: datetime | None,
    idempotency_key: str | None,
) -> None:
    ledger.append(
        actor_kind=actor.kind,
        actor_id=actor.actor_id,
        action=f"STATE:{prev}->{to}",
        incident_id=incident.incident_id,
        payload={"reason": reason, "role": actor.role.value if actor.role else None},
        at=at,
        # F02 T025 (D5): bước do người quyết mang người chịu trách nhiệm; bắt buộc với ->ASSIGNED và ->REJECTED
        approver_id=actor.actor_id if actor.kind == ActorKind.HUMAN else None,
        idempotency_key=idempotency_key,
    )


# ------------------------------------------------------------------ bất biến theo thời gian


def p1_overdue(incident: Incident, now: datetime, minutes: int) -> bool:
    """I4: sự vụ P1 chưa có đội sau ``minutes`` phút → phải cảnh báo lên trên.

    ESCALATED vẫn tính: đề nghị cấp trên hỗ trợ chưa phải là đã có đội tới, nên bàn trực vẫn phải
    thấy cảnh báo. Chặt hơn câu chữ của I4, theo hướng an toàn. REJECTED không tính: con người đã bác bỏ
    (I6), báo cáo nhanh cũng không đếm; tin mới mâu thuẫn mở lại sự vụ về TRIAGED thì nó lại tính quá hạn.
    """
    if incident.triage is None or incident.triage.category != Priority.P1:
        return False
    if incident.state in {S.ASSIGNED, S.EN_ROUTE, S.RESOLVED, S.REJECTED}:
        return False
    return now - incident.first_reported_at > timedelta(minutes=minutes)


def should_go_stale(incident: Incident, now: datetime, hours: float) -> bool:
    """I5: sự vụ chỉ do người thân báo hộ, quá ``hours`` giờ không có xác nhận mới → STALE.

    Trừ P1: STALE rời hàng chờ điều đội, nên P1 không tự sang STALE. Nó ở lại hàng chờ, I4 vẫn cảnh báo; chỉ con người
    hạ mức, bác bỏ hay đóng nó (I3, I6).
    """
    if incident.state != S.TRIAGED or not incident.reported_only_by_relatives:
        return False
    if incident.triage is not None and incident.triage.category == Priority.P1:
        return False
    last = incident.last_confirmed_at or incident.last_update_at
    return now - last > timedelta(hours=hours)
