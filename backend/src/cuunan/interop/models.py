"""Hợp đồng của thẻ gửi bàn 113 mô phỏng (F36 data-model.md mục 2.9, 2.10, bản cắt gọn 24/12/2026).

``HandoffBody`` là đúng những gì rời bàn trực: bảy trường, cấm trường lạ, không có chữ tự do. Mọi hợp đồng ở đây đều mang
``simulated`` có kiểu ``Literal[True]``: không dựng được một thẻ, một mã tiếp nhận hay một trạng thái nào tự nhận là thật.
"""

from __future__ import annotations

from datetime import datetime
from enum import StrEnum
from typing import Literal

from pydantic import AwareDatetime, ConfigDict, Field

from cuunan.domain.enums import LocationResolution, Priority, Role
from cuunan.domain.models import Strict, new_id
from cuunan.policy.rules.pol_019_gui_doi_tac import MAX_PEOPLE

PARTNER_ID = "tong_dai_113"
SCHEMA_ID = "handoff/v1"

SecurityKind = Literal["trom_cuop", "gay_roi", "danh_nhau", "mat_tich_nghi_bi_hai"]


class HandoffKind(StrEnum):
    """Việc mà người đề nghị tự chọn; không luật hay mô hình nào chọn thay. Bốn việc đầu là an ninh, thuộc 113."""

    TROM_CUOP = "trom_cuop"
    GAY_ROI = "gay_roi"
    DANH_NHAU = "danh_nhau"
    MAT_TICH_NGHI_BI_HAI = "mat_tich_nghi_bi_hai"
    # Ba việc dưới có trong danh sách để người chọn nhầm chỗ được chỉ đúng số phải gọi, không bao giờ gửi được
    CHAY = "chay"
    SAP_NHA = "sap_nha"
    CAP_CUU_Y_TE = "cap_cuu_y_te"


# Bảng chuyển đúng nơi đã duyệt ngày 19/12/2026 (data/reference/handover_targets.json): 113 an ninh, 114 cháy và sập nhà,
# 115 cấp cứu
KIND_VI: dict[HandoffKind, str] = {
    HandoffKind.TROM_CUOP: "Trộm cướp",
    HandoffKind.GAY_ROI: "Gây rối trật tự",
    HandoffKind.DANH_NHAU: "Đánh nhau",
    HandoffKind.MAT_TICH_NGHI_BI_HAI: "Người mất tích có dấu hiệu bị hại",
    HandoffKind.CHAY: "Cháy",
    HandoffKind.SAP_NHA: "Sập nhà",
    HandoffKind.CAP_CUU_Y_TE: "Cấp cứu y tế",
}
CALL_OF: dict[HandoffKind, Literal["113", "114", "115"]] = {
    HandoffKind.TROM_CUOP: "113",
    HandoffKind.GAY_ROI: "113",
    HandoffKind.DANH_NHAU: "113",
    HandoffKind.MAT_TICH_NGHI_BI_HAI: "113",
    HandoffKind.CHAY: "114",
    HandoffKind.SAP_NHA: "114",
    HandoffKind.CAP_CUU_Y_TE: "115",
}


class HandoffLocation(Strict):
    model_config = ConfigDict(frozen=True)

    lat: float = Field(ge=-90, le=90)
    lon: float = Field(ge=-180, le=180)
    resolution: LocationResolution  # bên nhận phải biết đây là tọa độ nhà hay chỉ là tâm xã
    uncertainty_m: float | None = Field(ge=0)


class HandoffBody(Strict):
    """Thân thẻ ``handoff/v1`` gửi bàn 113 mô phỏng. Mọi khóa luôn có; ``null`` là chưa rõ, không bao giờ là đoán."""

    model_config = ConfigDict(frozen=True)

    incident_id: str = Field(pattern=r"^[A-Za-z][A-Za-z0-9_-]{2,63}$")
    security_kind: SecurityKind
    priority: Priority | None
    people_count: int | None = Field(ge=1, le=MAX_PEOPLE)
    location: HandoffLocation | None
    commune_name: str | None = Field(max_length=100)
    first_report_at: AwareDatetime


class DeskReceipt(Strict):
    """Trả lời của bàn nhận. ``acceptance_code`` của bàn mô phỏng có dạng ``MP-113-000001`` và luôn đi cùng cờ."""

    acceptance_code: str = Field(pattern=r"^MP-113-\d{6}$")
    received_at: AwareDatetime
    duplicate: bool = False  # bàn nhận đã có thẻ này từ lần gửi trước
    simulated: Literal[True] = True


