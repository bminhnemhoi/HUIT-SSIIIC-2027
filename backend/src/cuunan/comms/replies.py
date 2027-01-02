"""Định tuyến trả lời ngắn bằng tín hiệu hỏi lại và biên nhận của người báo."""

from __future__ import annotations

import re
from dataclasses import dataclass, replace

# Nhập lúc chạy, không chỉ khi kiểm kiểu: kho SQLite dựng lược đồ Pydantic của ``CitizenReply`` từ chú thích kiểu.
from datetime import datetime, timedelta
from typing import TYPE_CHECKING, Literal

from cuunan.comms.feedback_templates import MAX_CHOICE_CODES, TICKET_CODE, render_feedback
from cuunan.domain.enums import Channel, IncidentState
from cuunan.domain.models import new_id
from cuunan.nlp.normalize import fold

if TYPE_CHECKING:
    from collections.abc import Callable

    from cuunan.domain.models import CitizenMessage

ReplyKind = Literal["an_toan", "con_nguy_hiem", "pin", "chon_ma"]
_PROMPT_TTL = timedelta(hours=24)
# Ngưỡng cờ "pin yếu" trên bàn trực [Mục tiêu]; Vai A duyệt 20% ngày 19/12/2026 (F16 research.md Q2).
LOW_BATTERY_PCT = 20
# "còn 15" không có "pin" hay "%" có thể là số người, nên không nhận
_BATTERY = re.compile(
    r"(?:pin\s*(?:con\s*)?)?(?P<pct>[0-9]{1,3})\s*(?:%|phan tram)?|con\s*(?P<left>[0-9]{1,3})\s*(?:%|phan tram)"
)
# So nguyên câu đã bỏ dấu. Thêm từ theo Q5 (F16 research.md R-14). "ok", "cảm ơn", "ổn rồi", "hổng sao" cố ý không nhận:
# không nói rõ người gặp nạn đã an toàn, nên đi tiếp như tin thường cho người trực đọc.
_SAFE = frozenset({"an toan", "da an toan", "an toan roi", "da an toan roi"})
_DANGER = frozenset(
    {
        "con",
        "da con",  # "dạ còn"
        "con nguy hiem",
        "con nguy hiem lam",
        "van con",
        "van con nguy hiem",
        "chua",
        "chua ai toi",
        "chua an toan",
        "chua het nguy hiem",
    }
)
# Một tiếng đệm cuối câu: "ạ", "nha", "nhé". Không có "hen", "nghe": bỏ dấu thì trùng "con [bị] hen", "con nghe"
_TAIL = re.compile(r"\s+(?:a|nha|nhe)$")


@dataclass(frozen=True, slots=True)
class ParsedReply:
    kind: ReplyKind
    battery_pct: int | None = None
    chosen_ticket: str | None = None


@dataclass(frozen=True, slots=True)
class ReplyPrompt:
    incident_id: str
    contact_ref: str
    ticket_code: str
    template_id: str
    sent_at: datetime

    def __post_init__(self) -> None:
        if self.sent_at.utcoffset() is None or not TICKET_CODE.fullmatch(self.ticket_code):
            raise ValueError("lần hỏi lại cần thời điểm có múi giờ và mã phiếu hợp lệ")


@dataclass(frozen=True, slots=True)
class CitizenReply:
    reply_id: str
    incident_id: str
    contact_ref: str
    kind: ReplyKind
    channel: Channel
    received_at: datetime
    battery_pct: int | None = None
    chosen_ticket: str | None = None


@dataclass(frozen=True, slots=True)
class LastSeen:
    """ "Lần cuối thấy" của một sự vụ (F16 data-model mục 2.5): một dòng mỗi sự vụ, tin mới hơn thì ghi đè. Bàn trực chỉ
    đọc; xếp mức (F11) không đọc nên mức ưu tiên không đổi (AC-F16-21)."""

    incident_id: str
    at: datetime
    battery_pct: int
    source: Literal["tra_loi_pin"] = "tra_loi_pin"


