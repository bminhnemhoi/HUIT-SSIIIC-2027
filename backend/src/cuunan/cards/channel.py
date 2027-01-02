"""Kênh nhắn tin của đội (F15 T024, contracts/task-card-api.md mục 5): gửi thẻ, báo thu hồi, nhận nút bấm.

Mặc định là bản mô phỏng: không gửi đi đâu, bàn trực hiện nhãn "mô phỏng". Bộ nối kênh thật (T025) cài cùng cổng
``TeamChannel``. Kênh hỏng không ảnh hưởng điều động: thẻ vẫn xem được trên trang hiện trường, và cờ
``channel_delivered`` của thẻ cho bàn trực biết đội chưa nhận tin mới nhất.
"""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field, replace
from datetime import datetime, timedelta
from typing import Literal, Protocol

from cuunan.cards.builder import TaskCard
from cuunan.dispatch.handover import HAZARD_VI, VULNERABLE_VI
from cuunan.domain.enums import TeamActionStatus, TeamMode
from cuunan.domain.models import DRILL_LINE_VI

ASK_THE_WAY_VI = "Gọi bàn trực để hỏi đường."  # web: ``field-view.tsx``
MAX_TRIES = 3
RETRY_AFTER = timedelta(seconds=30)  # [Mục tiêu] contracts/task-card-api.md mục 5
ACTIONS: tuple[TeamActionStatus, ...] = ("nhan", "da_toi", "da_an_toan", "khong_tiep_can")
MODE_VI: dict[TeamMode, str] = {
    TeamMode.DUONG_BO: "đường bộ",
    TeamMode.CA_NO: "ca nô",
    TeamMode.DI_BO: "đi bộ",
}


@dataclass(frozen=True, slots=True)
class DeliveryResult:
    delivered: bool
    simulated: bool
    error: str | None = None


@dataclass(frozen=True, slots=True)
class TeamLink:
    """Tài khoản nhắn tin đã liên kết với một đội trưởng."""

    user_id: str
    team_id: str


@dataclass(frozen=True, slots=True)
class TeamMessage:
    card_id: str
    team_id: str
    version: int
    kind: Literal["the", "thu_hoi"]
    text_vi: str
    actions: tuple[TeamActionStatus, ...]


class TeamChannel(Protocol):
    """``simulated``: bản giả lập, không gửi đi đâu. Hàm gửi có thể ném lỗi: bên gọi tính là chưa gửi được."""

    simulated: bool

    def send_card(self, card: TaskCard) -> DeliveryResult: ...

    def revoke_card(self, card: TaskCard) -> DeliveryResult: ...

    def link(self, sender_ref: str) -> TeamLink | None: ...


def card_message(card: TaskCard) -> str:
    """Nội dung thẻ gửi qua kênh. Không có số điện thoại và không có chữ địa chỉ thô của người dân."""
    banner = [DRILL_LINE_VI] if card.drill else []  # FR-014: dòng đầu, kể cả khi đổi hay thu hồi
    if card.status == "thu_hoi":
        text = f"THU HỒI nhiệm vụ {card.ticket_code}: {card.revoked_reason}. Không đi tới địa điểm này nữa."
        return "\n".join([*banner, text])
    head = "CẬP NHẬT nhiệm vụ" if card.version > 1 else "NHIỆM VỤ"
    lines = [f"{head} {card.ticket_code} · {card.priority or 'chưa xếp mức'} · {MODE_VI[card.mode]}"]
    if card.lat is not None and card.lon is not None:
        lines.append(f"Vị trí: {card.lat:.5f}, {card.lon:.5f} · Plus Code {card.plus_code}")
    else:
        lines.append("Chưa có tọa độ. Gọi bàn trực trước khi đi.")
    if card.place_note_vi:
        lines.append(f"LƯU Ý: {card.place_note_vi} {ASK_THE_WAY_VI}")
    if card.address_new:
        lines.append(
            f"Địa chỉ: {card.address_new}" + (f" (cũ: {card.address_old})" if card.address_old else "")
        )
    people = f"{card.people_count} người" if card.people_count else "chưa rõ số người"
    if card.vulnerable:
        people += ", có " + ", ".join(VULNERABLE_VI[v] for v in card.vulnerable)
    lines.append(f"Cần cứu: {people}")
    if card.hazards:
        lines.append("Nguy hiểm: " + ", ".join(HAZARD_VI[h] for h in card.hazards))
    contact = "có số liên lạc" if card.has_contact else "không có số liên lạc"
    lines.append(f"Xem thẻ: /doi ({contact})")
    return "\n".join([*banner, *lines])


@dataclass
class SimulatedTeamChannel:
    """Bản mô phỏng: giữ các tin gần nhất trong bộ nhớ. ``available=False`` giả lập kênh hỏng."""

    links: dict[str, TeamLink] = field(default_factory=dict)
    available: bool = True
    simulated: bool = True
    tries: int = 0
    sent: deque[TeamMessage] = field(default_factory=lambda: deque(maxlen=200))

    def _send(self, card: TaskCard, kind: Literal["the", "thu_hoi"]) -> DeliveryResult:
        self.tries += 1
        if not self.available:
            return DeliveryResult(delivered=False, simulated=True, error="kenh_khong_kha_dung")
        actions = ACTIONS if kind == "the" else ()
        self.sent.append(
            TeamMessage(card.card_id, card.team_id, card.version, kind, card_message(card), actions)
        )
        return DeliveryResult(delivered=True, simulated=True)

    def send_card(self, card: TaskCard) -> DeliveryResult:
        return self._send(card, "the")

    def revoke_card(self, card: TaskCard) -> DeliveryResult:
        return self._send(card, "thu_hoi")

    def link(self, sender_ref: str) -> TeamLink | None:
        return self.links.get(sender_ref)


@dataclass(frozen=True, slots=True)
class CardJob:
    """Một tin chờ gửi: phiên bản của thẻ, số lượt đã bắt đầu, giờ được thử tiếp."""

    card_id: str
    version: int
    next_at: datetime
    tries: int = 0

    def started(self, now: datetime) -> CardJob:
        """Bắt đầu một lượt: chưa tới lượt sau thì không luồng nào lấy lại tin này."""
        return replace(self, tries=self.tries + 1, next_at=now + RETRY_AFTER)

    def due(self, now: datetime) -> bool:
        """Đã tới lượt. Còn phải chờ lâu hơn cả quãng đã hẹn là đồng hồ máy vừa bị chỉnh lùi: gửi ngay."""
        return self.next_at <= now or self.next_at - now > RETRY_AFTER

    @property
    def last(self) -> bool:
        return self.tries >= MAX_TRIES


def deliver(channel: TeamChannel, card: TaskCard) -> DeliveryResult:
    """Gọi kênh; lỗi của bộ nối tính là chưa gửi được (chỉ giữ tên lớp lỗi, vì thông điệp có thể mang dữ liệu)."""
    try:
        return channel.revoke_card(card) if card.status == "thu_hoi" else channel.send_card(card)
    except Exception as exc:
        return DeliveryResult(delivered=False, simulated=channel.simulated, error=type(exc).__name__)
