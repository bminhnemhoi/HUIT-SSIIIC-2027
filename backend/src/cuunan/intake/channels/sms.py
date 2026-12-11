"""Bộ nối SMS (F05 T031; contracts/channel-adapter.md, F16 research R-06).

Tin vào thành ``ChannelUpdate`` kênh ``sms`` qua cùng cổng. Tin ra đã qua POL-002 ở cổng; bộ nối gửi bản SMS viết sẵn
của mẫu (không dấu, ≤ 160 ký tự, có mã phiếu và "112"). Mẫu chưa có bản SMS thì không gửi, không tự bỏ dấu hay cắt câu.
SMS qua sóng di động của máy demo, không cần Internet, nên vẫn nhận và gửi khi chế độ OFFLINE.
"""

from __future__ import annotations

from typing import Protocol

from cuunan.comms.templates import TemplateError, render_sms
from cuunan.domain.enums import Channel
from cuunan.domain.models import CitizenMessage
from cuunan.intake.channels.base import ChannelUpdate, SendResult

SMS_MAX_CHARS = 160


class InboundSms(Protocol):
    @property
    def sms_id(self) -> str: ...

    @property
    def sender(self) -> str: ...

    @property
    def text(self) -> str: ...


class SmsClient(Protocol):
    """Cổng SMS (modem GSM hay nhà cung cấp). Lỗi mạng ném ``ConnectionError``."""

    def fetch(self, after: str | None) -> list[InboundSms]: ...

    def send_text(self, to: str, text: str, *, idempotency_key: str | None = None) -> SendResult: ...


class SmsAdapter:
    channel = Channel.SMS
    needs_internet = False

    def __init__(self, client: SmsClient, *, simulated: bool | None = None) -> None:
        self._client = client
        self.simulated = bool(getattr(client, "simulated", False)) if simulated is None else simulated

    def poll(self, after: str | None, timeout_s: int) -> list[ChannelUpdate]:
        del timeout_s
        return [
            ChannelUpdate(channel=Channel.SMS, update_id=sms.sms_id, text=sms.text, sender_contact=sms.sender)
            for sms in self._client.fetch(after)
            if sms.text.strip()
        ]

    def acknowledge(self, update_id: str) -> None:
        """Cổng SMS trả theo ``after``; không cần lời gọi xác nhận riêng."""

    def send(
        self, message: CitizenMessage, recipient: str, *, idempotency_key: str | None = None
    ) -> SendResult:
        try:
            body = render_sms(message.template_id, ticket=message.ticket_code)
        except TemplateError:
            return SendResult(ok=False, error="mau_chua_co_ban_sms")
        if not body.isascii() or len(body) > SMS_MAX_CHARS:
            return SendResult(ok=False, error="ban_sms_qua_dai_hoac_co_dau")
        try:
            return self._client.send_text(recipient, body, idempotency_key=idempotency_key)
        except ConnectionError as exc:
            return SendResult(ok=False, error=type(exc).__name__)
