"""F30 US6 (T058–T060, T062, T063): hàng gửi P1 trước, không bỏ tin khi kênh giới hạn tốc độ, tin lỗi thời không đi.

Bộ nối là bản giả lập, không mạng, không số thật; đồng hồ giả. Hàng gửi dùng chung ``OutboundWorker`` của F16.
"""

from __future__ import annotations

from cuunan.comms.outbound import MemoryOutbox, OutboundItem, OutboundWorker, SendOutcome
from cuunan.comms.templates import render, sms_text
from cuunan.domain.enums import Channel
from tests.conftest import T0, Clock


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
