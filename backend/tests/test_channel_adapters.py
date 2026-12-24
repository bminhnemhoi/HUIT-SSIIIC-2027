"""F05 T025–T028: tin từ Zalo Bot, Telegram và SMS đi vào bàn trực, câu trả lời đi ra đúng người (AC-F05-12…15).

Mọi dữ liệu là tổng hợp. Máy chủ giả lập không mở cổng mạng; đồng hồ và hàm ngủ là giả nên "mất mạng 10 phút" chạy tức
thì. Phần lớn ca kiểm thử của Hiếu Nguyễn (nhánh feat/hieu-nguyen-f05-channels), chuyển sang kho bền F03, kho ảnh F21, kho
âm thanh F20 và hàng đợi tin ra F16.
"""

from __future__ import annotations

import base64
import json
from datetime import datetime, timedelta

import pytest

from cuunan.config import OperatingMode, Settings
from cuunan.domain.enums import Channel
from cuunan.domain.models import RawMessage
from cuunan.intake.channels.attachments import sniff
from cuunan.intake.channels.base import ChannelAdapter, ChannelGateway
from cuunan.intake.channels.fake_sms import FakeSmsGateway
from cuunan.intake.channels.fake_telegram import FakeTelegramServer, fake_telegram_adapter
from cuunan.intake.channels.fake_zalo import FakeZaloServer, fake_zalo_adapter
from cuunan.intake.channels.poller import ChannelPoller, JsonCursorStore, MemoryCursorStore
from cuunan.intake.channels.runtime import ChannelRuntime
from cuunan.intake.channels.sms import SmsAdapter
from cuunan.modes.state import ModeChangeRequest
from cuunan.service import CommandCenter
from tests.durable_tools import durable, kill

# Ảnh PNG 1 x 1 hợp lệ: kho ảnh của F21 giải mã thật
PNG = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg=="
)
AAC = b"\xff\xf1\x50\x80" + b"\x00" * 64  # khung ADTS, dạng tin thoại Zalo
OGG = b"OggS" + b"\x00" * 60 + b"OpusHead"
PHONE = "0900000123"
HELP = "nha toi o thon 3 xa Hoa Thinh, nuoc ngap toi mai, 3 nguoi"


def online(settings: Settings, clock, **update: object) -> CommandCenter:
    config = settings.model_copy(update={"mode": OperatingMode.ONLINE, **update})
    return CommandCenter(config, use_configured_client=False, clock=clock)


@pytest.fixture
def center(settings: Settings, clock) -> CommandCenter:
    return online(settings, clock)


def poller(
    center: CommandCenter, adapter: ChannelAdapter, cursors=None, sleep=lambda _: None
) -> ChannelPoller:
    return ChannelPoller(adapter, ChannelGateway(center), cursors or MemoryCursorStore(), sleep=sleep)


def receive(center: CommandCenter, adapter: ChannelAdapter) -> int:
    return poller(center, adapter).run(max_rounds=10, stop_when_idle=True)


def work(center: CommandCenter, adapter: ChannelAdapter) -> None:
    """Xử lý hết tin đang chờ rồi gửi hết câu trả lời đến hạn."""
    while (item := center.intake_queue.pop()) is not None:
        center._process_intake(item)
    ChannelRuntime(center, [adapter], MemoryCursorStore()).send_due()


def messages(center: CommandCenter, channel: Channel) -> list[RawMessage]:
    return [m for m in center.store.messages.values() if m.channel == channel]


def ticket_of(center: CommandCenter, msg: RawMessage) -> str:
    return center._receipt_for(msg.msg_id).ticket_code


def actions(center: CommandCenter, name: str) -> list[dict]:
    return [e.payload for e in center.ledger if e.action == name]


