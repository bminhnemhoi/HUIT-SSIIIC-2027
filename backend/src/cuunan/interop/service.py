"""Chuyển một việc an ninh sang bàn 113 mô phỏng (F36, contracts/handoff-v1.md, bản cắt gọn 24/12/2026).

Cán bộ trực chọn loại việc, xem đúng từng trường sẽ gửi, rồi đề xuất. Đề xuất vào hàng "Chờ người có thẩm quyền" của F18:
chỉ người chỉ huy duyệt, quá 30 phút thì hết hạn, và chưa duyệt thì bàn kia không nhận gì. Duyệt chỉ ghi thẻ là "đã duyệt" cùng
giao dịch với kho; việc gửi là bước sau (``pump``), nên tắt máy giữa hai bước thì lần khởi động sau gửi tiếp, với cùng khóa
chống trùng nên bàn nhận không có hai thẻ.

Không hàm nào ở đây sửa sự vụ: mã tiếp nhận và trạng thái của bàn kia chỉ để hiện. Gửi điện tử chỉ bổ sung cho cuộc gọi, nên
mọi câu trả về đều nhắc gọi 113, và hết lượt thử thì nói thẳng "Chưa gửi được, hãy gọi 113".
"""

from __future__ import annotations

import logging
import threading
from collections.abc import Callable
from datetime import datetime, timedelta
from typing import TYPE_CHECKING, Any, Literal

from cuunan.auth.permissions import is_allowed
from cuunan.domain.enums import ActorKind, Verdict
from cuunan.domain.models import Incident, PendingPolicyAction, ProposedAction
from cuunan.domain.state_machine import Actor
from cuunan.interop.handoff import build_body, describe, idempotency_key, refusal
from cuunan.interop.models import (
    CALL_OF,
    KIND_VI,
    PARTNER_ID,
    STATUS_ORDER,
    STATUS_VI,
    DeskReceipt,
    DeskStatusOut,
    HandoffBody,
    HandoffKind,
    HandoffOut,
    HandoffPreview,
    HandoffTargetsOut,
    KindOut,
    PartnerHandoff,
)
from cuunan.interop.sim import (
    MODE_VI,
    PARTNER_NAME_VI,
    SOURCE_VI,
    DeskError,
    DeskMode,
    PartnerDesk,
    SimulatedDesk113,
    canonical,
    digest,
)
from cuunan.policy import PolicyViolationError
from cuunan.policy.rules import pol_019_gui_doi_tac as pol_019
from cuunan.service.fields import CLOSED

if TYPE_CHECKING:
    from cuunan.service.center import CommandCenter

log = logging.getLogger(__name__)

PROPOSE_OP = "interop.send.propose"
SIMULATOR_OP = "interop.simulator"
ACTOR_ID = "interop"  # tác nhân hệ thống của các bản ghi gửi (F02 data-model.md mục 3.4)
MAX_ATTEMPTS = 8  # [Mục tiêu] contracts/partner-adapters.md mục 2; lùi dần 2, 4, 8… tới 60 giây
SEND_WINDOW = timedelta(hours=1)  # hạn dùng của gói (contracts/handoff-v1.md mục 2): thẻ cũ hơn thì không gửi
BAD_REPLY = "TRA_LOI_SAI_KHUON"

FAILED_VI = "Chưa gửi được, hãy gọi 113"
CALL_FIRST_VI = "Gọi 113 ngay nếu chưa gọi: thẻ điện tử chỉ bổ sung cho cuộc gọi"
STATE_VI = {
    "cho_duyet": "Chờ người chỉ huy duyệt, chưa gửi gì",
    "tu_choi_duyet": "Người chỉ huy từ chối, không gửi",
    "het_han": "Hết hạn chờ duyệt, không gửi",
    "da_duyet": "Đã duyệt, sắp gửi",
    "dang_gui": "Đang gửi lại",
    "da_gui": "Bàn 113 mô phỏng đã nhận thẻ",
    "that_bai": FAILED_VI,
}
CLOSED_VI = "Sự vụ đã đóng hoặc đã gộp vào sự vụ khác, không lập thẻ gửi 113"
STALE_VI = "Dữ liệu sự vụ đã đổi từ lúc đề xuất nên chưa gửi gì. Hãy đề xuất lại; gọi 113 ngay nếu chưa gọi"

