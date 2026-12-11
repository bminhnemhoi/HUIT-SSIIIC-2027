"""Hợp đồng vào/ra của API (OpenAPI sinh tự động tại /docs; web/ sinh kiểu TS từ đây)."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from cuunan.domain.enums import CallbackResult, Priority, SenderKind
from cuunan.domain.models import ReportedLocation, Strict
from cuunan.nlp.normalize import strip_invisible


class DeviceLocationIn(BaseModel):
    """Vị trí từ nút "Gửi vị trí của tôi". Nguồn luôn là ``device``, người gửi không chọn được."""

    model_config = ConfigDict(extra="forbid")

    lat: float = Field(ge=-90, le=90)
    lon: float = Field(ge=-180, le=180)
    accuracy_m: float | None = Field(default=None, gt=0)

    def to_reported(self) -> ReportedLocation:
        return ReportedLocation(lat=self.lat, lon=self.lon, accuracy_m=self.accuracy_m, source="device")


class MessageIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    text: str = Field(min_length=3, max_length=2000)
    channel: Literal["web"] = "web"
    sender_kind: SenderKind = SenderKind.KHONG_RO
    phone: str | None = Field(default=None, max_length=20, description="Chỉ lưu trong kho PII; AI không thấy")
    location: DeviceLocationIn | None = None

    @field_validator("text")
    @classmethod
    def _has_content(cls, v: str) -> str:
        if len(strip_invisible(v).strip()) < 3:
            raise ValueError("nội dung tin phải có ít nhất 3 ký tự, không tính khoảng trắng")
        return v


class CallIn(BaseModel):
    """Cuộc gọi do cán bộ trực nhập tay (F05 T041). Kênh luôn là hotline; số điện thoại chỉ vào kho PII."""

    model_config = ConfigDict(extra="forbid")

    text: str = Field(min_length=3, max_length=2000)
    phone: str | None = Field(default=None, max_length=20)

    @field_validator("text")
    @classmethod
    def _has_content(cls, v: str) -> str:
        if len(strip_invisible(v).strip()) < 3:
            raise ValueError("nội dung cuộc gọi phải có ít nhất 3 ký tự, không tính khoảng trắng")
        return v


class TicketReceiptOut(Strict):
    ticket_code: str
    ack_vi: str
    automated: Literal[True] = True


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
