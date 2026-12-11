"""F05 T030: khởi động bộ nối bot theo cấu hình; lỗi ngoài mạng trong cổng không làm luồng poll chết im lặng.

Dữ liệu tổng hợp; không mở mạng (bộ nối thật chỉ được dựng, không chạy).
"""

from __future__ import annotations

import pytest
from pydantic import SecretStr

from cuunan.config import OperatingMode, Settings
from cuunan.domain.enums import Channel
from cuunan.intake.channels import (
    AttachmentStore,
    BotPoller,
    ChannelGateway,
    ChannelUpdate,
    FakeBotAdapter,
    FakeBotServer,
    MemoryCursorStore,
    TelegramBotAdapter,
    ZaloBotAdapter,
)
from cuunan.intake.channels.base import ChannelAdapter
from cuunan.intake.channels.runtime import build_bot_channel
from cuunan.intake.models import IntakeReceipt
from cuunan.service import CommandCenter

TOKEN = SecretStr("123456:TOKEN-TONG-HOP")


def _center(settings: Settings, clock, **update: object) -> CommandCenter:
    return CommandCenter(settings.model_copy(update=update), use_configured_client=False, clock=clock)


def _online(settings: Settings, clock, **update: object) -> CommandCenter:
    return _center(settings, clock, mode=OperatingMode.ONLINE, contact_key=SecretStr("test-key"), **update)


def test_bot_channel_needs_token_and_network(settings, clock):
    telegram = {"bot_kind": "telegram"}
    assert build_bot_channel(_online(settings, clock, **telegram)) is None  # chưa có khóa
    assert build_bot_channel(_online(settings, clock, telegram_bot_token=SecretStr("  "), **telegram)) is None
    assert (
        build_bot_channel(_center(settings, clock, telegram_bot_token=TOKEN, **telegram)) is None
    )  # OFFLINE
    channel = build_bot_channel(_online(settings, clock, telegram_bot_token=TOKEN, **telegram))
    assert channel is not None
    assert isinstance(channel.adapter, TelegramBotAdapter)
    assert channel.adapter.channel == Channel.TELEGRAM
    assert channel.adapter.simulated is False


def test_zalo_bot_is_the_default_kind(settings, clock):
    """Q1 đã chốt: kênh bot là Zalo Bot của nhóm; Telegram là bản thứ hai."""
    assert settings.bot_kind == "zalo"
    assert build_bot_channel(_online(settings, clock)) is None  # chưa có khóa Zalo
    assert build_bot_channel(_online(settings, clock, telegram_bot_token=TOKEN)) is None  # khóa sai loại
    assert build_bot_channel(_center(settings, clock, zalo_bot_token=TOKEN)) is None  # OFFLINE
    channel = build_bot_channel(_online(settings, clock, zalo_bot_token=TOKEN))
    assert channel is not None
    assert isinstance(channel.adapter, ZaloBotAdapter)
    assert channel.adapter.channel == Channel.ZALO
    assert channel.adapter.simulated is False


def test_token_comes_from_environment(monkeypatch):
    monkeypatch.setenv("CUUNAN_TELEGRAM_BOT_TOKEN", TOKEN.get_secret_value())
    monkeypatch.setenv("CUUNAN_ZALO_BOT_TOKEN", TOKEN.get_secret_value())
    monkeypatch.setenv("CUUNAN_BOT_KIND", "telegram")
    s = Settings(_env_file=None)  # pyright: ignore[reportCallIssue]
    assert s.telegram_bot_token is not None
    assert s.telegram_bot_token.get_secret_value() == TOKEN.get_secret_value()
    assert s.zalo_bot_token is not None
    assert s.zalo_bot_token.get_secret_value() == TOKEN.get_secret_value()
    assert s.bot_kind == "telegram"
    assert TOKEN.get_secret_value() not in repr(s)


class FlakyGateway(ChannelGateway):
    """Cổng ném lỗi không phải lỗi mạng ``fail_times`` lần đầu, rồi chạy bình thường."""

    def __init__(self, *args: object, fail_times: int, **kwargs: object) -> None:
        super().__init__(*args, **kwargs)  # pyright: ignore[reportArgumentType]
        self.fail_times = fail_times

    def accept(self, update: ChannelUpdate, adapter: ChannelAdapter) -> IntakeReceipt:
        if self.fail_times:
            self.fail_times -= 1
            raise ValueError("lỗi kho tổng hợp: nuoc ngap thon 3")  # thông điệp có nội dung tin
        return super().accept(update, adapter)


@pytest.mark.parametrize("fail_times", [1, 3])
def test_gateway_error_backs_off_and_resumes(settings, clock, tmp_path, caplog, fail_times):
    center = _online(settings, clock)
    server = FakeBotServer()
    server.push_text("chat-1", "nuoc ngap thon 3, 2 nguoi")
    server.push_text("chat-2", "nuoc ngap thon 4")
    gateway = FlakyGateway(center, AttachmentStore(tmp_path), fail_times=fail_times)
    cursors = MemoryCursorStore()
    slept: list[float] = []
    poller = BotPoller(FakeBotAdapter(server), gateway, cursors, sleep=slept.append)

    assert poller.run(max_rounds=10, stop_when_idle=True) == 2

    messages = [m for m in center.store.messages.values() if m.channel == Channel.TELEGRAM]
    assert len(messages) == 2  # không thiếu, không trùng
    assert cursors.load(Channel.TELEGRAM) == "101"
    assert slept == [1, 2, 4][:fail_times]
    errors = [e for e in center.ledger if e.action == "MSG:CHANNEL_ERROR"]
    if fail_times < 3:
        assert errors == []
    else:
        (entry,) = errors
        assert entry.payload["error_type"] == "ValueError"
        assert entry.payload["consecutive_failures"] == 3
        assert entry.payload["channel"] == "telegram"
    assert "ValueError" in caplog.text
    assert "nuoc ngap" not in caplog.text  # không ghi nội dung tin vào nhật ký