ShownState = Literal["cho_duyet", "tu_choi_duyet", "het_han", "da_duyet", "dang_gui", "da_gui", "that_bai"]


class HandoffRefusedError(ValueError):
    """Việc không thuộc 113. ``call`` là số phải gọi (API: 409)."""

    def __init__(self, message_vi: str, call: str) -> None:
        super().__init__(message_vi)
        self.call = call


class InteropService:
    def __init__(self, center: CommandCenter, desk: PartnerDesk | None = None) -> None:
        self._c = center
        self.desk: PartnerDesk = desk if desk is not None else SimulatedDesk113()
        self._pumping = threading.Lock()

    def attach(self, keep: Callable[..., None]) -> None:
        """Thẻ, và sổ của bàn mô phỏng, được kho bền ghi cùng giao dịch với hàng chờ duyệt."""
        keep("partner_handoffs", PartnerHandoff, lambda: self._cards, self._cards.update)
        if isinstance(self.desk, SimulatedDesk113):
            self.desk.attach(keep)

    @property
    def _cards(self) -> dict[str, PartnerHandoff]:
        return self._c.store.partner_handoffs

    # ------------------------------------------------------------------ xem trước, đề xuất
    @staticmethod
    def targets() -> HandoffTargetsOut:
        return HandoffTargetsOut(
            partner_id=PARTNER_ID,
            partner_name_vi=PARTNER_NAME_VI,
            kinds=[
                KindOut(
                    code=k, label_vi=KIND_VI[k], can_send=k.value in pol_019.SECURITY_KINDS, call=CALL_OF[k]
                )
                for k in HandoffKind
            ],
            field_names=list(HandoffBody.model_fields),
        )

    def preview(
        self, incident_id: str, kind: HandoffKind, actor: Actor, adapter: str = "simulator"
    ) -> HandoffPreview:
        """Đúng các trường sẽ gửi, hoặc lý do không gửi được kèm số phải gọi. Chỉ đọc: không ghi gì, không gửi gì."""
        with self._c.store.lock:
            inc = self._c.incident(incident_id)
            self._c.check_role(PROPOSE_OP, actor, incident_id)
            out: dict[str, Any] = {
                "incident_id": incident_id,
                "partner_id": PARTNER_ID,
                "partner_name_vi": PARTNER_NAME_VI,
                "call": CALL_OF[kind],
            }
            no = (CLOSED_VI, CALL_OF[kind]) if self._closed(inc) else refusal(inc, kind)
            body = None
            if no is None:
                body = build_body(inc, kind)
                verdict = pol_019.evaluate(self._action(incident_id, "", actor, adapter, body=body))
                if verdict is not None and verdict.verdict == Verdict.CHAN:
                    no = (verdict.reason_vi, CALL_OF[kind])
            if no is not None or body is None:
                reason, call = no or (CLOSED_VI, CALL_OF[kind])
                hint = f"Gọi {call} ngay nếu chưa gọi"
                return HandoffPreview.model_validate(
                    out | {"can_send": False, "refusal_vi": reason, "call": call, "call_hint_vi": hint}
                )
            hidden = self._hidden(inc, actor)
            return HandoffPreview(
                **out,
                can_send=True,
                call_hint_vi=CALL_FIRST_VI,
                fields=describe(body, hidden),
                body=_masked(body, hidden),
                hidden_fields=hidden,
            )

    def propose(
        self, incident_id: str, kind: HandoffKind, actor: Actor, adapter: str = "simulator"
    ) -> tuple[HandoffOut, bool]:
        """Lập thẻ và đưa vào hàng chờ duyệt; chưa gửi gì. Trả ``(thẻ, có phải thẻ mới)``.

        Mỗi sự vụ có tối đa một thẻ chờ duyệt: người thứ hai đề xuất đúng nội dung đó nhận lại thẻ đang chờ; dữ liệu hay
        loại việc đã đổi thì thẻ mới thay thẻ cũ. Thẻ đã gửi mà dữ liệu chưa đổi thì trả lại thẻ đó, không gửi lần hai.
        """
        c = self._c
        with c.store.lock:
            inc = c.incident(incident_id)
            c.check_role(PROPOSE_OP, actor, incident_id)
            if adapter != "simulator":  # chưa có kết nối thật: POL-019 chặn và ghi nhật ký
                raise PolicyViolationError(c.policy.check(self._action(incident_id, "", actor, adapter)))
            if self._closed(inc):
                raise ValueError(CLOSED_VI)
            if (no := refusal(inc, kind)) is not None:
                raise HandoffRefusedError(*no)
            body, now = build_body(inc, kind), c.now()
            mine = [h for h in self._cards.values() if h.incident_id == incident_id]
            live = [h for h in mine if self._state(h) in ("cho_duyet", "da_duyet", "dang_gui", "da_gui")]
            last = max(live, key=lambda h: (h.card_version, h.proposed_at), default=None)
            if last is not None and last.body == body:
                return self._view(last, actor), False
            waiting = next((h for h in live if h.state == "cho_duyet"), None)
            prior = max(mine, key=lambda h: h.card_version, default=None)
            # Phiên bản chỉ tăng khi nội dung đổi: gửi lại đúng nội dung cũ thì cùng khóa, bàn nhận nhận ra là một thẻ
            version = 1 if prior is None else prior.card_version + (prior.body != body)
            card = PartnerHandoff(
                incident_id=incident_id,
                card_version=version,
                idempotency_key=idempotency_key(incident_id, version),
                body=body,
                proposed_by=actor.actor_id,
                proposed_at=now,
            )
            self._cards[card.handoff_id] = card
            action = self._action(incident_id, card.handoff_id, actor, adapter)
            decision = c.policy.check(action)
            # Còn lại chỉ là CHAN: chưa có người duyệt thì luật không bao giờ cho qua
            if decision.verdict != Verdict.HOI_NGUOI:
                del self._cards[card.handoff_id]
                raise PolicyViolationError(decision)
            if waiting is not None:
                self._supersede(waiting, card, now)
            action_id = c._ask_human(action, decision)
            self._cards[card.handoff_id] = card = card.model_copy(update={"action_id": action_id})
            self._log(
                "INTEROP:HANDOFF_PROPOSED",
                card,
                now,
                {
                    "card_version": version,
                    "kind": kind.value,
                    "field_names": list(HandoffBody.model_fields),
                    "includes_contact": False,
                    "action_id": action_id,
                },
                actor=actor,
            )
            self._emit(card, now)
            return self._view(card, actor), True

    def _supersede(self, old: PartnerHandoff, new: PartnerHandoff, now: datetime) -> None:
        """Thẻ chờ duyệt đã cũ: cho mục của nó hết hạn ngay, để người chỉ huy chỉ còn một mục đúng dữ liệu hiện nay."""
        self._cards[old.handoff_id] = old.model_copy(update={"replaced_by": new.handoff_id})
        item = self._c.store.pending.get(old.action_id or "")
        if item is not None and item.status == "CHO":
            self._c.store.pending[item.action_id] = item.model_copy(update={"expires_at": now})

    # ------------------------------------------------------------------ duyệt
    def approved(self, item: PendingPolicyAction, approver: Actor) -> dict[str, Any]:
        """(Dưới khóa kho, gọi từ hàng chờ duyệt) Ghi thẻ là đã duyệt; ``pump`` gửi sau. Dữ liệu sự vụ đã đổi thì không
        duyệt được: thẻ sẽ chỉ sai chỗ hay sai số người, và đề xuất lại chỉ mất một lần bấm."""
        c, now = self._c, self._c.now()
        card = self._cards.get(str(item.action.payload.get("handoff_id")))
        if card is None or card.state != "cho_duyet":
            raise ValueError("Thẻ này không còn chờ duyệt")
        inc, kind = c.incident(card.incident_id), HandoffKind(card.body.security_kind)
        if self._closed(inc):
            raise ValueError(CLOSED_VI)
        if (no := refusal(inc, kind)) is not None:
            raise HandoffRefusedError(*no)
        if build_body(inc, kind) != card.body:
            raise ValueError(STALE_VI)
        signed = card.model_copy(
            update={
                "state": "da_duyet",
                "approved_by": approver.actor_id,
                "approved_role": approver.role,
                "approved_at": now,
                "next_attempt_at": now,
            }
        )
        self._cards[card.handoff_id] = signed  # POL-019 đọc người duyệt từ đây
        decision = c.policy.check(self._action(card.incident_id, card.handoff_id, approver))
        if not decision.allowed:
            self._cards[card.handoff_id] = card
            raise PolicyViolationError(decision)
        for old in [h for h in self._cards.values() if h.incident_id == card.incident_id]:
            if old.state == "da_duyet" and old.handoff_id != card.handoff_id:
                self._fail(old, "CO_BAN_MOI", now)  # bản cũ còn đang thử gửi thì thôi
        self._log(
            "INTEROP:HANDOFF_APPROVED",
            signed,
            now,
            {"includes_contact": False, "action_id": item.action_id, **decision.trace},
            actor=approver,
            approver_id=approver.actor_id,
        )
        self._emit(signed, now)
        return {"handoff_id": card.handoff_id, "partner_id": PARTNER_ID, "simulated": True}

    # ------------------------------------------------------------------ gửi
    def pump(self) -> int:
        """Gửi các thẻ đã duyệt tới hạn và hỏi trạng thái các thẻ đã gửi; trả số thẻ bàn kia vừa nhận.

        Bàn mô phỏng ở ngay trong máy nên chạy ở mọi chế độ, kể cả OFFLINE. Luồng khác đang gửi thì bỏ lượt này.
        """
        if not self._pumping.acquire(blocking=False):
            return 0
        try:
            with self._c.store.lock:
                due = [h.handoff_id for h in self._cards.values() if h.state == "da_duyet"]
                watched = [
                    h.handoff_id
                    for h in self._cards.values()
                    if h.state == "da_gui" and len(h.statuses) < len(STATUS_ORDER)
                ]
            sent = sum(self._send(handoff_id) for handoff_id in due)
            for handoff_id in watched:
                self._watch(handoff_id)
            return sent
        finally:
            self._pumping.release()

    def _send(self, handoff_id: str) -> bool:
        c = self._c
        with c.store.lock:
            card, now = self._cards.get(handoff_id), c.now()
            if card is None or card.state != "da_duyet":
                return False
            if card.next_attempt_at is not None and now < card.next_attempt_at:
                return False
            if (stop := self._no_longer_sendable(card, now)) is not None:
                self._fail(card, stop, now)
                return False
            # Đếm lượt trước khi gọi: tắt máy giữa lúc gọi thì lượt đó vẫn tính, và lần sau gửi lại cùng khóa
            card = card.model_copy(update={"attempts": card.attempts + 1})
            self._cards[handoff_id] = card
        raw = canonical(card.body)
        try:  # ngoài khóa kho: bàn kia chậm thì bàn trực vẫn chạy
            receipt = self.desk.deliver(card.idempotency_key, raw, digest(raw), now)
        except DeskError as exc:
            self._not_sent(handoff_id, exc)
            return False
        except Exception:
            log.exception("bàn nhận lỗi khi giao thẻ %s", handoff_id)
            self._not_sent(handoff_id, DeskError("LOI_KHONG_RO", retry=True))
            return False
        self._received(handoff_id, receipt)
        return True

    def _no_longer_sendable(self, card: PartnerHandoff, now: datetime) -> str | None:
        """Điều kiện kiểm lại trước MỖI lần gửi, vì thẻ có thể đã nằm chờ qua một lần khởi động lại."""
        if card.approved_at is None or card.approved_by is None or now - card.approved_at > SEND_WINDOW:
            return "QUA_HAN_GUI"
        inc = self._c.store.incidents.get(card.incident_id)
        if inc is None or self._closed(inc):
            return "SU_VU_DA_DONG"
        approver = Actor(ActorKind.HUMAN, card.approved_by, card.approved_role)
        if not self._c.policy.check(self._action(card.incident_id, card.handoff_id, approver)).allowed:
            return "LUAT_CHAN"
        return None

    def _received(self, handoff_id: str, receipt: DeskReceipt) -> None:
        with self._c.store.lock:
            card, now = self._cards.get(handoff_id), self._c.now()
            if card is None:
                return  # dữ liệu demo vừa làm mới
            card = card.model_copy(update={"state": "da_gui", "receipt": receipt, "last_error": None})
            self._cards[handoff_id] = card
            self._log("INTEROP:DELIVERY_ATTEMPT", card, now, {"attempt": card.attempts, "outcome": "ok"})
            self._log("INTEROP:HANDOFF_SENT", card, now, {"card_version": card.card_version})
            self._log("INTEROP:HANDOFF_ACK", card, now, {"acceptance_code": receipt.acceptance_code})
            self._emit(card, now)

    def _not_sent(self, handoff_id: str, error: DeskError) -> None:
        with self._c.store.lock:
            card, now = self._cards.get(handoff_id), self._c.now()
            if card is None or card.state != "da_duyet":  # vừa bị thay bằng bản mới hơn trong lúc đang gọi
                return
            final = (
                not error.retry
                or card.attempts >= MAX_ATTEMPTS
                or (error.code == BAD_REPLY and card.last_error == BAD_REPLY)  # sai khuôn: thử lại một lần
            )
            outcome = "fail" if final else "retry"
            self._log(
                "INTEROP:DELIVERY_ATTEMPT",
                card,
                now,
                {"attempt": card.attempts, "outcome": outcome, "error": error.code},
            )
            if final:
                self._fail(card, error.code, now)
                return
            wait = timedelta(seconds=min(2**card.attempts, 60))
            card = card.model_copy(update={"last_error": error.code, "next_attempt_at": now + wait})
            self._cards[handoff_id] = card
            self._emit(card, now)

    def _fail(self, card: PartnerHandoff, code: str, now: datetime) -> None:
        card = card.model_copy(update={"state": "that_bai", "last_error": code, "next_attempt_at": None})
        self._cards[card.handoff_id] = card
        self._log("INTEROP:DELIVERY_FAILED", card, now, {"attempts": card.attempts, "last_error": code})
        self._emit(card, now)

    def _watch(self, handoff_id: str) -> None:
        """Trạng thái mới bàn kia báo. Chỉ đi tới, chỉ ghi vào thẻ và nhật ký, không đụng tới sự vụ."""
        c = self._c
        with c.store.lock:
            card, now = self._cards.get(handoff_id), c.now()
        if card is None:
            return
        try:
            reported = self.desk.statuses(card.idempotency_key, now)
        except DeskError:
            return  # hỏi lại ở lượt sau
        with c.store.lock:
            card = self._cards.get(handoff_id)
            if card is None:
                return
            for status in reported:
                seen = STATUS_ORDER.index(card.statuses[-1].status) if card.statuses else -1
                if STATUS_ORDER.index(status.status) <= seen:
                    continue
                card = card.model_copy(update={"statuses": (*card.statuses, status)})
                self._cards[handoff_id] = card
                self._log(
                    "INTEROP:HANDOFF_STATUS",
                    card,
                    now,
                    {"status": status.status, "partner_at": status.at.isoformat()},
                )
                self._emit(card, now, "handoff.status")

    # ------------------------------------------------------------------ đọc
    def cards(self, actor: Actor, incident_id: str | None = None) -> list[HandoffOut]:
        with self._c.store.lock:
            return [
                self._view(h, actor)
                for h in sorted(self._cards.values(), key=lambda h: (h.proposed_at, h.card_version))
                if incident_id in (None, h.incident_id) and self._c.sees(actor, h.incident_id)
            ]

    def card(self, handoff_id: str, actor: Actor) -> HandoffOut:
        from cuunan.service.center import NotFoundError

        with self._c.store.lock:
            card = self._cards.get(handoff_id)
            if card is None:
                raise NotFoundError(handoff_id)
            self._c.check_scope(PROPOSE_OP, actor, card.incident_id)
            return self._view(card, actor)

    def text_of(self, handoff_id: str, viewer: Actor) -> str | None:
        """Các dòng của thẻ cho hàng chờ duyệt: người duyệt phải đọc đúng thứ sẽ rời bàn trực. Vai không xem được thẻ thì
        không có gì; thẻ đã xóa theo hạn lưu cũng vậy."""
        with self._c.store.lock:
            card = self._cards.get(handoff_id)
            if card is None or not is_allowed(PROPOSE_OP, viewer):
                return None
            return "\n".join(f"{f.label_vi}: {f.value_vi}" for f in self._view(card, viewer).fields)

    def forget(self, incident_id: str) -> None:
        """(Dưới khóa kho) Sự vụ quá hạn lưu: bỏ các thẻ có vị trí của nó. Nhật ký vẫn giữ ai duyệt và mã tiếp nhận."""
        for handoff_id in [k for k, h in self._cards.items() if h.incident_id == incident_id]:
            del self._cards[handoff_id]
        if isinstance(self.desk, SimulatedDesk113):
            self.desk.forget(incident_id)

    def _state(self, card: PartnerHandoff) -> ShownState:
        if card.state == "da_duyet" and card.attempts:
            return "dang_gui"
        if card.state != "cho_duyet":
            return card.state
        item = self._c.store.pending.get(card.action_id or "")
        if item is None or item.status == "HET_HAN" or (item.expires_at and item.expires_at <= self._c.now()):
            return "het_han" if item is None or item.status in ("CHO", "HET_HAN") else "tu_choi_duyet"
        return "tu_choi_duyet" if item.status == "TU_CHOI" else "cho_duyet"

    def _view(self, card: PartnerHandoff, viewer: Actor) -> HandoffOut:
        inc = self._c.store.incidents.get(card.incident_id)
        hidden = self._hidden(inc, viewer) if inc is not None else []
        state = self._state(card)
        item = self._c.store.pending.get(card.action_id or "")
        drift = []
        if inc is not None:
            current = build_body(inc, HandoffKind(card.body.security_kind))
            drift = [
                name
                for name in HandoffBody.model_fields
                if name not in hidden and getattr(current, name) != getattr(card.body, name)
            ]
        return HandoffOut(
            handoff_id=card.handoff_id,
            incident_id=card.incident_id,
            partner_id=card.partner_id,
            partner_name_vi=PARTNER_NAME_VI,
            card_version=card.card_version,
            action_id=card.action_id,
            state=state,
            state_vi=STATE_VI[state],
            fields=describe(card.body, hidden),
            body=_masked(card.body, hidden),
            hidden_fields=hidden,
            proposed_by=card.proposed_by,
            proposed_at=card.proposed_at,
            expires_at=item.expires_at if item is not None else None,
            replaced_by=card.replaced_by,
            approved_by=card.approved_by,
            approved_at=card.approved_at,
            attempts=card.attempts,
            acceptance_code=card.receipt.acceptance_code if card.receipt else None,
            received_at=card.receipt.received_at if card.receipt else None,
            statuses=[
                DeskStatusOut(status=s.status, status_vi=STATUS_VI[s.status], at=s.at, source_vi=SOURCE_VI)
                for s in card.statuses
            ],
            data_drift=drift,
            call_hint_vi=self._hint(card, state),
        )

    @staticmethod
    def _hint(card: PartnerHandoff, state: ShownState) -> str:
        if state == "that_bai":
            return FAILED_VI
        if state == "dang_gui" and card.last_error is not None:
            return f"{FAILED_VI}. Hệ thống còn thử lại (đã {card.attempts}/{MAX_ATTEMPTS} lần)"
        if state == "da_gui":
            return "Đây là bàn mô phỏng, 113 thật chưa biết việc này: gọi 113 nếu chưa gọi"
        return CALL_FIRST_VI

    # ------------------------------------------------------------------ bàn mô phỏng
    def desk_view(self, actor: Actor) -> dict[str, Any]:
        """Chế độ của bàn mô phỏng và những thẻ nó đã nhận, để người xem thấy đúng thứ đã rời bàn trực."""
        assert isinstance(self.desk, SimulatedDesk113)
        with self._c.store.lock:
            return {
                "partner_id": PARTNER_ID,
                "partner_name_vi": PARTNER_NAME_VI,
                "simulated": True,
                "mode": self.desk.mode,
                "mode_vi": MODE_VI[self.desk.mode],
                "received": [
                    entry.model_dump(mode="json", exclude={"sha256"})
                    for entry in self.desk.book.values()
                    if entry.body is not None and self._may_read(actor, entry.body.incident_id)
                ],
            }

    def _may_read(self, actor: Actor, incident_id: str) -> bool:
        """Đúng phạm vi, và không lộ mức cho người chưa đánh giá độc lập (F13)."""
        inc = self._c.store.incidents.get(incident_id)
        return self._c.sees(actor, incident_id) and (inc is None or not self._hidden(inc, actor))

    def set_desk_mode(self, mode: DeskMode, actor: Actor) -> dict[str, Any]:
        """Bật, tắt một kiểu hỏng của bàn mô phỏng để diễn tập. Chỉ đổi bàn mô phỏng, chỉ khi đang diễn tập."""
        c = self._c
        assert isinstance(self.desk, SimulatedDesk113)
        with c.store.lock:
            c.check_role(SIMULATOR_OP, actor)
            if not c.rehearsal_mode:
                raise ValueError("Đang vận hành với dữ liệu thật: không đổi bàn mô phỏng")
            self.desk.mode = mode
            c.ledger.append(
                actor_kind=actor.kind,
                actor_id=actor.actor_id,
                action="INTEROP:SIM_MODE",
                payload={"partner_id": PARTNER_ID, "mode": mode, "simulated": True},
                at=c.now(),
            )
            return self.desk_view(actor)

    # ------------------------------------------------------------------ nội bộ
    def _action(
        self,
        incident_id: str,
        handoff_id: str,
        actor: Actor,
        adapter: str = "simulator",
        body: HandoffBody | None = None,
    ) -> ProposedAction:
        """Hành động ``GUI_DOI_TAC`` cho POL-019. ``body`` chỉ dùng ở bước xem trước; khi qua cổng, bộ nạp ngữ cảnh lấy nội
        dung và người duyệt từ thẻ trong kho. Hàng chờ vì vậy không giữ bản chép nào của vị trí."""
        payload: dict[str, Any] = {
            "handoff_id": handoff_id,
            "partner_id": PARTNER_ID,
            "adapter_kind": adapter,
            "doc_status": "Exercise" if self._c.rehearsal_mode else "Actual",
            "includes_contact": False,
        }
        if body is not None:
            payload["body"] = body.model_dump(mode="json")
        return ProposedAction(
            action="GUI_DOI_TAC",
            actor_kind=actor.kind,
            actor_id=actor.actor_id,
            actor_role=actor.role,
            incident_id=incident_id,
            payload=payload,
        )

    @staticmethod
    def _closed(inc: Incident) -> bool:
        return inc.state in CLOSED or inc.merged_into is not None

    def _hidden(self, inc: Incident, viewer: Actor) -> list[str]:
        return ["priority"] if self._c.blind.hides(inc, viewer.actor_id) else []

    def _log(
        self,
        action: str,
        card: PartnerHandoff,
        now: datetime,
        payload: dict[str, Any],
        *,
        actor: Actor | None = None,
        approver_id: str | None = None,
    ) -> None:
        """Mọi bản ghi mang cờ ``simulated``; không vị trí, không tên xã, không mức, không nội dung thẻ."""
        self._c.ledger.append(
            actor_kind=actor.kind if actor else ActorKind.SYSTEM,
            actor_id=actor.actor_id if actor else ACTOR_ID,
            action=action,
            incident_id=card.incident_id,
            payload={"handoff_id": card.handoff_id, "partner_id": PARTNER_ID, "simulated": True, **payload},
            at=now,
            approver_id=approver_id,
        )

    def _emit(self, card: PartnerHandoff, now: datetime, kind: str = "handoff.state") -> None:
        data: dict[str, Any] = {
            "handoff_id": card.handoff_id,
            "incident_id": card.incident_id,
            "simulated": True,
        }
        data["state"] = self._state(card)
        if card.statuses:
            data["status"] = card.statuses[-1].status
        self._c.store.emit(kind, now, data)


def _masked(body: HandoffBody, hidden: list[str]) -> HandoffBody:
    return body.model_copy(update=dict.fromkeys(hidden)) if hidden else body
