"""Hợp đồng vào/ra của API (OpenAPI sinh tự động tại /docs; web/ sinh kiểu TS từ đây)."""

from __future__ import annotations

from datetime import datetime
from typing import Annotated, Any, Literal

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, SecretStr, field_validator, model_validator

from cuunan.domain.enums import (
    CallbackResult,
    Channel,
    DataRequestKind,
    DataRequestOutcome,
    DataRequestState,
    LocationResolution,
    Priority,
    Role,
    SenderKind,
    TeamActionStatus,
)
from cuunan.domain.models import ReportedLocation, Strict
from cuunan.extraction.image_models import FlagConclusion
from cuunan.nlp.normalize import strip_invisible, whole_data


class ImageIn(BaseModel):
    """Một ảnh kèm tin (F21 contracts/image-api.md). ``mime`` chỉ để tham khảo: định dạng đọc theo nội dung tệp."""

    mime: str = Field(max_length=100)
    data_b64: str = Field(min_length=1)


class FailedIntakeOut(BaseModel):
    msg_id: str
    status_vi: str
    channel: Channel
    received_at: datetime
    text_redacted: str
    attempts: int


class DeviceLocationIn(BaseModel):
    """Vị trí từ nút "Gửi vị trí của tôi" (F05 T037). Nguồn luôn là ``device``, người gửi không chọn được."""

    model_config = ConfigDict(extra="forbid")

    lat: float = Field(ge=-90, le=90)
    lon: float = Field(ge=-180, le=180)
    accuracy_m: float | None = Field(default=None, gt=0, allow_inf_nan=False)

    def to_reported(self) -> ReportedLocation:
        return ReportedLocation(lat=self.lat, lon=self.lon, accuracy_m=self.accuracy_m, source="device")


class MessageIn(BaseModel):
    """Form người dân (F05 GĐ1, contracts/intake-http.md mục 1): chỉ kênh web, giờ nhận do hệ thống đặt.

    Bộ nối kênh (Zalo, SMS) và trình phát lại không đi qua đây: chúng gọi thẳng cổng tiếp nhận trong máy chủ.
    """

    model_config = ConfigDict(extra="forbid")

    # Được rỗng khi có ít nhất một ảnh: cổng ghi "[Tin chỉ có ảnh]" (F21 data-model mục 8). Tin dài hơn ngưỡng trích
    # xuất vẫn được lưu nguyên văn, chỉ phần đầu vào trích xuất (AC-F05-09).
    text: str = Field(default="", max_length=10_000)
    channel: Literal["web"] = "web"
    sender_kind: SenderKind = SenderKind.KHONG_RO
    phone: str | None = Field(default=None, max_length=20, description="Chỉ lưu trong kho PII; AI không thấy")
    # Nhận tối đa 10 ảnh; 3 ảnh đầu được mô tả [Mục tiêu]
    images: list[ImageIn] = Field(default_factory=list, max_length=10)
    attachment_ids: list[Annotated[str, Field(max_length=100)]] = Field(
        default_factory=list,
        max_length=10,
        description="Mã ảnh do POST /api/attachments trả; mã lạ hoặc hết hạn bị bỏ qua, tin vẫn được nhận",
    )
    address: str | None = Field(
        default=None,
        max_length=200,
        description="Địa chỉ người dân tự gõ (thôn, xã, huyện; tên cũ hay mới đều được). Đã che SĐT, chỉ "
        "dùng làm gợi ý giải vị trí cục bộ (ưu tiên hơn địa chỉ do LLM tách), không gửi ra ngoài.",
    )
    location: DeviceLocationIn | None = None  # nút "Gửi vị trí của tôi" (F05 T037)

    @model_validator(mode="before")
    @classmethod
    def _web_form_only(cls, data: Any) -> Any:
        """Câu lỗi riêng cho hai trường GĐ0 đã bỏ (contracts/intake-http.md mục 1), thay câu chung "không được gửi"."""
        if isinstance(data, dict):
            if "received_at" in data:
                raise ValueError("Giờ nhận do hệ thống đặt")
            if data.get("channel", "web") != "web":
                raise ValueError("Form người dân chỉ gửi được qua kênh web")
        return whole_data(data)  # nửa emoji: nhận tin và bỏ ký tự hỏng, không trả 422

    @model_validator(mode="after")
    def _has_content(self) -> MessageIn:
        if len(self.images) + len(self.attachment_ids) > 10:
            raise ValueError("mỗi tin nhận tối đa 10 ảnh")
        if (self.images or self.attachment_ids) and not strip_invisible(self.text).strip():
            return self
        if len(strip_invisible(self.text).strip()) < 3:
            raise ValueError(
                "nội dung tin phải có ít nhất 3 ký tự, không tính khoảng trắng, hoặc kèm ít nhất một ảnh"
            )
        return self


