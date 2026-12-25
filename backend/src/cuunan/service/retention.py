"""Xóa dữ liệu theo hạn lưu (F28, ``docs/minh-bach/chinh-sach-luu-giu.md``; các hạn Vai A duyệt 23/12/2026).

Hai bước. ``plan_of`` chỉ đọc và cho biết mục nào tới hạn. ``RetentionService.apply`` xóa đúng những mục đó:

- 30 ngày sau khi đóng sự vụ: nội dung tin (kể cả các bản chép chữ địa chỉ ở vị trí và thẻ), ảnh kèm tin, âm thanh, số
  điện thoại và tọa độ trong kho dữ liệu cá nhân;
- 12 tháng sau khi đóng: phản ánh về dữ liệu cá nhân;
- 12 tháng: tệp chuỗi nhật ký ĐÃ CẤT. Chuỗi đang dùng không bao giờ bị sửa hay cắt; chỉ báo số bản ghi quá hạn.

Quy tắc an toàn: thứ gì còn một sự vụ mở, một tin chưa thành sự vụ hay một phản ánh chưa hết hạn dùng tới thì giữ. Sự vụ
bị bác bỏ rồi mở lại thì không còn đóng, nên hạn tính lại từ lần đóng sau. Nhật ký ghi trước, rồi tới tệp âm thanh, ảnh,
kho dữ liệu cá nhân, cuối cùng là kho sự vụ. Dừng giữa chừng thì phần chưa xóa vẫn tới hạn và lần chạy sau xóa nốt.
"""

from __future__ import annotations

import json
import logging
import re
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, fields
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import TYPE_CHECKING

from cuunan.domain.enums import DataRequestState
from cuunan.domain.models import PURGED_TEXT, DecisionLogEntry, ExtractedRequest, Incident, RawMessage
from cuunan.domain.state_machine import Actor
from cuunan.extraction.image_models import ImageAttachment
from cuunan.service.fields import CLOSED
from cuunan.service.voice import voice_refs
from cuunan.store.audio import AUDIO_KEEP, AUDIO_REF, AudioVault

if TYPE_CHECKING:
    from cuunan.service.center import CommandCenter
    from cuunan.store.memory import MemoryStore

log = logging.getLogger(__name__)

OP = "retention.run"
ACTION = "RETENTION:PURGED"
PERSONAL_KEEP = AUDIO_KEEP  # 30 ngày: một hạn chung cho tin gốc, kho dữ liệu cá nhân và âm thanh
PURGED_REASON_VI = "lý do chi tiết đã xóa theo hạn lưu"
PURGED_SCENE_VI = "Đã xóa theo hạn lưu"
ARCHIVE_DIR = "ledger-archive"
# Khóa và tệp vừa được cất trong khoảng này có thể thuộc một tin đang vào mà chưa nằm trong kho: chưa xóa
_IN_FLIGHT = timedelta(hours=1)
_CHAIN_FILE = re.compile(r"^ledger-(\d{8}T\d{6}Z)-.+\.jsonl$")
_SESSION_DIR = re.compile(r"^(\d{8}T\d{6})")


@dataclass(frozen=True, slots=True)
class Counts:
    """Số mục theo loại; chỉ có số, không có mã hay nội dung."""

    messages: int = 0  # tin còn nội dung, ô địa chỉ hay vị trí kèm tin
    incidents: int = 0  # sự vụ còn bản chép chữ địa chỉ của tin (vị trí, yêu cầu, thẻ, lý do gộp)
    images: int = 0
    audio: int = 0
    contacts: int = 0  # khóa trong kho dữ liệu cá nhân: số điện thoại, mã tài khoản, tọa độ trong ảnh
    data_requests: int = 0
    ledger_archives: int = 0  # chuỗi nhật ký đã cất

    def as_dict(self) -> dict[str, int]:
        return {f.name: getattr(self, f.name) for f in fields(self)}

    @property
    def total(self) -> int:
        return sum(self.as_dict().values())


