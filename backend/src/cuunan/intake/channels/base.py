"""Cập nhật kênh và cổng nhận cho bộ nối (F05 T029, T032; contracts/channel-adapter.md, data-model.md mục 2.2, 2.3).

``ChannelUpdate`` chưa che số và mang mã người dùng của kênh, nên chỉ sống trong bộ nhớ: không ghi xuống đĩa, nhật ký hay
hàng đợi. Cổng biến nó thành ``RawMessage`` qua ``CommandCenter.accept`` (che số, idempotency theo mã cập nhật, biên nhận).
"""

from __future__ import annotations

import hashlib
import hmac
import logging
import re
from typing import TYPE_CHECKING, Protocol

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

    def send(self, message: CitizenMessage, recipient: str) -> SendResult:
        """Gửi một tin đã qua POL-002 tới người gửi của cập nhật (``recipient`` chỉ sống trong bộ nhớ)."""
        ...


class Handoff(Protocol):
    def __call__(self, msg_id: str, attachment_ref: str) -> None: ...


class ChannelGateway:
    """``accept`` một cập nhật kênh: lưu tệp, lưu tin qua cổng chung, gửi mã phiếu, chuyển ảnh cho F21, thoại cho F20.

    Tin trả lời hiện gửi thẳng qua bộ nối ngay sau khi nhận; khi hàng đợi tin ra của F16 có, chuyển sang đó.
    """

    def __init__(
        self,
        center: CommandCenter,
        attachments: AttachmentStore,
        *,
        voice_approved: bool = False,
        photo_handoff: Handoff | None = None,
        voice_handoff: Handoff | None = None,
    ) -> None:
        self._center = center
        self._attachments = attachments
        self._ref_key = center.settings.load_contact_key()
        self._voice_approved = voice_approved
        self.forwarded_photos: list[tuple[str, str]] = []
        self.forwarded_voice: list[tuple[str, str]] = []
        self._photo_handoff = photo_handoff or (lambda m, r: self.forwarded_photos.append((m, r)))
        self._voice_handoff = voice_handoff or (lambda m, r: self.forwarded_voice.append((m, r)))

    @property
    def center(self) -> CommandCenter:
        return self._center

    def accept(self, update: ChannelUpdate, adapter: ChannelAdapter) -> IntakeReceipt:
        ref = update_ref(update, self._ref_key)
        key = f"update:{ref}"
        center = self._center
        with center.store.lock:
            duplicate = (update.channel.value, key) in center.store.idempotency
        stored: list[StoredAttachment] = []
        rejected: list[str] = list(update.rejected)
        labels: list[str] = []
        if not duplicate:
            for item in update.attachments:
                try:
                    stored.append(self._attachments.put(item.data, declared_type=item.declared_type))
                except AttachmentRejectedError as exc:  # tệp hỏng hay quá lớn không làm mất tin
                    rejected.append(str(exc))
                    labels.append(rejected_label(item.kind_hint, too_large="lớn hơn" in str(exc)))
        receipt = center.accept(
            _message_text(update, stored, labels),
            update.channel,
            phone=update.sender_contact,
            source_ref=f"{update.channel.value}:{ref}",
            reported_location=update.pinned_location,
            idempotency_key=key,
            attachments=[a.ref for a in stored],
            simulated=adapter.simulated,
        )
        if duplicate:
            return receipt  # đã nhận và đã trả lời ở lần trước
        for reason in rejected:
            center.ledger.append(
                actor_kind=ActorKind.SYSTEM,
                actor_id=_ACTOR,
                action="MSG:ATTACHMENT_REJECTED",
                payload={"msg_id": receipt.msg_id, "channel": update.channel.value, "reason": reason},
                at=center.now(),
            )
        recipient = update.sender_contact
        self._reply(adapter, "TIEP_NHAN", receipt, recipient)
        if update.unsupported:
            self._reply(adapter, "KHONG_DOC_DUOC", receipt, recipient)
        for item in stored:
            if item.kind == "image":
                self._photo_handoff(receipt.msg_id, item.ref)
            elif item.kind == "voice":
                if self._voice_approved:
                    self._voice_handoff(receipt.msg_id, item.ref)
                else:
                    self._reply(adapter, "XIN_NHAN_CHU", receipt, recipient)
        return receipt

    def _reply(
        self, adapter: ChannelAdapter, template_id: str, receipt: IntakeReceipt, recipient: str | None
    ) -> bool:
        if recipient is None:
            return False
        center = self._center
        if template_id not in APPROVED_TEMPLATES:
            # Mẫu chờ duyệt (PENDING_TEMPLATES): không gửi cho người dân, kể cả bản giả lập; bàn trực thấy bản ghi.
            center.ledger.append(
                actor_kind=ActorKind.SYSTEM,
                actor_id=_ACTOR,
                action="MSG:REPLY_SKIPPED",
                payload={
                    "msg_id": receipt.msg_id,
                    "channel": adapter.channel.value,
                    "template_id": template_id,
                    "reason": "mau_chua_duyet",
                    "simulated": adapter.simulated,
                },
                at=center.now(),
            )
            return False
        with center.store.lock:
            contact_ref = center.store.messages[receipt.msg_id].contact_ref
        message = render(
            template_id, ticket=receipt.ticket_code, channel=adapter.channel, contact_ref=contact_ref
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
            return False
        result = adapter.send(message, recipient)
        error = safe_error(result.error)
        center.ledger.append(
            actor_kind=ActorKind.SYSTEM,
            actor_id=_ACTOR,
            action="MSG:REPLY_SENT" if result.ok else "MSG:REPLY_FAILED",
            payload={
                "msg_id": receipt.msg_id,
                "channel": adapter.channel.value,
                "template_id": template_id,
                "simulated": adapter.simulated,
                "error": error,
            },
            at=center.now(),
        )
        if not result.ok:
            log.warning("không gửi được mẫu %s qua kênh %s: %s", template_id, adapter.channel.value, error)
        return result.ok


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
