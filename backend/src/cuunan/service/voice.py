"""Tin thoại: nhận, phiên âm, cờ "đọc lại", nghe lại và xóa (F20 US2, US3, US5).

Tin thoại được ghi nhận và có mã phiếu trước khi phiên âm. Phiên âm chạy ngoài khóa kho, ở bước trích xuất của đồ thị tiếp
nhận; chưa nghe được (chưa bật, tệp hỏng, quá dài) thì tin giữ văn bản giữ chỗ, vào hàng "Cần người xem" và âm thanh còn
nguyên để người nghe.

Âm thanh nhận ra được người nói, nên chỉ ``truc_xa`` và ``chi_huy`` nghe, chỉ ``quan_tri`` xóa và xóa thì phải có lý do.
Nhật ký chỉ giữ mã băm và lý do. Hạn lưu là 30 ngày SAU KHI ĐÓNG sự vụ (Vai A duyệt 23/12/2026,
``docs/minh-bach/chinh-sach-luu-giu.md``): sự vụ còn mở thì tin thoại chưa quá hạn dù nhận đã lâu.
"""

from __future__ import annotations

import hashlib
import json
import logging
from collections.abc import Collection, Sequence
from dataclasses import dataclass, replace
from datetime import datetime
from typing import TYPE_CHECKING, Any, Literal

from cuunan.domain.enums import ActorKind, Channel, IncidentState, SenderKind
from cuunan.domain.models import (
    TRANSCRIPT_PLACEHOLDER_VI,
    ExtractedRequest,
    Incident,
    RawMessage,
    RereadField,
    Transcript,
    TranscriptSegment,
)
from cuunan.domain.state_machine import TERMINAL, Actor
from cuunan.extraction.asr import Heard, UnheardReason
from cuunan.extraction.reread import critical_confidence, reread_flags
from cuunan.intake.channels.attachments import sniff
from cuunan.intake.models import IntakeReceipt
from cuunan.nlp.normalize import LANDLINE, PHONE, PiiVault, redact_phones, to_nfc_clean
from cuunan.nlp.own_words import own_words
from cuunan.nlp.spoken_numbers import digits_from_speech
from cuunan.store.audio import AUDIO_KEEP, AUDIO_MIMES, AUDIO_REF, AudioNotFoundError, AudioPurgedError

if TYPE_CHECKING:
    from cuunan.extraction.service import ExtractionOutcome
    from cuunan.service.center import CommandCenter

log = logging.getLogger(__name__)

LISTEN_OP = "voice.listen"
PURGE_OP = "voice.purge"
PurgeReason = Literal["het_han_luu", "rut_dong_y", "khac"]
PURGED_VI = "Âm thanh đã xóa theo hạn lưu"
_CLOSED = TERMINAL | {IncidentState.REJECTED}
VOICE_LABEL = "[Tin thoại]"
_TOO_LARGE = "[Tin thoại quá lớn, không nhận được]"
_NOT_AUDIO = "[Tin thoại không đọc được]"
_LOST = "[Tin thoại "  # nhãn của tin thoại không giữ được âm thanh, cả nhãn của bộ nối kênh ("[Tin thoại không tải được]")
_READ_ALL = 10_000  # trần của ``RawMessage.text``
_MAX_CUT = 5  # một số điện thoại đọc chậm có thể nằm trên tới năm đoạn liền nhau
CALLBACK_QUESTIONS = ("Ai đang gặp nạn?", "Ở đâu, gần mốc nào?", "Mấy người?", "Nguy hiểm gì ngay lúc này?")


def _not_found(what: str) -> KeyError:
    from cuunan.service.center import NotFoundError  # center nạp mô-đun này

    return NotFoundError(what)


class VoiceKeptError(ValueError):
    """Xóa với lý do hết hạn lưu mà âm thanh chưa quá hạn (HTTP 409)."""


def voice_refs(msg: RawMessage | None) -> list[str]:
    return [a for a in msg.attachments if a.startswith(AUDIO_REF)] if msg is not None else []


# Hộp chứa cả phim lẫn tiếng: ``sniff`` không coi là tin thoại, nhưng tệp gửi vào đây thì người gửi bảo đó là tin thoại.
# Điện thoại hay ghi bằng ba dạng này; khai sai kiểu mà bỏ tệp là mất lời kêu cứu.
_CONTAINERS = ((0, b"\x1a\x45\xdf\xa3", "audio/webm"), (4, b"ftyp", "audio/mp4"), (0, b"fLaC", "audio/flac"))


