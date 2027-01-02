"""F30 US6 (T058–T060, T062, T063): hàng gửi P1 trước, không bỏ tin khi kênh giới hạn tốc độ, tin lỗi thời không đi.

Bộ nối là bản giả lập, không mạng, không số thật; đồng hồ giả. Hàng gửi dùng chung ``OutboundWorker`` của F16.
"""

from __future__ import annotations

import random
import subprocess
import sys
from collections import Counter
from collections.abc import Callable
from dataclasses import replace
from datetime import timedelta

import httpx
import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr

from cuunan.api import main
from cuunan.comms.outbound import (
    MAX_ATTEMPTS,
    MemoryOutbox,
    OutboundItem,
    OutboundWorker,
    SendOutcome,
    SendRules,
    statuses,
)
from cuunan.comms.send_rate import MAX_PAUSE_S, RateLimitedError, SendGate
from cuunan.comms.templates import render, sms_text
from cuunan.config import OperatingMode
from cuunan.domain.enums import Channel, Priority
from cuunan.intake.channels.fake_sms import FakeSmsGateway
from cuunan.intake.channels.fake_zalo import FakeZaloServer, fake_zalo_adapter
from cuunan.intake.channels.poller import MemoryCursorStore
from cuunan.intake.channels.runtime import ChannelRuntime
from cuunan.intake.channels.sms import SmsAdapter
from cuunan.intake.channels.telegram import TelegramAdapter, TelegramHttpClient
from cuunan.service import CommandCenter
from tests.conftest import T0, Clock
from tests.test_center_flow import MSG_A, MSG_OTHER_P1


class Gateway:
    """Bộ nối trả lời theo kịch bản: hết kịch bản thì nhận tin."""

    def __init__(self, channel: Channel, *script: SendOutcome, simulated: bool = True) -> None:
        self.channel = channel
        self.simulated = simulated
        self._script = list(script)
        self.calls = 0
        self.sent: list[str] = []  # khóa của tin đã nhận

    def send(self, item: OutboundItem) -> SendOutcome:
        self.calls += 1
        outcome = self._script.pop(0) if self._script else "da_gui"
        if outcome == "da_gui":
            self.sent.append(item.idempotency_key)
        return outcome


def row(
    key: str,
    *,
    channel: Channel = Channel.ZALO,
    contact: str = "ref-1",
    incident: str = "inc-1",
    template: str = "DOI_DANG_DEN",
) -> OutboundItem:
    msg = render(template, ticket="ABC234", channel=channel, contact_ref=contact)
    return OutboundItem(
        item_id=f"out-{key}",
        idempotency_key=key,
        message=msg,
        status="cho_gui",
        next_attempt_at=T0,
        incident_id=incident,
        sms=sms_text(msg),
    )


# --- An toàn: cổng SMS giả lập không được nhận thay tin của kênh thật ------------------------------------------------


def test_failed_real_message_is_never_marked_sent_by_the_simulator():
    """Zalo thật từ chối hẳn, máy đang chạy cổng SMS giả lập: tin ở "chưa gửi được" để bàn trực gọi điện. Đưa cho bản
    giả lập rồi ghi "đã gửi" là báo sai: người dân không nhận được gì."""
    outbox, failed = MemoryOutbox(), []
    outbox.add(row("k-1"))
    zalo = Gateway(Channel.ZALO, "loi_han", simulated=False)
    sms = Gateway(Channel.SMS, simulated=True)
    worker = OutboundWorker(
        outbox,
        {Channel.ZALO: zalo, Channel.SMS: sms},
        clock=Clock(),
        can_sms=lambda _: True,
        on_failed=failed.append,
    )
    worker.run_once()
    worker.run_once()
    [left] = outbox.items()
    assert (left.status, left.message.channel, left.fallback_used) == ("chua_gui_duoc", Channel.ZALO, False)
    assert sms.calls == 0
    assert [f.item_id for f in failed] == ["out-k-1"]


def test_fallback_still_works_between_gateways_of_the_same_kind():
    """Rơi về SMS như cũ khi cổng SMS là thật, hoặc khi cả hai kênh đều giả lập (diễn tập)."""
    for zalo_simulated, sms_simulated in ((False, False), (True, True), (True, False)):
        outbox = MemoryOutbox()
        outbox.add(row("k-1"))
        sms = Gateway(Channel.SMS, simulated=sms_simulated)
        worker = OutboundWorker(
            outbox,
            {Channel.ZALO: Gateway(Channel.ZALO, "loi_han", simulated=zalo_simulated), Channel.SMS: sms},
            clock=Clock(),
            can_sms=lambda _: True,
            on_failed=lambda _: None,
        )
        worker.run_once()
        worker.run_once()
        [left] = outbox.items()
        assert (left.status, left.fallback_used) == ("da_gui", True)
        assert sms.sent == ["k-1"]


