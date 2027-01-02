"""Người dân bấm "Tôi vẫn còn nguy hiểm" trên một sự vụ đang mở: bàn trực được báo ngay, và lời báo ở lại trên phiếu,
hàng đợi và danh sách gọi lại tới khi có người liên lạc với bên đó.

Coi là đã có người xử lý khi: gọi lại gặp được người (mọi kết quả trừ "chưa liên lạc được"), có xác nhận của người tại chỗ,
sự vụ đóng, hoặc chính mã phiếu đó báo đã an toàn. Máy chỉ báo: không đổi mức, trạng thái, đội hay phương án.

Giữ theo MÃ PHIẾU, không theo sự vụ. Mã phiếu luôn tra ra sự vụ đang giữ tin của người đó, nên gộp tay hay tách tin thì lời
báo tự về đúng nhà, và người khác ở cùng sự vụ báo an toàn không xóa được lời kêu cứu này.
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime, timedelta
from typing import TYPE_CHECKING, Any

from pydantic import AwareDatetime

from cuunan.domain.models import Incident, Strict
from cuunan.fusion.evidence import still_in_danger_evidence

if TYPE_CHECKING:
    from cuunan.service.center import CommandCenter

ALERT_KIND = "DAN_CON_NGUY_HIEM"
ALERT_VI = "người dân báo vẫn còn nguy hiểm. Gọi lại để kiểm tra."
REPEAT_AFTER = timedelta(minutes=5)  # chưa ai liên lạc mà người dân bấm lại sau ngần này: báo thêm một lần


class DangerReport(Strict):
    """Lời báo còn chờ người của một mã phiếu. ``alerted_at``: lần báo bàn trực gần nhất; chưa có sự vụ thì ``None``."""

    last_at: AwareDatetime
    alerted_at: AwareDatetime | None = None


class CitizenDanger:
    def __init__(self, center: CommandCenter) -> None:
        self._c = center
        self._open: dict[str, DangerReport] = {}  # mã phiếu → lời báo

    def attach(self, keep: Callable[..., None]) -> None:
        keep("citizen_danger", DangerReport, lambda: self._open, self._open.update)

    # ------------------------------------------------------------------ người dân báo (đều gọi dưới khóa kho)
    def report(self, ticket: str, inc: Incident | None) -> None:
        """``inc``: sự vụ đang giữ mã phiếu; ``None`` khi tin còn chờ lập sự vụ, lúc lập xong thì phiếu mang sẵn lời báo.
        Bên gọi phát ``incident.upserted`` sau khi đã đổi xong sự vụ."""
        c, now = self._c, self._c.now()
        before = self._open.get(ticket)
        alerted = before.alerted_at if before is not None else None
        if inc is not None and (alerted is None or now - alerted >= REPEAT_AFTER):
            inc.evidence = [*inc.evidence, still_in_danger_evidence(ticket, now)]
            c.store.emit(
                "alert",
                now,
                {"kind": ALERT_KIND, "incident_id": inc.incident_id, "message_vi": ALERT_VI},
            )
            alerted = now
        self._open[ticket] = DangerReport(last_at=now, alerted_at=alerted)

    def withdraw(self, ticket: str) -> None:
        """Chính mã phiếu này vừa báo đã an toàn: câu sau thắng."""
        self._open.pop(ticket, None)

    # ------------------------------------------------------------------ có người xử lý
    def settle(self, inc: Incident) -> None:
        for ticket in self._tickets(inc):
            del self._open[ticket]

    # ------------------------------------------------------------------ cho bàn trực
    def last_at(self, inc: Incident) -> datetime | None:
        return max((self._open[t].last_at for t in self._tickets(inc)), default=None)

    def view(self, inc: Incident) -> dict[str, Any]:
        at = self.last_at(inc)
        return {"citizen_danger_at": at.isoformat() if at else None}

    def _tickets(self, inc: Incident) -> list[str]:
        c = self._c
        return [t for t in self._open if t in c.store.tickets and c._ticket_incident(t)[1] is inc]
