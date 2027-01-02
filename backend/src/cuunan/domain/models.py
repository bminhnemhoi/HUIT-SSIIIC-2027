"""Các hợp đồng dữ liệu (schema) bàn giao giữa các bước.

Bất biến 1: không đầu ra LLM nào được dùng khi chưa qua các model này. Mỗi model mang thêm
validator NGỮ NGHĨA, vì đúng cấu trúc chưa có nghĩa là đúng nghĩa (báo cáo mục 5.4).
Thiết kế theo báo cáo mục 5.4–5.6 và đề án mục 4–5.
"""

from __future__ import annotations

import hashlib
import json
import re
import unicodedata
from collections.abc import Iterable, Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from datetime import datetime
from itertools import groupby, pairwise
from typing import Annotated, Any, Literal
from uuid import uuid4

from pydantic import (
    AwareDatetime,
    BaseModel,
    ConfigDict,
    Field,
    ValidationInfo,
    field_validator,
    model_validator,
)

from cuunan.domain.enums import (
    ActorKind,
    CallbackResult,
    Channel,
    DataRequestKind,
    DataRequestOutcome,
    DataRequestState,
    EvidenceType,
    Hazard,
    IncidentState,
    LocationResolution,
    Priority,
    ResultSource,
    Role,
    SenderKind,
    SourceExclusion,
    SourceFlagKind,
    TeamMode,
    TeamStatus,
    UnassignedReason,
    Verdict,
    Vulnerable,
    WaterTrend,
)

# Khung bao lãnh thổ Việt Nam (gồm biển đảo gần bờ). Tọa độ ngoài khung → hỏi lại, không tự đoán.
VN_LAT = (8.0, 23.5)
VN_LON = (102.0, 110.5)

Score01 = Annotated[float, Field(ge=0.0, le=1.0)]

# Lý do hiển thị và ghi nhật ký khi tọa độ nằm ngoài địa bàn hoạt động (hợp đồng C2 với web).
OUT_OF_AREA_VI = "Vị trí ngoài địa bàn — cần xác minh"
# Nhãn của bằng chứng lấy từ lớp ngập minh họa (đa giác tổng hợp cho demo): hiện ra, nhưng không bao giờ là xác nhận.
ILLUSTRATIVE_FLOOD_VI = "Vùng ngập minh họa (dữ liệu tổng hợp)"
# Có luật tính mạng chỉ kích hoạt nhờ vùng ngập minh họa (dữ liệu tổng hợp). Không bắt đầu bằng R_TINH_MANG nên
# tự nó không bao giờ là căn cứ của P1 (validator TriageDecision, POL-005). Sàn P1 vẫn giữ nó trên quyết định đã giữ.
ILLUSTRATIVE_ZONE_RULE = "R_VUNG_NGAP_MINH_HOA"
# Như trên, khi căn cứ là ảnh vệ tinh thật nhưng vị trí mới là gần đúng (tâm xã, tâm thôn): quanh đó có nước, chưa chắc
# đúng chỗ người báo tin.
APPROXIMATE_ZONE_RULE = "R_VUNG_NGAP_GAN_DUNG"
ZONE_BASIS_RULES = frozenset({ILLUSTRATIVE_ZONE_RULE, APPROXIMATE_ZONE_RULE})


def new_id(prefix: str) -> str:
    """Mã ngắn dễ đọc trên giao diện, ví dụ ``inc-cf9a1c2b7d``.

    Ký tự đầu luôn là chữ cái: mười chữ số liền nhau sẽ bị nhật ký và các phép dò hiểu nhầm là số điện thoại."""
    raw = uuid4().hex[:10]
    return f"{prefix}-{'abcdef'[int(raw[0], 16) % 6]}{raw[1:]}"


def in_vietnam(lat: float, lon: float) -> bool:
    return VN_LAT[0] <= lat <= VN_LAT[1] and VN_LON[0] <= lon <= VN_LON[1]


