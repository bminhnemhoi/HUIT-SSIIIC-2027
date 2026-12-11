"""F05 Q1: bộ nối Zalo Bot của nhóm (Zalo Bot Platform) với máy chủ giả lập. Dữ liệu tổng hợp, không mở mạng.

Hình dạng JSON theo tài liệu chính thức tra 11/12/2026 (https://bot.zapps.me/docs): getUpdates long polling, mỗi lần
một sự kiện, 408 là hết giờ chờ; sendMessage ``chat_id``/``text`` 1–2000 ký tự; 422, 429 là lỗi gửi.
"""

from __future__ import annotations

import json
import logging
from datetime import UTC, datetime, timedelta

import pytest
from pydantic import SecretStr

from cuunan.config import OperatingMode, Settings
from cuunan.domain.enums import Channel
from cuunan.domain.models import CitizenMessage
from cuunan.intake.channels import (
    AttachmentStore,
    BotPoller,
    ChannelGateway,
    FakeZaloAdapter,
    FakeZaloBotServer,
    JsonCursorStore,
    MemoryCursorStore,
    ZaloBotAdapter,
    ZaloHttpClient,
)
from cuunan.service import CommandCenter

JPEG = b"\xff\xd8\xff\xe0" + b"\x00" * 64
AAC = b"\xff\xf1\x50\x80" + b"\x00" * 64  # khung ADTS của tệp .aac
TOKEN = "1459232241454765289:TOKEN-ZALO-TONG-HOP"


class FakeClock:
    def __init__(self) -> None:
        self.now = datetime(2025, 11, 19, 21, 0, tzinfo=UTC)
        self.slept: list[float] = []

    def __call__(self) -> datetime:
        return self.now

    def sleep(self, seconds: float) -> None:
        self.slept.append(seconds)
        self.now += timedelta(seconds=seconds)


@pytest.fixture
def center(settings: Settings, clock) -> CommandCenter:
    online = settings.model_copy(update={"mode": OperatingMode.ONLINE, "contact_key": SecretStr("test-key")})
    return CommandCenter(online, use_configured_client=False, clock=clock)


def _zalo(center: CommandCenter):
    return sorted(
        (m for m in center.store.messages.values() if m.channel == Channel.ZALO), key=lambda m: m.received_at
    )


def _gateway(center: CommandCenter, tmp_path, **kwargs) -> ChannelGateway:
    return ChannelGateway(center, AttachmentStore(tmp_path / "attachments"), **kwargs)


def _replies(center: CommandCenter) -> list[tuple[str, str | None]]:
    return [
        (e.action, e.payload.get("template_id"))
        for e in center.ledger
        if e.action in {"MSG:REPLY_SENT", "MSG:REPLY_FAILED", "MSG:REPLY_SKIPPED"}
    ]


def test_text_image_voice_become_messages(center, tmp_path):
    server = FakeZaloBotServer(token=TOKEN)
    server.push_text("chat-a", "nuoc ngap toi mai, thon 3 xa Hoa Binh, 4 nguoi")
    server.push_image("chat-b", JPEG, caption="nha bi ngap")
    server.push_voice("chat-c", AAC)
    server.push_link("chat-d", "https://maps.app.goo.gl/abc", caption="vi tri nha toi")
    gateway = _gateway(center, tmp_path)
    poller = BotPoller(FakeZaloAdapter(server), gateway, MemoryCursorStore(), sleep=lambda _: None)

    assert poller.run(max_rounds=10, stop_when_idle=True) == 4

    messages = _zalo(center)
    assert len(messages) == 4
    assert all(m.simulated for m in messages)
    assert {m.source_ref.split(":", 1)[1] for m in messages if m.source_ref} == set(server.message_ids)
    texts = [m.text for m in messages]
    assert texts[0].startswith("nuoc ngap")
    assert texts[1] == "nha bi ngap"
    assert texts[2] == "[Tin thoại]"
    assert "https://maps.app.goo.gl/abc" in texts[3]
    assert messages[1].attachments[0].startswith("image:")
    assert messages[2].attachments[0].startswith("voice:")
    assert all(m.reported_location is None for m in messages)  # Zalo Bot không có vị trí ghim
    assert [msg_id for msg_id, _ in gateway.forwarded_photos] == [messages[1].msg_id]
    # thoại chưa duyệt: thêm mẫu xin nhắn chữ; mọi tin trả lời ≤ 2000 ký tự
    assert ("MSG:REPLY_SKIPPED", "XIN_NHAN_CHU") in _replies(center)  # mẫu chờ duyệt: không gửi
    assert all(1 <= len(text) <= 2000 for _, text in server.sent)


