"""Cổng SMS giả lập (F05 T031; contracts/channel-adapter.md "Bản giả lập").

Nhận tin vào, ghi tin ra vào ``outbox`` để kiểm thử đọc; từ chối tin ra dài hơn 160 ký tự hoặc có dấu. Không mở cổng mạng.
"""

from __future__ import annotations

import threading
from dataclasses import dataclass

from cuunan.intake.channels.base import SendResult
from cuunan.intake.channels.sms import SMS_MAX_CHARS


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

    def receive(self, sender: str, text: str) -> str:
        with self._lock:
            sms_id = str(len(self._inbox) + 1)
            self._inbox.append(FakeSms(sms_id, sender, text))
            return sms_id

    def fetch(self, after: str | None) -> list[FakeSms]:
        with self._lock:
            return [sms for sms in self._inbox if after is None or int(sms.sms_id) > int(after)]

    def send_text(self, to: str, text: str) -> SendResult:
        if not text.isascii():
            return SendResult(ok=False, error="co_dau")
        if len(text) > SMS_MAX_CHARS:
            return SendResult(ok=False, error="qua_160_ky_tu")
        with self._lock:
            self.outbox.append((to, text))
        return SendResult(ok=True)
