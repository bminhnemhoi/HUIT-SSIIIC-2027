"""Kiểu dữ liệu ảnh của F21 (data-model mục 1–5).

Đặt tạm ở ``extraction/``; chủ F01 duyệt rồi chuyển sang ``domain/`` mà không đổi trường. Mọi kiểu kế thừa ``Strict``
(cấm trường lạ). Không kiểu nào có trường tọa độ, mức ưu tiên, điểm khẩn cấp, trạng thái sự vụ hay C (FR-016), và
không có giá trị nào mang nghĩa "ảnh do AI tạo" (FR-023).
"""

from __future__ import annotations

import re
import uuid
from datetime import datetime
from enum import StrEnum
from typing import Literal, Self

from pydantic import Field, field_validator, model_validator

from cuunan.domain.enums import ResultSource, Role
from cuunan.domain.models import Strict
from cuunan.nlp.normalize import LANDLINE, PHONE

VISION_PROMPT_VERSION = "vision-2026.12.16.1"
MAX_FINGERPRINT = 2**64 - 1


class WaterLevel(StrEnum):
    KHONG_THAY_NUOC = "khong_thay_nuoc"
    DUOI_DAU_GOI = "duoi_dau_goi"
    NGANG_HONG = "ngang_hong"
    NGANG_NGUC_TRO_LEN = "ngang_nguc_tro_len"
    NGAP_TOI_MAI = "ngap_toi_mai"
    KHONG_RO = "khong_ro"


class TriState(StrEnum):
    CO = "co"
    KHONG = "khong"
    KHONG_RO = "khong_ro"


class RepostSign(StrEnum):
    KHUNG_CHUP_MAN_HINH = "khung_chup_man_hinh"
    CHU_CHEN = "chu_chen"
    BIEU_TRUNG_CHEN = "bieu_trung_chen"
    VIEN_HOAC_GHEP_ANH = "vien_hoac_ghep_anh"
    DAU_THOI_GIAN_CHEN = "dau_thoi_gian_chen"


class ImageFlagKind(StrEnum):
    CO_THE_DANG_LAI = "co_the_dang_lai"
    TRUNG_ANH_SU_VU_KHAC = "trung_anh_su_vu_khac"
    ANH_CHUP_TRUOC_SU_VU = "anh_chup_truoc_su_vu"
    KHONG_KHOP_LOI_KE = "khong_khop_loi_ke"
    ANH_CUNG_TIN_KHONG_KHOP = "anh_cung_tin_khong_khop"
    DAU_HIEU_TINH_MANG_TRONG_ANH = "dau_hieu_tinh_mang_trong_anh"
    CHUA_MO_TA_DUOC = "chua_mo_ta_duoc"
    DINH_DANG_KHONG_DOC_DUOC = "dinh_dang_khong_doc_duoc"
    ANH_VUOT_CO = "anh_vuot_co"


class FlagStatus(StrEnum):
    MO = "mo"
    DA_KET_LUAN = "da_ket_luan"


class FlagConclusion(StrEnum):
    DUNG_HIEN_TRUONG = "dung_hien_truong"
    ANH_CU_HOAC_NOI_KHAC = "anh_cu_hoac_noi_khac"
    KHONG_KET_LUAN_DUOC = "khong_ket_luan_duoc"


# Nhãn tiếng Việt cho bàn trực (data-model mục 1)
WATER_LEVEL_VI = {
    WaterLevel.KHONG_THAY_NUOC: "không thấy nước",
    WaterLevel.DUOI_DAU_GOI: "dưới đầu gối",
    WaterLevel.NGANG_HONG: "ngang hông",
    WaterLevel.NGANG_NGUC_TRO_LEN: "ngang ngực trở lên",
    WaterLevel.NGAP_TOI_MAI: "ngập tới mái",
    WaterLevel.KHONG_RO: "không rõ",
}
TRI_STATE_VI = {TriState.CO: "có", TriState.KHONG: "không", TriState.KHONG_RO: "không rõ"}
REPOST_SIGN_VI = {
    RepostSign.KHUNG_CHUP_MAN_HINH: "khung chụp màn hình",
    RepostSign.CHU_CHEN: "chữ chèn",
    RepostSign.BIEU_TRUNG_CHEN: "biểu trưng chèn",
    RepostSign.VIEN_HOAC_GHEP_ANH: "viền hoặc ảnh ghép",
    RepostSign.DAU_THOI_GIAN_CHEN: "dấu thời gian chèn",
}