# --- AC-F05-12: chữ, ảnh, vị trí ghim, thoại
def test_telegram_text_photo_and_pin_become_messages(center):
    server = FakeTelegramServer()
    server.push_text("chat-1", HELP)
    server.push_photo("chat-2", PNG)
    server.push_pin("chat-3", 12.8896, 109.257, accuracy_m=15)
    adapter = fake_telegram_adapter(server)
    assert receive(center, adapter) == 3
    work(center, adapter)

    text, photo, pin = messages(center, Channel.TELEGRAM)
    assert "thon 3" in text.text
    assert photo.text == "[Tin chỉ có ảnh]"
    (image_id,) = photo.attachments
    assert image_id in center.images.attachments  # vào kho ảnh F21, không phải kho riêng
    assert pin.reported_location is not None
    assert (pin.reported_location.lat, pin.reported_location.accuracy_m) == (12.8896, 15)
    assert pin.reported_location.source == "pin"

    # Mỗi người nhận đúng mã phiếu của mình, qua đúng cuộc trò chuyện; mã cuộc trò chuyện không nằm trong tin đã lưu
    for chat, msg in (("chat-1", text), ("chat-2", photo), ("chat-3", pin)):
        bodies = [body for to, body in server.sent if to == chat]
        assert any("Mã theo dõi" in b and ticket_of(center, msg) in b for b in bodies)
        assert "chat-" not in msg.model_dump_json()


def test_zalo_text_image_voice_and_link_become_messages(center):
    server = FakeZaloServer(token="1:t")
    server.push_text("chat-a", HELP)
    server.push_image("chat-b", PNG, caption="nha bi ngap")
    server.push_voice("chat-c", AAC)
    server.push_link("chat-d", "https://maps.app.goo.gl/abc", caption="vi tri nha toi")
    server.push_sticker("chat-e")  # không có nội dung nhận được: bỏ qua, không làm tắc
    assert poller(center, fake_zalo_adapter(server)).run(max_rounds=10) == 4

    text, image, voice, link = messages(center, Channel.ZALO)
    assert text.text == HELP
    assert image.text == "nha bi ngap"
    assert len(image.attachments) == 1
    assert "https://maps.app.goo.gl/abc" in link.text
    assert voice.text == "[Tin thoại]"
    (audio_ref,) = voice.attachments
    assert audio_ref.startswith("pii://audio/")
    assert center.audio.get(audio_ref) == AAC
    assert {m.source_ref for m in (text, image, voice, link)} < {f"zalo:{i}" for i in server.message_ids}


def test_desk_sees_simulated_voice_and_no_phone(center):
    server = FakeTelegramServer()
    server.push_voice("chat-1", OGG)
    server.push_text("0900000999", HELP)  # mã cuộc trò chuyện trông giống số điện thoại
    server.push_text("chat-3", "nha o thon 5 xa Hoa Thinh nuoc ngap 2 nguoi gia, goi 0900000123")
    adapter = fake_telegram_adapter(server)
    receive(center, adapter)
    work(center, adapter)
    center.ingest("nuoc ngap thon 6 xa Hoa Thinh, 2 nguoi gia", Channel.ZALO)

    rows = {r["report_id"]: r for i in center.store.incidents for r in center.incident_detail(i)["requests"]}
    voice, plain, with_phone = messages(center, Channel.TELEGRAM)
    (direct,) = messages(center, Channel.ZALO)
    flags = {m: (rows[m]["simulated"], rows[m]["has_voice"], rows[m]["has_contact"]) for m in rows}
    assert flags[voice.msg_id] == (True, True, False)
    assert flags[plain.msg_id] == (True, False, False)
    assert flags[with_phone.msg_id] == (True, False, True)
    assert flags[direct.msg_id] == (False, False, False)
    assert with_phone.contact_ref is not None
    assert center.vault.reveal(with_phone.contact_ref) == PHONE
    assert center.vault.reveal(plain.contact_ref or "") is None


