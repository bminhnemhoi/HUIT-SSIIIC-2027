"""Cập nhật kênh và cổng nhận cho bộ nối (F05 T029, T032; contracts/channel-adapter.md, data-model.md mục 2.2, 2.3).

``ChannelUpdate`` chưa che số và mang mã người dùng của kênh, nên chỉ sống trong bộ nhớ: không ghi xuống đĩa, nhật ký hay
hàng đợi. Cổng biến nó thành ``RawMessage`` qua ``CommandCenter.accept`` (che số, idempotency theo mã cập nhật, biên nhận).
"""

from __future__ import annotations

import hashlib
import hmac
import logging
import re
from typing import TYPE_CHECKING, Any, Protocol

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, field_validator, model_validator

from cuunan.comms.templates import APPROVED_TEMPLATES, render
from cuunan.domain.enums import ActorKind, Channel
from cuunan.domain.models import CitizenMessage, ProposedAction, ReportedLocation
from cuunan.intake.channels.attachments import (
    MAX_ATTACHMENTS_PER_MESSAGE,
    AttachmentKind,
    AttachmentRejectedError,
    AttachmentStore,
    StoredAttachment,
)
from cuunan.intake.channels.journal import ChannelJournal
from cuunan.intake.channels.seal import SealError, seal, unseal

if TYPE_CHECKING:
    from cuunan.intake.models import IntakeReceipt
    from cuunan.service.center import CommandCenter

log = logging.getLogger(__name__)

ADAPTER_CHANNELS = frozenset({Channel.ZALO, Channel.TELEGRAM, Channel.SMS})

# Mã lỗi gửi được phép vào sổ cái và nhật ký (rà soát vòng 7, phát hiện 6). Chuỗi lỗi khác của cổng (có thể mang số
# điện thoại hay chẩn đoán nội bộ) thành "loi_khac".
SAFE_SEND_ERRORS = frozenset(
    {
        "ConnectionError",
        "TimeoutError",
        "OSError",
        "qua_2000_ky_tu",
        "mau_chua_co_ban_sms",
        "ban_sms_qua_dai_hoac_co_dau",
        "co_dau",
        "qua_160_ky_tu",
    }
)
_SAFE_ERROR_PATTERN = re.compile(r"zalo_\d{3}")


def safe_error(error: str | None) -> str | None:
    if error is None or error in SAFE_SEND_ERRORS or _SAFE_ERROR_PATTERN.fullmatch(error):
        return error
    return "loi_khac"


def update_ref(update: ChannelUpdate, key: bytes) -> str:
    """Mã cập nhật đưa vào ``source_ref`` và khóa chống trùng.

    Mã tin của cổng SMS có thể chứa số điện thoại (ít khả năng, băm thuần dò ngược được): dùng HMAC-SHA256 với khóa
    liên lạc của máy (``contact.key`` trong ``state_dir``, giữ qua khởi động lại nên khóa chống trùng vẫn khớp).
    """
    if update.channel == Channel.SMS:
        return "h" + hmac.new(key, update.update_id.encode("utf-8"), hashlib.sha256).hexdigest()[:24]
    return update.update_id


_ACTOR = "cong-tiep-nhan"


