"""Bộ nối SMS (F05 T031; contracts/channel-adapter.md, F16 research R-06).

Tin vào thành ``ChannelUpdate`` kênh ``sms`` qua cùng cổng. Tin ra là bản SMS viết sẵn của mẫu đã duyệt (không dấu, tối đa
160 ký tự); mẫu không có bản SMS thì không gửi. SMS đi qua sóng di động của máy trực, không cần Internet, nên vẫn nhận và
gửi khi chế độ OFFLINE. Chưa có cổng SMS thật: ``fake_sms.py`` là bản giả lập.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol

from cuunan.domain.enums import Channel
from cuunan.intake.channels.base import ChannelUpdate

if TYPE_CHECKING:
    from cuunan.comms.outbound import OutboundItem, SendOutcome


class InboundSms(Protocol):
    @property
    def sms_id(self) -> str: ...

    @property
    def sender(self) -> str: ...

    @property
    def text(self) -> str: ...


class SmsClient(Protocol):
    """Cổng SMS (modem GSM hay nhà cung cấp). Lỗi mạng ném ``ConnectionError``; cổng từ chối tin ném ``ValueError``."""

    simulated: bool

    def fetch(self, after: str | None) -> list[InboundSms]: ...

    def send_text(self, to: str, text: str) -> None: ...


class SmsAdapter:
    channel = Channel.SMS
    needs_internet = False

    def __init__(self, client: SmsClient) -> None:
        self._client = client
        self.simulated = client.simulated

    def poll(self, after: str | None, timeout_s: int) -> list[ChannelUpdate]:
        del timeout_s
        return [
            ChannelUpdate(channel=Channel.SMS, update_id=sms.sms_id, text=sms.text, sender_contact=sms.sender)
            for sms in self._client.fetch(after)
            if sms.text.strip()
        ]

    def send(self, item: OutboundItem, recipient: str) -> SendOutcome:
        if item.sms is None:
            return "loi_han"
        try:
            self._client.send_text(recipient, item.sms)
        except ConnectionError:
            return "loi_tam"
        except ValueError:
            return "loi_han"
        return "da_gui"
