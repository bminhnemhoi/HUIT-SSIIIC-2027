"""Nút dừng toàn bộ tự động hóa (F13 US6, AC-F13-21..23; research.md R7).

Phạm vi đã chốt (giả định mặc định của spec, chủ spec đồng ý): khi dừng,
(a) trích xuất chỉ dùng bộ quy tắc, không gọi LLM kể cả bộ đệm của LLM;
(b) xếp mức chỉ gắn cờ dấu hiệu tính mạng theo quy tắc, ghi ``CHO_NGUOI_DUYET`` kèm lý do "tự động hóa đang dừng" và
    đưa sự vụ vào hàng chờ duyệt (hàng đợi thủ công); sự vụ đã có mức giữ nguyên mức, tin mới gộp vào không xếp lại;
(c) đề xuất điều động bị bỏ qua (``AutomationStoppedError``, API trả 409); phương án đang chờ duyệt không bị hủy.
Tiếp nhận, che dữ liệu cá nhân và mẫu tin ``TIEP_NHAN`` vẫn chạy: không tin nào bị bỏ.
Dừng do ``truc_xa`` hoặc ``chi_huy`` (``auth.permissions``); bật lại chỉ ``chi_huy`` qua luật ``POL-024``.
Công tắc nằm trong bộ nhớ của ``CommandCenter`` và giữ nguyên khi làm mới dữ liệu demo (an toàn: không tự bật lại).
"""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING, Any, Literal

from pydantic import BaseModel, ConfigDict

from cuunan.domain.enums import ActorKind, IncidentState, Priority
from cuunan.domain.models import ProposedAction, TriageDecision
from cuunan.domain.state_machine import Actor
from cuunan.nlp.normalize import strip_invisible
from cuunan.triage import ILLUSTRATIVE_ZONE_RULE

if TYPE_CHECKING:
    from cuunan.service.center import CommandCenter

STOP_RULE_HIT = (
    "R_TU_DONG_DUNG"  # dấu của quyết định do dừng tự động hóa: bật lại thì xếp lại những ca mang dấu này
)
STOP_NOTE_VI = "Tự động hóa đang dừng: hệ thống không đề xuất mức. Cờ tính mạng bên dưới chỉ theo quy tắc, người trực xếp mức."
STOPPED_VI = "Tự động hóa đang dừng: hệ thống không sinh phương án điều động mới. Người chỉ huy bật lại khi đã rà soát."


class AutomationStoppedError(ValueError):
    """Thao tác của máy bị chặn vì tự động hóa đang dừng (API: 409)."""


class AutomationSwitch(BaseModel):
    model_config = ConfigDict(extra="forbid")

    state: Literal["DANG_CHAY", "DA_DUNG"] = "DANG_CHAY"
    changed_by: str | None = None
    role: str | None = None
    reason: str | None = None
    since: datetime | None = None


def is_stop_decision(decision: TriageDecision | None) -> bool:
    return (
        decision is not None
        and STOP_RULE_HIT in decision.rule_hits
        and decision.decided_by == ActorKind.SYSTEM
    )


class AutomationControl:
    def __init__(self, center: CommandCenter) -> None:
        self._c = center
        self._switch = AutomationSwitch()

    @property
    def stopped(self) -> bool:
        return self._switch.state == "DA_DUNG"

    def state(self) -> dict[str, Any]:
        sw = self._switch
        return {
            "state": sw.state,
            "since": sw.since.isoformat() if sw.since else None,
            "changed_by_role": sw.role,
        }

    def require_running(self) -> None:
        if self.stopped:
            raise AutomationStoppedError(STOPPED_VI)

    # ------------------------------------------------------------------ lệnh của người
    def stop(self, reason: str, actor: Actor) -> dict[str, Any]:
        c = self._c
        with c.store.lock:
            c._require_role("automation.stop", actor, None, "dừng tự động hóa")
            if not strip_invisible(reason).strip():
                raise ValueError("phải ghi lý do khi dừng tự động hóa")
            if self.stopped:
                return self.state()  # đã dừng: không làm gì, không bản ghi
            now = c.now()
            self._switch = AutomationSwitch(
                state="DA_DUNG",
                changed_by=actor.actor_id,
                role=actor.role.value if actor.role else None,
                reason=reason,
                since=now,
            )
            c.ledger.append(
                actor_kind=actor.kind,
                actor_id=actor.actor_id,
                action="AUTOMATION_STOP",
                payload={"reason": reason, "role": self._switch.role},
                at=now,
            )
            self._announce(now)
            return self.state()

    def resume(self, reason: str, actor: Actor) -> dict[str, Any]:
        c = self._c
        with c.store.lock:
            c.policy.enforce(
                ProposedAction(
                    action="BAT_LAI_TU_DONG_HOA",
                    actor_kind=actor.kind,
                    actor_id=actor.actor_id,
                    actor_role=actor.role,
                    payload={"reason": reason},
                )
            )
            if not self.stopped:
                return self.state()
            now = c.now()
            self._switch = AutomationSwitch(
                state="DANG_CHAY",
                changed_by=actor.actor_id,
                role=actor.role.value if actor.role else None,
                reason=reason,
                since=now,
            )
            c.ledger.append(
                actor_kind=actor.kind,
                actor_id=actor.actor_id,
                action="AUTOMATION_RESUME",
                payload={"reason": reason, "role": self._switch.role},
                at=now,
            )
            self._retriage_backlog(actor)
            self._announce(now)
            return self.state()

    def _announce(self, now: datetime) -> None:
        sw = self._switch
        self._c.store.emit("automation", now, {"state": sw.state, "since": now.isoformat()})

    # ------------------------------------------------------------------ điểm kiểm trong xếp mức
    def stopped_decision(
        self, inc_triage: TriageDecision | None, computed: TriageDecision
    ) -> TriageDecision | None:
        """Quyết định khi đang dừng, hoặc ``None`` nếu sự vụ đã có mức (giữ nguyên, không xếp lại)."""
        if inc_triage is not None and not is_stop_decision(inc_triage):
            return None
        keep = [h for h in computed.rule_hits if h.startswith("R_TINH_MANG") or h == ILLUSTRATIVE_ZONE_RULE]
        return computed.model_copy(
            update={
                "category": Priority.CHO_NGUOI_DUYET,
                "abstained": True,
                "rule_hits": [*keep, STOP_RULE_HIT],
                "rationale_vi": STOP_NOTE_VI,
                "decided_by": ActorKind.SYSTEM,
                "override_reason": None,
            }
        )

    # ------------------------------------------------------------------ bật lại
    def _retriage_backlog(self, actor: Actor) -> None:
        """Xếp lại các ca chờ vì dừng. Mức do người đặt (``decided_by`` là người) không mang dấu dừng nên không bị đụng.

        Đưa ca về hàng chờ điều động (``REVIEW → TRIAGED``) ghi tên người chỉ huy đã bật lại: bảng tác nhân của F01
        (AC-F01-22) không cho hệ thống tự làm bước này. Ca máy còn bất định thì ở lại REVIEW chờ người duyệt."""
        c = self._c
        waiting = [i for i in c.store.incidents.values() if is_stop_decision(i.triage)]
        for inc in waiting:
            c._retriage(inc)
            if inc.state == IncidentState.REVIEW and inc.triage is not None and not inc.triage.abstained:
                c._review_open.discard(inc.incident_id)
                c._walk(
                    inc,
                    [IncidentState.TRIAGED],
                    actor,
                    "tự động hóa bật lại: xếp mức " + inc.triage.category.value,
                )
                c._emit(inc)
