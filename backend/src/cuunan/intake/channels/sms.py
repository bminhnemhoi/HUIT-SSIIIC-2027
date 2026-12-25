"""Bộ nối SMS (F05 T031; contracts/channel-adapter.md, F16 research R-06; F30 US4).

Tin vào thành ``ChannelUpdate`` kênh ``sms`` qua cùng cổng. Tin ra là bản SMS viết sẵn của mẫu đã duyệt (không dấu, tối đa
160 ký tự); mẫu không có bản SMS thì không gửi. SMS đi qua sóng di động của máy trực, không cần Internet, nên vẫn nhận và
gửi khi chế độ OFFLINE. Chưa có cổng SMS thật: ``fake_sms.py`` là bản giả lập.

Tin dài bị nhà mạng cắt thành nhiều phần; ``PartJoiner`` ghép lại, thiếu phần quá 2 phút thì phần đã có vào cổng.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import timedelta
from typing import TYPE_CHECKING, Protocol

from cuunan.comms.templates import SMS_MAX
from cuunan.domain.enums import Channel
from cuunan.intake.channels.base import ChannelUpdate

if TYPE_CHECKING:
    from datetime import datetime

    from cuunan.comms.outbound import OutboundItem, SendOutcome

PART_WAIT = timedelta(minutes=2)  # [Mục tiêu] F30 T046
MISSING = "[...]"  # chỗ của phần chưa tới, để không dính hai đoạn rời nhau thành một câu khác nghĩa


@dataclass(frozen=True, slots=True)
class SmsPart:
    """Một phần của tin dài: ``ref`` do máy gửi đặt chung cho cả tin, ``number`` từ 1 tới ``total``."""

    ref: str
    number: int
    total: int


@dataclass(slots=True)
class _Pieces:
    since: datetime
    texts: dict[int, tuple[str, str]] = field(default_factory=dict)  # số phần → (mã tin, chữ)


class PartJoiner:
    """Ghép các phần của tin dài. Trả ``(mã tin, số người gửi, chữ)`` khi đủ phần hoặc hết giờ chờ."""

    def __init__(self) -> None:
        self._open: dict[tuple[str, str, int], _Pieces] = {}
        self._used: set[str] = set()  # mã các phần đã thành tin: nhà mạng giao lại thì bỏ qua

    def add(
        self, sms_id: str, sender: str, text: str, part: SmsPart, at: datetime
    ) -> tuple[str, str, str] | None:
        if sms_id in self._used:
            return None
        key = (sender, part.ref, part.total)
        pieces = self._open.setdefault(key, _Pieces(at))
        pieces.texts[part.number] = (sms_id, text)
        return self._join(key) if len(pieces.texts) == part.total else None

    def overdue(self, now: datetime) -> list[tuple[str, str, str]]:
        late = [key for key, pieces in self._open.items() if now - pieces.since > PART_WAIT]
        return [self._join(key) for key in late]

    def _join(self, key: tuple[str, str, int]) -> tuple[str, str, str]:
        sender, _, total = key
        texts = self._open.pop(key).texts
        ids = [texts[n][0] for n in sorted(texts)]
        self._used.update(ids)
        out: list[str] = []
        for n in range(1, total + 1):
            if n in texts:
                out.append(texts[n][1])
            elif n == 1 or n - 1 in texts:
                out.append(f" {MISSING} ")
        # Mã gồm mã của mọi phần có mặt: tin đủ phần tới sau một bản thiếu là tin khác, không bị coi là bản giao lại
        return "+".join(ids), sender, " ".join("".join(out).split())


class InboundSms(Protocol):
    """``sms_id`` là mã tin của nhà mạng, giữ nguyên khi giao lại; ``position`` là chỗ của lần giao này trong hộp tin."""

    @property
    def sms_id(self) -> str: ...

    @property
    def position(self) -> str: ...

    @property
    def sender(self) -> str: ...

    @property
    def text(self) -> str: ...


class SmsClient(Protocol):
    """Cổng SMS (modem GSM hay nhà cung cấp). Lỗi mạng ném ``ConnectionError``; cổng từ chối tin ném ``ValueError``."""

    simulated: bool

    def fetch(self, after: str | None) -> list[InboundSms]:
        """Các tin nằm sau chỗ ``after``; chỗ không còn trong hộp tin thì trả từ đầu."""
        ...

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
            ChannelUpdate(
                channel=Channel.SMS,
                update_id=sms.sms_id,
                text=sms.text,
                sender_contact=sms.sender,
                cursor=sms.position,
            )
            for sms in self._client.fetch(after)
            if sms.text.strip()
        ]

    def send(self, item: OutboundItem, recipient: str) -> SendOutcome:
        """Tin không có bản SMS, còn dấu hay quá 160 ký tự bị chặn ở đây, trước khi gọi nhà cung cấp (F30 T049)."""
        if item.sms is None or not item.sms.isascii() or len(item.sms) > SMS_MAX:
            return "loi_han"
        try:
            self._client.send_text(recipient, item.sms)
        except ConnectionError:
            return "loi_tam"
        except ValueError:
            return "loi_han"
        return "da_gui"