class AttachmentIn(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    data: bytes = Field(repr=False)
    declared_type: str | None = None  # loại do kênh khai; chỉ tham khảo
    kind_hint: AttachmentKind | None = None  # loại theo sự kiện của kênh; chỉ để ghi nhãn khi tệp bị từ chối


class ChannelUpdate(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    channel: Channel
    update_id: str = Field(min_length=1)
    text: str = Field(default="", repr=False)
    pinned_location: ReportedLocation | None = None
    attachments: tuple[AttachmentIn, ...] = Field(default=(), max_length=MAX_ATTACHMENTS_PER_MESSAGE)
    sender_contact: str | None = Field(default=None, repr=False)  # số hoặc mã người dùng của kênh
    provider_time: AwareDatetime | None = None  # chỉ tham khảo, không thay giờ máy chủ
    # Kênh báo có tin nhưng không giao nội dung (Zalo Bot: message.unsupported.received với tài khoản được bảo vệ
    # như trẻ em, người khuyết tật, người không biết chữ). Vẫn cấp biên nhận và gửi mẫu hướng dẫn.
    unsupported: bool = False
    # Tệp kênh đã báo mà bộ nối không nhận (biết cỡ quá giới hạn trước khi tải…): lý do ngắn, không chứa nội dung tệp.
    rejected: tuple[str, ...] = ()

    @field_validator("channel")
    @classmethod
    def _adapter_channel(cls, value: Channel) -> Channel:
        if value not in ADAPTER_CHANNELS:
            raise ValueError("web và hotline đi qua điểm nhận HTTP, không qua bộ nối kênh")
        return value

    @model_validator(mode="after")
    def _not_empty(self) -> ChannelUpdate:
        if not (
            self.text.strip() or self.pinned_location or self.attachments or self.unsupported or self.rejected
        ):
            raise ValueError("cập nhật rỗng: cần văn bản, vị trí ghim hoặc tệp đính kèm")
        return self


class SendResult(BaseModel):
    model_config = ConfigDict(frozen=True)

    ok: bool
    error: str | None = None  # loại lỗi, không chứa nội dung tin hay số người nhận


class ChannelAdapter(Protocol):
    channel: Channel
    simulated: bool  # True với bản giả lập; bàn trực hiện nhãn "mô phỏng"
    needs_internet: bool  # False với SMS qua sóng di động: vẫn nhận khi OFFLINE

    def poll(self, after: str | None, timeout_s: int) -> list[ChannelUpdate]:
        """Các cập nhật có mã lớn hơn ``after``, theo thứ tự tăng dần. Không tự xác nhận."""
        ...

    def acknowledge(self, update_id: str) -> None: ...

    def send(
        self, message: CitizenMessage, recipient: str, *, idempotency_key: str | None = None
    ) -> SendResult:
        """Gửi một tin đã qua POL-002 tới người gửi của cập nhật (``recipient`` chỉ sống trong bộ nhớ)."""
        ...


class Handoff(Protocol):
    def __call__(self, msg_id: str, attachment_ref: str) -> None: ...


# Lỗi gửi đáng thử lại ở lượt sau (mạng, hết hạn mức, bảo trì); lỗi khác là vĩnh viễn (chat chặn bot, mẫu không có
# bản SMS…). Thử tối đa ``MAX_REPLY_ATTEMPTS`` lần rồi thôi.
_OPEN_REPLY = frozenset({"pending", "sending"})
RETRYABLE_SEND_ERRORS = frozenset(
    {"ConnectionError", "TimeoutError", "OSError", "loi_khac", "zalo_429", "zalo_503"}
)
MAX_REPLY_ATTEMPTS = 20


class ChannelGateway:
    """``accept`` một cập nhật kênh: lưu tệp, ghi sổ bền, lưu tin qua cổng chung, gửi mã phiếu, chuyển ảnh cho F21,
    thoại cho F20.

    Rà soát vòng 7 (phát hiện 1, 4): mỗi cập nhật vào ``ChannelJournal`` trước khi bộ nối ghi con trỏ. ``pump`` (mỗi lượt
    poll) nhận lại tin mà tiến trình trước chưa xử lý xong (cùng mã phiếu, không gửi lại biên nhận đã gửi), thử lại tin
    trả lời và chuyển tiếp còn treo, và đánh dấu xong khi tin đã qua xử lý nền. Tin trả lời hiện gửi thẳng qua bộ nối;
    khi hàng đợi tin ra của F16 có, chuyển sang đó.
    """

    def __init__(
        self,
        center: CommandCenter,
        attachments: AttachmentStore,
        *,
        voice_approved: bool = False,
        photo_handoff: Handoff | None = None,
        voice_handoff: Handoff | None = None,
        journal: ChannelJournal | None = None,
    ) -> None:
        self._center = center
        self._attachments = attachments
        self._ref_key = center.settings.load_contact_key()
        self._voice_approved = voice_approved
        self._journal = journal or ChannelJournal()
        self.forwarded_photos: list[tuple[str, str]] = []
        self.forwarded_voice: list[tuple[str, str]] = []
        self._photo_handoff = photo_handoff or (lambda m, r: self.forwarded_photos.append((m, r)))
        self._voice_handoff = voice_handoff or (lambda m, r: self.forwarded_voice.append((m, r)))

    @property
    def center(self) -> CommandCenter:
        return self._center

    def accept(self, update: ChannelUpdate, adapter: ChannelAdapter) -> IntakeReceipt | None:
        """Nhận một cập nhật. ``None`` khi cập nhật đã xử lý xong từ trước (kênh giao lại)."""
        ref = update_ref(update, self._ref_key)
        jkey = f"{update.channel.value}:{ref}"
        entry = self._journal.get(jkey)
        if (
            entry is not None
            and entry.get("status") == "done"
            and (entry.get("boot") == self._boot() or "sealed" not in entry)
        ):
            return None
        if entry is None:
            with self._center.store.lock:  # cổng khác trong cùng phiên đã nhận (khóa chống trùng của phiên)
                if (update.channel.value, f"update:{ref}") in self._center.store.idempotency:
                    return None
            entry = self._new_entry(update, ref, adapter)
            self._journal.put(jkey, entry)  # bền TRƯỚC khi bộ nối ghi con trỏ hay xác nhận với kênh
        return self._advance(jkey, entry, adapter)

    def pump(self, adapter: ChannelAdapter) -> None:
        """Việc còn treo của kênh này: nhận lại sau khởi động lại, thử lại trả lời và chuyển tiếp, đánh dấu xong."""
        for jkey, entry in self._journal.entries(adapter.channel.value):
            if entry.get("status") == "done" and (entry.get("boot") == self._boot() or "sealed" not in entry):
                continue  # đã có trên bàn trực phiên này, hoặc quá hạn giữ nội dung
            try:
                self._advance(jkey, entry, adapter)
            except Exception as exc:  # một mục lỗi không chặn các mục khác; lượt sau thử lại
                log.warning(
                    "kênh %s: chưa xử lý được mục treo (%s)", adapter.channel.value, type(exc).__name__
                )

    def _new_entry(self, update: ChannelUpdate, ref: str, adapter: ChannelAdapter) -> dict[str, Any]:
        stored: list[StoredAttachment] = []
        rejected: list[str] = list(update.rejected)
        labels: list[str] = []
        for item in update.attachments:
            try:
                stored.append(self._attachments.put(item.data, declared_type=item.declared_type))
            except AttachmentRejectedError as exc:  # tệp hỏng hay quá lớn không làm mất tin
                rejected.append(str(exc))
                labels.append(rejected_label(item.kind_hint, too_large="lớn hơn" in str(exc)))
        replies = ["TIEP_NHAN"]
        if update.unsupported:
            replies.append("KHONG_DOC_DUOC")
        handoffs: dict[str, str] = {}
        for item in stored:
            if item.kind == "image":
                handoffs[item.ref] = "pending"
            elif item.kind == "voice":
                if self._voice_approved:
                    handoffs[item.ref] = "pending"
                elif "XIN_NHAN_CHU" not in replies:
                    replies.append("XIN_NHAN_CHU")
        return {
            "status": "open",
            "channel": update.channel.value,
            "ref": ref,
            # Văn bản, mã người gửi, tọa độ chỉ nằm trên đĩa dạng niêm phong bằng khóa máy (rà soát vòng 8, điểm 1).
            "sealed": seal(
                self._ref_key,
                {
                    "text": _message_text(update, stored, labels),
                    "contact": update.sender_contact,
                    "location": update.pinned_location.model_dump(mode="json")
                    if update.pinned_location
                    else None,
                },
            ),
            "attachments": [a.ref for a in stored],
            "rejected": rejected,
            "rejected_logged": False,
            "simulated": adapter.simulated,
            "ticket": None,
            "msg_id": None,
            "boot": None,
            "replies": dict.fromkeys(replies, "pending"),
            "attempts": {},
            "handoffs": handoffs,
        }

    def _boot(self) -> str:
        with self._center.store.lock:
            return self._center.store.boot_id

    def _private(self, entry: dict[str, Any]) -> dict[str, Any]:
        return unseal(self._ref_key, entry["sealed"])

    def _advance(self, jkey: str, entry: dict[str, Any], adapter: ChannelAdapter) -> IntakeReceipt | None:
        center = self._center
        try:
            private = self._private(entry)
        except SealError:  # khóa máy đổi hay tệp hỏng: bỏ mục, không chặn kênh
            log.warning("kênh %s: mục sổ ghi không đọc được, bỏ qua", entry.get("channel"))
            self._journal.put(jkey, {"status": "done", "channel": entry.get("channel"), "boot": self._boot()})
            return None
        receipt = self._ensure_accepted(entry, private)
        self._journal.put(jkey, entry)
        if not entry["rejected_logged"]:
            for reason in entry["rejected"]:
                center.ledger.append(
                    actor_kind=ActorKind.SYSTEM,
                    actor_id=_ACTOR,
                    action="MSG:ATTACHMENT_REJECTED",
                    payload={"msg_id": entry["msg_id"], "channel": entry["channel"], "reason": reason},
                    at=center.now(),
                )
            entry["rejected_logged"] = True
        for template_id, state in list(entry["replies"].items()):
            if state in _OPEN_REPLY:
                entry["replies"][template_id] = self._reply(adapter, jkey, template_id, entry, private)
                self._journal.put(jkey, entry)
        for att_ref, state in list(entry["handoffs"].items()):
            if state != "pending":
                continue
            try:
                handoff = self._photo_handoff if att_ref.startswith("image:") else self._voice_handoff
                handoff(entry["msg_id"], att_ref)
            except Exception as exc:  # chuyển tiếp lỗi: giữ "pending", lượt sau chuyển lại
                log.warning("kênh %s: chưa chuyển được tệp (%s)", entry["channel"], type(exc).__name__)
                continue
            entry["handoffs"][att_ref] = "done"
            self._journal.put(jkey, entry)
        with center.store.lock:
            processed = entry["msg_id"] in center.store.ingest_results
        settled = (
            not _OPEN_REPLY & set(entry["replies"].values()) and "pending" not in entry["handoffs"].values()
        )
        if processed and settled:
            # Giữ mục (niêm phong) để dựng lại tin và sự vụ trên bàn trực sau khởi động lại (rà soát vòng 8, điểm 2).
            entry["status"] = "done"
        self._journal.put(jkey, entry)
        return receipt

    def _ensure_accepted(self, entry: dict[str, Any], private: dict[str, Any]) -> IntakeReceipt | None:
        """Tin có trong kho của phiên này chưa; chưa thì nhận (lần đầu, hoặc lại sau khởi động lại, cùng mã phiếu)."""
        center = self._center
        with center.store.lock:
            known = entry["boot"] == center.store.boot_id and entry["msg_id"] in center.store.messages
            if known:
                return center.intake_queue.receipts.get(entry["msg_id"])
        location = private.get("location")
        receipt = center.accept(
            private["text"],
            Channel(entry["channel"]),
            phone=private["contact"],
            source_ref=f"{entry['channel']}:{entry['ref']}",
            reported_location=ReportedLocation.model_validate(location) if location else None,
            idempotency_key=f"update:{entry['ref']}",
            attachments=list(entry["attachments"]),
            simulated=bool(entry["simulated"]),
            ticket_code=entry["ticket"],
        )
        entry.update(ticket=receipt.ticket_code, msg_id=receipt.msg_id, boot=center.store.boot_id)
        return receipt

    def _reply(
        self,
        adapter: ChannelAdapter,
        jkey: str,
        template_id: str,
        entry: dict[str, Any],
        private: dict[str, Any],
    ) -> str:
        """Gửi một mẫu; trả trạng thái mới: ``sent``, ``skipped``, ``failed`` (thôi) hay ``pending`` (thử lại).

        Ghi ý định ``sending`` xuống sổ TRƯỚC khi gọi kênh (rà soát vòng 8, điểm 4). Gặp lại ``sending`` sau sự cố thì
        gửi lại với cùng khóa idempotency (kênh có hỗ trợ thì bỏ bản lặp) và sổ cái đánh dấu ``possible_duplicate``.
        """
        center = self._center
        msg_id, recipient = entry["msg_id"], private["contact"]
        possible_duplicate = entry["replies"].get(template_id) == "sending"
        if recipient is None:
            return "skipped"
        if template_id not in APPROVED_TEMPLATES:
            # Mẫu chờ duyệt (PENDING_TEMPLATES): không gửi cho người dân, kể cả bản giả lập; bàn trực thấy bản ghi.
            center.ledger.append(
                actor_kind=ActorKind.SYSTEM,
                actor_id=_ACTOR,
                action="MSG:REPLY_SKIPPED",
                payload={
                    "msg_id": msg_id,
                    "channel": adapter.channel.value,
                    "template_id": template_id,
                    "reason": "mau_chua_duyet",
                    "simulated": adapter.simulated,
                },
                at=center.now(),
            )
            return "skipped"
        with center.store.lock:
            contact_ref = center.store.messages[msg_id].contact_ref
        message = render(
            template_id, ticket=entry["ticket"], channel=adapter.channel, contact_ref=contact_ref
        )
        decision = center.policy.check(
            ProposedAction(
                action="GUI_TIN_DAN",
                actor_kind=ActorKind.SYSTEM,
                actor_id=_ACTOR,
                payload={"template_id": template_id, "body_vi": message.body_vi},
            )
        )
        if not decision.allowed:
            return "failed"
        entry["replies"][template_id] = "sending"
        self._journal.put(jkey, entry)
        result = adapter.send(message, recipient, idempotency_key=f"{jkey}:{template_id}")
        error = safe_error(result.error)
        attempts = entry["attempts"][template_id] = entry["attempts"].get(template_id, 0) + 1
        state = "sent" if result.ok else "failed"
        if not result.ok and error in RETRYABLE_SEND_ERRORS and attempts < MAX_REPLY_ATTEMPTS:
            state = "pending"
        # Ghi sổ cái lần gửi được, lần lỗi đầu và lần thôi thử; các lần thử lại lỗi giữa chừng chỉ vào nhật ký.
        if result.ok or attempts == 1 or state == "failed":
            center.ledger.append(
                actor_kind=ActorKind.SYSTEM,
                actor_id=_ACTOR,
                action="MSG:REPLY_SENT" if result.ok else "MSG:REPLY_FAILED",
                payload={
                    "msg_id": msg_id,
                    "channel": adapter.channel.value,
                    "template_id": template_id,
                    "simulated": adapter.simulated,
                    "error": error,
                    "attempt": attempts,
                    "retry": state == "pending",
                    "possible_duplicate": possible_duplicate,
                },
                at=center.now(),
            )
        if not result.ok:
            log.warning("không gửi được mẫu %s qua kênh %s: %s", template_id, adapter.channel.value, error)
        return state


_PLACEHOLDER: dict[str, str] = {"image": "[Ảnh]", "voice": "[Tin thoại]", "file": "[Tệp đính kèm]"}


UNREADABLE_LABEL: dict[str, str] = {
    "image": "[Ảnh không tải được]",
    "voice": "[Tin thoại không tải được]",
    "file": "[Tệp không tải được]",
}
_NOUN: dict[str, str] = {"image": "Ảnh", "voice": "Tin thoại", "file": "Tệp"}


def rejected_label(kind: str | None, *, too_large: bool) -> str:
    noun = _NOUN.get(kind or "file", "Tệp")
    return f"[{noun} quá lớn, không nhận được]" if too_large else f"[{noun} không đọc được]"


def _message_text(
    update: ChannelUpdate, stored: list[StoredAttachment], labels: list[str] | None = None
) -> str:
    """Văn bản của tin; tin chỉ có ghim hay tệp thì ghi nhãn để bàn trực đọc được (tin lưu không được rỗng)."""
    if update.text.strip():
        return update.text
    if update.unsupported and not stored:
        return "[Tin không đọc được nội dung]"
    parts = [_PLACEHOLDER[a.kind] for a in stored] + list(labels or ())
    if update.pinned_location is not None:
        parts.insert(0, "[Vị trí ghim]")
    return " ".join(dict.fromkeys(parts)) or "[Tệp đính kèm không đọc được]"
