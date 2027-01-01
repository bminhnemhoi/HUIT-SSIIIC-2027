"""Hợp đồng dữ liệu của sổ trạng thái hộ (F12 GĐ1 User Story 5; tên kiểu theo F38 ``data-model.md``).

Sổ hộ là một vòng đời RIÊNG, không phải trạng thái của sự vụ (F38 R-01): một hộ có trạng thái khi chưa có sự vụ nào.
Không kiểu nào ở đây dẫn tới ``Incident``: im lặng không được tính là an toàn, nhưng cũng không tự sinh sự vụ P1;
người chỉ huy quyết định cử ai đi kiểm tra.

Dữ liệu hộ nhạy cảm (người già, khuyết tật, sống một mình): chỉ dùng để xếp hàng rà soát. Không trường nào chứa họ
tên hay số điện thoại; ``contact_ref`` là khóa liên lạc đã băm, không phải số thô.
"""

from __future__ import annotations

from enum import StrEnum
from typing import Literal, Self

from pydantic import AwareDatetime, Field, field_validator, model_validator

from cuunan.domain.enums import Role, Vulnerable
from cuunan.domain.models import Strict, in_vietnam, new_id
from cuunan.nlp.normalize import PHONE, foreign_phones


class HouseholdState(StrEnum):
    CHUA_RO = "chua_ro"  # mặc định: chưa có tin gì về hộ
    DA_SO_TAN = "da_so_tan"
    O_LAI_AN_TOAN = "o_lai_an_toan"  # có hạn; hết hạn thì đọc ra MAT_LIEN_LAC
    CAN_HO_TRO = "can_ho_tro"
    MAT_LIEN_LAC = "mat_lien_lac"
    DA_KIEM_TRA = "da_kiem_tra"


class StatusSource(StrEnum):
    MAC_DINH = "mac_dinh"
    DAN_TRA_LOI = "dan_tra_loi"
    TO_TRUONG = "to_truong"
    DIEM_SO_TAN = "diem_so_tan"
    DOI_DANH_DAU = "doi_danh_dau"
    SU_VU_DONG = "su_vu_dong"
    HET_HAN = "het_han"  # hệ thống đặt MAT_LIEN_LAC khi "ở lại, an toàn" hết hạn
    CAN_BO = "can_bo"
    # F38 US3, US7: một sự vụ mở được gắn với hộ (tin sát nhà, cán bộ chọn tay, hoặc sự vụ kiểm tra). Không phải lần liên
    # lạc với hộ: người báo có thể ở xa, và mở sự vụ kiểm tra là việc của cán bộ chứ không phải tin từ hộ.
    SU_VU_MO = "su_vu_mo"


# "Đã rõ" cho độ phủ (F38 data-model 2.2). "Ở lại, an toàn" chỉ tính khi còn hạn: hạn được áp lúc đọc.
KNOWN_STATES = frozenset(
    {
        HouseholdState.DA_SO_TAN,
        HouseholdState.O_LAI_AN_TOAN,
        HouseholdState.CAN_HO_TRO,
        HouseholdState.DA_KIEM_TRA,
    }
)
# Vào hàng rà soát: trong vùng ngập mà xã chưa biết tình trạng.
REVIEW_STATES = frozenset({HouseholdState.CHUA_RO, HouseholdState.MAT_LIEN_LAC})
# Nguồn là một lần LIÊN LẠC thật với hộ (cập nhật "lần liên lạc cuối"); mặc định, hết hạn và gắn sự vụ thì không.
CONTACT_SOURCES = frozenset(
    set(StatusSource) - {StatusSource.MAC_DINH, StatusSource.HET_HAN, StatusSource.SU_VU_MO}
)


def _no_phone(value: str | None) -> str | None:
    if value is not None and (PHONE.search(value) or foreign_phones(value) or "@" in value):
        raise ValueError("không được chứa số điện thoại hay email (dùng khóa liên lạc đã băm)")
    return value