class Strict(BaseModel):
    """Gốc cho mọi schema: cấm trường lạ để LLM không "lén" thêm dữ liệu."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


# ------------------------------------------------------------------ tiếp nhận


class ReportedLocation(Strict):
    """Vị trí người dân tự gửi kèm tin (ghim trên bản đồ hoặc vị trí của thiết bị; F05 data-model mục 2.3).

    Không phải ``Location``: bước định vị (F08) dựng ``Location`` từ nó, đặt bán kính bất định theo ``accuracy_m`` và
    kiểm vùng hoạt động như mọi tọa độ khác. Đặt trong lõi miền để F05 dùng lại, không định nghĩa lớp thứ hai.
    """

    lat: float = Field(ge=-90, le=90)
    lon: float = Field(ge=-180, le=180)
    accuracy_m: float | None = Field(default=None, gt=0, allow_inf_nan=False)
    source: Literal["pin", "device"]


# Văn bản thay cho nội dung tin đã xóa theo hạn lưu (service/retention.py); mã tin và các mã khác của tin được giữ.
PURGED_TEXT = "[Nội dung tin đã xóa theo hạn lưu]"


class RawMessage(Strict):
    """Tin thô đã qua cổng tiếp nhận: SĐT đã được tách sang kho PII (bất biến 6)."""

    msg_id: str = Field(default_factory=lambda: new_id("msg"))
    channel: Channel
    received_at: datetime
    # F01 T053 (AC-F01-26): giữ nguyên văn tới 10.000 ký tự; phần đưa vào trích xuất do F05 cắt và ghi MSG:TRUNCATED.
    text: str = Field(min_length=1, max_length=10_000)
    sender_kind: SenderKind = SenderKind.KHONG_RO
    contact_ref: str | None = None  # khóa tới kho PII, KHÔNG phải số thô
    attachments: list[str] = Field(default_factory=list)  # mã ảnh (F21) hoặc khóa pii://audio/… (F20)
    source_ref: str | None = None  # ví dụ mã tin trong kịch bản phát lại
    reported_location: ReportedLocation | None = None  # tin cũ và kịch bản S1 không có: vẫn nạp được
    # Ô "địa chỉ" người dân tự gõ trên biểu mẫu (đã che SĐT): gợi ý ưu tiên cho bước giải vị trí
    address_hint: str | None = Field(default=None, max_length=200)
    simulated: bool = (
        False  # F05 T030: tin từ máy chủ bot hay cổng SMS giả lập; bàn trực hiện nhãn "mô phỏng"
    )

    @field_validator("received_at")
    @classmethod
    def _tz_aware(cls, v: datetime) -> datetime:
        if v.tzinfo is None:
            raise ValueError("received_at phải có múi giờ (ví dụ +07:00)")
        return v


# ------------------------------------------------------------------ bản phiên âm tin thoại (F20)

# Tin thoại dài hơn không phiên âm mà ghi nhận bằng văn bản giữ chỗ [Mục tiêu]; ``Settings.asr_max_seconds`` ≤ số này
ASR_MAX_SECONDS = 120.0
TRANSCRIPT_PLACEHOLDER_VI = "[Không nhận dạng được tin thoại, cần nghe lại]"
SEGMENT_END_SLACK_S = 0.5  # bộ nhận dạng làm tròn mốc giờ nên đoạn cuối có thể quá thời lượng một chút

Speaker = Literal["nguoi_goi", "tong_dai_vien", "khong_ro"]
SPEAKER_PREFIX: dict[str, str] = {"nguoi_goi": "NG: ", "tong_dai_vien": "TĐV: ", "khong_ro": ""}
RereadField = Literal["people_count", "location", "age", "hazard", "vulnerable"]
RereadReason = Literal["low_confidence", "self_correction", "noise_adjacent", "conflicting_values"]
RereadStatus = Literal["open", "confirmed", "corrected"]


class TranscriptSegment(Strict):
    """Một đoạn của bản phiên âm (F20 data-model mục 2.1). ``text`` phải là chữ đã che số điện thoại."""

    model_config = ConfigDict(frozen=True)

    start_s: float = Field(ge=0, allow_inf_nan=False)
    end_s: float = Field(gt=0, allow_inf_nan=False)
    text: str = Field(default="", max_length=2000)
    confidence: Score01
    speaker: Speaker
    unclear: bool = False  # bị lọc vì không rõ lời (research.md R5): không góp chữ vào ``Transcript.text``

    @field_validator("text")
    @classmethod
    def _one_line_nfc(cls, v: str) -> str:
        """Một dòng, để chữ trong đoạn không giả làm một lượt lời khác ("\\nTĐV: …")."""
        return " ".join(unicodedata.normalize("NFC", v).split())

    @model_validator(mode="after")
    def _semantic(self) -> TranscriptSegment:
        if self.end_s <= self.start_s:
            raise ValueError("đoạn phải kết thúc sau khi bắt đầu")
        return self


class Transcript(Strict):
    """Bản phiên âm của một tin thoại (F20 data-model mục 2.2). Không ai sửa được: người trực sửa trường của sự vụ, không
    sửa bản này. Độ tin cậy ở đây không bao giờ là đầu vào xếp mức."""

    model_config = ConfigDict(frozen=True)

    msg_id: str = Field(min_length=1)
    audio_ref: str | None = Field(default=None, pattern=r"^pii://audio/[0-9a-f]{16}$")
    audio_sha256: str | None = Field(default=None, pattern=r"^[0-9a-f]{64}$")
    duration_s: float | None = Field(gt=0, allow_inf_nan=False)  # None: tệp không đọc được, chỉ khi giữ chỗ
    segments: list[TranscriptSegment] = Field(default_factory=list)
    engine: str = Field(min_length=1)
    model_version: str = Field(min_length=1)
    params_version: str = Field(min_length=1)
    source: Literal[ResultSource.LIVE, ResultSource.CACHED]
    synthetic: bool  # theo cấu hình triển khai, không theo người gửi (FR-017)
    placeholder: bool = False

    @model_validator(mode="after")
    def _semantic(self) -> Transcript:
        if (self.audio_ref is None) != (self.audio_sha256 is None):
            raise ValueError("khóa âm thanh và mã băm phải cùng có hoặc cùng không")
        if self.audio_ref and self.audio_sha256 and not self.audio_ref.endswith(self.audio_sha256[:16]):
            raise ValueError("khóa âm thanh không khớp mã băm")
        for prev, cur in pairwise(self.segments):
            if cur.start_s < prev.end_s:
                raise ValueError("các đoạn phải theo thứ tự thời gian và không chồng nhau")
        heard = any(s.text for s in self.segments if not s.unclear)
        if self.placeholder:
            if heard:
                raise ValueError("đã nghe ra chữ thì không được dùng văn bản giữ chỗ")
            return self
        if not heard:
            raise ValueError("bản phiên âm không có chữ nào thì phải là bản giữ chỗ")
        if self.duration_s is None or self.duration_s > ASR_MAX_SECONDS:
            raise ValueError(f"thời lượng phải biết trước và không quá {ASR_MAX_SECONDS:g} giây")
        if self.segments[-1].end_s > self.duration_s + SEGMENT_END_SLACK_S:
            raise ValueError("đoạn cuối vượt quá thời lượng âm thanh")
        return self

    @property
    def text(self) -> str:
        """Văn bản đưa vào trích xuất: mỗi lượt lời một dòng, có "NG:"/"TĐV:" khi biết ai nói; bỏ đoạn không rõ lời."""
        if self.placeholder:
            return TRANSCRIPT_PLACEHOLDER_VI
        clear = [s for s in self.segments if s.text and not s.unclear]
        turns = [(who, " ".join(s.text for s in run)) for who, run in groupby(clear, lambda s: s.speaker)]
        return "\n".join(f"{SPEAKER_PREFIX[who]}{said}" for who, said in turns)

    @property
    def min_confidence(self) -> float:
        return min((s.confidence for s in self.segments if s.text and not s.unclear), default=0.0)


class RereadFlag(Strict):
    """Cờ "đọc lại" của một trường nghe không chắc (F20 data-model mục 2.3). Bước xếp mức không bao giờ đọc cờ này."""

    model_config = ConfigDict(frozen=True)

    field: RereadField
    reason: RereadReason
    heard: list[Annotated[str, Field(min_length=1, max_length=200)]] = Field(min_length=1, max_length=5)
    chosen: str | None = Field(default=None, max_length=200)
    status: RereadStatus = "open"
    segment_index: list[Annotated[int, Field(ge=0)]] = Field(default_factory=list)


_SUB_COMMUNE = frozenset({LocationResolution.TOA_DO, LocationResolution.SO_NHA, LocationResolution.THON_TO})


DOUBT_MAX_CHARS = 300


class Location(Strict):
    raw_text: str = ""
    lat: float | None = None
    lon: float | None = None
    plus_code: str | None = None
    commune_code: str | None = None  # ward_code sau 1/7/2025
    commune_name: str | None = None  # tên xã/phường mới
    province_name: str | None = None  # tên tỉnh mới
    old_admin_text: str | None = None  # tên cũ người dân dùng (nếu có)
    resolution: LocationResolution = LocationResolution.KHONG_RO
    confidence: Score01 = 0.0
    # Bán kính (m) của vùng người cần cứu có thể đang ở, quanh (lat, lon). Tọa độ là tâm xã thì bán kính
    # là cỡ cả xã, kể cả khi nhãn là thôn hay số nhà. None khi chưa có tọa độ.
    uncertainty_m: float | None = Field(default=None, ge=0)
    # False: tọa độ nằm ngoài địa bàn hoạt động, nên không đề xuất điều đội mà chờ người xác minh.
    # None: chưa có tọa độ, hoặc không có dữ liệu địa bàn để kiểm.
    in_area: bool | None = None
    # F08 data-model mục 9: độ chính xác (m) do thiết bị báo kèm vị trí người dân gửi; khi có, đó là bán kính bất định.
    accuracy_m: int | None = Field(default=None, ge=1, le=5000)
    # F08 data-model mục 10: điều chưa chắc về vị trí, viết cho người trực: tin nêu một xã mà tọa độ ở xa xã đó, hoặc xã cũ
    # nay đã chia cho nhiều xã. Chỉ có tên xã và khoảng cách làm tròn, không có tọa độ.
    doubt_vi: str | None = Field(default=None, max_length=DOUBT_MAX_CHARS)
    # F08 T050: ``resolution`` là tin nêu tới đâu, hai trường này nói tọa độ là gì. Tên thôn, khu phố tin nêu ("thôn 2"), và
    # tọa độ có phải chỉ là tâm xã không (danh bạ chưa có điểm của thôn đó).
    hamlet_vi: str | None = Field(default=None, max_length=80)
    commune_centre: bool = False

    @model_validator(mode="after")
    def _semantic(self) -> Location:
        if (self.lat is None) != (self.lon is None):
            raise ValueError("lat và lon phải cùng có hoặc cùng không")
        if self.lat is not None and self.lon is not None and not in_vietnam(self.lat, self.lon):
            raise ValueError("tọa độ ngoài lãnh thổ Việt Nam: hỏi lại người dân, không tự đoán")
        if self.resolution == LocationResolution.KHONG_RO and self.lat is not None:
            raise ValueError("đã có tọa độ thì độ phân giải không thể là 'khong_ro'")
        if self.lat is None and (self.uncertainty_m is not None or self.in_area is not None):
            raise ValueError("chưa có tọa độ thì không có bán kính bất định hay kết quả kiểm địa bàn")
        if self.accuracy_m is not None and (self.lat is None or self.resolution != LocationResolution.TOA_DO):
            raise ValueError("độ chính xác thiết bị chỉ đi kèm tọa độ do thiết bị hoặc ghim gửi")
        return self

    @property
    def usable(self) -> bool:
        """Vị trí đủ để điều đội tới (có tọa độ trong địa bàn, tối thiểu cấp thôn/tổ)."""
        return self.lat is not None and self.in_area is not False and self.resolution in _SUB_COMMUNE


class ExtractedRequest(Strict):
    """Đầu ra của bước Intake (tầng L0). LLM hoặc bộ quy tắc điền; validator chặn."""

    report_id: str
    channel: Channel
    received_at: datetime
    reporter_is_victim: bool | None = None
    sender_kind: SenderKind = SenderKind.KHONG_RO
    people_count: int | None = Field(default=None, ge=1, le=500)
    vulnerable: list[Vulnerable] = Field(default_factory=list)
    hazards: list[Hazard] = Field(min_length=1)
    water_trend: WaterTrend = WaterTrend.KHONG_RO
    says_already_safe: bool = False  # "đã được cứu rồi", "đừng share nữa"
    # có câu "đã an toàn" mà tin vẫn báo nguy hiểm tính mạng: không bao giờ tự xếp P3, người trực thấy câu đó
    # (R_BAO_DA_AN_TOAN) để gọi lại hỏi rõ. Nguy hiểm ở câu/vế sau ("còn bố vẫn kẹt") thì says_already_safe=False.
    partly_safe: bool = False
    # còn trú trên gác, lầu, tầng trên trong nhà đang ngập (chỉ do quy tắc đọc): bị cắt đường ra, ít nhất P2
    sheltering_upstairs: bool = False
    # vết nứt, đồi núi kêu, nước suối đục bất thường phía trên chỗ có người ở (chỉ do quy tắc đọc): ít nhất P2
    landslide_signs: bool = False
    # Ba dấu hiệu cần giúp trong vài giờ (extraction/needs.py, chỉ do quy tắc đọc): mỗi cái là một sàn P2
    needs_care: bool = False  # cần thuốc, cần y tế, đang ốm
    needs_moving: bool = False  # người khó tự đi cần được đưa đi, hoặc chỗ đang ở không còn an toàn
    cut_off: bool = False  # có người ở đó và nước, sạt lở đã cắt đường ra
    # người trong tin đang ở điểm tránh trú, nước chưa vào hoặc còn tầng trên; thông báo chung không nêu ai cần giúp
    # (extraction/situation.py): không áp các luật "người yếu trong vùng nước"
    at_shelter: bool = False
    general_notice: bool = False
    # từ nguy hiểm chỉ nằm trong câu kể chuyện đã xong, tin cũ, tin đồn, diễn tập (extraction/closed.py)
    told_as_over: bool = False
    # Tin nói thẳng "nguy hiểm tính mạng", "sắp chết" (extraction/life_threat.py): rõ thì sàn P1, chưa rõ thì người trực đọc
    life_threat_stated: bool = False
    life_threat_unclear: bool = False
    # Người đọc thứ hai (extraction/second_reader.py, mặc định tắt) nghi có người đang nguy: chỉ đưa tin P3 sang người trực
    second_reader_alarm: bool = False
    asks_for_help: bool = False  # "cứu với", "SOS", "khẩn cấp", "help": không bao giờ tự xếp P2/P3
    contact_lost: bool = False  # người báo hộ không liên lạc được với người cần cứu
    is_reshare: bool = False  # tin chia sẻ lại/lan truyền, người gửi không trực tiếp biết
    contact_ref: str | None = None
    # F10 GĐ1: dấu vân tay văn bản (nlp.fingerprint) để tin trùng chữ tính một người quan sát; không chứa nội dung tin
    text_fingerprint: str | None = None
    # F21 T024: mỗi bức ảnh của tin một khóa (mã ảnh đầu tiên cùng bức); tin chung khóa tính một người quan sát
    image_origins: list[str] = Field(default_factory=list)
    location: Location
    missing_fields: list[str] = Field(default_factory=list)
    extraction_confidence: Score01
    source: ResultSource
    model_version: str

    @model_validator(mode="after")
    def _semantic(self) -> ExtractedRequest:
        no_place = self.location.resolution == LocationResolution.KHONG_RO or self.location.in_area is False
        if no_place and "location" not in self.missing_fields:
            self.missing_fields.append("location")  # ngoài địa bàn thì hỏi lại, như khi chưa có vị trí
        if self.contact_ref is None and "contact" not in self.missing_fields:
            self.missing_fields.append("contact")
        if self.says_already_safe and Hazard.MAC_KET in self.hazards and self.reporter_is_victim:
            raise ValueError("mâu thuẫn: chính nạn nhân báo vừa mắc kẹt vừa đã an toàn")
        return self


# ------------------------------------------------------------------ bằng chứng & sự vụ


class EvidenceItem(Strict):
    evidence_id: str = Field(default_factory=lambda: new_id("ev"))
    type: EvidenceType
    detail: str
    source: str  # ví dụ "Open-Meteo (bản lưu)", "gọi lại bởi truc_xa"
    at: datetime
    callback_result: CallbackResult | None = None
    weight: float = Field(default=0.0, ge=-1.0, le=1.0)  # đóng góp vào điểm tin cậy
    # Dữ liệu minh họa/tổng hợp (ví dụ lớp ngập demo): hiện để giải thích, không tính vào C, không phải nguồn độc lập
    # hay xác nhận.
    illustrative: bool = False
    # F10 GĐ1 (AC-F10-21): bằng chứng vùng ngập dựng từ vị trí cũ, đã thay khi vị trí đổi (ví dụ "vị trí ghim"). Giữ
    # lại để truy vết, không xóa; không tính vào C, không kích hoạt luật tính mạng.
    superseded_by: str | None = None

    @model_validator(mode="after")
    def _callback_consistency(self) -> EvidenceItem:
        if (self.type == EvidenceType.GOI_LAI) != (self.callback_result is not None):
            raise ValueError("chỉ bằng chứng loại goi_lai mới có callback_result, và bắt buộc phải có")
        if self.illustrative and (self.type == EvidenceType.GOI_LAI or self.weight != 0.0):
            raise ValueError("bằng chứng minh họa không phải kết quả gọi lại và không có trọng số")
        if self.superseded_by is not None and self.weight != 0.0:
            raise ValueError("bằng chứng đã bị thay không có trọng số")
        return self

    @property
    def active(self) -> bool:
        """Còn hiệu lực: chưa bị thay."""
        return self.superseded_by is None


class TriageDecision(Strict):
    """Đầu ra của tầng L1: quy tắc + công thức đa tiêu chí, không phải LLM tự xếp."""

    incident_id: str
    urgency: float = Field(ge=0, le=100)  # U — công thức công khai (báo cáo mục 6.3)
    credibility: Score01  # C — từ sổ bằng chứng
    actionability: Score01  # A — có vị trí dùng được và liên lạc được?
    criteria: dict[str, Score01]
    category: Priority
    abstained: bool
    rule_hits: list[str] = Field(default_factory=list)
    rationale_vi: str = Field(max_length=800)
    rationale_source: ResultSource = ResultSource.RULES
    rationale_model_version: str = "template"
    evidence_ids: list[str] = Field(min_length=1)
    ruleset_version: str
    model_version: str
    decided_by: ActorKind = ActorKind.SYSTEM
    override_reason: str | None = None

    @model_validator(mode="after")
    def _semantic(self) -> TriageDecision:
        life_rule = any(r.startswith("R_TINH_MANG") for r in self.rule_hits)
        if self.category == Priority.P1 and not life_rule and self.decided_by != ActorKind.HUMAN:
            raise ValueError("P1 do hệ thống đặt phải có ít nhất một quy tắc R_TINH_MANG_* kích hoạt")
        if self.abstained and self.category != Priority.CHO_NGUOI_DUYET:
            raise ValueError("đã từ chối tự quyết thì mức phải là CHO_NGUOI_DUYET")
        if self.decided_by == ActorKind.HUMAN and not self.override_reason:
            raise ValueError("quyết định của người phải kèm lý do")
        return self


# AG5 lúc chạy (F01 T040): chỉ ``transition()`` mở cờ này khi đổi trạng thái. ContextVar nên luồng khác không mượn được.
_STATE_UNLOCKED: ContextVar[bool] = ContextVar("cuunan_state_unlocked", default=False)
AG5_MESSAGE = "AG5: chỉ hàm chuyển trung tâm được đổi trạng thái (domain/state_machine.transition)"


@contextmanager
def state_unlocked() -> Iterator[None]:
    """Chỉ dùng trong ``domain/state_machine.py``: cho phép gán ``Incident.state`` trong khối ``with``."""
    token = _STATE_UNLOCKED.set(True)
    try:
        yield
    finally:
        _STATE_UNLOCKED.reset(token)


class DuplicateCandidate(Strict):
    """Cờ "có thể trùng" (F09 GĐ0): sự vụ kia, điểm, lý do. Người trực quyết; cờ không đổi mức, trạng thái hay đội.

    Cờ luôn hai chiều: sự vụ A có cờ tới B thì B có cờ tới A (bộ điều phối gắn cả hai).
    """

    incident_id: str = Field(min_length=1)
    ticket_code: str | None = None  # mã phiếu của sự vụ kia, để bàn trực hiện
    score: Score01
    reasons: list[str] = Field(min_length=1)
    kind: Literal["VUNG_BIEN", "KHAC_NGUOI", "CUNG_SO_KHAC_HO", "CUNG_HO"]
    msg_id: str = Field(min_length=1)  # tin làm phát sinh cờ
    flagged_at: AwareDatetime

    @model_validator(mode="after")
    def _reasons_readable(self) -> DuplicateCandidate:
        if any(not r.strip() for r in self.reasons):
            raise ValueError("lý do gắn cờ không được rỗng")
        return self


class SourceTally(Strict):
    """Sổ đếm nguồn (F10 GĐ1): người quan sát trực tiếp, gián tiếp, và tin không cộng nguồn kèm lý do."""

    direct: int = Field(ge=0)
    indirect: int = Field(ge=0)
    excluded: dict[str, SourceExclusion] = Field(default_factory=dict)


class SourceFlag(Strict):
    """Cờ nguồn (F10 GĐ1) cho người duyệt. Cố ý không có trường mức hay trạng thái: cờ không quyết gì."""

    kind: SourceFlagKind
    report_ids: list[str] = Field(min_length=1)
    at: AwareDatetime


class Incident(BaseModel):
    """Sự vụ đã gộp (VerifiedIncident). Một sự vụ = một hộ hoặc một điểm nguy hiểm."""

    model_config = ConfigDict(extra="forbid", validate_assignment=True)

    def __setattr__(self, name: str, value: Any) -> None:
        """AG5 (AC-F01-23): ngoài ``transition()`` không ai gán được ``state``; tạo mới và nạp lại từ kho vẫn được."""
        if name == "state" and not _STATE_UNLOCKED.get():
            raise AttributeError(AG5_MESSAGE)
        super().__setattr__(name, value)

    incident_id: str = Field(default_factory=lambda: new_id("inc"))
    state: IncidentState = (
        IncidentState.RECEIVED
    )  # F01 T008: sự vụ mới bắt đầu ở RECEIVED, mọi bước sau qua transition()
    report_ids: list[str] = Field(min_length=1)
    requests: list[ExtractedRequest] = Field(default_factory=list, exclude=True)
    location: Location
    people_count: int | None = None
    vulnerable: list[Vulnerable] = Field(default_factory=list)
    hazards: list[Hazard] = Field(default_factory=list)
    water_trend: WaterTrend = WaterTrend.KHONG_RO
    independent_sources: int = 1
    # F10 GĐ1: tin không cộng nguồn do lịch sử cả đợt (đồng loạt, số từng báo sai) và cờ tương ứng cho người duyệt
    excluded_reports: dict[str, SourceExclusion] = Field(default_factory=dict)
    source_flags: list[SourceFlag] = Field(default_factory=list)
    evidence: list[EvidenceItem] = Field(default_factory=list)
    credibility: Score01 = 0.0
    first_reported_at: datetime
    last_update_at: datetime
    last_confirmed_at: datetime | None = None
    triage: TriageDecision | None = None
    assigned_team_id: str | None = None
    # F14 T027 (AC-F14-15): đội hỗ trợ đã được duyệt đi cùng đội chính; nhả cùng lệnh chính. Về hàng chờ thì xóa (lần đề
    # xuất sau tách lại), đã an toàn thì giữ để biết ai đã đi.
    support_team_ids: list[str] = Field(default_factory=list)
    ticket_code: str | None = None
    # F09 GĐ0: cờ "có thể trùng" tới sự vụ khác (mỗi sự vụ kia tối đa một cờ); sự vụ sinh ra khi tách tin từ sự vụ nào
    possible_duplicates: list[DuplicateCandidate] = Field(default_factory=list)
    split_from: str | None = None
    # F13 data-model (GĐ1): sự vụ giữ lại khi người gộp tay sự vụ này vào đó; mã phiếu cũ tra ra sự vụ đó
    merged_into: str | None = None
    arrived_at: AwareDatetime | None = None

    @property
    def has_successful_callback(self) -> bool:
        return any(
            e.type == EvidenceType.GOI_LAI and e.callback_result == CallbackResult.XAC_NHAN
            for e in self.evidence
        )

    @property
    def reported_only_by_relatives(self) -> bool:
        return bool(self.requests) and all(r.reporter_is_victim is False for r in self.requests)

    @model_validator(mode="after")
    def _timeline(self) -> Incident:
        # F01 T044 (AC-F01-25): lần cập nhật cuối không thể trước lần báo đầu tiên.
        if self.last_update_at < self.first_reported_at:
            raise ValueError("last_update_at không được trước first_reported_at")
        # F09 T003: cờ không trỏ chính sự vụ, mỗi sự vụ kia một cờ; sự vụ không tách từ chính nó
        others = [c.incident_id for c in self.possible_duplicates]
        if self.incident_id in others:
            raise ValueError("cờ có thể trùng không được trỏ chính sự vụ")
        if len(set(others)) != len(others):
            raise ValueError("mỗi sự vụ kia chỉ có một cờ có thể trùng")
        if self.split_from == self.incident_id:
            raise ValueError("split_from không được là chính sự vụ")
        if self.merged_into == self.incident_id:
            raise ValueError("merged_into không được là chính sự vụ")
        return self


# ------------------------------------------------------------------ nguồn lực & điều động


class Team(Strict):
    team_id: str
    name: str
    mode: TeamMode
    capacity: int = Field(ge=1, le=200)
    skills: list[str] = Field(default_factory=list)
    lat: float
    lon: float
    status: TeamStatus = TeamStatus.SAN_SANG
    synthetic: bool = True

    @model_validator(mode="after")
    def _in_vn(self) -> Team:
        if not in_vietnam(self.lat, self.lon):
            raise ValueError("vị trí đội ngoài lãnh thổ Việt Nam")
        return self


class Assignment(Strict):
    incident_id: str = Field(min_length=1)  # F01 T045: lệnh phải chỉ rõ sự vụ và đội
    team_id: str = Field(min_length=1)
    mode: TeamMode
    eta_minutes: float = Field(gt=0)
    # F23 T016 (data-model.md mục 3, research.md R5): mã tham chiếu "route:<plan_id>:<incident_id>:<team_id>" tới kho
    # tuyến, KHÔNG chứa hình học: tọa độ người bị nạn không vào nhật ký (nguyên tắc VI). Hình học lấy qua
    # GET /api/dispatch/{plan_id}/routes, chỉ cho bàn trực.
    route_ref: str | None = Field(default=None, pattern=r"^route:[^:\s]+:[^:\s]+:[^:\s]+$")
    # F14 T011 (AC-F14-10): số người thật của sự vụ, không cắt cho vừa sức chứa (None: chưa biết số người). Vượt sức
    # chứa của đội nhận lệnh thì có cảnh báo để người chỉ huy thấy trước khi duyệt; GĐ1 tách thành nhiều lệnh.
    people_total: int | None = Field(default=None, ge=1)
    capacity_warning: str | None = None
    # F14 T027 (AC-F14-15, thiết kế Vai A duyệt 18/12/2026): số người đội của lệnh này chở khi sự vụ được tách cho nhiều
    # đội (lệnh chính và mọi lệnh hỗ trợ); None: sự vụ không tách, đội nhận cả sự vụ.
    people_carried: int | None = Field(default=None, ge=1)
    # F23: thời gian của lệnh lấy từ đâu. tranh_ngap: tuyến đường bộ của bộ định tuyến, đã kiểm lại không cắt lớp chặn;
    # uoc_luong: đường chim bay (mặc định, như GĐ0); mat_nuoc: ca nô theo đường thẳng trên mặt nước; bang_luu_san:
    # bảng thời gian theo đường của F14 (chưa tránh vùng ngập).
    route_source: Literal["tranh_ngap", "uoc_luong", "mat_nuoc", "bang_luu_san"] = "uoc_luong"
    # Sự vụ nằm trong vùng ngập: tuyến đường bộ dừng ở mép, thời gian chỉ tính chặng đường bộ (research.md R3)
    access_point_only: bool = False
    # Lệnh chưa có tuyến tránh mà đường thẳng cắt lớp chặn: người chỉ huy thấy thời gian này có thể sai (F23 FR-014).
    # ``crosses_drawn``: trong các vùng bị cắt có vùng chặn do người trực vẽ, không chỉ vùng ngập lưu sẵn.
    crosses_closure: bool = False
    crosses_drawn: bool = False
    # Xe chỉ tới được con đường gần nhất, còn chừng này mét tới nơi. Thời gian đã tính quãng đó như đi bộ.
    off_road_m: int = Field(default=0, ge=0)

    @model_validator(mode="after")
    def _route(self) -> Assignment:
        boat = self.mode == TeamMode.CA_NO
        if self.route_source == "tranh_ngap" and self.route_ref is None:
            raise ValueError("lệnh tránh ngập phải có route_ref tới kho tuyến")
        if boat and self.route_source not in {"mat_nuoc", "uoc_luong"}:
            raise ValueError("lệnh ca nô chỉ tính theo mặt nước hoặc ước lượng, không theo đường bộ")
        if self.crosses_closure and self.route_source in {"tranh_ngap", "mat_nuoc"}:
            raise ValueError(
                "crosses_closure chỉ dành cho lệnh chưa có tuyến tránh: tuyến tránh ngập không được cắt lớp chặn"
            )
        if self.crosses_drawn and not self.crosses_closure:
            raise ValueError("crosses_drawn phải đi cùng crosses_closure")
        if self.access_point_only and boat:
            raise ValueError("access_point_only chỉ dành cho đội đường bộ: ca nô đi được vào vùng ngập")
        if self.people_carried is not None and (
            self.people_total is None or self.people_carried > self.people_total
        ):
            raise ValueError("people_carried chỉ có khi biết số người, và không vượt số người của sự vụ")
        return self


class PlanExplanation(Strict):
    """F14 T032 (AC-F14-17): lời diễn giải cho người chỉ huy đọc. Không tham gia quyết định, không vào băm đầu vào;
    nhật ký chỉ giữ SHA-256 của câu.

    Mã trong ``cited_ids`` được đối chiếu với phương án lúc sinh lời (``dispatch/explain.py``), không phải ở đây: người
    chỉ huy đổi đội hay chỉ duyệt một phần thì lời của bản đề xuất được giữ, kèm câu nói rõ là lời trước khi sửa."""

    text_vi: str = Field(min_length=1, max_length=800)
    source: ResultSource  # live | cached: do mô hình viết và đã qua kiểm; rules: câu theo mẫu
    model_version: str = Field(default="template", min_length=1)
    cited_ids: list[str] = Field(default_factory=list)


class DispatchPlan(Strict):
    """Tầng L2: solver quyết. Kế hoạch chỉ là ĐỀ XUẤT cho tới khi người chỉ huy duyệt (I1)."""

    plan_id: str = Field(default_factory=lambda: new_id("plan"))
    solver: Literal["vroom", "greedy"]  # greedy = phương án dự phòng khi VROOM lỗi
    solver_version: str
    objective: Literal["thoi_gian_co_trong_so_uu_tien"] = "thoi_gian_co_trong_so_uu_tien"
    closures_snapshot: str = "none"  # phiên bản lớp đường ngập đã dùng
    # F14 T029 (AC-F14-16): nguồn thời gian di chuyển và phiên bản: "bang-theo-duong:<phiên bản>", kèm "+uoc-luong(...)"
    # khi có điểm hay phương tiện bảng không phủ; không có bảng thì là ước lượng đường chim bay.
    travel_time_source: str = Field(default="uoc-luong-duong-chim-bay-x1.4", min_length=1)
    # F23 T024: lớp chặn đường đổi sau khi lập phương án (chỉ gắn cờ, không tính lại; người chỉ huy nên đề xuất lại)
    closures_changed: bool = False
    # F23 T016: số cặp đội–sự vụ đường bộ phải dùng ước lượng vì bộ định tuyến không trả lời (data-model.md mục 4)
    fallback_pairs: int = Field(default=0, ge=0)
    assignments: list[Assignment]
    # F14 T027 (AC-F14-15): lệnh của đội hỗ trợ cho sự vụ đông hơn sức chứa của đội chính. Mỗi lệnh hỗ trợ trỏ tới một sự
    # vụ đã có lệnh chính trong ``assignments``; đội hỗ trợ không có lệnh nào khác trong phương án. Chỉ lệnh chính chạy
    # máy trạng thái; đội hỗ trợ được giao, giữ và nhả cùng lệnh chính.
    support_assignments: list[Assignment] = Field(default_factory=list)
    unassigned: list[str] = Field(default_factory=list)  # sự vụ chưa có đội: ở lại hàng chờ, P1 có cảnh báo
    # F14 T010 (AC-F14-04, AC-F14-06): đúng một lý do cho mỗi sự vụ trong ``unassigned`` (khóa trùng đúng tập đó)
    unassigned_reasons: dict[str, UnassignedReason] = Field(default_factory=dict)
    # P1 đang chờ người xem lại (REVIEW): solver đã chọn đội cho nó, đội đó được giữ lại, không đề xuất cho ai khác
    held_for_review: list[str] = Field(default_factory=list)
    explanation: PlanExplanation | None = None  # F14 T032: lời diễn giải của bản đề xuất
    # KHONG_CO_LENH: solver không giao được lệnh nào (hợp đồng C7). Trạng thái kết thúc, không chờ ai duyệt;
    # nhật ký vẫn ghi PLAN:DE_XUAT kèm danh sách chưa có đội như mọi lần đề xuất.
    status: Literal["DE_XUAT", "DA_DUYET", "TU_CHOI", "KHONG_CO_LENH"] = "DE_XUAT"
    approver_id: str | None = None
    created_at: datetime

    @model_validator(mode="after")
    def _approval(self) -> DispatchPlan:
        if self.status == "KHONG_CO_LENH" and self.assignments:
            raise ValueError("kế hoạch KHONG_CO_LENH không được có phân công")
        if self.status in {"DA_DUYET", "TU_CHOI"} and not self.approver_id:
            raise ValueError("kế hoạch đã duyệt/từ chối phải có approver_id (I1)")
        if set(self.unassigned_reasons) != set(self.unassigned):
            raise ValueError(
                "mỗi sự vụ chưa có đội phải có đúng một lý do, và chỉ sự vụ chưa có đội mới có lý do"
            )
        if {a.incident_id for a in self.assignments} & set(self.unassigned):
            raise ValueError("không sự vụ nào vừa có lệnh vừa chưa có đội")
        main_ids = {a.incident_id for a in self.assignments}
        main_teams = {a.team_id for a in self.assignments}
        support_teams = [s.team_id for s in self.support_assignments]
        if any(s.incident_id not in main_ids for s in self.support_assignments):
            raise ValueError("lệnh hỗ trợ phải trỏ tới sự vụ đã có lệnh chính trong phương án")
        if len(set(support_teams)) != len(support_teams) or main_teams & set(support_teams):
            raise ValueError("đội hỗ trợ chỉ nhận một lệnh hỗ trợ và không có lệnh chính nào trong phương án")
        if (
            any(a.route_source == "tranh_ngap" for a in self.assignments)
            and "@" not in self.closures_snapshot
        ):
            raise ValueError(
                "có lệnh tránh ngập thì closures_snapshot phải mang phiên bản lớp chặn (<layer_id>@<băm>)"
            )
        teams = [a.team_id for a in self.assignments]
        if len(teams) != len(set(teams)) and self.solver == "greedy":
            raise ValueError("phương án greedy không được giao một đội cho hai sự vụ")
        return self


# ------------------------------------------------------------------ F28 T073: kênh phản ánh
class DataSubjectRequest(Strict):
    """Một phản ánh hay yêu cầu về dữ liệu cá nhân (Luật 91/2025/QH15 Điều 19 khoản 2 điểm d), theo
    ``specs/028-transparency-pack/contracts/kenh-phan-anh.md`` mục 2. Không mang số thô: chỉ khóa của kho dữ liệu cá
    nhân; chữ tin và ghi chú đã che số điện thoại."""

    request_id: str
    ticket_code: str
    related_ticket: str | None = None
    channel: Channel
    contact_ref: str | None = None
    text: str
    received_at: datetime
    reply_due_at: datetime
    state: DataRequestState = DataRequestState.MOI
    kind: DataRequestKind | None = None
    responded_at: datetime | None = None
    done_due_at: datetime | None = None
    outcome: DataRequestOutcome | None = None
    outcome_note: str | None = None
    closed_at: datetime | None = None
    handled_by: str | None = None
    ack_template: str | None = None


# ------------------------------------------------------------------ đầu ra & quản trị


class CitizenMessage(Strict):
    ticket_code: str = Field(pattern=r"^[A-Z0-9]{6,10}$")
    contact_ref: str | None
    channel: Channel
    template_id: str = Field(
        pattern=r"^[A-Z][A-Z0-9_]*$"
    )  # mã mẫu tin đã duyệt (POL-002), không phải chữ tự do
    body_vi: str = Field(max_length=500)
    automated: Literal[True] = True  # Luật AI: tin do máy soạn phải ghi rõ là tự động

    @field_validator("body_vi")
    @classmethod
    def _no_raw_phone(cls, v: str) -> str:
        # F01 T045 (bất biến 6): tin gửi dân chỉ mang mã theo dõi, không bao giờ mang số điện thoại thô.
        if _RAW_PHONE.search(v):
            raise ValueError("tin gửi người dân không được chứa số điện thoại")
        return v


_RAW_PHONE = re.compile(r"(?<!\d)(?:\+?84|0)(?:[\s.\-]?\d){9}(?!\d)")
# Hành động gắn với một sự vụ cụ thể: thiếu incident_id thì cổng chính sách không biết đang xét cái gì. Giao nhiệm vụ
# còn được xét cho cả phương án trước khi đồ thị điều động chạy tiếp (``decide_plan``), khi đó mang ``plan_id``.
_INCIDENT_ACTIONS = frozenset({"DOI_MUC_UU_TIEN", "DAT_TRANG_THAI", "GUI_DOI_TAC"})
# Khóa ngữ cảnh bắt buộc theo loại hành động (F18 T034, AC-F18-11): thiếu khóa thì luật không có gì để xét và dễ "mở"
# (ví dụ POL-006 coi thiếu audience là bản nháp nội bộ). Giá trị None vẫn tính là có khóa.
_CONTEXT_KEYS: dict[str, tuple[str, ...]] = {
    "DOI_MUC_UU_TIEN": ("from", "to"),
    "DAT_TRANG_THAI": ("to",),
    "GOI_LLM_DAM_MAY": ("text",),
    "XUAT_BAO_CAO": ("audience",),
    "GUI_DOI_TAC": ("handoff_id", "adapter_kind", "doc_status"),  # F36: thẻ gửi bàn 113 mô phỏng
}


class ProposedAction(Strict):
    """Mọi hành động sắp rời hệ thống đều đi qua cổng chính sách (tầng L3)."""

    action: Literal[
        "GUI_TIN_DAN",
        "GIAO_NHIEM_VU",
        "DOI_MUC_UU_TIEN",
        "XUAT_BAO_CAO",
        "GOI_LLM_DAM_MAY",
        "DAT_TRANG_THAI",
        "LAM_MOI_DU_LIEU_DEMO",
        "BAT_LAI_TU_DONG_HOA",
        "DOI_CHE_DO",
        "GOI_DICH_VU_BAN_DO",
        "GUI_DOI_TAC",
    ]
    actor_kind: ActorKind
    actor_id: str
    actor_role: Role | None = None
    incident_id: str | None = None
    payload: dict[str, Any] = Field(default_factory=dict)

    @model_validator(mode="after")
    def _semantic(self) -> ProposedAction:
        # F01 T044 (AC-F01-25)
        # Người không có vai vẫn qua được hợp đồng: luật chính sách mới là nơi từ chối họ, để lần chặn có bản ghi.
        if self.action in _INCIDENT_ACTIONS and not self.incident_id:
            raise ValueError(f"{self.action} phải có incident_id")
        if self.action == "GIAO_NHIEM_VU" and not (self.incident_id or self.payload.get("plan_id")):
            raise ValueError("GIAO_NHIEM_VU phải có incident_id, hoặc plan_id khi xét cả phương án")
        missing = [k for k in _CONTEXT_KEYS.get(self.action, ()) if k not in self.payload]
        if missing:
            raise ValueError(f"{self.action} thiếu khóa ngữ cảnh trong payload: {', '.join(missing)}")
        return self


class PolicyVerdict(Strict):
    rule_id: str = Field(pattern=r"^POL-\d{3}$")  # F01 T044: mã luật như ở docs/POLICY.md
    verdict: Verdict
    reason_vi: str = Field(min_length=1)
    # F18 T060 (data-model mục 2): mã cố định theo nhánh kết luận để giao diện dịch lý do (F43); mỗi mã thuộc một luật.
    # Mặc định None để kết luận ghi trước khi có trường vẫn đọc được; ``reason_vi`` vẫn là câu ghi vào nhật ký.
    reason_code: str | None = Field(default=None, pattern=r"^[A-Z][A-Z0-9_]{2,63}$")


# F02 D5: quyết định của người ở các điểm I1, I3, I6, AG3, AG4 phải mang approver_id bằng actor_id.
APPROVER_ACTIONS = frozenset({"PLAN:DA_DUYET", "PLAN:TU_CHOI", "PRIORITY_OVERRIDE", "EXPORT"})
_APPROVER_TRANSITION = re.compile(r"^STATE:[A-Z_]+->(ASSIGNED|REJECTED)$")
# F02 D4: bản ghi kế hoạch và đổi mức mang băm đầu vào, để chứng minh thứ được duyệt chính là thứ đã đề xuất.
INPUTS_HASH_ACTIONS = frozenset({"PLAN:DE_XUAT", "PLAN:DA_DUYET", "PLAN:TU_CHOI", "PRIORITY_OVERRIDE"})
_HEX64 = re.compile(r"^[0-9a-f]{64}$")
# Khóa tùy chọn bị bỏ khỏi dạng chuẩn hóa khi giá trị là null (contracts/ledger-canonical-form.md mục 2 bước 3), nên
# bản ghi không dùng chúng có cùng băm với bản ghi ghi trước khi có trường (D2).
OPTIONAL_HASH_KEYS = ("approver_id", "inputs_hash", "idempotency_key", "release_id", "locale_pack")
# Ngữ cảnh khi đọc lại bản ghi đã lưu: chỉ kiểm kiểu, không kiểm ngữ nghĩa. Bản ghi cũ (ghi trước khi có luật D4, D5)
# vẫn nạp được; chuỗi băm mới là thứ chứng minh bản ghi không bị sửa.
STORED_ENTRY = {"stored": True}


def requires_approver(action: str) -> bool:
    return action in APPROVER_ACTIONS or bool(_APPROVER_TRANSITION.match(action))


PendingStatus = Literal["CHO", "DA_DUYET", "TU_CHOI", "HET_HAN"]


class PendingPolicyAction(Strict):
    """Mục của hàng "Chờ người có thẩm quyền" (F18 data-model mục 6, T043): một hành động cổng trả ``HOI_NGUOI``.

    Vòng đời ``CHO → DA_DUYET`` (hành động chạy ngay, đúng một lần), ``CHO → TU_CHOI`` (hủy) hoặc ``CHO → HET_HAN`` (quá
    ``expires_at`` mà chưa ai quyết, F18 T056); không có chuyển ngược. ``action_id`` là khóa chống lặp, băm từ loại hành
    động, sự vụ, mẫu tin hoặc định dạng, và người yêu cầu.
    """

    action_id: str = Field(pattern=r"^pa-[0-9a-f]{16}(?:-\d+)?$")
    action: ProposedAction
    rules: list[PolicyVerdict] = Field(min_length=1)  # các kết luận HOI_NGUOI
    requested_at: datetime
    status: PendingStatus = "CHO"
    # F18 T056 (Vai A chốt 23/12/2026): tin gửi dân 30 phút, bản tin 2 giờ sau ``requested_at``; mục lưu trước đó không
    # có trường này thì hạn tính lại từ ``requested_at`` (``service.center.pending_ttl``)
    expires_at: datetime | None = None
    decided_by: str | None = None
    decided_at: datetime | None = None
    note: str = Field(default="", max_length=500)
    result: dict[str, Any] | None = None  # mô tả kết quả khi đã chạy (ví dụ mã và băm của bản tin đã xuất)

    @property
    def requested_by(self) -> str:
        return f"{self.action.actor_kind}:{self.action.actor_id}"


NeedsReviewReason = Literal[
    "sai_cau_truc",
    "sai_nghia",
    "het_thoi_gian",
    "loi_mo_hinh",
    "diem_luu_hong",
    # Tin thoại máy chưa nghe được (F20 AC-F20-10)
    "chua_bat_nhan_dang",
    "khong_nghe_ra",
    "tin_thoai_qua_lon",
    "khong_co_am_thanh",
]


class NeedsReviewItem(Strict):
    """Mục của hàng "Cần người xem" (F03 data-model mục 1). Chỉ mang mã; văn bản tin nằm ở kho tin."""

    item_id: str = Field(default_factory=lambda: new_id("nr"))
    msg_id: str
    incident_id: str | None
    reason: NeedsReviewReason
    attempts: int = Field(ge=0, le=2)  # số lần THỬ LẠI đã làm
    priority_at_flag: Priority | None = None
    status: Literal["mo", "da_chay_lai", "da_dong"] = "mo"
    created_at: datetime
    replaced_by: str | None = None  # item_id mới sau khi chạy lại
    rerun_by: str | None = None

    @model_validator(mode="after")
    def _consistent(self) -> NeedsReviewItem:
        if self.reason == "diem_luu_hong" and self.attempts:
            raise ValueError("điểm lưu hỏng không có lần thử lại")
        if self.status == "da_chay_lai" and not self.rerun_by:
            raise ValueError("mục đã chạy lại phải có người bấm")
        return self


# ------------------------------------------------------------------ báo cáo nhanh và CAP (F17 data-model mục 1–3)
_HEX64_PATTERN = r"^[0-9a-f]{64}$"
# Tên miền dành cho ví dụ hay kiểm thử (RFC 2606, RFC 6761): người gửi CAP thật không được mang những tên này.
_PLACEHOLDER_DOMAIN = re.compile(
    r"(?:^|[@.])(?:example(?:\.(?:com|net|org))?|test|invalid|localhost)$", re.IGNORECASE
)
CAP_TOKEN = re.compile(
    r"^[^\s,<&]+$"
)  # CAP 1.2: identifier, sender không có khoảng trắng, dấu phẩy, "<", "&"


def is_placeholder_sender(value: str) -> bool:
    """Người gửi mang tên miền dành cho ví dụ hay kiểm thử (dùng chung cho CAPAlert và cấu hình ``cap_sender``)."""
    return bool(_PLACEHOLDER_DOMAIN.search(value))


_CAP_REFERENCE = re.compile(r"^[^\s,<&]+,[^\s,<&]+,\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d[+-]\d\d:\d\d$")
# Số trong văn: chữ số Ả Rập đứng riêng (không dính chữ như "P1"), kể cả có dấu chấm ngăn nghìn (R7).
_NUMBER_IN_TEXT = re.compile(r"(?<![\w.,])\d{1,3}(?:\.\d{3})+(?![\w])|(?<![\w.,])\d+(?![\w])")


class SitRepNumbers(Strict):
    """Bảng số của báo cáo nhanh (data-model mục 1): đúng các khóa mà ``sitrep_numbers`` trả, đếm từ kho."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    at: AwareDatetime
    incidents_total: int = Field(ge=0)
    incidents_open: int = Field(ge=0)
    resolved: int = Field(ge=0)
    rejected: int = Field(ge=0)
    reports_total: int = Field(ge=0)
    by_priority: dict[str, int]
    by_state: dict[str, int]
    by_commune: dict[str, int]
    people_waiting_known: int = Field(ge=0)
    vulnerable: dict[str, int]
    p1_unassigned: int = Field(ge=0)
    p1_escalated: int = Field(ge=0)
    oldest_p1_wait_min: int = Field(ge=0)
    need_location: int = Field(ge=0)
    escalated: int = Field(ge=0)
    teams_total: int = Field(ge=0)
    teams_busy: int = Field(ge=0)

    @model_validator(mode="after")
    def _consistent(self) -> SitRepNumbers:
        if self.incidents_open > self.incidents_total or self.p1_escalated > self.p1_unassigned:
            raise ValueError("bảng số tự mâu thuẫn: phần lớn hơn tổng")
        if self.teams_busy > self.teams_total:
            raise ValueError("bảng số tự mâu thuẫn: số đội bận lớn hơn tổng số đội")
        return self

    def allowed_numbers(self) -> set[int]:
        """Mọi giá trị số của bảng và các thành phần thời điểm: tập số văn do mô hình viết được phép dùng (R7)."""
        values = {
            v
            for k, v in self.model_dump().items()
            if isinstance(v, int) and not isinstance(v, bool) and k != "at"
        }
        for table in (self.by_priority, self.by_state, self.by_commune, self.vulnerable):
            values |= set(table.values())
        at = self.at
        return values | {at.year, at.month, at.day, at.hour, at.minute}


