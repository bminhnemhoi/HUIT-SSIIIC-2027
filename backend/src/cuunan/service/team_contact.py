"""Đội còn liên lạc được không: báo đội im lặng, và không đề xuất lại đội vừa bị thu hồi lệnh (Vai A quyết 24/12/2026).

"Có tin" là đội bấm nút bất kỳ (kể cả lần bấm bị từ chối vì sai bước), đội trưởng nhắn vào kênh của đội, hoặc bàn trực ghi
là đã gọi được. Hai mốc báo, đều là cấu hình [Mục tiêu]:

- chưa bấm Nhận sau ``team_accept_minutes`` phút kể từ lúc giao;
- đã bấm Nhận mà ``team_silence_minutes`` phút không có tin.

Mỗi lệnh báo một lần ở mỗi mốc; có tin rồi im lặng tiếp thì mới báo lại. Máy chỉ báo: không đổi trạng thái sự vụ, đội hay
lệnh. Người chỉ huy quyết có thu hồi không (``service/recall.py``). Đội hỗ trợ không có thẻ riêng nên chỉ theo dõi đội chính.
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime, timedelta
from typing import TYPE_CHECKING, Any, Literal

from pydantic import AwareDatetime

from cuunan.cards.builder import TaskCard
from cuunan.domain.enums import ActorKind, Role, TeamActionStatus
from cuunan.domain.enums import IncidentState as S
from cuunan.domain.models import Incident, Strict, new_id
from cuunan.domain.state_machine import Actor

if TYPE_CHECKING:
    from cuunan.service.center import CommandCenter

CONTACT_OP = "team.contact"
ALERT_KIND = "DOI_IM_LANG"
NOT_ACCEPTED_VI = "Đội {team} chưa bấm Nhận sau {minutes} phút. Gọi đội; không gọi được thì chỉ huy thu hồi lệnh để giao đội khác."
NO_NEWS_VI = (
    "Đội {team} đang làm nhiệm vụ mà {minutes} phút chưa có tin. Gọi đội để kiểm tra an toàn và tiến độ."
)

type HeardKind = Literal["nut_bam", "kenh_nhan_tin", "ban_truc_goi"]
type ContactResult = Literal["lien_lac_duoc", "khong_lien_lac_duoc"]
type SilenceStage = Literal["chua_nhan", "dang_lam"]


class Heard(Strict):
    """Lần cuối có tin của đội, và có bằng cách nào."""

    at: AwareDatetime
    kind: HeardKind


class TeamSilenceAlert(Strict):
    """Lần báo gần nhất của một lệnh. ``ended_at``: đội đã có tin sau lần báo; im lặng tiếp thì tính lại từ tin đó."""

    alert_id: str
    team_id: str
    incident_id: str
    stage: SilenceStage
    silent_since: AwareDatetime
    raised_at: AwareDatetime
    checked_at: AwareDatetime | None = None
    check_result: ContactResult | None = None
    ended_at: AwareDatetime | None = None


class TeamContactService:
    def __init__(self, center: CommandCenter) -> None:
        self._c = center
        self._heard: dict[str, Heard] = {}  # mã đội → lần cuối có tin
        self._alerts: dict[str, TeamSilenceAlert] = {}  # mã thẻ đang hiệu lực → lần báo gần nhất
        self._held_off: dict[tuple[str, str], datetime] = {}  # (đội, sự vụ) vừa thu hồi lệnh → lúc thu hồi

    def attach(self, keep: Callable[..., None]) -> None:
        keep("team_heard", Heard, lambda: self._heard, self._heard.update)
        keep("team_silence", TeamSilenceAlert, lambda: self._alerts, self._alerts.update)
        keep("team_held_off", datetime, lambda: self._held_off, self._held_off.update, pair=True)

    # ------------------------------------------------------------------ có tin của đội
    def heard(self, team_id: str, kind: HeardKind) -> None:
        """(Dưới khóa kho) Đội vừa có tin: đóng các lần báo đang mở và cho đề xuất lại đội này."""
        if team_id not in self._c.store.teams:
            return
        now = self._c.now()
        self._heard[team_id] = Heard(at=now, kind=kind)
        for card_id, alert in list(self._alerts.items()):
            if alert.team_id == team_id and alert.ended_at is None:
                self._alerts[card_id] = alert.model_copy(update={"ended_at": now})
                self._show(alert.incident_id)
        for pair in [p for p in self._held_off if p[0] == team_id]:
            del self._held_off[pair]
            self._show(pair[1])

    def pressed(self, team_id: str, status: TeamActionStatus, actor: Actor) -> None:
        """(Dưới khóa kho) Nút của đội trưởng là tin của đội. Chỉ huy bấm hộ thì đã có người liên lạc với đội, trừ "Không tiếp
        cận được": chỉ huy bấm nút đó cho cả đội không gọi được."""
        if actor.role == Role.DOI_TRUONG:
            self.heard(team_id, "nut_bam")
        elif status != "khong_tiep_can":
            self.heard(team_id, "ban_truc_goi")

    def record_check(self, team_id: str, result: ContactResult, actor: Actor) -> dict[str, Any]:
        """Bàn trực ghi kết quả gọi đội. Gọi được thì đội như vừa có tin; không gọi được thì chỉ ghi lại là đã gọi."""
        c = self._c
        with c.store.lock:
            c.check_role(CONTACT_OP, actor, None, "ghi kết quả gọi đội")
            if team_id not in c.store.teams:
                from cuunan.service.center import NotFoundError

                raise NotFoundError(team_id)
            now = c.now()
            open_alerts = {
                card_id: a
                for card_id, a in self._alerts.items()
                if a.team_id == team_id and a.ended_at is None and card_id in c.store.active_card_ids.values()
            }
            held = sorted(incident_id for team, incident_id in self._held_off if team == team_id)
            about = {a.incident_id for a in open_alerts.values()} | set(held)
            if about and not any(c.sees(actor, incident_id) for incident_id in about):
                c.check_scope(CONTACT_OP, actor, min(about))  # việc của xã khác: 403 và một AUTH:TU_CHOI
            c.ledger.append(
                actor_kind=actor.kind,
                actor_id=actor.actor_id,
                action="TEAM:SILENT_CHECKED",
                incident_id=about.pop() if len(about) == 1 else None,
                payload={
                    "team_id": team_id,
                    "check_result": result,
                    "alert_ids": sorted(a.alert_id for a in open_alerts.values()),
                    "role": actor.role.value if actor.role else None,
                },
                at=now,
            )
            for card_id, alert in open_alerts.items():
                self._alerts[card_id] = alert.model_copy(update={"checked_at": now, "check_result": result})
            if result == "lien_lac_duoc":
                self.heard(team_id, "ban_truc_goi")
            for alert in open_alerts.values():
                self._show(alert.incident_id)
            return {
                "team_id": team_id,
                "result": result,
                "checked_at": now.isoformat(),
                "alerts_closed": len(open_alerts) if result == "lien_lac_duoc" else 0,
                # sự vụ (người gọi được xem) mà đội vẫn chưa được đề xuất lại
                "incidents_held_off": []
                if result == "lien_lac_duoc"
                else [incident_id for incident_id in held if c.sees(actor, incident_id)],
            }

    # ------------------------------------------------------------------ báo đội im lặng
    def check_silence(self, now: datetime) -> None:
        """(Dưới khóa kho, mỗi lượt giám sát) Báo các lệnh quá hạn im lặng. Không đổi trạng thái nào."""
        store = self._c.store
        for card_id in self._alerts.keys() - set(store.active_card_ids.values()):
            del self._alerts[card_id]
        for pair in [p for p in self._held_off if _closed(store.incidents.get(p[1]))]:
            del self._held_off[pair]
        for card_id in list(store.active_card_ids.values()):
            card = store.cards[card_id]
            inc = store.incidents.get(card.incident_id)
            stage = _stage(inc)
            if inc is None or stage is None:
                continue
            since = self._silent_since(card, stage)
            if since is not None and now - since >= self._limit(stage):
                self._raise(card, inc, stage, since, now)

    def _limit(self, stage: SilenceStage) -> timedelta:
        s = self._c.settings
        return timedelta(minutes=s.team_accept_minutes if stage == "chua_nhan" else s.team_silence_minutes)

    def _silent_since(self, card: TaskCard, stage: SilenceStage) -> datetime | None:
        """Mốc tính im lặng; ``None`` khi mốc này đã báo và đội chưa có tin nào từ đó."""
        last, heard = self._alerts.get(card.card_id), self._heard.get(card.team_id)
        last_news = max(card.approved_at, heard.at) if heard is not None else card.approved_at
        if last is None or last.stage != stage:
            # Lệnh chưa nhận: tính từ lúc giao, đội có tin về việc khác cũng không hoãn lần báo đầu
            return card.approved_at if stage == "chua_nhan" else last_news
        return last_news if last.ended_at is not None else None

    def _raise(
        self, card: TaskCard, inc: Incident, stage: SilenceStage, since: datetime, now: datetime
    ) -> None:
        c, heard = self._c, self._heard.get(card.team_id)
        minutes = int((now - since).total_seconds() // 60)
        alert = TeamSilenceAlert(
            alert_id=new_id("silent"),
            team_id=card.team_id,
            incident_id=inc.incident_id,
            stage=stage,
            silent_since=since,
            raised_at=now,
        )
        c.ledger.append(
            actor_kind=ActorKind.SYSTEM,
            actor_id="giam-sat-thoi-gian",
            action="TEAM:SILENT",
            incident_id=inc.incident_id,
            payload={
                "alert_id": alert.alert_id,
                "team_id": card.team_id,
                "stage": stage,
                "minutes": minutes,
                "last_heard_kind": heard.kind if heard is not None else None,
            },
            at=now,
        )
        self._alerts[card.card_id] = alert  # sau khi ghi được: lần ghi hỏng thì lượt sau báo lại
        team = c.store.teams.get(card.team_id)
        text = NOT_ACCEPTED_VI if stage == "chua_nhan" else NO_NEWS_VI
        c.store.emit(
            "alert",
            now,
            {
                "kind": ALERT_KIND,
                "incident_id": inc.incident_id,
                "team_id": card.team_id,
                "alert_id": alert.alert_id,
                "message_vi": text.format(team=team.name if team else card.team_id, minutes=minutes),
            },
        )
        self._show(inc.incident_id)

    def _show(self, incident_id: str) -> None:
        c = self._c
        if (inc := c.store.incidents.get(incident_id)) is not None:
            c.store.emit("incident.upserted", c.now(), c._view(inc))

    # ------------------------------------------------------------------ đội vừa bị thu hồi lệnh
    def hold_off(self, team_id: str, incident_id: str) -> None:
        """(Dưới khóa kho) Lệnh của đội vừa bị thu hồi: chưa đề xuất lại đội cho sự vụ này tới khi có tin của đội."""
        self._held_off[team_id, incident_id] = self._c.now()

    def cancel_hold(self, team_id: str, incident_id: str) -> None:
        """(Dưới khóa kho) Lần thu hồi vừa hỏng giữa chừng, lệnh vẫn còn hiệu lực."""
        self._held_off.pop((team_id, incident_id), None)

    def held_off(self) -> frozenset[tuple[str, str]]:
        return frozenset(self._held_off)

    # ------------------------------------------------------------------ cho bàn trực
    def view(self, inc: Incident) -> dict[str, Any]:
        """Hai trường của sự vụ trên bàn trực: lần báo im lặng đang mở, và đội chưa được đề xuất lại."""
        alert = self._alerts.get(self._c.store.active_card_ids.get(inc.incident_id, ""))
        silence = None
        if alert is not None and alert.ended_at is None and alert.stage == _stage(inc):
            silence = {
                "alert_id": alert.alert_id,
                "team_id": alert.team_id,
                "stage": alert.stage,
                "silent_since": alert.silent_since.isoformat(),
                "raised_at": alert.raised_at.isoformat(),
                "checked_at": alert.checked_at.isoformat() if alert.checked_at else None,
                "check_result": alert.check_result,
            }
        held = sorted(  # chỉ huy vẫn tự chọn lại đội đó được: khi ấy đội đang có lệnh, không còn "chưa được đề xuất"
            team
            for team, incident_id in self._held_off
            if incident_id == inc.incident_id and team != inc.assigned_team_id
        )
        return {"team_silence": silence, "teams_held_off": held}


def _closed(inc: Incident | None) -> bool:
    return inc is None or inc.state in {S.RESOLVED, S.REJECTED}


def _stage(inc: Incident | None) -> SilenceStage | None:
    if inc is None or inc.state not in {S.ASSIGNED, S.EN_ROUTE}:
        return None
    return "chua_nhan" if inc.state == S.ASSIGNED else "dang_lam"
