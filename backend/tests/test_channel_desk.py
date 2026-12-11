"""F05 T030, T032: bàn trực thấy nhãn "mô phỏng" và cờ "có đính kèm thoại" ở từng tin đã gộp. Dữ liệu tổng hợp."""

from __future__ import annotations

from pydantic import SecretStr

from cuunan.config import OperatingMode, Settings
from cuunan.domain.enums import Channel
from cuunan.intake.channels import (
    AttachmentStore,
    BotPoller,
    ChannelGateway,
    FakeBotAdapter,
    FakeBotServer,
    MemoryCursorStore,
)
from cuunan.service import CommandCenter
from cuunan.service.views import incident_view, message_flags

OGG = b"OggS" + b"\x00" * 64


def _drain(center: CommandCenter) -> None:
    while (item := center.intake_queue.pop()) is not None:
        center._process_intake(item)  # kiểm thử chạy tiến trình nền đồng bộ


def test_desk_sees_simulated_and_voice(settings: Settings, clock, tmp_path) -> None:
    center = CommandCenter(
        settings.model_copy(update={"mode": OperatingMode.ONLINE, "contact_key": SecretStr("test-key")}),
        use_configured_client=False,
        clock=clock,
    )
    server = FakeBotServer()
    server.push_text("chat-1", "nuoc ngap toi mai nha, thon 3 xa Hoa Binh, 4 nguoi, co tre nho")
    server.push_voice("chat-2", OGG)
    gateway = ChannelGateway(center, AttachmentStore(tmp_path))
    BotPoller(FakeBotAdapter(server), gateway, MemoryCursorStore()).run(max_rounds=3, stop_when_idle=True)
    center.accept("nuoc ngap thon 5, 2 nguoi gia", Channel.ZALO)
    _drain(center)

    flags = {
        (r["channel"], r["simulated"], r["has_voice"])
        for inc in center.store.incidents.values()
        for r in incident_view(inc, detail=True, messages=center.store.messages)["requests"]
    }
    assert ("telegram", True, False) in flags  # tin chữ từ bot giả lập
    assert ("zalo", False, False) in flags  # tin thật không bị gắn nhãn
    assert all(simulated for channel, simulated, _ in flags if channel == "telegram")
    (voice,) = [m for m in center.store.messages.values() if m.attachments]
    assert message_flags(voice.msg_id, center.store.messages) == {"simulated": True, "has_voice": True}


def test_view_without_messages_defaults_false(settings: Settings, clock) -> None:
    center = CommandCenter(settings, use_configured_client=False, clock=clock)
    center.ingest("nuoc ngap thon 5, 2 nguoi gia", Channel.ZALO)
    (inc,) = center.store.incidents.values()
    (req,) = incident_view(inc, detail=True)["requests"]
    assert (req["simulated"], req["has_voice"]) == (False, False)