# Nhãn đặt ngay sau phần thân do mô hình viết (F17 R7). Phần do mô hình viết là các dòng sau dòng trống đầu tiên (hết
# phần đầu do hệ thống ghi: tiêu đề, thời điểm, chế độ, nguồn) tới dòng nhãn cuối cùng.
MODEL_TEXT_LABEL = "Văn do mô hình viết lại từ bảng số"
# Dòng đầu của báo cáo nhanh (F17 FR-016) và thẻ nhiệm vụ (F15 FR-014) lập từ dữ liệu thử. Hệ thống ghi, mẫu và mô hình
# không đổi được.
DRILL_LINE_VI = "DIỄN TẬP: không phải tình hình thật"


def model_written_part(text: str) -> str | None:
    """Phần văn do mô hình viết trong một báo cáo, hoặc None nếu văn không có nhãn."""
    lines = text.splitlines()
    marks = [i for i, line in enumerate(lines) if line.startswith(MODEL_TEXT_LABEL)]
    if not marks:
        return None
    end = marks[-1]
    start = next((i + 1 for i, line in enumerate(lines[:end]) if not line.strip()), 0)
    return "\n".join(lines[start:end])


_ENUMERATOR = re.compile(r"^(\s*)(\d{1,3})[.)]\s+")


def model_text_numbers(text: str) -> list[int]:
    """Số trong văn do mô hình viết, bỏ số thứ tự đầu dòng khi chúng đi đúng dãy 1, 2, 3… (dòng "999. người" vẫn
    bị tính vì không đúng dãy)."""
    expected, kept = 1, []
    for line in text.splitlines():
        m = _ENUMERATOR.match(line)
        if m and int(m.group(2)) == expected:
            line = line[m.end() :]
            expected += 1
        kept.append(line)
    return numbers_in_text("\n".join(kept))


