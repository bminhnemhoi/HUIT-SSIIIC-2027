"""Hợp đồng dữ liệu của tầng vị trí trực tuyến (độc lập nhà cung cấp).

Mọi kết quả mang nhãn nguồn trung thực (bất biến 7): ``local`` (danh bạ cục bộ), ``cached``
(bộ đệm của lần gọi trước) hoặc ``live`` (vừa gọi dịch vụ). Không kiểu nào chứa khóa API.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, fields, replace
from datetime import datetime
from typing import Any, Literal, Protocol, Self

from cuunan.domain.enums import LocationResolution

GeoSource = Literal["local", "cached", "live"]


def _from_dict[T](cls: type[T], data: dict[str, Any], **override: Any) -> T:
    names = {f.name for f in fields(cls)}  # type: ignore[arg-type]
    return cls(**{k: v for k, v in {**data, **override}.items() if k in names})


@dataclass(frozen=True, slots=True)
class GeoCandidate:
    """Một điểm ứng viên cho vị trí sự vụ, kèm độ bất định và cờ nhất quán với xã đã giải."""

    lat: float
    lon: float
    label: str
    commune_new: str | None
    province: str | None
    commune_old: str | None
    district_old: str | None
    resolution: LocationResolution
    uncertainty_m: int
    source: GeoSource
    provider: str
    place_ref: str | None = None
    in_commune: bool | None = None  # khớp xã đã giải từ tin nhắn? None = không kiểm được
    distance_km: float | None = None  # từ điểm hiện tại của sự vụ (tính cục bộ)
    old_label: str | None = None  # mô tả theo địa giới cũ (trước 1/7/2025), nếu có

    def to_dict(self) -> dict[str, Any]:
        d = asdict(self)
        d["resolution"] = self.resolution.value
        return d

    @classmethod
    def from_dict(cls, data: dict[str, Any], **override: Any) -> Self:
        d = {**data, **override}
        d["resolution"] = LocationResolution(d["resolution"])
        return _from_dict(cls, d)

    def with_(self, **changes: Any) -> Self:
        return replace(self, **changes)


@dataclass(frozen=True, slots=True)
class Suggestion:
    """Một gợi ý địa danh cho ô tìm địa chỉ. Gợi ý từ Goong không có tọa độ: gọi ``place`` để lấy."""

    label: str
    secondary: str | None
    place_ref: str | None
    lat: float | None
    lon: float | None
    commune_new: str | None
    province: str | None
    commune_old: str | None
    source: GeoSource
    provider: str
    old_label: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any], **override: Any) -> Self:
        return _from_dict(cls, data, **override)


@dataclass(frozen=True, slots=True)
class GeoStatus:
    provider: str  # "none" | "goong"
    active: bool  # có thể gọi trực tiếp NGAY BÂY GIỜ (đủ cấu hình, chưa ngắt mạch, còn lượt)
    reason_vi: str
    mode: str
    quota_remaining: int | None  # theo header X-RateLimit-Remaining của lần gọi gần nhất
    calls_today: int
    daily_limit: int
    cache_entries: int
    breaker_open_until: datetime | None
    last_error: str | None = None  # mã lỗi gần nhất (ví dụ API_KEY_INVALID), không kèm URL/khóa
    key_status: str = "chưa đặt"  # "đã đặt (N ký tự)" hoặc "chưa đặt"
    coords_online: bool = False
    routing_provider: str = "haversine"
    metrics: dict[str, int] | None = None

    def to_dict(self) -> dict[str, Any]:
        d = asdict(self)
        d["breaker_open_until"] = self.breaker_open_until.isoformat() if self.breaker_open_until else None
        return d


class Geocoder(Protocol):
    provider: str

    def geocode(self, address: str) -> list[GeoCandidate]: ...


class Autocompleter(Protocol):
    provider: str

    def autocomplete(
        self,
        text: str,
        near: tuple[float, float] | None = None,
        limit: int = 5,
        radius_km: float | None = None,
    ) -> list[Suggestion]: ...

    def place_detail(self, place_id: str) -> GeoCandidate | None: ...


class ReverseGeocoder(Protocol):
    provider: str

    def reverse(self, lat: float, lon: float) -> list[GeoCandidate]: ...