# Thứ tự trong danh sách cờ mở (data-model mục 5): dấu hiệu tính mạng đứng đầu; cùng loại thì cờ cũ trước.
FLAG_ORDER: tuple[ImageFlagKind, ...] = (
    ImageFlagKind.DAU_HIEU_TINH_MANG_TRONG_ANH,
    ImageFlagKind.CO_THE_DANG_LAI,
    ImageFlagKind.ANH_CHUP_TRUOC_SU_VU,
    ImageFlagKind.KHONG_KHOP_LOI_KE,
    ImageFlagKind.ANH_CUNG_TIN_KHONG_KHOP,
    ImageFlagKind.TRUNG_ANH_SU_VU_KHAC,
    ImageFlagKind.CHUA_MO_TA_DUOC,
    ImageFlagKind.DINH_DANG_KHONG_DOC_DUOC,
    ImageFlagKind.ANH_VUOT_CO,
)

_REASONS: dict[ImageFlagKind, str] = {
    ImageFlagKind.CO_THE_DANG_LAI: "Có thể là ảnh đăng lại, cần người xem: {detail}",
    ImageFlagKind.TRUNG_ANH_SU_VU_KHAC: "Ảnh trùng với sự vụ {incident} (trong 24 giờ), cần người xem",
    ImageFlagKind.ANH_CHUP_TRUOC_SU_VU: "Ảnh chụp trước thời điểm sự vụ, cần người xem: chụp {day}",
    ImageFlagKind.KHONG_KHOP_LOI_KE: "Ảnh không khớp lời kể, cần người xem: {detail}",
    ImageFlagKind.ANH_CUNG_TIN_KHONG_KHOP: "Ảnh trong cùng tin không khớp nhau, cần người xem",
    ImageFlagKind.DAU_HIEU_TINH_MANG_TRONG_ANH: "Ảnh cho thấy dấu hiệu nguy hiểm tính mạng, cần người xem",
    ImageFlagKind.CHUA_MO_TA_DUOC: "Chưa mô tả được ảnh, cần người xem: {detail}",
    ImageFlagKind.DINH_DANG_KHONG_DOC_DUOC: "Định dạng ảnh chưa đọc được, cần người xem",
    ImageFlagKind.ANH_VUOT_CO: "Ảnh vượt cỡ cho phép, cần người xem",
}


def flag_reason(
    kind: ImageFlagKind, *, detail: str = "", incident: str = "", at: str = "", day: str = ""
) -> str:
    """Lý do cờ từ mẫu cố định theo loại (data-model mục 5). Không chép lời mô hình vào lý do."""
    del at  # mẫu "trùng ảnh của sự vụ {mã} lúc {giờ}" truyền sẵn qua ``detail``
    text = _REASONS[kind].format(
        detail=detail or "không rõ", incident=incident or "khác", day=day or "không rõ"
    )
    return text[:300]


# Chữ tiếng Việt có dấu (kể cả đ): dùng để kiểm lời mô tả và lý do không phải chữ không dấu
_ACCENTED = re.compile(
    r"[àáạảãâầấậẩẫăằắặẳẵèéẹẻẽêềếệểễìíịỉĩòóọỏõôồốộổỗơờớợởỡùúụủũưừứựửữỳýỵỷỹđ]", re.IGNORECASE
)
SHORT_SCENES = frozenset({"Không rõ", "Ảnh tối, không nhìn rõ"})
_BOAT_WITH_PEOPLE = re.compile(r"đang chở người|chở người", re.IGNORECASE)


def has_accents(text: str) -> bool:
    return bool(_ACCENTED.search(text))


def _new_flag_id() -> str:
    return f"flg_{uuid.uuid4().hex[:12]}"


class ImageAttachment(Strict):
    """Một ảnh kèm tin (data-model mục 2). Không có trường tọa độ: vị trí trong ảnh chỉ là ``geo_ref``."""

    image_id: str = Field(pattern=r"^img_[0-9a-z]+$")
    msg_id: str
    sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    fingerprint: int | None = Field(default=None, ge=0, le=MAX_FINGERPRINT)
    mime: Literal["image/jpeg", "image/png", "image/webp", "khac"]
    width: int | None = Field(default=None, gt=0)
    height: int | None = Field(default=None, gt=0)
    size_bytes: int = Field(gt=0)
    captured_at: datetime | None = None
    captured_at_invalid: bool = False
    geo_ref: str | None = Field(default=None, pattern=r"^pii://geo/")
    exif_stripped: bool
    stored_ref: str
    position: int = Field(ge=0, le=9)
    received_at: datetime

    @field_validator("stored_ref")
    @classmethod
    def _local_name(cls, v: str) -> str:
        if "://" in v or ".." in v or "/" in v or "\\" in v:
            raise ValueError("stored_ref phải là tên tệp trong kho ảnh, không phải đường dẫn hay URL")
        return v

    @model_validator(mode="after")
    def _readable_is_complete(self) -> Self:
        if self.mime != "khac":
            if not self.exif_stripped:
                raise ValueError("ảnh đọc được phải được xóa EXIF trước mọi bước AI")
            if self.fingerprint is None or self.width is None or self.height is None:
                raise ValueError("ảnh đọc được phải có dấu vân tay và kích thước")
        return self


