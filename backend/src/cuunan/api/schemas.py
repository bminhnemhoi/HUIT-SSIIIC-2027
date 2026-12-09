"""Hợp đồng vào/ra của API (OpenAPI sinh tự động tại /docs; web/ sinh kiểu TS từ đây)."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

from cuunan.domain.enums import CallbackResult, Channel, LocationResolution, Priority, SenderKind


class MessageIn(BaseModel):
    text: str = Field(min_length=3, max_length=2000)
    channel: Channel = Channel.WEB
    sender_kind: SenderKind = SenderKind.KHONG_RO
    phone: str | None = Field(default=None, max_length=20, description="Chỉ lưu trong kho PII; AI không thấy")
    received_at: datetime | None = None
    address: str | None = Field(
        default=None,
        max_length=200,
        description="Địa chỉ người dân tự gõ (thôn, xã, huyện; tên cũ hay mới đều được). Đã che SĐT, chỉ "
        "dùng làm gợi ý giải vị trí cục bộ (ưu tiên hơn địa chỉ do LLM tách), không gửi ra ngoài.",
    )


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
    # Nguồn gốc vị trí (ghi vào nhật ký): kéo ghim trên bản đồ, hay chọn một gợi ý địa chỉ
    source: Literal["ghim", "goi_y_dia_chi"] = "ghim"
    provider: str | None = Field(default=None, max_length=20, pattern=r"^[a-z0-9_-]+$")  # local | goong
    label: str | None = Field(default=None, max_length=200)
    place_ref: str | None = Field(default=None, max_length=600)
    # Chỉ dùng khi source=goi_y_dia_chi: độ phân giải của gợi ý (mặc định thon_to)
    resolution: Literal["toa_do", "so_nha", "thon_to", "xa"] | None = None


class TeamUpdateIn(BaseModel):
    incident_id: str
    status: Literal["nhan", "da_an_toan", "khong_tiep_can"]
    note: str = Field(default="", max_length=300)


class ReplayIn(BaseModel):
    scenario: str | None = None
    speed: float = Field(default=600.0, gt=0, le=100_000)
    limit: int | None = Field(default=None, ge=1)


# ------------------------------------------------------------------ vị trí trực tuyến (Goong) — chỉ đọc
GeoSourceLabel = Literal["local", "cached", "live"]


class GeoCandidateOut(BaseModel):
    lat: float
    lon: float
    label: str
    commune_new: str | None
    province: str | None
    commune_old: str | None
    district_old: str | None
    resolution: LocationResolution
    uncertainty_m: int
    source: GeoSourceLabel
    provider: str
    place_ref: str | None = None
    in_commune: bool | None = None
    distance_km: float | None = None
    old_label: str | None = None


class SuggestionOut(BaseModel):
    label: str
    secondary: str | None
    place_ref: str | None
    lat: float | None
    lon: float | None
    commune_new: str | None
    province: str | None
    commune_old: str | None
    source: GeoSourceLabel
    provider: str
    old_label: str | None = None


class GeoSuggestOut(BaseModel):
    q: str
    items: list[SuggestionOut]
    live_used: bool
    note_vi: str | None = None


class GeoStatusOut(BaseModel):
    provider: Literal["none", "goong"]
    active: bool
    reason_vi: str
    mode: str
    quota_remaining: int | None
    calls_today: int
    daily_limit: int
    cache_entries: int
    breaker_open_until: datetime | None
    last_error: str | None = None
    key_status: str
    coords_online: bool
    routing_provider: str
    metrics: dict[str, int] = Field(default_factory=dict)


class LocationCandidatesOut(BaseModel):
    incident_id: str
    items: list[GeoCandidateOut]
    live_calls: int
    cache_hits: int
    sources: list[GeoSourceLabel]
    note_vi: str | None = None
    geo_active: bool
    geo_reason_vi: str