class CallIn(BaseModel):
    """Cuộc gọi do cán bộ trực nhập tay (F05 T041). Kênh luôn là hotline; số điện thoại chỉ vào kho PII."""

    model_config = ConfigDict(extra="forbid")

    text: str = Field(min_length=3, max_length=2000)
    phone: str | None = Field(default=None, max_length=20)

    _whole = model_validator(mode="before")(whole_data)

    @field_validator("text")
    @classmethod
    def _has_content(cls, v: str) -> str:
        if len(strip_invisible(v).strip()) < 3:
            raise ValueError("nội dung cuộc gọi phải có ít nhất 3 ký tự, không tính khoảng trắng")
        return v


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


class AttachmentOut(Strict):
    """Biên nhận của một ảnh tải lên trước (F05 T038): mã là băm nội dung ảnh."""

    attachment_id: str


class TicketReceiptOut(Strict):
    ticket_code: str
    ack_vi: str
    automated: Literal[True] = True


class MessageReceiptOut(TicketReceiptOut):
    """Biên nhận của ``POST /api/messages``. Tin không kèm ảnh vẫn nhận đúng ba trường như cũ (F05 T038)."""

    images_received: int | None = Field(
        default=None,
        ge=0,
        description="Chỉ có khi tin kèm ảnh: số ảnh máy chủ đã nhận, để người gửi biết ảnh tới chưa",
    )


class VoiceTicketOut(TicketReceiptOut):
    """Biên nhận tin thoại (F20): như tin chữ, thêm tình trạng phiên âm."""

    transcript_status: Literal["dang_xu_ly", "xong", "giu_cho"]
    ask_text_vi: str | None = Field(
        default=None, description="Có khi máy chưa nghe được: câu đã duyệt xin người gửi nhắn chữ"
    )


class PriorityIn(BaseModel):
    priority: Priority
    reason: str = Field(min_length=3, max_length=500)


class CallbackAnswers(BaseModel):
    """Bốn câu cố định của lần gọi lại (F10 GĐ1, data-model mục 7): ai, ở đâu, bao nhiêu người, nguy hiểm gì."""

    who: str = Field(min_length=1, max_length=200)
    where: str = Field(min_length=1, max_length=200)
    people: int = Field(ge=1, le=500)
    danger: str = Field(min_length=1, max_length=200)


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
    # Bắt buộc với xác nhận, sai thông tin khi ``callback_answers_required`` bật (main.py trả 422 kèm loc answers)
    answers: CallbackAnswers | None = None


class OnSiteIn(BaseModel):
    """Xác nhận của người tại chỗ hay báo cáo của đội ở hiện trường (F10 GĐ1): một nguồn trực tiếp, không đổi nhãn xác
    minh, không chuyển trạng thái."""

    who_role: Literal["to_truong", "truong_thon", "doi_cuu_ho"]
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
    status: TeamActionStatus
    note: str = Field(default="", max_length=300)
    client_action_id: str | None = Field(default=None, min_length=1, max_length=128)


class ReplayIn(BaseModel):
    scenario: str | None = None
    speed: float = Field(default=600.0, gt=0, le=100_000)
    limit: int | None = Field(default=None, ge=1)


class ReplaySeekIn(BaseModel):
    """Tua tới một mốc giờ kịch bản (F04 AC-F04-21). Phải có múi giờ, để không nhầm giờ máy với giờ kịch bản."""

    to: AwareDatetime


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


# ------------------------------------------------------------------ đăng nhập (F26 GĐ1, contracts/auth-api.md)
class LoginRequest(Strict):
    """Thân ``POST /api/auth/login`` (data-model mục 3). Mật khẩu là ``SecretStr``: không in ra log hay lỗi kiểm dữ liệu."""

    user_id: str = Field(min_length=1, max_length=64)
    password: SecretStr = Field(min_length=1, max_length=256)
    role: Role | None = None


class SearchPlaceOut(Strict):
    """Một cụm nhà nên tìm trước. ``share``: phần trọng số của cụm, để so các cụm với nhau, không phải xác suất đã kiểm."""

    name_vi: str
    lat: float
    lon: float
    plus_code: str  # đọc được qua điện thoại cho đội
    houses: int
    area_km2: float
    share: float


class SearchAreaOut(Strict):
    """Vùng nên tìm trước của một sự vụ mới chỉ biết xã (F08 US8). ``geojson``: hai hình ``tim_truoc`` và ``tim_tiep``."""

    available: bool
    why_not_vi: str | None = None
    clue: Literal["xa_cu", "xa_moi"] | None = None
    clue_vi: str | None = None
    ask_vi: str | None = None
    note_vi: str | None = None
    first_km2: float | None = None
    next_km2: float | None = None
    places: list[SearchPlaceOut] = Field(default_factory=list)
    geojson: dict[str, Any] | None = None


