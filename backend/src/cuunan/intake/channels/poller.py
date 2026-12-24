"""Vòng lặp lấy cập nhật của một bộ nối, với con trỏ bền (F05 T030; contracts/channel-adapter.md "Vòng lặp của bộ nối").

Con trỏ chỉ được ghi SAU khi cổng đã lưu tin. Dừng giữa hai bước thì lần sau nhận lại cập nhật đó và cổng bỏ qua bản lặp
theo (kênh, mã cập nhật): không thiếu, không trùng (AC-F05-13).
"""

from __future__ import annotations

import json
import logging
import os
import tempfile
import threading
import time
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import TYPE_CHECKING, Any, Protocol

from cuunan.config import OperatingMode
from cuunan.domain.enums import ActorKind, Channel

if TYPE_CHECKING:
    from cuunan.service.center import CommandCenter

log = logging.getLogger(__name__)

BACKOFF_S = (1, 2, 4, 8, 16, 32, 60)
IDLE_S = 1.0  # lượt trống phải kéo dài ít nhất chừng này: hộp SMS trống trả lời ngay, không chờ sẵn như bot
OFFLINE_CHECK_S = 5  # chế độ OFFLINE: xem lại sau chừng này giây, con trỏ đứng yên
CHANNEL_ERROR_AFTER = 3  # lỗi liên tiếp thì ghi nhật ký để bàn trực thấy


class CursorStore(Protocol):
    def load(self, channel: Channel) -> str | None: ...

    def save(self, channel: Channel, update_id: str) -> None: ...


class MemoryCursorStore:
    def __init__(self) -> None:
        self._cursors: dict[Channel, str] = {}

    def load(self, channel: Channel) -> str | None:
        return self._cursors.get(channel)

    def save(self, channel: Channel, update_id: str) -> None:
        self._cursors[channel] = update_id


class JsonCursorStore:
    """Con trỏ trong một tệp JSON, ghi nguyên tử (tệp tạm rồi đổi tên)."""

    def __init__(self, path: Path) -> None:
        self._path = path
        self._lock = threading.Lock()

    def _read(self) -> dict[str, str]:
        try:
            return json.loads(self._path.read_text(encoding="utf-8"))
        except FileNotFoundError:
            return {}

    def load(self, channel: Channel) -> str | None:
        with self._lock:
            return self._read().get(channel.value)

    def save(self, channel: Channel, update_id: str) -> None:
        with self._lock:
            data = self._read() | {channel.value: update_id}
            self._path.parent.mkdir(parents=True, exist_ok=True)
            fd, tmp = tempfile.mkstemp(dir=self._path.parent, prefix=".cursor-")
            try:
                with os.fdopen(fd, "w", encoding="utf-8") as handle:
                    json.dump(data, handle)
                os.replace(tmp, self._path)
            except BaseException:
                Path(tmp).unlink(missing_ok=True)
                raise


class UpdateSource(Protocol):
    """Phần của một bộ nối mà vòng lặp cần. Mỗi cập nhật có ``update_id``."""

    simulated: bool

    @property
    def channel(self) -> Channel: ...

    @property
    def needs_internet(self) -> bool: ...

    def poll(self, after: str | None, timeout_s: int) -> Sequence[Any]: ...


class UpdateSink(Protocol):
    """Nơi nhận cập nhật: ``ChannelGateway`` (tin của người dân) hoặc cổng nút bấm của đội (F15 T025)."""

    center: CommandCenter

    def accept(self, update: Any, *, simulated: bool) -> object: ...


class ChannelPoller:
    """Lỗi mạng: chờ lùi dần 1, 2, 4 … tối đa 60 giây. Chế độ OFFLINE với kênh cần Internet: thôi lấy, giữ con trỏ, và lấy
    tiếp khi có mạng lại."""

    actor_id = "cong-tiep-nhan"  # tác nhân của bản ghi MSG:CHANNEL_ERROR

    def __init__(
        self,
        adapter: UpdateSource,
        gateway: UpdateSink,
        cursors: CursorStore,
        *,
        sleep: Callable[[float], None] = time.sleep,
        timeout_s: int = 30,
    ) -> None:
        self.adapter = adapter
        self._gateway = gateway
        self._cursors = cursors
        self._sleep = sleep
        self._timeout_s = timeout_s

    def poll_once(self) -> int:
        """Một lượt: lấy, đưa vào cổng, ghi con trỏ. Trả số cập nhật đã lấy."""
        channel = self.adapter.channel
        updates = self.adapter.poll(self._cursors.load(channel), self._timeout_s)
        for update in updates:
            self._gateway.accept(update, simulated=self.adapter.simulated)
            self._cursors.save(channel, getattr(update, "cursor", None) or update.update_id)
        return len(updates)

    def _paused(self) -> bool:
        return self.adapter.needs_internet and self._gateway.center.mode == OperatingMode.OFFLINE

    def _record_error(self, exc: Exception, failures: int) -> None:
        center = self._gateway.center
        center.ledger.append(
            actor_kind=ActorKind.SYSTEM,
            actor_id=self.actor_id,
            action="MSG:CHANNEL_ERROR",
            payload={
                "channel": self.adapter.channel.value,
                "error_type": type(exc).__name__,
                "consecutive_failures": failures,
                "simulated": self.adapter.simulated,
            },
            at=center.now(),
        )

    def run(
        self,
        stop: threading.Event | None = None,
        *,
        max_rounds: int | None = None,
        stop_when_idle: bool = False,
    ) -> int:
        """Lặp tới khi ``stop`` được đặt; trả tổng số cập nhật đã lấy."""
        total = failures = rounds = 0
        while (stop is None or not stop.is_set()) and (max_rounds is None or rounds < max_rounds):
            rounds += 1
            started = time.monotonic()
            if self._paused():
                self._sleep(OFFLINE_CHECK_S)
                continue
            try:
                count = self.poll_once()
            except (
                Exception
            ) as exc:  # luồng lấy tin không được chết im lặng; con trỏ đứng yên ở tin cuối đã lưu
                delay = BACKOFF_S[min(failures, len(BACKOFF_S) - 1)]
                failures += 1
                # chỉ loại lỗi: thông điệp có thể mang nội dung tin
                log.warning(
                    "kênh %s lỗi (%s), thử lại sau %s giây",
                    self.adapter.channel.value,
                    type(exc).__name__,
                    delay,
                )
                if failures == CHANNEL_ERROR_AFTER:
                    self._record_error(exc, failures)
                self._sleep(delay)
                continue
            failures = 0
            total += count
            if count == 0:
                if stop_when_idle:
                    break
                if (left := IDLE_S - (time.monotonic() - started)) > 0:
                    self._sleep(left)
        return total
