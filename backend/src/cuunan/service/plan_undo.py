"""Trả một phương án về lúc chưa duyệt khi bước áp dụng lỗi giữa chừng (F03 FR-011).

Áp dụng một phương án là nhiều lần ghi: từng sự vụ, từng đội, phương án, từng thẻ, mỗi lần một bản ghi nhật ký. Một lần ghi
hỏng (đĩa đầy) mà để nguyên thì sự vụ "đã có đội" nhưng không đội nào có thẻ, và phương án không duyệt lại được. Tiến trình
tắt ngang ở đúng chỗ đó thì kho về trước thao tác và người trực được báo (``service/durable.py``); ở đây làm như vậy.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import TYPE_CHECKING

from cuunan.domain.models import DispatchPlan, Incident, Team
from cuunan.service.plan_version import ProposedPlan

if TYPE_CHECKING:
    from cuunan.service.center import CommandCenter

log = logging.getLogger(__name__)


@dataclass(frozen=True, slots=True)
class BeforeDecision:
    plan: DispatchPlan
    incidents: dict[str, Incident]
    teams: dict[str, Team]
    held: dict[str, str] | None
    proposed: ProposedPlan | None
    cards: frozenset[str]
    active_cards: dict[str, str]
    outbox: int
    outbound: frozenset[str]


def remember(c: CommandCenter, plan: DispatchPlan) -> BeforeDecision:
    """(Dưới khóa kho) Chép những gì ``apply_plan_decision`` sẽ sửa."""
    store = c.store
    ids = [a.incident_id for a in plan.assignments]
    return BeforeDecision(
        plan=plan,
        incidents={i: store.incidents[i].model_copy(deep=True) for i in ids if i in store.incidents},
        teams=dict(store.teams),
        held=c._held_teams.get(plan.plan_id),
        proposed=c._proposed.get(plan.plan_id),
        cards=frozenset(store.cards),
        active_cards=dict(store.active_card_ids),
        outbox=len(store.outbox),
        outbound=frozenset(i.idempotency_key for i in store.outbound.items()),
    )


def undo_half_applied(c: CommandCenter, before: BeforeDecision) -> None:
    """(Dưới khóa kho, chưa nhả từ ``remember``) Không làm gì khi phương án đã áp dụng xong và chỉ bước sau đó lỗi."""
    store, plan_id = c.store, before.plan.plan_id
    now = store.incidents
    changed = [i for i, old in before.incidents.items() if now[i].state != old.state]
    has_card = all(i in store.active_card_ids for i in changed if now[i].assigned_team_id is not None)
    if store.plans[plan_id].status != "DE_XUAT" and has_card:
        return
    store.plans[plan_id] = before.plan
    store.teams.update(before.teams)
    if before.held is not None:
        c._held_teams[plan_id] = before.held
    if before.proposed is not None:
        c._proposed[plan_id] = before.proposed
    for card_id in set(store.cards) - before.cards:
        del store.cards[card_id]
    store.active_card_ids.clear()
    store.active_card_ids.update(before.active_cards)
    del store.outbox[before.outbox :]
    for key in set(store.outbound.rows) - before.outbound:
        del store.outbound.rows[key]
    for incident_id in changed:
        store.incidents[incident_id] = inc = before.incidents[incident_id]
        c._emit(inc)
        try:  # nhật ký vẫn còn các bước vừa bỏ: người trực phải biết để đối chiếu
            c.needs_review.flag_checkpoint(inc)
        except Exception as exc:
            log.error("chưa đưa được sự vụ %s vào hàng cần người xem (%s)", incident_id, type(exc).__name__)
