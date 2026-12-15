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


class ReportApproveIn(BaseModel):
    """Duyệt một bản báo cáo (F17 contracts/report-api.md mục 3): dấu vết nội dung người duyệt đang thấy."""

    model_config = ConfigDict(str_strip_whitespace=True)

    fingerprint: str = Field(pattern=r"^[0-9a-f]{64}$")


class PendingDecisionIn(BaseModel):
    """Quyết định của người chỉ huy cho một mục hàng chờ (F18 contracts/policy-api.md mục 3)."""

    model_config = ConfigDict(str_strip_whitespace=True)

    approve: bool
    note: str = Field(default="", max_length=500)


class ReasonIn(BaseModel):
    """Thân của leo thang, trả về hàng chờ, đóng (F01 contracts/http-state-surface.md mục 3): lý do bắt buộc."""

    model_config = ConfigDict(str_strip_whitespace=True)

    reason: str = Field(min_length=1, max_length=500)


class PriorityIn(BaseModel):
    priority: Priority
    reason: str = Field(min_length=3, max_length=500)


class SplitIn(BaseModel):
    """Tách một tin khỏi sự vụ (F09 GĐ0, contracts/dedup-api.md)."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    report_id: str = Field(min_length=1)
    reason: str = Field(min_length=3, max_length=500)


class MergeIncidentsIn(BaseModel):
    """Gộp tay sự vụ ``absorb_incident_id`` vào sự vụ trong đường dẫn (F09 GĐ1, contracts/dedup-api.md)."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    absorb_incident_id: str = Field(min_length=1)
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
