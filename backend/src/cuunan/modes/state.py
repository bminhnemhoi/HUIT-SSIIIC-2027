"""Trạng thái chế độ vận hành lúc chạy và dịch vụ đổi chế độ (F19 T011, T015, T016).

``ModeState`` giữ chế độ hiện tại trong bộ nhớ (khởi động lại luôn về chế độ cấu hình, AC-F19-10); mọi nơi đọc cùng một
giá trị qua ``get()``. Chỉ ``ModeService`` đổi nó, theo thứ tự ở ``data-model.md`` mục 5: cổng chính sách (POL-013) trước,
rồi so ``from_mode`` với chế độ hiện tại và đặt trong cùng một khóa, rồi ghi nhật ký và phát sự kiện.
"""

from __future__ import annotations

import threading
from collections.abc import Callable
from dataclasses import dataclass, replace
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from cuunan.config import OperatingMode
from cuunan.domain.enums import ActorKind
from cuunan.domain.models import ProposedAction
from cuunan.domain.state_machine import Actor
from cuunan.ledger import DecisionLedger
from cuunan.ledger.redact import redact_free_text
from cuunan.nlp.normalize import strip_invisible
from cuunan.policy import PolicyEngine
from cuunan.store.memory import MemoryStore

Kind = Literal["khoi_dong", "tay", "tu_dong"]
Direction = Literal["ha", "nang", "giu"]
_RANK = {OperatingMode.OFFLINE: 0, OperatingMode.DEGRADED: 1, OperatingMode.ONLINE: 2}
STARTUP_ACTOR = "khoi-dong"
STARTUP_REASON = "chế độ cấu hình khi khởi động"


def direction_of(from_mode: OperatingMode, to_mode: OperatingMode) -> Direction:
    """Hạ, nâng hay giữ, tính bằng thứ hạng OFFLINE 0 < DEGRADED 1 < ONLINE 2."""
    a, b = _RANK[from_mode], _RANK[to_mode]
    return "giu" if a == b else ("ha" if b < a else "nang")


class ModeChangeRequest(BaseModel):
    """Thân của ``POST /api/mode``. Người đổi lấy từ danh tính của lời gọi, không lấy từ thân."""

    model_config = ConfigDict(extra="forbid", strict=False)

    from_mode: OperatingMode
    to_mode: OperatingMode
    reason: str = Field(max_length=300)

    @field_validator("reason")
    @classmethod
    def _reason_has_content(cls, v: str) -> str:
        v = strip_invisible(v).strip()  # như POL-001: ký tự vô hình không phải là lý do
        if len(v) < 3:
            raise ValueError("lý do phải có ít nhất 3 ký tự")
        return v


@dataclass(frozen=True, slots=True)
class ModeSnapshot:
    mode: OperatingMode
    changed_at: datetime
    changed_by: str
    reason: str
    kind: Kind
    upgrade_suggested: bool = False


class ModeConflictError(Exception):
    """``from_mode`` không còn là chế độ hiện tại (người khác đã đổi trước); API trả 409."""

    def __init__(self, current: OperatingMode) -> None:
        super().__init__(f"Chế độ đã được đổi sang {current.value} trước lệnh này")
        self.current = current


class ModeState:
    def __init__(self, mode: OperatingMode, at: datetime) -> None:
        self._lock = threading.Lock()
        self._snap = ModeSnapshot(mode, at, f"system:{STARTUP_ACTOR}", STARTUP_REASON, "khoi_dong")

    def get(self) -> ModeSnapshot:
        with self._lock:
            return self._snap

    def restore(self, snap: ModeSnapshot) -> None:
        """Đặt lại bản chụp cũ khi ghi nhật ký thất bại giữa chừng (chỉ ``ModeService`` gọi, trong khóa của nó)."""
        with self._lock:
            self._snap = snap

    @property
    def mode(self) -> OperatingMode:
        return self.get().mode

    def set_upgrade_suggested(self, seen: ModeSnapshot, value: bool) -> bool:
        """Bật hoặc tắt đề nghị nâng (F19 US4) nếu chế độ chưa đổi kể từ bản chụp ``seen``. Mọi lần đổi chế độ tạo bản chụp
        mới với cờ tắt, nên đề nghị cũ không sống sót qua một lần đổi. Trả ``True`` khi cờ thật sự lật."""
        with self._lock:
            if self._snap is not seen or self._snap.upgrade_suggested == value:
                return False
            self._snap = replace(self._snap, upgrade_suggested=value)
            return True

    def compare_and_set(
        self, from_mode: OperatingMode, to_mode: OperatingMode, by: str, reason: str, kind: Kind, at: datetime
    ) -> bool:
        with self._lock:
            if self._snap.mode != from_mode:
                return False
            if from_mode == to_mode:  # giữ nguyên: không phải một lần đổi, giữ nguyên giờ và người đổi cũ
                return True
            self._snap = ModeSnapshot(to_mode, at, by, reason, kind)
            return True


def _by(actor: Actor) -> str:
    role = actor.role.value if actor.role else "khong-vai"
    return (
        f"{actor.kind.value}:{actor.actor_id}:{role}"
        if actor.kind == ActorKind.HUMAN
        else f"system:{actor.actor_id}"
    )