@dataclass(frozen=True, slots=True)
class Notes:
    """Thứ không tự xóa, báo để người quản trị biết."""

    messages_without_incident: int = 0  # tin chưa thành sự vụ: chưa ai xử lý xong, nên giữ
    live_ledger_entries: int = (
        0  # bản ghi quá 12 tháng trong chuỗi đang dùng: cất chuỗi thì mới xóa được cả tệp
    )
    unlinked_contacts: int = 0  # số không gắn với tin nào (cán bộ gõ trong ghi chú): giữ khi còn tin sống
    unlinked_images: int = 0  # tệp ảnh không thuộc tin nào của phiên này (làm mới dữ liệu để lại): giữ
    archived_sessions: int = 0  # phiên cũ do ``cuunan.ops.reset`` cất, quá 30 ngày: còn nguyên tin gốc
    unreadable_archives: int = 0  # tệp chuỗi đã cất mà không đọc được giờ của bản ghi cuối: giữ


@dataclass(frozen=True, slots=True)
class Plan:
    at: datetime
    messages: tuple[str, ...]
    incidents: tuple[str, ...]
    images: tuple[str, ...]  # tên tệp trong kho ảnh
    audio: tuple[str, ...]
    contacts: tuple[str, ...]
    data_requests: tuple[str, ...]
    ledger_archives: tuple[Path, ...]
    due_messages: frozenset[str]  # mọi tin của các sự vụ tới hạn, kể cả tin đã xóa nội dung ở lần trước
    notes: Notes

    @property
    def counts(self) -> Counts:
        return Counts(**{f.name: len(getattr(self, f.name)) for f in fields(Counts)})


@dataclass(frozen=True, slots=True)
class Holdings:
    """Những gì đang được giữ. Bàn trực đang chạy và tệp trên đĩa (lệnh chạy thử) cùng cho ra kiểu này."""

    now: datetime
    store: MemoryStore
    images: Mapping[str, ImageAttachment]
    text_contacts: Mapping[str, Iterable[str]]  # mã tin hay mã phản ánh → khóa của các số ghi trong chữ
    other_contacts: frozenset[str]  # khóa liên lạc mà sổ hộ và đợt điểm danh đang dùng
    vault_refs: frozenset[str]
    audio: AudioVault
    media_dir: Path
    ledger: Iterable[DecisionLogEntry]
    state_dir: Path
    late_notes: frozenset[str] = frozenset()  # sự vụ còn giữ ghi chú của một lần đội báo muộn


def closed_at(inc: Incident) -> datetime | None:
    """Lúc sự vụ đóng; ``None`` khi đang mở. Lần cập nhật cuối của một sự vụ đã đóng không sớm hơn lúc đóng."""
    return inc.last_update_at if inc.state in CLOSED else None


def a_year_before(at: datetime) -> datetime:
    """12 tháng trước; 29/2 thì tính về 28/2."""
    try:
        return at.replace(year=at.year - 1)
    except ValueError:
        return at.replace(year=at.year - 1, day=28)


# ---------------------------------------------------------------------- lập kế hoạch
def plan_of(h: Holdings) -> Plan:
    """Mục nào tới hạn lúc ``h.now``. Không sửa gì."""
    store, year_ago = h.store, a_year_before(h.now)
    due_incidents = {
        i.incident_id
        for i in store.incidents.values()
        if (at := closed_at(i)) is not None and at + PERSONAL_KEEP <= h.now
    }
    due = frozenset(m for m, iid in store.msg_to_incident.items() if iid in due_incidents)
    live = [m for m in store.messages.values() if m.msg_id not in due]
    due_requests = {
        r.request_id
        for r in store.data_requests.values()
        if r.state == DataRequestState.DA_DONG and r.closed_at is not None and r.closed_at <= year_ago
    }
    contacts, unlinked = _due_contacts(h, due, live, due_requests)
    archives, unreadable = _due_archives(h.state_dir / ARCHIVE_DIR, year_ago)
    return Plan(
        at=h.now,
        messages=tuple(
            sorted(m for m in due if (msg := store.messages.get(m)) is not None and not _is_purged(msg))
        ),
        incidents=tuple(
            sorted(
                i
                for i in due_incidents
                if i in h.late_notes or _has_place_text(store, store.incidents[i], due)
            )
        ),
        images=_due_images(h, due),
        audio=_due_audio(h, due, live),
        contacts=contacts,
        data_requests=tuple(sorted(due_requests)),
        ledger_archives=archives,
        due_messages=due,
        notes=Notes(
            messages_without_incident=sum(m.msg_id not in store.msg_to_incident for m in live),
            live_ledger_entries=sum(e.at <= year_ago for e in h.ledger),
            unlinked_contacts=unlinked,
            unlinked_images=_unlinked_images(h),
            archived_sessions=_old_sessions(h.state_dir / "archive", h.now),
            unreadable_archives=unreadable,
        ),
    )


