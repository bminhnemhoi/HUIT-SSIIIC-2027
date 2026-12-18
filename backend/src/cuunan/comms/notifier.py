"""Chuẩn bị tin cho lần chuyển trạng thái cuối, theo biên nhận từng người báo."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from typing import TYPE_CHECKING, Literal

from cuunan.comms.feedback_templates import render_feedback
from cuunan.comms.templates import render
from cuunan.domain.enums import Channel
from cuunan.domain.enums import IncidentState as S
from cuunan.domain.models import new_id

if TYPE_CHECKING:
    from collections.abc import Callable, Iterable
    from datetime import datetime

    from cuunan.domain.models import CitizenMessage, Incident

STATUS_TEMPLATES = {
    S.ASSIGNED: "DA_GIAO_DOI",
    S.EN_ROUTE: "DOI_DANG_DEN",
    S.CONFIRMED: "DA_XAC_MINH",
    S.BLOCKED: "PHAN_CONG_LAI",
    S.STALE: "CON_NGUY_HIEM",
    S.RESOLVED: "XAC_NHAN_AN_TOAN",
}


@dataclass(frozen=True, slots=True)
class Recipient:
    contact_ref: str | None
    ticket_code: str
    channel: Channel


@dataclass(frozen=True, slots=True)
class OutboundItem:
    item_id: str
    idempotency_key: str
    message: CitizenMessage
    status: Literal["cho_gui", "da_gui"]
    next_attempt_at: datetime
    attempts: int = 0
    fallback_used: bool = False


class CitizenNotifier:
    """Xếp tin qua cổng chính sách. Hàm enqueue chèn nguyên tử theo idempotency_key."""

    def __init__(
        self,
        *,
        recipients_for: Callable[[str], Iterable[Recipient]],
        authorize: Callable[[CitizenMessage], bool],
        enqueue: Callable[[OutboundItem], bool],
        clock: Callable[[], datetime],
    ) -> None:
        self._recipients_for = recipients_for
        self._authorize = authorize
        self._enqueue = enqueue
        self._clock = clock

    def on_transition(
        self, inc: Incident, prev: S, to: S, seq: int | str, *, eta_minutes: int | None = None
    ) -> list[OutboundItem]:
        """``seq``: định danh của lần chuyển (số thứ tự bản ghi ``STATE:``, hoặc khóa ổn định của bước có thể chạy lại),
        nằm trong khóa chống lặp của từng tin."""
        if prev == to or (to == S.CONFIRMED and not inc.has_successful_callback):
            return []
        template = STATUS_TEMPLATES.get(to)
        # Đội báo không tiếp cận được đi liền EN_ROUTE → BLOCKED → TRIAGED.
        if prev == S.EN_ROUTE and to == S.TRIAGED:
            template = STATUS_TEMPLATES[S.BLOCKED]
        if template is None:
            return []

        queued: list[OutboundItem] = []
        now = self._clock()
        for recipient in self._recipients_for(inc.incident_id):
            ticket = recipient.ticket_code
            channel = recipient.channel
            contact = recipient.contact_ref
            if to == S.EN_ROUTE and eta_minutes is not None:
                message = render_feedback(
                    "DOI_DANG_DEN_ETA",
                    ticket=ticket,
                    channel=channel,
                    contact_ref=contact,
                    state=to,
                    eta_minutes=eta_minutes,
                )
            elif template in {"DA_GIAO_DOI", "DA_XAC_MINH", "PHAN_CONG_LAI"}:
                message = render_feedback(template, ticket=ticket, channel=channel, contact_ref=contact)
            else:
                message = render(template, ticket=ticket, channel=channel, contact_ref=contact)

            # Khóa ổn định qua việc bộ điều phối tính lại ETA. Khi thiếu khóa liên lạc, phân biệt bằng mã phiếu.
            identity = (contact, ticket if contact is None else None)
            parts = json.dumps([identity, inc.incident_id, template, seq], separators=(",", ":"))
            key = hashlib.sha256(parts.encode()).hexdigest()
            if not self._authorize(message):
                continue
            item = OutboundItem(
                item_id=new_id("out"),
                idempotency_key=key,
                message=message,
                status="da_gui" if channel == Channel.REPLAY else "cho_gui",
                next_attempt_at=now,
            )
            if self._enqueue(item):
                queued.append(item)
        return queued