# --- AC-F05-13: mất mạng, giao lại, tắt ngang
@pytest.mark.parametrize("kind", ["telegram", "zalo"])
def test_three_ten_minute_outages_lose_and_duplicate_nothing(settings, clock, tmp_path, kind):
    """SC-005: ba lần ngắt mạng 10 phút, tin đến trong và giữa các lần ngắt, bộ nối khởi động lại sau mỗi lần."""
    center = online(settings, clock)
    server = (
        FakeTelegramServer(clock=clock) if kind == "telegram" else FakeZaloServer(token="1:t", clock=clock)
    )
    adapter = (
        fake_telegram_adapter(server) if isinstance(server, FakeTelegramServer) else fake_zalo_adapter(server)
    )
    slept: list[float] = []

    def sleep(seconds: float) -> None:
        slept.append(seconds)
        clock.advance(seconds=seconds)

    def restarted() -> ChannelPoller:
        return poller(center, adapter, JsonCursorStore(tmp_path / "cursor.json"), sleep)

    sent = 0
    for _ in range(3):
        for count, down in ((2, False), (5, True)):
            back_at = clock() + timedelta(minutes=10)
            if down:
                server.outage(until=back_at)
            for _ in range(count):
                server.push_text(f"chat-{sent}", f"tin so {sent}: nuoc len o thon {sent % 7}")
                sent += 1
            if down and isinstance(server, FakeZaloServer):
                server.redeliver(server.message_ids[0])  # Zalo giao lại một tin đã nhận từ trước
            restarted().run(max_rounds=200, stop_when_idle=True)
            if down:
                assert timedelta(0) <= clock() - back_at <= timedelta(seconds=60)
    assert slept[:7] == [1, 2, 4, 8, 16, 32, 60]
    assert max(slept) == 60

    got = [m.text for m in messages(center, adapter.channel)]
    assert len(got) == len(set(got)) == sent == 21
    work(center, adapter)
    receipts = [(to, body) for to, body in server.sent if "Mã theo dõi" in body]
    assert len(receipts) == len(set(receipts)) == sent


class CrashingCursors(JsonCursorStore):
    """Tiến trình dừng sau khi cổng đã lưu tin, trước khi ghi con trỏ."""

    fail_next = True

    def save(self, channel: Channel, update_id: str) -> None:
        if self.fail_next:
            self.fail_next = False
            raise OSError("dừng giữa chừng (giả lập)")
        super().save(channel, update_id)


def test_killed_before_cursor_saved_keeps_the_ticket(settings, clock, tmp_path):
    """Máy chủ tắt ngang giữa "lưu tin" và "ghi con trỏ": Telegram giao lại, tin cũ, mã phiếu cũ, không gửi lại."""
    config = durable(settings, mode="ONLINE")
    first = CommandCenter(config, use_configured_client=False, clock=clock)
    server = FakeTelegramServer()
    server.push_text("chat-1", HELP)
    server.push_voice("chat-2", OGG)
    adapter = fake_telegram_adapter(server)
    path = tmp_path / "cursor.json"
    with pytest.raises(OSError):
        poller(first, adapter, CrashingCursors(path)).poll_once()
    (msg,) = messages(first, Channel.TELEGRAM)
    ticket = ticket_of(first, msg)
    work(first, adapter)
    assert len(server.sent) >= 1
    before = [to for to, _ in server.sent]
    kill(first)

    second = CommandCenter(config, use_configured_client=False, clock=clock)
    try:
        assert poller(second, adapter, JsonCursorStore(path)).poll_once() == 2
        work(second, adapter)
        text, voice = messages(second, Channel.TELEGRAM)
        assert ticket_of(second, text) == ticket
        assert [to for to, _ in server.sent if to == "chat-1"] == before
        assert any(to == "chat-2" for to, _ in server.sent)  # chưa mất đường trả lời sau khi khởi động lại
        assert second.audio.get(voice.attachments[0]) == OGG
    finally:
        kill(second)


def test_voice_and_reply_address_survive_restart(settings, clock):
    config = durable(settings, mode="ONLINE")
    first = CommandCenter(config, use_configured_client=False, clock=clock)
    server = FakeZaloServer(token="1:t")
    server.push_voice("chat-1", AAC)
    adapter = fake_zalo_adapter(server)
    receive(first, adapter)
    while (item := first.intake_queue.pop()) is not None:
        first._process_intake(item)
    kill(first)  # đã xếp hàng câu trả lời, chưa gửi

    second = CommandCenter(config, use_configured_client=False, clock=clock)
    try:
        (msg,) = messages(second, Channel.ZALO)
        assert second.audio.get(msg.attachments[0]) == AAC
        work(second, adapter)
        assert {to for to, _ in server.sent} == {"chat-1"}
    finally:
        kill(second)