def audio_mime(data: bytes, declared: str) -> str | None:
    """Kiểu của tệp theo nội dung; không nhận ra thì theo kiểu bên gửi khai, nếu đó là một kiểu âm thanh kho nhận.
    ``None``: không phải âm thanh."""
    kind, mime = sniff(data)
    if kind != "file":
        return mime if kind == "voice" else None
    for at, sign, boxed in _CONTAINERS:
        if data.startswith(sign, at):
            return boxed
    base = declared.split(";", 1)[0].strip().lower()
    return base if base in AUDIO_MIMES else None


def with_transcript(text: str, said: str) -> str:
    """Đặt bản phiên âm vào văn bản của tin, trên dòng riêng, thay nhãn "[Tin thoại]" hoặc văn bản giữ chỗ của lần trước.
    Chữ người gửi gõ kèm được giữ nguyên."""
    mark = next((m for m in (TRANSCRIPT_PLACEHOLDER_VI, VOICE_LABEL) if m in text), None)
    before, _, after = text.partition(mark) if mark else (text, "", "")
    return "\n".join(part for part in (before.strip(), said, after.strip()) if part)


def _phones(segments: Sequence[TranscriptSegment]) -> int:
    said = digits_from_speech(" ".join(s.text for s in segments))
    return sum(1 for _ in PHONE.finditer(said)) + sum(1 for _ in LANDLINE.finditer(PHONE.sub(" ", said)))


def _join_cut_phones(segments: Sequence[TranscriptSegment]) -> list[TranscriptSegment]:
    """Ghép các đoạn liền nhau khi chỉ đọc chung mới ra số điện thoại: người gọi đọc số chậm thì bộ nhận dạng cắt số làm
    nhiều đoạn, che từng đoạn riêng sẽ để lọt."""
    out: list[TranscriptSegment] = []
    left = list(segments)
    while left:
        size = 1
        for n in range(2, min(_MAX_CUT, len(left)) + 1):
            run = left[:n]
            if any(s.unclear or s.speaker != run[0].speaker for s in run):
                break
            if _phones(run) > _phones(run[:1]) + _phones(run[1:]):  # số bắt đầu ngay ở đoạn đầu
                size = n
                break
        head = left[0]
        if size > 1:
            run = left[:size]
            head = head.model_copy(
                update={
                    "end_s": run[-1].end_s,
                    "text": " ".join(s.text for s in run),
                    "confidence": min(s.confidence for s in run),
                }
            )
        out.append(head)
        left = left[size:]
    return out


def masked(
    segments: Sequence[TranscriptSegment], vault: PiiVault
) -> tuple[list[TranscriptSegment], list[str]]:
    """Các đoạn đã che số điện thoại, kể cả số đọc bằng lời, và khóa liên lạc của các số đó (AC-F20-20)."""
    out: list[TranscriptSegment] = []
    refs: list[str] = []
    for s in _join_cut_phones(segments):
        text, found = redact_phones(digits_from_speech(s.text), vault)
        out.append(s.model_copy(update={"text": text}))
        refs += found
    return out, refs


@dataclass(frozen=True, slots=True)
class VoiceReceipt:
    """Biên nhận của một tin thoại tải lên. ``status`` là ``giu_cho`` khi đã biết ngay là phải chờ người nghe."""

    receipt: IntakeReceipt
    status: Literal["dang_xu_ly", "xong", "giu_cho"]


