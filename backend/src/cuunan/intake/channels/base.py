"""Cập nhật kênh và cổng nhận cho bộ nối (F05 T029, T032; contracts/channel-adapter.md, data-model.md mục 2.2, 2.3).

``ChannelUpdate`` chưa che số và mang mã người dùng của kênh, nên chỉ sống trong bộ nhớ: không ghi xuống đĩa, nhật ký hay
hàng đợi. Cổng đưa nó qua ``CommandCenter.accept`` như mọi tin khác: che số, cấp mã phiếu, chống trùng theo mã cập nhật.
Ảnh vào kho ảnh của F21, tin thoại vào kho âm thanh của F20. Câu trả lời đi ra bằng hàng đợi tin ra của F16.
"""

from __future__ import annotations

import base64
import logging
from typing import TYPE_CHECKING, Protocol

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, field_validator, model_validator

from cuunan.domain.enums import ActorKind, Channel
from cuunan.domain.models import ReportedLocation
from cuunan.intake.channels.attachments import (
    MAX_ATTACHMENT_BYTES,
    MAX_ATTACHMENTS_PER_MESSAGE,
    AttachmentKind,
    sniff,
)
from cuunan.intake.models import UNREADABLE_TEXT, IntakeReceipt
from cuunan.nlp.normalize import to_nfc_clean
from cuunan.service.images import ImageUpload
from cuunan.store.audio import AUDIO_KEEP

if TYPE_CHECKING:
    from cuunan.comms.data_requests import DataRequestReceipt
    from cuunan.comms.outbound import OutboundItem, SendOutcome
    from cuunan.comms.replies import RouteResult
    from cuunan.nlp.normalize import PiiVault
    from cuunan.service.center import CommandCenter

log = logging.getLogger(__name__)

ADAPTER_CHANNELS = frozenset({Channel.ZALO, Channel.TELEGRAM, Channel.SMS})
MAX_TEXT = 10_000  # giới hạn của RawMessage.text
_NOUN: dict[AttachmentKind, str] = {"image": "Ảnh", "voice": "Tin thoại", "file": "Tệp đính kèm"}


def label(kind: AttachmentKind, problem: str = "") -> str:
    """Chữ thay cho tệp trong văn bản của tin, để bàn trực biết có gì được gửi: ``[Ảnh]``, ``[Ảnh không tải được]``."""
    return f"[{_NOUN[kind]}{' ' if problem else ''}{problem}]"


