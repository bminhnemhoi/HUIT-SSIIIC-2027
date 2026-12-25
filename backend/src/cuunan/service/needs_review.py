"""Hàng "Cần người xem" (F03 US2, US4; hiến pháp, bất biến 1): tin mà mô hình không cho ra kết quả dùng được, và tin
thoại mà máy chưa nghe được (F20 AC-F20-10).

Đầu ra hỏng được thử lại có giới hạn ở ``ExtractionService`` (F07 T041). Hết lượt thì sự vụ vẫn được dựng từ bộ quy tắc
(phương án C), và tin có một mục ở đây. Sự vụ chưa là P1 sang REVIEW để người trực đọc tin gốc; sự vụ P1 giữ chỗ trong
hàng P1, chỉ mang ghi chú. Máy chủ mô hình tắt không tạo mục nào: khi đó mọi tin đều chạy bằng quy tắc, như OFFLINE.

Mục đóng khi người trực duyệt sự vụ hoặc sự vụ đóng; hoặc được thay bằng kết quả của lần chạy lại (AC-F03-14).
"""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING, Any

from cuunan.domain.enums import ActorKind, IncidentState, Priority
from cuunan.domain.models import ExtractedRequest, Incident, NeedsReviewItem, NeedsReviewReason, new_id
from cuunan.domain.state_machine import SYSTEM, Actor
from cuunan.extraction.asr import NOT_READY_VI
from cuunan.extraction.rules import life_danger
from cuunan.fusion.dedup import rebuild_from_requests
from cuunan.fusion.evidence import evidence_for_report, refresh_zone_evidence
from cuunan.service.console_detail import mask_phones

if TYPE_CHECKING:
    from langchain_core.runnables import RunnableConfig

    from cuunan.service.center import CommandCenter

READ_OP = "needs_review.read"
RERUN_OP = "needs_review.rerun"
_RERUN_VI = "chạy lại một tin cần người xem"
_REVIEW_WHY_MODEL = "mô hình trả kết quả hỏng: cần người xem tin gốc"
_VOICE_WHY = "máy chưa nghe được tin thoại: cần người nghe"
_REVIEW_WHY: dict[NeedsReviewReason, str] = {
    "diem_luu_hong": "không đọc lại được bước đang chờ sau khi khởi động lại: cần người xem",
    "chua_bat_nhan_dang": _VOICE_WHY,
    "khong_nghe_ra": _VOICE_WHY,
    "tin_thoai_qua_lon": _VOICE_WHY,
    "khong_co_am_thanh": "không nhận được tệp tin thoại: cần gọi lại người gửi",
}


def reason_vi(reason: NeedsReviewReason, attempts: int) -> str:
    times = f" {attempts + 1} lần" if attempts else ""
    return {
        "sai_cau_truc": f"Mô hình trả sai cấu trúc{times}; đã dùng bộ quy tắc",
        "sai_nghia": f"Mô hình trả kết quả tự mâu thuẫn{times}; đã dùng bộ quy tắc",
        "het_thoi_gian": "Mô hình không trả lời kịp; đã dùng bộ quy tắc",
        "loi_mo_hinh": "Mô hình từ chối đọc tin này; đã dùng bộ quy tắc",
        "diem_luu_hong": "Hệ thống dừng đột ngột, không dựng lại được bước đang chờ; cần người kiểm",
        "chua_bat_nhan_dang": NOT_READY_VI,
        "khong_nghe_ra": "Máy chưa nghe ra hết tin thoại; cần người nghe lại",
        "tin_thoai_qua_lon": "Tin thoại quá dài hoặc quá lớn, máy chưa nghe; cần người nghe",
        "khong_co_am_thanh": "Không nhận được tệp tin thoại; cần gọi lại người gửi",
    }[reason]