def numbers_in_text(text: str) -> list[int]:
    """Các số đứng riêng trong văn (bỏ dấu chấm ngăn nghìn); "P1" không tính là số 1."""
    return [int(m.replace(".", "")) for m in _NUMBER_IN_TEXT.findall(text)]


class LedgerAnchorRef(Strict):
    """Neo của F02 in trên báo cáo: số thứ tự và băm của bản ghi cuối lúc lập."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    seq: int = Field(ge=0)
    hash: str = Field(pattern=_HEX64_PATTERN)


class CAPAlert(Strict):
    """Bản CAP 1.2 dựng cùng báo cáo (data-model mục 3, research R5)."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    identifier: str = Field(min_length=1, pattern=r"^[^\s,<&]+$")
    sender: str = Field(min_length=1, pattern=r"^[^\s,<&]+$")
    sent: AwareDatetime
    status: Literal["Actual", "Exercise", "Test"]
    msg_type: Literal["Alert", "Update"]
    references: list[str] = Field(default_factory=list)
    area_count: int = Field(ge=0)
    xml: str = Field(min_length=1)

    @field_validator("sender")
    @classmethod
    def _no_placeholder(cls, v: str) -> str:
        if is_placeholder_sender(v):
            raise ValueError(f"sender '{v}' là tên miền mẫu hoặc kiểm thử, không dùng cho bản CAP")
        return v

    @model_validator(mode="after")
    def _lifecycle(self) -> CAPAlert:
        if self.msg_type == "Update" and not self.references:
            raise ValueError("CAP Update phải có references trỏ bản trước")
        if self.msg_type == "Alert" and self.references:
            raise ValueError("CAP Alert là bản đầu, không có references")
        bad = [r for r in self.references if not _CAP_REFERENCE.match(r)]
        if bad:
            raise ValueError(f"references phải dạng 'sender,identifier,sent': {bad}")
        return self

    @property
    def reference(self) -> str:
        """Chuỗi "sender,identifier,sent" để bản sau trỏ về bản này."""
        return f"{self.sender},{self.identifier},{self.sent.isoformat(timespec='seconds')}"


