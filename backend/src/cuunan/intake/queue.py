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


@dataclass(slots=True)
class IntakeQueue:
    pending: deque[IntakeItem] = field(default_factory=deque)
    receipts: dict[str, IntakeReceipt] = field(default_factory=dict)
    codes: dict[str, str] = field(default_factory=dict)

    def record(self, receipt: IntakeReceipt) -> None:
        self.receipts[receipt.msg_id] = receipt
        self.codes[receipt.ticket_code] = receipt.msg_id

    def link(self, msg_id: str, incident_id: str, *, primary: bool) -> IntakeReceipt:
        receipt = self.receipts[msg_id]
        linked = receipt.model_copy(update={"incident_id": incident_id, "is_primary": primary})
        self.receipts[msg_id] = linked
        return linked