class VisionFields(Strict):
    """Đầu ra thô của mô hình đọc ảnh cục bộ (data-model mục 3). JSON Schema của kiểu này gửi qua ``format``."""

    water_level: WaterLevel
    people_visible: int | None = Field(default=None, ge=0, le=50)
    on_roof: TriState
    boat_visible: TriState
    structural_damage: TriState
    repost_signs: list[RepostSign] = Field(default_factory=list, max_length=5)
    scene_vi: str = Field(min_length=1, max_length=300)
    confidence: float = Field(ge=0, le=1)

    @field_validator("repost_signs")
    @classmethod
    def _unique(cls, v: list[RepostSign]) -> list[RepostSign]:
        if len(set(v)) != len(v):
            raise ValueError("repost_signs không được trùng")
        return v

    @field_validator("scene_vi")
    @classmethod
    def _scene(cls, v: str) -> str:
        if PHONE.search(v) or LANDLINE.search(v):
            raise ValueError("scene_vi không được chứa số điện thoại")
        if v not in SHORT_SCENES and not has_accents(v):
            raise ValueError("scene_vi phải là tiếng Việt có dấu")
        return v

    @model_validator(mode="after")
    def _consistent(self) -> Self:
        if self.people_visible == 0 and self.on_roof is TriState.CO:
            raise ValueError("không thấy người mà lại có người trên mái: đầu ra mâu thuẫn")
        if (
            self.water_level is WaterLevel.KHONG_THAY_NUOC
            and self.boat_visible is TriState.CO
            and _BOAT_WITH_PEOPLE.search(self.scene_vi)
        ):
            raise ValueError("không thấy nước mà thuyền đang chở người: đầu ra mâu thuẫn")
        return self


class ImageObservation(VisionFields):
    """Bản quan sát đã qua validator (data-model mục 4). Chỉ nguồn ``live`` hoặc ``cached``: quy tắc không "nhìn" ảnh."""

    image_id: str
    evidence_id: str
    source: ResultSource
    model_version: str = Field(min_length=1)
    prompt_version: str = Field(min_length=1)
    described_at: datetime

    @field_validator("source")
    @classmethod
    def _not_rules(cls, v: ResultSource) -> ResultSource:
        if v is ResultSource.RULES:
            raise ValueError("bản quan sát ảnh chỉ đến từ mô hình (live/cached), không từ quy tắc")
        return v

    def fields(self) -> VisionFields:
        return VisionFields.model_validate(self.model_dump(include=set(VisionFields.model_fields)))


class ImageFlag(Strict):
    """Cờ ảnh cần người xem (data-model mục 5). Không đổi mức, trạng thái hay C của sự vụ."""

    flag_id: str = Field(default_factory=_new_flag_id)
    image_id: str
    incident_id: str
    kind: ImageFlagKind
    reason_vi: str = Field(min_length=1, max_length=300)
    origin: ResultSource
    related_incident_id: str | None = None
    hamming: int | None = Field(default=None, ge=0, le=64)
    created_at: datetime
    status: FlagStatus = FlagStatus.MO
    conclusion: FlagConclusion | None = None
    note: str | None = Field(default=None, max_length=500)
    reviewed_by: str | None = None
    reviewed_role: Role | None = None

    @field_validator("reason_vi")
    @classmethod
    def _accented(cls, v: str) -> str:
        if not has_accents(v):
            raise ValueError("reason_vi phải là tiếng Việt có dấu")
        return v

    @field_validator("reviewed_role")
    @classmethod
    def _desk_role(cls, v: Role | None) -> Role | None:
        if v is not None and v not in (Role.TRUC_XA, Role.CHI_HUY):
            raise ValueError("chỉ trực xã hoặc chỉ huy được kết luận cờ ảnh")
        return v

    @model_validator(mode="after")
    def _closing(self) -> Self:
        closed = self.status is FlagStatus.DA_KET_LUAN
        if closed != (self.conclusion is not None):
            raise ValueError("cờ có kết luận khi và chỉ khi đã kết luận")
        if closed and (self.reviewed_by is None or self.reviewed_role is None):
            raise ValueError("cờ đã kết luận phải có người và vai kết luận")
        if self.kind is ImageFlagKind.TRUNG_ANH_SU_VU_KHAC and self.related_incident_id is None:
            raise ValueError("cờ trùng ảnh sự vụ khác phải nêu sự vụ kia")
        return self


def flag_sort_key(flag: ImageFlag) -> tuple[int, datetime]:
    return FLAG_ORDER.index(flag.kind), flag.created_at
