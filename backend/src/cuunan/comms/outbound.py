"""Hàng đợi tin ra cho người dân và tiến trình gửi, bản bộ nhớ (F16 US5, contracts/outbound-queue.md).

Mỗi tin vào hộp thư đi có đúng một dòng, khóa bằng ``idempotency_key``; thêm lần hai cùng khóa không tạo dòng mới.
Tiến trình gửi lấy các dòng đến hạn, gọi bộ nối của kênh ngoài khóa, rồi ghi kết quả:

- nhận tin: ``da_gui``;
- lỗi tạm thời: thử lại sau 5 giây, 30 giây, 2 phút, 10 phút (tối đa 5 lượt);
- lỗi hẳn hoặc hết lượt: người báo có số và còn bộ nối SMS thì chính dòng đó chuyển sang kênh SMS (``fallback_used``,
  đếm lượt lại từ đầu); không thì ``chua_gui_duoc`` và bên gọi ghi ``OUTBOX:FAILED`` để bàn trực thấy.

Đổi dòng sang SMS thay vì thêm dòng mới (khác chữ của hợp đồng): một tin vẫn là một dòng với một khóa chống gửi trùng, và
lọc "chưa gửi được" không hiện tin đã tới nơi qua SMS.

Không có bộ nối cho kênh nào thì dòng của kênh đó nằm ở ``cho_gui`` (chế độ OFFLINE: tin chỉ hiện trong hộp thư đi). Mọi
hàm của ``MemoryOutbox`` gọi dưới khóa mà ``OutboundWorker`` nhận (ở máy chủ là khóa của kho, để kho SQLite ghi xuống
đĩa mỗi lần nhả khóa). Bản Postgres (``FOR UPDATE SKIP LOCKED``) là T039.
"""

from __future__ import annotations

import logging
import threading
from contextlib import AbstractContextManager
from datetime import timedelta
from typing import TYPE_CHECKING, Literal, Protocol

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field

from cuunan.comms.delivery import is_deliverable
from cuunan.domain.enums import Channel
from cuunan.domain.models import CitizenMessage

if TYPE_CHECKING:
    from collections.abc import Callable, Collection, Iterable, Mapping
    from datetime import datetime

log = logging.getLogger(__name__)

OutboundStatus = Literal["cho_gui", "dang_gui", "da_gui", "chua_gui_duoc"]
SendOutcome = Literal["da_gui", "loi_tam", "loi_han"]

# Chờ trước lượt thử thứ 2, 3, 4, 5 (contracts/outbound-queue.md bước 3). Hết lượt thứ 5 thì thôi.
BACKOFF: tuple[timedelta, ...] = (
    timedelta(seconds=5),
    timedelta(seconds=30),
    timedelta(minutes=2),
    timedelta(minutes=10),
)
MAX_ATTEMPTS = len(BACKOFF) + 1


