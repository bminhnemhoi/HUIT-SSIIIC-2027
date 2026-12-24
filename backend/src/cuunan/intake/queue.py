"""In-memory intake queue. Callers hold the command center store lock."""

from collections import deque
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from heapq import heapify, heappush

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
    voice: bool = False  # F20: tin thoại đi làn riêng, phiên âm mất nhiều giây không bắt tin chữ phía sau chờ


@dataclass(frozen=True, slots=True)
class IntakeFailure:
    at: datetime
    error_type: str
    attempts: int


@dataclass(slots=True)
class IntakeQueue:
    pending: deque[IntakeItem] = field(default_factory=deque)
    deferred: deque[IntakeItem] = field(default_factory=deque)
    voice: deque[IntakeItem] = field(default_factory=deque)
    # Xen kẽ: sau ngần này tin thường liên tiếp thì phục vụ một tin xếp sau, để hàng xếp sau không bị bỏ đói khi
    # luồng tin thường không dứt, và người khai số của người khác cũng chỉ làm chậm tin của họ có giới hạn.
    defer_every: int = 4
    _since_deferred: int = 0
    receipts: dict[str, IntakeReceipt] = field(default_factory=dict)
    codes: dict[str, str] = field(default_factory=dict)
    # Tin nhận trong phiên này (đang ở hàng, đang chạy hay chờ thử lại); mọi tin khác chưa có sự vụ là việc dở của phiên trước
    accepted: set[str] = field(default_factory=set)
    retries: list[tuple[datetime, int, IntakeItem]] = field(default_factory=list)
    failed: dict[str, IntakeFailure] = field(default_factory=dict)

    def push(self, item: IntakeItem) -> None:
        (self.voice if item.voice else self.deferred if item.deferred else self.pending).append(item)

    @staticmethod
    def _wait(item: IntakeItem) -> timedelta:
        return timedelta(seconds=2 ** (item.attempts - 1))

    def schedule_retry(self, item: IntakeItem, now: datetime) -> None:
        ready_at = now + self._wait(item)
        heappush(self.retries, (ready_at, item.turn, item))

    def pop(self, now: datetime | None = None, *, voice: bool | None = None) -> IntakeItem | None:
        """Tin thường đến sớm nhất trước; tin gửi lặp xen vào sau mỗi ``defer_every`` tin thường hoặc khi hết tin
        thường. Không tin nào bị bỏ.

        ``voice``: ``True`` chỉ làn tin thoại, ``False`` chỉ làn tin chữ, ``None`` cả hai, tin chữ trước."""
        at = now or datetime.now(UTC)
        # Còn phải chờ lâu hơn cả quãng đã hẹn: đồng hồ máy vừa bị chỉnh lùi, thử ngay
        due = [
            r
            for r in self.retries
            if (r[0] <= at or r[0] - at > self._wait(r[2])) and voice in (None, r[2].voice)
        ]
        if due:  # của đúng làn: một tin thoại chờ nghe lại không được đứng chắn lượt thử của tin chữ
            self.retries.remove(first := min(due))
            heapify(self.retries)
            return first[2]
        if voice is not True and (item := self._pop_text()) is not None:
            return item
        if voice is False or not self.voice:
            return None
        item = next((i for i in self.voice if not i.deferred), self.voice[0])  # người gửi dồn dập đứng sau
        self.voice.remove(item)
        return item

    def _pop_text(self) -> IntakeItem | None:
        if self.deferred and (not self.pending or self._since_deferred >= self.defer_every):
            self._since_deferred = 0
            return self.deferred.popleft()
        if self.pending:
            self._since_deferred += 1
            return self.pending.popleft()
        return None

    def __len__(self) -> int:
        return len(self.pending) + len(self.deferred) + len(self.voice) + len(self.retries)

    def record(self, receipt: IntakeReceipt) -> None:
        self.receipts[receipt.msg_id] = receipt
        self.codes[receipt.ticket_code] = receipt.msg_id

    def link(self, msg_id: str, incident_id: str, *, primary: bool) -> IntakeReceipt:
        receipt = self.receipts[msg_id]
        linked = receipt.model_copy(update={"incident_id": incident_id, "is_primary": primary})
        self.receipts[msg_id] = linked
        return linked