class SessionOut(BaseModel):
    """Phiên vừa mở hay đang mở. ``display_name`` chỉ có ở ``GET /api/auth/me`` (giao diện), không vào nhật ký."""

    user_id: str
    display_name: str | None = None
    role: Role
    communes: list[str]
    team_id: str | None
    expires_at: AwareDatetime


class ReauthRequest(Strict):
    """Thân ``POST /api/auth/reauth``: nhập lại mật khẩu cho đúng một phương án điều động."""

    password: SecretStr = Field(min_length=1, max_length=256)
    plan_id: str = Field(min_length=1, max_length=64)


class ReauthOut(BaseModel):
    """Mã dùng một lần cho tiêu đề ``X-Reauth-Token`` của lần duyệt phương án ``plan_id``."""

    reauth_token: str
    expires_at: AwareDatetime


# ------------------------------------------------------------------ F28 T073: kênh phản ánh (contracts/kenh-phan-anh.md)
class DataRequestRespondIn(BaseModel):
    """Người xử lý đã liên hệ người phản ánh và xếp loại yêu cầu."""

    model_config = ConfigDict(extra="forbid")

    kind: DataRequestKind


class DataRequestCloseIn(BaseModel):
    """Đóng phản ánh. Không làm theo yêu cầu thì ``note`` ghi đã báo người yêu cầu thế nào (ít nhất 10 ký tự)."""

    model_config = ConfigDict(extra="forbid")

    outcome: DataRequestOutcome
    note: str | None = Field(default=None, max_length=500)


class DataRequestOut(Strict):
    """Một dòng của hàng phản ánh: không có khóa liên lạc, chỉ cờ ``has_contact``; chữ tin đã che số điện thoại."""

    request_id: str
    ticket_code: str
    related_ticket: str | None
    channel: Channel
    text: str
    received_at: datetime
    reply_due_at: datetime
    state: DataRequestState
    kind: DataRequestKind | None
    responded_at: datetime | None
    done_due_at: datetime | None
    outcome: DataRequestOutcome | None
    outcome_note: str | None
    closed_at: datetime | None
    handled_by: str | None
    ack_template: str | None
    has_contact: bool
    reply_overdue: bool
    done_overdue: bool


class VoicePurgeIn(BaseModel):
    """Lệnh xóa âm thanh gốc của một tin (F20 AC-F20-21); ``note`` bắt buộc khi lý do là ``khac``."""

    model_config = ConfigDict(extra="forbid")

    reason: Literal["het_han_luu", "rut_dong_y", "khac"]
    note: str | None = Field(default=None, max_length=500)


class VoicePurgeOut(Strict):
    msg_id: str
    purged: bool


class VoiceOverdueOut(Strict):
    """Tin còn giữ âm thanh quá hạn lưu; chỉ mã và giờ, không có chữ của người dân."""

    msg_id: str
    incident_id: str | None
    due_at: datetime


class RetentionCounts(Strict):
    """Số mục tới hạn xóa theo loại (``docs/minh-bach/chinh-sach-luu-giu.md``)."""

    messages: int
    incidents: int
    images: int
    audio: int
    contacts: int
    data_requests: int
    ledger_archives: int


class RetentionNotes(Strict):
    """Thứ quá hạn hay chưa rõ hạn mà hệ thống không tự xóa, để người quản trị xem."""

    messages_without_incident: int
    live_ledger_entries: int
    unlinked_contacts: int
    unlinked_images: int
    archived_sessions: int
    unreadable_archives: int


class RetentionOut(Strict):
    """Kế hoạch xóa theo hạn lưu, hoặc kết quả một lần xóa (``applied``). Chỉ có số đếm, không có mã tin hay nội dung."""

    at: datetime
    applied: bool
    due: RetentionCounts
    files_left: int  # tệp chưa xóa được vì chương trình khác đang mở; lần chạy sau thử lại
    notes: RetentionNotes


class ContactReveal(Strict):
    """Số của người báo trên thẻ nhiệm vụ (F15 data-model mục 5); mỗi lần xem có một bản ghi ``CONTACT:XEM``.

    ``sender_kind``: số này của người gặp nạn hay của người thân báo hộ, để đội biết mình đang gọi cho ai."""

    card_id: str
    phone: str
    sender_kind: SenderKind
    valid_until: datetime


class DataRequestContactOut(Strict):
    """Số thật để người chỉ huy gọi lại người phản ánh; mỗi lần xem có một bản ghi ``DSR:CONTACT_REVEALED``."""

    phone: str


class SimulateOutageRequest(BaseModel):
    """Thân của ``POST /api/mode/simulate-outage`` (F19 T022)."""

    model_config = ConfigDict(extra="forbid")

    on: bool