# --- Hạn mức và thứ tự ----------------------------------------------------------------------------------------------


class LimitedProvider:
    """Nhà cung cấp có hạn mức thật, và những lúc từ chối theo lịch (giây tính từ đầu). Ghi giờ mọi lời gọi."""

    channel = Channel.ZALO
    simulated = True

    def __init__(
        self, clock: Clock, *, per_min: int = 100, refuses: tuple[tuple[int, int], ...] = ()
    ) -> None:
        self._clock, self._per_min, self._refuses = clock, per_min, refuses
        self.calls: list[float] = []
        self.refused = 0
        self.sent: list[str] = []

    def send(self, item: OutboundItem) -> SendOutcome:
        now = (self._clock() - T0).total_seconds()
        self.calls.append(now)
        in_last_minute = sum(1 for t in self.calls if now - t < 60)
        if in_last_minute > self._per_min or any(a <= now < b for a, b in self._refuses):
            self.refused += 1
            raise RateLimitedError
        self.sent.append(item.idempotency_key)
        return "da_gui"


def seconds(clock: Clock) -> Callable[[], float]:
    """Đồng hồ chạy đều của ``SendGate``, đi cùng đồng hồ giả."""
    return lambda: (clock() - T0).total_seconds()


def worker_for(outbox: MemoryOutbox, clock: Clock, *adapters, can_sms: bool = False, failed=None):
    return OutboundWorker(
        outbox,
        {a.channel: a for a in adapters},
        clock=clock,
        can_sms=lambda _: can_sms,
        on_failed=(failed if failed is not None else []).append,
    )


def always(_channel: Channel) -> bool:
    return True


def busiest_minute(calls: list[float]) -> int:
    """Số lời gọi nhiều nhất trong một khoảng 60 giây bất kỳ (khoảng dày nhất luôn bắt đầu ở một lời gọi)."""
    return max(sum(1 for t in calls if start <= t < start + 60) for start in set(calls))


@pytest.mark.parametrize("seed", [1, 2, 3])
def test_rate_limited_burst_no_drop_p1_first(seed):
    """AC-F30-06, SC-001: 2.000 tin vào hàng cùng lúc, nhà cung cấp có ba lần bảo chậm lại. Không tin nào bị bỏ hay gửi
    hai lần, không tin nào tốn lượt thử vì hạn mức, và mọi tin P1 đi xong trước tin của mức thấp hơn."""
    clock, outbox, failed = Clock(), MemoryOutbox(), []
    ranks = {f"inc-{i}": rank for i, rank in enumerate([0] * 40 + [1] * 40 + [2] * 120 + [3] * 200)}
    order = [(f"k-{i}", f"inc-{i % 400}") for i in range(2000)]
    random.Random(seed).shuffle(order)
    for key, incident in order:
        outbox.add(row(key, contact=f"ref-{key}", incident=incident))
    zalo = LimitedProvider(clock, refuses=((0, 12), (70, 95), (600, 640)))
    rules = SendRules(gate=SendGate({Channel.ZALO: 100}, clock=seconds(clock)), ranks=lambda: ranks)
    worker = worker_for(outbox, clock, zalo, failed=failed)
    rounds = 0
    while any(i.status == "cho_gui" for i in outbox.items()):
        worker.drain(always, rules)
        clock.advance(seconds=5)
        rounds += 1
        assert rounds < 600, "hàng gửi không cạn"

    assert Counter(i.status for i in outbox.items()) == {"da_gui": 2000}
    assert not failed
    assert Counter(zalo.sent).most_common(1)[0][1] == 1
    assert {i.attempts for i in outbox.items()} == {1}
    assert zalo.refused >= 3
    assert busiest_minute(zalo.calls) <= 100
    # Cả bốn hạng đi theo thứ tự; trong một hạng, tin vào hàng trước đi trước
    of = dict(order)
    assert [ranks[of[k]] for k in zalo.sent] == sorted(ranks[of[k]] for k in zalo.sent)
    p1 = [k for k in zalo.sent if ranks[of[k]] == 0]
    assert p1 == [k for k, incident in order if ranks[incident] == 0]
    print(
        f"SC-001 seed={seed}: 2000 tin, 0 bị bỏ, {zalo.refused} lần bị từ chối, "
        f"phút đông nhất {busiest_minute(zalo.calls)} lời gọi, xong sau {seconds(clock)() / 60:.1f} phút"
    )


