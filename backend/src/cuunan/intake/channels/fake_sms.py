"""Cổng SMS giả lập (F05 T031; contracts/channel-adapter.md "Bản giả lập").

Nhận tin vào, ghi tin ra vào ``outbox`` để kiểm thử đọc; từ chối tin ra dài hơn 160 ký tự hoặc có dấu. Không mở cổng mạng.
"""

from __future__ import annotations

import threading
from dataclasses import dataclass

from cuunan.comms.templates import SMS_MAX
from cuunan.intake.channels.sms import InboundSms


@dataclass(frozen=True, slots=True)
class FakeSms:
    sms_id: str
    sender: str
    text: str


class FakeSmsGateway:
    simulated = True

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._inbox: list[FakeSms] = []
        self.outbox: list[tuple[str, str]] = []

    def receive(self, sender: str, text: str, *, sms_id: str | None = None) -> str:
        """``sms_id`` tùy chọn: cổng thật có thể dùng mã chứa số điện thoại."""
        with self._lock:
            sms_id = sms_id or str(len(self._inbox) + 1)
            self._inbox.append(FakeSms(sms_id, sender, text))
            return sms_id

    def fetch(self, after: str | None) -> list[InboundSms]:
        with self._lock:
            ids = [sms.sms_id for sms in self._inbox]
            start = ids.index(after) + 1 if after in ids else 0
            return list(self._inbox[start:])

    def send_text(self, to: str, text: str) -> None:
        if not text.isascii():
            raise ValueError("tin SMS có dấu")
        if len(text) > SMS_MAX:
            raise ValueError("tin SMS quá 160 ký tự")
        with self._lock:
            self.outbox.append((to, text))
