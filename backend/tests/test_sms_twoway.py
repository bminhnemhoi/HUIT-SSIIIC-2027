"""F30 US4: SMS hai chiều trên cổng giả lập, chế độ OFFLINE. Mọi số điện thoại, tin nhắn là tổng hợp; không mở mạng."""

from __future__ import annotations

import json
import threading
import time
from collections.abc import Iterator
from datetime import timedelta

import pytest

from cuunan.comms.templates import CATALOGUE, render, sms_text
from cuunan.config import OperatingMode
from cuunan.domain.enums import Channel
from cuunan.domain.models import RawMessage
from cuunan.intake.channels import sms_sim
from cuunan.intake.channels.base import ChannelGateway
from cuunan.intake.channels.fake_sms import SMS_FOLDER, FakeSmsGateway, drop_sms, split_sms, spool_paths
from cuunan.intake.channels.poller import ChannelPoller, MemoryCursorStore
from cuunan.intake.channels.runtime import ChannelRuntime, build_channels
from cuunan.intake.channels.sms import SmsAdapter, SmsPart
from cuunan.service import CommandCenter

PHONE = "0900000123"
HELP = "CUU nha toi o thon 3 xa Hoa Thinh, nuoc ngap toi mai, 3 nguoi"
RELATIVE = (
    "Nha ba ngoai em o thon My Xuan xa Hoa Thinh, nuoc vao nha, ba can nuoc uong va thuoc"  # P2, báo hộ
)
ACK = "Da ghi nhan"


class Line:
    """Một cổng SMS giả lập nối vào bàn trực, chạy từng giây theo đồng hồ giả như luồng của máy chủ."""

    def __init__(self, center: CommandCenter, clock, delay_s: float = 0) -> None:
        assert center.mode == OperatingMode.OFFLINE
        self.center, self.clock = center, clock
        self.gateway = FakeSmsGateway(clock=clock, delay=timedelta(seconds=delay_s))
        adapter = SmsAdapter(self.gateway)
        self.poller = ChannelPoller(
            adapter, ChannelGateway(center), MemoryCursorStore(), sleep=lambda _: None
        )
        self.runtime = ChannelRuntime(center, [adapter], MemoryCursorStore())

    def step(self) -> None:
        self.poller.poll_once()
        while self.center.run_once() is not None:
            pass
        self.runtime.send_due()

    def run(self, seconds: int) -> None:
        for _ in range(seconds):
            self.step()
            self.clock.advance(seconds=1)

    def said(self, start: str, phone: str = PHONE) -> list[str]:
        """Các tin đã tới máy của người dân có đoạn chữ này."""
        return [text for text in self.gateway.phone_inbox(phone) if start in text]

    def messages(self) -> list[RawMessage]:
        return [m for m in self.center.store.messages.values() if m.channel == Channel.SMS]


@pytest.fixture
def line(center, clock) -> Line:
    return Line(center, clock)


# --- T042, AC-F30-04
def test_cuu_creates_sms_message_and_ticket(center, clock):
    line = Line(center, clock, delay_s=10)  # độ trễ mỗi chiều của mạng di động là giả định của kiểm thử
    sent_at = clock()
    line.gateway.receive(PHONE, HELP)
    while not line.said(ACK):
        assert clock() - sent_at <= timedelta(seconds=60)
        line.run(1)

    (msg,) = line.messages()
    (incident,) = center.store.incidents.values()
    assert msg.simulated
    ticket = center._receipt_for(msg.msg_id).ticket_code
    (ack,) = line.said(ACK)
    assert ticket in ack
    line.run(60)
    assert len(line.said(ACK)) == 1  # một tin mã phiếu, không lặp lại
    assert list(center.store.incidents) == [incident.incident_id]
    rows = [r for r in center.outbound.items() if r.message.channel == Channel.SMS]
    assert rows
    assert all(r.status == "da_gui" and r.simulated for r in rows)
    for text in (json.dumps([e.payload for e in center.ledger], ensure_ascii=False), msg.model_dump_json()):
        assert PHONE not in text


# --- T043, AC-F30-19: không tin nào bị bỏ vì sai cú pháp, kể cả "TT" của số chưa đăng ký cho đội nào
def test_free_text_sms_still_intaken(line):
    texts = {"0900000124": "cuu voi nuoc ngap nha toi", "0900000125": "TT nha toi ngap"}
    for phone, text in texts.items():
        line.gateway.receive(phone, text)
    line.run(5)
    assert [m.text for m in line.messages()] == list(texts.values())
    for msg, phone in zip(line.messages(), texts, strict=True):
        (ack,) = line.said(ACK, phone)
        assert line.center._receipt_for(msg.msg_id).ticket_code in ack


