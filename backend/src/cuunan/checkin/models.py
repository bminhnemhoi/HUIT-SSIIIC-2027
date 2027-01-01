"""Hợp đồng của đợt điểm danh (F32 data-model.md mục 2). Mọi mô hình cấm trường lạ.

``CheckInMessage`` đặt ở đây thay vì ``comms/models.py`` (gói ``comms`` chưa có tệp mô hình; plan.md ghi bố cục thật).
"""

from __future__ import annotations

import re
from datetime import datetime
from typing import Literal, Self

from pydantic import AwareDatetime, Field, field_validator, model_validator

from cuunan.comms.templates import CHECKIN_SMS_FOOTER, FOOTER
from cuunan.domain.enums import Channel, Role
from cuunan.domain.models import Strict, in_vietnam

# Mã đợt: "DD" + 6 ký tự của bảng chữ mã phiếu (không 0, O, 1, I), để đọc qua điện thoại không nhầm.
ROUND_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
ROUND_ID = re.compile(rf"DD[{ROUND_ALPHABET}]{{6}}")

RoundState = Literal["nhap", "da_duyet", "dang_cho", "da_dong", "da_huy"]
EventKind = Literal["mua_lu", "bao", "sat_lo", "trieu_cuong", "ngap"]
CloseReason = Literal["het_han", "chi_huy_dong"]
SendStatus = Literal["cho_gui", "da_gui", "chua_gui_duoc", "da_huy"]
Result = Literal["chua_tra_loi", "on", "can_giup", "da_so_tan", "tra_loi_khac"]
ReplyResult = Literal["on", "can_giup", "da_so_tan", "tra_loi_khac"]
Deadline = Literal[30, 60, 120]

# Vòng đời một chiều (data-model.md mục 2.2). ``da_duyet → da_huy`` chỉ khi chưa tin nào được giao: dịch vụ kiểm.
_MOVES: frozenset[tuple[str, str]] = frozenset(
    {
        ("nhap", "da_duyet"),
        ("da_duyet", "dang_cho"),
        ("dang_cho", "da_dong"),
        ("nhap", "da_huy"),
        ("da_duyet", "da_huy"),
    }
)
_APPROVED: frozenset[str] = frozenset({"da_duyet", "dang_cho", "da_dong"})


def can_move(src: str, dst: str) -> bool:
    return (src, dst) in _MOVES


class AreaSpec(Strict):
    """Vùng điểm danh: đa giác ``[[kinh, vĩ], ...]`` (thứ tự GeoJSON, vòng khép kín) hoặc danh sách thôn."""

    kind: Literal["polygon", "thon"]
    polygon: list[list[float]] | None = None
    thon: list[str] | None = None

    @model_validator(mode="after")
    def _shape(self) -> Self:
        if self.kind == "polygon":
            ring = self.polygon
            if ring is None or self.thon is not None:
                raise ValueError("vùng đa giác cần đúng trường polygon")
            if not 4 <= len(ring) <= 500 or any(len(p) != 2 for p in ring):
                raise ValueError("đa giác cần 4–500 điểm, mỗi điểm [kinh độ, vĩ độ]")
            if ring[0] != ring[-1]:
                raise ValueError("đa giác phải khép kín: điểm cuối trùng điểm đầu")
            if not all(in_vietnam(lat, lon) for lon, lat in ring):
                raise ValueError("mọi điểm của đa giác phải nằm trong Việt Nam")
        else:
            names = self.thon
            if names is None or self.polygon is not None:
                raise ValueError("vùng theo thôn cần đúng trường thon")
            if not 1 <= len(names) <= 50 or any(not n.strip() for n in names):
                raise ValueError("cần 1–50 tên thôn, không để trống")
            if len(set(names)) != len(names):
                raise ValueError("tên thôn không được trùng")
        return self


class CheckInRound(Strict):
    round_id: str
    commune_code: str = Field(min_length=1, max_length=16)
    area: AreaSpec
    event_kind: EventKind
    template_id: str
    template_version: str
    deadline_minutes: Deadline
    created_by: str
    approved_by: str | None = None
    approved_role: Role | None = None
    state: RoundState
    created_at: AwareDatetime
    approved_at: AwareDatetime | None = None
    first_delivered_at: AwareDatetime | None = None
    closed_at: AwareDatetime | None = None
    close_reason: CloseReason | None = None
    simulated: bool
    # Mã băm của bản ghi CHECKIN:APPROVED và CHECKIN:CLOSED, để bản tổng kết trỏ về đúng dòng nhật ký (AC-F32-22)
    approval_hash: str | None = None
    close_hash: str | None = None

    @field_validator("round_id")
    @classmethod
    def _round_id(cls, v: str) -> str:
        if not ROUND_ID.fullmatch(v):
            raise ValueError("mã đợt dạng DD + 6 ký tự (không 0, O, 1, I)")
        return v

    @model_validator(mode="after")
    def _approval(self) -> Self:
        if self.state in _APPROVED and (
            not self.approved_by or self.approved_role != Role.CHI_HUY or self.approved_at is None
        ):
            raise ValueError("đợt đã duyệt phải có người duyệt vai Người chỉ huy và thời điểm duyệt")
        if self.state == "dang_cho" and self.first_delivered_at is None:
            raise ValueError("đợt đang chờ trả lời phải có thời điểm giao tin đầu tiên")
        if self.state == "da_dong" and (self.close_reason is None or self.closed_at is None):
            raise ValueError("đợt đã đóng phải có lý do và thời điểm đóng")
        if self.state != "da_dong" and self.close_reason is not None:
            raise ValueError("chỉ đợt đã đóng mới có lý do đóng")
        return self

    @property
    def deadline_at(self) -> datetime | None:
        """Hạn trả lời: tính từ lúc tin đầu tiên được giao (AC-F32-19); chưa giao thì chưa có hạn."""
        from datetime import timedelta

        if self.first_delivered_at is None:
            return None
        return self.first_delivered_at + timedelta(minutes=self.deadline_minutes)