def _is_purged(msg: RawMessage) -> bool:
    return msg.text == PURGED_TEXT and msg.address_hint is None and msg.reported_location is None


def _own_reports(store: MemoryStore, inc: Incident) -> set[str]:
    """Tin của người dân mà sự vụ này còn chép chữ; sự vụ kiểm tra hộ không có tin nào."""
    return {r for r in inc.report_ids if r in store.messages}


def _has_place_text(store: MemoryStore, inc: Incident, due: frozenset[str]) -> bool:
    """Sự vụ bị gộp tay vẫn giữ bản chép chữ của tin nay thuộc sự vụ khác: chỉ xóa khi mọi tin đó đều tới hạn."""
    own = _own_reports(store, inc)
    if not own or not own <= due:
        return False
    return (
        inc.location.raw_text != ""
        or any(r.location.raw_text != "" for r in inc.requests)
        or any(c.reasons != [PURGED_REASON_VI] for c in inc.possible_duplicates)
        or any(c.incident_id == inc.incident_id and c.raw_place_text for c in store.cards.values())
    )


def _due_images(h: Holdings, due: frozenset[str]) -> tuple[str, ...]:
    held = {a.stored_ref for a in h.images.values() if a.msg_id not in due}
    files = {a.stored_ref for a in h.images.values()} - held  # một tệp có thể thuộc nhiều tin
    return tuple(sorted(f for f in files if (h.media_dir / f).exists()))


def _unlinked_images(h: Holdings) -> int:
    known = {a.stored_ref for a in h.images.values()}
    return sum(f.name not in known for f in h.media_dir.iterdir()) if h.media_dir.is_dir() else 0


def _due_audio(h: Holdings, due: frozenset[str], live: list[RawMessage]) -> tuple[str, ...]:
    """Âm thanh của tin tới hạn, và âm thanh không thuộc tin nào đã quá hạn riêng của nó."""
    held = {ref for m in live for ref in voice_refs(m)}
    return tuple(ref for ref in h.audio.due_for_purge(h.now) if ref not in held)


def _due_contacts(
    h: Holdings, due: frozenset[str], live: list[RawMessage], due_requests: set[str]
) -> tuple[tuple[str, ...], int]:
    """(khóa tới hạn, số khóa không gắn với bản ghi nào mà chưa xóa được)."""
    store = h.store
    held: set[str | None] = {m.contact_ref for m in live} | set(h.other_contacts)
    wanted: set[str | None] = {store.messages[m].contact_ref for m in due if m in store.messages}
    for inc in store.incidents.values():
        for r in inc.requests:
            (wanted if r.report_id in due else held).add(r.contact_ref)
    for att in h.images.values():
        (wanted if att.msg_id in due else held).add(att.geo_ref)
    # Số của người phản ánh theo hạn của phản ánh (docs/minh-bach/dpia.md)
    for dsr in store.data_requests.values():
        (wanted if dsr.request_id in due_requests else held).add(dsr.contact_ref)
    for owner_id, refs in h.text_contacts.items():
        (wanted if owner_id in due or owner_id in due_requests else held).update(refs)
    # Tin ra còn chờ gửi không giữ thêm khóa nào: người nhận của nó luôn là người gửi của một tin hay phản ánh ở trên, và
    # tin chờ của một sự vụ đã đóng 30 ngày thì không còn đúng để gửi.
    # Số ghi kèm một tài khoản nhắn tin (``<khóa>/phone``) đi theo tài khoản đó.
    owner = {ref: ref.removesuffix("/phone") for ref in h.vault_refs}
    over_due = {ref for ref, of in owner.items() if of in wanted and of not in held}
    unlinked = {ref for ref, of in owner.items() if of not in wanted and of not in held}
    if live or len(store.data_requests) > len(due_requests):
        return tuple(sorted(over_due)), len(unlinked)  # không biết số thuộc tin nào: có thể là của tin sống
    return tuple(sorted(over_due | unlinked)), 0