class ReportApproval(Strict):
    """Lần người chỉ huy duyệt đúng một bản báo cáo, xác định bằng dấu vết nội dung (data-model mục 3)."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    approval_id: str = Field(min_length=1)
    report_id: str = Field(min_length=1)
    fingerprint: str = Field(pattern=_HEX64_PATTERN)
    approver_id: str = Field(min_length=1)
    approved_at: AwareDatetime


_PROBE = "tinh_dau_vet"  # khóa context: SitRep.build đang tính dấu vết, chưa so

# Trường của SitRep đi vào dấu vết: mọi trường đứng trước ``fingerprint`` ở data-model mục 2.
_SITREP_FINGERPRINT_FIELDS = (
    "report_id",
    "created_at",
    "created_by",
    "numbers",
    "text_vi",
    "text_source",
    "template_id",
    "mode",
    "scenario_source",
    "ledger_anchor",
    "anchor_taken_at",
    "cap",
)


def report_fingerprint(fields: dict[str, Any]) -> str:
    """SHA-256 của JSON chuẩn hóa (khóa sắp xếp, không khoảng trắng thừa, UTF-8) các trường dấu vết của SitRep."""
    content = {k: fields[k] for k in _SITREP_FINGERPRINT_FIELDS}
    canonical = json.dumps(content, sort_keys=True, ensure_ascii=False, separators=(",", ":"), default=str)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


class SitRep(Strict):
    """Một bản báo cáo nhanh (data-model mục 2). Không sửa được sau khi tạo; số liệu mới thì tạo nháp mới."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    report_id: str = Field(min_length=1)
    created_at: AwareDatetime
    created_by: str = Field(min_length=1)
    numbers: SitRepNumbers
    text_vi: str = Field(min_length=1)
    text_source: Literal["mau", "mo_hinh"]
    template_id: str = Field(min_length=1)
    mode: Literal["ONLINE", "DEGRADED", "OFFLINE"]
    scenario_source: str | None = None
    # Mã các xã được đếm (F26 FR-012); None: cả trạm chỉ huy. Không vào dấu vết: tiêu đề và bản CAP đã ghi tên xã, và bản
    # lưu trước khi có trường này vẫn nạp được.
    communes: list[str] | None = None
    ledger_anchor: LedgerAnchorRef | None = None
    anchor_taken_at: AwareDatetime | None = None
    cap: CAPAlert
    fingerprint: str = Field(pattern=_HEX64_PATTERN)
    status: Literal["nhap", "da_duyet"] = "nhap"
    approval: ReportApproval | None = None

    @classmethod
    def build(cls, **fields: Any) -> SitRep:
        """Tạo bản nháp và tính dấu vết từ chính nội dung."""
        draft = {k: v for k, v in fields.items() if k not in {"fingerprint", "status", "approval"}}
        # Lượt đầu chỉ để chuẩn hóa trường lồng nhau trước khi băm; lượt sau kiểm đủ, gồm cả dấu vết.
        probe = cls.model_validate({**draft, "fingerprint": "0" * 64}, context={_PROBE: True})
        return cls(**draft, fingerprint=report_fingerprint(probe.model_dump(mode="json")))

    @model_validator(mode="after")
    def _checks(self, info: ValidationInfo) -> SitRep:
        if self.ledger_anchor is not None and self.anchor_taken_at is None:
            raise ValueError("có neo nhật ký thì phải có anchor_taken_at")
        if self.text_source == "mo_hinh":
            written = model_written_part(self.text_vi)
            if written is None:
                raise ValueError(f"văn do mô hình viết phải mang nhãn '{MODEL_TEXT_LABEL}'")
            extra = sorted(set(model_text_numbers(written)) - self.numbers.allowed_numbers())
            if extra:
                raise ValueError(f"văn do mô hình viết có số không có trong bảng số: {extra}")
        probing = bool(info.context and info.context.get(_PROBE))
        if not probing and self.fingerprint != report_fingerprint(self.model_dump(mode="json")):
            raise ValueError("dấu vết nội dung không khớp nội dung báo cáo")
        if self.status == "da_duyet":
            if self.approval is None:
                raise ValueError("bản đã duyệt phải có approval")
            if self.approval.fingerprint != self.fingerprint or self.approval.report_id != self.report_id:
                raise ValueError("approval không trỏ đúng bản và dấu vết này")
        elif self.approval is not None:
            raise ValueError("bản nháp không mang approval")
        return self

    def approve(self, approval: ReportApproval) -> SitRep:
        """Bản đã duyệt của chính bản này; dấu vết người duyệt thấy phải khớp."""
        if approval.fingerprint != self.fingerprint or approval.report_id != self.report_id:
            raise ValueError("dấu vết người duyệt thấy khác bản này")
        return SitRep.model_validate(
            {**self.model_dump(), "status": "da_duyet", "approval": approval.model_dump()}
        )