class CheckInTarget(Strict):
    round_id: str
    household_id: str
    contact_ref: str
    send_status: SendStatus = "cho_gui"
    delivered_at: AwareDatetime | None = None
    result: Result = "chua_tra_loi"
    replied_at: AwareDatetime | None = None
    late: bool = False
    msg_id: str | None = None  # tin gốc của "Cần giúp" hoặc "trả lời khác"


class CheckInReply(Strict):
    """Một câu trả lời. Không có nguyên văn: nguyên văn (đã che) nằm trong kho tin của cổng, tra qua ``msg_id``."""

    reply_id: str
    round_id: str
    household_id: str
    result: ReplyResult
    channel: Channel
    at: AwareDatetime
    late: bool
    simulated: bool
    msg_id: str | None = None


class CheckInLink(Strict):
    """Bảng ``checkin_message_link``: tin của cổng sinh từ một câu trả lời điểm danh (R-05)."""

    msg_id: str
    household_id: str
    round_id: str
    incident_id: str | None = None


class CheckInArea(Strict):
    """Một thôn của sổ hộ, để người soạn chọn vùng điểm danh. Chỉ tên đơn vị và số hộ."""

    commune_code: str
    commune_name: str
    thon: str
    households: int = Field(ge=1)


class CheckInPreview(Strict):
    in_area: int = Field(ge=0)
    # Hộ nằm trong vùng vẽ nhưng thuộc xã khác: đợt này không hỏi tới, phải nói ra kẻo người soạn tưởng đã đủ
    other_commune: int = Field(default=0, ge=0)
    recipients: list[str]
    shared_contact: list[str]
    no_contact: list[str]
    open_incident: list[str]
    other_round: list[str]
    body_vi: str
    sms: str
    deadline_minutes: int

    @model_validator(mode="after")
    def _partition(self) -> Self:
        groups = (self.recipients, self.shared_contact, self.no_contact, self.open_incident, self.other_round)
        seen = [hid for g in groups for hid in g]
        if len(set(seen)) != len(seen):
            raise ValueError("năm danh sách hộ phải rời nhau")
        if len(seen) != self.in_area:
            raise ValueError("tổng năm danh sách phải bằng số hộ trong vùng")
        return self


class CheckInMessage(Strict):
    """Tin điểm danh: mã đợt thay mã phiếu (R-03), hai dạng, luôn ghi rõ là tin tự động."""

    round_code: str
    contact_ref: str = Field(min_length=1, max_length=64)
    channel: Channel
    template_id: str = Field(pattern=r"^[A-Z][A-Z0-9_]*$")
    template_version: str
    body_vi: str = Field(max_length=500)
    sms: str = Field(max_length=160)
    automated: Literal[True] = True

    @model_validator(mode="after")
    def _labels(self) -> Self:
        if FOOTER not in self.body_vi:
            raise ValueError("bản đầy đủ phải có dòng tin tự động")
        if not self.sms.isascii() or not self.sms.isprintable():
            raise ValueError("bản SMS chỉ gồm ký tự ASCII in được")
        if CHECKIN_SMS_FOOTER not in self.sms:
            raise ValueError('bản SMS phải có "Tin tu dong" và số khẩn cấp 112')
        return self


class OutboxItem(Strict):
    """Một tin điểm danh trong hàng đợi tin ra. Khóa chống gửi trùng: ``sha256(liên hệ | đợt | mẫu | 0)`` (R-03)."""

    key: str
    round_id: str
    household_id: str
    message: CheckInMessage
    status: SendStatus = "cho_gui"
    simulated: bool
    attempts: int = Field(default=0, ge=0)
    delivered_at: AwareDatetime | None = None


class ScheduledReply(Strict):
    """Câu trả lời giả đã lên lịch (US7). Văn bản là câu tổng hợp, không phải lời người thật."""

    reply_id: str
    round_id: str
    contact_ref: str
    text: str
    due_at: AwareDatetime
    done: bool = False