def test_sticker_is_skipped_without_blocking(center, tmp_path):
    server = FakeZaloBotServer(token=TOKEN)
    server.push_sticker("chat-a")
    server.push_text("chat-b", "can giup o thon 2")
    poller = BotPoller(
        FakeZaloAdapter(server), _gateway(center, tmp_path), MemoryCursorStore(), sleep=lambda _: None
    )
    assert poller.run(max_rounds=10, stop_when_idle=False) == 1
    assert [m.text for m in _zalo(center)] == ["can giup o thon 2"]


def test_idle_408_is_not_an_error(center, tmp_path):
    server = FakeZaloBotServer(token=TOKEN)
    slept: list[float] = []
    poller = BotPoller(
        FakeZaloAdapter(server), _gateway(center, tmp_path), MemoryCursorStore(), sleep=slept.append
    )
    assert poller.run(max_rounds=3) == 0
    assert slept == []  # 408 là hết giờ chờ, không chờ lùi
    assert server.polls == 3
    assert not [e for e in center.ledger if e.action == "MSG:CHANNEL_ERROR"]


def test_three_outages_no_loss_no_dup(center, tmp_path, capsys):
    """SC-005: đo ba lần ngắt mạng 10 phút và giao lại tin cũ trên Zalo giả lập."""
    clock = FakeClock()
    server = FakeZaloBotServer(token=TOKEN, clock=clock)
    gateway = _gateway(center, tmp_path)
    sent = 0
    catch_up_seconds: list[float] = []
    for _ in range(3):
        for _ in range(2):
            server.push_text(f"chat-{sent}", f"tin so {sent}: nuoc len o thon {sent % 5}")
            sent += 1
        poller = BotPoller(
            FakeZaloAdapter(server), gateway, JsonCursorStore(tmp_path / "cursor.json"), sleep=clock.sleep
        )
        assert poller.run(max_rounds=10, stop_when_idle=True) == 2
        network_restored_at = clock.now + timedelta(minutes=10)
        server.outage(until=network_restored_at)
        for _ in range(4):
            server.push_text(f"chat-{sent}", f"tin so {sent}: mat lien lac o thon {sent % 5}")
            sent += 1
        server.redeliver(server.message_ids[sent - 5])  # sự kiện đã giao trước lần ngắt
        restarted = BotPoller(
            FakeZaloAdapter(server), gateway, JsonCursorStore(tmp_path / "cursor.json"), sleep=clock.sleep
        )
        assert restarted.run(max_rounds=200, stop_when_idle=True) == 5
        catch_up_seconds.append((clock.now - network_restored_at).total_seconds())
    messages = _zalo(center)
    received_ids = {m.source_ref for m in messages}
    expected_ids = {f"zalo:{message_id}" for message_id in server.message_ids}
    assert received_ids == expected_ids
    assert len(messages) == len(expected_ids) == sent == 18
    receipts = [e for e in center.ledger if e.action == "MSG:REPLY_SENT"]
    assert len(receipts) == len(server.sent) == sent
    assert {chat for chat, _ in server.sent} == {f"chat-{i}" for i in range(sent)}
    assert max(clock.slept) == 60
    assert all(0 <= delay <= 60 for delay in catch_up_seconds)
    with capsys.disabled():
        print(
            "SC-005 Zalo",
            json.dumps(
                {
                    "outages": len(catch_up_seconds),
                    "outage_min": 10,
                    "unique_updates": sent,
                    "redelivered_updates": len(catch_up_seconds),
                    "missing": len(expected_ids - received_ids),
                    "duplicated": len(messages) - len(received_ids),
                    "replies_sent": len(server.sent),
                    "catch_up_s": catch_up_seconds,
                },
                sort_keys=True,
            ),
        )


def test_unsupported_still_gets_receipt_and_guidance(center, tmp_path):
    server = FakeZaloBotServer(token=TOKEN)
    server.push_unsupported("chat-a")
    poller = BotPoller(
        FakeZaloAdapter(server), _gateway(center, tmp_path), MemoryCursorStore(), sleep=lambda _: None
    )
    assert poller.run(max_rounds=3, stop_when_idle=True) == 1
    (msg,) = _zalo(center)
    assert msg.text == "[Tin không đọc được nội dung]"
    # KHONG_DOC_DUOC chờ Vai A và F16 duyệt: chưa gửi, chỉ ghi lại (rà soát vòng 7, phát hiện 7)
    assert _replies(center) == [("MSG:REPLY_SENT", "TIEP_NHAN"), ("MSG:REPLY_SKIPPED", "KHONG_DOC_DUOC")]
    assert "112" in server.sent[-1][1]  # biên nhận đã duyệt có chân tin "Khẩn cấp gọi 112"
    assert msg.msg_id  # tin vẫn có biên nhận


