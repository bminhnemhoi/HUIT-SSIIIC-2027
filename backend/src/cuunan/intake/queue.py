"""In-memory intake queue. Callers hold the command center store lock."""

from collections import deque
from dataclasses import dataclass, field

from cuunan.intake.models import IntakeReceipt


@dataclass(frozen=True, slots=True)
class IntakeItem:
    msg_id: str
    boot_id: str
    turn: int
    idem: tuple[str, str] | None
    # F05 T022 (AC-F05-10): tin gửi lặp không có dấu hiệu tính mạng, xử lý sau mọi tin thường đang chờ.
    deferred: bool = False


@dataclass(slots=True)
class IntakeQueue:
    pending: deque[IntakeItem] = field(default_factory=deque)
    deferred: deque[IntakeItem] = field(default_factory=deque)
    receipts: dict[str, IntakeReceipt] = field(default_factory=dict)
    codes: dict[str, str] = field(default_factory=dict)

    def push(self, item: IntakeItem) -> None:
        (self.deferred if item.deferred else self.pending).append(item)

    def pop(self) -> IntakeItem | None:
        """Tin thường đến sớm nhất trước; hết tin thường mới tới tin gửi lặp. Không tin nào bị bỏ."""
        if self.pending:
            return self.pending.popleft()
        if self.deferred:
            return self.deferred.popleft()
        return None

    def __len__(self) -> int:
        return len(self.pending) + len(self.deferred)

    def record(self, receipt: IntakeReceipt) -> None:
        self.receipts[receipt.msg_id] = receipt
        self.codes[receipt.ticket_code] = receipt.msg_id

    def link(self, msg_id: str, incident_id: str, *, primary: bool) -> IntakeReceipt:
        receipt = self.receipts[msg_id]
        linked = receipt.model_copy(update={"incident_id": incident_id, "is_primary": primary})
        self.receipts[msg_id] = linked
        return linked