def _asked_again(line: Line) -> str:
    """Sự vụ im lặng hơn 6 giờ: hệ thống hỏi "còn nguy hiểm không". Trả mã sự vụ."""
    line.gateway.receive(PHONE, RELATIVE)
    line.run(3)
    line.clock.advance(hours=7)
    line.center.tick()
    line.run(3)
    assert line.said("tra loi CON")
    (incident_id,) = line.center.store.incidents
    return incident_id


def test_short_reply_routed_not_new_ticket(line):
    incident_id = _asked_again(line)
    line.gateway.receive(PHONE, "AN TOAN")
    line.run(3)
    assert len(line.messages()) == 1
    assert list(line.center.store.incidents) == [incident_id]
    (reply,) = line.center.reply_router.citizen_replies.values()
    assert (reply.incident_id, reply.kind) == (incident_id, "an_toan")
    assert len(line.said(ACK)) == 1  # không có mã phiếu mới


# --- T044, AC-F30-20
def test_sms_redelivery_one_message(line):
    incident_id = _asked_again(line)
    for _ in range(3):
        line.gateway.receive(PHONE, "AN TOAN", sms_id="nha-mang-1")
    for _ in range(3):
        line.gateway.receive("0900000124", HELP, sms_id="nha-mang-2")
    line.run(10)
    assert len(line.center.reply_router.citizen_replies) == 1
    assert len([m for m in line.messages() if m.text == HELP]) == 1
    assert len(line.said(ACK, "0900000124")) == 1
    assert incident_id in line.center.store.incidents
    assert line.poller.poll_once() == 0  # con trỏ đi hết hộp tin, không đọc lại mãi


def test_a_failure_between_two_copies_loses_nothing(line, monkeypatch):
    """Cổng giao A, B, A; bàn trực lỗi đúng lúc nhận B. Đọc tiếp theo mã tin thì nhảy qua B vì A có hai chỗ."""
    line.gateway.receive(PHONE, HELP, sms_id="a")
    line.gateway.receive("0900000124", "cuu voi, nuoc ngap", sms_id="b")
    line.gateway.receive(PHONE, HELP, sms_id="a")
    accept, broken = line.center.accept, [True]

    def fails_once(text: str, *args, **kw):
        if "cuu voi" in text and broken:
            broken.clear()
            raise RuntimeError("kho đang bận")
        return accept(text, *args, **kw)

    monkeypatch.setattr(line.center, "accept", fails_once)
    with pytest.raises(RuntimeError):
        line.step()
    line.run(3)
    assert sorted(m.text for m in line.messages()) == sorted([HELP, "cuu voi, nuoc ngap"])


# --- T045, AC-F30-21
def test_sms_reply_unaccented_160(line):
    """Mọi mẫu của bộ mẫu, với khe dài nhất. Ký tự của bảng mở rộng GSM ("[", "{", "~"…) tính thành hai nên không dùng."""
    slots = {"eta": "999", "codes": ", ".join(["W" * 6] * 5)}
    for template_id, template in CATALOGUE.items():
        filled = {name: slots[name] for name in template.slots if name != "ticket"}
        message = render(template_id, ticket="W" * 6, channel=Channel.SMS, contact_ref=None, **filled)
        text = sms_text(message)
        assert text.isascii(), template_id
        assert len(text) <= 160, template_id
        assert "W" * 6 in text, template_id
        assert "112" in text, template_id
        assert not set(text) & set("[]{}~^|\\`\n"), template_id


@pytest.mark.parametrize(
    "bad", ["Đội đang tới. 112", "a" * 161, None], ids=["co-dau", "qua-dai", "khong-co-ban-sms"]
)
def test_a_bad_sms_never_reaches_the_provider(line, bad):
    line.gateway.receive(PHONE, HELP)
    line.run(1)
    (row,) = [r for r in line.center.outbound.items() if r.message.template_id == "TIEP_NHAN"]
    calls: list[str] = []

    class Provider:
        simulated = False

        def fetch(self, after):
            return []

        def send_text(self, to: str, text: str) -> None:
            calls.append(text)

    adapter = SmsAdapter(Provider())
    assert adapter.send(row.model_copy(update={"sms": bad}), PHONE) == "loi_han"
    assert calls == []
    assert adapter.send(row, PHONE) == "da_gui"