class Household(Strict):
    household_id: str = Field(min_length=1, max_length=64)
    commune_code: str = Field(min_length=1, max_length=16)  # mã xã mới
    thon: str = Field(min_length=1, max_length=80)
    lat: float | None = Field(None, ge=-90, le=90)
    lon: float | None = Field(None, ge=-180, le=180)
    location_resolution: Literal["nha", "thon"]
    members: int = Field(ge=1, le=50)
    vulnerable: list[Vulnerable] = Field(default_factory=list)
    cannot_self_move: bool = False  # người nằm liệt, khuyết tật vận động, trẻ sơ sinh
    lives_alone: bool = False  # người già sống một mình
    single_storey: bool = False
    contact_ref: str | None = Field(None, max_length=64)  # khóa liên lạc, KHÔNG phải số thô
    list_source: Literal["tong_hop", "di_doi", "bao_tro"] = "tong_hop"
    last_contact_at: AwareDatetime | None = None  # lần cuối có tin từ hộ; rỗng = chưa từng liên lạc được

    @field_validator("household_id", "commune_code", "thon", "contact_ref")
    @classmethod
    def _plain(cls, v: str | None) -> str | None:
        return _no_phone(v)

    @model_validator(mode="after")
    def _consistent(self) -> Self:
        if (self.lat is None) != (self.lon is None):
            raise ValueError("lat và lon phải cùng có hoặc cùng không")
        if self.location_resolution == "nha" and self.lat is None:
            raise ValueError("độ phân giải 'nha' cần tọa độ (lat, lon)")
        if self.lat is not None and self.lon is not None and not in_vietnam(self.lat, self.lon):
            raise ValueError("tọa độ của hộ phải nằm trong hộp giới hạn Việt Nam")
        if len(set(self.vulnerable)) != len(self.vulnerable):
            raise ValueError("vulnerable không được trùng")
        return self


class HouseholdStatus(Strict):
    """Một sự kiện trạng thái hộ, chỉ ghi thêm. Trạng thái hiện tại là sự kiện mới nhất còn hiệu lực."""

    event_id: str = Field(default_factory=lambda: new_id("hst"))
    household_id: str
    state: HouseholdState
    source: StatusSource
    actor_id: str = Field(min_length=1, max_length=64)  # người ghi, hoặc "he-thong"
    at: AwareDatetime
    expires_at: AwareDatetime | None = None
    incident_id: str | None = None
    episode_id: str = "EP-1"

    @model_validator(mode="after")
    def _consistent(self) -> Self:
        if self.state == HouseholdState.O_LAI_AN_TOAN and self.expires_at is None:
            raise ValueError("'ở lại, an toàn' phải có expires_at (im lặng không được tính là an toàn mãi)")
        if self.state != HouseholdState.O_LAI_AN_TOAN and self.expires_at is not None:
            raise ValueError("expires_at chỉ dành cho trạng thái 'ở lại, an toàn'")
        if self.state == HouseholdState.CAN_HO_TRO and not self.incident_id:
            raise ValueError("'cần hỗ trợ' phải gắn incident_id")
        return self


class ReviewRow(Strict):
    """Một dòng hàng rà soát. Không họ tên, không số điện thoại, không khóa liên lạc."""

    household_id: str
    commune_code: str
    thon: str
    members: int
    flags: list[str]  # nhãn tiếng Việt của các cờ yếu thế, theo thứ tự xếp hàng
    state: Literal["chua_ro", "mat_lien_lac"]
    silent_minutes: int | None  # None: chưa từng liên lạc được
    reason_vi: str
    suggestion: Literal["goi_xac_minh", "di_kiem_tra"]  # goi_xac_minh khi có khóa liên lạc
    open_check_request_id: str | None = None  # đề nghị cử người đang chờ người chỉ huy
    open_check_incident_id: str | None = None  # F38 US3: sự vụ kiểm tra đang mở của hộ, nếu có
    # Vì sao hộ có trong hàng: đang ở vùng ngập thật; ở danh sách theo dõi mô phỏng (F40, nước lên thêm chừng này thì tới
    # hộ); hay ở ngoài ảnh vệ tinh, chưa biết có ngập không (FR-002: thiếu bằng chứng không phải là an toàn)
    basis: Literal["vung_ngap", "mo_phong", "ngoai_anh"] = "vung_ngap"
    simulated_stage_delta_cm: int | None = None

    @model_validator(mode="after")
    def _simulated(self) -> Self:
        if (self.basis == "mo_phong") != (self.simulated_stage_delta_cm is not None):
            raise ValueError("dòng mô phỏng, và chỉ dòng mô phỏng, ghi độ lệch mực nước")
        return self


