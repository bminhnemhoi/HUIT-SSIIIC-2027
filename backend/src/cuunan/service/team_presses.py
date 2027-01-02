"""Nút bấm của đội tới muộn hoặc được gửi lại (F29 AC-F29-02, AC-F29-07; phần làm được trước ứng dụng hiện trường).

- **Báo muộn**: lệnh của đội đã bị rút mà đội còn bấm nút (mất sóng, chưa đọc tin thu hồi). Lần bấm không chạm vào sự vụ:
  không đóng, không đổi đội. Nó được giữ lại, hiện cho bàn trực, và đội được trả lời là lệnh không còn của đội.
- **Gửi lại**: cùng ``client_action_id`` thì cùng câu trả lời và một bản ghi nhật ký, kể cả sau khi máy chủ khởi động lại.
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Callable
from datetime import datetime
from typing import TYPE_CHECKING, Any

from pydantic import AwareDatetime

from cuunan.auth.permissions import is_allowed
from cuunan.cards.builder import TaskCard
from cuunan.domain.enums import Role, TeamActionStatus
from cuunan.domain.models import Incident, Strict, new_id
from cuunan.domain.state_machine import Actor
from cuunan.ledger.redact import redact_free_text

if TYPE_CHECKING:
    from cuunan.service.center import CommandCenter

ALERT_KIND = "DOI_BAO_MUON"
STATUS_VI: dict[TeamActionStatus, str] = {
    "nhan": "Nhận",
    "da_toi": "Đã tới",
    "da_an_toan": "Đã an toàn",
    "khong_tiep_can": "Không tiếp cận được",
}
LATE_VI = 'Lệnh này không còn của đội. Bàn trực đã nhận được lần bấm "{status}" và sẽ liên hệ; đội chờ bàn trực gọi.'
ALERT_VI = 'Đội {team} bấm "{status}" cho lệnh đã rút. Sự vụ không đổi. Gọi đội này trước khi quyết định bước tiếp theo.'
# Lần bấm đã áp dụng được giữ chừng này mục gần nhất; mỗi mục là một mã băm và một mốc giờ
APPLIED_KEPT = 2000


class LateReport(Strict):
    report_id: str
    incident_id: str
    card_id: str
    team_id: str
    actor_id: str
    status: TeamActionStatus
    at: AwareDatetime
    note: str = ""  # đã che số điện thoại; xóa theo hạn của sự vụ (``service/retention.py``)


class TeamPressService:
    def __init__(self, center: CommandCenter) -> None:
        self._c = center
        self._late: dict[str, LateReport] = {}
        self._applied: dict[str, datetime] = {}  # mã băm của lần bấm đã áp dụng → lúc áp dụng

    def attach(self, keep: Callable[..., None]) -> None:
        keep("team_late_reports", LateReport, lambda: self._late, self._late.update)
        keep("team_applied", datetime, lambda: self._applied, self._applied.update)

    # ------------------------------------------------------------------ gửi lại
    def remember(
        self, inc_id: str, team_id: str, status: TeamActionStatus, actor: Actor, action_id: str
    ) -> None:
        self._applied[_key(inc_id, team_id, status, actor, action_id)] = self._c.now()
        while len(self._applied) > APPLIED_KEPT:
            del self._applied[min(self._applied, key=self._applied.__getitem__)]

    def answered(
        self, inc: Incident, team_id: str, status: TeamActionStatus, actor: Actor, action_id: str | None
    ) -> dict[str, Any] | None:
        """Câu trả lời cho một lần bấm đã áp dụng, hoặc ``None``. Sự vụ không còn trong phạm vi của người bấm (đội vừa báo
        không tiếp cận được) thì chỉ xác nhận là đã ghi, không kèm số liệu mới của sự vụ."""
        if action_id is None or not is_allowed("team.update", actor):
            return None
        if _key(inc.incident_id, team_id, status, actor, action_id) not in self._applied:
            return None
        if self._c.sees(actor, inc.incident_id):
            return self._c._view(inc, detail=True, viewer=actor.actor_id)
        return {"incident_id": inc.incident_id, "ticket_code": inc.ticket_code, "state": inc.state.value}

    # ------------------------------------------------------------------ báo muộn
    def refuse_late(
        self, inc: Incident, team_id: str, status: TeamActionStatus, actor: Actor, note: str
    ) -> None:
        """(Dưới khóa kho) Đội bấm nút cho lệnh đã rút: giữ lại, báo bàn trực, rồi ném lỗi trả lời đội. Không phải báo muộn
        thì không làm gì. Bấm lại đúng nút đó không ghi thêm."""
        c = self._c
        if actor.role != Role.DOI_TRUONG or not is_allowed("team.update", actor):
            return
        if (c._team_of(actor) or team_id) != team_id:
            return
        card = self._withdrawn(inc, team_id, status)
        if card is None:
            return
        c.team_contact.heard(team_id, "nut_bam")
        said = redact_free_text(note.strip())
        if not any(
            (r.card_id, r.status, r.note) == (card.card_id, status, said) for r in self._late.values()
        ):
            self._keep(inc, card, status, actor, said)
        from cuunan.service.center import TeamActionError  # center nạp mô-đun này

        raise TeamActionError("TEAM:BAO_MUON", LATE_VI.format(status=STATUS_VI[status]))

    def _withdrawn(self, inc: Incident, team_id: str, status: TeamActionStatus) -> TaskCard | None:
        """Thẻ đã rút gần nhất của đội cho sự vụ này, khi đội không còn việc ở đó."""
        from cuunan.service.center import NOT_REACHED_REASONS

        if team_id == inc.assigned_team_id or team_id in inc.support_team_ids:
            return None
        cards = [
            card
            for card in self._c.store.cards.values()
            if (card.incident_id, card.team_id, card.status) == (inc.incident_id, team_id, "thu_hoi")
        ]
        last = max(cards, key=lambda card: card.approved_at, default=None)
        if last is not None and last.revoked_reason in NOT_REACHED_REASONS and status == "khong_tiep_can":
            return None  # lệnh đã rút vì chính lý do này, bấm thêm không có gì mới
        return last

    def _keep(self, inc: Incident, card: TaskCard, status: TeamActionStatus, actor: Actor, said: str) -> None:
        c, now = self._c, self._c.now()
        report = LateReport(
            report_id=new_id("late"),
            incident_id=inc.incident_id,
            card_id=card.card_id,
            team_id=card.team_id,
            actor_id=actor.actor_id,
            status=status,
            at=now,
            note=said,
        )
        c.ledger.append(
            actor_kind=actor.kind,
            actor_id=actor.actor_id,
            action="TEAM:BAO_MUON",
            incident_id=inc.incident_id,
            payload={
                "late_report_id": report.report_id,
                "card_id": card.card_id,
                "team_id": card.team_id,
                "status": status,
                "state": inc.state.value,
                "has_note": bool(said),
            },
            at=now,
        )
        self._late[report.report_id] = report
        team = c.store.teams.get(card.team_id)
        c.store.emit(
            "alert",
            now,
            {
                "kind": ALERT_KIND,
                "incident_id": inc.incident_id,
                "team_id": card.team_id,
                "message_vi": ALERT_VI.format(
                    team=team.name if team else card.team_id, status=STATUS_VI[status]
                ),
            },
        )
        c.store.emit("incident.upserted", now, c._view(inc))

    def not_reached(self) -> frozenset[tuple[str, str]]:
        """(đội, sự vụ) mà đội báo muộn là không tiếp cận được: lần đề xuất sau ưu tiên đội khác."""
        return frozenset(
            (r.team_id, r.incident_id) for r in self._late.values() if r.status == "khong_tiep_can"
        )

    def count(self, incident_id: str) -> int:
        return sum(r.incident_id == incident_id for r in self._late.values())

    def of_incident(self, incident_id: str) -> list[dict[str, Any]]:
        """Các lần báo muộn của sự vụ, cũ trước."""
        mine = sorted((r for r in self._late.values() if r.incident_id == incident_id), key=lambda r: r.at)
        return [r.model_dump(mode="json", exclude={"incident_id"}) for r in mine]

    # ------------------------------------------------------------------ hạn lưu
    def with_notes(self) -> frozenset[str]:
        return frozenset(r.incident_id for r in self._late.values() if r.note)

    def purge_notes(self, incident_id: str) -> None:
        for report_id, r in list(self._late.items()):
            if r.incident_id == incident_id and r.note:
                self._late[report_id] = r.model_copy(update={"note": ""})


def _key(incident_id: str, team_id: str, status: TeamActionStatus, actor: Actor, action_id: str) -> str:
    parts = [actor.kind.value, actor.actor_id, incident_id, team_id, status, action_id]
    return hashlib.sha256(json.dumps(parts).encode()).hexdigest()
