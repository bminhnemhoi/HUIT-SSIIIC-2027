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
        self._sent_keys: set[str] = set()
        self.next_error: str | None = None  # lỗi nguyên văn của cổng cho lần gửi kế tiếp (thử chặn chẩn đoán)

    def receive(self, sender: str, text: str, *, sms_id: str | None = None) -> str:
        """``sms_id`` tùy chọn: cổng thật có thể dùng mã chứa số điện thoại."""
        with self._lock:
            sms_id = sms_id or str(len(self._inbox) + 1)
            self._inbox.append(FakeSms(sms_id, sender, text))
            return sms_id

    def fetch(self, after: str | None) -> list[FakeSms]:
        with self._lock:
            ids = [sms.sms_id for sms in self._inbox]
            start = ids.index(after) + 1 if after in ids else 0
            return self._inbox[start:]

    def send_text(self, to: str, text: str, *, idempotency_key: str | None = None) -> SendResult:
        if idempotency_key is not None and idempotency_key in self._sent_keys:
            return SendResult(ok=True)  # bản lặp cùng khóa: cổng bỏ, không gửi lần hai
        if self.next_error is not None:
            error, self.next_error = self.next_error, None
            return SendResult(ok=False, error=error)
        if not text.isascii():
            return SendResult(ok=False, error="co_dau")
        if len(text) > SMS_MAX_CHARS:
            return SendResult(ok=False, error="qua_160_ky_tu")
        with self._lock:
            self.outbox.append((to, text))
            if idempotency_key is not None:
                self._sent_keys.add(idempotency_key)
        return SendResult(ok=True)