class AttachmentIn(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    data: bytes = Field(repr=False)
    kind_hint: AttachmentKind = "file"  # loại theo sự kiện của kênh; loại thật đọc từ nội dung


class ChannelUpdate(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    channel: Channel
    update_id: str = Field(min_length=1)
    text: str = Field(default="", repr=False)
    pinned_location: ReportedLocation | None = None
    attachments: tuple[AttachmentIn, ...] = Field(default=(), max_length=MAX_ATTACHMENTS_PER_MESSAGE)
    sender_contact: str | None = Field(
        default=None, repr=False
    )  # số điện thoại (SMS) hoặc mã cuộc trò chuyện
    provider_time: AwareDatetime | None = None  # chỉ tham khảo, không thay giờ máy chủ
    # Chỗ đọc tiếp của kênh sau cập nhật này, khi mã cập nhật không chỉ đúng một chỗ (cổng SMS giao lại cùng mã tin).
    cursor: str | None = None
    # Kênh báo có tin nhưng không giao nội dung (Zalo Bot: message.unsupported.received với tài khoản được bảo vệ
    # như trẻ em, người khuyết tật, người không biết chữ). Vẫn cấp mã phiếu và gửi mẫu hướng dẫn.
    unsupported: bool = False
    # Tệp kênh đã báo mà bộ nối không lấy được: nhãn cho bàn trực, không chứa nội dung tệp.
    missing: tuple[str, ...] = ()

    @field_validator("channel")
    @classmethod
    def _adapter_channel(cls, value: Channel) -> Channel:
        if value not in ADAPTER_CHANNELS:
            raise ValueError("web và hotline đi qua điểm nhận HTTP, không qua bộ nối kênh")
        return value

    @model_validator(mode="after")
    def _not_empty(self) -> ChannelUpdate:
        if not (
            self.text.strip() or self.pinned_location or self.attachments or self.unsupported or self.missing
        ):
            raise ValueError("cập nhật rỗng: cần văn bản, vị trí ghim hoặc tệp đính kèm")
        return self


class ChannelAdapter(Protocol):
    @property
    def channel(self) -> Channel: ...

    @property
    def needs_internet(self) -> bool:
        """``False`` với SMS qua sóng di động: vẫn nhận và gửi khi OFFLINE."""
        ...

    simulated: bool  # True với bản giả lập; bàn trực hiện nhãn "mô phỏng"

    def poll(self, after: str | None, timeout_s: int) -> list[ChannelUpdate]:
        """Các cập nhật có mã lớn hơn ``after``, theo thứ tự tăng dần. Không tự xác nhận. Lỗi mạng: ``ConnectionError``."""
        ...

    def send(self, item: OutboundItem, recipient: str) -> SendOutcome:
        """Gửi một tin đã qua POL-002. ``recipient`` chỉ sống trong bộ nhớ. Kênh bảo gửi chậm lại: ``RateLimitedError``."""
        ...


class ChannelGateway:
    """Đưa một cập nhật của kênh vào cổng tiếp nhận. Kho bền giữ tin và khóa chống trùng, nên kênh giao lại sau khi máy
    chủ khởi động lại cũng không tạo tin thứ hai."""

    def __init__(self, center: CommandCenter) -> None:
        self.center = center

    def accept(
        self, update: ChannelUpdate, *, simulated: bool
    ) -> IntakeReceipt | RouteResult | DataRequestReceipt | None:
        """``None`` khi cập nhật này đã nhận từ trước."""
        center, channel = self.center, update.channel
        # Mã tin của cổng SMS có thể chứa số điện thoại; băm có khóa vì băm thường dò ngược được.
        ref = center.vault.identifier_hash(update.update_id) if channel == Channel.SMS else update.update_id
        key = f"update:{ref}"
        if center.already_received(channel, key):
            return None
        images, voices, notes = self._sort_files(update)
        is_sms = channel == Channel.SMS
        sender = _whole(update.sender_contact or "") or None
        result = center.accept(
            _message_text(update, bool(images), bool(voices), notes),
            channel,
            phone=sender if is_sms else None,
            contact_ref=center.vault.store_account(channel.value, sender) if sender and not is_sms else None,
            source_ref=f"{channel.value}:{ref}",
            reported_location=update.pinned_location,
            images=images,
            audio_refs=voices,
            idempotency_key=key,
            simulated=simulated,
        )
        if notes and isinstance(result, IntakeReceipt):
            center.ledger.append(
                actor_kind=ActorKind.SYSTEM,
                actor_id="cong-tiep-nhan",
                action="MSG:ATTACHMENT_REJECTED",
                payload={"msg_id": result.msg_id, "channel": channel.value, "files": notes},
                at=center.now(),
            )
        return result

    def _sort_files(self, update: ChannelUpdate) -> tuple[list[ImageUpload], list[str], list[str]]:
        """(ảnh cho F21, khóa âm thanh của F20, nhãn các tệp không nhận). Một tệp hỏng không làm mất tin."""
        images: list[ImageUpload] = []
        voices: list[str] = []
        notes = list(update.missing)
        for item in update.attachments:
            if len(item.data) > MAX_ATTACHMENT_BYTES:
                notes.append(label(item.kind_hint, "quá lớn, không nhận được"))
                continue
            kind, mime = sniff(item.data)
            if kind == "image":
                images.append(ImageUpload(mime, base64.b64encode(item.data).decode("ascii")))
            elif kind == "voice":
                voices.append(self.center.audio.put(item.data, mime, self.center.now() + AUDIO_KEEP))
            else:
                notes.append(label(item.kind_hint, "không đọc được"))
        return images, voices, notes


def _whole(text: str) -> str:
    """Bỏ nửa ký tự (nửa emoji) mà kho tin không ghi được."""
    return text.encode("utf-16", "surrogatepass").decode("utf-16", "ignore")


def _readable(text: str) -> str:
    """Chữ đọc được của tin, rỗng nếu không có. Nửa emoji do cổng SMS cắt tin, tin chỉ có ký tự vô hình hay tin quá dài thì
    kho tin không nhận: báo lỗi ở đây là con trỏ đứng yên và mọi tin sau trên kênh đó không bao giờ tới bàn trực."""
    cleaned = to_nfc_clean(_whole(text))[:MAX_TEXT]
    return cleaned if cleaned.strip() else ""


def _message_text(update: ChannelUpdate, images: bool, voices: bool, notes: list[str]) -> str:
    """Văn bản của tin. Tin không có chữ thì ghi nhãn của thứ được gửi, để bàn trực đọc được; tin chỉ có ảnh để trống,
    F21 ghi nhãn của nó."""
    if said := _readable(update.text):
        return said
    parts = [
        *(["[Vị trí ghim]"] if update.pinned_location is not None else []),
        *([label("voice")] if voices else []),
        *notes,
    ]
    return " ".join(dict.fromkeys(parts)) or ("" if images else UNREADABLE_TEXT)


class ChannelSender:
    """Đặt một bộ nối kênh vào hàng đợi tin ra của F16 (``comms.outbound.ChannelAdapter``)."""

    def __init__(self, adapter: ChannelAdapter, vault: PiiVault) -> None:
        self.channel = adapter.channel
        self.simulated = adapter.simulated
        self._adapter = adapter
        # Khóa liên lạc → số điện thoại (SMS) hay mã cuộc trò chuyện (Zalo, Telegram)
        self._recipient_of = vault.reveal if adapter.channel == Channel.SMS else vault.reveal_account

    def send(self, item: OutboundItem) -> SendOutcome:
        ref = item.message.contact_ref
        recipient = self._recipient_of(ref) if ref is not None else None
        return "loi_han" if recipient is None else self._adapter.send(item, recipient)
