"""Tin thoại: cờ "đọc lại", nghe lại và xóa (F20 US2, US3, US5).

Âm thanh nhận ra được người nói, nên chỉ ``truc_xa`` và ``chi_huy`` nghe, chỉ ``quan_tri`` xóa và xóa thì phải có lý do.
Nhật ký chỉ giữ mã băm và lý do. Hạn lưu là 30 ngày SAU KHI ĐÓNG sự vụ (Vai A duyệt 23/12/2026,
``docs/minh-bach/chinh-sach-luu-giu.md``): sự vụ còn mở thì tin thoại chưa quá hạn dù nhận đã lâu.
"""

from __future__ import annotations

import logging
from datetime import datetime
from typing import TYPE_CHECKING, Any, Literal

from cuunan.domain.enums import IncidentState
from cuunan.domain.models import ExtractedRequest, RawMessage
from cuunan.domain.state_machine import TERMINAL, Actor
from cuunan.extraction.reread import reread_flags
from cuunan.nlp.normalize import to_nfc_clean
from cuunan.store.audio import AUDIO_KEEP, AUDIO_REF

if TYPE_CHECKING:
    from cuunan.service.center import CommandCenter

log = logging.getLogger(__name__)

LISTEN_OP = "voice.listen"
PURGE_OP = "voice.purge"
PurgeReason = Literal["het_han_luu", "rut_dong_y", "khac"]
PURGED_VI = "Âm thanh đã xóa theo hạn lưu"
_CLOSED = TERMINAL | {IncidentState.REJECTED}
CALLBACK_QUESTIONS = ("Ai đang gặp nạn?", "Ở đâu, gần mốc nào?", "Mấy người?", "Nguy hiểm gì ngay lúc này?")


def _not_found(what: str) -> KeyError:
    from cuunan.service.center import NotFoundError  # center nạp mô-đun này

    return NotFoundError(what)


class VoiceKeptError(ValueError):
    """Xóa với lý do hết hạn lưu mà âm thanh chưa quá hạn (HTTP 409)."""


def voice_refs(msg: RawMessage | None) -> list[str]:
    return [a for a in msg.attachments if a.startswith(AUDIO_REF)] if msg is not None else []