def _due_archives(root: Path, year_ago: datetime) -> tuple[tuple[Path, ...], int]:
    """Chuỗi đã cất mà cả bản ghi cuối lẫn lần cất đều quá 12 tháng. Giờ bản ghi có thể là giờ kịch bản, nên xét cả hai."""
    out, unreadable = [], 0
    for path in sorted(root.glob("ledger-*.jsonl")) if root.is_dir() else ():
        named = _CHAIN_FILE.match(path.name)
        try:
            sealed = datetime.strptime(named[1], "%Y%m%dT%H%M%SZ").replace(tzinfo=UTC) if named else None
            last = datetime.fromisoformat(json.loads(_last_line(path))["at"])
        except (OSError, ValueError, KeyError, TypeError):
            sealed = last = None
        if sealed is None or last is None:
            unreadable += 1
        elif max(sealed, last) <= year_ago:
            out.append(path)
    return tuple(out), unreadable


def _last_line(path: Path) -> str:
    last = ""
    with path.open(encoding="utf-8") as fh:
        for line in fh:
            last = line if line.strip() else last
    return last


def _old_sessions(root: Path, now: datetime) -> int:
    """Phiên cũ đã cất nguyên vẹn (``cuunan.ops.reset``) quá 30 ngày."""
    count = 0
    for item in root.iterdir() if root.is_dir() else ():
        stamp = _SESSION_DIR.match(item.name)
        if stamp is not None and item.is_dir():
            at = datetime.strptime(stamp[1], "%Y%m%dT%H%M%S").astimezone()
            count += at + PERSONAL_KEEP <= now
    return count