class NeedsReviewService:
    def __init__(self, center: CommandCenter) -> None:
        self._c = center
        self._waiting: dict[str, tuple[NeedsReviewReason, int]] = {}  # tin vừa trích xuất hỏng, chờ xếp mức
        self._running: set[str] = set()  # mục đang chạy lại

    # ------------------------------------------------------------------ từ luồng tiếp nhận (đang giữ khóa kho)
    def note(self, msg_id: str, reason: NeedsReviewReason, attempts: int) -> None:
        """Bước ghi kết quả trích xuất báo tin này cần người xem; mục được tạo sau khi sự vụ có mức."""
        self._waiting[msg_id] = (reason, attempts)

    def flag(self, inc: Incident, msg_id: str) -> NeedsReviewItem | None:
        """Sau khi xếp mức: thêm mục (mỗi tin tối đa một mục ``mo``) và đưa sự vụ chưa là P1 sang REVIEW."""
        if (fault := self._waiting.pop(msg_id, None)) is None:
            return None
        c, (reason, attempts) = self._c, fault
        level = inc.triage.category if inc.triage else None
        item = self.open_item(msg_id)
        if item is None:
            item = NeedsReviewItem(
                msg_id=msg_id,
                incident_id=inc.incident_id,
                reason=reason,
                attempts=attempts,
                priority_at_flag=level,
                created_at=c.now(),
            )
            c.store.needs_review[item.item_id] = item
        else:
            item.reason, item.attempts, item.incident_id = reason, attempts, inc.incident_id
        c.ledger.append(
            actor_kind=ActorKind.SYSTEM,
            actor_id="supervisor",
            action="NEEDS_REVIEW:THEM",
            incident_id=inc.incident_id,
            payload={"item_id": item.item_id, "msg_id": msg_id, "reason": reason, "attempts": attempts},
            at=c.now(),
        )
        by_human = inc.triage is not None and inc.triage.decided_by == ActorKind.HUMAN
        if level != Priority.P1 and inc.state == IncidentState.TRIAGED and not by_human:
            c._walk(inc, [IncidentState.REVIEW], SYSTEM, _REVIEW_WHY.get(reason, _REVIEW_WHY_MODEL))
            c._open_review(inc)
        c._emit(inc)
        return item

    def flag_checkpoint(self, inc: Incident) -> NeedsReviewItem | None:
        """F03 FR-011: điểm lưu của luồng đang chờ không đọc được. Không đoán trạng thái: sự vụ vào hàng cần xem."""
        if not inc.report_ids:
            return None
        msg_id = inc.report_ids[-1]
        self._waiting[msg_id] = ("diem_luu_hong", 0)
        return self.flag(inc, msg_id)

    def flag_lost(self, msg_id: str) -> None:
        """Tin dở dang của lần chạy trước mà chạy lại vẫn lỗi: tin còn trong kho, chưa có sự vụ, cần người đọc."""
        if self.open_item(msg_id) is not None:
            return
        c = self._c
        item = NeedsReviewItem(
            msg_id=msg_id,
            incident_id=None,
            reason="diem_luu_hong",
            attempts=0,
            priority_at_flag=None,
            created_at=c.now(),
        )
        c.store.needs_review[item.item_id] = item
        c.ledger.append(
            actor_kind=ActorKind.SYSTEM,
            actor_id="supervisor",
            action="NEEDS_REVIEW:THEM",
            payload={"item_id": item.item_id, "msg_id": msg_id, "reason": item.reason, "attempts": 0},
            at=c.now(),
        )

    def settle_lost(self, msg_id: str) -> None:
        """Lần khởi động sau chạy lại được tin đó: không còn gì chờ người. Mục mà lần chạy lại vừa gắn lý do mới thì giữ."""
        if (item := self.open_item(msg_id)) is not None and item.incident_id is None:
            item.status = "da_dong"

    def open_item(self, msg_id: str) -> NeedsReviewItem | None:
        items = self._c.store.needs_review.values()
        return next((i for i in items if i.msg_id == msg_id and i.status == "mo"), None)

    def _reopen(self, item: NeedsReviewItem) -> None:
        c = self._c
        item.status = "mo"
        item.incident_id = c.store.msg_to_incident.get(item.msg_id, item.incident_id)
        c.ledger.append(
            actor_kind=ActorKind.SYSTEM,
            actor_id="supervisor",
            action="NEEDS_REVIEW:THEM",
            incident_id=item.incident_id,
            payload={
                "item_id": item.item_id,
                "msg_id": item.msg_id,
                "reason": item.reason,
                "attempts": item.attempts,
            },
            at=c.now(),
        )
        if (inc := c.store.incidents.get(item.incident_id or "")) is not None:
            c._emit(inc)

    def close_for(self, inc: Incident) -> None:
        """Người trực đã duyệt sự vụ, hoặc sự vụ đã đóng: các mục của nó không còn chờ ai."""
        for msg_id in inc.report_ids:
            if (item := self.open_item(msg_id)) is not None:
                item.status = "da_dong"

    def mark(self, inc: Incident) -> dict[str, Any] | None:
        """Ghi chú trên sự vụ: mục còn mở mới nhất của các tin trong đó."""
        for msg_id in reversed(inc.report_ids):
            if (item := self.open_item(msg_id)) is not None:
                return {
                    "item_id": item.item_id,
                    "reason": item.reason,
                    "reason_vi": reason_vi(item.reason, item.attempts),
                }
        return None

    # ------------------------------------------------------------------ bàn trực
    def rows(
        self, viewer: str, *, reason: NeedsReviewReason | None = None, status: str = "mo"
    ) -> list[dict[str, Any]]:
        c = self._c
        with c.store.lock:
            chosen = [
                i
                for i in c.store.needs_review.values()
                if i.status == status and (reason is None or i.reason == reason)
            ]
            return [self._row(i, viewer) for i in reversed(chosen)]  # mới nhất trước

    def _row(self, item: NeedsReviewItem, viewer: str) -> dict[str, Any]:
        c = self._c
        # Tin có thể đã theo sự vụ khác sau khi gộp hay tách tay
        incident_id = c.store.msg_to_incident.get(item.msg_id, item.incident_id)
        inc = c.store.incidents.get(incident_id) if incident_id else None
        msg = c.store.messages.get(item.msg_id)
        hidden = inc is not None and c.blind.hides(inc, viewer) is True
        return {
            "item_id": item.item_id,
            "msg_id": item.msg_id,
            "incident_id": incident_id,
            "ticket_code": inc.ticket_code if inc else None,
            "reason": item.reason,
            "reason_vi": reason_vi(item.reason, item.attempts),
            "attempts": item.attempts,
            "priority_at_flag": None
            if hidden or item.priority_at_flag is None
            else item.priority_at_flag.value,
            "status": item.status,
            "created_at": item.created_at.isoformat(),
            "text_redacted": mask_phones(msg.text) if msg else "",
        }

    def rerun(self, item_id: str, actor: Actor) -> dict[str, Any]:
        """Chạy lại luồng tiếp nhận cho tin của mục, với mã luồng mới; sự vụ đã có được cập nhật, không tạo sự vụ thứ hai.

        Lời gọi mô hình ở ngoài khóa kho, như lúc nhận tin. Mục cũ chỉ đổi trạng thái khi kết quả mới được ghi: chạy
        lại giữa chừng bị lỗi thì mục vẫn mở.
        """
        from cuunan.service.center import INTAKE_SUPERSEDED_VI, IntakeSupersededError, NotFoundError

        c = self._c
        with c.store.lock:
            c.check_role(RERUN_OP, actor, None, _RERUN_VI)
            if (item := c.store.needs_review.get(item_id)) is None:
                raise NotFoundError("mục cần xem")
            c.check_scope(RERUN_OP, actor, c.store.msg_to_incident.get(item.msg_id, item.incident_id))
            if item.status != "mo" or item_id in self._running:
                raise ValueError("Mục này đã được chạy lại hoặc đã đóng.")
            if c.automation.stopped:
                raise ValueError("Đang dừng tự động hóa: không gọi mô hình, chưa chạy lại được.")
            self._running.add(item_id)
            before = msg.text if (msg := c.store.messages.get(item.msg_id)) else ""
            boot, graph = c.store.boot_id, c.intake_graph
            config: RunnableConfig = {"configurable": {"thread_id": f"msg:{item.msg_id}:{new_id('r')}"}}
        try:
            graph.invoke({"msg_id": item.msg_id}, config)
            with c.store.lock:
                if c.store.boot_id != boot:
                    raise IntakeSupersededError(INTAKE_SUPERSEDED_VI)
                if item.status != "mo":  # sự vụ vừa được duyệt hay đóng trong lúc mô hình chạy
                    said = c.store.messages[item.msg_id].text
                    if said != before and life_danger(said):  # người đó chưa biết tin thoại nói gì (F20)
                        self._reopen(item)
                    raise ValueError("Mục này đã được chạy lại hoặc đã đóng.")
                item.rerun_by, item.status = actor.actor_id, "da_chay_lai"
                try:
                    out = graph.invoke(None, config)
                except Exception:
                    item.status, item.rerun_by = "mo", None
                    raise
                new = self.open_item(item.msg_id)
                item.replaced_by = new.item_id if new else None
                c.ledger.append(
                    actor_kind=actor.kind,
                    actor_id=actor.actor_id,
                    action="NEEDS_REVIEW:CHAY_LAI",
                    incident_id=out["incident_id"],
                    payload={
                        "item_id": item_id,
                        "msg_id": item.msg_id,
                        "new_item_id": item.replaced_by,
                        "role": actor.role.value if actor.role else None,
                    },
                    at=c.now(),
                )
                return {
                    "item_id": item_id,
                    "status": item.status,
                    "new_item_id": item.replaced_by,
                    "incident_id": out["incident_id"],
                }
        finally:
            with c.store.lock:
                self._running.discard(item_id)
                c._extracted.pop(item.msg_id, None)

    def replace_report(self, inc: Incident, req: ExtractedRequest, now: datetime) -> None:
        """Kết quả mới của một tin đã nằm trong sự vụ: dựng lại sự vụ từ các tin, giữ mọi điều người trực đã đặt."""
        c = self._c
        by_human = [e for e in c.ledger.for_incident(inc.incident_id) if e.actor_kind == ActorKind.HUMAN]
        pinned = any(e.action == "SET_LOCATION" for e in by_human)
        edited = {str(e.payload.get("field")) for e in by_human if e.action == "EDIT_FIELDS"}
        kept = {name: getattr(inc, name) for name in edited if name in type(inc).model_fields}
        before = inc.location
        reports = [req if r.report_id == req.report_id else r for r in inc.requests]
        rebuild_from_requests(inc, reports, now, keep_location=pinned or inc.state in c.DISPATCHING)
        for name, value in kept.items():
            setattr(inc, name, value)
        if inc.location != before:
            refresh_zone_evidence(inc, c.flood, now, f"kết quả chạy lại của tin {req.report_id}")
        own = c.own_evidence(req.report_id)
        inc.evidence = [
            *(e for e in inc.evidence if not own(e)),
            *(e for e in evidence_for_report(inc, req, c.flood, now) if own(e)),
        ]