def test_offline_stops_polling_and_resumes_from_the_cursor(settings, clock, commander):
    center = online(settings, clock, mode=OperatingMode.OFFLINE)

    def switch(to: OperatingMode) -> None:
        center.modes.change(
            ModeChangeRequest(from_mode=center.mode, to_mode=to, reason="diễn tập"), commander
        )

    server = FakeTelegramServer()
    server.push_text("chat-1", HELP)
    adapter = fake_telegram_adapter(server)
    slept: list[float] = []
    loop = poller(center, adapter, sleep=slept.append)
    assert loop.run(max_rounds=3) == 0
    assert (server.polls, slept) == (0, [5, 5, 5])
    switch(OperatingMode.ONLINE)
    assert loop.run(max_rounds=1) == 1
    work(center, adapter)
    sent = len(server.sent)
    assert sent >= 1

    # Mất mạng trở lại: câu trả lời nằm chờ, có mạng thì đi
    server.push_text("chat-2", HELP.replace("thon 3", "thon 4"))
    assert loop.run(max_rounds=1) == 1
    switch(OperatingMode.OFFLINE)
    work(center, adapter)
    assert len(server.sent) == sent
    switch(OperatingMode.ONLINE)
    work(center, adapter)
    assert any(to == "chat-2" for to, _ in server.sent)


def test_going_offline_stops_the_replies_of_the_running_pass(settings, clock, commander):
    """OFFLINE: tin ra của kênh qua Internet chờ gửi, kể cả các tin mà lượt gửi đang chạy đã lấy ra khỏi hàng."""
    center = online(settings, clock)
    server = FakeTelegramServer()
    for i in range(3):
        server.push_text(f"chat-{i}", HELP.replace("thon 3", f"thon {i + 3}"))
    adapter = fake_telegram_adapter(server)
    receive(center, adapter)
    while (item := center.intake_queue.pop()) is not None:
        center._process_intake(item)
    waiting = len(center.outbound.items())
    assert waiting >= 3
    send = adapter.send

    def switch(to: OperatingMode) -> None:
        center.modes.change(
            ModeChangeRequest(from_mode=center.mode, to_mode=to, reason="diễn tập"), commander
        )

    def lose_network_during_the_first_reply(item, recipient):
        if center.mode != OperatingMode.OFFLINE:
            switch(OperatingMode.OFFLINE)
        return send(item, recipient)

    adapter.send = lose_network_during_the_first_reply  # pyright: ignore[reportAttributeAccessIssue]
    runtime = ChannelRuntime(center, [adapter], MemoryCursorStore())
    runtime.send_due()
    assert len(server.sent) == 1
    left = [i for i in center.outbound.items() if i.status == "cho_gui"]
    assert len(left) == waiting - 1
    assert {i.attempts for i in left} == {0}  # chưa thử thì không tốn lượt nào

    adapter.send = send  # pyright: ignore[reportAttributeAccessIssue]
    switch(OperatingMode.ONLINE)
    runtime.send_due()
    assert len(server.sent) == waiting


def test_sticker_does_not_confirm_an_unstored_message(center, tmp_path):
    server = FakeTelegramServer()
    server.push_text("chat-1", "nuoc ngap o thon 1")
    server.push_sticker("chat-2")
    server.push_text("chat-3", "nuoc ngap o thon 3")
    loop = poller(center, fake_telegram_adapter(server), CrashingCursors(tmp_path / "cursor.json"))
    with pytest.raises(OSError):
        loop.poll_once()
    assert len(messages(center, Channel.TELEGRAM)) == 1
    assert (loop.poll_once(), loop.poll_once()) == (2, 0)
    assert len(messages(center, Channel.TELEGRAM)) == 2


@pytest.mark.parametrize("failures", [1, 3])
def test_gateway_error_backs_off_and_resumes(center, caplog, failures):
    class Flaky(ChannelGateway):
        left = failures

        def accept(self, update, *, simulated):
            if self.left:
                self.left -= 1
                raise ValueError(f"lỗi kho tổng hợp: {update.text}")  # thông điệp có nội dung tin
            return super().accept(update, simulated=simulated)

    server = FakeTelegramServer()
    server.push_text("chat-1", "nuoc ngap thon 3")
    server.push_text("chat-2", "nuoc ngap thon 4")
    slept: list[float] = []
    loop = ChannelPoller(
        fake_telegram_adapter(server), Flaky(center), MemoryCursorStore(), sleep=slept.append
    )
    assert loop.run(max_rounds=10, stop_when_idle=True) == 2
    assert len(messages(center, Channel.TELEGRAM)) == 2
    assert slept == [1, 2, 4][:failures]
    errors = actions(center, "MSG:CHANNEL_ERROR")
    assert [(e["error_type"], e["consecutive_failures"]) for e in errors] == (
        [("ValueError", 3)] if failures == 3 else []
    )
    assert "ValueError" in caplog.text
    assert "nuoc ngap" not in caplog.text


