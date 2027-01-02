"""Đồ gá của F36 (bản cắt gọn): một sự vụ an ninh đã xếp mức, và ba bước đề xuất, duyệt, gửi."""

from __future__ import annotations

from collections.abc import Callable

import pytest

from cuunan.domain.enums import Channel, SenderKind
from cuunan.interop.models import HandoffKind, HandoffOut
from cuunan.interop.sim import SimulatedDesk113
from cuunan.service import CommandCenter

THEFT = "Có người lạ phá cửa trộm đồ nhà dân đi sơ tán ở thôn Mỹ Xuân xã Hòa Thịnh huyện Tây Hòa Phú Yên, nước ngập 1 mét. Gọi anh Tuấn 0900000123"


@pytest.fixture
def report() -> Callable[..., str]:
    """Đưa một tin vào cổng tiếp nhận, trả mã sự vụ."""

    def send(center: CommandCenter, text: str = THEFT, phone: str | None = "0900000123") -> str:
        a = center.ingest(text, Channel.ZALO, sender_kind=SenderKind.NAN_NHAN, phone=phone)
        assert a.incident_id
        return a.incident_id

    return send


@pytest.fixture
def incident_id(center, report) -> str:
    return report(center)


@pytest.fixture
def propose(operator) -> Callable[..., HandoffOut]:
    def run(center: CommandCenter, incident_id: str, kind: HandoffKind = HandoffKind.TROM_CUOP) -> HandoffOut:
        return center.interop.propose(incident_id, kind, operator)[0]

    return run


def desk_of(center: CommandCenter) -> SimulatedDesk113:
    assert isinstance(center.interop.desk, SimulatedDesk113)
    return center.interop.desk


def actions(center: CommandCenter) -> list[str]:
    return [e.action for e in center.ledger if e.action.startswith("INTEROP:")]