class VoiceService:
    def __init__(self, center: CommandCenter) -> None:
        self._c = center
        self._unheard: dict[
            str, UnheardReason
        ] = {}  # tin chưa nghe được, chờ bước ghi đưa vào "Cần người xem"

    # ------------------------------------------------------------------ nhận tin thoại (AC-F20-01, AC-F20-10)
    def ingest(
        self,
        audio: bytes,
        declared_mime: str,
        channel: Channel,
        *,
        sender_kind: SenderKind = SenderKind.KHONG_RO,
        phone: str | None = None,
        idempotency_key: str | None = None,
        too_large: bool = False,
    ) -> VoiceReceipt:
        """Cất âm thanh, lưu tin, cấp mã phiếu và xếp hàng; không chờ phiên âm và không bao giờ từ chối.

        ``too_large``: bên nhận đã thôi đọc giữa chừng, ``audio`` không đủ nên không giữ; tin vẫn được ghi nhận."""
        if not audio and not too_large:
            raise ValueError("thiếu tệp âm thanh")
        c = self._c
        mime = None if too_large else audio_mime(audio, declared_mime)
        label = VOICE_LABEL if mime else _TOO_LARGE if too_large else _NOT_AUDIO
        with c.store.lock:
            seen = idempotency_key is not None and c.already_received(channel, idempotency_key)
            refs = [c.audio.put(audio, mime, c.now() + AUDIO_KEEP)] if mime else []
            receipt = c.accept(
                label,
                channel,
                sender_kind=sender_kind,
                phone=phone,
                idempotency_key=idempotency_key,
                audio_refs=refs,
            )
            if not isinstance(receipt, IntakeReceipt):
                raise RuntimeError("nhãn tin thoại không thể là câu trả lời ngắn hay tin phản ánh")
            msg_id = receipt.msg_id
            if not refs and not seen:
                c.ledger.append(
                    actor_kind=ActorKind.SYSTEM,
                    actor_id="cong-tiep-nhan",
                    action="MSG:ATTACHMENT_REJECTED",
                    payload={"msg_id": msg_id, "channel": channel.value, "files": [label]},
                    at=c.now(),
                )
            known = c.store.transcripts.get(msg_id)
            if known is not None:
                return VoiceReceipt(receipt, "giu_cho" if known.placeholder else "xong")
            return VoiceReceipt(receipt, "dang_xu_ly" if refs and c.asr.takes(len(audio)) else "giu_cho")

    # ------------------------------------------------------------------ phiên âm (AC-F20-01, 08, 10, 20)
    def transcribe(self, msg_id: str) -> None:
        """(NGOÀI khóa kho) Nghe tin thoại của tin rồi ghi bản phiên âm, văn bản đã che số và một bản ``TRANSCRIBE``.

        Tin đã có bản phiên âm thì thôi, trừ bản giữ chỗ: chạy lại một tin "Cần người xem" là nghe lại. Tin có nhiều tin
        thoại thì chỉ tin đầu được phiên âm, phần còn lại chờ người. Không bao giờ ném lỗi: hỏng thì tin chờ người nghe."""
        try:
            self._listen(msg_id)
        except Exception as exc:  # không ghi thông điệp lỗi: nó có thể chứa lời người gọi
            log.error("bước phiên âm lỗi (%s), tin chờ người nghe", type(exc).__name__)
            self._unheard[msg_id] = "khong_nghe_ra"

    def _listen(self, msg_id: str) -> None:
        c = self._c
        with c.store.lock:
            msg = c.store.messages.get(msg_id)
            refs = voice_refs(msg)
            if msg is not None and not refs and _LOST in msg.text:
                self._unheard[msg_id] = "khong_co_am_thanh"
            known = c.store.transcripts.get(msg_id)
            if known is not None and not known.placeholder:
                if len(refs) > 1:  # vẫn chưa ai nghe các tin thoại sau tin đầu
                    self._unheard[msg_id] = "khong_nghe_ra"
                return
            if not refs:
                return
            boot, recogniser = c.store.boot_id, c.asr
            try:
                sha256 = c.audio.sha256(refs[0])
            except AudioNotFoundError:  # tệp mất trên đĩa: không còn gì để nghe, phải gọi lại
                self._unheard[msg_id] = "khong_co_am_thanh"
                return
            try:
                audio = c.audio.get(refs[0])
            except AudioPurgedError:
                audio = None
        heard = (
            recogniser.recognise(audio, sha256)
            if audio is not None
            else Heard("none", "-", "-", unheard="khong_nghe_ra")
        )
        with c.store.lock:
            if c.audio.is_purged(refs[0]):  # âm thanh vừa bị xóa trong lúc máy nghe
                recogniser.forget(sha256)
            msg = c.store.messages.get(msg_id)
            if c.store.boot_id != boot or msg is None:
                return  # dữ liệu vừa được làm mới
            self._keep(msg, refs, sha256, heard)

    def _keep(self, msg: RawMessage, refs: list[str], sha256: str, heard: Heard) -> None:
        """(Đang giữ khóa kho) Che số rồi mới lưu; nhật ký chỉ có mã băm và số đo."""
        c = self._c
        segments, phones = masked(heard.segments, c.vault)
        transcript = Transcript(
            msg_id=msg.msg_id,
            audio_ref=refs[0],
            audio_sha256=sha256,
            duration_s=heard.duration_s,
            segments=segments,
            engine=heard.engine,
            model_version=heard.model_version,
            params_version=heard.params_version,
            source=heard.source,
            synthetic=c.data_synthetic,
            placeholder=heard.unheard is not None,
        )
        updated = msg.model_copy(
            update={
                "text": with_transcript(msg.text, transcript.text),
                "contact_ref": c._contact_of(None, msg.contact_ref, phones),
            }
        )
        c.store.transcripts[msg.msg_id] = transcript
        c.store.messages[msg.msg_id] = updated
        if phones:  # số đọc trong lời nói: lệnh xóa theo hạn cần biết nó thuộc tin nào
            c._text_contacts[msg.msg_id] = tuple(
                dict.fromkeys((*c._text_contacts.get(msg.msg_id, ()), *phones))
            )
        if heard.unheard is not None:
            self._unheard[msg.msg_id] = heard.unheard
        elif len(refs) > 1:
            self._unheard[msg.msg_id] = "khong_nghe_ra"
        else:
            self._unheard.pop(msg.msg_id, None)
        clear = [s.confidence for s in segments if s.text and not s.unclear]
        ran = heard.model_version != "-"  # máy đã thử nghe, không phải chưa bật
        c.ledger.append(
            actor_kind=ActorKind.MODEL if ran else ActorKind.SYSTEM,
            actor_id="nhan-dang-giong-noi",
            action="TRANSCRIBE",
            payload={
                "msg_id": msg.msg_id,
                "audio_sha256_16": sha256[:16],
                "duration_s": transcript.duration_s,
                "segments": len(segments),
                "unclear_segments": sum(s.unclear for s in segments),
                "min_confidence": round(min(clear), 3) if clear else None,
                "mean_confidence": round(sum(clear) / len(clear), 3) if clear else None,
                "engine": heard.engine,
                "model_version": heard.model_version,
                "params_version": heard.params_version,
                "source": transcript.source.value,
                "placeholder": transcript.placeholder,
                **({"reason": heard.unheard} if heard.unheard else {}),
            },
            model_version=heard.model_version if ran else None,
            at=c.now(),
        )
        c._note_truncation(updated)

    def read_limit(self, msg_id: str) -> int:
        """Bao nhiêu ký tự đầu của tin vào trích xuất. Bản phiên âm đã bị chặn theo giây nên được đọc hết: hai phút nói dài
        hơn mức của tin chữ, và lời "nước tới cổ" có thể nằm ở câu cuối."""
        heard = self._c.store.transcripts.get(msg_id)
        return self._c.settings.intake_extract_max_chars if heard is None or heard.placeholder else _READ_ALL

    def nothing_to_read(self, msg: RawMessage) -> bool:
        """Tin thoại chưa thành chữ và không có chữ gửi kèm: hỏi mô hình ngôn ngữ thì nó chỉ có thể bịa."""
        return (bool(voice_refs(msg)) or _LOST in msg.text) and not own_words(msg.text)

    def stays_here(self, msg_id: str) -> bool:
        """FR-017: bản phiên âm không đánh dấu tổng hợp thì không mô hình nào ngoài máy này được đọc; bước che chưa bắt
        được tên người, địa chỉ và số máy bàn."""
        heard = self._c.store.transcripts.get(msg_id)
        return heard is not None and not heard.placeholder and not heard.synthetic

    def cap(self, msg_id: str, outcome: ExtractionOutcome) -> ExtractionOutcome:
        """AC-F20-11: độ chắc của phiếu không lớn hơn độ tin cậy nhỏ nhất của các đoạn chứa trường quan trọng."""
        heard = self._c.store.transcripts.get(msg_id)
        limit = critical_confidence(heard) if heard is not None and not heard.placeholder else None
        if limit is None or limit >= outcome.request.extraction_confidence:
            return outcome
        req = ExtractedRequest.model_validate(
            {**outcome.request.model_dump(), "extraction_confidence": round(limit, 2)}
        )
        return replace(outcome, request=req, capped_by_transcript=True)

    # ------------------------------------------------------------------ cờ "đọc lại" (AC-F20-03, 14, 15)
    def flag_unsure(self, msg_id: str, req: ExtractedRequest) -> None:
        """(Đang giữ khóa kho) Gắn cờ cho trường nghe không chắc; tin chưa nghe được thì báo hàng "Cần người xem". Cờ
        người trực đã xử lý thì giữ khi chạy lại tin."""
        c = self._c
        if (why := self._unheard.pop(msg_id, None)) is not None:
            c.needs_review.note(msg_id, why, 0)
        msg = c.store.messages.get(msg_id)
        if msg is None:
            return
        text = msg.text[: self.read_limit(msg_id)]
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

    def settle_flags(
        self, inc: Incident, fields: Collection[RereadField], status: Literal["confirmed", "corrected"]
    ) -> None:
        """(Đang giữ khóa kho) Người trực đã đọc lại với người gọi: cờ đang mở của các trường này đổi trạng thái (AC-F20-16).
        Bản phiên âm và âm thanh không đổi."""
        flags = self._c.store.reread_flags
        for msg_id in {r.report_id for r in inc.requests} & set(flags):
            flags[msg_id] = [
                f.model_copy(update={"status": status}) if f.status == "open" and f.field in fields else f
                for f in flags[msg_id]
            ]

    def open_flags(self, inc: Incident) -> set[RereadField]:
        flags = self._c.store.reread_flags
        return {f.field for r in inc.requests for f in flags.get(r.report_id, ()) if f.status == "open"}

    def reread_marks(self, inc: Incident) -> dict[RereadField, str]:
        """Dấu của thứ người trực đang thấy ở mỗi trường còn cờ mở: giá trị hiện tại và nội dung các cờ. Xác nhận phải
        kèm đúng dấu này, để tin mới đến giữa lúc đọc lại và lúc bấm lưu không được xác nhận theo."""
        loc = inc.location
        values: dict[RereadField, Any] = {
            "people_count": inc.people_count,
            "location": [loc.commune_code, loc.lat, loc.lon],
            "hazard": [h.value for h in inc.hazards],
            "vulnerable": [v.value for v in inc.vulnerable],
            "age": [v.value for v in inc.vulnerable],
        }
        flags = self._c.store.reread_flags
        seen: dict[RereadField, list[list[Any]]] = {}
        for msg_id in sorted({r.report_id for r in inc.requests} & set(flags)):
            for f in flags[msg_id]:
                if f.status == "open":
                    seen.setdefault(f.field, []).append([msg_id, f.reason, f.heard, f.chosen])
        return {
            field: hashlib.sha256(json.dumps([values[field], rows], ensure_ascii=False).encode()).hexdigest()[
                :16
            ]
            for field, rows in seen.items()
        }

    def unsure_fields(self, msg_id: str) -> list[str]:
        """Tên các trường còn cờ mở của tin, cho bản ghi ``EXTRACT``."""
        return [f.field for f in self._c.store.reread_flags.get(msg_id, ()) if f.status == "open"]

    def decorate(self, view: dict[str, Any]) -> None:
        """Thêm bản phiên âm, cờ và bốn câu hỏi gọi lại vào chi tiết sự vụ, chỉ cho người được đọc văn bản tin."""
        store = self._c.store
        for row in view.get("requests", []):
            msg_id = row["report_id"]
            row["reread"] = [f.model_dump(mode="json") for f in store.reread_flags.get(msg_id, ())]
            heard = store.transcripts.get(msg_id)
            row["transcript"] = (
                None
                if heard is None
                else {
                    # Khóa âm thanh và mã băm không ra khỏi máy chủ (AC-F20-19)
                    **heard.model_dump(mode="json", exclude={"msg_id", "audio_ref", "audio_sha256"}),
                    "audio_available": heard.audio_ref is not None
                    and not self._c.audio.is_purged(heard.audio_ref),
                    "reread_fields": self.unsure_fields(msg_id),
                }
            )
        if any(
            f["field"] == "location" and f["status"] == "open" for r in view["requests"] for f in r["reread"]
        ):
            view["callback_questions"] = list(CALLBACK_QUESTIONS)
        if marks := self.reread_marks(store.incidents[view["incident_id"]]):
            view["reread_marks"] = marks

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
            try:
                return self._c.audio.get(refs[index]), self._c.audio.mime(refs[index])
            except AudioNotFoundError:
                raise _not_found(f"{msg_id}: tệp tin thoại không còn trong kho") from None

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
            for ref in refs:  # bộ đệm phiên âm có chữ chưa che của đúng âm thanh này
                self._c.asr.forget(ref.removeprefix(AUDIO_REF))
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