# --- AC-F05-14: SMS
def test_sms_in_and_out_while_offline(settings, clock):
    center = online(settings, clock, mode=OperatingMode.OFFLINE)  # SMS không cần Internet
    sms = FakeSmsGateway()
    sms_id = f"{PHONE}-20251119-1"
    sms.receive(PHONE, f"{HELP}, sdt {PHONE}", sms_id=sms_id)
    adapter = SmsAdapter(sms)
    assert receive(center, adapter) == 1
    work(center, adapter)

    (msg,) = messages(center, Channel.SMS)
    assert PHONE not in msg.model_dump_json()  # kể cả trong mã tin của cổng
    assert center.vault.reveal(msg.contact_ref or "") == PHONE
    to, body = sms.outbox[0]
    assert to == PHONE
    assert ticket_of(center, msg) in body
    for _, text in sms.outbox:
        assert text.isascii()
        assert len(text) <= 160
        assert "112" in text
    assert PHONE not in json.dumps([e.payload for e in center.ledger], ensure_ascii=False)


def test_blank_sms_does_not_block_the_next_one(center):
    sms = FakeSmsGateway()
    sms.receive(PHONE, "   ")
    sms.receive(PHONE, HELP)
    assert receive(center, SmsAdapter(sms)) == 1


# --- AC-F05-15: chưa nghe được, chưa đọc được
@pytest.mark.parametrize(
    ("kind", "template", "words"),
    [("voice", "XIN_NHAN_CHU", "chưa nghe được"), ("unsupported", "KHONG_DOC_DUOC", "không đọc được")],
)
@pytest.mark.parametrize("approved", [False, True])
def test_unreadable_message_gets_ticket_and_guidance(center, monkeypatch, kind, template, words, approved):
    from cuunan.comms.templates import CATALOGUE

    who = {"approved_by": "vai_a", "approved_on": datetime(2026, 12, 24).date()} if approved else {}
    blank = {"approved_by": None, "approved_on": None}
    monkeypatch.setitem(CATALOGUE, template, CATALOGUE[template].model_copy(update=blank | who))
    server = FakeZaloServer(token="1:t")
    if kind == "voice":
        server.push_voice("chat-1", AAC)
    else:
        server.push_unsupported("chat-1")
    adapter = fake_zalo_adapter(server)
    assert receive(center, adapter) == 1
    work(center, adapter)

    (msg,) = messages(center, Channel.ZALO)
    bodies = [body for _, body in server.sent]
    assert ticket_of(center, msg) in bodies[0]
    assert "112" in bodies[0]
    assert any(words in b for b in bodies) is approved
    assert any("chưa xác định được vị trí" in b for b in bodies) is not approved  # câu đã duyệt đi thay
    assert not center.pending_actions()  # câu chưa duyệt không thành việc của bàn trực


@pytest.mark.parametrize("kind", ["voice", "unsupported"])
def test_unread_guidance_goes_out_once_per_message(center, kind):
    server = FakeZaloServer(token="1:t")
    if kind == "voice":
        server.push_voice("chat-1", AAC)
    else:
        server.push_unsupported("chat-1")
    adapter = fake_zalo_adapter(server)
    receive(center, adapter)
    work(center, adapter)
    (msg,) = messages(center, Channel.ZALO)
    first = [body for _, body in server.sent]
    assert len(first) == 2  # câu xác nhận và câu xin nhắn chữ
    for is_new in (False, True):  # chạy lại một tin cần người xem; bước gửi chạy lại sau khi lỗi giữa chừng
        center.step_notify(center.store.msg_to_incident[msg.msg_id], is_new, msg.msg_id)
    work(center, adapter)
    assert [body for _, body in server.sent] == first


