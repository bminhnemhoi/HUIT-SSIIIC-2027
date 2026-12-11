"""F05 T025, T026, T028: bộ nối bot qua máy chủ bot giả lập (AC-F05-12, AC-F05-13, AC-F05-15).

Mọi dữ liệu là tổng hợp. Máy chủ giả lập không mở cổng mạng; đồng hồ và hàm ngủ là giả nên "mất mạng 10 phút" chạy tức thì.
"""

from __future__ import annotations

import json
import time
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from pydantic import SecretStr

from cuunan.config import OperatingMode, Settings
from cuunan.domain.enums import Channel
from cuunan.intake.channels import (
    AttachmentStore,
    BotPoller,
    ChannelGateway,
    FakeBotAdapter,
    FakeBotServer,
    JsonCursorStore,
    MemoryCursorStore,
)
from cuunan.service import CommandCenter

JPEG = b"\xff\xd8\xff\xe0" + b"\x00" * 64 + b"anh tong hop"
OGG = b"OggS" + b"\x00" * 60 + b"OpusHead tin thoai tong hop"


class FakeClock:
    def __init__(self) -> None:
        self.now = datetime(2025, 11, 19, 21, 0, tzinfo=UTC)
        self.slept: list[float] = []

    def __call__(self) -> datetime:
        return self.now

    def sleep(self, seconds: float) -> None:
        self.slept.append(seconds)
        self.now += timedelta(seconds=seconds)


class CrashingCursorStore(JsonCursorStore):
    """Giả lập tiến trình dừng sau khi cổng đã lưu tin nhưng trước khi ghi con trỏ."""

    fail_next_save = False

    def save(self, channel: Channel, update_id: str) -> None:
        if self.fail_next_save:
            self.fail_next_save = False
            raise OSError("tiến trình dừng giữa chừng")
        super().save(channel, update_id)


@pytest.fixture
def center(settings: Settings, clock) -> CommandCenter:
    """Bộ nối bot chỉ poll khi có mạng (ONLINE); OFFLINE thì dừng poll, giữ con trỏ."""
    online = settings.model_copy(update={"mode": OperatingMode.ONLINE, "contact_key": SecretStr("test-key")})
    return CommandCenter(online, use_configured_client=False, clock=clock)


def _gateway(center: CommandCenter, tmp_path: Path, **kw: object) -> ChannelGateway:
    return ChannelGateway(center, AttachmentStore(tmp_path / "attachments"), **kw)  # pyright: ignore[reportArgumentType]


def _telegram(center: CommandCenter) -> list:
    return [m for m in center.store.messages.values() if m.channel == Channel.TELEGRAM]


def test_text_photo_and_pin_become_messages(center, tmp_path):
    server = FakeBotServer()
    server.push_text("chat-1", "nha toi o thon 3 xa hoa thinh, nuoc ngap toi mai, 3 nguoi")
    server.push_photo("chat-2", JPEG, caption="")
    server.push_pin("chat-3", 12.7012, 108.0533, accuracy_m=15)
    gateway = _gateway(center, tmp_path)
    poller = BotPoller(FakeBotAdapter(server), gateway, MemoryCursorStore())

    assert poller.poll_once() == 3

    messages = _telegram(center)
    assert len(messages) == 3
    text, photo, pin = sorted(messages, key=lambda m: m.source_ref or "")
    assert "thon 3" in text.text
    assert not text.attachments
    assert len(photo.attachments) == 1
    assert photo.attachments[0].startswith("image:")
    assert gateway.forwarded_photos == [(photo.msg_id, photo.attachments[0])]  # chuyển cho F21
    assert pin.reported_location is not None
    assert pin.reported_location.source == "pin"
    assert (pin.reported_location.lat, pin.reported_location.lon) == (12.7012, 108.0533)
    assert pin.reported_location.accuracy_m == 15

    # Mỗi người gửi nhận mã phiếu qua đúng kênh, đúng cuộc trò chuyện của mình.
    receipts = {r.msg_id: r.ticket_code for r in center.intake_queue.receipts.values()}
    by_chat = dict(server.sent)
    assert set(by_chat) == {"chat-1", "chat-2", "chat-3"}
    for chat, msg in zip(("chat-1", "chat-2", "chat-3"), (text, photo, pin), strict=True):
        assert by_chat[chat].template_id == "TIEP_NHAN"
        assert by_chat[chat].channel == Channel.TELEGRAM
        assert receipts[msg.msg_id] in by_chat[chat].body_vi
    # Mã người dùng của kênh không nằm trong tin đã lưu.
    assert all("chat-" not in (m.text + str(m.contact_ref)) for m in messages)


