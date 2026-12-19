"""F16 US5 (T035, AC-F16-18): bản SMS của mọi mẫu tin gửi người dân.

Điền khe dài nhất đã khai báo (mã phiếu 6 ký tự, giờ đến 3 chữ số, tối đa ``MAX_CHOICE_CODES`` mã phiếu ở tin hỏi chọn
mã): bản SMS chỉ có ký tự ASCII in được, dài tối đa 160 ký tự, vẫn có mã phiếu và "112".
"""

from __future__ import annotations

import pytest

from cuunan.comms.feedback_templates import MAX_CHOICE_CODES, render_feedback
from cuunan.comms.templates import APPROVED_TEMPLATES, SMS_MAX, TemplateError, render, sms_text
from cuunan.domain.enums import Channel, IncidentState

TICKET = "WWWWWW"  # 6 ký tự, chữ rộng nhất của bảng mã phiếu
OTHERS = ("XXXXXX", "YYYYYY", "ZZZZZZ", "VVVVVV", "UUUUUU", "TTTTTT")


def _all_messages():
    for tid in APPROVED_TEMPLATES:
        yield render(tid, ticket=TICKET, channel=Channel.SMS, contact_ref="ref-1")
    for tid in ("DA_GIAO_DOI", "DA_XAC_MINH", "PHAN_CONG_LAI"):
        yield render_feedback(tid, ticket=TICKET, channel=Channel.SMS, contact_ref="ref-1")
    yield render_feedback(
        "DOI_DANG_DEN_ETA",
        ticket=TICKET,
        channel=Channel.SMS,
        contact_ref="ref-1",
        state=IncidentState.EN_ROUTE,
        eta_minutes=999,
    )
    codes = (TICKET, *OTHERS[: MAX_CHOICE_CODES - 1])
    yield render_feedback(
        "CHON_MA", ticket=TICKET, channel=Channel.SMS, contact_ref="ref-1", ticket_codes=codes
    )


def test_every_template_sms_fits_160_ascii():
    seen = set()
    for msg in _all_messages():
        sms = sms_text(msg)
        seen.add(msg.template_id)
        assert len(sms) <= SMS_MAX == 160, (msg.template_id, len(sms), sms)
        assert sms.isascii(), (msg.template_id, sms)
        assert sms.isprintable(), (msg.template_id, sms)
        assert TICKET in sms, msg.template_id
        assert "112" in sms, msg.template_id
        assert "Tin tu dong" in sms, msg.template_id
    assert seen >= set(APPROVED_TEMPLATES) | {"DA_XAC_MINH", "PHAN_CONG_LAI", "DOI_DANG_DEN_ETA", "CHON_MA"}


def test_sms_is_the_approved_sentence_without_diacritics():
    msg = render("DOI_DANG_DEN", ticket=TICKET, channel=Channel.SMS, contact_ref=None)
    assert sms_text(msg) == (
        f"Ma {TICKET}: doi cuu ho dang tren duong toi. Neu tinh hinh thay doi, nhan lai ngay. "
        "Tin tu dong. Khan cap goi 112."
    )


def test_choice_message_lists_at_most_the_codes_that_fit():
    codes = (TICKET, *OTHERS[:MAX_CHOICE_CODES])
    with pytest.raises(TemplateError):
        render_feedback(
            "CHON_MA", ticket=TICKET, channel=Channel.SMS, contact_ref="ref-1", ticket_codes=codes
        )
