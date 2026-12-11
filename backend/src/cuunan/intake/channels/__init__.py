"""Bộ nối kênh của cổng tiếp nhận (F05 US4, GĐ1): Zalo Bot của nhóm (chính), Telegram (thứ hai), SMS, cùng bản giả lập."""

from cuunan.intake.channels.attachments import AttachmentRejectedError, AttachmentStore, StoredAttachment
from cuunan.intake.channels.base import (
    AttachmentIn,
    ChannelAdapter,
    ChannelGateway,
    ChannelUpdate,
    SendResult,
)
from cuunan.intake.channels.bot import (
    BotPoller,
    JsonCursorStore,
    MemoryCursorStore,
    TelegramBotAdapter,
    TelegramHttpClient,
)
from cuunan.intake.channels.fake_bot import FakeBotAdapter, FakeBotServer
from cuunan.intake.channels.fake_sms import FakeSmsGateway
from cuunan.intake.channels.fake_zalo import FakeZaloAdapter, FakeZaloBotServer
from cuunan.intake.channels.journal import ChannelJournal
from cuunan.intake.channels.sms import SmsAdapter
from cuunan.intake.channels.zalo_bot import ZaloBotAdapter, ZaloHttpClient

__all__ = [
    "AttachmentIn",
    "AttachmentRejectedError",
    "AttachmentStore",
    "BotPoller",
    "ChannelAdapter",
    "ChannelGateway",
    "ChannelJournal",
    "ChannelUpdate",
    "FakeBotAdapter",
    "FakeBotServer",
    "FakeSmsGateway",
    "FakeZaloAdapter",
    "FakeZaloBotServer",
    "JsonCursorStore",
    "MemoryCursorStore",
    "SendResult",
    "SmsAdapter",
    "StoredAttachment",
    "TelegramBotAdapter",
    "TelegramHttpClient",
    "ZaloBotAdapter",
    "ZaloHttpClient",
]