class DecisionLogEntry(Strict):
    """Một dòng nhật ký quyết định chuỗi băm (tầng L5, bất biến I7).

    Hợp đồng ở specs/002-decision-ledger/data-model.md mục 1. Trình kiểm tra ngữ nghĩa chạy khi ghi: vi phạm là lỗi
    lập trình của mã tất định gọi ``append()``, phải lộ ra trong kiểm thử, không phải lỗi dữ liệu của người dùng.
    """

    seq: int = Field(ge=0)
    at: datetime
    actor_kind: ActorKind
    actor_id: str
    action: str
    incident_id: str | None = None
    payload: dict[str, Any] = Field(default_factory=dict)
    ruleset_version: str
    model_version: str | None = None
    approver_id: str | None = None  # người chịu trách nhiệm quyết định (D5); không phải họ tên
    inputs_hash: str | None = None  # SHA-256 dạng chuẩn hóa của đầu vào quyết định (D4)
    # Khóa chống lặp của nút có thể chạy lại (D12, GĐ1): duy nhất trong chuỗi; ghi lại cùng khóa trả bản ghi cũ
    idempotency_key: str | None = None
    prev_hash: str = Field(pattern=r"^[0-9a-f]{64}$")  # F01 T044: SHA-256 dạng hex thường
    hash: str = Field(pattern=r"^(?:[0-9a-f]{64})?$")  # rỗng chỉ ở bản nháp trước khi băm (ledger._draft)

    @model_validator(mode="after")
    def _decision_evidence(self, info: ValidationInfo) -> DecisionLogEntry:
        if isinstance(info.context, dict) and info.context.get("stored"):
            return self
        human_decision = self.actor_kind == ActorKind.HUMAN and requires_approver(self.action)
        if human_decision and (not self.approver_id or self.approver_id != self.actor_id):
            raise ValueError(
                f"{self.action}: quyết định của người phải có approver_id bằng actor_id (F02 D5)"
            )
        if self.action in INPUTS_HASH_ACTIONS and not (self.inputs_hash and _HEX64.match(self.inputs_hash)):
            raise ValueError(f"{self.action}: thiếu inputs_hash 64 ký tự hex của đầu vào quyết định (F02 D4)")
        if self.actor_kind == ActorKind.MODEL and not self.model_version:
            raise ValueError("bản ghi của mô hình phải có model_version (FR-019)")
        return self