def test_resume_after_outage_no_gap_no_dup(center, tmp_path):
    clock = FakeClock()
    server = FakeBotServer(clock=clock)
    cursors = CrashingCursorStore(tmp_path / "cursor.json")
    gateway = _gateway(center, tmp_path)
    adapter = FakeBotAdapter(server)
    poller = BotPoller(adapter, gateway, cursors, sleep=clock.sleep)

    server.outage(until=clock.now + timedelta(minutes=10))
    for i in range(7):
        server.push_text(f"chat-{i}", f"tin so {i}: nuoc dang len o thon {i}")
    assert poller.run(max_rounds=200, stop_when_idle=True) == 7  # chờ lùi dần qua 10 phút mất mạng rồi lấy đủ
    assert clock.now - datetime(2025, 11, 19, 21, 0, tzinfo=UTC) >= timedelta(minutes=10)
    assert max(clock.slept) == 60  # chờ lùi dần tối đa 60 giây
    assert clock.slept[:4] == [1, 2, 4, 8]
    assert len(_telegram(center)) == 7

    # Dừng giữa "lưu tin" và "ghi con trỏ": lần chạy sau nhận lại đúng cập nhật đó, cổng bỏ qua bản lặp.
    server.push_text("chat-7", "tin so 7: con 2 nguoi tren mai")
    server.push_text("chat-8", "tin so 8: can xuong")
    cursors.fail_next_save = True
    with pytest.raises(OSError):
        poller.poll_once()
    assert len(_telegram(center)) == 8
    restarted = BotPoller(adapter, gateway, JsonCursorStore(tmp_path / "cursor.json"), sleep=clock.sleep)
    assert restarted.poll_once() == 2
    texts = sorted(m.text for m in _telegram(center))
    assert len(texts) == len(set(texts)) == 9
    assert len([chat for chat, _ in server.sent if chat == "chat-7"]) == 1  # không gửi mã phiếu hai lần


