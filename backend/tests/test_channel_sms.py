"""F05 T027: cổng SMS giả lập (AC-F05-14). Số điện thoại là dữ liệu tổng hợp."""

from __future__ import annotations

import hashlib
import json

from cuunan.comms.templates import APPROVED_TEMPLATES, PENDING_TEMPLATES, SMS_TEMPLATES, render_sms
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


def test_pending_templates_are_not_approved():
    """Rà soát vòng 7, phát hiện 7: mẫu chờ Vai A và F16 duyệt không nằm trong danh sách đã duyệt."""
    for template_id in ("XIN_NHAN_CHU", "KHONG_DOC_DUOC"):
        assert template_id not in APPROVED_TEMPLATES
        assert template_id in PENDING_TEMPLATES


def test_gateway_error_and_sms_id_do_not_reach_ledger_or_log(center, tmp_path, caplog):
    """Rà soát vòng 7, phát hiện 6: lỗi của cổng SMS và mã tin của cổng không vào sổ cái hay nhật ký nguyên văn."""
    sms = FakeSmsGateway()
    sms.receive(PHONE, "nuoc ngap thon 7, 2 nguoi", sms_id=f"{PHONE}-20251119-1")
    sms.next_error = f"cong SMS tu choi so {PHONE}: loi noi bo"
    gateway = ChannelGateway(center, AttachmentStore(tmp_path))
    assert BotPoller(SmsAdapter(sms), gateway, MemoryCursorStore()).poll_once() == 1
    entries = json.dumps([e.payload for e in center.ledger], ensure_ascii=False)
    assert PHONE not in entries
    assert "loi noi bo" not in entries
    (failed,) = [e for e in center.ledger if e.action == "MSG:REPLY_FAILED"]
    assert failed.payload["error"] == "loi_khac"
    assert PHONE not in caplog.text
    assert "loi noi bo" not in caplog.text


def test_sms_ref_is_keyed_not_plain_hash(center, tmp_path):
    """Số điện thoại ít khả năng: băm SHA-256 thuần dò ngược được, nên mã tham chiếu dùng HMAC với khóa của máy."""
    sms = FakeSmsGateway()
    sms_id = f"{PHONE}-1"
    sms.receive(PHONE, "nuoc ngap thon 8", sms_id=sms_id)
    BotPoller(
        SmsAdapter(sms), ChannelGateway(center, AttachmentStore(tmp_path)), MemoryCursorStore()
    ).poll_once()
    entries = json.dumps([e.payload for e in center.ledger], ensure_ascii=False)
    assert hashlib.sha256(sms_id.encode()).hexdigest()[:24] not in entries
    (msg,) = [m for m in center.store.messages.values() if m.channel == Channel.SMS]
    assert msg.source_ref is not None
    assert msg.source_ref.startswith("sms:h")