def test_unread_guidance_is_not_queued_when_it_cannot_be_delivered(center, commander):
    """Mất mạng thì Zalo không gửi được ngay; web và tổng đài không có đường nhắn lại: không xếp câu xin nhắn chữ, tin vẫn
    chờ người."""
    ref = center.audio.put(OGG, "audio/ogg", center.now() + timedelta(days=30))
    for channel, phone in ((Channel.WEB, "0900000124"), (Channel.HOTLINE, "0900000125")):
        center.accept("[Tin thoại]", channel, phone=phone, audio_refs=[ref])
    while center.run_once() is not None:
        pass
    server = FakeZaloServer(token="1:t")
    server.push_voice("chat-1", AAC)
    receive(center, fake_zalo_adapter(server))
    center.modes.change(
        ModeChangeRequest(
            from_mode=OperatingMode.ONLINE, to_mode=OperatingMode.OFFLINE, reason="diễn tập mất mạng"
        ),
        commander,
    )
    while center.run_once() is not None:
        pass
    assert len(center.store.incidents) == 3
    assert not {m.template_id for m in center.store.outbox} & {"XIN_NHAN_CHU", "KHONG_DOC_DUOC"}


# --- tệp hỏng, tệp lớn
def test_broken_and_oversized_files_do_not_lose_the_message(center):
    server = FakeTelegramServer()
    server.push_photo("chat-1", PNG, file_size=12 * 1024 * 1024)  # biết cỡ trước: không tải
    server.push_photo("chat-2", PNG + b"\x00" * (10 * 1024 * 1024), caption="nha ngap", file_size=100)
    loop = poller(center, fake_telegram_adapter(server))
    loop.poll_once()
    assert server.downloads == 1
    server.fail_downloads = True
    server.push_text("chat-3", "tin truoc")
    server.push_photo("chat-4", PNG)
    server.push_text("chat-5", "tin sau")
    assert loop.poll_once() == 3
    got = messages(center, Channel.TELEGRAM)
    assert [m.text for m in got] == [
        "[Ảnh quá lớn, không nhận được]",
        "nha ngap",
        "tin truoc",
        "[Ảnh không tải được]",
        "tin sau",
    ]
    assert not any(m.attachments for m in got)
    server.push_voice("chat-6", OGG)
    loop.poll_once()
    while center.run_once() is not None:
        pass
    (item,) = center.needs_review.rows("x")  # F20: tin thoại mất tệp thì phải có người gọi lại
    assert item["reason_vi"] == "Không nhận được tệp tin thoại; cần gọi lại người gửi"
    assert [e["files"] for e in actions(center, "MSG:ATTACHMENT_REJECTED")] == [
        ["[Ảnh quá lớn, không nhận được]"],
        ["[Ảnh quá lớn, không nhận được]"],
        ["[Ảnh không tải được]"],
        ["[Tin thoại không tải được]"],
    ]


@pytest.mark.parametrize(
    ("data", "kind", "mime"),
    [
        (PNG, "image", "image/png"),
        (b"\xff\xd8\xff\xe0", "image", "image/jpeg"),
        (b"RIFF\x00\x00\x00\x00WEBP", "image", "image/webp"),
        (OGG, "voice", "audio/ogg"),
        (AAC, "voice", "audio/aac"),
        (b"#!AMR\n", "voice", "audio/amr"),
        (b"ID3\x04", "voice", "audio/mpeg"),
        (b"MZ\x90\x00", "file", "application/octet-stream"),
        (b"", "file", "application/octet-stream"),
    ],
)
def test_file_type_comes_from_content(data, kind, mime):
    assert sniff(data) == (kind, mime)


# --- gửi trả lời
@pytest.mark.parametrize("setup", ["blocked", "quota"])
def test_failed_reply_keeps_the_message(center, clock, setup):
    server = FakeZaloServer(token="1:t")
    server.push_text("chat-1", HELP)
    adapter = fake_zalo_adapter(server)
    receive(center, adapter)
    if setup == "blocked":
        server.block_chat("chat-1")
    else:
        server.quota_exhausted = True
    work(center, adapter)
    assert server.sent == []
    assert len(messages(center, Channel.ZALO)) == 1
    server.quota_exhausted = False
    clock.advance(seconds=3600)
    work(center, adapter)
    if setup == "blocked":  # lỗi hẳn: ghi nhật ký, không gửi mãi
        assert server.sent == []
        assert actions(center, "OUTBOX:FAILED")
    else:  # hết hạn mức: thử lại, mỗi câu đi đúng một lần
        assert len(server.sent) == len(set(server.sent)) >= 1


