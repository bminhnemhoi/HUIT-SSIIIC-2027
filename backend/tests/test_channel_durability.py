"""F05 rà soát vòng 7 (phát hiện 1, 4): tin, mã phiếu và khóa chống trùng sống qua khởi động lại; biên nhận và chuyển
tiếp lỗi thì thử lại. Áp cho cả bộ nối Telegram và Zalo. Dữ liệu tổng hợp, không mở mạng.

Kho tin của ``CommandCenter`` còn nằm trong RAM (hàng đợi bền T021 chưa có), nên cổng kênh giữ một sổ ghi bền
(``ChannelJournal``): cập nhật được ghi vào sổ TRƯỚC khi con trỏ tiến; khi khởi động lại, tin chưa xử lý xong được nhận
lại với đúng mã phiếu cũ, không gửi lại biên nhận đã gửi.
"""

from __future__ import annotations

import contextlib

from pydantic import SecretStr

from cuunan.config import OperatingMode, Settings
from cuunan.domain.enums import Channel
from cuunan.intake.channels import (
    AttachmentStore,
    BotPoller,
    ChannelGateway,
    ChannelJournal,
    FakeBotAdapter,
    FakeBotServer,
    FakeSmsGateway,
    FakeZaloAdapter,
    FakeZaloBotServer,
    JsonCursorStore,
    MemoryCursorStore,
    SmsAdapter,
)
from cuunan.service import CommandCenter

JPEG = b"\xff\xd8\xff\xe0" + b"\x00" * 64


class CrashingCursorStore(JsonCursorStore):
    fail_next_save = False

    def save(self, channel: Channel, update_id: str) -> None:
        if self.fail_next_save:
            self.fail_next_save = False
            raise OSError("tiến trình dừng trước khi ghi con trỏ (giả lập)")
        super().save(channel, update_id)


def _online(settings: Settings, clock) -> CommandCenter:
    s = settings.model_copy(update={"mode": OperatingMode.ONLINE, "contact_key": SecretStr("test-key")})
    return CommandCenter(s, use_configured_client=False, clock=clock)


def _gateway(center: CommandCenter, tmp_path, **kwargs) -> ChannelGateway:
    journal = ChannelJournal(tmp_path / "channel_journal.json")
    return ChannelGateway(center, AttachmentStore(tmp_path / "attachments"), journal=journal, **kwargs)


def _messages(center: CommandCenter, channel: Channel):
    return sorted((m for m in center.store.messages.values() if m.channel == channel), key=lambda m: m.text)


def _tickets(center: CommandCenter) -> list[str]:
    return sorted(r.ticket_code for r in center.intake_queue.receipts.values())


def _drain(center: CommandCenter) -> None:
    while (item := center.intake_queue.pop()) is not None:
        center._process_intake(item)  # tiến trình nền chạy đồng bộ trong kiểm thử


def test_restart_after_cursor_saved_reaccepts_from_journal(settings, clock, tmp_path):
    """Con trỏ đã qua tin nhưng tin chưa xử lý: khởi động lại thì tin vẫn có, cùng mã phiếu, không gửi lại."""
    server = FakeBotServer()
    server.push_text("chat-1", "nuoc ngap thon 1, 3 nguoi")
    server.push_text("chat-2", "nuoc ngap thon 2, 1 nguoi gia")
    first = _online(settings, clock)
    cursor = tmp_path / "cursor.json"
    assert (
        BotPoller(FakeBotAdapter(server), _gateway(first, tmp_path), JsonCursorStore(cursor)).poll_once() == 2
    )
    tickets = _tickets(first)

    restarted = _online(settings, clock)  # tiến trình mới: kho trong RAM trống
    poller = BotPoller(FakeBotAdapter(server), _gateway(restarted, tmp_path), JsonCursorStore(cursor))
    poller.run(max_rounds=3, stop_when_idle=True)

    assert [m.text for m in _messages(restarted, Channel.TELEGRAM)] == [
        "nuoc ngap thon 1, 3 nguoi",
        "nuoc ngap thon 2, 1 nguoi gia",
    ]
    assert _tickets(restarted) == tickets  # người dân giữ đúng mã đã nhận
    assert len(server.sent) == 2  # không gửi lại biên nhận
    poller.run(max_rounds=3, stop_when_idle=True)
    assert len(_messages(restarted, Channel.TELEGRAM)) == 2


