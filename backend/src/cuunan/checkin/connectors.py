"""Bộ nối kênh cho tin điểm danh (F32 R-03, R-08). Kênh thật thuộc F30; GĐ1 chỉ có bộ nối giả lập.

Bộ nối nhận ``CheckInMessage`` (chỉ khóa liên lạc); số thật nằm trong kho liên lạc của F05 và chỉ bộ nối thật đọc lúc
gửi. Bản giả lập không gửi đi đâu: tin hiện trên bàn trực với nhãn "mô phỏng".
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Protocol

from cuunan.domain.enums import Channel

if TYPE_CHECKING:
    from cuunan.checkin.models import CheckInMessage


class Connector(Protocol):
    channel: Channel
    simulated: bool

    def send(self, msg: CheckInMessage) -> bool:
        """Đúng khi kênh nhận tin; sai khi kênh từ chối (sẽ thử lại, quá số lần thì "chưa gửi được")."""
        ...


@dataclass
class SimulatedConnector:
    channel: Channel = Channel.SMS
    simulated: bool = True
    delivered: list[str] = field(default_factory=list)

    def send(self, msg: CheckInMessage) -> bool:
        self.delivered.append(msg.contact_ref)
        return True