def test_sc005_three_ten_minute_outages(center, tmp_path, capsys):
    """SC-005 (T046): ba lần ngắt mạng 10 phút, tin đến trong và giữa các lần ngắt; khởi động lại sau mỗi lần.

    In một dòng JSON số đo (chạy với ``-s`` để thấy). Thời gian bắt lại tính trên đồng hồ giả: từ lúc mạng có lại tới
    khi tin cuối của lần ngắt đã lưu.
    """
    clock = FakeClock()
    server = FakeBotServer(clock=clock)
    gateway = _gateway(center, tmp_path)
    adapter = FakeBotAdapter(server)
    sent = 0
    catch_up_s: list[float] = []
    wall_s: list[float] = []
    for outage in range(3):
        for _ in range(2):  # trước khi mất mạng
            server.push_text(f"chat-{sent}", f"tin so {sent}: nuoc len o thon {sent % 7}")
            sent += 1
        BotPoller(adapter, gateway, JsonCursorStore(tmp_path / "cursor.json"), sleep=clock.sleep).run(
            max_rounds=5, stop_when_idle=True
        )
        back_at = clock.now + timedelta(minutes=10)
        server.outage(until=back_at)
        for _ in range(5):  # người dân vẫn nhắn trong lúc mất mạng
            server.push_text(f"chat-{sent}", f"tin so {sent}: mat lien lac, can giup o thon {sent % 7}")
            sent += 1
        started = time.perf_counter()
        restarted = BotPoller(adapter, gateway, JsonCursorStore(tmp_path / "cursor.json"), sleep=clock.sleep)
        assert restarted.run(max_rounds=200, stop_when_idle=True) == 5, f"lần ngắt {outage + 1}"
        wall_s.append(round(time.perf_counter() - started, 3))
        catch_up_s.append((clock.now - back_at).total_seconds())
    texts = [m.text for m in _telegram(center)]
    missing = sent - len(set(texts))
    duplicated = len(texts) - len(set(texts))
    replies = [chat for chat, _ in server.sent]
    assert missing == 0
    assert duplicated == 0
    assert len(replies) == len(set(replies)) == sent  # mỗi tin một mã phiếu, không gửi lại
    assert max(catch_up_s) <= 60  # chờ lùi tối đa 60 giây
    with capsys.disabled():
        print(
            json.dumps(
                {
                    "sc005_outages": 3,
                    "outage_min": 10,
                    "messages": sent,
                    "missing": missing,
                    "duplicated": duplicated,
                    "replies_sent": len(replies),
                    "catch_up_s": catch_up_s,
                    "wall_s_per_outage": wall_s,
                }
            )
        )


def test_poller_stops_in_offline_mode(settings, clock, tmp_path):
    offline = CommandCenter(settings, use_configured_client=False, clock=clock)
    assert offline.settings.mode == OperatingMode.OFFLINE
    server = FakeBotServer()
    server.push_text("chat-1", "nuoc ngap")
    poller = BotPoller(FakeBotAdapter(server), _gateway(offline, tmp_path), MemoryCursorStore())
    assert poller.run(max_rounds=3) == 0
    assert server.polls == 0
    assert not _telegram(offline)


def test_unsupported_update_does_not_skip_unstored_message(center, tmp_path):
    server = FakeBotServer()
    server.push_text("chat-1", "nuoc ngap o thon 1")
    server.push_sticker("chat-2")
    server.push_text("chat-3", "nuoc ngap o thon 3")
    cursors = CrashingCursorStore(tmp_path / "cursor.json")
    adapter = FakeBotAdapter(server)
    poller = BotPoller(adapter, _gateway(center, tmp_path), cursors)

    cursors.fail_next_save = True
    with pytest.raises(OSError):
        poller.poll_once()
    assert len(_telegram(center)) == 1
    assert poller.poll_once() == 2
    assert poller.poll_once() == 0
    assert [chat for chat, _ in server.sent] == ["chat-1", "chat-3"]
    assert len(_telegram(center)) == 2


def test_voice_note_when_voice_not_approved(center, tmp_path):
    server = FakeBotServer()
    server.push_voice("chat-9", OGG)
    gateway = _gateway(center, tmp_path)
    BotPoller(FakeBotAdapter(server), gateway, MemoryCursorStore()).poll_once()

    (msg,) = _telegram(center)
    assert len(msg.attachments) == 1
    assert msg.attachments[0].startswith("voice:")  # bàn trực thấy tin có đính kèm thoại
    assert gateway.forwarded_voice == []  # chưa duyệt kênh thoại: không chuyển cho F20
    templates = [m.template_id for chat, m in server.sent if chat == "chat-9"]
    # XIN_NHAN_CHU chờ Vai A và F16 duyệt: không gửi, ghi lại để bàn trực biết (rà soát vòng 7, phát hiện 7)
    assert templates == ["TIEP_NHAN"]
    (skipped,) = [e for e in center.ledger if e.action == "MSG:REPLY_SKIPPED"]
    assert skipped.payload["template_id"] == "XIN_NHAN_CHU"
    assert skipped.payload["reason"] == "mau_chua_duyet"

    approved = _gateway(center, tmp_path, voice_approved=True)
    server.push_voice("chat-10", OGG + b"khac")
    BotPoller(FakeBotAdapter(server), approved, MemoryCursorStore()).poll_once()
    assert len(approved.forwarded_voice) == 1
    assert [m.template_id for chat, m in server.sent if chat == "chat-10"] == ["TIEP_NHAN"]