def last_seen_view(seen: LastSeen | None) -> dict[str, object] | None:
    """Trường chỉ đọc ``last_seen`` của giao diện sự vụ; cờ "pin yếu" tính lúc dựng, không lưu (research.md R-08)."""
    if seen is None:
        return None
    return {
        "at": seen.at.isoformat(),
        "battery_pct": seen.battery_pct,
        "low_battery": seen.battery_pct <= LOW_BATTERY_PCT,
        "source": seen.source,
    }


@dataclass(frozen=True, slots=True)
class RouteResult:
    kind: Literal["ROUTED", "ASKED_TO_CHOOSE", "NOT_A_REPLY"]
    incident_id: str | None = None
    reply_id: str | None = None
    ticket_codes: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class PendingChoice:
    reply: ParsedReply
    tickets: dict[str, str]
    asked_at: datetime


_NOT_A_REPLY = RouteResult("NOT_A_REPLY")


class ReplyRouter:
    """Giữ trạng thái trong phiên. Cổng tiếp nhận phối hợp các thao tác dưới khóa kho.

    send_choice kiểm chính sách và trả True khi đã xếp tin. apply_reply giao
    thay đổi sự vụ cho supervisor và hàng duyệt, theo trạng thái lúc xử lý.
    """

    def __init__(
        self,
        *,
        state_for: Callable[[str], IncidentState | None],
        apply_reply: Callable[[CitizenReply], None],
        send_choice: Callable[[CitizenMessage], bool],
    ) -> None:
        self._state_for = state_for
        self._apply_reply = apply_reply
        self._send_choice = send_choice
        self._prompts: dict[tuple[str, str], ReplyPrompt] = {}
        self._choices: dict[tuple[str, Channel], PendingChoice] = {}
        self.citizen_replies: dict[str, CitizenReply] = {}
        self.last_seen: dict[str, LastSeen] = {}

    def parse(self, text: str) -> ParsedReply | None:
        if len(text) > 40:
            return None
        # Giữ dấu "?": "an toàn không?" là câu hỏi
        normalized = _TAIL.sub("", " ".join(fold(text).split()).rstrip(" .,!"))
        if normalized in _SAFE:
            return ParsedReply("an_toan")
        if normalized in _DANGER:
            return ParsedReply("con_nguy_hiem")
        if match := _BATTERY.fullmatch(normalized):
            pct = int(match["pct"] or match["left"])
            return ParsedReply("pin", battery_pct=pct) if pct <= 100 else None
        code = text.strip().upper()
        if TICKET_CODE.fullmatch(code):
            return ParsedReply("chon_ma", chosen_ticket=code)
        return None

    def record_prompt(self, prompt: ReplyPrompt) -> None:
        # Theo mã phiếu, không theo sự vụ: một số báo hai nhà, gộp nhầm rồi tách, thì mỗi lần hỏi về lại đúng nhà
        key = (prompt.contact_ref, prompt.ticket_code)
        previous = self._prompts.get(key)
        if previous is None or previous.sent_at <= prompt.sent_at:
            self._prompts[key] = prompt

    def move(self, src: str, dst: str, ticket: str | None = None) -> None:
        """Người trực gộp hay tách sự vụ: lần hỏi đã gửi theo người báo sang sự vụ mới, để câu trả lời ngắn không thành
        tin kêu cứu mới hay ghi nhầm nhà. ``ticket``: chỉ lần hỏi mang mã phiếu của tin vừa tách; ``None``: mọi lần hỏi."""
        for key, prompt in self._prompts.items():
            if prompt.incident_id == src and ticket in (None, prompt.ticket_code):
                self._prompts[key] = replace(prompt, incident_id=dst)
        for choice in self._choices.values():
            for code, incident_id in choice.tickets.items():
                if incident_id == src and ticket in (None, code):
                    choice.tickets[code] = dst

    def try_route(self, *, text: str, contact_ref: str | None, channel: Channel, at: datetime) -> RouteResult:
        parsed = self.parse(text)
        if parsed is None or not contact_ref or at.utcoffset() is None:
            return _NOT_A_REPLY

        cutoff = at - _PROMPT_TTL
        self._prompts = {key: prompt for key, prompt in self._prompts.items() if prompt.sent_at >= cutoff}
        self._choices = {key: choice for key, choice in self._choices.items() if choice.asked_at >= cutoff}
        latest: dict[str, ReplyPrompt] = {}  # mỗi sự vụ một lần hỏi, lần mới nhất
        for prompt in self._prompts.values():
            if prompt.contact_ref != contact_ref or prompt.sent_at > at:
                continue
            if self._state_for(prompt.incident_id) not in {
                None,
                IncidentState.RESOLVED,
                IncidentState.REJECTED,
            }:
                previous = latest.get(prompt.incident_id)
                if previous is None or previous.sent_at <= prompt.sent_at:
                    latest[prompt.incident_id] = prompt
        candidates = {prompt.ticket_code: prompt.incident_id for prompt in latest.values()}

        key = (contact_ref, channel)
        if parsed.kind == "chon_ma":
            choice = self._choices.get(key)
            code = parsed.chosen_ticket
            if choice is None or choice.asked_at > at or code is None or code not in choice.tickets:
                return _NOT_A_REPLY
            incident_id = choice.tickets[code]
            if incident_id not in candidates.values():
                return _NOT_A_REPLY
            reply = self._record(choice.reply, incident_id, contact_ref, channel, at)
            selected = self._make_reply(parsed, incident_id, contact_ref, channel, at)
            self.citizen_replies[selected.reply_id] = selected
            del self._choices[key]
            return RouteResult("ROUTED", incident_id, reply.reply_id)
        if not candidates:
            return _NOT_A_REPLY
        if len(candidates) > 1:
            codes = tuple(sorted(candidates))[:MAX_CHOICE_CODES]
            message = render_feedback(
                "CHON_MA", ticket=codes[0], channel=channel, contact_ref=contact_ref, ticket_codes=codes
            )
            if not self._send_choice(message):
                raise RuntimeError("chưa xếp được tin hỏi chọn mã phiếu")
            self._choices[key] = PendingChoice(parsed, candidates, at)
            return RouteResult("ASKED_TO_CHOOSE", ticket_codes=codes)

        (incident_id,) = candidates.values()
        reply = self._record(parsed, incident_id, contact_ref, channel, at)
        self._choices.pop(key, None)
        return RouteResult("ROUTED", incident_id, reply.reply_id)

    def _record(
        self, parsed: ParsedReply, incident_id: str, contact_ref: str, channel: Channel, at: datetime
    ) -> CitizenReply:
        reply = self._make_reply(parsed, incident_id, contact_ref, channel, at)
        if parsed.battery_pct is not None:
            previous = self.last_seen.get(incident_id)
            if previous is None or previous.at <= at:
                self.last_seen[incident_id] = LastSeen(incident_id, at, parsed.battery_pct)
                self._apply_reply(reply)  # bên gọi báo bàn trực; không đổi trạng thái hay mức ưu tiên
        else:  # mọi trạng thái còn mở: lời "còn nguy hiểm" phải tới bàn trực như nút trên trang tra cứu
            self._apply_reply(reply)
        self.citizen_replies[reply.reply_id] = reply
        return reply

    @staticmethod
    def _make_reply(
        parsed: ParsedReply, incident_id: str, contact_ref: str, channel: Channel, at: datetime
    ) -> CitizenReply:
        return CitizenReply(
            reply_id=new_id("reply"),
            incident_id=incident_id,
            contact_ref=contact_ref,
            kind=parsed.kind,
            channel=channel,
            received_at=at,
            battery_pct=parsed.battery_pct,
            chosen_ticket=parsed.chosen_ticket,
        )