DeskStatusCode = Literal["da_nhan", "da_dieu_luc_luong", "da_dong"]
STATUS_ORDER: tuple[DeskStatusCode, ...] = ("da_nhan", "da_dieu_luc_luong", "da_dong")
STATUS_VI: dict[DeskStatusCode, str] = {
    "da_nhan": "Đã nhận",
    "da_dieu_luc_luong": "Đã điều lực lượng",
    "da_dong": "Đã đóng",
}


class DeskStatus(Strict):
    status: DeskStatusCode
    at: AwareDatetime
    simulated: Literal[True] = True


# Trạng thái lưu của thẻ. "Từ chối duyệt" và "hết hạn" không lưu ở đây: đọc từ chính mục của hàng chờ duyệt.
HandoffState = Literal["cho_duyet", "da_duyet", "da_gui", "that_bai"]


class PartnerHandoff(Strict):
    """Một thẻ, từ lúc đề xuất. Bản ghi bất biến: đổi thì thay cả bản (``model_copy``)."""

    model_config = ConfigDict(frozen=True)

    handoff_id: str = Field(default_factory=lambda: new_id("hf"))
    incident_id: str
    partner_id: Literal["tong_dai_113"] = PARTNER_ID
    simulated: Literal[True] = True
    card_version: int = Field(ge=1)
    idempotency_key: str = Field(pattern=r"^[0-9a-f]{64}$")
    body: HandoffBody
    state: HandoffState = "cho_duyet"
    proposed_by: str
    proposed_at: datetime
    action_id: str | None = None  # mục của hàng "Chờ người có thẩm quyền"
    replaced_by: str | None = None  # thẻ lập sau, thay thẻ này khi chưa ai duyệt
    approved_by: str | None = None
    approved_role: Role | None = None
    approved_at: datetime | None = None
    attempts: int = Field(default=0, ge=0)
    next_attempt_at: datetime | None = None
    last_error: str | None = None  # mã lỗi ngắn, không phải văn bản của bàn nhận
    receipt: DeskReceipt | None = None
    statuses: tuple[DeskStatus, ...] = ()


# ------------------------------------------------------------------ vào ra của API
class HandoffIn(Strict):
    incident_id: str = Field(min_length=1, max_length=64)
    kind: HandoffKind
    adapter: Literal["simulator", "real"] = (
        "simulator"  # "real" luôn bị POL-019 từ chối: chưa có kết nối thật
    )


class KindOut(Strict):
    code: HandoffKind
    label_vi: str
    can_send: bool
    call: Literal["113", "114", "115"]


class FieldOut(Strict):
    name: str
    label_vi: str
    value_vi: str


class HandoffTargetsOut(Strict):
    """Nơi nhận duy nhất, các việc để người chọn, và tên các trường sẽ rời bàn trực."""

    partner_id: str
    partner_name_vi: str
    simulated: Literal[True] = True
    kinds: list[KindOut]
    field_names: list[str]


class HandoffPreview(Strict):
    """Đúng những gì sẽ gửi. ``can_send`` sai thì không có thân thẻ, chỉ có lý do và số phải gọi."""

    incident_id: str
    partner_id: str
    partner_name_vi: str
    simulated: Literal[True] = True
    can_send: bool
    refusal_vi: str | None = None
    call: Literal["113", "114", "115"]
    call_hint_vi: str
    fields: list[FieldOut] = Field(default_factory=list)
    body: HandoffBody | None = None
    # Trường đang che với người chưa đánh giá độc lập (F13); vẫn nằm trong thẻ
    hidden_fields: list[str] = Field(default_factory=list)


class DeskStatusOut(Strict):
    status: DeskStatusCode
    status_vi: str
    at: datetime
    source_vi: str
    simulated: Literal[True] = True


class HandoffOut(Strict):
    handoff_id: str
    incident_id: str
    partner_id: str
    partner_name_vi: str
    simulated: Literal[True] = True
    card_version: int
    action_id: str | None
    state: Literal["cho_duyet", "tu_choi_duyet", "het_han", "da_duyet", "dang_gui", "da_gui", "that_bai"]
    state_vi: str
    fields: list[FieldOut]
    body: HandoffBody
    hidden_fields: list[str]
    proposed_by: str
    proposed_at: datetime
    expires_at: datetime | None
    replaced_by: str | None
    approved_by: str | None
    approved_at: datetime | None
    attempts: int
    acceptance_code: str | None
    received_at: datetime | None
    statuses: list[DeskStatusOut]
    data_drift: list[str]  # trường mà dữ liệu sự vụ hiện nay đã khác thẻ
    call: Literal["113"] = "113"
    call_hint_vi: str