class VoiceService:
    def __init__(self, center: CommandCenter) -> None:
        self._c = center

    # ------------------------------------------------------------------ cờ "đọc lại" (AC-F20-03, 14, 15)
    def flag_unsure(self, msg_id: str, req: ExtractedRequest) -> None:
        """(Đang giữ khóa kho) Gắn cờ cho trường nghe không chắc. Cờ người trực đã xử lý thì giữ khi chạy lại tin."""
        c = self._c
        msg = c.store.messages.get(msg_id)
        if msg is None:
            return
        text = msg.text[: c.settings.intake_extract_max_chars]
        try:
            flags = reread_flags(
                text, req, c.store.transcripts.get(msg_id), below=c.settings.asr_reread_below
            )
        except Exception as exc:  # cờ hỏng không được làm mất tin; không ghi văn bản tin
            log.warning("không gắn được cờ đọc lại (%s)", type(exc).__name__)
            return
        done = {
            (f.field, tuple(f.heard)): f for f in c.store.reread_flags.get(msg_id, ()) if f.status != "open"
        }
        if flags := [done.get((f.field, tuple(f.heard)), f) for f in flags]:
            c.store.reread_flags[msg_id] = flags
        else:
            c.store.reread_flags.pop(msg_id, None)

    def decorate(self, view: dict[str, Any]) -> None:
        """Thêm cờ và bốn câu hỏi gọi lại vào chi tiết sự vụ, chỉ cho người được đọc văn bản tin."""
        flags = self._c.store.reread_flags
        for row in view.get("requests", []):
            row["reread"] = [f.model_dump(mode="json") for f in flags.get(row["report_id"], ())]
        if any(
            f["field"] == "location" and f["status"] == "open" for r in view["requests"] for f in r["reread"]
        ):
            view["callback_questions"] = list(CALLBACK_QUESTIONS)

    # ------------------------------------------------------------------ nghe lại, xóa (AC-F20-09, AC-F20-21)
    def _message(self, msg_id: str) -> RawMessage:
        msg = self._c.store.messages.get(msg_id)
        if msg is None or not voice_refs(msg):
            raise _not_found(f"{msg_id}: không có tin thoại")
        return msg

    def listen(self, msg_id: str, index: int, actor: Actor) -> tuple[bytes, str]:
        """(byte, kiểu tệp) của tin thoại thứ ``index``. Đã xóa: ``AudioPurgedError``."""
        with self._c.store.lock:
            refs = voice_refs(self._message(msg_id))
            self._c.check_role(LISTEN_OP, actor, self._c.store.msg_to_incident.get(msg_id))
            if index >= len(refs):
                raise _not_found(f"{msg_id}: không có tin thoại thứ {index + 1}")
            return self._c.audio.get(refs[index]), self._c.audio.mime(refs[index])

    def _keep_until(self) -> dict[str, datetime | None]:
        """Khóa âm thanh → lúc hết hạn lưu; ``None`` khi còn sự vụ mở dùng nó. Một bản ghi âm gửi hai lần chỉ có một khóa,
        nên lấy hạn muộn nhất trong các tin mang nó."""
        store = self._c.store
        until: dict[str, datetime | None] = {}
        for msg in store.messages.values():
            refs = voice_refs(msg)
            if not refs:
                continue
            inc = store.incidents.get(store.msg_to_incident.get(msg.msg_id, ""))
            closed = msg.received_at if inc is None else inc.last_update_at
            due = closed + AUDIO_KEEP if inc is None or inc.state in _CLOSED else None
            for ref in refs:
                known = until.get(ref, due)
                until[ref] = None if due is None or known is None else max(due, known)
        return until

    def overdue(self, actor: Actor) -> list[dict[str, object]]:
        """Tin còn âm thanh đã quá hạn lưu, quá lâu nhất đứng trước. Chỉ mã và giờ, không có chữ của người dân."""
        with self._c.store.lock:
            self._c.check_role(PURGE_OP, actor, None, "xem tin thoại quá hạn lưu")
            now, until = self._c.now(), self._keep_until()
            rows: list[tuple[datetime, str]] = []
            for msg in self._c.store.messages.values():
                ends = [until[r] for r in voice_refs(msg) if not self._c.audio.is_purged(r)]
                due = [e for e in ends if e is not None and e <= now]
                if due:
                    rows.append((min(due), msg.msg_id))
            of = self._c.store.msg_to_incident
            return [{"msg_id": m, "incident_id": of.get(m), "due_at": at} for at, m in sorted(rows)]

    def purge(self, msg_id: str, reason: PurgeReason, note: str | None, actor: Actor) -> bool:
        """Xóa byte âm thanh của tin; ``False`` khi đã xóa từ trước (không ghi nhật ký lần hai)."""
        with self._c.store.lock:
            refs = voice_refs(self._message(msg_id))
            incident_id = self._c.store.msg_to_incident.get(msg_id)
            self._c.check_role(PURGE_OP, actor, incident_id)
            now = self._c.now()
            if reason == "het_han_luu":
                until = self._keep_until()
                if any((end := until[r]) is None or end > now for r in refs):
                    raise VoiceKeptError("Âm thanh chưa quá hạn lưu: hạn là 30 ngày sau khi đóng sự vụ")
            text = to_nfc_clean(note).strip() if note else ""
            if reason == "khac" and not text:
                raise ValueError("Lý do khác thì phải ghi rõ")
            gone = [self._c.audio.sha256(r)[:16] for r in refs if self._c.audio.purge(r)]
            if not gone:
                return False
            self._c.ledger.append(
                actor_kind=actor.kind,
                actor_id=actor.actor_id,
                action="AUDIO_PURGED",
                incident_id=incident_id,
                payload={
                    "msg_id": msg_id,
                    "role": actor.role.value if actor.role else None,
                    "audio_sha256_16": gone,
                    "reason": reason,
                    **({"note": text} if text else {}),  # nhật ký tự che số điện thoại trong ``note``
                },
                at=now,
            )
            return True
