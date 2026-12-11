"""Hợp đồng vào/ra của API (OpenAPI sinh tự động tại /docs; web/ sinh kiểu TS từ đây)."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from cuunan.domain.enums import CallbackResult, Channel, Priority, SenderKind
from cuunan.nlp.normalize import strip_invisible


class MessageIn(BaseModel):
    text: str = Field(min_length=3, max_length=2000)
    channel: Channel = Channel.WEB
    sender_kind: SenderKind = SenderKind.KHONG_RO
    phone: str | None = Field(default=None, max_length=20, description="Chỉ lưu trong kho PII; AI không thấy")
    received_at: datetime | None = None  # phải có múi giờ (xem _has_timezone)

    @field_validator("text")
    @classmethod
    def _has_content(cls, v: str) -> str:
        if len(strip_invisible(v).strip()) < 3:
            raise ValueError("nội dung tin phải có ít nhất 3 ký tự, không tính khoảng trắng")
        return v

    @field_validator("received_at")
    @classmethod
    def _has_timezone(cls, v: datetime | None) -> datetime | None:
        if v is not None and v.utcoffset() is None:
            raise ValueError("thời điểm nhận phải có múi giờ, ví dụ 2025-11-19T21:00:00+07:00")
        return v


class MessageOut(BaseModel):
    msg_id: str
    incident_id: str
    ticket_code: str | None
    state: str
    priority: str | None
    merged: bool


class PriorityIn(BaseModel):
    priority: Priority
    reason: str = Field(min_length=3, max_length=500)


class CallbackIn(BaseModel):
    result: CallbackResult
    note: str = Field(default="", max_length=500)


class LocationIn(BaseModel):
    lat: float = Field(ge=8.0, le=23.5)
    lon: float = Field(ge=102.0, le=110.5)
    note: str = Field(default="", max_length=200)


class TeamUpdateIn(BaseModel):
    incident_id: str
    status: Literal["nhan", "da_an_toan", "khong_tiep_can"]
    note: str = Field(default="", max_length=300)


class ReplayIn(BaseModel):
    scenario: str | None = None
    speed: float = Field(default=600.0, gt=0, le=100_000)
    limit: int | None = Field(default=None, ge=1)


class CitizenReplyIn(BaseModel):
    """F16 (data-model.md 2.1): người giữ mã phiếu trả lời trên trang tra cứu."""

    model_config = ConfigDict(extra="forbid")
    kind: Literal["an_toan", "con_nguy_hiem"]


class CitizenReplyOut(BaseModel):
    """F16 (data-model.md 2.2): đúng bốn trường; không lộ gì ngoài trạng thái công khai (AC-F16-03)."""

    model_config = ConfigDict(extra="forbid")
    ticket_code: str
    status_vi: str
    message_vi: str
    closed: bool