def test_p1_that_arrives_or_rises_during_a_pass_goes_next():
    """Mức ưu tiên đọc lại trước mỗi tin: tin P1 vào hàng giữa đợt, và sự vụ vừa được nâng lên P1, không chờ hết đợt."""
    clock, outbox = Clock(), MemoryOutbox()
    ranks = {"inc-0": 2, "inc-1": 2, "inc-2": 2, "inc-3": 2}
    for i in range(4):
        outbox.add(row(f"k-{i}", contact=f"ref-{i}", incident=f"inc-{i}"))

    class Busy(Gateway):
        def send(self, item: OutboundItem) -> SendOutcome:
            if self.calls == 0:
                outbox.add(row("k-moi", contact="ref-moi", incident="inc-moi"))
                ranks.update({"inc-moi": 0, "inc-3": 0})
            return super().send(item)

    zalo = Busy(Channel.ZALO)
    assert worker_for(outbox, clock, zalo).drain(always, SendRules(ranks=lambda: ranks)) == 5
    assert zalo.sent == ["k-0", "k-3", "k-moi", "k-1", "k-2"]


def test_refused_message_waits_as_long_as_it_takes_without_using_up_tries():
    """Kênh từ chối vì hạn mức suốt 3 giờ (Zalo Bot hết hạn mức tháng cũng trả mã này): tin không thành "chưa gửi được",
    bàn trực được báo đúng một lần là kênh chậm và một lần là hết chậm, kênh không bị gọi dồn."""
    clock, outbox, failed = Clock(), MemoryOutbox(), []
    slow: list[tuple[Channel, bool]] = []
    for i in range(20):
        outbox.add(row(f"k-{i}", contact=f"ref-{i}", incident=f"inc-{i}"))
    zalo = LimitedProvider(clock, refuses=((0, 3 * 3600),))
    rules = SendRules(gate=SendGate(clock=seconds(clock)), on_slow=lambda c, on: slow.append((c, on)))
    worker = worker_for(outbox, clock, zalo, failed=failed)
    for _ in range(3 * 3600 // 5):
        worker.drain(always, rules)
        clock.advance(seconds=5)
    assert {(i.status, i.attempts) for i in outbox.items()} == {("cho_gui", 0)}
    assert slow == [(Channel.ZALO, True)]
    assert busiest_minute(zalo.calls[4:]) <= 2
    for _ in range(100):
        worker.drain(always, rules)
        clock.advance(seconds=5)
    assert {(i.status, i.attempts, i.refused) for i in outbox.items()} == {("da_gui", 1, 0)}
    assert slow == [(Channel.ZALO, True), (Channel.ZALO, False)]
    assert not failed


def test_one_refused_person_does_not_hold_up_everyone_else():
    """Kênh chỉ giới hạn một cuộc trò chuyện: sau bốn lần từ chối, tin P1 đó lùi lại và tin của người khác vẫn đi."""
    clock, outbox = Clock(), MemoryOutbox()
    outbox.add(row("k-nghen", contact="ref-nghen", incident="inc-p1"))
    for i in range(5):
        outbox.add(row(f"k-{i}", contact=f"ref-{i}", incident=f"inc-{i}"))

    class OnePersonLimited(Gateway):
        def send(self, item: OutboundItem) -> SendOutcome:
            if item.idempotency_key == "k-nghen" and clock() < T0 + timedelta(minutes=20):
                self.calls += 1
                raise RateLimitedError(20)
            return super().send(item)

    zalo = OnePersonLimited(Channel.ZALO)
    rules = SendRules(gate=SendGate(clock=seconds(clock)), ranks=lambda: {"inc-p1": 0})
    worker = worker_for(outbox, clock, zalo)
    while len(zalo.sent) < 5:
        worker.drain(always, rules)
        clock.advance(seconds=1)
        assert clock() < T0 + timedelta(minutes=3)
    assert "k-nghen" not in zalo.sent
    while len(zalo.sent) < 6:
        worker.drain(always, rules)
        clock.advance(seconds=1)
        assert clock() < T0 + timedelta(minutes=23)
    assert zalo.sent[-1] == "k-nghen"


@pytest.mark.parametrize(("sms_simulated", "status"), [(False, "da_gui"), (True, "cho_gui")])
def test_refused_again_and_again_takes_the_sms_road_only_when_it_is_real(sms_simulated, status):
    clock, outbox = Clock(), MemoryOutbox()
    outbox.add(row("k-1"))
    zalo = LimitedProvider(clock, refuses=((0, 10**6),))
    zalo.simulated = False
    sms = Gateway(Channel.SMS, simulated=sms_simulated)
    worker = worker_for(outbox, clock, zalo, sms, can_sms=True)
    rules = SendRules(gate=SendGate(clock=seconds(clock)))
    for _ in range(60):
        worker.drain(always, rules)
        clock.advance(seconds=5)
    [left] = outbox.items()
    assert (left.status, sms.sent) == (status, [] if sms_simulated else ["k-1"])


def test_quota_respected_and_eta():
    """AC-F30-25: hạn mức 100 lời gọi mỗi phút giữ trong mọi khoảng 60 giây, kể cả lúc giáp hai phút; thời gian chờ ước
    tính là số tin đứng trước chia hạn mức."""
    clock, outbox = Clock(), MemoryOutbox()
    zalo = LimitedProvider(clock)
    gate = SendGate({Channel.ZALO: 100}, clock=seconds(clock))
    worker, rules = worker_for(outbox, clock, zalo), SendRules(gate=gate)
    for i in range(60):
        outbox.add(row(f"som-{i}", contact=f"som-{i}", incident=f"som-{i}"))
    clock.advance(seconds=50)
    worker.drain(always, rules)
    for i in range(300):
        outbox.add(row(f"k-{i}", contact=f"ref-{i}", incident=f"inc-{i}"))
    done_at: list[float] = []
    while any(i.status == "cho_gui" for i in outbox.items()):
        done_at.extend([seconds(clock)()] * worker.drain(always, rules))
        clock.advance(seconds=1)
    assert zalo.refused == 0
    assert busiest_minute(zalo.calls) == 100
    assert gate.wait_minutes(Channel.ZALO, 250) == 2.5
    assert gate.wait_minutes(Channel.TELEGRAM, 250) is None  # kênh không có hạn mức: không ước được
    assert done_at[-1] <= 50 + 60 * 3
    with pytest.raises(ValueError, match="hạn mức"):
        SendGate({Channel.ZALO: 0})


def test_channel_is_not_called_before_the_time_it_asked_for():
    clock = Clock()
    gate = SendGate(clock=seconds(clock))
    gate.refused(Channel.TELEGRAM, 37)
    clock.advance(seconds=36)
    assert not gate.take(Channel.TELEGRAM)
    assert gate.take(Channel.ZALO)  # kênh khác không bị dừng lây
    clock.advance(seconds=1)
    assert gate.take(Channel.TELEGRAM)
    gate.refused(Channel.TELEGRAM, 86_400)
    assert gate.paused_for(Channel.TELEGRAM) == MAX_PAUSE_S


# --- Đồng hồ máy bị chỉnh lùi ---------------------------------------------------------------------------------------


@pytest.mark.parametrize("attempts", range(MAX_ATTEMPTS))
def test_retry_is_not_lost_when_the_clock_steps_back(attempts):
    """Đồng hồ lùi 3 giờ sau khi hẹn thử lại: tin đi ngay, không nằm chờ 3 giờ mà không ai thấy."""
    clock, outbox = Clock(), MemoryOutbox()
    outbox.add(row("k-1"))
    zalo = Gateway(Channel.ZALO, *(["loi_tam"] * attempts))
    worker = worker_for(outbox, clock, zalo)
    for _ in range(attempts):
        worker.run_once()
        clock.t = max(clock(), outbox.items()[0].next_attempt_at)
    clock.advance(hours=-3)
    assert worker.run_once() == 1
    assert zalo.calls == attempts + 1


def test_backoff_still_holds_when_the_clock_is_right():
    clock, outbox = Clock(), MemoryOutbox()
    outbox.add(row("k-1"))
    zalo = Gateway(Channel.ZALO, "loi_tam")
    worker = worker_for(outbox, clock, zalo)
    for _ in range(5):
        worker.run_once()
        clock.advance(milliseconds=999)
    assert zalo.calls == 1
    clock.advance(milliseconds=5)
    assert worker.run_once() == 1


def test_message_set_aside_is_not_lost_when_the_clock_steps_back():
    clock, outbox = Clock(), MemoryOutbox()
    outbox.add(row("k-1").model_copy(update={"refused": 3}))
    zalo = LimitedProvider(clock, refuses=((0, 1),))
    gate_time = [0.0]
    rules = SendRules(gate=SendGate(clock=lambda: gate_time[0]))
    worker = worker_for(outbox, clock, zalo)
    worker.drain(always, rules)
    [waiting] = outbox.items()
    assert (waiting.refused, waiting.next_attempt_at) == (4, T0 + timedelta(seconds=65))
    gate_time[0] = 5.0
    assert worker.drain(always, rules) == 0
    clock.advance(hours=-1)
    assert worker.drain(always, rules) == 1


# --- Trên máy chủ: mức đọc từ kho, mã 429 của Zalo và Telegram, bản ghi cho bàn trực ----------------------------------


def _refusing_telegram(retry_after: int | None) -> TelegramAdapter:
    body: dict[str, object] = {"ok": False, "error_code": 429, "description": "Too Many Requests"}
    if retry_after is not None:
        body["parameters"] = {"retry_after": retry_after}
    transport = httpx.MockTransport(lambda _: httpx.Response(429, json=body))
    return TelegramAdapter(TelegramHttpClient(SecretStr("1:t"), transport=transport))


def test_too_many_requests_is_not_a_failed_send():
    for retry_after in (35, None):
        with pytest.raises(RateLimitedError) as info:
            _refusing_telegram(retry_after).send(row("k-1", channel=Channel.TELEGRAM), "chat-1")
        assert info.value.retry_after_s == retry_after
    server = FakeZaloServer(token="1:t")
    server.quota_exhausted = True
    with pytest.raises(RateLimitedError):
        fake_zalo_adapter(server).send(row("k-1"), "chat-1")


MSG_P2 = "Nhà bà ngoại em ở thôn Mỹ Xuân xã Hòa Thịnh, nước vào nhà, bà cần nước uống và thuốc"


def _online(settings, clock) -> CommandCenter:
    config = settings.model_copy(update={"mode": OperatingMode.ONLINE})
    return CommandCenter(config, use_configured_client=False, clock=clock)


def test_server_sends_replies_of_p1_incidents_first(settings, clock):
    """Hàng gửi của máy chủ đọc mức hiện tại trong kho: người báo P1 tới sau vẫn nhận mã phiếu trước."""
    center = _online(settings, clock)
    quiet = center.vault.store_account("zalo", "chat-thap")
    urgent = center.vault.store_account("zalo", "chat-p1")
    center.ingest(MSG_P2, Channel.ZALO, contact_ref=quiet)
    center.ingest(MSG_OTHER_P1, Channel.ZALO, contact_ref=urgent)
    by_contact = {
        r.contact_ref: inc.triage.category
        for inc in center.store.incidents.values()
        for m in inc.report_ids
        if (r := center.store.messages[m]).contact_ref is not None and inc.triage is not None
    }
    assert by_contact[urgent] == Priority.P1
    assert by_contact[quiet] != Priority.P1
    server = FakeZaloServer(token="1:t")
    runtime = ChannelRuntime(center, [fake_zalo_adapter(server)], MemoryCursorStore())
    assert runtime.send_due() == len(server.sent) >= 3
    to = [chat for chat, _ in server.sent]
    assert to == sorted(to, key=lambda chat: chat != "chat-p1")
    assert to[0] == "chat-p1"
    assert to[-1] == "chat-thap"


def test_desk_is_told_once_when_a_channel_keeps_refusing(settings, clock):
    center = _online(settings, clock)
    center.ingest(MSG_A, Channel.ZALO, contact_ref=center.vault.store_account("zalo", "chat-1"))
    server = FakeZaloServer(token="1:t")
    server.quota_exhausted = True
    runtime = ChannelRuntime(center, [fake_zalo_adapter(server)], MemoryCursorStore())
    runtime._rules = replace(
        runtime._rules, gate=SendGate({Channel.ZALO: 100}, clock=lambda: clock().timestamp())
    )
    for _ in range(80):  # chưa tới 10 phút: tin P1 còn ở "chờ gửi"
        runtime.send_due()
        clock.advance(seconds=5)
    waiting = [i for i in center.outbound.items() if i.message.channel == Channel.ZALO]
    assert {(i.status, i.attempts) for i in waiting} == {("cho_gui", 0)}
    server.quota_exhausted = False
    for _ in range(30):
        runtime.send_due()
        clock.advance(seconds=5)
    assert {i.status for i in center.outbound.items()} == {"da_gui"}
    health = [e.payload for e in center.ledger if e.action == "CHANNEL:HEALTH"]
    assert [(h["channel"], h["from"], h["to"]) for h in health] == [
        ("zalo", "ok", "slow"),
        ("zalo", "slow", "ok"),
    ]
    assert not [e for e in center.ledger if e.action == "OUTBOX:FAILED"]
    assert "chat-1" not in str(health)


def test_stopping_the_server_stops_a_long_pass(settings, clock):
    """Tắt máy chủ giữa đợt: tin đang gửi xong thì thôi, các tin còn lại nằm chờ cho lần chạy sau."""
    center = _online(settings, clock)
    server = FakeZaloServer(token="1:t")
    adapter = fake_zalo_adapter(server)
    runtime = ChannelRuntime(center, [adapter], MemoryCursorStore())
    send = adapter.send

    def stop_during_the_first(item: OutboundItem, recipient: str) -> SendOutcome:
        runtime._stop.set()
        return send(item, recipient)

    adapter.send = stop_during_the_first  # pyright: ignore[reportAttributeAccessIssue]
    ref = center.vault.store_account("zalo", "chat-1")
    for i in range(3):
        center.outbound.add(row(f"k-{i}", contact=ref, incident=f"inc-{i}"))
    assert runtime.send_due() == 1
    assert sorted(i.status for i in center.outbound.items()) == ["cho_gui", "cho_gui", "da_gui"]


@pytest.mark.parametrize("module", ["cuunan.comms", "cuunan.intake.channels.fake_sms"])
def test_modules_load_on_their_own(module):
    """Lệnh chạy bằng ``python -m`` nạp gói theo thứ tự khác máy chủ: vòng nhập giữa bộ mẫu tin và cổng chính sách từng
    làm hỏng lần nạp đầu."""
    done = subprocess.run(
        [sys.executable, "-c", f"import {module}"], capture_output=True, text=True, timeout=60
    )
    assert done.returncode == 0, done.stderr[-500:]


# --- T059, T063, AC-F30-24: tin lỗi thời không đi ------------------------------------------------------------------


def replacing(seen: list[tuple[str, str]] | None = None) -> SendRules:
    log = seen if seen is not None else []
    return SendRules(on_superseded=lambda old, new: log.append((old.item_id, new.item_id)))


def test_superseded_message_not_sent():
    """ "Đội đang tới" còn trong hàng thì "đã an toàn" vào sau: người dân chỉ nhận tin mới."""
    clock, outbox, seen = Clock(), MemoryOutbox(), []
    outbox.add(row("den"))
    outbox.add(row("den-khac", incident="inc-2"))
    outbox.add(row("den-nguoi-khac", contact="ref-2"))
    outbox.add(row("an-toan", template="XAC_NHAN_AN_TOAN"))
    zalo = Gateway(Channel.ZALO)
    worker = worker_for(outbox, clock, zalo)
    rules = replacing(seen)
    worker.drain(always, rules)
    worker.drain(always, rules)
    assert zalo.sent == ["den-khac", "den-nguoi-khac", "an-toan"]
    old = outbox.rows["den"]
    assert (old.status, old.superseded_by, old.attempts) == ("da_thay", "out-an-toan", 0)
    assert seen == [("out-den", "out-an-toan")]
    assert statuses(outbox.items()) == {
        "cho_gui": 0,
        "dang_gui": 0,
        "da_gui": 3,
        "chua_gui_duoc": 0,
        "da_thay": 1,
    }


def test_an_old_retry_does_not_go_out_after_the_newer_message():
    clock, outbox = Clock(), MemoryOutbox()
    zalo = Gateway(Channel.ZALO, "loi_tam")
    worker = worker_for(outbox, clock, zalo)
    outbox.add(row("den"))
    worker.drain(always, replacing())
    outbox.add(row("an-toan", template="XAC_NHAN_AN_TOAN"))
    worker.drain(always, replacing())
    assert zalo.sent == ["an-toan"]
    clock.advance(seconds=10)
    worker.drain(always, replacing())
    assert zalo.sent == ["an-toan"]
    assert outbox.rows["den"].status == "da_thay"


@pytest.mark.parametrize(
    "template", ["TIEP_NHAN", "HUONG_DAN_CHO", "HOI_VI_TRI", "CON_NGUY_HIEM", "HOI_PIN", "XIN_NHAN_CHU"]
)
def test_the_ticket_and_the_safety_guidance_are_never_replaced(template):
    outbox = MemoryOutbox()
    outbox.add(row("truoc", template=template))
    outbox.add(row("sau", template="XAC_NHAN_AN_TOAN"))
    zalo = Gateway(Channel.ZALO)
    worker_for(outbox, Clock(), zalo).drain(always, replacing())
    assert zalo.sent == ["truoc", "sau"]


def test_a_message_that_says_less_does_not_replace_the_status():
    """ "Cán bộ đã xác minh" không nói đội đang ở đâu, nên không thay "đang phân công lại"; câu hỏi cũng vậy."""
    for newer in ("DA_XAC_MINH", "CON_NGUY_HIEM", "TIEP_NHAN"):
        outbox = MemoryOutbox()
        outbox.add(row("truoc", template="PHAN_CONG_LAI"))
        outbox.add(row("sau", template=newer))
        zalo = Gateway(Channel.ZALO)
        worker_for(outbox, Clock(), zalo).drain(always, replacing())
        assert zalo.sent == ["truoc", "sau"]


def test_only_the_last_status_of_a_queue_goes_out():
    outbox = MemoryOutbox()
    for template in ("DA_XAC_MINH", "DA_GIAO_DOI", "DOI_DANG_DEN", "PHAN_CONG_LAI"):
        outbox.add(row(template, template=template))
    zalo, seen = Gateway(Channel.ZALO), []
    worker_for(outbox, Clock(), zalo).drain(always, replacing(seen))
    assert zalo.sent == ["PHAN_CONG_LAI"]
    assert {new for _, new in seen} == {"out-PHAN_CONG_LAI"}
    assert len(seen) == 3


def test_a_newer_message_that_cannot_go_out_replaces_nothing():
    """Tin mới đã hỏng hẳn, hay nằm ở kênh không có bộ nối: bỏ tin cũ là người dân không nhận được gì."""
    for update in (
        {"status": "chua_gui_duoc"},
        {"message": row("x", channel=Channel.TELEGRAM).message},
        {"incident_id": None},
    ):
        outbox = MemoryOutbox()
        outbox.add(row("den"))
        outbox.add(row("an-toan", template="XAC_NHAN_AN_TOAN").model_copy(update=update))
        zalo = Gateway(Channel.ZALO)
        worker_for(outbox, Clock(), zalo).drain(always, replacing())
        assert zalo.sent[0] == "den"


def test_messages_without_a_contact_or_an_incident_are_not_compared():
    for update in (
        {"incident_id": None},
        {"message": row("x").message.model_copy(update={"contact_ref": None})},
    ):
        outbox = MemoryOutbox()
        outbox.add(row("den").model_copy(update=update))
        outbox.add(row("den-2").model_copy(update=update))
        zalo = Gateway(Channel.ZALO)
        worker_for(outbox, Clock(), zalo).drain(always, replacing())
        assert zalo.sent == ["den", "den-2"]


def test_replacing_is_written_to_the_ledger_without_personal_data(settings, clock):
    center = CommandCenter(settings, use_configured_client=False, clock=clock)
    contact = center.vault.store("0900000123")
    for key, template in (("den", "DOI_DANG_DEN"), ("an-toan", "XAC_NHAN_AN_TOAN")):
        center.outbound.add(row(key, channel=Channel.SMS, contact=contact, template=template))
    ChannelRuntime(center, [SmsAdapter(FakeSmsGateway())], MemoryCursorStore()).send_due()
    [entry] = [e for e in center.ledger if e.action == "CHANNEL:SUPERSEDED"]
    assert entry.payload == {"old_item_id": "out-den", "new_item_id": "out-an-toan"}
    assert (entry.incident_id, entry.actor_kind.value) == ("inc-1", "system")
    assert center.outbound.rows["den"].status == "da_thay"


# --- Tin P1 chờ quá lâu phải hiện "chưa gửi được" ------------------------------------------------------------------


def _slow_runtime(center: CommandCenter, clock: Clock, *adapters) -> ChannelRuntime:
    runtime = ChannelRuntime(center, list(adapters), MemoryCursorStore())
    gate = SendGate({a.channel: 100 for a in adapters}, clock=lambda: clock().timestamp())
    runtime._rules = replace(runtime._rules, gate=gate)
    return runtime


def _run_for(runtime: ChannelRuntime, clock: Clock, **span: float) -> None:
    until = clock() + timedelta(**span)
    while clock() < until:
        runtime.send_due()
        clock.advance(seconds=5)


def _failed_records(center: CommandCenter) -> list[dict]:
    return [e.payload for e in center.ledger if e.action == "OUTBOX:FAILED"]


def test_p1_message_held_by_the_monthly_quota_surfaces_once_and_keeps_trying(settings, clock, monkeypatch):
    """Zalo Bot hết hạn mức tháng: sau 10 phút bàn trực thấy tin của ca P1 ở "chưa gửi được", mỗi tin một bản ghi. Hệ
    thống vẫn thử tiếp, và có hạn mức lại thì tin đi, trạng thái thành "đã gửi"."""
    center = _online(settings, clock)
    center.ingest(MSG_P2, Channel.ZALO, contact_ref=center.vault.store_account("zalo", "chat-thap"))
    center.ingest(MSG_OTHER_P1, Channel.ZALO, contact_ref=center.vault.store_account("zalo", "chat-p1"))
    p1 = {
        i.incident_id
        for i in center.store.incidents.values()
        if i.triage and i.triage.category == Priority.P1
    }
    assert len(p1) == 1
    server = FakeZaloServer(token="1:t")
    server.quota_exhausted = True
    runtime = _slow_runtime(center, clock, fake_zalo_adapter(server))
    monkeypatch.setattr(main.app.state, "center", center, raising=False)
    monkeypatch.setattr(
        main.app.state, "auth", None, raising=False
    )  # bài khác có thể để lại chế độ đăng nhập
    client = TestClient(main.app)

    def listed() -> list[dict]:
        found = client.get("/api/outbox/delivery", params={"status": "chua_gui_duoc"})
        return found.json()["items"]

    _run_for(runtime, clock, minutes=9, seconds=55)
    assert listed() == []
    _run_for(runtime, clock, minutes=30)
    held = [r for r in center.outbound.items() if r.incident_id in p1]
    assert {r["item_id"] for r in listed()} == {r.item_id for r in held}
    assert {r["attempts"] for r in listed()} == {0}  # chờ hạn mức không tính là lượt gửi hỏng
    assert len(_failed_records(center)) == len(held) >= 1  # mỗi tin một lần, không lặp lại theo từng lượt thử
    others = [r for r in center.outbound.items() if r.incident_id not in p1]
    assert {r.status for r in others} == {"cho_gui"}  # tin của ca khác chỉ nằm chờ

    server.quota_exhausted = False
    _run_for(runtime, clock, minutes=10)
    assert {r.status for r in center.outbound.items()} == {"da_gui"}
    assert listed() == []
    assert len(_failed_records(center)) == len(held)
    assert "chat-p1" not in str(_failed_records(center))


def test_p1_message_waiting_for_the_network_surfaces_too(settings, clock):
    """OFFLINE mà ca P1 nhắn qua Zalo: tin trả lời không đi được, sau 10 phút người trực phải biết để gọi điện."""
    center = CommandCenter(settings, use_configured_client=False, clock=clock)
    assert center.mode == OperatingMode.OFFLINE
    center.ingest(MSG_OTHER_P1, Channel.ZALO, contact_ref=center.vault.store_account("zalo", "chat-p1"))
    server = FakeZaloServer(token="1:t")
    runtime = _slow_runtime(center, clock, fake_zalo_adapter(server))
    _run_for(runtime, clock, minutes=9, seconds=55)
    assert {r.status for r in center.outbound.items()} == {"cho_gui"}
    _run_for(runtime, clock, minutes=1)
    assert {r.status for r in center.outbound.items()} == {"chua_gui_duoc"}
    assert server.sent == []


def test_an_overdue_message_that_really_fails_is_reported_only_once():
    clock, outbox, failed = Clock(), MemoryOutbox(), []
    zalo = Gateway(Channel.ZALO, *["loi_tam"] * MAX_ATTEMPTS)
    worker = worker_for(outbox, clock, zalo, failed=failed)
    outbox.add(row("k-1"))
    rules = SendRules(ranks=lambda: {"inc-1": 0})
    for _ in range(200):
        worker.drain(always, rules)
        clock.advance(seconds=5)
    [left] = outbox.items()
    assert (left.status, left.attempts, left.overdue) == ("chua_gui_duoc", MAX_ATTEMPTS, False)
    assert zalo.calls == MAX_ATTEMPTS  # hết lượt thì thôi, không thử mãi
    assert len(failed) == 1


def test_overdue_message_is_replaced_or_replaces_like_a_waiting_one():
    clock, outbox = Clock(), MemoryOutbox()
    closed = Gateway(Channel.ZALO)
    worker = worker_for(outbox, clock, closed)
    rules = replace(replacing(), ranks=lambda: {"inc-1": 0})
    outbox.add(row("den"))
    clock.advance(minutes=11)
    worker.drain(lambda _: False, rules)
    assert outbox.rows["den"].status == "chua_gui_duoc"
    outbox.add(row("an-toan", template="XAC_NHAN_AN_TOAN").model_copy(update={"next_attempt_at": clock()}))
    worker.drain(always, rules)
    assert closed.sent == ["an-toan"]
    assert outbox.rows["den"].status == "da_thay"


def test_overdue_message_survives_a_restart_and_is_still_tried(tmp_path):
    from cuunan.store.sqlite import SqliteStore

    path = tmp_path / "store.sqlite"
    store = SqliteStore(path)
    with store.lock:
        for key, status in (("cho", "chua_gui_duoc"), ("dang", "dang_gui")):
            store.outbound.add(row(key, incident=key).model_copy(update={"status": status, "overdue": True}))
    store.close(commit=False)
    again = SqliteStore(path)
    try:
        assert {r.status for r in again.outbound.items()} == {"chua_gui_duoc"}
        zalo = Gateway(Channel.ZALO)
        worker_for(again.outbound, Clock(), zalo).drain(always, SendRules())
        assert sorted(zalo.sent) == ["cho", "dang"]
    finally:
        again.close(commit=False)
