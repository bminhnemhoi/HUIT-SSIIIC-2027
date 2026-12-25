"""Thu hồi lệnh giao đội (F01 T058, F34 T062; Vai A quyết 24/12/2026).

Người chỉ huy, có lý do, rút lệnh của đội chưa bấm Nhận: ``ASSIGNED → TRIAGED``. Sự vụ giữ nguyên mức và về hàng chờ điều
động, đội chính và các đội hỗ trợ được nhả, thẻ bị thu hồi, người báo nhận tin "đang phân công lại". Đội chính chưa được đề
xuất lại cho sự vụ này tới khi có tin của đội (``service/team_contact.py``). Máy không bao giờ tự thu hồi.

Đội đã bấm Nhận thì đang trên đường: rút lệnh lúc đó có thể bỏ người gặp nạn giữa chừng, nên chỉ có đường "không tiếp cận
được" của ``team_update``, chỉ huy cũng bấm được sau khi gọi đội.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

from cuunan.cards.builder import TaskCard
from cuunan.cards.channel import CardJob
from cuunan.domain.enums import IncidentState as S
from cuunan.domain.models import Incident, Team
from cuunan.domain.state_machine import Actor, TransitionError
from cuunan.nlp.normalize import strip_invisible

if TYPE_CHECKING:
    from cuunan.service.center import CommandCenter

log = logging.getLogger(__name__)

RECALL_OP = "incident.recall"
CARD_RECALLED_VI = "chỉ huy thu hồi lệnh"
REASON_VI = "Cần ghi lý do để thu hồi lệnh giao đội."
ON_THE_WAY_VI = (
    "Đội đã bấm Nhận nên không thu hồi được lệnh. Gọi đội; nếu đội không tới được thì bấm “Không tiếp cận được” trên "
    "thẻ của đội, kèm lý do."
)
NO_ORDER_VI = "Sự vụ này không có lệnh giao đội nào đang chờ đội nhận."
OTHER_TEAM_VI = "Sự vụ đã chuyển sang đội khác sau khi màn hình này mở. Xem lại rồi thu hồi."


@dataclass(frozen=True, slots=True)
class _Before:
    """Những gì một lần thu hồi sửa trong kho."""

    incident: Incident
    teams: dict[str, Team]
    card: TaskCard | None
    job: CardJob | None
    overdue_sent: bool
    outbox: int
    outbound: frozenset[str]


class RecallService:
    def __init__(self, center: CommandCenter) -> None:
        self._c = center

    # ------------------------------------------------------------------ thu hồi lệnh
    def recall(
        self, incident_id: str, reason: str, actor: Actor, *, team_id: str | None = None
    ) -> dict[str, Any]:
        """``team_id``: đội người chỉ huy đang nhìn thấy; sự vụ đã sang đội khác thì từ chối, không rút nhầm lệnh mới."""
        c = self._c
        with c.store.lock:
            inc = c.incident(incident_id)
            c.check_role(RECALL_OP, actor, incident_id, "thu hồi lệnh giao đội")
            reason = strip_invisible(reason).strip()
            if not reason:
                raise ValueError(REASON_VI)
            if inc.state != S.ASSIGNED:
                raise TransitionError(ON_THE_WAY_VI if inc.state == S.EN_ROUTE else NO_ORDER_VI)
            if team_id is not None and team_id != inc.assigned_team_id:
                raise TransitionError(OTHER_TEAM_VI)
            team = inc.assigned_team_id
            assert team is not None  # mọi sự vụ ở ASSIGNED đều có đội (``apply_plan_decision``)
            before = self._remember(inc)
            try:
                c._walk(inc, [S.TRIAGED], actor, reason)
                inc.assigned_team_id = None
                inc.support_team_ids = []
                inc.arrived_at = None
                for released in before.teams:
                    c.free_team(released)
                c.team_contact.hold_off(team, incident_id)
                c._emit(inc, actor, CARD_RECALLED_VI)
            except Exception:
                self._undo(before)
                raise
            return c._view(inc, detail=True, viewer=actor.actor_id)

    def _remember(self, inc: Incident) -> _Before:
        store = self._c.store
        on_it = [t for t in (inc.assigned_team_id, *inc.support_team_ids) if t is not None]
        card = store.cards.get(store.active_card_ids.get(inc.incident_id, ""))
        return _Before(
            incident=inc.model_copy(deep=True),
            teams={t: store.teams[t] for t in on_it if t in store.teams},
            card=card,
            job=self._c._card_jobs.get(card.card_id) if card is not None else None,
            overdue_sent=inc.incident_id in store.alerts_sent,
            outbox=len(store.outbox),
            outbound=frozenset(i.idempotency_key for i in store.outbound.items()),
        )

    def _undo(self, before: _Before) -> None:
        """Bước giữa chừng lỗi (đĩa đầy): trả kho về lúc lệnh còn hiệu lực, như ``plan_undo``. Nhật ký vẫn còn các bước
        vừa bỏ, nên sự vụ vào hàng cần người xem. Lần chuyển trạng thái chính nó lỗi thì chưa có gì đổi."""
        c, store, iid = self._c, self._c.store, before.incident.incident_id
        if store.incidents[iid].state == before.incident.state:
            return
        store.incidents[iid] = before.incident
        if before.incident.assigned_team_id is not None:
            c.team_contact.cancel_hold(before.incident.assigned_team_id, iid)
        store.teams.update(before.teams)
        if before.card is not None:
            card_id = before.card.card_id
            store.cards[card_id] = before.card
            store.active_card_ids[iid] = card_id
            c._card_jobs.pop(card_id, None)
            if before.job is not None:
                c._card_jobs[card_id] = before.job
        if before.overdue_sent:
            store.alerts_sent.add(iid)
        del store.outbox[before.outbox :]
        for key in set(store.outbound.rows) - before.outbound:
            del store.outbound.rows[key]
        c._emit(before.incident)
        try:
            c.needs_review.flag_checkpoint(before.incident)
        except Exception as exc:
            log.error("chưa đưa được sự vụ %s vào hàng cần người xem (%s)", iid, type(exc).__name__)