def test_restart_before_cursor_saved_keeps_ticket(settings, clock, tmp_path):
    """Dừng sau khi gửi biên nhận, trước khi ghi con trỏ: Telegram giao lại, không cấp mã mới, không gửi lại."""
    server = FakeBotServer()
    server.push_text("chat-1", "can giup o thon 3")
    first = _online(settings, clock)
    cursors = CrashingCursorStore(tmp_path / "cursor.json")
    cursors.fail_next_save = True
    poller = BotPoller(FakeBotAdapter(server), _gateway(first, tmp_path), cursors)
    with contextlib.suppress(OSError):
        poller.poll_once()
    (ticket,) = _tickets(first)

    restarted = _online(settings, clock)
    BotPoller(
        FakeBotAdapter(server), _gateway(restarted, tmp_path), JsonCursorStore(tmp_path / "cursor.json")
    ).run(max_rounds=3, stop_when_idle=True)
    assert _tickets(restarted) == [ticket]
    assert len(_messages(restarted, Channel.TELEGRAM)) == 1
    assert len(server.sent) == 1


def test_processed_update_survives_restart_without_duplicate(settings, clock, tmp_path):
    """Rà soát vòng 8, phát hiện 2: tin đã xử lý vẫn có trên bàn trực sau khởi động lại (cùng mã phiếu, không gửi
    lại biên nhận); kênh giao lại cũng không sinh bản thứ hai."""
    server = FakeZaloBotServer(token="1:t")
    message_id = server.push_text("chat-1", "nuoc ngap thon 4, 2 nguoi")
    first = _online(settings, clock)
    poller = BotPoller(FakeZaloAdapter(server), _gateway(first, tmp_path), MemoryCursorStore())
    poller.run(max_rounds=3, stop_when_idle=True)
    _drain(first)
    poller.poll_once()  # lượt sau thấy tin đã xử lý xong
    tickets = _tickets(first)

    restarted = _online(settings, clock)
    server.redeliver(message_id)
    BotPoller(FakeZaloAdapter(server), _gateway(restarted, tmp_path), MemoryCursorStore()).run(
        max_rounds=3, stop_when_idle=True
    )
    _drain(restarted)
    assert [m.text for m in _messages(restarted, Channel.ZALO)] == ["nuoc ngap thon 4, 2 nguoi"]
    assert _tickets(restarted) == tickets
    assert len(restarted.store.incidents) == 1  # sự vụ dựng lại trên bàn trực
    assert len(server.sent) == 1


def test_journal_on_disk_has_no_raw_personal_data(settings, clock, tmp_path):
    """Rà soát vòng 8, phát hiện 1: tệp sổ ghi không chứa văn bản, số hay mã người gửi, tọa độ dạng thô."""
    phone = "0900000123"
    server = FakeBotServer()
    server.push_text("chat-7781", f"nuoc ngap toi mai nha ba Lan, thon 3, goi {phone}")
    server.push_pin("chat-7781", 16.4637, 107.5909, accuracy_m=12)
    center = _online(settings, clock)
    poller = BotPoller(FakeBotAdapter(server), _gateway(center, tmp_path), MemoryCursorStore())
    poller.poll_once()
    _drain(center)
    poller.poll_once()
    raw = (tmp_path / "channel_journal.json").read_text(encoding="utf-8")
    for secret in (phone, "ba Lan", "chat-7781", "16.4637", "107.5909"):
        assert secret not in raw
    # đọc lại được bằng khóa của máy: khởi động lại vẫn dựng lại đúng tin và vị trí
    restarted = _online(settings, clock)
    _gateway(restarted, tmp_path).pump(FakeBotAdapter(server))
    texts = [m.text for m in _messages(restarted, Channel.TELEGRAM)]
    assert any("ba Lan" in t for t in texts)
    pinned = [m for m in _messages(restarted, Channel.TELEGRAM) if m.reported_location is not None]
    assert pinned[0].reported_location.lat == 16.4637