# ---------------------------------------------------------------------- xóa
class RetentionService:
    def __init__(self, center: CommandCenter) -> None:
        self._c = center

    def plan(self, actor: Actor) -> Plan:
        """Chạy thử: mục nào tới hạn, không xóa gì."""
        with self._c.store.lock:
            self._c.check_role(OP, actor, None, "xem dữ liệu tới hạn xóa")
            return plan_of(self._holdings())

    def apply(self, actor: Actor) -> tuple[Plan, int]:
        """Xóa mọi mục tới hạn; trả (kế hoạch vừa làm, số tệp chưa xóa được). Đúng một bản ghi ``RETENTION:PURGED``, chỉ
        có số đếm. Tệp đang bị chương trình khác mở thì để lại, và lần chạy sau vẫn thấy nó tới hạn."""
        c = self._c
        with c.store.lock:
            c.check_role(OP, actor)
            plan = plan_of(self._holdings())
            c.ledger.append(
                actor_kind=actor.kind,
                actor_id=actor.actor_id,
                action=ACTION,
                payload={
                    "role": actor.role.value if actor.role else None,
                    **plan.counts.as_dict(),
                    "live_ledger_entries": plan.notes.live_ledger_entries,
                },
                at=plan.at,
            )
            left = self._purge_files(plan)
            c.vault.remove(plan.contacts, put_before=plan.at - _IN_FLIGHT)
            self._purge_store(plan)
            c.store.compact()
            return plan, left

    def _holdings(self) -> Holdings:
        c = self._c
        contacts = [
            *(h.contact_ref for h in c.households._households.values()),
            *(t.contact_ref for t in c.checkin._targets.values()),
            *(i.message.contact_ref for i in c.checkin._outbox.values()),
            *(s.contact_ref for s in c.checkin._schedule.values()),
        ]
        return Holdings(
            now=c.now(),
            store=c.store,
            images=c.images.attachments,
            text_contacts=c._text_contacts,
            other_contacts=frozenset(r for r in contacts if r),
            vault_refs=frozenset(c.vault.refs()),
            audio=c.audio,
            media_dir=c.images.media.root,
            ledger=c.ledger,
            state_dir=c.settings.state_dir,
            late_notes=c.team_presses.with_notes(),
        )

    def _purge_files(self, plan: Plan) -> int:
        """Tệp âm thanh, ảnh và chuỗi nhật ký đã cất; trả số tệp chưa xóa được."""
        c, left = self._c, 0
        steps = [
            *((self._drop_audio, (ref,), {}) for ref in plan.audio),
            *((c.images.media.remove, (ref,), {"put_before": plan.at - _IN_FLIGHT}) for ref in plan.images),
            *((_drop_chain, (path,), {}) for path in plan.ledger_archives),
        ]
        for step, args, kwargs in steps:
            try:
                step(*args, **kwargs)
            except OSError as exc:
                left += 1
                log.warning(
                    "chưa xóa được một tệp quá hạn lưu (%s); lần chạy sau thử lại", type(exc).__name__
                )
        return left

    def _drop_audio(self, ref: str) -> None:
        """Bộ đệm phiên âm (chữ chưa che) trước, âm thanh sau: bước đầu hỏng thì lần chạy sau vẫn thấy âm thanh tới hạn."""
        if not self._c.asr.forget(ref.removeprefix(AUDIO_REF)):
            raise OSError("bộ đệm phiên âm chưa ghi lại được")
        self._c.audio.purge(ref)

    def _purge_store(self, plan: Plan) -> None:
        c, store, due = self._c, self._c.store, plan.due_messages
        for msg_id in plan.messages:
            store.messages[msg_id] = store.messages[msg_id].model_copy(
                update={"text": PURGED_TEXT, "address_hint": None, "reported_location": None}
            )
        for msg_id in due:
            if (req := c._requests.get(msg_id)) is not None:
                c._requests[msg_id] = _without_place(req)
            c._merge_reasons.pop(msg_id, None)
            store.transcripts.pop(msg_id, None)
            store.reread_flags.pop(msg_id, None)
            for image_id in c.images._by_msg.get(msg_id, ()):
                if (seen := c.images.observations.get(image_id)) is not None:
                    c.images.observations[image_id] = seen.model_copy(update={"scene_vi": PURGED_SCENE_VI})
        for idem in [k for k, (msg_id, _) in store.idempotency.items() if msg_id in due]:
            del store.idempotency[idem]  # khóa có thể mang mã người dùng của kênh, băm nội dung dò ngược được
        for incident_id in plan.incidents:
            self._purge_incident(store.incidents[incident_id])
        for request_id in plan.data_requests:
            del store.data_requests[request_id]
            c._text_contacts.pop(request_id, None)
        for incident_id in plan.incidents:
            c._emit(store.incidents[incident_id])

    def _purge_incident(self, inc: Incident) -> None:
        store = self._c.store
        self._c.team_presses.purge_notes(inc.incident_id)
        inc.requests = [_without_place(r) for r in inc.requests]
        inc.location = inc.location.model_copy(update=_NO_PLACE_WORDS)
        store.drop_place_words(inc.incident_id)
        inc.possible_duplicates = [
            d.model_copy(update={"reasons": [PURGED_REASON_VI]}) for d in inc.possible_duplicates
        ]
        for card_id, card in store.cards.items():
            if card.incident_id == inc.incident_id and (card.raw_place_text or card.place_note_vi):
                store.cards[card_id] = card.model_copy(update={"raw_place_text": None, "place_note_vi": None})
        # Hồ sơ so khớp của bộ gộp trùng chép từ chữ của tin. Mọi tin của sự vụ đã xóa nội dung nên không còn gì để dựng.
        self._c.dedup.rebuild(inc.incident_id, ())
        self._c.interop.forget(inc.incident_id)  # F36: thẻ gửi bàn 113 mô phỏng mang vị trí của sự vụ


_NO_PLACE_WORDS = {"raw_text": "", "hamlet_vi": None}  # chữ người gửi dùng để tả chỗ ở


def _without_place(req: ExtractedRequest) -> ExtractedRequest:
    return req.model_copy(update={"location": req.location.model_copy(update=_NO_PLACE_WORDS)})


def _drop_chain(path: Path) -> None:
    """Kho đã niêm trước, tệp JSONL sau: còn tệp JSONL thì lần chạy sau vẫn tính được hạn của chuỗi."""
    path.with_suffix(".sqlite3").unlink(missing_ok=True)
    path.unlink()