# ------------------------------------------------------------------ lớp chặn đường (F23 GĐ1, data-model.md mục 1–2)

LonLat = tuple[float, float]  # (kinh độ, vĩ độ) như GeoJSON


class ClosurePolygon(Strict):
    """Một đa giác tuyến đường bộ phải tránh: vùng ngập lưu sẵn, hoặc vùng do người trực vẽ.

    ``reason`` đã qua bộ che dữ liệu cá nhân trước khi lưu, nhưng bộ che chưa bắt số máy bàn và tên người (F06, F18),
    nên trường này không bao giờ ra API đọc hay nhật ký."""

    closure_id: str = Field(min_length=1)
    kind: Literal["vung_ngap", "nguoi_ve"]
    rings: list[list[LonLat]] = Field(min_length=1)  # vòng ngoài trước, lỗ sau
    source: str = Field(min_length=1)
    depth_class: str | None = None
    captured_at: datetime | None = None
    drawn_by: str | None = None
    reason: str | None = None

    @model_validator(mode="after")
    def _geometry(self) -> ClosurePolygon:
        from cuunan.domain.planar import project, ring_self_intersects

        for k, ring in enumerate(self.rings):
            name = "vòng ngoài" if k == 0 else f"lỗ thứ {k}"
            if len(ring) < 4:
                raise ValueError(f"{self.closure_id}: {name} phải có ít nhất 4 điểm (kể cả điểm khép)")
            if ring[0] != ring[-1]:
                raise ValueError(f"{self.closure_id}: {name} chưa khép kín (điểm cuối phải trùng điểm đầu)")
            for lon, lat in ring:
                if abs(lat) > 90 or lon < 100 <= lat:
                    raise ValueError(
                        f"{self.closure_id}: tọa độ ({lon}, {lat}) trông như bị đảo kinh độ và vĩ độ;"
                        " GeoJSON ghi kinh độ trước"
                    )
                if not in_vietnam(lat, lon):
                    raise ValueError(f"{self.closure_id}: đỉnh ({lon}, {lat}) ngoài lãnh thổ Việt Nam")
            lat0 = ring[0][1]
            if ring_self_intersects([project(lat, lon, lat0) for lon, lat in ring]):
                raise ValueError(f"{self.closure_id}: {name} tự cắt")
        if self.kind == "nguoi_ve":
            if not self.drawn_by:
                raise ValueError(f"{self.closure_id}: vùng chặn do người vẽ phải ghi mã người vẽ")
            if not self.reason:
                raise ValueError(f"{self.closure_id}: vùng chặn do người vẽ phải có lý do")
        return self