# --- T046: tin dài bị nhà mạng cắt
def test_concatenated_sms_reassembled(line):
    whole = [
        HELP + ". Ba toi 80 tuoi khong di duoc, ",
        "nha co mot tre nho, pin con 10%, ",
        "goi giup toi voi",
    ]
    for number in (3, 1, 2):  # tới lộn thứ tự
        line.gateway.receive(PHONE, whole[number - 1], part=SmsPart("7", number, 3))
        line.run(1)
        assert len(line.messages()) == (number == 2)
    (msg,) = line.messages()
    assert msg.text == "".join(whole)
    assert len(line.said(ACK)) == 1


def test_missing_part_does_not_hold_the_message(line):
    line.gateway.receive(PHONE, HELP + ", ", part=SmsPart("7", 1, 3))
    line.gateway.receive(PHONE, "goi giup toi voi", part=SmsPart("7", 3, 3))
    line.gateway.receive("0900000124", "cuu voi nuoc ngap nha toi")
    line.run(1)
    assert [m.text for m in line.messages()] == ["cuu voi nuoc ngap nha toi"]  # người khác không phải chờ
    line.run(118)
    assert len(line.messages()) == 1
    line.run(3)
    joined = line.messages()[1].text
    assert joined == f"{HELP}, [...] goi giup toi voi"  # chỗ thiếu hiện rõ, không dính hai đoạn vào nhau
    line.gateway.receive(PHONE, "pin con 10%, ", part=SmsPart("7", 2, 3))  # phần tới muộn không mất
    line.run(125)
    assert "pin con 10%" in line.messages()[2].text


def test_redelivered_parts_do_not_make_a_second_message(line):
    for _ in range(3):
        for number, text in enumerate([HELP + ", ", "goi giup toi"], start=1):
            line.gateway.receive(PHONE, text, sms_id=f"p{number}", part=SmsPart("7", number, 2))
    line.run(2)
    line.gateway.receive(
        PHONE, "goi giup toi", sms_id="p2", part=SmsPart("7", 2, 2)
    )  # giao lại đúng một phần
    line.run(130)
    assert len(line.messages()) == 1


# --- cổng giả lập chỉ nhận dữ liệu tổng hợp
@pytest.mark.parametrize("number", ["0912345678", "0900001234", "+84 912 345 678", ""])
def test_the_simulator_refuses_a_number_that_is_not_synthetic(line, number):
    with pytest.raises(ValueError, match="tổng hợp") as info:
        line.gateway.receive(number, HELP)
    assert number == "" or number not in str(info.value)
    with pytest.raises(ValueError, match="tổng hợp"):
        line.gateway.send_text(number, "tin thu 112")
    assert line.gateway.outbox == []


def test_the_simulator_refuses_a_real_looking_number_in_the_text(line):
    with pytest.raises(ValueError, match="tổng hợp"):
        line.gateway.receive(PHONE, "goi con toi 0912 345 678")
    line.gateway.receive(PHONE, "goi con toi 0900 000 124")


def test_an_answer_to_a_number_outside_the_simulator_is_reported_as_not_sent(center, clock):
    """Hàng gửi có thể có số mà cổng giả lập không nhận: bàn trực phải thấy "chưa gửi được", không phải "đã gửi"."""
    line = Line(center, clock)
    center.accept(HELP, Channel.SMS, phone="0900001234")  # số tổng hợp ngoài dải của cổng giả lập
    line.run(2)
    assert line.gateway.outbox == []
    assert {r.status for r in center.outbound.items()} == {"chua_gui_duoc"}


# --- hộp SMS trống trả lời ngay, không long polling như bot: vòng lặp phải nghỉ, không quay hết một nhân CPU
def test_an_empty_inbox_does_not_spin_the_poller(center):
    slept: list[float] = []
    loop = ChannelPoller(
        SmsAdapter(FakeSmsGateway()), ChannelGateway(center), MemoryCursorStore(), sleep=slept.append
    )
    assert loop.run(max_rounds=5) == 0
    assert len(slept) == 5
    assert all(s == pytest.approx(1.0, abs=0.2) for s in slept)


def test_a_channel_that_already_waited_is_polled_again_at_once(center, monkeypatch):
    """Bot chờ sẵn ở phía nhà cung cấp (long polling): nghỉ thêm sau mỗi lượt trống chỉ làm tin tới chậm hơn."""
    from cuunan.intake.channels import poller

    now = [0.0]
    monkeypatch.setattr(poller.time, "monotonic", lambda: now[0])

    class LongPolling:
        channel = Channel.TELEGRAM
        needs_internet = False
        simulated = True

        def poll(self, after: str | None, timeout_s: int) -> list[object]:
            now[0] += timeout_s
            return []

    slept: list[float] = []
    ChannelPoller(LongPolling(), ChannelGateway(center), MemoryCursorStore(), sleep=slept.append).run(
        max_rounds=3
    )
    assert slept == []