@pytest.mark.parametrize(("setup", "code"), [("block", "zalo_422"), ("quota", "zalo_429")])
def test_reply_failure_is_recorded_and_message_kept(center, tmp_path, setup, code):
    server = FakeZaloBotServer(token=TOKEN)
    server.push_text("chat-a", "nuoc ngap thon 1")
    if setup == "block":
        server.block_chat("chat-a")
    else:
        server.quota_exhausted = True
    poller = BotPoller(
        FakeZaloAdapter(server), _gateway(center, tmp_path), MemoryCursorStore(), sleep=lambda _: None
    )
    assert poller.run(max_rounds=3, stop_when_idle=True) == 1
    assert len(_zalo(center)) == 1
    (failed,) = [e for e in center.ledger if e.action == "MSG:REPLY_FAILED"]
    assert failed.payload["error"] == code
    assert server.sent == []


def test_send_refuses_text_over_2000():
    server = FakeZaloBotServer(token=TOKEN)
    adapter = FakeZaloAdapter(server)
    # CitizenMessage đã chặn 500 ký tự; bộ nối vẫn tự kiểm giới hạn 2000 của Zalo cho mọi nguồn tin ra
    long = CitizenMessage.model_construct(
        ticket_code="K7M2QX",
        contact_ref=None,
        channel=Channel.ZALO,
        template_id="TIEP_NHAN",
        body_vi="a" * 2001,
    )
    result = adapter.send(long, "chat-a")
    assert not result.ok
    assert result.error == "qua_2000_ky_tu"
    assert server.sent == []


def test_token_not_in_logs_or_errors(caplog):
    caplog.set_level(logging.DEBUG)
    server = FakeZaloBotServer(token=TOKEN)
    server.push_image("chat-a", JPEG)
    client = ZaloHttpClient(SecretStr(TOKEN), transport=server.transport())
    adapter = ZaloBotAdapter(client)
    assert len(adapter.poll(None, 1)) == 1
    assert adapter.poll(None, 1) == []  # 408
    server.outage(until=datetime.now(UTC) + timedelta(hours=1))
    with pytest.raises(ConnectionError) as info:
        adapter.poll(None, 1)
    assert "TOKEN-ZALO" not in str(info.value)
    assert info.value.__cause__ is None
    assert "TOKEN-ZALO" not in caplog.text
    assert server.paths
    assert all(p.startswith("/bot") for p in server.paths)  # token đúng chỗ trong đường dẫn


def test_wrong_token_is_rejected_by_fake_server():
    server = FakeZaloBotServer(token=TOKEN)
    client = ZaloHttpClient(SecretStr("sai:token"), transport=server.transport())
    with pytest.raises(ConnectionError, match="401"):
        ZaloBotAdapter(client).poll(None, 1)


def test_compressed_file_is_refused_but_message_kept(center, tmp_path):
    server = FakeZaloBotServer(token=TOKEN)
    server.gzip_files = True  # chặn bom nén: không giải nén tệp tải về
    server.push_image("chat-a", JPEG)
    poller = BotPoller(
        FakeZaloAdapter(server), _gateway(center, tmp_path), MemoryCursorStore(), sleep=lambda _: None
    )
    assert poller.run(max_rounds=3, stop_when_idle=True) == 1
    (msg,) = _zalo(center)
    assert msg.text == "[Ảnh không tải được]"
    assert msg.attachments == []


def test_oversized_file_is_capped_and_rejected(center, tmp_path):
    server = FakeZaloBotServer(token=TOKEN)
    server.push_image("chat-a", JPEG + b"\x00" * (11 * 1024 * 1024), caption="anh lon")
    poller = BotPoller(
        FakeZaloAdapter(server), _gateway(center, tmp_path), MemoryCursorStore(), sleep=lambda _: None
    )
    assert poller.run(max_rounds=3, stop_when_idle=True) == 1
    (msg,) = _zalo(center)
    assert msg.text == "anh lon"
    assert msg.attachments == []
    (rejected,) = [e for e in center.ledger if e.action == "MSG:ATTACHMENT_REJECTED"]
    assert rejected.payload["reason"] == "tệp lớn hơn 10 MB"


def test_image_only_over_limit_still_gets_receipt(center, tmp_path):
    """Rà soát vòng 7, phát hiện 3 trên Zalo: ảnh không chú thích quá 10 MB vẫn thành tin có biên nhận."""
    server = FakeZaloBotServer(token=TOKEN)
    server.push_image("chat-a", JPEG + b"\x00" * (11 * 1024 * 1024))
    poller = BotPoller(
        FakeZaloAdapter(server), _gateway(center, tmp_path), MemoryCursorStore(), sleep=lambda _: None
    )
    assert poller.run(max_rounds=3, stop_when_idle=True) == 1
    (msg,) = _zalo(center)
    assert msg.text == "[Ảnh quá lớn, không nhận được]"
    assert [e.action for e in center.ledger if e.action == "MSG:ATTACHMENT_REJECTED"] == [
        "MSG:ATTACHMENT_REJECTED"
    ]
    assert _replies(center) == [("MSG:REPLY_SENT", "TIEP_NHAN")]
