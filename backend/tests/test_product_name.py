"""Tên sản phẩm Kairos (Vai A chốt ngày 22/12/2026) trong chữ mà người dân và đối tác nhận được.

Người dân đọc dòng tin tự động ở cuối mọi tin; cơ quan nhận bản tin CAP đọc ``senderName``; trang ``/docs`` của API mang
tiêu đề. Không chỗ nào được còn chỗ giữ tên "[Tên dự án]".
"""

from __future__ import annotations

import xml.etree.ElementTree as ET

from cuunan.api.main import app
from cuunan.comms.templates import render
from cuunan.domain.enums import Channel, SenderKind
from cuunan.reports import CAP_NS
from tests.report_data import signed_cap
from tests.test_center_flow import MSG_A

PLACEHOLDER = "[Tên dự án]"
CITIZEN_FOOTER = "(Tin tự động từ hệ thống hỗ trợ cứu nạn Kairos. Khẩn cấp gọi 112.)"


def test_every_citizen_message_ends_with_the_named_footer():
    for template_id in ("TIEP_NHAN", "HOI_VI_TRI", "DA_GIAO_DOI", "DOI_DANG_DEN", "CON_NGUY_HIEM"):
        body = render(template_id, ticket="ABC234", channel=Channel.ZALO, contact_ref=None).body_vi
        assert body.endswith(CITIZEN_FOOTER), template_id
        assert PLACEHOLDER not in body


def test_cap_sender_names_the_desk(center, commander):
    center.ingest(MSG_A, Channel.ZALO, sender_kind=SenderKind.NAN_NHAN)
    root = ET.fromstring(signed_cap(center, commander))
    senders = [el.text for el in root.iter(f"{{{CAP_NS}}}senderName")]
    assert senders
    assert all(text == "Bàn điều phối cứu nạn Kairos" for text in senders)


def test_api_title_names_the_product():
    assert app.title == "Kairos — API điều phối cứu nạn"
    assert PLACEHOLDER not in app.title