class Coverage(Strict):
    known: int = Field(ge=0)  # hộ trong vùng ngập đã rõ tình trạng
    in_flood: int = Field(ge=0)  # hộ trong vùng ngập
    outside_image: int = Field(
        default=0, ge=0
    )  # hộ ngoài vùng phủ của lớp ngập: chưa biết, không phải không ngập
    ratio: float | None  # None khi in_flood = 0
    has_registry: bool
    flood_layer_version: str
    computed_at: AwareDatetime
    # F38 AC-F38-17: câu cho ô độ phủ; "Chưa có sổ hộ" thay vì 0% hay 100% khi sổ trống
    label_vi: str = ""


class Episode(Strict):
    """Đợt của sổ hộ (F38 AC-F38-15). Trạng thái hộ tính trong đợt đang mở; người chỉ huy đóng đợt thì đợt mới bắt đầu
    với mọi hộ "chưa rõ", lịch sử đợt cũ giữ nguyên."""

    episode_id: str = Field(pattern=r"^EP-\d+$")
    opened_at: AwareDatetime
    closed_at: AwareDatetime | None = None
    closed_by: str | None = None

    @property
    def number(self) -> int:
        return int(self.episode_id.removeprefix("EP-"))


LinkMethod = Literal["khoang_cach", "khoa_ho", "nguoi_chon", "kiem_tra", "diem_danh"]


class HouseholdLink(Strict):
    """Gắn một sự vụ với một hộ (F38 data-model 2.6). ``active = False`` khi đã gỡ; bản ghi không bị xóa."""

    household_id: str
    incident_id: str
    method: LinkMethod
    distance_m: float | None = Field(None, ge=0)
    actor_id: str = Field(min_length=1, max_length=64)
    at: AwareDatetime
    active: bool = True

    @model_validator(mode="after")
    def _distance(self) -> Self:
        if self.method == "khoang_cach" and self.distance_m is None:
            raise ValueError("gắn theo khoảng cách phải có distance_m")
        return self


class SilenceCell(Strict):
    """Một ô lưới của tầng vùng im lặng (F38 data-model 2.5). Không cần sổ hộ: số nhà lấy từ lớp số nhà theo ô."""

    cell_id: str
    buildings_in_flood: int = Field(ge=0)
    located_messages: int = Field(ge=0)
    is_silent: bool
    window_hours: int = Field(ge=1)
    buildings_source: Literal["tong_hop", "that"]
    computed_at: AwareDatetime

    @model_validator(mode="after")
    def _silent_means_no_message(self) -> Self:
        if self.is_silent and self.located_messages > 0:
            raise ValueError("ô có tin có vị trí thì không phải vùng im lặng")
        return self


class CheckRequest(Strict):
    """Đề nghị cử người đến kiểm tra một hộ. Chỉ là đề nghị: chờ người chỉ huy, rồi đi theo luồng giao nhiệm vụ của
    F14 (POL-004). Không tạo sự vụ, không gửi gì ra ngoài."""

    request_id: str = Field(default_factory=lambda: new_id("kt"))
    household_id: str
    status: Literal["CHO_CHI_HUY"] = "CHO_CHI_HUY"
    decider_role: Role = Role.CHI_HUY
    requested_by: str
    requested_role: Role | None = None
    requested_at: AwareDatetime
    note: str = Field("", max_length=200)