def test_reply_and_data_request_from_a_chat_account(center, clock):
    """F16, F28: người nhắn qua tài khoản, không có số, vẫn trả lời được tin hỏi và gửi được phản ánh dữ liệu."""
    server = FakeTelegramServer()
    server.push_text(
        "chat-1",
        "Nhà bà ngoại em ở thôn Mỹ Xuân xã Hòa Thịnh huyện Tây Hòa Phú Yên, nước vào nhà, bà cần nước uống và thuốc",
    )  # P2: sự vụ P1 không bao giờ chuyển sang quá hạn
    adapter = fake_telegram_adapter(server)
    receive(center, adapter)
    work(center, adapter)
    (msg,) = messages(center, Channel.TELEGRAM)
    clock.advance(seconds=7 * 3600)
    center.tick()  # im lặng lâu: hệ thống hỏi còn nguy hiểm không
    work(center, adapter)
    assert any("còn nguy hiểm" in body for _, body in server.sent)
    server.push_text("chat-1", "AN TOAN")
    server.push_text("chat-2", "PHAN ANH xoa so dien thoai cua toi")
    receive(center, adapter)
    work(center, adapter)
    assert messages(center, Channel.TELEGRAM) == [msg]  # không thành tin cầu cứu mới
    (request,) = center.store.data_requests.values()
    assert any(to == "chat-2" and request.ticket_code in body for to, body in server.sent)
    (reply,) = center.reply_router.citizen_replies.values()
    assert (reply.kind, reply.contact_ref) == ("an_toan", msg.contact_ref)


# --- một tin lạ không được làm tắc cả kênh: cổng báo lỗi thì con trỏ đứng yên và mọi tin sau nó không bao giờ tới
@pytest.mark.parametrize(
    "odd",
    ["\u200b\u200b", "\ufe0f", "ket tren mai \ud83d", "\ud83d", "cuu voi, nuoc len mai " * 600],
    ids=["chi-ky-tu-vo-hinh", "nua-emoji", "chu-va-nua-emoji", "chi-nua-emoji", "tin-qua-dai"],
)
def test_one_odd_message_does_not_block_the_channel(center, odd):
    sms, telegram = FakeSmsGateway(), FakeTelegramServer()
    sms.receive("0900000124", odd)
    sms.receive(PHONE, HELP)
    telegram.push_text("chat-1", odd)
    telegram.push_text("chat-2", HELP)
    for adapter in (SmsAdapter(sms), fake_telegram_adapter(telegram)):
        receive(center, adapter)
        assert [m.text for m in messages(center, adapter.channel) if m.text == HELP] == [HELP]
        work(center, adapter)


@pytest.mark.parametrize(
    "photo", [PNG[:40], PNG[:20], b"\xff\xd8\xff\xe0" + b"\x00" * 30], ids=["cut", "header", "jpeg"]
)
def test_a_broken_photo_does_not_block_the_channel(center, photo):
    server = FakeTelegramServer()
    server.push_photo("chat-1", photo)
    for _ in range(12):  # nhiều ảnh trong một tin không xảy ra ở Telegram; nhiều tin ảnh liền nhau thì có
        server.push_photo("chat-1", photo)
    server.push_text("chat-2", HELP)
    adapter = fake_telegram_adapter(server)
    receive(center, adapter)
    assert [m.text for m in messages(center, Channel.TELEGRAM) if m.text == HELP] == [HELP]


def test_an_unreadable_sender_does_not_block_the_channel(center):
    sms = FakeSmsGateway()
    sms.receive("0900000124\ud83d", HELP + " 1")
    sms.receive(PHONE, HELP)
    receive(center, SmsAdapter(sms))
    assert [m.text for m in messages(center, Channel.SMS)] == [HELP + " 1", HELP]


def test_a_blank_message_does_not_block_zalo(center):
    server = FakeZaloServer()
    server.push_text("chat-1", "\n \u00a0")
    server.push_text("chat-2", HELP)
    poller(center, fake_zalo_adapter(server)).run(max_rounds=4)  # Zalo giao mỗi lượt một tin
    assert [m.text for m in messages(center, Channel.ZALO)] == [HELP]
