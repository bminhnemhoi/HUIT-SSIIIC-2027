"""F05 x F03: gửi lại đúng một tin sau khi máy chủ khởi động lại vẫn là tin cũ, cùng mã phiếu."""

from __future__ import annotations

from cuunan.domain.enums import Channel
from cuunan.service import CommandCenter
from tests.durable_tools import durable, kill

TEXT = "Nhà tôi ở thôn 3 xã Hòa Thịnh, nước tới mái, 3 người"


def test_resend_after_restart_returns_the_same_ticket(settings, clock):
    config = durable(settings)
    first = CommandCenter(config, use_configured_client=False, clock=clock)
    receipt = first.accept(TEXT, Channel.WEB, idempotency_key="ban-nhap-1")
    first.run_once()
    kill(first)

    second = CommandCenter(config, use_configured_client=False, clock=clock)
    again = second.accept(TEXT, Channel.WEB, idempotency_key="ban-nhap-1")
    try:
        assert again.ticket_code == receipt.ticket_code
        assert len(second.store.messages) == 1
    finally:
        kill(second)
