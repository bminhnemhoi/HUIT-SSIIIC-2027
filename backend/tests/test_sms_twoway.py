"""F30 US4: SMS hai chiều trên cổng giả lập, chế độ OFFLINE. Mọi số điện thoại, tin nhắn là tổng hợp; không mở mạng."""

from __future__ import annotations

import pytest

from cuunan.domain.enums import Channel
from cuunan.intake.channels.base import ChannelGateway
from cuunan.intake.channels.fake_sms import FakeSmsGateway
from cuunan.intake.channels.poller import ChannelPoller, MemoryCursorStore
from cuunan.intake.channels.sms import SmsAdapter

PHONE = "0900000123"
HELP = "CUU nha toi o thon 3 xa Hoa Thinh, nuoc ngap toi mai, 3 nguoi"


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