def closure_content_hash(polygons: Iterable[ClosurePolygon]) -> str:
    """SHA-256 của JSON chuẩn hóa: sắp theo ``closure_id``, tọa độ làm tròn 6 chữ số, kèm loại, nguồn, cấp độ sâu."""
    canon = [
        {
            "closure_id": p.closure_id,
            "kind": p.kind,
            "source": p.source,
            "depth_class": p.depth_class,
            "rings": [[[round(lon, 6), round(lat, 6)] for lon, lat in ring] for ring in p.rings],
        }
        for p in sorted(polygons, key=lambda p: p.closure_id)
    ]
    raw = json.dumps(canon, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


class ClosureLayer(Strict):
    """Lớp chặn đường đang áp dụng. Bất biến: thay đổi nào cũng sinh lớp mới (``ClosureLayer.build``)."""

    layer_id: str = Field(min_length=1)
    polygons: tuple[ClosurePolygon, ...] = ()
    content_hash: str = Field(pattern=r"^[0-9a-f]{64}$")
    flood_source_version: str = ""
    created_at: datetime

    @model_validator(mode="after")
    def _consistent(self) -> ClosureLayer:
        ids = [p.closure_id for p in self.polygons]
        if ids != sorted(ids):
            raise ValueError("lớp chặn phải sắp đa giác theo closure_id")
        if len(ids) != len(set(ids)):
            raise ValueError("lớp chặn có closure_id lặp lại")
        if self.content_hash != closure_content_hash(self.polygons):
            raise ValueError("content_hash không khớp nội dung lớp chặn (không nhận mã tính từ bên ngoài)")
        return self

    @classmethod
    def build(
        cls,
        layer_id: str,
        polygons: Iterable[ClosurePolygon],
        *,
        flood_source_version: str = "",
        created_at: datetime,
    ) -> ClosureLayer:
        ordered = tuple(sorted(polygons, key=lambda p: p.closure_id))
        return cls(
            layer_id=layer_id,
            polygons=ordered,
            content_hash=closure_content_hash(ordered),
            flood_source_version=flood_source_version,
            created_at=created_at,
        )


# ------------------------------------------------------------------ F22: lớp nguy cơ theo xã
CommuneRiskKind = Literal["minh_hoa", "da_tinh"]
RiskPKind = Literal["tap_du_bao", "xap_xi"]


class CommuneRiskEntry(Strict):
    """Một xã trong lớp nguy cơ (F22 data-model mục 1). Lớp minh họa mang ``level``; lớp đã tính mang p, e."""

    commune_code: str = Field(pattern=r"^\d{5}$")
    commune_name: str = Field(min_length=1)
    old_names: list[str] = Field(default_factory=list)
    lat: float
    lon: float
    level: Score01 | None = None
    p: Score01 | None = None
    p_kind: RiskPKind | None = None
    e: Score01 | None = None
    no_data: bool = False

    @model_validator(mode="after")
    def _semantic(self) -> CommuneRiskEntry:
        if not in_vietnam(self.lat, self.lon):
            raise ValueError(f"xã {self.commune_code}: tâm xã ngoài lãnh thổ Việt Nam")
        return self


class CommuneRiskSnapshot(Strict):
    """Một lớp nguy cơ đã nạp (F22 data-model mục 2). ``content_hash`` do bộ nạp tính, không đọc từ tệp."""

    version: str = Field(min_length=1)
    kind: CommuneRiskKind
    source: str = Field(min_length=1)
    license: str = Field(min_length=1)
    attribution: str = Field(min_length=1)
    data_time: AwareDatetime
    valid_from: AwareDatetime
    valid_to: AwareDatetime
    province: str = Field(min_length=1)
    content_hash: str = ""
    entries: list[CommuneRiskEntry] = Field(min_length=1)

    @model_validator(mode="after")
    def _semantic(self) -> CommuneRiskSnapshot:
        if self.valid_from >= self.valid_to:
            raise ValueError("valid_from phải trước valid_to")
        seen: set[str] = set()
        for e in self.entries:
            if e.commune_code in seen:
                raise ValueError(f"mã xã {e.commune_code} trùng trong lớp")
            seen.add(e.commune_code)
            computed = (e.p, e.p_kind, e.e)
            if self.kind == "minh_hoa":
                if e.level is None or any(v is not None for v in computed) or e.no_data:
                    raise ValueError(f"xã {e.commune_code}: lớp minh họa chỉ mang mức minh họa (level)")
            elif e.level is not None:
                raise ValueError(f"xã {e.commune_code}: lớp đã tính không mang mức minh họa")
            elif e.no_data and any(v is not None for v in computed):
                raise ValueError(f"xã {e.commune_code}: 'chưa có dữ liệu' thì không có p, e")
            elif not e.no_data and any(v is None for v in computed):
                raise ValueError(f"xã {e.commune_code}: lớp đã tính cần đủ p, p_kind, e, hoặc no_data")
        return self


class CommuneRiskScore(Strict):
    """Điểm nguy cơ của một xã lúc đọc (F22 data-model mục 3): ``score = min(1, p × e × (1 + n))``."""

    commune_code: str
    p: Score01
    p_kind: RiskPKind
    e: Score01
    n: int = Field(ge=0)
    raw: float = Field(ge=0.0)
    score: Score01
    capped: bool
    snapshot_version: str
    data_time: AwareDatetime
    in_validity: bool
    computed_at: AwareDatetime

    @model_validator(mode="after")
    def _semantic(self) -> CommuneRiskScore:
        raw = self.p * self.e * (1 + self.n)
        if abs(self.raw - raw) > 1e-9 or abs(self.score - min(1.0, raw)) > 1e-9 or self.capped != (raw > 1.0):
            raise ValueError("điểm xã không khớp công thức min(1, p × e × (1 + n))")
        return self
