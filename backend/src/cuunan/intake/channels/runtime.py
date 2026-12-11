"""Khởi động bộ nối bot cùng API (F05 T030).

Loại bot theo ``CUUNAN_BOT_KIND`` (mặc định ``zalo``: Zalo Bot của nhóm, F05 Q1; ``telegram``: bản thứ hai). Chỉ chạy
khi có khóa của loại đó (``CUUNAN_ZALO_BOT_TOKEN`` hay ``CUUNAN_TELEGRAM_BOT_TOKEN``) và chế độ khác OFFLINE. Luồng nền riêng, dừng khi API tắt. Con trỏ và tệp
đính kèm nằm trong ``state_dir`` (không commit).
"""

from __future__ import annotations

import logging
import threading
from typing import TYPE_CHECKING

from cuunan.config import OperatingMode
from cuunan.intake.channels.attachments import AttachmentStore
from cuunan.intake.channels.base import ChannelAdapter, ChannelGateway
from cuunan.intake.channels.bot import BotPoller, JsonCursorStore, TelegramBotAdapter, TelegramHttpClient
from cuunan.intake.channels.journal import ChannelJournal
from cuunan.intake.channels.zalo_bot import ZaloBotAdapter, ZaloHttpClient

if TYPE_CHECKING:
    from cuunan.service.center import CommandCenter

log = logging.getLogger(__name__)


class BotChannel:
    """Một luồng nền chạy ``BotPoller.run`` tới khi ``stop``."""

    def __init__(self, poller: BotPoller, adapter: ChannelAdapter) -> None:
        self.poller = poller
        self.adapter = adapter
        self._stop = threading.Event()
        self._thread = threading.Thread(
            target=self._run, name=f"cuunan-channel-{adapter.channel.value}", daemon=True
        )

    def _run(self) -> None:
        try:
            self.poller.run(self._stop)
        except Exception:  # BotPoller.run đã tự bắt lỗi từng lượt; đây chỉ là lưới cuối
            log.exception("bộ nối kênh %s dừng vì lỗi", self.adapter.channel.value)

    def start(self) -> BotChannel:
        self._thread.start()
        return self

    def stop(self, timeout_s: float = 2.0) -> None:
        """Đặt cờ dừng; lượt long polling đang chờ có thể còn tới ``timeout_s`` giây, luồng là daemon nên không giữ tiến trình."""
        self._stop.set()
        if self._thread.is_alive():
            self._thread.join(timeout_s)


def build_bot_channel(center: CommandCenter) -> BotChannel | None:
    """Dựng bộ nối bot theo cấu hình; ``None`` khi chưa có khóa bot hoặc đang OFFLINE."""
    s = center.settings
    token = s.zalo_bot_token if s.bot_kind == "zalo" else s.telegram_bot_token
    if token is None or not token.get_secret_value().strip():
        return None
    if s.mode == OperatingMode.OFFLINE:
        log.info("chế độ OFFLINE: không chạy bộ nối bot")
        return None
    adapter: ChannelAdapter = (
        ZaloBotAdapter(ZaloHttpClient(token))
        if s.bot_kind == "zalo"
        else TelegramBotAdapter(TelegramHttpClient(token))
    )
    journal = ChannelJournal(s.state_dir / "channel_journal.json")
    gateway = ChannelGateway(center, AttachmentStore(s.state_dir / "attachments"), journal=journal)
    poller = BotPoller(adapter, gateway, JsonCursorStore(s.state_dir / "channel_cursor.json"))
    return BotChannel(poller, adapter)


def start_bot_channel(center: CommandCenter) -> BotChannel | None:
    channel = build_bot_channel(center)
    return channel.start() if channel is not None else None
