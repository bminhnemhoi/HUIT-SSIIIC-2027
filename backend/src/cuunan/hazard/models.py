"""Mô hình đóng của ``GET /api/hazards``. Tọa độ và thời gian được kiểm; không biết thì ``data`` là null, không phải rỗng."""

from __future__ import annotations

from typing import Annotated, Literal, Self

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, model_validator

HazardKind = Literal["flood", "rain", "storm", "river"]
HazardStatus = Literal["live", "cached", "unavailable"]


class _Closed(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)


Lon = Annotated[float, Field(ge=-180, le=180)]
Lat = Annotated[float, Field(ge=-90, le=90)]
Position = tuple[Lon, Lat]
Ring = Annotated[list[Position], Field(min_length=4)]
Amount = Annotated[float, Field(ge=0)]


class PointGeometry(_Closed):
    type: Literal["Point"] = "Point"
    coordinates: Position


class LineGeometry(_Closed):
    type: Literal["LineString"] = "LineString"
    coordinates: Annotated[list[Position], Field(min_length=2)]


class MultiPolygonGeometry(_Closed):
    type: Literal["MultiPolygon"] = "MultiPolygon"
    coordinates: Annotated[list[Annotated[list[Ring], Field(min_length=1)]], Field(min_length=1)]


class FloodProperties(_Closed):
    """Vùng có nước ngập nhìn từ vệ tinh lúc ``observed_at``. Nguồn KHÔNG có độ sâu."""

    observed_at: AwareDatetime
    resolution_m: int = Field(gt=0)
    area_ha: Amount  # gần đúng, tính sau khi cắt theo khung


class CoverageProperties(_Closed):
    """Vùng vệ tinh thật sự nhìn được lúc ``observed_at``; ngoài vùng này là KHÔNG BIẾT, không phải khô."""

    observed_at: AwareDatetime
    resolution_m: int = Field(gt=0)


class RainProperties(_Closed):
    """Lượng mưa của mô hình dự báo tại một ô lưới (không phải trạm đo)."""

    valid_from: AwareDatetime  # mốc chia "đã qua" và "sắp tới"
    past_24h_mm: Amount | None
    next_24h_mm: Amount | None
    next_24h_max_hour_mm: Amount | None


class RiverDay(_Closed):
    date: str = Field(pattern=r"^\d{4}-\d{2}-\d{2}$")
    discharge_m3s: Amount | None


class RiverProperties(_Closed):
    """Lưu lượng của mô hình GloFAS trong ô khoảng 5 km (không phải mực nước đo)."""

    name: str | None
    days: Annotated[list[RiverDay], Field(min_length=1)]
    peak_m3s: Amount


class StormProperties(_Closed):
    part: Literal["position", "track", "cone"]
    storm_id: str
    name: str
    at: AwareDatetime | None  # giờ của vị trí; null với đường đi và vùng sai số
    forecast: bool
    strength: str | None  # mã của nguồn: TD, TS, HU…
    max_wind_kmh: Amount | None  # gió mạnh nhất của cả đợt, theo nguồn


class FloodFeature(_Closed):
    type: Literal["Feature"] = "Feature"
    geometry: MultiPolygonGeometry
    properties: FloodProperties


class CoverageFeature(_Closed):
    type: Literal["Feature"] = "Feature"
    geometry: MultiPolygonGeometry
    properties: CoverageProperties


class RainFeature(_Closed):
    type: Literal["Feature"] = "Feature"
    geometry: PointGeometry
    properties: RainProperties


class RiverFeature(_Closed):
    type: Literal["Feature"] = "Feature"
    geometry: PointGeometry
    properties: RiverProperties


class StormFeature(_Closed):
    type: Literal["Feature"] = "Feature"
    geometry: Annotated[PointGeometry | LineGeometry | MultiPolygonGeometry, Field(discriminator="type")]
    properties: StormProperties


class CoverageCollection(_Closed):
    type: Literal["FeatureCollection"] = "FeatureCollection"
    features: Annotated[list[CoverageFeature], Field(min_length=1)]


class FloodCollection(_Closed):
    type: Literal["FeatureCollection"] = "FeatureCollection"
    features: list[FloodFeature]


class RainCollection(_Closed):
    type: Literal["FeatureCollection"] = "FeatureCollection"
    features: Annotated[list[RainFeature], Field(min_length=1)]


class RiverCollection(_Closed):
    type: Literal["FeatureCollection"] = "FeatureCollection"
    features: list[RiverFeature]


class StormCollection(_Closed):
    type: Literal["FeatureCollection"] = "FeatureCollection"
    features: list[StormFeature]


class _Layer(_Closed):
    status: HazardStatus
    source: str
    licence: str
    observed_at: AwareDatetime | None
    fetched_at: AwareDatetime | None
    note_vi: str = Field(min_length=1, max_length=300)

    def _check(self, data: object | None) -> None:
        if (self.status == "unavailable") != (data is None):
            raise ValueError("không có dữ liệu thì phải là unavailable, và ngược lại")
        if data is not None and self.fetched_at is None:
            raise ValueError("có dữ liệu thì phải có giờ lấy")
        if self.observed_at and self.fetched_at and self.observed_at > self.fetched_at:
            raise ValueError("giờ quan sát không thể sau giờ lấy")


class FloodLayer(_Layer):
    kind: Literal["flood"] = "flood"
    coverage: CoverageCollection | None
    data: FloodCollection | None

    @model_validator(mode="after")
    def _known(self) -> Self:
        self._check(self.data)
        if (self.data is None) != (self.coverage is None):
            raise ValueError("lớp ngập phải nói rõ vùng đã quan sát")
        return self


class RainLayer(_Layer):
    kind: Literal["rain"] = "rain"
    coverage: None = None  # mô hình dự báo, không phải quan sát
    data: RainCollection | None

    @model_validator(mode="after")
    def _known(self) -> Self:
        self._check(self.data)
        return self


class RiverLayer(_Layer):
    kind: Literal["river"] = "river"
    coverage: None = None  # mô hình, không phải quan sát
    data: RiverCollection | None

    @model_validator(mode="after")
    def _known(self) -> Self:
        self._check(self.data)
        return self


class StormLayer(_Layer):
    kind: Literal["storm"] = "storm"
    coverage: None = None
    data: StormCollection | None

    @model_validator(mode="after")
    def _known(self) -> Self:
        self._check(self.data)
        return self


HazardLayer = Annotated[FloodLayer | RainLayer | StormLayer | RiverLayer, Field(discriminator="kind")]


class HazardsOut(_Closed):
    layers: list[HazardLayer]
