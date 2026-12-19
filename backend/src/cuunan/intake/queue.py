"""In-memory intake queue. Callers hold the command center store lock."""

from collections import deque
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from heapq import heappop, heappush

from cuunan.intake.models import IntakeReceipt


@dataclass(frozen=True, slots=True)
class IntakeItem:
    msg_id: str
    boot_id: str
    turn: int
    idem: tuple[str, str] | None
    # F05 T022 (AC-F05-10): tin gửi lặp không có dấu hiệu tính mạng, xử lý sau mọi tin thường đang chờ.
    deferred: bool = False
    attempts: int = 0


@dataclass(frozen=True, slots=True)
class IntakeFailure:
    at: datetime
    error_type: str
    attempts: int


@dataclass(slots=True)
class IntakeQueue:
    pending: deque[IntakeItem] = field(default_factory=deque)
    deferred: deque[IntakeItem] = field(default_factory=deque)
    # Xen kẽ: sau ngần này tin thường liên tiếp thì phục vụ một tin xếp sau, để hàng xếp sau không bị bỏ đói khi
    # luồng tin thường không dứt, và người khai số của người khác cũng chỉ làm chậm tin của họ có giới hạn.
    defer_every: int = 4
    _since_deferred: int = 0
    receipts: dict[str, IntakeReceipt] = field(default_factory=dict)
    codes: dict[str, str] = field(default_factory=dict)
    retries: list[tuple[datetime, int, IntakeItem]] = field(default_factory=list)
    failed: dict[str, IntakeFailure] = field(default_factory=dict)

    def push(self, item: IntakeItem) -> None:
        (self.deferred if item.deferred else self.pending).append(item)

    def schedule_retry(self, item: IntakeItem, now: datetime) -> None:
        ready_at = now + timedelta(seconds=2 ** (item.attempts - 1))
        heappush(self.retries, (ready_at, item.turn, item))

    def pop(self, now: datetime | None = None) -> IntakeItem | None:
        """Tin thường đến sớm nhất trước; tin gửi lặp xen vào sau mỗi ``defer_every`` tin thường hoặc khi hết tin
        thường. Không tin nào bị bỏ."""
        if self.retries and self.retries[0][0] <= (now or datetime.now(UTC)):
            return heappop(self.retries)[2]
        if self.deferred and (not self.pending or self._since_deferred >= self.defer_every):
            self._since_deferred = 0
            return self.deferred.popleft()
        if self.pending:
            self._since_deferred += 1
            return self.pending.popleft()
        return None

    def __len__(self) -> int:
        return len(self.pending) + len(self.deferred) + len(self.retries)

    def record(self, receipt: IntakeReceipt) -> None:
        self.receipts[receipt.msg_id] = receipt
        self.codes[receipt.ticket_code] = receipt.msg_id

    def link(self, msg_id: str, incident_id: str, *, primary: bool) -> IntakeReceipt:
        receipt = self.receipts[msg_id]
        linked = receipt.model_copy(update={"incident_id": incident_id, "is_primary": primary})
        self.receipts[msg_id] = linked
        return linked