# --- T050: máy chủ đang chạy và lệnh sms_sim
@pytest.fixture
def server(settings, monkeypatch) -> Iterator[CommandCenter]:
    """Luồng kênh và luồng xử lý tin như lúc máy chủ chạy, đồng hồ thật."""
    config = settings.model_copy(update={"sms_channel": "auto"})
    monkeypatch.setattr(sms_sim, "get_settings", lambda: config)
    center = CommandCenter(config, use_configured_client=False)
    runtime = build_channels(center)
    assert runtime is not None
    stop = threading.Event()

    def work() -> None:
        while not stop.wait(0.05):
            center.run_once()

    worker = threading.Thread(target=work, daemon=True)
    worker.start()
    runtime.start()
    yield center
    stop.set()
    worker.join(5)
    runtime.stop()


def test_the_command_talks_to_a_running_server(server, capsys):
    assert sms_sim.main([HELP, "--from", PHONE, "--parts", "2", "--times", "3", "--wait", "30"]) == 0
    out = capsys.readouterr().out.splitlines()
    assert all(line.startswith("[mô phỏng]") for line in out)
    assert sum(ACK in line for line in out) == 1
    assert [m.text for m in server.store.messages.values()] == [HELP]
    assert all(r.simulated for r in server.outbound.items())


def test_the_server_skips_a_file_that_is_not_synthetic(server, caplog):
    folder = server.settings.state_dir / SMS_FOLDER
    incoming, _ = spool_paths(folder)
    incoming.mkdir(parents=True, exist_ok=True)
    (incoming / "0-that.json").write_text(
        json.dumps({"sms_id": "1", "from": "0912345678", "text": HELP}), encoding="utf-8"
    )
    (incoming / "1-hong.json").write_text("{", encoding="utf-8")
    drop_sms(folder, PHONE, HELP, sms_id="2")
    until = time.monotonic() + 20
    while not server.store.messages and time.monotonic() < until:
        time.sleep(0.05)
    assert [m.text for m in server.store.messages.values()] == [HELP]
    assert list(incoming.iterdir()) == []
    assert "0912345678" not in caplog.text


def test_the_command_refuses_real_data_and_a_switched_off_gateway(settings, monkeypatch, capsys):
    for update in ({"data_synthetic": False}, {"sms_channel": "none"}):
        config = settings.model_copy(update={"sms_channel": "auto", **update})
        monkeypatch.setattr(sms_sim, "get_settings", lambda config=config: config)
        assert sms_sim.main([HELP]) == 2
    monkeypatch.setattr(sms_sim, "get_settings", lambda: settings.model_copy(update={"sms_channel": "auto"}))
    assert sms_sim.main([HELP, "--from", "0912345678"]) == 2
    assert "0912345678" not in capsys.readouterr().err
    assert not (settings.state_dir / SMS_FOLDER).exists()


def test_a_message_nobody_read_is_taken_back(settings, monkeypatch, capsys):
    monkeypatch.setattr(sms_sim, "get_settings", lambda: settings.model_copy(update={"sms_channel": "auto"}))
    assert sms_sim.main([HELP, "--wait", "0.3"]) == 1
    assert "máy chủ đã chạy chưa" in capsys.readouterr().err
    incoming, _ = spool_paths(settings.state_dir / SMS_FOLDER)
    assert list(incoming.iterdir()) == []


def test_the_demo_script_shows_both_directions(settings, monkeypatch, capsys):
    from cuunan.config import REPO_ROOT

    monkeypatch.setattr(
        sms_sim, "get_settings", lambda: settings.model_copy(update={"data_dir": REPO_ROOT / "data"})
    )
    assert sms_sim.main(["--demo"]) == 0
    out = capsys.readouterr().out
    assert all(line.startswith("[mô phỏng]") for line in out.splitlines())
    assert "2 sự vụ, 2 tin gốc, 1 câu trả lời ngắn, 4/4 SMS đã gửi" in out
    assert not (settings.state_dir / SMS_FOLDER).exists()  # bàn trực riêng, không đụng phiên đang chạy


def test_a_long_text_is_cut_and_joined_back():
    pieces = split_sms(HELP, 3, "7")
    assert "".join(text for text, _ in pieces) == HELP
    assert [part.number for _, part in pieces if part is not None] == [1, 2, 3]
    with pytest.raises(ValueError, match="quá ngắn"):
        split_sms("ab", 3, "7")
