"""Cổng SMS giả lập (F05 T031, F30 T050; contracts/channel-adapter.md "Bản giả lập").

Không mở cổng mạng. Chỉ nhận dữ liệu tổng hợp: số ngoài dải 0900000xxx, ở người gửi, người nhận hay trong tin đến, thì từ
chối. Có độ trễ mỗi chiều, tin giao lại cùng mã và tin dài bị cắt như mạng di động. Nhãn "mô phỏng" nằm ở dữ liệu API và
trên màn hình, không chèn vào chữ của tin: chèn thì câu đã duyệt vượt 160 ký tự.
"""

from __future__ import annotations

import json
import logging
import os
import re
import threading
import time
import uuid
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path

from cuunan.comms.templates import SMS_MAX
from cuunan.intake.channels.sms import InboundSms, PartJoiner, SmsPart
from cuunan.nlp.normalize import PiiVault, canonical_phone, redact_phones

log = logging.getLogger(__name__)

SMS_FOLDER = "sms_sim"  # trong thư mục trạng thái: nơi máy chủ và lệnh ``sms_sim`` trao tin
_SYNTHETIC = re.compile(r"0900000\d{3}")


def check_synthetic(number: str, text: str = "") -> None:
    """``ValueError`` khi số, hay một số điện thoại trong tin, không thuộc dải tổng hợp. Lỗi không nhắc lại số đó."""
    vault = PiiVault()
    _, refs = redact_phones(text, vault)
    numbers = [canonical_phone(number), *(vault.reveal(ref) or "" for ref in refs)]
    if not all(_SYNTHETIC.fullmatch(n) for n in numbers):
        raise ValueError("cổng SMS giả lập chỉ nhận số tổng hợp dạng 0900000xxx")


@dataclass(frozen=True, slots=True)
class FakeSms:
    sms_id: str
    position: str
    sender: str
    text: str


@dataclass(frozen=True, slots=True)
class _InAir:
    lands_at: datetime
    sms_id: str
    sender: str
    text: str
    part: SmsPart | None


class FakeSmsGateway:
    simulated = True

    def __init__(
        self, *, clock: Callable[[], datetime] | None = None, delay: timedelta = timedelta(0)
    ) -> None:
        self._clock = clock or (lambda: datetime.now(UTC))
        self._delay = delay
        self._lock = threading.Lock()
        self._run = uuid.uuid4().hex[:8]  # con trỏ của lần chạy trước không trùng với chỗ nào của lần này
        self._received = 0
        self._air: list[_InAir] = []
        self._parts = PartJoiner()
        self._inbox: list[FakeSms] = []
        self.outbox: list[tuple[str, str]] = []
        self._sent_at: list[datetime] = []

    def receive(
        self, sender: str, text: str, *, sms_id: str | None = None, part: SmsPart | None = None
    ) -> str:
        """Người dân bấm gửi. ``sms_id`` trùng với tin trước là nhà mạng giao lại; mã của cổng thật có thể chứa số điện
        thoại."""
        check_synthetic(sender, text)
        with self._lock:
            self._received += 1
            sms_id = sms_id or f"{self._run}-{self._received}"
            self._air.append(_InAir(self._clock() + self._delay, sms_id, sender, text, part))
            return sms_id

    def fetch(self, after: str | None) -> list[InboundSms]:
        with self._lock:
            self._land()
            start = next((i for i, sms in enumerate(self._inbox, start=1) if sms.position == after), 0)
            return list(self._inbox[start:])

    def _land(self) -> None:
        """Tin đã qua độ trễ vào hộp tin; phần của tin dài chờ đủ phần."""
        now = self._clock()
        landed = [sms for sms in self._air if sms.lands_at <= now]
        self._air = [sms for sms in self._air if sms.lands_at > now]
        for sms in landed:
            if sms.part is None:
                self._put(sms.sms_id, sms.sender, sms.text)
            elif joined := self._parts.add(sms.sms_id, sms.sender, sms.text, sms.part, sms.lands_at):
                self._put(*joined)
        for joined in self._parts.overdue(now):
            self._put(*joined)

    def _put(self, sms_id: str, sender: str, text: str) -> None:
        self._inbox.append(FakeSms(sms_id, f"{self._run}:{len(self._inbox) + 1}", sender, text))

    def send_text(self, to: str, text: str) -> None:
        check_synthetic(to)
        if not text.isascii():
            raise ValueError("tin SMS có dấu")
        if len(text) > SMS_MAX:
            raise ValueError("tin SMS quá 160 ký tự")
        with self._lock:
            self.outbox.append((to, text))
            self._sent_at.append(self._clock())

    def phone_inbox(self, number: str) -> list[str]:
        """Các tin đã tới máy của số này."""
        with self._lock:
            seen = self._clock() - self._delay
            return [
                text
                for (to, text), at in zip(self.outbox, self._sent_at, strict=True)
                if to == number and at <= seen
            ]