class ModeService:
    def __init__(
        self,
        state: ModeState,
        policy: PolicyEngine,
        ledger: DecisionLedger,
        store: MemoryStore,
        now: Callable[[], datetime],
        note: Callable[[], str] = lambda: "",
        on_offline: Callable[[], None] = lambda: None,
    ) -> None:
        self._state, self._policy, self._ledger, self._store, self._now = state, policy, ledger, store, now
        self._note, self._on_offline = note, on_offline
        # Một lệnh đổi chế độ là một đoạn găng: đặt trạng thái, ghi nhật ký, phát sự kiện theo đúng thứ tự chuyển trạng thái.
        self._change_lock = threading.RLock()

    def record_startup(self, note: str = "") -> None:
        """Ghi chế độ lúc khởi động. Làm mới dữ liệu demo không ghi lại: chuỗi mới chỉ có ``LEDGER:CHUOI_MOI`` (hợp đồng
        F02); mỗi bản ghi ``EXTRACT`` tự mang chế độ đã dùng nên vẫn tra được chế độ của từng tin."""
        snap = self._state.get()
        self._ledger.append(
            actor_kind=ActorKind.SYSTEM,
            actor_id=STARTUP_ACTOR,
            action="MODE:KHOI_DONG",
            payload={"mode": snap.mode.value, "mode_note": note},
            # Giờ lúc ghi, không phải giờ dựng ``ModeState``: bản ghi khôi phục (``STORE:KHOI_PHUC``) đứng trước nó trong chuỗi
            # và được ghi muộn hơn lúc dựng, nên dùng giờ dựng làm giờ trong nhật ký đi lùi.
            at=self._now(),
        )

    def change(self, req: ModeChangeRequest, actor: Actor, *, kind: Kind = "tay") -> ModeSnapshot:
        """Đổi chế độ. Từ chối bởi POL-013 ném ``PolicyViolationError`` (cổng đã ghi ``POLICY:*``); lệch ``from_mode`` ghi
        ``MODE:XUNG_DOT`` rồi ném ``ModeConflictError``; thành công ghi ``MODE:DOI`` và phát ``mode.changed``."""
        direction = direction_of(req.from_mode, req.to_mode)
        self._policy.enforce(
            ProposedAction(
                action="DOI_CHE_DO",
                actor_kind=actor.kind,
                actor_id=actor.actor_id,
                actor_role=actor.role,
                payload={
                    "from_mode": req.from_mode.value,
                    "to_mode": req.to_mode.value,
                    "direction": direction,
                    "reason": req.reason,
                },
            )
        )
        reason = redact_free_text(
            req.reason
        )  # che một lần: nhật ký, sự kiện và GET /api/mode cùng dùng bản đã che
        # Khóa kho trước: bản ghi nhật ký và mốc "kho đã thấy tới đâu" của kho bền đi cùng nhau, để lần khởi động sau không
        # coi lần đổi chế độ là thao tác dở dang (F03 US3).
        with self._store.lock, self._change_lock:
            at = self._now()
            by = _by(actor)
            before = self._state.get()
            # Chỉ quyết định trong khóa của ModeState (so rồi đặt); mỗi lệnh đúng một bản ghi hoặc không bản ghi nào
            # (giữ nguyên). ``from_mode`` lệch luôn là xung đột (mode-api.md), kể cả khi ``to_mode`` trùng chế độ hiện tại.
            if not self._state.compare_and_set(req.from_mode, req.to_mode, by, reason, kind, at):
                current = self._state.mode
                self._ledger.append(
                    actor_kind=actor.kind,
                    actor_id=actor.actor_id,
                    action="MODE:XUNG_DOT",
                    payload={
                        "from_mode": req.from_mode.value,
                        "current_mode": current.value,
                        "to_mode": req.to_mode.value,
                    },
                    at=at,
                )
                raise ModeConflictError(current)
            if direction == "giu":
                return self._state.get()  # from_mode == to_mode == chế độ hiện tại: không đổi gì
            snap = self._state.get()
            payload: dict[str, Any] = {
                "from_mode": req.from_mode.value,
                "to_mode": req.to_mode.value,
                "kind": kind,
                "reason": reason,
            }
            try:
                if req.to_mode == OperatingMode.OFFLINE:
                    # OFFLINE không để vết chạy nào rời máy, kể cả khi tiến trình khởi động ở ONLINE. Tắt vết trước khi ghi
                    # nhật ký: không tắt được thì chưa hạ (chế độ, nhật ký và sự kiện cùng đứng nguyên), tắt rồi mà ghi
                    # nhật ký hỏng thì chế độ cũ chạy tiếp, chỉ thiếu vết, không có chiều ngược lại.
                    self._on_offline()
                self._ledger.append(
                    actor_kind=actor.kind, actor_id=actor.actor_id, action="MODE:DOI", payload=payload, at=at
                )
            except Exception:
                self._state.restore(
                    before
                )  # không đổi được trọn vẹn thì không đổi chế độ: chế độ và nhật ký không lệch nhau
                raise
            self._store.emit(
                "mode.changed",
                at,
                {
                    "mode": snap.mode.value,
                    "from_mode": req.from_mode.value,
                    "changed_at": at.isoformat(),
                    "changed_by": by,
                    "kind": kind,
                    "reason": reason,
                    "mode_note": self._note(),
                },
            )
            return snap
