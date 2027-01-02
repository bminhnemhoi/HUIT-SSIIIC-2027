"""Máy trạng thái sự vụ: 16 trạng thái, chuyển hợp lệ, và các bất biến I1–I7.

Đây là "supervisor tất định" theo nghĩa hẹp: không bước nào được tự đặt trạng thái — mọi thay
đổi đều qua ``transition()``, nơi kiểm tra bất biến và ghi đúng một dòng nhật ký (I7).
Nguồn: đề án mục 4.6, báo cáo mục 5.5.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta

from cuunan.domain.enums import ActorKind, IncidentState, Priority, Role
from cuunan.domain.models import ZONE_BASIS_RULES, Incident, TriageDecision, state_unlocked
from cuunan.ledger import DecisionLedger
from cuunan.nlp.normalize import strip_invisible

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
    S.ASSIGNED: frozenset({S.EN_ROUTE, S.TRIAGED}),
    S.EN_ROUTE: frozenset({S.RESOLVED, S.BLOCKED}),
    S.BLOCKED: frozenset({S.TRIAGED}),
    # Đề nghị cấp trên hỗ trợ không phải ngõ cụt: có đội xã rảnh thì vẫn đề xuất, người dân đã an
    # toàn thì người đóng sự vụ, người chỉ huy rút đề nghị thì sự vụ về hàng chờ xã (F01 T036, D3).
    S.ESCALATED: frozenset({S.ASSIGNED, S.PROPOSED, S.RESOLVED, S.TRIAGED}),
    S.STALE: frozenset({S.TRIAGED, S.RESOLVED}),
    S.REJECTED: frozenset({S.TRIAGED}),
    S.RESOLVED: frozenset(),
}

TERMINAL = frozenset({S.RESOLVED})

# Bảng tác nhân được phép cho từng chuyển (F01 T039, FR-014, data-model.md mục 2.1 cột "GĐ1"). "he_thong": tác nhân hệ
# thống; "nguoi": người với bất kỳ vai trò nào của bàn trực, đội hay quản trị; một ``Role``: người có đúng vai đó. Tác
# nhân mô hình không có ở dòng nào: mô hình chỉ đề xuất, không bao giờ tự chuyển trạng thái.
SYSTEM_ACTOR, ANY_HUMAN = "he_thong", "nguoi"
_DESK = frozenset({Role.TRUC_XA, Role.CHI_HUY})
_FIELD = frozenset({Role.DOI_TRUONG, Role.CHI_HUY})
_CMD = frozenset({Role.CHI_HUY})
_SYS, _HUM, _BOTH = frozenset({SYSTEM_ACTOR}), frozenset({ANY_HUMAN}), frozenset({SYSTEM_ACTOR, ANY_HUMAN})

ALLOWED_ACTORS: dict[tuple[IncidentState, IncidentState], frozenset[str | Role]] = {
    (S.RECEIVED, S.NORMALISED): _SYS,
    (S.NORMALISED, S.NEED_INFO): _SYS,
    (S.NEED_INFO, S.NORMALISED): _BOTH,
    (S.NORMALISED, S.CLUSTERED): _BOTH,
    (S.CLUSTERED, S.UNCONFIRMED): _BOTH,
    (S.UNCONFIRMED, S.CONFIRMED): _HUM,
    (S.UNCONFIRMED, S.TRIAGED): _BOTH,
    (S.CONFIRMED, S.TRIAGED): _SYS,
    (S.TRIAGED, S.REVIEW): _BOTH,
    (S.REVIEW, S.TRIAGED): _HUM,
    (S.REVIEW, S.REJECTED): _DESK,
    (S.TRIAGED, S.PROPOSED): _SYS,
    (S.PROPOSED, S.ASSIGNED): _CMD,
    (S.PROPOSED, S.TRIAGED): _CMD,
    (S.ASSIGNED, S.EN_ROUTE): _FIELD,
    (S.EN_ROUTE, S.RESOLVED): _FIELD,
    (S.EN_ROUTE, S.BLOCKED): _FIELD,
    (S.BLOCKED, S.TRIAGED): _BOTH,
    (S.TRIAGED, S.ESCALATED): _CMD,
    (S.ESCALATED, S.ASSIGNED): _CMD,
    (S.TRIAGED, S.STALE): _BOTH,
    (S.STALE, S.TRIAGED): _BOTH,
    (S.STALE, S.RESOLVED): _HUM,
    (S.REJECTED, S.TRIAGED): _SYS,
    (S.ESCALATED, S.PROPOSED): _SYS,
    (S.ESCALATED, S.RESOLVED): _HUM,
    (S.ESCALATED, S.TRIAGED): _CMD,  # dòng 27 (T036): người chỉ huy trả sự vụ về hàng chờ xã
    (S.ASSIGNED, S.TRIAGED): _CMD,  # dòng 28 (T058): người chỉ huy thu hồi lệnh giao đội, bắt buộc có lý do
}
_HUMAN_ROLES = frozenset(Role)


def actor_may(src: IncidentState, dst: IncidentState, actor: Actor) -> bool:
    """Tác nhân có nằm trong bảng ``ALLOWED_ACTORS`` của chuyển ``src → dst`` không."""
    allowed = ALLOWED_ACTORS[(src, dst)]
    if actor.kind == ActorKind.SYSTEM:
        return SYSTEM_ACTOR in allowed
    if actor.kind != ActorKind.HUMAN or actor.role not in _HUMAN_ROLES:
        return False
    return ANY_HUMAN in allowed or actor.role in allowed


def _allowed_vi(src: IncidentState, dst: IncidentState) -> str:
    parts = sorted(
        f"người {a.value}" if isinstance(a, Role) else "hệ thống" if a == SYSTEM_ACTOR else "người"
        for a in ALLOWED_ACTORS[(src, dst)]
    )
    return ", ".join(parts)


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


def is_recall(src: IncidentState, dst: IncidentState) -> bool:
    """Chuyển thu hồi lệnh giao đội: đội chưa bấm Nhận, sự vụ về hàng chờ điều động."""
    return (src, dst) == (S.ASSIGNED, S.TRIAGED)


def check_invariants(incident: Incident, to: IncidentState, actor: Actor) -> None:
    """Ném TransitionError nếu việc chuyển sang ``to`` vi phạm bất biến I1, I2, I6 (lý do của chuyển thu hồi: ``transition``)."""
    if to not in ALLOWED[incident.state]:
        raise TransitionError(f"không được chuyển {incident.state} → {to}")
    # I1: chỉ người chỉ huy đưa sự vụ vào ASSIGNED
    if to == S.ASSIGNED and not actor.is_commander:
        raise TransitionError("I1: chỉ người có vai trò chỉ huy mới phê duyệt giao đội")
    # I1 (dòng 28): ai được giao đội thì người đó thu hồi; máy chỉ báo đội im lặng, không tự rút lệnh
    if is_recall(incident.state, to) and not actor.is_commander:
        raise TransitionError("I1: chỉ người có vai trò chỉ huy mới thu hồi lệnh giao đội")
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
    # FR-014 (AC-F01-22): sau các bất biến có mã riêng ở trên, bảng tác nhân chặn mọi cặp còn lại.
    if not actor_may(incident.state, to, actor):
        who = actor.kind.value + (f" {actor.role.value}" if actor.role else "")
        raise TransitionError(
            f"bảng tác nhân: {who} không được chuyển {incident.state} → {to}; "
            f"được phép: {_allowed_vi(incident.state, to)}"
        )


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
    if is_recall(incident.state, to) and not strip_invisible(reason).strip():
        raise TransitionError("I1: thu hồi lệnh giao đội phải ghi lý do")
    prev, prev_updated = incident.state, incident.last_update_at
    with state_unlocked():
        incident.state = to
        if at is not None:
            # đồng hồ máy chủ có thể bị chỉnh lùi: giờ cập nhật không lùi theo, nhật ký vẫn ghi đúng ``at``
            incident.last_update_at = max(prev_updated, at)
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


# Câu bắt buộc của AC-F01-14 trên quyết định P1 được giữ khi hệ thống tính lại ra mức thấp hơn.
P1_HOLD_VI = "hệ thống đề xuất hạ mức, chờ người quyết"
_RATIONALE_MAX = 800


def keep_p1_floor(old: TriageDecision | None, new: TriageDecision) -> tuple[TriageDecision, bool]:
    """Sàn P1 (I3, AC-F01-14, data-model mục 2.4): hệ thống không tự hạ một sự vụ đang P1.

    Trả ``(quyết định, có giữ không)``. Không giữ, trả nguyên ``new``, khi chưa có quyết định cũ, quyết định cũ không phải
    P1, quyết định mới vẫn là P1, hoặc quyết định mới do người đặt (đã qua POL-001). Còn lại giữ ``old`` (mức P1, người
    đã quyết và lý do của người nếu có), nhận số đo mới của ``new``, giữ luật tính mạng cũ cộng luật mới, ghi câu đề xuất
    hạ mức và mức hệ thống tính ra. Hàm thuần: không sửa ``old``; bản giữ được kiểm lại bằng ``model_validate``.
    """
    if old is None or old.category != Priority.P1 or new.category == Priority.P1:
        return new, False
    if new.decided_by == ActorKind.HUMAN:
        return new, False
    shown = "chờ người duyệt" if new.category == Priority.CHO_NGUOI_DUYET else new.category.value
    who = f", người trực đã quyết: {old.override_reason}" if old.decided_by == ActorKind.HUMAN else ""
    note = (
        f"P1 (giữ nguyên{who}): {P1_HOLD_VI}. Tin mới khiến hệ thống tính lại ra {shown}, nhưng chỉ con người"
        " được hạ P1 (POL-001). Lần tính lại: "
    )
    # căn cứ của P1 vẫn hiện, kèm nhãn nếu căn cứ đó chỉ dựa vào vùng ngập minh họa hay vị trí gần đúng
    life = [h for h in old.rule_hits if h.startswith("R_TINH_MANG") or h in ZONE_BASIS_RULES]
    held = old.model_dump()
    held.update(
        urgency=new.urgency,
        credibility=new.credibility,
        actionability=new.actionability,
        criteria=new.criteria,
        evidence_ids=new.evidence_ids,
        rule_hits=list(dict.fromkeys([*life, *new.rule_hits])),
        rationale_vi=(note + new.rationale_vi)[:_RATIONALE_MAX],
    )
    return TriageDecision.model_validate(held), True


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
