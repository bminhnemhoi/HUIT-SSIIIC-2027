"""Hàng đợi tin ra cho người dân và tiến trình gửi, bản bộ nhớ (F16 US5, contracts/outbound-queue.md).

Mỗi tin vào hộp thư đi có đúng một dòng, khóa bằng ``idempotency_key``; thêm lần hai cùng khóa không tạo dòng mới.
Tiến trình gửi lấy các dòng đến hạn, gọi bộ nối của kênh ngoài khóa, rồi ghi kết quả:

- nhận tin: ``da_gui``;
- lỗi tạm thời: thử lại sau 5 giây, 30 giây, 2 phút, 10 phút (tối đa 5 lượt);
- lỗi hẳn hoặc hết lượt: người báo có số và còn bộ nối SMS thì chính dòng đó chuyển sang kênh SMS (``fallback_used``,
  đếm lượt lại từ đầu); không thì ``chua_gui_duoc`` và bên gọi ghi ``OUTBOX:FAILED`` để bàn trực thấy;
- kênh bảo gửi chậm lại (``RateLimitedError``): cả kênh dừng một lúc, tin nằm chờ và không tốn lượt thử, nên không tin nào
  bị bỏ vì hạn mức;
- tin của sự vụ P1 chờ quá ``OVERDUE_AFTER`` mà chưa đi (hết hạn mức tháng, mất mạng): cũng thành ``chua_gui_duoc`` kèm một
  ``OUTBOX:FAILED`` để người trực gọi điện, nhưng vẫn được thử tiếp (``overdue``) và tới nơi thì là ``da_gui``.

``drain`` (F30 US6) chọn lại tin trước mỗi lần gửi, theo mức ưu tiên hiện tại của sự vụ (P1 trước) rồi thứ tự vào hàng.
Tin trạng thái chưa đi mà cùng người báo, cùng sự vụ đã có tin trạng thái mới hơn thì thành ``da_thay`` và không gửi nữa.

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
from dataclasses import dataclass, field
from datetime import timedelta
from typing import TYPE_CHECKING, Literal, Protocol, get_args

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field

from cuunan.comms.delivery import is_deliverable
from cuunan.comms.send_rate import MAX_PAUSE_S, PAUSE_S, RateLimitedError, SendGate
from cuunan.domain.enums import Channel
from cuunan.domain.models import CitizenMessage

if TYPE_CHECKING:
    from collections.abc import Callable, Collection, Iterable, Mapping
    from datetime import datetime

log = logging.getLogger(__name__)

OutboundStatus = Literal["cho_gui", "dang_gui", "da_gui", "chua_gui_duoc", "da_thay"]
SendOutcome = Literal["da_gui", "loi_tam", "loi_han"]

# Chờ trước lượt thử thứ 2, 3, 4, 5 (contracts/outbound-queue.md bước 3). Hết lượt thứ 5 thì thôi.
BACKOFF: tuple[timedelta, ...] = (
    timedelta(seconds=5),
    timedelta(seconds=30),
    timedelta(minutes=2),
    timedelta(minutes=10),
)
MAX_ATTEMPTS = len(BACKOFF) + 1
# Kênh từ chối vì hạn mức chừng này lần liền cho cùng một tin: giới hạn có thể chỉ của riêng người đó (Telegram tính theo
# từng cuộc trò chuyện), nên tin đó lùi lại cho tin khác đi trước, sau khi kênh mở lại thêm chừng này giây.
SET_ASIDE_AFTER = len(PAUSE_S)
SET_ASIDE = timedelta(seconds=60)
# Tin trạng thái: tin sau làm tin trước lỗi thời (F30 T063). Mã phiếu, hướng dẫn an toàn và mọi câu hỏi không bao giờ bị thay.
REPLACEABLE = frozenset(
    {
        "DA_XAC_MINH",
        "DA_GIAO_DOI",
        "DOI_DANG_DEN",
        "DOI_DANG_DEN_ETA",
        "PHAN_CONG_LAI",
        "XAC_NHAN_AN_TOAN",
    }
)
REPLACES = REPLACEABLE - {"DA_XAC_MINH"}  # "đã xác minh" nói ít hơn các câu kia, nên không thay câu nào
OVERDUE_AFTER = timedelta(minutes=10)  # [Mục tiêu] tin của sự vụ P1 chờ quá chừng này thì báo bàn trực
P1_RANK = 0
LAST_RANK = 9  # tin không gắn sự vụ, hoặc sự vụ chưa xếp mức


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
    refused: int = Field(
        default=0, ge=0
    )  # số lần liền nhau kênh bảo gửi chậm lại (F30 T062); không phải lượt hỏng
    superseded_by: str | None = None  # ``item_id`` của tin đã thay tin này (F30 T063)
    queued_at: AwareDatetime = Field(default_factory=lambda row: row["next_attempt_at"])  # lúc vào hàng
    overdue: bool = False  # ``chua_gui_duoc`` vì chờ quá lâu chứ chưa hết đường gửi: vẫn được thử tiếp

    @property
    def waiting(self) -> bool:
        """Còn chờ gửi, kể cả tin đã báo "chưa gửi được" vì chờ quá lâu."""
        return self.status == "cho_gui" or (self.status == "chua_gui_duoc" and self.overdue)

    @property
    def waiting_status(self) -> OutboundStatus:
        """Trạng thái khi dòng quay lại hàng: đã báo bàn trực thì vẫn hiện "chưa gửi được" tới lúc gửi xong."""
        return "chua_gui_duoc" if self.overdue else "cho_gui"


class ChannelAdapter(Protocol):
    """Bộ nối một kênh gửi tin. ``simulated``: bản giả lập, không gửi đi đâu (nhãn "mô phỏng" trên bàn trực)."""

    channel: Channel
    simulated: bool

    def send(self, item: OutboundItem) -> SendOutcome:
        """Ném ``RateLimitedError`` khi kênh bảo gửi chậm lại."""
        ...


@dataclass(frozen=True)
class SendRules:
    """Luật của một tiến trình gửi, sống qua các lượt (F30 US6). ``ranks`` đọc dưới khóa của hàng đợi, trước mỗi lần chọn:
    mã sự vụ → hạng hiện tại (số nhỏ đi trước); sự vụ không có trong bảng thì ``LAST_RANK``."""

    gate: SendGate = field(default_factory=SendGate)
    ranks: Callable[[], Mapping[str, int]] = dict
    on_slow: Callable[[Channel, bool], None] = lambda _channel, _slow: (
        None
    )  # kênh thành "chậm", hoặc hết chậm
    # (tin cũ, tin mới) khi một tin bị thay, để bên gọi ghi nhật ký. Bỏ trống thì không thay tin nào.
    on_superseded: Callable[[OutboundItem, OutboundItem], None] | None = None


def _wait_promised(item: OutboundItem) -> timedelta:
    """Quãng chờ dài nhất đã hẹn cho lần thử tới của dòng này."""
    if item.refused >= SET_ASIDE_AFTER:
        return timedelta(seconds=MAX_PAUSE_S) + SET_ASIDE
    return BACKOFF[item.attempts - 1] if item.attempts else timedelta(0)


def _is_due(item: OutboundItem, now: datetime) -> bool:
    """Đã tới giờ thử. Còn phải chờ lâu hơn cả quãng đã hẹn là đồng hồ máy vừa bị chỉnh lùi: thử ngay, như hàng tiếp nhận."""
    return item.next_attempt_at <= now or item.next_attempt_at - now > _wait_promised(item)


def _replaceable(item: OutboundItem) -> bool:
    return (
        item.message.template_id in REPLACEABLE
        and item.incident_id is not None
        and item.message.contact_ref is not None
    )


def _replaces(newer: OutboundItem, item: OutboundItem, channels: Collection[Channel]) -> bool:
    """Tin mới hỏng hẳn hay nằm ở kênh không có bộ nối thì không thay: bỏ tin cũ là người dân không nhận được gì."""
    return (
        newer.message.template_id in REPLACES
        and newer.incident_id == item.incident_id
        and newer.message.contact_ref == item.message.contact_ref
        and is_deliverable(newer.message)
        and (
            newer.status == "da_gui"
            or ((newer.waiting or newer.status == "dang_gui") and newer.message.channel in channels)
        )
    )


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

    def due(
        self,
        now: datetime,
        channels: Collection[Channel],
        *,
        ranks: Mapping[str, int] | None = None,
        limit: int | None = None,
    ) -> list[OutboundItem]:
        """Dòng còn chờ gửi đã tới giờ thử và có bộ nối: hạng nhỏ trước (``ranks``: mã sự vụ → hạng), cùng hạng thì vào
        hàng trước đi trước. Tin của kênh phát lại không bao giờ đến hạn, kể cả khi dòng bị đặt nhầm "chờ gửi"
        (``is_deliverable``, AC-F16-06)."""
        rows = [
            i
            for i in self.rows.values()
            if i.waiting and i.message.channel in channels and _is_due(i, now) and is_deliverable(i.message)
        ]
        if ranks:
            rows.sort(key=lambda i: ranks.get(i.incident_id or "", LAST_RANK))
        return rows[:limit]

    def newer_status(self, item: OutboundItem, channels: Collection[Channel]) -> OutboundItem | None:
        """Tin trạng thái mới nhất vào hàng sau ``item``, cùng người báo và sự vụ, đã đi hoặc còn đi được."""
        if not _replaceable(item):
            return None
        rows = list(self.rows.values())
        after = rows[next(n for n, r in enumerate(rows, start=1) if r.item_id == item.item_id) :]
        return next((r for r in reversed(after) if _replaces(r, item, channels)), None)

    def mark_overdue(
        self, before: datetime, incidents: Collection[str], channels: Collection[Channel]
    ) -> list[OutboundItem]:
        """Đổi sang ``chua_gui_duoc`` các dòng ``cho_gui`` vào hàng từ ``before`` trở về trước của những sự vụ này; trả
        các dòng vừa đổi. Dòng vẫn được thử tiếp."""
        late = [
            i.model_copy(update={"status": "chua_gui_duoc", "overdue": True})
            for i in self.rows.values()
            if i.status == "cho_gui"
            and i.queued_at <= before
            and i.incident_id in incidents
            and i.message.channel in channels
            and is_deliverable(i.message)
        ]
        for item in late:
            self.save(item)
        return late

    def restore(self, rows: Mapping[str, OutboundItem]) -> None:
        """Nạp lại sau khi khởi động: dòng đang gửi dở về hàng chờ (có thể gửi lại một lần; bản Postgres thì không)."""
        for item in rows.values():
            self.save(
                item.model_copy(update={"status": item.waiting_status}) if item.status == "dang_gui" else item
            )

    def clear(self) -> None:
        self.rows.clear()


class OutboundWorker:
    """``run_once`` giữ mọi dòng đến hạn rồi gửi hết; ``drain`` chọn và gửi từng tin. Bộ nối được gọi ngoài khóa; lỗi của
    bộ nối tính là lỗi tạm thời."""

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
        self._rules = SendRules()  # khi bên gọi không đưa luật: không hạn mức, không xếp theo mức

    def run_once(
        self, may_send: Callable[[Channel], bool] = lambda _: True, rules: SendRules | None = None
    ) -> int:
        """Trả số tin kênh đã nhận trong lượt này. ``may_send`` hỏi lại ngay trước mỗi tin: hệ thống về OFFLINE giữa lượt
        thì các tin còn lại nằm chờ, không tốn lượt thử."""
        rules = rules or self._rules
        return sum(self._send(item, may_send, rules) for item in self._claim(may_send, rules, None))

    def drain(self, may_send: Callable[[Channel], bool], rules: SendRules) -> int:
        """Gửi từng tin tới khi không còn tin gửi được lúc này; trả số tin kênh đã nhận. Chọn lại trước mỗi tin, nên tin
        của sự vụ P1 vừa vào hàng, hay của sự vụ vừa lên P1, không phải chờ hết đợt đang gửi."""
        sent = 0
        while picked := self._claim(may_send, rules, 1):
            sent += sum(self._send(item, may_send, rules) for item in picked)
        self._report_overdue(rules)
        return sent

    def _report_overdue(self, rules: SendRules) -> None:
        """Tin của sự vụ P1 chờ quá lâu, sau khi lượt này đã thử: báo bàn trực một lần mỗi tin."""
        with self._lock:
            urgent = {incident for incident, rank in rules.ranks().items() if rank == P1_RANK}
            before = self._clock() - OVERDUE_AFTER
            for item in self._outbox.mark_overdue(before, urgent, self._adapters.keys()):
                self._on_failed(item)

    def _claim(
        self, may_send: Callable[[Channel], bool], rules: SendRules, limit: int | None
    ) -> list[OutboundItem]:
        channels = [c for c in self._adapters if may_send(c) and rules.gate.is_open(c)]
        with self._lock:
            ranks = rules.ranks()
            while due := self._outbox.due(self._clock(), channels, ranks=ranks, limit=limit):
                picked = [item for item in due if not self._superseded(item, rules)]
                for item in picked:
                    self._outbox.save(item.model_copy(update={"status": "dang_gui"}))
                if picked:
                    return picked
        return []

    def _superseded(self, item: OutboundItem, rules: SendRules) -> bool:
        """(Dưới khóa) Đã có tin trạng thái mới hơn cho cùng người báo và sự vụ: tin này không đi nữa (AC-F30-24)."""
        if rules.on_superseded is None:
            return False
        newer = self._outbox.newer_status(item, self._adapters.keys())
        if newer is None:
            return False
        self._outbox.save(item.model_copy(update={"status": "da_thay", "superseded_by": newer.item_id}))
        rules.on_superseded(item, newer)
        return True

    def _send(self, item: OutboundItem, may_send: Callable[[Channel], bool], rules: SendRules) -> bool:
        channel = item.message.channel
        if not (may_send(channel) and rules.gate.take(channel)):
            with self._lock:
                self._outbox.save(item.model_copy(update={"status": item.waiting_status}))
            return False
        adapter = self._adapters[channel]
        tried = item.model_copy(update={"simulated": adapter.simulated})
        try:
            outcome = adapter.send(item)
        except RateLimitedError as exc:
            with self._lock:
                self._refused(tried, exc.retry_after_s, rules)
            return False
        except Exception:  # bộ nối lỗi không được làm dừng lượt gửi; tin thử lại ở lượt sau
            log.exception("bộ nối kênh lỗi khi gửi tin cho người dân")
            outcome = "loi_tam"
        with self._lock:
            if outcome == "da_gui" and rules.gate.accepted(channel):
                rules.on_slow(channel, False)
            self._settle(tried.model_copy(update={"refused": 0}), outcome)
        return outcome == "da_gui"

    def _refused(self, item: OutboundItem, retry_after_s: float | None, rules: SendRules) -> None:
        """(Dưới khóa) Kênh bảo gửi chậm lại: dòng giữ nguyên chỗ và số lượt thử, cả kênh dừng. Bị từ chối nhiều lần liền
        thì đi đường SMS nếu có, không thì lùi lại cho tin của người khác đi trước."""
        channel = item.message.channel
        if rules.gate.refused(channel, retry_after_s):
            rules.on_slow(channel, True)
        waiting = item.model_copy(update={"status": item.waiting_status, "refused": item.refused + 1})
        if waiting.refused < SET_ASIDE_AFTER:
            self._outbox.save(waiting)
        elif self._falls_back(item):
            self._to_sms(item)
        else:
            again = self._clock() + timedelta(seconds=rules.gate.paused_for(channel)) + SET_ASIDE
            self._outbox.save(waiting.model_copy(update={"next_attempt_at": again}))

    def _to_sms(self, item: OutboundItem) -> None:
        update = {
            "message": item.message.model_copy(update={"channel": Channel.SMS}),
            "fallback_used": True,
            "status": item.waiting_status,
            "attempts": 0,
            "refused": 0,
            "next_attempt_at": self._clock(),
        }
        self._outbox.save(item.model_copy(update=update))

    def _settle(self, item: OutboundItem, outcome: SendOutcome) -> None:
        now = self._clock()
        attempts = item.attempts + 1
        if outcome == "da_gui":
            update = {"status": "da_gui", "attempts": attempts, "overdue": False}
            self._outbox.save(item.model_copy(update=update))
            return
        if outcome == "loi_tam" and attempts < MAX_ATTEMPTS:
            update = {
                "status": item.waiting_status,
                "attempts": attempts,
                "next_attempt_at": now + BACKOFF[attempts - 1],
            }
            self._outbox.save(item.model_copy(update=update))
            return
        if self._falls_back(item):
            self._to_sms(item)
            return
        failed = item.model_copy(update={"status": "chua_gui_duoc", "attempts": attempts, "overdue": False})
        self._outbox.save(failed)
        if not item.overdue:  # chờ quá lâu thì đã báo rồi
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
    counts: dict[str, int] = dict.fromkeys(get_args(OutboundStatus), 0)
    for item in items:
        counts[item.status] += 1
    return counts


__all__ = [
    "BACKOFF",
    "LAST_RANK",
    "MAX_ATTEMPTS",
    "OVERDUE_AFTER",
    "P1_RANK",
    "REPLACEABLE",
    "REPLACES",
    "SET_ASIDE",
    "SET_ASIDE_AFTER",
    "ChannelAdapter",
    "MemoryOutbox",
    "OutboundItem",
    "OutboundStatus",
    "OutboundWorker",
    "SendOutcome",
    "SendRules",
    "statuses",
]
