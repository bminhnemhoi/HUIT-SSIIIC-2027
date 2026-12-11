"""F05 T027: cổng SMS giả lập (AC-F05-14). Số điện thoại là dữ liệu tổng hợp."""

from __future__ import annotations

from cuunan.comms.templates import APPROVED_TEMPLATES, SMS_TEMPLATES, render_sms
from cuunan.domain.enums import Channel
from cuunan.intake.channels import (
    AttachmentStore,
    BotPoller,
    ChannelGateway,
    FakeSmsGateway,
    MemoryCursorStore,
    SmsAdapter,
)

PHONE = "0900000123"


def test_sms_in_and_short_reply(center, tmp_path):
    sms = FakeSmsGateway()
    sms.receive(PHONE, "nha toi o thon 5 xa hoa thinh bi ngap, 2 nguoi gia, sdt 0900000123")
    gateway = ChannelGateway(center, AttachmentStore(tmp_path))
    # SMS đi qua sóng di động của máy demo, không cần Internet: vẫn nhận khi chế độ OFFLINE.
    assert BotPoller(SmsAdapter(sms), gateway, MemoryCursorStore()).poll_once() == 1

    (msg,) = [m for m in center.store.messages.values() if m.channel == Channel.SMS]
    assert PHONE not in msg.text
    assert msg.contact_ref is not None
    assert center.vault.reveal(msg.contact_ref) is not None

    ((to, body),) = sms.outbox
    (receipt,) = center.intake_queue.receipts.values()
    assert to == PHONE
    assert receipt.ticket_code in body
    assert "112" in body
    assert body.isascii()
    assert len(body) <= 160


def test_fake_sms_gateway_rejects_long_or_accented_text():
    sms = FakeSmsGateway()
    assert not sms.send_text(PHONE, "Đã ghi nhận").ok
    assert not sms.send_text(PHONE, "a" * 161).ok
    assert sms.send_text(PHONE, "a" * 160).ok
    assert sms.outbox == [(PHONE, "a" * 160)]


def test_every_sms_template_fits_160_ascii_with_112():
    for template_id in SMS_TEMPLATES:
        assert template_id in APPROVED_TEMPLATES
        body = render_sms(template_id, ticket="K7M2QX")
        assert body.isascii()
        assert len(body) <= 160
        assert "K7M2QX" in body
        assert "112" in body
