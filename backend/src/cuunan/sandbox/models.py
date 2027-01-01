"""Hợp đồng của sa bàn nước dâng (F40, ``specs/040-flood-sandbox-3d/data-model.md`` mục 2).

Độ cao và mực nước là số nguyên xăng-ti-mét; mực luôn là bội của bước 10 cm. Mọi số trả ra ngoài mang nhãn
``mo_phong_uoc_tinh`` và khoảng ``Band`` theo sai số của mô hình độ cao.
"""

from __future__ import annotations

from typing import Annotated, Literal, Self

from pydantic import AfterValidator, AwareDatetime, Field, model_validator

from cuunan.domain.models import Strict

STEP_CM = 10
DELTA_MIN_CM, DELTA_MAX_CM = -100, 300  # [Mục tiêu] thang của thanh mực nước quanh mực nền
ROOF_RISK_DEPTH_CM = 150  # [Mục tiêu] nhà một tầng ngập sâu từ đây trở lên: "có thể ngập tới mái"
FIT_THRESHOLD = 0.5  # [Mục tiêu] chỉ số trùng khớp tối thiểu để tin mực nền


def _on_step(value: int) -> int:
    if value % STEP_CM:
        raise ValueError(f"mực nước phải là bội của {STEP_CM} cm")
    return value


Stage = Annotated[int, AfterValidator(_on_step)]
Delta = Annotated[int, Field(ge=DELTA_MIN_CM, le=DELTA_MAX_CM), AfterValidator(_on_step)]
Method = Literal["nha", "tam_thon", "ngoai_khu_vuc", "thieu_du_lieu"]


class SandboxDataset(Strict):
    """``manifest.json`` của gói dữ liệu (contracts/sandbox-dataset.md)."""

    version: str = Field(pattern=r"^sb-\d{8}-[0-9a-f]{8}$")
    bbox: tuple[float, float, float, float]
    source_id: str = Field(min_length=1)
    source_name: str = Field(min_length=1)
    source_release: str = Field(min_length=1)
    licence: str = Field(min_length=1)
    attribution: str = Field(pattern=r"\S")
    disclaimer: str = ""
    resolution_m: float = Field(gt=0)
    vertical_error_cm: int = Field(gt=0)
    stream_threshold_km2: float = Field(gt=0)
    stage_step_cm: Literal[10]
    files: dict[str, str]
    built_at: AwareDatetime


class StageBaseline(Strict):
    """ "0 cm" của thanh trượt: mực có vùng nước trùng nhất với lớp vùng ngập hiện hành (research.md R-04)."""

    stage_abs_cm: Stage = Field(ge=0)
    source: Literal["lop_ngap", "chua_hieu_chinh", "tram_do_mo_phong"]
    flood_layer_version: str | None = None
    fit_iou: float | None = Field(default=None, ge=0, le=1)
    trusted: bool
    computed_at: AwareDatetime

    @model_validator(mode="after")
    def _consistent(self) -> Self:
        if self.source == "lop_ngap" and (self.flood_layer_version is None or self.fit_iou is None):
            raise ValueError("mực nền theo lớp ngập phải ghi phiên bản lớp và chỉ số trùng khớp")
        if self.source == "chua_hieu_chinh" and self.trusted:
            raise ValueError("mực nền chưa hiệu chỉnh thì không được ghi là tin cậy")
        return self


class Band(Strict):
    """Giá trị giữa và khoảng sai số: thấp ở mực trừ sai số độ cao, cao ở mực cộng sai số."""

    low: int | float
    mid: int | float
    high: int | float

    @model_validator(mode="after")
    def _ordered(self) -> Self:
        if not self.low <= self.mid <= self.high:
            raise ValueError("khoảng phải có thấp ≤ giữa ≤ cao")
        return self


class FloodStageResult(Strict):
    stage_abs_cm: Stage
    delta_cm: int
    area_km2: Band  # cả khu vực mô hình, gồm lòng sông
    roofs_est: Band  # ước tính theo ô 200 m
    households: Band | None  # None: chưa có sổ hộ
    vulnerable_households: Band | None
    roof_risk_houses: Band | None
    unknown_households: int | None
    outside_model: int = Field(ge=0)
    dataset_version: str
    baseline: StageBaseline
    label: Literal["mo_phong_uoc_tinh"] = "mo_phong_uoc_tinh"


class SimulatedWatch(Strict):
    """Danh sách hộ người chỉ huy chốt từ sa bàn để rà soát trước khi nước tới. Lưu mực tuyệt đối và phiên bản dữ liệu nên tập
    hộ không trôi khi mực nền tính lại."""

    watch_id: str
    commune_code: str = Field(min_length=1)
    stage_abs_cm: Stage
    delta_cm_at_creation: int
    dataset_version: str
    household_ids: list[str] = Field(min_length=1)
    created_by: str = Field(min_length=1, max_length=64)
    created_at: AwareDatetime
    active: bool
    ended_reason: Literal["bi_thay", "bi_xoa", "dong_dot"] | None = None
    ended_at: AwareDatetime | None = None

    @model_validator(mode="after")
    def _consistent(self) -> Self:
        if len(set(self.household_ids)) != len(self.household_ids):
            raise ValueError("household_ids không được trùng")
        if self.active == (self.ended_reason is not None) or self.active == (self.ended_at is not None):
            raise ValueError("danh sách hết hiệu lực phải có lý do và thời điểm; đang hiệu lực thì không có")
        return self


class WatchPreview(Strict):
    """Bản xem trước (không lưu). ``preview_token`` là băm của kết quả: thao tác ghi tính lại và từ chối nếu khác."""

    stage_abs_cm: Stage
    delta_cm: int
    to_add: int
    skipped_known: int
    already_in_review: int
    dataset_version: str
    preview_token: str