class SmsSpool(FakeSmsGateway):
    """Cổng giả lập của máy chủ đang chạy. Lệnh ``sms_sim`` đặt mỗi tin đến thành một tệp trong ``den/``; tin đi được chép
    ra ``di.jsonl`` để lệnh đọc. Chỉ có tệp trên máy này: không cổng mạng, không điểm HTTP để chèn tin.

    Tệp bị xóa ngay khi đọc: máy chủ tắt đúng lúc đó thì tin giả lập mất, người thử gửi lại."""

    def __init__(self, folder: Path) -> None:
        super().__init__()
        self.incoming, self.outgoing = spool_paths(folder)
        self.outgoing.unlink(missing_ok=True)  # tin đi của lần chạy trước

    def fetch(self, after: str | None) -> list[InboundSms]:
        for path in sorted(self.incoming.glob("*.json")):
            try:
                raw = json.loads(path.read_text(encoding="utf-8"))
                part = SmsPart(*raw["part"]) if raw.get("part") else None
                self.receive(raw["from"], raw["text"], sms_id=raw["sms_id"], part=part)
            except (ValueError, KeyError, TypeError, AttributeError) as exc:
                log.warning("bỏ một tin SMS giả lập không hợp lệ (%s)", type(exc).__name__)
            path.unlink(missing_ok=True)
        return super().fetch(after)

    def send_text(self, to: str, text: str) -> None:
        super().send_text(to, text)
        self.outgoing.parent.mkdir(parents=True, exist_ok=True)
        with self.outgoing.open("a", encoding="utf-8") as file:
            file.write(json.dumps({"to": to, "text": text}) + "\n")


def spool_paths(folder: Path) -> tuple[Path, Path]:
    return folder / "den", folder / "di.jsonl"


def drop_sms(folder: Path, sender: str, text: str, *, sms_id: str, part: SmsPart | None = None) -> Path:
    """Đặt một tin đến cho máy chủ đọc; ghi nguyên tử để máy chủ không đọc phải nửa tệp."""
    check_synthetic(sender, text)
    incoming, _ = spool_paths(folder)
    incoming.mkdir(parents=True, exist_ok=True)
    path = incoming / f"{time.time_ns():020d}-{uuid.uuid4().hex[:6]}.json"
    body = {
        "sms_id": sms_id,
        "from": sender,
        "text": text,
        "part": [part.ref, part.number, part.total] if part else None,
    }
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(body, ensure_ascii=False), encoding="utf-8")
    os.replace(temporary, path)
    return path


def split_sms(text: str, total: int, ref: str) -> list[tuple[str, SmsPart | None]]:
    """Cắt một tin dài thành ``total`` phần như máy điện thoại."""
    if total <= 1:
        return [(text, None)]
    size = -(-len(text) // total)
    if size * (total - 1) >= len(text):
        raise ValueError(f"tin quá ngắn để cắt thành {total} phần")
    return [(text[i * size : (i + 1) * size], SmsPart(ref, i + 1, total)) for i in range(total)]