class OutboundItem(BaseModel):
    """Một dòng của hàng đợi tin ra (data-model.md mục 2.6)."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    item_id: str = Field(min_length=1)
    idempotency_key: str = Field(min_length=1)
    message: CitizenMessage
    status: OutboundStatus
    next_attempt_at: AwareDatetime
    attempts: int = Field(default=0, ge=0, le=MAX_ATTEMPTS)
    fallback_used: bool = False
    incident_id: str | None = None
    simulated: bool = False  # lượt gửi gần nhất đi qua bộ nối giả lập: bàn trực hiện nhãn "mô phỏng"
    sms: str | None = None  # bản không dấu ≤ 160 ký tự mà bộ nối SMS gửi (F16 T040)


class ChannelAdapter(Protocol):
    """Bộ nối một kênh gửi tin. ``simulated``: bản giả lập, không gửi đi đâu (nhãn "mô phỏng" trên bàn trực)."""

    channel: Channel
    simulated: bool

    def send(self, item: OutboundItem) -> SendOutcome: ...


class MemoryOutbox:
    """Các dòng theo khóa chống gửi trùng, giữ thứ tự thêm. Gọi dưới khóa của bên dùng."""

    def __init__(self) -> None:
        self.rows: dict[str, OutboundItem] = {}

    def add(self, item: OutboundItem) -> bool:
        """Thêm dòng; khóa đã có thì giữ dòng cũ và trả ``False``."""
        if item.idempotency_key in self.rows:
            return False
        self.rows[item.idempotency_key] = item
        return True

    def items(self) -> list[OutboundItem]:
        return list(self.rows.values())

    def save(self, item: OutboundItem) -> None:
        self.rows[item.idempotency_key] = item

    def due(self, now: datetime, channels: Collection[Channel]) -> list[OutboundItem]:
        """Dòng ``cho_gui`` đã tới giờ thử và có bộ nối, cũ trước. Tin của kênh phát lại không bao giờ đến hạn, kể cả
        khi dòng bị đặt nhầm "chờ gửi" (``is_deliverable``, AC-F16-06)."""
        rows = [
            i
            for i in self.rows.values()
            if i.status == "cho_gui"
            and i.next_attempt_at <= now
            and i.message.channel in channels
            and is_deliverable(i.message)
        ]
        return sorted(rows, key=lambda i: i.next_attempt_at)

    def restore(self, rows: Mapping[str, OutboundItem]) -> None:
        """Nạp lại sau khi khởi động: dòng đang gửi dở về ``cho_gui`` (có thể gửi lại một lần; bản Postgres thì không)."""
        for item in rows.values():
            self.save(item.model_copy(update={"status": "cho_gui"}) if item.status == "dang_gui" else item)

    def clear(self) -> None:
        self.rows.clear()


class OutboundWorker:
    """Một lượt ``run_once`` gửi mọi dòng đến hạn. Bộ nối được gọi ngoài khóa; lỗi của bộ nối tính là lỗi tạm thời."""

    def __init__(
        self,
        outbox: MemoryOutbox,
        adapters: Mapping[Channel, ChannelAdapter],
        *,
        clock: Callable[[], datetime],
        can_sms: Callable[[str | None], bool],
        on_failed: Callable[[OutboundItem], None],
        lock: AbstractContextManager[object] | None = None,
    ) -> None:
        self._outbox = outbox
        self._adapters = dict(adapters)
        self._clock = clock
        self._can_sms = can_sms
        self._on_failed = on_failed
        self._lock: AbstractContextManager[object] = lock if lock is not None else threading.RLock()

    def run_once(self, may_send: Callable[[Channel], bool] = lambda _: True) -> int:
        """Trả số tin kênh đã nhận trong lượt này. ``may_send`` hỏi lại ngay trước mỗi tin: hệ thống về OFFLINE giữa lượt
        thì các tin còn lại nằm chờ, không tốn lượt thử."""
        with self._lock:
            picked = self._outbox.due(self._clock(), self._adapters.keys())
            for item in picked:
                self._outbox.save(item.model_copy(update={"status": "dang_gui"}))
        return sum(self._send(item, may_send) for item in picked)

    def _send(self, item: OutboundItem, may_send: Callable[[Channel], bool]) -> bool:
        if not may_send(item.message.channel):
            with self._lock:
                self._outbox.save(item.model_copy(update={"status": "cho_gui"}))
            return False
        adapter = self._adapters[item.message.channel]
        try:
            outcome = adapter.send(item)
        except Exception:  # bộ nối lỗi không được làm dừng lượt gửi; tin thử lại ở lượt sau
            log.exception("bộ nối kênh lỗi khi gửi tin cho người dân")
            outcome = "loi_tam"
        with self._lock:
            self._settle(item.model_copy(update={"simulated": adapter.simulated}), outcome)
        return outcome == "da_gui"

    def _settle(self, item: OutboundItem, outcome: SendOutcome) -> None:
        now = self._clock()
        attempts = item.attempts + 1
        if outcome == "da_gui":
            self._outbox.save(item.model_copy(update={"status": "da_gui", "attempts": attempts}))
            return
        if outcome == "loi_tam" and attempts < MAX_ATTEMPTS:
            update = {
                "status": "cho_gui",
                "attempts": attempts,
                "next_attempt_at": now + BACKOFF[attempts - 1],
            }
            self._outbox.save(item.model_copy(update=update))
            return
        if self._falls_back(item):
            sms = item.message.model_copy(update={"channel": Channel.SMS})
            update = {
                "message": sms,
                "fallback_used": True,
                "status": "cho_gui",
                "attempts": 0,
                "next_attempt_at": now,
            }
            self._outbox.save(item.model_copy(update=update))
            return
        failed = item.model_copy(update={"status": "chua_gui_duoc", "attempts": attempts})
        self._outbox.save(failed)
        self._on_failed(failed)

    def _falls_back(self, item: OutboundItem) -> bool:
        """Còn đường SMS. Tin của kênh thật không bao giờ rơi về cổng SMS giả lập: cổng đó không gửi đi đâu, ghi "đã gửi"
        là báo sai cho bàn trực (F30 T050)."""
        sms = self._adapters.get(Channel.SMS)
        return (
            sms is not None
            and item.message.channel != Channel.SMS
            and not item.fallback_used
            and (item.simulated or not sms.simulated)
            and self._can_sms(item.message.contact_ref)
        )


def statuses(items: Iterable[OutboundItem]) -> dict[str, int]:
    """Đếm dòng theo trạng thái gửi (cho bàn trực)."""
    counts: dict[str, int] = dict.fromkeys(("cho_gui", "dang_gui", "da_gui", "chua_gui_duoc"), 0)
    for item in items:
        counts[item.status] += 1
    return counts


__all__ = [
    "BACKOFF",
    "MAX_ATTEMPTS",
    "ChannelAdapter",
    "MemoryOutbox",
    "OutboundItem",
    "OutboundStatus",
    "OutboundWorker",
    "SendOutcome",
    "statuses",
]
