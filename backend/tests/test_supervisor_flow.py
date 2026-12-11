"""Tin viết không dấu vẫn gộp vào sự vụ có sẵn (F03 T001, AC-F03-05).

Đủ ba điều: hai tin cùng một hộ trong cửa sổ gộp thành một sự vụ; nhật ký có đúng một bản ghi ``MERGE``; tin sau không
làm hàng đợi dài thêm.
"""

from __future__ import annotations

from cuunan.domain.enums import Channel, SenderKind
from tests.test_center_flow import MSG_A

UNACCENTED_FOLLOW_UP = "cuu voi nuoc len toi mai nha o thon My Xuan xa Hoa Thinh huyen Tay Hoa Phu Yen"


def test_unaccented_message_merges_into_existing(center, clock):
    first = center.ingest(MSG_A, Channel.ZALO, sender_kind=SenderKind.NAN_NHAN)
    queue_before = len(center.queue())
    clock.advance(minutes=15)
    second = center.ingest(UNACCENTED_FOLLOW_UP, Channel.ZALO, sender_kind=SenderKind.NGUOI_THAN)

    assert second.incident_id == first.incident_id
    merges = [e for e in center.ledger.for_incident(first.incident_id) if e.action == "MERGE"]
    assert len(merges) == 1
    assert len(center.queue()) == queue_before
    assert len(center.store.incidents) == 1
    assert center.ledger.verify()