class CrashAfterSendJournal(ChannelJournal):
    """Giả lập tiến trình dừng sau khi kênh đã nhận tin gửi, trước khi sổ ghi được trạng thái "sent"."""

    crash = True

    def put(self, key, entry):
        if self.crash and "sent" in entry.get("replies", {}).values():
            self.crash = False
            raise OSError("tiến trình dừng ngay sau khi gửi (giả lập)")
        super().put(key, entry)


def test_receipt_resend_window_uses_idempotency_key(settings, clock, tmp_path):
    """Rà soát vòng 8, phát hiện 4: ghi ý định trước khi gửi; gửi lại sau sự cố mang cùng khóa idempotency (cổng SMS
    giả lập bỏ bản lặp), sổ cái đánh dấu có thể trùng."""
    sms = FakeSmsGateway()
    sms.receive("0900000123", "nuoc ngap thon 9, 3 nguoi")
    first = _online(settings, clock)
    journal = CrashAfterSendJournal(tmp_path / "channel_journal.json")
    gateway = ChannelGateway(first, AttachmentStore(tmp_path / "attachments"), journal=journal)
    with contextlib.suppress(OSError):
        BotPoller(SmsAdapter(sms), gateway, MemoryCursorStore()).poll_once()
    assert len(sms.outbox) == 1

    restarted = _online(settings, clock)
    BotPoller(SmsAdapter(sms), _gateway(restarted, tmp_path), MemoryCursorStore()).run(
        max_rounds=3, stop_when_idle=True
    )
    assert len(sms.outbox) == 1  # cổng nhận cùng khóa idempotency, không gửi lần hai
    resent = [e for e in restarted.ledger if e.action == "MSG:REPLY_SENT"]
    assert resent
    assert resent[-1].payload["possible_duplicate"] is True


def test_failed_receipt_is_retried_once_back(settings, clock, tmp_path):
    """Biên nhận gửi lỗi (429 hết hạn mức) được thử lại ở lượt sau, gửi đúng một lần."""
    server = FakeZaloBotServer(token="1:t")
    server.push_text("chat-1", "nuoc ngap thon 5")
    server.quota_exhausted = True
    center = _online(settings, clock)
    poller = BotPoller(FakeZaloAdapter(server), _gateway(center, tmp_path), MemoryCursorStore())
    poller.run(max_rounds=2, stop_when_idle=True)
    assert server.sent == []
    server.quota_exhausted = False
    poller.poll_once()
    poller.poll_once()
    assert len(server.sent) == 1
    actions = [e.action for e in center.ledger if e.action.startswith("MSG:REPLY")]
    assert actions == ["MSG:REPLY_FAILED", "MSG:REPLY_SENT"]


def test_blocked_chat_is_not_retried(settings, clock, tmp_path):
    """422 (bot không được gửi tới chat này) là lỗi vĩnh viễn: ghi một lần, không thử lại mãi."""
    server = FakeZaloBotServer(token="1:t")
    server.push_text("chat-1", "nuoc ngap thon 6")
    server.block_chat("chat-1")
    center = _online(settings, clock)
    poller = BotPoller(FakeZaloAdapter(server), _gateway(center, tmp_path), MemoryCursorStore())
    for _ in range(4):
        poller.poll_once()
    assert [e.action for e in center.ledger if e.action.startswith("MSG:REPLY")] == ["MSG:REPLY_FAILED"]


def test_failed_handoff_is_retried(settings, clock, tmp_path):
    """Chuyển ảnh cho F21 ném lỗi sau khi đã lưu tin: lượt sau chuyển lại, không bỏ qua vì "tin trùng"."""
    calls: list[str] = []

    def flaky(msg_id: str, ref: str) -> None:
        calls.append(ref)
        if len(calls) == 1:
            raise RuntimeError("F21 tạm không nhận")

    server = FakeBotServer()
    server.push_photo("chat-1", JPEG, caption="nha bi ngap")
    center = _online(settings, clock)
    poller = BotPoller(
        FakeBotAdapter(server), _gateway(center, tmp_path, photo_handoff=flaky), MemoryCursorStore()
    )
    poller.poll_once()
    poller.poll_once()
    poller.poll_once()
    assert len(calls) == 2  # lỗi một lần, chuyển lại thành công một lần
    assert len(_messages(center, Channel.TELEGRAM)) == 1
