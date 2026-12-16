"""Hợp đồng vào/ra của API (OpenAPI sinh tự động tại /docs; web/ sinh kiểu TS từ đây)."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from cuunan.domain.enums import CallbackResult, Channel, Priority, SenderKind
from cuunan.extraction.image_models import FlagConclusion
from cuunan.nlp.normalize import strip_invisible


class ImageIn(BaseModel):
    """Một ảnh kèm tin (F21 contracts/image-api.md). ``mime`` chỉ để tham khảo: định dạng đọc theo nội dung tệp."""

    mime: str = Field(max_length=100)
    data_b64: str = Field(min_length=1)


class MessageIn(BaseModel):
    # Được rỗng khi có ít nhất một ảnh: cổng ghi "[Tin chỉ có ảnh]" (F21 data-model mục 8)
    text: str = Field(default="", max_length=2000)
    channel: Channel = Channel.WEB
    sender_kind: SenderKind = SenderKind.KHONG_RO
    phone: str | None = Field(default=None, max_length=20, description="Chỉ lưu trong kho PII; AI không thấy")
    received_at: datetime | None = None  # phải có múi giờ (xem _has_timezone)
    # Nhận tối đa 10 ảnh; 3 ảnh đầu được mô tả [Mục tiêu]
    images: list[ImageIn] = Field(default_factory=list, max_length=10)

    @model_validator(mode="after")
    def _has_content(self) -> MessageIn:
        if self.images and not strip_invisible(self.text).strip():
            return self
        if len(strip_invisible(self.text).strip()) < 3:
            raise ValueError(
                "nội dung tin phải có ít nhất 3 ký tự, không tính khoảng trắng, hoặc kèm ít nhất một ảnh"
            )
        return self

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
    image_ids: list[str] = Field(default_factory=list)


class FlagReviewIn(BaseModel):
    """Kết luận của người cho một cờ ảnh (F21). Ghi chú được che số điện thoại trước khi lưu."""

    model_config = ConfigDict(str_strip_whitespace=True)

    conclusion: FlagConclusion
    note: str | None = Field(default=None, max_length=500)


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