def test_attachment_limits_do_not_lose_message(center, tmp_path):
    server = FakeBotServer()
    server.push_photo("chat-1", b"\xff\xd8\xff" + b"\x00" * (10 * 1024 * 1024), caption="anh nha bi ngap")
    BotPoller(FakeBotAdapter(server), _gateway(center, tmp_path), MemoryCursorStore()).poll_once()
    (msg,) = _telegram(center)
    assert msg.attachments == []  # tệp quá 10 MB bị bỏ, tin vẫn còn
    assert "anh nha bi ngap" in msg.text
    actions = [e.action for e in center.ledger]
    assert "MSG:ATTACHMENT_REJECTED" in actions


def test_attachment_store_detects_type_by_content(tmp_path):
    store = AttachmentStore(tmp_path)
    jpeg = store.put(JPEG, declared_type="audio/ogg")
    assert (jpeg.kind, jpeg.mime) == ("image", "image/jpeg")
    voice = store.put(OGG, declared_type="image/png")
    assert (voice.kind, voice.mime) == ("voice", "audio/ogg")
    assert store.put(JPEG).ref == jpeg.ref  # cùng nội dung, cùng tệp
    assert (tmp_path / jpeg.ref.split(":", 1)[1]).read_bytes() == JPEG
    unknown = store.put(b"MZ\x90\x00 tep la")
    assert (unknown.kind, unknown.mime) == ("file", "application/octet-stream")


def test_one_broken_file_does_not_block_the_batch(center, tmp_path):
    """Rà soát vòng 7, phát hiện 2: lỗi tải một tệp không làm tắc cả lô; tin vẫn nhận với nhãn tệp hỏng."""
    server = FakeBotServer()
    server.push_text("chat-1", "tin truoc: nuoc ngap thon 1")
    server.push_photo("chat-2", OGG)
    server.push_text("chat-3", "tin sau: nuoc ngap thon 3")
    server.fail_downloads = True
    poller = BotPoller(FakeBotAdapter(server), _gateway(center, tmp_path), MemoryCursorStore())
    assert poller.poll_once() == 3
    texts = sorted(m.text for m in _telegram(center))
    assert texts == ["[Ảnh không tải được]", "tin sau: nuoc ngap thon 3", "tin truoc: nuoc ngap thon 1"]


def test_file_only_message_over_limit_still_gets_receipt(center, tmp_path):
    """Rà soát vòng 7, phát hiện 3: tin chỉ có tệp quá lớn vẫn có biên nhận và nhãn; không tải tệp quá giới hạn."""
    server = FakeBotServer()
    server.push_photo("chat-1", b"\xff\xd8\xff", file_size=25 * 1024 * 1024)  # quá 20 MB của Bot API
    server.push_photo("chat-2", b"\xff\xd8\xff", file_size=12 * 1024 * 1024)  # quá 10 MB của kho
    poller = BotPoller(FakeBotAdapter(server), _gateway(center, tmp_path), MemoryCursorStore())
    assert poller.poll_once() == 2
    assert [m.text for m in _telegram(center)] == ["[Ảnh quá lớn, không nhận được]"] * 2
    assert server.downloads == 0  # biết cỡ trước thì không tải
    rejected = [e for e in center.ledger if e.action == "MSG:ATTACHMENT_REJECTED"]
    assert len(rejected) == 2
    assert len([1 for chat, m in server.sent if m.template_id == "TIEP_NHAN"]) == 2
