"""Trung tâm điều phối: nơi DUY NHẤT nối các bước, giữ khóa, và đi qua máy trạng thái.

Mọi thay đổi trạng thái sự vụ đều qua ``transition`` (bất biến 5 + I7); mọi tác dụng phụ ra
ngoài đều qua ``PolicyEngine`` (bất biến 3). Thứ tự các bước do đồ thị LangGraph trong
``cuunan.graph`` quyết (supervisor tất định); các hàm ``step_*`` dưới đây là thân của các nút.
"""

from __future__ import annotations

import hashlib
import importlib
import itertools
import json
import logging
import secrets
import threading
import time
from collections import deque
from collections.abc import Callable, Collection, Iterable, Iterator, Mapping, Sequence
from contextlib import contextmanager
from dataclasses import dataclass, replace
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import TYPE_CHECKING, Any, Literal, NoReturn

from langchain_core.runnables import RunnableConfig
from pydantic import BaseModel, Field, ValidationError

from cuunan.auth.permissions import (
    DENIAL_ACTION,
    PERMISSIONS,
    RoleDeniedError,
    ScopeDeniedError,
    denial_message,
    is_allowed,
)
from cuunan.auth.scope import (
    OUT_OF_SCOPE_CELL_VI,
    OUT_OF_SCOPE_HOUSEHOLD_VI,
    OUT_OF_SCOPE_REPORT_VI,
    OUT_OF_SCOPE_VI,
    ScopeReason,
    UserScope,
)
from cuunan.cards.builder import TaskCard, revoke_card, revoked_notice, update_card
from cuunan.cards.builder import build_card as build_task_card
from cuunan.cards.channel import CardJob, DeliveryResult, SimulatedTeamChannel, TeamChannel, deliver
from cuunan.comms.data_requests import (
    ACK_TEMPLATE as DATA_REQUEST_ACK,
)
from cuunan.comms.data_requests import (
    CHANNELS as DATA_REQUEST_CHANNELS,
)
from cuunan.comms.data_requests import (
    FALLBACK_ACK_TEMPLATE as DATA_REQUEST_FALLBACK_ACK,
)
from cuunan.comms.data_requests import (
    REPLY_WORKING_DAYS,
    DataRequestReceipt,
    add_working_days,
    close_problem,
    done_due,
    is_data_request,
    mentioned_tickets,
    sounds_like_rescue,
)
from cuunan.comms.notifier import STATUS_TEMPLATES, CitizenNotifier, Recipient
from cuunan.comms.outbound import ChannelAdapter, MemoryOutbox, OutboundItem, OutboundWorker
from cuunan.comms.replies import CitizenReply, ReplyPrompt, ReplyRouter, RouteResult, last_seen_view
from cuunan.comms.templates import CATALOGUE as TEMPLATE_CATALOGUE
from cuunan.comms.templates import REPLY_ACK, TemplateError, render, sms_text
from cuunan.comms.wait_guidance import advise_high_ground
from cuunan.config import LlmProvider, OperatingMode, Settings, get_settings
from cuunan.dispatch.explain import (
    EXPLAIN_TIMEOUT_S,
    PlanFacts,
    after_changes,
    explain_plan,
    plan_facts,
    template_explanation,
)
from cuunan.dispatch.flood import FloodRouting, drop_moved, mark_crossing, mark_crossings, prefetch_routes
from cuunan.dispatch.handover import HandoverRecord, HandoverTable, build_card, load_table
from cuunan.dispatch.matrix import RoadTable, load_road_table
from cuunan.dispatch.proposal import Proposal, ProposalInputs, mark_busy, solve, solver_view, still_fits
from cuunan.dispatch.routes import build_routes, feature_collection
from cuunan.dispatch.skills import load_skill_table
from cuunan.dispatch.solver import ROUTED_MODES, UNASSIGNED_REASON_VI, matrix_request, order_with_source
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
    TeamActionStatus,
    TeamMode,
    TeamStatus,
    UnassignedReason,
    Verdict,
)
from cuunan.domain.households import HouseholdState, HouseholdStatus
from cuunan.domain.models import (
    OUT_OF_AREA_VI,
    Assignment,
    CAPAlert,
    CitizenMessage,
    ClosureLayer,
    ClosurePolygon,
    CommuneRiskScore,
    DataSubjectRequest,
    DecisionLogEntry,
    DispatchPlan,
    DuplicateCandidate,
    EvidenceItem,
    ExtractedRequest,
    Incident,
    Location,
    PendingPolicyAction,
    PlanExplanation,
    ProposedAction,
    RawMessage,
    ReportApproval,
    ReportedLocation,
    SitRep,
    SourceFlag,
    Team,
    TriageDecision,
    new_id,
)
from cuunan.domain.state_machine import (
    SYSTEM,
    Actor,
    TransitionError,
    keep_p1_floor,
    p1_overdue,
    should_go_stale,
    transition,
)
from cuunan.extraction import (
    AnthropicClient,
    ExtractionOutcome,
    ExtractionService,
    JsonCache,
    LlmClient,
    LlmError,
    OllamaClient,
    OpenAICompatibleClient,
    Origin,
)
from cuunan.extraction.asr import open_recogniser
from cuunan.extraction.image_models import FlagConclusion
from cuunan.extraction.rules import analyse, life_danger
from cuunan.extraction.vision import VisionCache, VisionClient, make_vision_client
from cuunan.fusion import (
    Deduplicator,
    callback_evidence,
    credibility,
    evidence_for_report,
    merge_into,
    new_incident,
)
from cuunan.fusion.adjudicate import (
    ADJUDICATE_TIMEOUT_S,
    FAULT_VI,
    Adjudication,
    PairVerdict,
    SameHousehold,
    adjudicate_pair,
)
from cuunan.fusion.dedup import FlagCandidate, MatchDecision, MatchKind, rebuild_from_requests
from cuunan.fusion.evidence import (
    VerificationStatus,
    count_sources,
    flood_image_note,
    latest_informative_callback,
    on_site_evidence,
    refresh_zone_evidence,
    sync_rain_evidence,
    verification_status,
)
from cuunan.fusion.place_reply import place_in_known_commune
from cuunan.fusion.rain import RainCache
from cuunan.fusion.reasons import Reason, ReasonCode, ledger_codes
from cuunan.fusion.semantic import OllamaEmbedder, SemanticMatcher
from cuunan.fusion.sources import burst_report_ids, first_wording, tally_sources, text_fingerprint
from cuunan.geo import AdminResolver, FloodLayer, pluscode
from cuunan.geo.closures import ClosureRejectedError, layer_from_flood_geojson
from cuunan.geo.closures import add_closure as add_closure_to_layer
from cuunan.geo.closures import snapshot as closures_snapshot
from cuunan.geo.grid import cell_center, parse_cell_id
from cuunan.geo.locate import GPS_UNCERTAINTY_M
from cuunan.geo.matrix import CLOSURES_REASON, GoongMatrix, PrefetchedMatrix, closures_block_online
from cuunan.geo.online.goong import HAMLET_M, STREET_M
from cuunan.geo.risk_layer import RiskLayerResult, layer_geojson, load_boundaries, load_risk_layer
from cuunan.geo.road_router import LocalRoadRouter
from cuunan.geo.routing import Router
from cuunan.geo.search_area import HouseMap
from cuunan.geo.service import ACTOR_ID as GEO_ACTOR_ID
from cuunan.geo.service import build_geo_service
from cuunan.intake.models import TICKET_ALPHABET, UNREADABLE_TEXT, IntakeReceipt
from cuunan.intake.queue import IntakeFailure, IntakeItem, IntakeQueue
from cuunan.ledger import CANONICAL_VERSION, DecisionLedger, inputs_hash
from cuunan.ledger.redact import redact_free_text
from cuunan.ledger.store import LEDGER_IO_ERRORS, is_disk_full
from cuunan.modes import ConnectivityMonitor, ModeService, ModeState, http_probe
from cuunan.nlp.normalize import (
    NORMALISER_VERSION,
    jaccard,
    looks_like_phone,
    redact_phones,
    strip_invisible,
    to_nfc_clean,
    tokens,
    whole_data,
    whole_text,
)
from cuunan.obs import Tracing, set_attrs
from cuunan.obs.usage import collecting, root_cost_attrs
from cuunan.policy import POLICY_VERSION, PolicyDecision, PolicyEngine, PolicyViolationError
from cuunan.policy.context import StoreContext
from cuunan.reports import (
    Anchor,
    AnchorStatus,
    build_cap,
    cap_incidents,
    cap_status_for,
    check_anchor,
    ledger_anchor,
    sitrep_numbers,
    sitrep_text,
)
from cuunan.reports import scope as report_scope
from cuunan.reports import service as report_service
from cuunan.reports.rewrite import TextWriter, make_text_writer, model_label, rewrite_sitrep
from cuunan.reports.service import ReportConflictError, ReportFormat
from cuunan.reports.template import default_template, load_template
from cuunan.service.automation import AutomationControl, is_stop_decision
from cuunan.service.blind import BlindService
from cuunan.service.citizen_danger import CitizenDanger
from cuunan.service.console_detail import enrich_detail
from cuunan.service.durable import SessionKeeper
from cuunan.service.fields import CLOSED, FieldEditService
from cuunan.service.images import IMAGE_ONLY_TEXT, ImageService, ImagesExpiredError, ImageUpload
from cuunan.service.needs_review import NeedsReviewService
from cuunan.service.plan_undo import remember, undo_half_applied
from cuunan.service.plan_version import PLAN_CHANGED_VI, ProposedPlan, moved_since, plan_version
from cuunan.service.recall import RecallService
from cuunan.service.regroup import carry_over, give_back, restore_edits
from cuunan.service.retention import RetentionService
from cuunan.service.team_contact import TeamContactService
from cuunan.service.team_presses import TeamPressService
from cuunan.service.views import incident_view, plan_view
from cuunan.service.voice import VoiceReceipt, VoiceService, voice_refs
from cuunan.store import CHECKPOINT_FILE, new_boot_id, open_store, open_vault
from cuunan.store.audio import AUDIO_REF, AudioVault
from cuunan.store.checkpoints import clear_checkpoints, close_checkpointer, open_checkpointer
from cuunan.store.media import VN_TZ
from cuunan.triage import sort_key, triage
from cuunan.triage.commune_risk import count_open, score_for
from cuunan.triage.conformal import usable_conformal_thresholds
from cuunan.triage.rationale import TriageRationale, gate_rationale, generate_rationale, template_rationale

if TYPE_CHECKING:
    import httpx
    from opentelemetry.trace import Span

log = logging.getLogger(__name__)

CLOSURE_LAYER_ID = "lop-chan"  # F23: lớp chặn đường của địa bàn (vùng ngập lưu sẵn cộng vùng do người vẽ)
S = IncidentState
LocationSource = Literal["ghim", "goi_y_dia_chi"]
# Độ tin cậy khi người trực chọn một gợi ý địa chỉ (không phải ghim tay): theo độ phân giải của gợi ý
_PICK_CONFIDENCE = {
    LocationResolution.TOA_DO: 0.85,
    LocationResolution.SO_NHA: 0.8,
    LocationResolution.THON_TO: 0.6,
    LocationResolution.XA: 0.4,
}
# Bán kính bất định khi chọn gợi ý (không có tọa độ thiết bị): như cách Goong xếp loại kết quả; cấp xã lấy theo cỡ xã
_PICK_UNCERTAINTY_M = {
    LocationResolution.TOA_DO: GPS_UNCERTAINTY_M,
    LocationResolution.SO_NHA: float(STREET_M),
    LocationResolution.THON_TO: float(HAMLET_M),
}
_REPLY_CHANNELS = frozenset({Channel.ZALO, Channel.SMS, Channel.TELEGRAM})
# F16 T032, T046: sau các tin này, câu trả lời ngắn của người nhận được hiểu là trả lời cho đúng sự vụ của tin
_PROMPT_TEMPLATES = frozenset({"CON_NGUY_HIEM", "HOI_PIN"})
# Tiền tố mã của luật nguy hiểm tính mạng (sàn P1); có luật này kích hoạt thì gửi hướng dẫn trong lúc chờ (F16 US6)
_LIFE_RULE = "R_TINH_MANG"
# F05 T022: tin của tiến trình nền lỗi thì thử lại sau 1 giây rồi 2 giây; hết lượt thì vào hàng "Cần xử lý tay".
_MAX_INTAKE_ATTEMPTS = 3

PUBLIC_STATUS_VI: dict[IncidentState, str] = {
    S.RECEIVED: "Đã nhận",
    S.NORMALISED: "Đã nhận",
    S.NEED_INFO: "Cần thêm thông tin vị trí",
    S.CLUSTERED: "Đang xác minh",
    S.UNCONFIRMED: "Đang xác minh",
    S.CONFIRMED: "Đã xác minh",
    S.TRIAGED: "Đang chờ điều đội",
    S.REVIEW: "Cán bộ đang xem xét",
    S.PROPOSED: "Đang chờ điều đội",
    S.ASSIGNED: "Đã phân công đội",
    S.EN_ROUTE: "Đội đang tới",
    S.BLOCKED: "Đang phân công lại",
    S.ESCALATED: "Đã đề nghị cấp trên hỗ trợ",
    S.STALE: "Cần xác nhận còn nguy hiểm không",
    S.REJECTED: "Đã đóng",
    S.RESOLVED: "Đã an toàn",
}


# ------------------------------------------------------------------ lệnh từ con người


UNKNOWN_MODEL_VERSION = "khong-ro"  # bản ghi từ chối quyền của một lời gọi mang danh mô hình


class ReviewDecision(BaseModel):
    action: Literal["giu_muc", "doi_muc", "bac_bo"]
    priority: Priority | None = None
    reason: str = Field(min_length=3, max_length=500)


class PlanDecision(BaseModel):
    approve: list[str] = Field(default_factory=list)  # incident_id được duyệt; còn lại quay về hàng chờ
    note: str = ""
    # F14 T020 (AC-F14-03): incident_id → team_id, người chỉ huy đổi đội của lệnh trước khi duyệt. Chỉ cho lệnh được
    # duyệt; đội phải có thật, sẵn sàng, không bị giữ ở phương án khác còn chờ duyệt (contracts/dispatch-api.md).
    swaps: dict[str, str] = Field(default_factory=dict)
    # Giá trị ``version`` của phương án mà người chỉ huy đang xem; khác bản đang có thì không duyệt (409). Trống: không kiểm.
    seen_version: str | None = Field(default=None, max_length=64)


# F11 T035: thứ tự mức khi vòng định kỳ chấm lại; chỉ nhận mức đứng sau mức hiện có.
_RESCORE_RANK: dict[Priority, int] = {
    Priority.P3: 0,
    Priority.P2: 1,
    Priority.CHO_NGUOI_DUYET: 2,
    Priority.P1: 3,
}


@dataclass(frozen=True, slots=True)
class IngestResult:
    msg_id: str
    incident_id: str
    ticket_code: str | None
    state: str
    priority: str | None
    merged: bool
    image_ids: tuple[str, ...] = ()


# Phương án có điểm lưu không đọc được (F03 FR-011): không bước nào được chạy tiếp từ một trạng thái phải đoán.
PLAN_BROKEN_VI = (
    "Không đọc lại được điểm lưu của phương án này sau khi khởi động lại, nên không duyệt được. "
    "Không duyệt lệnh nào để trả sự vụ về hàng chờ, rồi đề xuất phương án mới."
)


class PlanDecidedError(ValueError):
    """Phương án đã có quyết định (F03 AC-F03-11): người quyết sau nhận 409, không có tác dụng phụ thứ hai."""

    code = "PLAN:DA_CO_QUYET_DINH"

    def __init__(self, at: datetime | None) -> None:
        when = f" lúc {at.astimezone(VN_TZ):%H:%M}" if at is not None else ""
        super().__init__(f"Phương án này đã có quyết định{when}: kế hoạch không còn chờ duyệt.")


class NotFoundError(KeyError):
    pass


# F18 T056 (Vai A chốt 23/12/2026): mục của hàng "Chờ người có thẩm quyền" hết hạn khi chưa ai quyết. Tin gửi dân lỗi
# thời nhanh nhất ("đội đang tới"), nên hạn ngắn nhất. Loại hành động khác vào hàng mà chưa có hạn riêng nhận hạn ngắn nhất.
PENDING_TTL: dict[str, timedelta] = {"GUI_TIN_DAN": timedelta(minutes=30), "XUAT_BAO_CAO": timedelta(hours=2)}


def pending_ttl(action: str) -> timedelta:
    """Thời hạn chờ của một loại hành động trong hàng "Chờ người có thẩm quyền" (F18 T056)."""
    return PENDING_TTL.get(action, min(PENDING_TTL.values()))


class DataRequestStateError(RuntimeError):
    """Thao tác trên phản ánh sai thứ tự (F28 T073): đóng khi chưa phản hồi, sửa khi đã đóng. API: 409."""


class TeamActionError(ValueError):
    """Lỗi nghiệp vụ của nút hiện trường."""

    def __init__(self, code: str, message: str, status_code: int = 409) -> None:
        super().__init__(message)
        self.code = code
        self.status_code = status_code


INTAKE_SUPERSEDED_VI = (
    "Dữ liệu demo vừa được làm mới trong lúc hệ thống đang xử lý tin này, nên tin không được đưa vào dữ liệu mới."
    " Hãy gửi lại tin."
)


DEMO_RESET_FAILED_VI = (
    "Không làm mới được dữ liệu demo: không cất được tệp nhật ký (có thể đang bị chương trình khác mở)."
    " Dữ liệu và nhật ký vẫn như trước. Đóng chương trình đang mở tệp nhật ký rồi thử lại."
)


DEMO_RESET_DISK_FULL_VI = (
    "Không làm mới được dữ liệu demo: ổ đĩa chứa dữ liệu của bàn trực đã hết chỗ."
    " Dữ liệu và nhật ký vẫn như trước. Xóa bớt tệp trên ổ đĩa đó rồi thử lại."
)


class DemoResetFailedError(RuntimeError):
    """Không cất được nhật ký nên không làm mới dữ liệu demo; không có gì thay đổi (API: 409)."""


class IntakeProcessingFailedError(RuntimeError):
    """Tin đã hết lượt thử và nằm ở hàng "Cần xử lý tay" trên bàn trực (F05 T022)."""


class IntakeSupersededError(ValueError):
    """Dữ liệu demo được làm mới khi tin còn đang trích xuất hoặc chờ lượt ghi: tin thuộc thế hệ cũ bị bỏ (API: 409)."""


def make_llm_client(s: Settings) -> LlmClient | None:
    try:
        if s.llm_provider == LlmProvider.OLLAMA:
            ollama = OllamaClient(s.ollama_url, s.ollama_model, s.llm_timeout_s)
            if ollama.cloud:
                log.warning(
                    "Ollama %s tại %s chạy ngoài máy này: coi như LLM đám mây (OFFLINE không gọi)",
                    s.ollama_model,
                    s.ollama_url,
                )
            return ollama
        if s.llm_provider in (LlmProvider.ANTHROPIC, LlmProvider.OPENAI) and not s.cloud_llm_synthetic_only:
            # F07 AC-F07-15: tên người dân chưa được che trước lời gọi ra nước ngoài (chờ F06 T019, T020)
            log.warning(
                "không tạo nhà cung cấp mô hình nước ngoài %s: chưa khai báo chỉ dùng dữ liệu tổng hợp "
                "(đặt CUUNAN_CLOUD_LLM_SYNTHETIC_ONLY=true cho phát lại, đánh giá); dùng bộ quy tắc",
                s.llm_provider.value,
            )
            return None
        if s.llm_provider == LlmProvider.ANTHROPIC:
            return AnthropicClient(s.anthropic_model_small, s.anthropic_model_large, s.llm_timeout_s)
        if s.llm_provider == LlmProvider.OPENAI:
            return OpenAICompatibleClient(
                s.openai_base_url,
                s.openai_api_key.get_secret_value(),
                s.openai_model_small,
                s.openai_model_large,
                s.llm_timeout_s,
                s.openai_response_format,
            )
    except LlmError:
        log.exception("không tạo được máy khách LLM; dùng bộ quy tắc")
    return None


def make_semantic_matcher(s: Settings) -> SemanticMatcher | None:
    """Bộ so khớp theo nghĩa (F09 T043). Tắt thì bộ gộp chỉ so từ ngữ và khóa hộ, như trước."""
    if s.dedup_embed_provider == "none":
        return None
    return SemanticMatcher(OllamaEmbedder(s.ollama_url, s.dedup_embed_model, s.dedup_embed_timeout_s))


def make_pair_writer(s: Settings, use: str = "phân xử cặp trùng") -> TextWriter | None:
    """Mô hình phân xử cặp vùng biên (F09 T044) hoặc viết lời diễn giải phương án (F14 T032), theo nhà cung cấp của F07
    và cùng điều kiện gửi ra nước ngoài."""
    if s.llm_provider in (LlmProvider.ANTHROPIC, LlmProvider.OPENAI) and not s.cloud_llm_synthetic_only:
        log.warning("không %s bằng %s: chưa khai báo chỉ dùng dữ liệu tổng hợp", use, s.llm_provider.value)
        return None
    return make_text_writer(s)


@dataclass(frozen=True, slots=True)
class _Judged:
    """Kết luận của mô hình về tin mới và một tin (``report_id``) của sự vụ ``incident_id``."""

    incident_id: str
    report_id: str
    result: Adjudication


def make_degraded_local_client(s: Settings) -> LlmClient | None:
    """F19 T024: mô hình Ollama ``degraded_local_model`` ở ``ollama_url`` cho tin dài ở DEGRADED. Chỉ tạo khi máy khách
    chính là đám mây (Ollama chính đã cục bộ thì không cần thêm). Có cục bộ thật hay không, dịch vụ trích xuất xét lúc
    dùng."""
    if not s.degraded_local_model or s.llm_provider == LlmProvider.NONE:
        return None
    if s.llm_provider == LlmProvider.OLLAMA and s.degraded_local_model == s.ollama_model:
        return None
    try:
        return OllamaClient(s.ollama_url, s.degraded_local_model, s.llm_timeout_s)
    except LlmError:
        log.exception("không tạo được mô hình cục bộ cho DEGRADED; tin dài dùng bộ quy tắc")
        return None


# Sự vụ ở các trạng thái này vẫn là việc của đội mang assigned_team_id; còn việc thì đội chưa rảnh.
_TEAM_BUSY_STATES = frozenset({S.ASSIGNED, S.EN_ROUTE, S.BLOCKED})
# I4: từ đây P1 không còn chờ đội (``p1_overdue``), bàn trực gỡ nhãn quá hạn. Về lại hàng chờ là một lần chờ mới.
_QUEUE_LEFT = frozenset({S.ASSIGNED, S.RESOLVED, S.REJECTED})
# Tin lập từ câu "vẫn còn nguy hiểm" của một phiếu đã đóng (F16): nguồn của tin mang mã phiếu cũ, chữ của tin mở đầu bằng
# lời dẫn này để bàn trực thấy vì sao có tin và tra được sự vụ cũ.
CLOSED_TICKET_REF = "phieu-da-dong:"
STILL_IN_DANGER_LEAD_VI = "[Trả lời theo mã phiếu {ticket}, sự vụ đã đóng: vẫn còn nguy hiểm]"
_MESSAGE_MAX_CHARS = 10_000  # giới hạn chữ của ``RawMessage``


def followed_ticket(source_ref: str | None) -> str | None:
    """Mã phiếu đã đóng mà một tin nối tiếp; ``None``: tin thường."""
    if source_ref is None or not source_ref.startswith(CLOSED_TICKET_REF):
        return None
    return source_ref.removeprefix(CLOSED_TICKET_REF)


def citizen_words(msg: RawMessage) -> str:
    """Chữ của người dân, bỏ lời dẫn của hệ thống: lời dẫn có dấu làm bộ đọc coi cả một tin không dấu là tin có dấu."""
    ticket = followed_ticket(msg.source_ref)
    if ticket is None:
        return msg.text
    return msg.text.removeprefix(STILL_IN_DANGER_LEAD_VI.format(ticket=ticket)).strip() or msg.text


_REVOKED_CARD_SHOWN = timedelta(hours=24)  # [Mục tiêu] F15 contracts/task-card-api.md mục 2
_CONTACT_VALID = timedelta(minutes=5)  # [Mục tiêu] F15 data-model mục 5: giao diện bỏ số khỏi màn sau hạn này
_TEAM_ACTION_WRONG_STEP = "TEAM:SAI_BUOC"
_TEAM_ACTION_ENDED = "Nhiệm vụ này đã kết thúc hoặc đã chuyển đội khác."
# Tin đến sau chờ mọi tin nhận trước nó ghi xong. Một tin mất lâu nhất hai lần gọi LLM (mô hình nhỏ rồi mô hình lớn),
# mỗi lần tới ba lượt thử, mỗi lượt tới ``llm_timeout_s``. Quá mức đó (LLM treo bất thường) thì tin sau đi trước,
# có ghi cảnh báo, thay vì chờ mãi.
_ORDER_WAIT_LLM_CALLS = 6
PIN_UNCERTAINTY_M = 30.0  # người trực ghim trên bản đồ (hợp đồng C2)


def _pinned_place(inc: Incident) -> Location | None:
    """Vị trí do người trực đặt cho sự vụ (ghim hay chọn gợi ý): vị trí không phải của tin nào trong sự vụ."""
    known = inc.location.lat is not None and all(inc.location != r.location for r in inc.requests)
    return inc.location if known else None


def _needs_place(loc: Location) -> str | None:
    """Lý do sự vụ phải chờ ở NEED_INFO vì vị trí, hoặc None nếu vị trí đủ để đi tiếp."""
    if loc.resolution == LocationResolution.KHONG_RO:
        return "thiếu vị trí"
    if loc.in_area is False:
        return OUT_OF_AREA_VI
    return None


def plan_inputs_hash(plan: DispatchPlan) -> str:
    """F02 D4: băm kế hoạch bỏ hai trường đổi lúc duyệt, nên bản đề xuất và bản duyệt có cùng băm. Lời diễn giải (F14
    T032) cũng bỏ: nó không phải đầu vào của quyết định và có thể được thay sau khi phương án đã ghi. Cờ
    ``closures_changed`` (F23) luôn băm như chưa đổi: nó có thể bật lúc chờ duyệt và được ghi riêng vào bản ghi duyệt."""
    data = plan.model_dump(mode="json", exclude={"status", "approver_id", "explanation"})
    return inputs_hash(data | {"closures_changed": False})


def _explanation_hash(explanation: PlanExplanation | None) -> str | None:
    """SHA-256 của lời diễn giải đang hiện cho người chỉ huy. Nhật ký giữ băm để đối chiếu, không giữ văn."""
    return hashlib.sha256(explanation.text_vi.encode()).hexdigest() if explanation is not None else None


def _template_version(template_id: str) -> dict[str, int]:
    """Phiên bản của mẫu trong bộ mẫu, cho cổng POL-002 và bản ghi ``OUTBOX`` (F16 US7)."""
    tpl = TEMPLATE_CATALOGUE.get(template_id)
    return {"template_version": tpl.version} if tpl is not None else {}


def _data_request_view(request: DataSubjectRequest, now: datetime, has_phone: bool) -> dict[str, Any]:
    """Một dòng của hàng phản ánh: không có khóa liên lạc, chỉ cờ có số hay không (contracts/kenh-phan-anh.md mục 3)."""
    view = request.model_dump(mode="json", exclude={"contact_ref"})
    view["has_contact"] = has_phone
    view["reply_overdue"] = request.state == DataRequestState.MOI and now > request.reply_due_at
    view["done_overdue"] = (
        request.state != DataRequestState.DA_DONG
        and request.done_due_at is not None
        and now > request.done_due_at
    )
    return view


def _image_ids(msg: RawMessage) -> tuple[str, ...]:
    return tuple(a for a in msg.attachments if not a.startswith(AUDIO_REF))


def _latest_contact(inc: Incident) -> str | None:
    """Khóa liên lạc mới nhất của sự vụ (``pii://contact/…``), không phải số thô."""
    return next((r.contact_ref for r in reversed(inc.requests) if r.contact_ref), None)


def _actor_ref(actor: Actor | None) -> str | None:
    return None if actor is None else f"{actor.kind}:{actor.actor_id}:{actor.role}"


# Bất biến 4 / I3 (AC-F01-14, AC-F18-06): hệ thống không bao giờ tự hạ P1. Tin mới làm mức tính lại thấp hơn thì
# đề nghị hạ mức của hệ thống đi qua cổng chính sách và bị POL-001 chặn (một dòng POLICY:CHAN); sự vụ giữ P1 và giữ
# nguyên trạng thái, nên sự vụ ở TRIAGED vẫn nằm trong hàng chờ điều động. Chỉ người có vai trò, có lý do, qua POL-001
# mới hạ được P1.

# Bảng chuyển, dòng 19: hệ thống không tự đề nghị cấp trên hỗ trợ thay người chỉ huy, chỉ cảnh báo.
# P1 ở lại hàng chờ nên lần đề xuất sau (khi có đội rảnh) vẫn xét nó.
# GĐ0 chưa có lệnh API đưa sự vụ vào ESCALATED, nên lời nhắc nói rõ việc đề nghị cấp trên làm ngoài hệ thống.
CARD_NOT_REACHED_VI = "đội báo không tiếp cận được"
# Chỉ huy bấm hộ đội không gọi được: đội chưa biết lệnh đã rút, nên lý do phải khác lý do đội tự báo. Màn của đội dựa vào
# đó để báo "Dừng lại" khi đội có sóng trở lại.
CARD_NOT_REACHED_BY_DESK_VI = "chỉ huy báo đội không tới được"
CARD_CLOSED_BY_DESK_VI = "chỉ huy đã đóng sự vụ"
NOT_REACHED_REASONS = frozenset({CARD_NOT_REACHED_VI, CARD_NOT_REACHED_BY_DESK_VI})
P1_NO_TEAM_VI = (
    "P1 chưa có đội phù hợp trong phương án này. Sự vụ vẫn ở hàng chờ và được xét lại ở lần đề xuất"
    " sau. Chỉ huy cân nhắc đề nghị cấp trên hỗ trợ qua kênh chỉ huy (điện thoại, văn bản), ngoài hệ thống:"
    " bản này chưa ghi bước đó."
)


# I4: mọi sự kiện ``alert`` có ``kind``, ``incident_id`` và ``message_vi`` để bản web hiện được cả loại nó chưa biết.
P1_OVERDUE_VI = "P1 quá {minutes} phút chưa có đội: cần điều động ngay hoặc đề nghị cấp trên hỗ trợ."

# P1 đang chờ người xem lại (REVIEW, ví dụ gọi lại báo thông tin sai; lần giữ P1 không đưa sự vụ vào đây) không rơi
# khỏi điều động: đội solver chọn cho nó không được đề xuất cho sự vụ khác trong phương án này.
P1_WAITING_REVIEW_VI = (
    "P1 đang chờ người trực xem lại nên chưa được đề xuất. {team} được giữ cho sự vụ này, không giao cho sự vụ"
    " khác trong phương án. Xem lại sự vụ (giữ hoặc đổi mức) rồi đề xuất lại."
)


class SimulationRefusedError(ValueError):
    """Công tắc diễn tập bị từ chối vì hệ thống đang chạy với dữ liệu thật."""


class CommandCenter:
    def __init__(
        self,
        settings: Settings | None = None,
        *,
        client: LlmClient | None = None,
        local_client: LlmClient | None = None,
        use_configured_client: bool = True,
        clock: Callable[[], datetime] | None = None,
        text_writer: TextWriter | None = None,
        rationale_writer: TextWriter | None = None,
        pair_writer: TextWriter | None = None,
        explain_writer: TextWriter | None = None,
        vision_client: VisionClient | None = None,
        image_mode: Literal["sync", "thread"] = "sync",
        geo_transport: httpx.BaseTransport | None = None,
        tracing: Tracing | None = None,
    ) -> None:
        self.settings = s = settings or get_settings()
        if s.mode == OperatingMode.OFFLINE:
            self._disable_remote_tracing()
        ref = s.data_dir / "reference"
        self._base_clock = clock or (lambda: datetime.now(UTC))
        self._clock = self._base_clock
        self.ledger = (
            DecisionLedger(
                s.state_dir / "ledger.sqlite3", legacy=s.state_dir / "ledger.jsonl", sync=s.ledger_sync
            )
            if s.persist_ledger
            else DecisionLedger()
        )
        # self.now theo cả set_clock (phát lại). StoreContext đọc kho hiện tại qua hàm, vì kho được tạo sau dòng này:
        # khóa ngữ cảnh lấy từ kho, không tin bên gọi (F18 T036).
        self.policy = PolicyEngine(self.ledger, clock=self.now, context=StoreContext(lambda: self.store))
        # F17 T024: mẫu báo cáo nhanh nạp một lần lúc khởi động; tệp hỏng hay trỏ khóa không có thì báo lỗi ngay
        self.sitrep_template = load_template(s.sitrep_template) if s.sitrep_template else default_template()
        # F17 T026: bộ viết lại văn báo cáo nhanh; chỉ tạo khi được bật (tắt thì không mở kết nối nào)
        self.text_writer = text_writer
        if text_writer is None and use_configured_client and s.sitrep_rewrite_enabled:
            self.text_writer = make_text_writer(s)
        # F11 US3 (T022): bộ viết lý do xếp mức, chỉ chạy khi ONLINE và ngoài khóa kho
        self._conformal = usable_conformal_thresholds(
            s.reference_file("conformal_thresholds.json"), theta1=s.triage_theta1, theta2=s.triage_theta2
        )
        self._rationale_writer = rationale_writer
        self._rationale_cache: dict[str, TriageRationale] = {}
        # F09 US8 (T044): mô hình phân xử cặp vùng biên, chỉ tạo khi được bật
        self._pair_writer = pair_writer
        if pair_writer is None and use_configured_client and s.dedup_adjudication != "tat":
            self._pair_writer = make_pair_writer(s)
        self._pair_cache: dict[str, PairVerdict] = {}
        # F14 T032: mô hình viết lời diễn giải phương án; không cấu hình mô hình thì chỉ có câu theo mẫu
        self._explain_writer = explain_writer
        if explain_writer is None and use_configured_client:
            quick = s.model_copy(update={"llm_timeout_s": min(s.llm_timeout_s, EXPLAIN_TIMEOUT_S)})
            self._explain_writer = make_pair_writer(quick, "viết lời diễn giải phương án")
        self._explain_cache: dict[str, str] = {}
        self.resolver = AdminResolver.for_area(s)
        if s.flood_layer_file is not None and not s.flood_layer_file.is_file():
            # thiếu lớp ngập thì hệ thống vẫn chạy, nhưng mất bằng chứng vùng ngập: phải nói ra, không im lặng
            log.warning("không thấy tệp lớp ngập đã cấu hình: %s", s.flood_layer_file)
        self.flood = FloodLayer.load(
            s.flood_layer_file or s.reference_file("flood_zones.geojson"),
            max_gap=timedelta(hours=s.flood_image_max_gap_h),
        )
        self.rain = (
            RainCache.load(s.rainfall_file, threshold_mm=s.rain_threshold_mm) if s.rainfall_file else None
        )
        self.risk_layer = self._load_risk_layer(ref)  # F22: lớp nguy cơ theo xã, nạp một lần
        self._risk_boundaries = load_boundaries(s.reference_file("communes.geojson"))
        self.houses = HouseMap.load(s.reference_file("nha-theo-o.csv"))  # F08 US8: nên tìm ở đâu trước
        self.cache = JsonCache(s.llm_cache_path, seed=s.llm_cache_seed_path)
        llm = client if client is not None else (make_llm_client(s) if use_configured_client else None)
        self.llm_provider = llm.provider if llm is not None else "none"
        # F07 T009: mô hình đang ghim của bộ khách (mô hình nhỏ chạy trước), hiện ở /health; None khi chỉ dùng quy tắc
        self.llm_model: str | None = llm.model_for(large=False) if llm is not None else None
        # Chế độ vận hành lúc chạy (F19): một nguồn duy nhất, mọi nơi đọc ``self.mode``. Không lưu bền: khởi động lại
        # luôn về chế độ cấu hình (AC-F19-10).
        self.mode_state = ModeState(s.mode, self._base_clock())
        # Vị trí trực tuyến (Goong, #16): tắt mặc định; OFFLINE thì không tạo máy khách (bất biến 7). Đọc chế độ lúc chạy
        # của F19, nên hạ chế độ là Goong ngừng ngay.
        self.geo = build_geo_service(
            s, self.policy, self.resolver, transport=geo_transport, mode=lambda: self.mode
        )
        # Ma trận Goong cho đội đường bộ chỉ khi CUUNAN_ROUTING_PROVIDER=goong; còn lại như trước (bảng hoặc ước lượng)
        self.routing: GoongMatrix | None = GoongMatrix(self.geo) if s.routing_provider == "goong" else None
        # F19 T024: mô hình cục bộ cho tin dài ở DEGRADED khi máy khách chính là đám mây
        local = (
            local_client
            if local_client is not None
            else (make_degraded_local_client(s) if use_configured_client else None)
        )
        self.extraction = ExtractionService(
            s, self.resolver, llm, self.cache, self.policy, mode=lambda: self.mode, local_client=local
        )
        # F21: mô tả ảnh chỉ bằng mô hình cục bộ; bộ đệm mô tả dùng chung các phiên như bộ đệm LLM
        self.vision_client = (
            vision_client
            if vision_client is not None
            else (make_vision_client(s) if use_configured_client else None)
        )
        self.vision_cache = VisionCache(s.vision_cache)
        # F20: nhận dạng giọng nói trên máy này, cùng bộ đệm của nó, dùng chung các phiên; chưa bật thì tin thoại chờ người
        self.asr = open_recogniser(
            s.asr_engine,
            model_dir=s.asr_model_dir,
            compute_type=s.asr_compute_type,
            cache_path=s.asr_cache_path
            or (s.state_dir / "asr_cache.json" if s.store_backend == "sqlite" else None),
            max_seconds=s.asr_max_seconds,
            max_bytes=s.asr_max_bytes,
            timeout_s=s.asr_timeout_s,
        )
        self._image_mode: Literal["sync", "thread"] = image_mode
        self._closing = threading.Event()  # ứng dụng đang tắt: việc nền dừng ở điểm kế tiếp
        # F03 T016, T017: kho và điểm lưu theo cấu hình; bản bền được nạp lại ở ``_start_session`` và ``recover``
        self.store = open_store(s)
        self.checkpointer = open_checkpointer(
            s.checkpoint_backend, s.state_dir / CHECKPOINT_FILE, sync=s.ledger_sync
        )
        self.modes = ModeService(
            self.mode_state,
            self.policy,
            self.ledger,
            self.store,
            self.now,
            note=self.mode_note,
            on_offline=self._disable_remote_tracing,
        )
        # F19 US4: bộ theo dõi kết nối, chỉ khi có địa chỉ dò. Vòng dò định kỳ do API chạy (``api/main.py``).
        self.monitor: ConnectivityMonitor | None = None
        self.simulated_outage = False  # F19 T022: công tắc diễn tập, chỉ trong bộ nhớ; khởi động lại là tắt
        if s.mode_probe_url:
            self.connect_monitor(http_probe(s.mode_probe_url, s.mode_probe_timeout_s))
        self.durable = SessionKeeper(self)
        self.durable.admit()
        self._load_closures()  # F23 T043: vùng ngập lưu sẵn cộng vùng chặn do người vẽ đã ghi ở tệp trạng thái
        self.automation = AutomationControl(self)  # nút dừng tự động hóa (F13 US6)
        # Lượt ghi của tin tiếp nhận: số thứ tự lấy lúc nhận tin, chờ trên chính khóa kho (xem ``ingest``).
        self._intake_turn = threading.Condition(self.store.lock)
        self._intake_tickets = itertools.count(1)
        # F05: khóa HMAC của mã liên lạc (CUUNAN_CONTACT_KEY, hoặc .state/contact.key ở OFFLINE và DEGRADED); cùng khóa
        # thì cùng số ra cùng mã qua các lần khởi động. F25: truy vết tắt mặc định, đặt trước khi đồ thị chạy lần nào.
        self._contact_key = s.load_contact_key()
        self.tracing = tracing if tracing is not None else Tracing(s)
        with self.store.lock:  # kho bền: cả lần dựng lại là một giao dịch
            self._start_session()
            self.durable.recover()
            self.modes.record_startup(self.mode_note())

    @staticmethod
    def _disable_remote_tracing() -> None:
        from cuunan.graph import disable_remote_tracing

        disable_remote_tracing()  # không vết chạy nào rời máy, kể cả khi môi trường bật LangSmith

    @property
    def mode(self) -> OperatingMode:
        """Chế độ đang có hiệu lực. ``settings.mode`` chỉ là chế độ lúc khởi động."""
        return self.mode_state.mode

    def connect_monitor(
        self,
        probe: Callable[[], bool],
        *,
        clock: Callable[[], float] = time.monotonic,
        failures: int | None = None,
        stable_s: float | None = None,
    ) -> ConnectivityMonitor:
        """Gắn bộ theo dõi kết nối với một hàm dò (luật A5: kiểm thử truyền hàm dò giả). Khi công tắc diễn tập bật
        (``set_simulated_outage``) thì nhịp dò coi như mất mạng và không gọi hàm dò thật."""
        s = self.settings
        self.monitor = ConnectivityMonitor(
            self.modes,
            self.mode_state,
            lambda: not self.simulated_outage and probe(),
            simulated=lambda: self.simulated_outage,
            clock=clock,
            failures=s.mode_probe_failures if failures is None else failures,
            stable_s=s.mode_upgrade_stable_min * 60 if stable_s is None else stable_s,
            on_suggestion=self._mode_suggestion,
        )
        return self.monitor

    def set_simulated_outage(self, on: bool, actor: Actor) -> None:
        """Mô phỏng mất mạng cho diễn tập (F19 T022): bộ theo dõi tự hạ OFFLINE sau đủ số nhịp lỗi, như khi rút cáp.

        Không đổi chế độ trực tiếp và không bao giờ tự nâng. Đòi quyền nâng chế độ, vì người bật giữ được hệ thống ở
        OFFLINE. Chỉ ở chế độ diễn tập (``rehearsal_mode``), để công tắc không hạ hệ thống đang trực.
        """
        with self.store.lock:
            self.check_role("mode.raise", actor, None, "mô phỏng mất mạng")
            if not self.rehearsal_mode:
                raise SimulationRefusedError("Đang vận hành với dữ liệu thật: không mô phỏng mất mạng")
            if on == self.simulated_outage:
                return
            self.ledger.append(  # ghi trước: ghi hỏng thì công tắc không đổi
                actor_kind=actor.kind,
                actor_id=actor.actor_id,
                action="MODE:MO_PHONG",
                incident_id=None,
                payload={"on": on},
                at=self.now(),
            )
            if on and self.monitor is None:  # laptop demo không đặt địa chỉ dò: không lời nào đi ra ngoài
                self.connect_monitor(lambda: True)
            self.simulated_outage = on
        if self.monitor is not None:  # ngoài khóa kho: nhịp dò giữ khóa của bộ theo dõi rồi mới lấy khóa kho
            self.monitor.reset_failures()

    def _mode_suggestion(self, value: bool) -> None:
        with self.store.lock:
            self.store.emit(
                "mode.suggestion", self.now(), {"upgrade_suggested": value, "mode": self.mode.value}
            )

    def mode_note(self, mode: OperatingMode | None = None) -> str:
        """Ghi chú khi chế độ yêu cầu mô hình đám mây mà không có (trường hợp biên của spec F19).

        ``mode`` là chế độ của bản chụp người gọi đã đọc, để nhãn và ghi chú cùng một lần đọc; bỏ trống thì đọc chế độ lúc chạy."""
        current = self.mode if mode is None else mode
        notes = []
        if self.simulated_outage:  # F19 T022: mọi chỗ hiện ghi chú đều thấy đây là mạng giả
            notes.append("đang mô phỏng mất mạng (diễn tập)")
        if current != OperatingMode.OFFLINE and not self.extraction.has_cloud_client:
            notes.append("không có mô hình đám mây")
        return "; ".join(notes)

    def _start_session(self) -> None:
        """Trạng thái của một phiên vận hành: lập khi khởi động, lập lại khi làm mới dữ liệu demo.

        Gồm kho PII, bộ gộp trùng, việc đang chờ người và trạng thái các đồ thị (checkpoint của ``interrupt()``).
        Đội nạp lại từ dữ liệu tham chiếu. Bộ đệm LLM được giữ (bộ đệm làm nóng cho kịch bản, dùng chung các phiên).
        """
        from cuunan.checkin.service import CheckInService
        from cuunan.graph import build_dispatch_graph, build_intake_graph, build_review_graph
        from cuunan.interop.service import InteropService
        from cuunan.sandbox.service import SandboxService
        from cuunan.service.households import HouseholdService
        from cuunan.service.silence import SilenceLayer

        s = self.settings
        if (old_vault := getattr(self, "vault", None)) is not None:
            old_vault.close()
        self.vault = open_vault(  # phiên mới không giữ dữ liệu cá nhân cũ
            s, wipe=not self.store.restored, contact_key=self._contact_key
        )
        self.vault.clock = self.now
        # Kho bền thì tin thoại cũng phải còn sau khi khởi động lại: có khi nó là toàn bộ lời kêu cứu
        self.audio = AudioVault(
            s.state_dir / "audio" if s.store_backend == "sqlite" else None, wipe=not self.store.restored
        )
        if not self.store.restored and s.asr_cache_path is None:
            self.asr.forget()  # lời người gọi của phiên cũ; bộ đệm làm nóng cho kịch bản nằm ở ``asr_cache_path`` riêng
        from cuunan.store.media import MediaStore

        old_images = getattr(self, "images", None)
        if old_images is not None:
            old_images.stop()
        self.images = ImageService(
            self,
            MediaStore(s.media_dir, self.vault, max_bytes=s.image_max_bytes, described=s.described_images),
            self.vision_client,
            self.vision_cache,
            mode=self._image_mode,
        )
        self.dedup = Deduplicator(
            s.dedup_radius_m,
            s.dedup_window_min,
            s.dedup_text_threshold,
            flag_threshold=s.dedup_flag_threshold,
            flag_window_min=s.dedup_flag_window_min,
            admin_names=self.resolver.admin_names,
            semantic=make_semantic_matcher(s),
        )
        self._judged: dict[str, _Judged] = {}  # kết luận phân xử, chờ ``step_fuse`` dùng dưới khóa
        # F17 R5: đợt CAP của phiên (bản đầu Alert, bản sau Update trỏ bản trước) và nguồn dữ liệu đang nạp
        self._last_caps: dict[str, CAPAlert] = {}  # bản phát hành gần nhất theo phạm vi xã (reports/scope.py)
        self._cap_ids: set[str] = set()
        self._released_caps: set[str] = set()
        self._cap_status_reasons: dict[
            str, str
        ] = {}  # identifier → lý do giữ Exercise khi cấu hình là Actual
        self._report_areas: dict[str, list[str]] = {}  # report_id → sự vụ có vùng trong bản CAP của nó
        self.data_scenario: str | None = (
            None  # kịch bản đã nạp dữ liệu vào kho (dữ liệu tổng hợp tới khi làm mới)
        )
        self.replay_running = False
        # F15 US5: kênh nhắn tin của đội và các tin chờ gửi theo mã thẻ (chỉ bản mới nhất của mỗi thẻ)
        self.team_channel: TeamChannel | None = (
            SimulatedTeamChannel()
            if self.settings.team_channel == "simulated" and self.settings.data_synthetic
            else None
        )
        self._cards_have_a_sender = False  # kênh thật gửi ở luồng riêng (``use_team_channel``)
        self._card_jobs: dict[str, CardJob] = {}
        self._requests: dict[str, ExtractedRequest] = {}
        self._extracted: dict[str, ExtractionOutcome] = {}  # trích xuất xong, chờ ``step_fuse`` ghi dưới khóa
        # F05 GĐ1: biên nhận cấp trước trích xuất, hàng chờ của tiến trình nền (``accept``, ``run_once``)
        self.intake_queue = IntakeQueue()
        # F16 T032, T033: câu trả lời ngắn qua bot đi qua bộ định tuyến trước hàng đợi tiếp nhận. Bản ghi câu trả lời
        # nằm trong kho (bản SQLite giữ qua lần khởi động); lời hỏi và lựa chọn đang chờ chỉ sống trong phiên.
        self._bot_reply_results: dict[tuple[Channel, str, str, str], RouteResult] = {}
        # F28 T073: biên nhận phản ánh theo (kênh, khóa gửi lặp), chỉ sống trong phiên
        self._data_request_receipts: dict[tuple[Channel, str, str], DataRequestReceipt] = {}
        self.reply_router = ReplyRouter(
            state_for=self._state_for_reply,
            apply_reply=self._apply_bot_reply,
            send_choice=self._send_reply_choice,
        )
        self.reply_router.citizen_replies = self.store.citizen_replies
        self.reply_router.last_seen = self.store.last_seen  # F16 T047: "lần cuối thấy" giữ qua lần khởi động
        # F16 T029, T031: tin trạng thái theo từng lần chuyển, cho từng người báo theo biên nhận của chính họ
        self.notifier = CitizenNotifier(
            recipients_for=self._feedback_recipients,
            authorize=self._authorize_feedback,
            enqueue=self._enqueue_feedback,
            clock=self.now,
        )
        self._feedback_decisions: dict[
            int, PolicyDecision
        ] = {}  # id(tin) → quyết định của cổng, chờ xếp hộp thư
        self._ticket_codes_from_ledger: dict[str, str] | None = None  # xem ``_logged_ticket_codes``
        self._flood: dict[str, deque[datetime]] = {}  # contact_ref → giờ nhận trong cửa sổ trượt (F05 T022)
        # F07 T044: mã tin → giá trị chỉ do mô hình, không có căn cứ trong tin (``vulnerable:tre_so_sinh``)
        self._model_only: dict[str, tuple[str, ...]] = {}
        self._provenance: dict[str, dict[str, Origin]] = {}  # mã tin → nguồn từng trường (chi tiết sự vụ)
        # Mã tin → câu lý do gộp cho người trực. Nhật ký chỉ có loại lý do vì không xóa được (F02 T049)
        self._merge_reasons: dict[str, tuple[str, ...]] = {}
        # Giá trị người trực đã tự đặt, giữ theo mã tin để đi cùng tin khi sự vụ được gộp hay tách
        self._human_set: dict[str, set[str]] = {}
        # Mã tin hay mã phản ánh → khóa của mọi số ghi trong chữ, để số đó có cùng hạn lưu (service/retention.py)
        self._text_contacts: dict[str, tuple[str, ...]] = {}
        self._intake_pending: set[int] = set()  # số thứ tự của các tin đã nhận, chưa ghi xong
        # Tin xếp sau (F05 T022) và lượt thử lại chưa ghi xong: không chặn thứ tự ghi của tin thường, nhưng tick() vẫn
        # coi là chưa xong.
        self._intake_deferred: set[int] = set()
        self._review_open: set[str] = set()
        # F16 x F01: người giữ mã phiếu báo "đã an toàn" (sự vụ → thời điểm báo). Không tự đóng sự vụ; danh sách gọi
        # lại hiện cờ này để người trực gọi xác nhận rồi đóng (quyết định của Vai A ngày 16/12/2026).
        self._citizen_safe_at: dict[str, datetime] = {}
        # Báo "đã an toàn" khi tin còn chờ lập sự vụ (mã tin → thời điểm báo): gắn vào sự vụ lúc lập xong (``step_fuse``)
        self._early_safe: dict[str, datetime] = {}
        self.citizen_danger = CitizenDanger(self)  # F16: người dân báo vẫn còn nguy hiểm, chờ người liên lạc
        self.fields = FieldEditService(self)  # F13 sửa trường trên sự vụ
        self.needs_review = NeedsReviewService(self)  # F03 hàng "Cần người xem"
        self.voice = VoiceService(self)  # F20: nghe lại và xóa tin thoại
        self.retention = RetentionService(self)  # F28: xóa dữ liệu theo hạn lưu
        self.recall = RecallService(self)  # F01 T058: chỉ huy thu hồi lệnh giao đội
        self.team_contact = TeamContactService(self)  # F29 AC-F29-03: báo đội im lặng
        self.team_presses = TeamPressService(self)  # F29 AC-F29-02, 07: báo muộn, gửi lại sau khởi động lại
        self.blind = BlindService(self)  # F13 đánh giá độc lập: mỗi phiên một bộ ghi riêng
        self._plan_threads: dict[str, str] = {}
        # F14 T021: đội giữ cho P1 đang chờ người xem lại, theo phương án còn chờ duyệt (incident_id → team_id). Cùng
        # vòng đời với ``_plan_threads``: phương án được quyết thì nhả.
        self._held_teams: dict[str, dict[str, str]] = {}
        self._proposed: dict[str, ProposedPlan] = {}  # dữ kiện lúc lập, cùng vòng đời với ``_plan_threads``
        self._propose_requester: dict[str, Actor | None] = {}
        # F26 T022, T010: phạm vi xã hoặc đội của người đăng nhập; API đặt khi chạy ở chế độ đăng nhập. ``None`` (demo,
        # phát lại, kiểm thử gọi thẳng) thì không lọc gì.
        self.scope_of: Callable[[Actor], UserScope | None] | None = None
        # F23: tuyến tránh ngập hỏi trước, ngoài khóa kho, cho từng lượt đề xuất (theo thread của đồ thị điều động)
        self._propose_flood: dict[str, FloodRouting | None] = {}
        self._propose_matrix: dict[str, PrefetchedMatrix] = {}  # #16: ma trận Goong đã lấy ngoài khóa kho
        # F14 SC-002: phương án đã giải ngoài khóa kho, kèm bài toán đã chụp để so lại lúc lưu
        self._propose_solved: dict[str, tuple[ProposalInputs, Proposal]] = {}
        self._explain_facts: dict[str, PlanFacts] = {}  # F14 T032: dữ kiện chụp trong khóa, chờ hỏi mô hình
        self.router: Router | None = self._configured_router()
        self._router_last: FloodRouting | None = None
        self._pending_docs: dict[
            str, tuple[str, str]
        ] = {}  # F18 T043: tài liệu đã phát hành theo mục đã duyệt
        # F03 FR-011: phương án có điểm lưu không đọc được; chỉ được từ chối (trả sự vụ về hàng chờ), không được duyệt
        self._broken_plans: set[str] = set()
        self.load_teams()
        self.households = HouseholdService(self)  # F12 US5: sổ hộ và hàng rà soát, không đường nào sang sự vụ
        self.silence = SilenceLayer(self)  # F38 US6: tầng vùng im lặng, chỉ đọc
        self.sandbox = SandboxService(self)  # F40: sa bàn nước dâng, không phải đầu vào của quyết định nào
        # F32: đợt điểm danh; bộ nối kênh đã đăng ký là cấu hình nên được giữ qua lần làm mới dữ liệu demo
        old_checkin = getattr(self, "checkin", None)
        self.checkin = CheckInService(self, old_checkin.connectors if old_checkin is not None else None)
        self.interop = InteropService(self)  # F36: thẻ gửi bàn 113 mô phỏng
        self.durable.attach()
        self.intake_graph = build_intake_graph(self, self.checkpointer)
        self.review_graph = build_review_graph(self, self.checkpointer)
        self.dispatch_graph = build_dispatch_graph(self, self.checkpointer)

    # ------------------------------------------------------------------ tiện ích
    def now(self) -> datetime:
        return self._clock()

    def set_clock(self, clock: Callable[[], datetime]) -> None:
        self._clock = clock

    def mark_replay(self, scenario_id: str | None, *, running: bool) -> None:
        """Trình phát lại báo nó đang nạp kịch bản nào (F04, F17 R5). Dữ liệu kịch bản là tổng hợp tới lần làm mới."""
        if scenario_id is not None:
            self.data_scenario = scenario_id
        self.replay_running = running

    @property
    def data_synthetic(self) -> bool:
        """Dữ liệu trong kho là tổng hợp: cấu hình khai báo như vậy, hoặc có kịch bản phát lại đã nạp."""
        return self.settings.data_synthetic or self.data_scenario is not None

    @property
    def rehearsal_mode(self) -> bool:
        """Chế độ diễn tập (F04 AC-F04-23): dữ liệu trong kho là tổng hợp VÀ CAP không ở trạng thái ``Actual``.

        Một trong hai tự khai là vận hành thật thì không phải diễn tập, như POL-011 (không rõ thì coi là thật)."""
        return self.data_synthetic and self.settings.cap_status != "Actual"

    @property
    def reports_are_drills(self) -> bool:
        """Báo cáo lập lúc này là của dữ liệu thử (F17 FR-016): cùng hai điều đã giữ CAP ở ``Exercise``
        (``cap_status_for``), nên văn báo cáo và bản CAP đi kèm luôn nói như nhau."""
        return self.data_synthetic or self.replay_running

    def _cap_identifier(self, now: datetime) -> str:
        """Mã bản CAP: tiền tố cấu hình và giờ lập; trùng mã đã dùng trong phiên thì thêm số thứ tự."""
        base = f"{self.settings.cap_identifier_prefix}-{now.strftime('%Y%m%dT%H%M%S')}"
        identifier, k = base, 1
        while identifier in self._cap_ids:
            k += 1
            identifier = f"{base}-{k}"
        return identifier

    def load_teams(self) -> None:
        path = self.settings.reference_file("teams.json")
        if not path.exists():
            return
        raw = json.loads(path.read_text(encoding="utf-8"))
        items = raw["teams"] if isinstance(raw, dict) else raw
        aliases = {
            "id": "team_id",
            "base_lat": "lat",
            "base_lon": "lon",
        }  # dạng file của data/tools/build_s1.py
        for t in items:
            t = {aliases.get(k, k): v for k, v in t.items()}
            team = Team.model_validate({k: t[k] for k in Team.model_fields if k in t})
            self.store.teams.setdefault(
                team.team_id, team
            )  # kho bền: đội đã có giữ tình trạng của phiên trước

    def incident(self, incident_id: str) -> Incident:
        try:
            return self.store.incidents[incident_id]
        except KeyError:
            raise NotFoundError(incident_id) from None

    def _emit(self, inc: Incident, actor: Actor | None = None, revoke_reason: str | None = None) -> None:
        # SSE phát chung cho mọi người xem nên không có danh tính: ca còn che thì che (F13 AC-F13-18).
        self.store.emit("incident.upserted", self.now(), self._view(inc))
        card_id = self.store.active_card_ids.get(inc.incident_id)
        if card_id is None:
            return
        card = self.store.cards[card_id]
        now = self.now()
        if inc.assigned_team_id != card.team_id or inc.state not in _TEAM_BUSY_STATES:
            reason = revoke_reason or (
                "đã xong" if inc.state == S.RESOLVED else "chuyển đội hoặc phân công lại"
            )
            revoked = revoke_card(card, reason, now)
            if (
                card.channel_version is not None
            ):  # tin thu hồi chưa tới đội: khởi động lại vẫn gửi (``_derive``)
                revoked = revoked.model_copy(update={"channel_delivered": None})
            self.store.cards[card_id] = revoked
            del self.store.active_card_ids[inc.incident_id]
            self._card_jobs.pop(card_id, None)
            if (
                card.channel_version is not None
            ):  # đội đang giữ một bản của thẻ này trong ứng dụng: phải báo thu hồi
                self._card_jobs[card_id] = CardJob(card_id, card.version, now)
            self.ledger.append(
                actor_kind=actor.kind if actor else ActorKind.SYSTEM,
                actor_id=actor.actor_id if actor else "the-nhiem-vu",
                action="CARD:THU_HOI",
                incident_id=inc.incident_id,
                payload={"card_id": card_id, "reason": reason},
                at=now,
            )
            self.store.emit(
                "card.revoked", now, {"card_id": card_id, "team_id": card.team_id, "reason": reason}
            )
            return
        updated = update_card(card, inc, now, has_contact=self._has_phone(inc))
        if updated is not card:
            self.store.cards[card_id] = updated
            if updated.version > card.version:
                self.ledger.append(
                    actor_kind=ActorKind.SYSTEM,
                    actor_id="the-nhiem-vu",
                    action="CARD:CAP_NHAT",
                    incident_id=inc.incident_id,
                    payload={
                        "card_id": card_id,
                        "version": updated.version,
                        "changed_fields": updated.changed_fields,
                    },
                    at=now,
                )
            self._emit_card(updated, now)

    def _has_phone(self, inc: Incident) -> bool:
        return any(self.vault.has_phone(r.contact_ref) for r in inc.requests)

    def _emit_card(self, card: TaskCard, now: datetime) -> None:
        # Luồng SSE GĐ0 chưa giới hạn theo đội. Chỉ thông báo mã và phiên bản.
        self.store.emit(
            "card.upserted",
            now,
            {
                "card_id": card.card_id,
                "team_id": card.team_id,
                "version": card.version,
                "channel_delivered": card.channel_delivered,  # F15 AC-F15-17: cờ "đội chưa nhận qua kênh nhắn tin"
                "channel_simulated": card.channel_simulated,
            },
        )

    def use_team_channel(self, channel: TeamChannel) -> None:
        """F15 T025: gắn kênh thật. Luồng của kênh gọi ``deliver_cards``, nên người duyệt điều động không chờ mạng."""
        self.team_channel = channel
        self._cards_have_a_sender = True

    def deliver_cards(self) -> int:
        """F15 T024: gửi các tin đến hạn qua kênh của đội, trả số tin kênh đã nhận. Kênh được gọi ngoài khóa kho.

        Lượt đầu chạy ngay sau khi duyệt, các lượt sau theo tác vụ định kỳ: tối đa 3 lượt, cách nhau 30 giây. Việc cần
        gửi suy từ thẻ (``channel_delivered`` rỗng), nên khởi động lại giữa chừng không mất tin.
        """
        channel = self.team_channel
        if channel is None:
            return 0
        with self.store.lock:
            now = self.now()
            cards = self.store.cards
            self._card_jobs = {k: j for k, j in self._card_jobs.items() if k in cards}
            for card_id in self.store.active_card_ids.values():
                job = self._card_jobs.get(card_id)
                if cards[card_id].channel_delivered is None and (
                    job is None or job.version != cards[card_id].version
                ):
                    self._card_jobs[card_id] = CardJob(card_id, cards[card_id].version, now)
            due: list[tuple[CardJob, TaskCard]] = []
            for job in [j for j in self._card_jobs.values() if j.due(now)]:
                if self._mission_given_back(cards[job.card_id]):
                    del self._card_jobs[job.card_id]
                    continue
                self._card_jobs[job.card_id] = started = job.started(now)  # luồng khác không lấy trùng
                due.append((started, cards[job.card_id]))
        received = 0
        for job, card in due:
            result = deliver(channel, card)
            received += result.delivered
            with self.store.lock:
                self._card_sent(job, card, result)
        return received

    def _mission_given_back(self, card: TaskCard) -> bool:
        """Thẻ đã thu hồi mà sự vụ vừa giao lại cho đúng đội đó và đội đã nhận thẻ mới: tin thu hồi tới muộn mang cùng mã
        phiếu, đội sẽ hiểu là bỏ nhiệm vụ đang làm."""
        current = self.store.cards.get(self.store.active_card_ids.get(card.incident_id, ""))
        return (
            card.status == "thu_hoi"
            and current is not None
            and current.team_id == card.team_id
            and current.channel_version is not None
        )

    def _card_sent(self, job: CardJob, sent: TaskCard, result: DeliveryResult) -> None:
        """(Dưới khóa) Ghi kết quả một lượt gửi vào thẻ. Thẻ có thể đã đổi hay thu hồi trong lúc gửi."""
        now = self.now()
        card = self.store.cards.get(sent.card_id)
        if card is None:
            return  # dữ liệu demo vừa làm mới
        if self._card_jobs.get(sent.card_id) is job and (result.delivered or job.last):
            del self._card_jobs[sent.card_id]
        update: dict[str, Any] = {}
        if result.delivered and sent.status == "hieu_luc":
            update["channel_version"] = sent.version
        if (card.status, card.version) == (sent.status, sent.version):
            update |= {"channel_delivered": result.delivered, "channel_simulated": result.simulated}
        updated = card.model_copy(update=update)
        if updated != card:
            self.store.cards[sent.card_id] = updated
            if updated.status == "hieu_luc":
                self._emit_card(updated, now)
        if "channel_version" in update and card.status == "thu_hoi" and sent.card_id not in self._card_jobs:
            self._card_jobs[sent.card_id] = CardJob(
                sent.card_id, card.version, now
            )  # vừa nhận một thẻ đã thu hồi

    def _view(self, inc: Incident, *, detail: bool = False, viewer: str | None = None) -> dict[str, Any]:
        """Biểu diễn gửi tới bàn trực; che đề xuất của máy khi chế độ đánh giá độc lập bật và ``viewer`` chưa chọn mức."""
        hide = self.blind.hides(inc, viewer)
        view = incident_view(inc, detail=detail, hide_proposal=hide)
        # F07 AC-F07-21: giá trị chỉ do mô hình đọc ra, tin không có căn cứ: người trực gọi lại kiểm
        shown = {f"vulnerable:{v}" for v in inc.vulnerable} | {f"hazards:{h}" for h in inc.hazards}
        shown |= {f"water_trend:{inc.water_trend}", "contact_lost:true"}
        view["model_only"] = sorted({c for cs in self._unsupported(inc).values() for c in cs} & shown)
        view["needs_review"] = self.needs_review.mark(inc)  # F03: tin mô hình đọc hỏng, cần người xem tin gốc
        # Mọi tin của sự vụ đều từ kênh giả lập hay hộ giả thì hàng đợi ghi "mô phỏng"; lẫn một tin thật là sự vụ thật
        msgs = [self.store.messages.get(report_id) for report_id in inc.report_ids]
        view["simulated"] = bool(msgs) and all(m is not None and m.simulated for m in msgs)
        for row in view.get("requests", []):
            claims = {c.partition(":")[0] for c in self._model_only.get(row["report_id"], ())}
            row["provenance"] = [
                {"field": name, "origin": origin, "model_only": name in claims}
                for name, origin in self._provenance.get(row["report_id"], {}).items()
            ]
            row["merge_reasons"] = list(self._merge_reasons.get(row["report_id"], ()))
            msg = self.store.messages.get(row["report_id"])
            row["simulated"] = msg is not None and msg.simulated
            row["voice_count"] = len(voice_refs(msg))
            row["has_voice"] = row["voice_count"] > 0
            row["has_contact"] = msg is not None and self.vault.has_phone(msg.contact_ref)
        # F38 AC-F38-11: sự vụ kiểm tra mang nhãn "Kiểm tra hộ" trên hàng đợi và trỏ về hộ (chỉ mã hộ, không danh tính)
        view["household_check"] = self.households.check_label(inc.incident_id)
        view["area_check"] = self.silence.area_label(inc.incident_id)  # F38 AC-F38-19: "Khảo sát vùng"
        # F16 AC-F16-21: giờ và pin của câu trả lời gần nhất, cờ pin yếu; chỉ đọc, không vào điểm xếp mức
        view["last_seen"] = last_seen_view(self.store.last_seen.get(inc.incident_id))
        view |= self.team_contact.view(inc)  # đội im lặng đang báo, đội vừa bị thu hồi lệnh
        view |= self.citizen_danger.view(inc)
        view["late_report_count"] = self.team_presses.count(inc.incident_id)
        return view if hide is None else self.blind.decorate(view, inc, viewer)

    def incident_detail(
        self, incident_id: str, viewer: str | None = None, *, show_text: bool = True
    ) -> dict[str, Any]:
        """Chi tiết sự vụ kèm nhật ký và cờ chờ duyệt (``GET /api/incidents/{id}``), đã che theo người xem."""
        with self.store.lock:  # sự vụ, nhật ký và hàng duyệt của cùng một thời điểm
            inc = self.incident(incident_id)
            # F12 T026: văn bản đã che từng tin, evidence_ids, ruleset_version, model_version.
            view = enrich_detail(
                self._view(inc, detail=True, viewer=viewer), inc, self.store.messages, show_text=show_text
            )
            if show_text:
                self.voice.decorate(view)  # F20: cờ "đọc lại", câu hỏi gọi lại
            entries = self.blind.visible_ledger(self.ledger.for_incident(incident_id), viewer, incident=inc)
            view["ledger"] = [e.model_dump(mode="json") for e in entries if show_text or not desk_only(e)]
            view["source_flags"] = [  # F10 AC-F10-14, AC-F10-19
                {"kind": f.kind.value, "reports": len(f.report_ids), "report_ids": f.report_ids}
                for f in inc.source_flags
                if show_text or f.kind != SourceFlagKind.SO_TUNG_BAO_SAI
            ]
            tally = tally_sources(inc)  # F10 AC-F10-13: vì sao một tin không cộng nguồn
            view["source_tally"] = {
                "direct": tally.direct,
                "indirect": tally.indirect,
                "excluded": {
                    report_id: why.value
                    for report_id, why in tally.excluded.items()
                    if show_text or why != SourceExclusion.BAO_SAI
                },
            }
            view["flood_note"] = flood_image_note(
                inc, self.flood
            )  # F10 AC-F10-16: không có ảnh khác không ngập
            view["pending_review"] = incident_id in self.pending_reviews()
            view["late_reports"] = self.team_presses.of_incident(incident_id)  # đội cũ bấm sau khi rút lệnh
            view["household_links"] = [  # F38 US7: hộ gắn với sự vụ, cách gắn và khoảng cách
                {"household_id": lk.household_id, "method": lk.method, "distance_m": lk.distance_m}
                for lk in self.households.links_for(incident_id)
            ]
            view["images"] = self.images.view(
                incident_id
            )  # F21: ảnh, quan sát, cờ; không có tọa độ hay đường dẫn tệp
            return view

    def _new_ticket(self) -> str:
        while True:
            code = "".join(secrets.choice(TICKET_ALPHABET) for _ in range(6))
            if (
                code not in self.store.tickets
                and code not in self.intake_queue.codes
                and all(r.ticket_code != code for r in self.store.data_requests.values())
            ):
                return code

    def _walk(
        self,
        inc: Incident,
        path: list[IncidentState],
        actor: Actor,
        reason: str,
        idempotency_key: str | None = None,
        *,
        notify_once: str | None = None,
    ) -> None:
        """Đi qua các bước; ``idempotency_key`` (F02 D12) gắn vào bản ghi của bước cuối. Sau bước cuối, người báo
        nhận tin trạng thái nếu trạng thái mới là trạng thái công khai (F16 T029). ``notify_once``: khóa ổn định của
        lần gửi khi bước có thể chạy lại sau sự cố (F03 T018); không có thì khóa theo bản ghi chuyển trạng thái."""
        prev = inc.state
        for i, to in enumerate(path):
            key = idempotency_key if i == len(path) - 1 else None
            transition(
                inc, to, actor=actor, ledger=self.ledger, reason=reason, at=self.now(), idempotency_key=key
            )
        if inc.state in CLOSED:
            self.needs_review.close_for(inc)
            self.citizen_danger.settle(inc)
        if not _QUEUE_LEFT.isdisjoint(path):
            self.store.alerts_sent.discard(inc.incident_id)  # quay lại hàng chờ thì cảnh báo quá hạn lần nữa
        if inc.state in (S.RESOLVED, S.REJECTED):
            # F38 US3, US4: hộ gắn với sự vụ đổi trạng thái theo cách sự vụ đóng (contracts/check-incident.md)
            self.households.on_incident_closed(inc.incident_id, actor)
        self._notify_transition(inc, prev, path, notify_once)

    def _notify_transition(
        self, inc: Incident, prev: IncidentState, path: list[IncidentState], once: str | None
    ) -> None:
        """F16 T029: một tin cho mỗi người báo ở mỗi lần chuyển sang trạng thái có trong ``STATUS_TEMPLATES`` (và
        EN_ROUTE → BLOCKED → TRIAGED hay thu hồi lệnh ASSIGNED → TRIAGED: phân công lại). Khóa của lần chuyển là ``once`` hoặc số thứ tự bản ghi
        ``STATE:`` cuối, nên chạy lại cùng một bước không gửi lần hai."""
        if not path or (
            inc.state not in STATUS_TEMPLATES
            and not (prev in {S.ASSIGNED, S.EN_ROUTE} and inc.state == S.TRIAGED)
        ):
            return
        occurrence: int | str | None = once
        if occurrence is None:
            final = f"STATE:{path[-2] if len(path) > 1 else prev}->{inc.state}"
            occurrence = next(
                (e.seq for e in reversed(self.ledger.for_incident(inc.incident_id)) if e.action == final),
                None,
            )
            if occurrence is None:
                return
        self.notifier.on_transition(inc, prev, inc.state, occurrence)

    def check_role(
        self, op: str, actor: Actor, incident_id: str | None = None, action_vi: str | None = None
    ) -> None:
        """Ma trận quyền của máy chủ (F26, F13 FR-005): sai vai thì ghi đúng một ``AUTH:TU_CHOI`` rồi ném lỗi (API: 403).

        Gọi SAU lá chắn chính sách ở những thao tác có luật riêng (hạ P1: POL-001, bác bỏ: POL-005), để lần chặn đó vẫn
        là một dòng ``POLICY:CHAN`` với thông báo của lá chắn (AC-F13-08, AC-F18-07), và TRƯỚC mọi thay đổi.
        """
        if is_allowed(op, actor):
            self.check_scope(op, actor, incident_id)
            return
        self.ledger.append(
            actor_kind=actor.kind,
            actor_id=actor.actor_id,
            action=DENIAL_ACTION,
            incident_id=incident_id,
            payload={
                "op": op,
                "role": actor.role.value if actor.role else None,
                "required_roles": [r.value for r in PERMISSIONS[op].roles],
                "reason": "vai",
            },
            at=self.now(),
            # Bản ghi của mô hình phải có model_version (FR-019). Lời gọi bị từ chối không mang phiên bản mô hình, nên
            # ghi rõ là không rõ thay vì để chính bản ghi từ chối hỏng thành lỗi 500.
            model_version=UNKNOWN_MODEL_VERSION if actor.kind == ActorKind.MODEL else None,
        )
        raise RoleDeniedError(op, denial_message(op, action_vi))

    def out_of_scope(self, actor: Actor | None, incident_id: str | None) -> ScopeReason | None:
        """Lý do sự vụ nằm ngoài xã hoặc đội của người gọi (F26 R7), hoặc ``None``. Sự vụ không tồn tại thì ``None`` để
        điểm vào vẫn trả 404 như cũ."""
        if self.scope_of is None or actor is None or incident_id is None:
            return None
        incident = self.store.incidents.get(incident_id)
        scope = self.scope_of(actor) if incident is not None else None
        return None if scope is None or incident is None else scope.refuses(incident)

    def sees(self, actor: Actor | None, incident_id: str | None) -> bool:
        """Người gọi có được thấy sự vụ này trong danh sách không (T022, T010)."""
        return self.out_of_scope(actor, incident_id) is None

    def check_scope(self, op: str, actor: Actor, incident_id: str | None) -> None:
        """Đúng vai mà sự vụ ngoài phạm vi thì ghi một ``AUTH:TU_CHOI`` (lý do ``pham_vi_xa`` hoặc ``pham_vi_doi``) rồi
        ném lỗi (API: 403 "Sự vụ này không thuộc xã (hoặc đội) bạn phụ trách").

        Xét với mọi thao tác chạm vào một sự vụ, không theo cột ``scope`` của dòng quyền: FR-012 nói mọi điểm vào dữ liệu
        sự vụ đều lọc theo xã, và nhiều dòng cũ (F10, F18, F23) còn để mặc định ``tat_ca`` dù thao tác gắn với sự vụ."""
        reason = self.out_of_scope(actor, incident_id)
        if reason is None:
            return
        self.ledger.append(
            actor_kind=actor.kind,
            actor_id=actor.actor_id,
            action=DENIAL_ACTION,
            incident_id=incident_id,
            payload={
                "op": op,
                "role": actor.role.value if actor.role else None,
                "required_roles": [r.value for r in PERMISSIONS[op].roles],
                "reason": reason,
            },
            at=self.now(),
        )
        raise ScopeDeniedError(op, OUT_OF_SCOPE_VI)

    def sees_commune(self, actor: Actor | None, commune_code: str | None) -> bool:
        """Dữ liệu gắn với một xã, như hộ trong sổ hộ (F26 FR-012): hiện khi xã thuộc tài khoản; demo thì luôn hiện."""
        if self.scope_of is None or actor is None:
            return True
        scope = self.scope_of(actor)
        return scope is None or scope.allows_commune(commune_code)

    def check_household_scope(
        self, op: str, actor: Actor, household_id: str, commune_code: str | None
    ) -> None:
        """Hộ ngoài xã của người gọi: 403 "Hộ này không thuộc xã bạn phụ trách" (xem ``check_commune_scope``)."""
        self.check_commune_scope(
            op, actor, commune_code, {"household_id": household_id}, OUT_OF_SCOPE_HOUSEHOLD_VI
        )

    def check_commune_scope(
        self, op: str, actor: Actor, commune_code: str | None, ref: Mapping[str, str], message_vi: str
    ) -> None:
        """Dữ liệu gắn một xã (hộ, vòng điểm danh) ngoài xã của người gọi: một ``AUTH:TU_CHOI`` lý do ``pham_vi_xa`` kèm mã
        của đối tượng (``ref``) rồi 403 ``message_vi``. Gọi trước mọi thay đổi."""
        if self.sees_commune(actor, commune_code):
            return
        self.ledger.append(
            actor_kind=actor.kind,
            actor_id=actor.actor_id,
            action=DENIAL_ACTION,
            payload={
                "op": op,
                "role": actor.role.value if actor.role else None,
                "required_roles": [r.value for r in PERMISSIONS[op].roles],
                "reason": "pham_vi_xa",
                **ref,
            },
            at=self.now(),
        )
        raise ScopeDeniedError(op, message_vi)

    def report_communes(self, actor: Actor | None) -> list[str] | None:
        """Các xã mà báo cáo của người này được đếm; ``None``: cả trạm chỉ huy (chế độ demo)."""
        scope = self.scope_of(actor) if self.scope_of is not None and actor is not None else None
        return None if scope is None else sorted(scope.communes)

    def report_basis(self, communes: list[str] | None) -> tuple[list[Incident], str]:
        """(Dưới khóa kho) Sự vụ được đếm và tên địa bàn ghi ở tiêu đề của một báo cáo."""
        incidents = [i for i in self.store.incidents.values() if report_scope.covers(communes, i)]
        return incidents, report_scope.area_vi(communes, self.resolver, self.settings.operating_provinces)

    def _check_report_scope(
        self, op: str, actor: Actor, communes: list[str] | None, ref: Mapping[str, str]
    ) -> None:
        """Báo cáo có xã ngoài phạm vi, hoặc của cả trạm, thì tài khoản theo xã không mở được."""
        for code in ["*"] if communes is None else communes:  # "*" không là mã xã của tài khoản nào
            self.check_commune_scope(op, actor, code, ref, OUT_OF_SCOPE_REPORT_VI)

    @staticmethod
    def _plan_incidents(plan: DispatchPlan) -> list[str]:
        ids = [a.incident_id for a in (*plan.assignments, *plan.support_assignments)]
        return list(dict.fromkeys([*ids, *plan.unassigned, *plan.held_for_review]))

    def sees_plan(self, actor: Actor | None, plan: DispatchPlan) -> bool:
        """Phương án hiện cho người gọi khi mọi sự vụ trong đó thuộc phạm vi của họ: đúng tập phương án họ được quyết."""
        return all(self.sees(actor, iid) for iid in self._plan_incidents(plan))

    def sees_entry(self, actor: Actor | None, entry: DecisionLogEntry) -> bool:
        """Bản ghi nhật ký của sự vụ, tin hay phương án ngoài phạm vi thì không hiện (F26 FR-012), như chính sự vụ đó. Bản
        ghi không gắn sự vụ nào (chế độ, tài khoản, chuỗi băm) hiện cho mọi vai đọc được nhật ký."""
        if self.scope_of is None or actor is None:
            return True
        data = entry.payload
        if not self.sees(actor, entry.incident_id or self.store.msg_to_incident.get(str(data.get("msg_id")))):
            return False
        plan = self.store.plans.get(str(data.get("plan_id")))
        return plan is None or self.sees_plan(actor, plan)

    def check_plan_scope(self, op: str, actor: Actor, plan: DispatchPlan) -> None:
        """Quyết hay xem tuyến của một phương án đòi mọi sự vụ trong đó thuộc phạm vi (lần từ chối mang mã sự vụ đầu
        tiên ngoài phạm vi). Duyệt một phần cũng trả các sự vụ còn lại về hàng chờ, nên xét cả phương án."""
        for incident_id in self._plan_incidents(plan):
            self.check_scope(op, actor, incident_id)

    def sees_event(self, actor: Actor | None, kind: str, data: Mapping[str, Any]) -> bool:
        """Luồng sự kiện chỉ chuyển sự kiện của sự vụ, phương án và hành động chờ trong phạm vi (T022, T010). Không chờ
        khóa kho, như chính luồng (đọc bộ đệm không chờ khóa)."""
        if self.scope_of is None or actor is None:
            return True
        incident_id = data.get("incident_id")
        if isinstance(incident_id, str):
            return self.sees(actor, incident_id)
        if kind.startswith("plan.") and (plan := self.store.plans.get(str(data.get("plan_id")))) is not None:
            return self.sees_plan(actor, plan)
        if (
            kind == "policy.pending"
            and (item := self.store.pending.get(str(data.get("action_id")))) is not None
        ):
            return self.sees(actor, item.action.incident_id)
        if kind == "report" and (report := self.store.reports.get(str(data.get("report_id")))) is not None:
            return all(self.sees_commune(actor, code) for code in report.communes or ["*"])
        if kind == "checkin":  # như GET /api/checkins: chỉ bàn trực, và vòng của xã mình
            return self.checkin.visible_to(actor, str(data.get("round_id")))
        return True

    # ------------------------------------------------------------------ cổng tiếp nhận
    def ingest(
        self,
        text: str,
        channel: Channel,
        received_at: datetime | None = None,
        *,
        sender_kind: SenderKind = SenderKind.KHONG_RO,
        phone: str | None = None,
        source_ref: str | None = None,
        reported_location: ReportedLocation | None = None,
        images: Sequence[ImageUpload] = (),
        idempotency_key: str | None = None,
        address: str | None = None,
        contact_ref: str | None = None,
        simulated: bool = False,
        on_stored: Callable[[RawMessage], None] | None = None,
    ) -> IngestResult:
        """Nhận tin và xử lý ngay (trình phát lại, bộ nối kênh, kiểm thử): cấp biên nhận, rồi qua đồ thị tiếp nhận
        (supervisor) trong cùng lời gọi. Form người dân đi qua ``accept`` (F05 GĐ1): trả biên nhận trước, tiến trình nền
        xử lý sau. Hai đường dùng chung ``_accept`` và ``_process_intake``.

        Ba chặng:

        ``idempotency_key`` (F05 T012): cặp (kênh, khóa) đã gặp thì không tạo tin mới, ghi ``MSG:DUPLICATE`` và trả
        lại kết quả của lần đầu. Không có khóa thì như cũ: trình phát lại gửi cùng tin hai lần vẫn tạo đủ tin.

        1. Dưới khóa kho: che SĐT, lưu tin, ghi ``MSG:RECEIVED``, lấy số thứ tự nhận tin.
        2. Ngoài khóa: nút ``extract`` (quy tắc, rồi LLM tới ``llm_timeout_s``). Lệnh của người trực, các truy vấn,
           giám sát I4/I5 và tin khác không phải chờ mô hình.
        3. Dưới khóa, khi mọi tin nhận trước đã ghi xong: ``fuse → triage → notify``. Ghi đúng thứ tự nhận tin nên
           gộp trùng và mốc thời gian của sự vụ giống hệt như xử lý lần lượt từng tin.

        Dữ liệu demo được làm mới giữa chừng thì tin bị bỏ: ``IntakeSupersededError``.

        ``address`` (#16): ô địa chỉ người dân tự gõ trên biểu mẫu web; cũng được che SĐT, chỉ dùng làm gợi ý vị trí
        cục bộ (không gửi ra ngoài).

        ``contact_ref`` (F32 R-06): bộ nối kênh đã biết khóa liên lạc của người gửi (không phải số thô) thì trao khóa đó;
        ``phone`` vẫn được ưu tiên khi có. ``on_stored`` chạy dưới khóa kho ngay sau khi tin được lưu (F32 ghi liên kết
        tin–hộ và câu trả lời cùng lúc với tin, để gợi ý của hộ có trước bước gộp).

        Ảnh (F21): lưu và xóa EXIF TRƯỚC khi lấy khóa; ghi ``IMAGE:RECEIVED`` cùng lúc lưu tin; mô tả sau khi sự vụ đã
        được xếp mức từ văn bản, ngoài khóa. Tin chỉ có ảnh ghi văn bản "[Tin chỉ có ảnh]".
        """
        accepted = self._accept(
            text,
            channel,
            received_at,
            sender_kind=sender_kind,
            phone=phone,
            source_ref=source_ref,
            reported_location=reported_location,
            images=images,
            idempotency_key=idempotency_key,
            address=address,
            contact_ref=contact_ref,
            simulated=simulated,
            on_stored=on_stored,
            wait_for_first=True,
        )
        if isinstance(accepted, IngestResult):  # gửi lặp cùng khóa: kết quả của lần đầu
            return accepted
        assert isinstance(accepted, tuple)
        result = self._process_intake(accepted[1])
        assert result is not None  # không qua hàng đợi: lỗi được ném ra, không trả None
        return result

    def accept(
        self,
        text: str,
        channel: Channel,
        *,
        sender_kind: SenderKind = SenderKind.KHONG_RO,
        phone: str | None = None,
        reported_location: ReportedLocation | None = None,
        images: Sequence[ImageUpload] = (),
        image_ids: Sequence[str] | None = None,
        idempotency_key: str | None = None,
        address: str | None = None,
        contact_ref: str | None = None,
        source_ref: str | None = None,
        audio_refs: Sequence[str] = (),
        simulated: bool = False,
    ) -> IntakeReceipt | RouteResult | DataRequestReceipt:
        """Lưu tin và cấp mã phiếu trước khi trích xuất (F05 GĐ1, contracts/intake-http.md mục 1); tiến trình nền
        (``IntakeWorker`` gọi ``run_once``) xử lý theo thứ tự nhận. Gửi lặp cùng khóa trả lại biên nhận của lần đầu.

        F16 T033: trên kênh có bot (Zalo, SMS, Telegram), câu trả lời ngắn của người đã báo tin ("AN TOAN", "CON",
        "15%", mã phiếu) đi qua ``ReplyRouter`` trước hàng đợi và trả ``RouteResult``: không thành tin mới, không gộp.

        F28 T073: tin bắt đầu bằng "phan anh" mà bộ quy tắc không thấy mối nguy nào thành phản ánh về dữ liệu cá nhân và
        trả ``DataRequestReceipt`` (``contracts/kenh-phan-anh.md``).

        ``contact_ref``: tài khoản nhắn tin của người gửi (``PiiVault.store_account``), khi kênh không cho số điện thoại.
        ``audio_refs``: khóa của tin thoại đã cất ở ``self.audio``.
        ``image_ids``: mã các ảnh mà bên gửi khai, xem ``_accept``."""
        text = whole_text(text)
        with self.store.lock:
            routed = self._route_reply(text, channel, phone, idempotency_key, contact_ref)
            if routed is not None:
                return routed
            request = self._route_data_request(text, channel, phone, idempotency_key, contact_ref)
            if request is not None:
                return request
        # Ngoài khóa kho: giải mã và ghi ảnh mất nhiều giây; ``_accept`` tự lấy khóa để lưu tin
        return self._enqueue(
            text,
            channel,
            sender_kind=sender_kind,
            phone=phone,
            reported_location=reported_location,
            images=images,
            image_ids=image_ids,
            idempotency_key=idempotency_key,
            address=address,
            contact_ref=contact_ref,
            source_ref=source_ref,
            audio_refs=audio_refs,
            simulated=simulated,
        )

    def ingest_audio(
        self, audio: bytes, mime: str, channel: Channel = Channel.WEB, **who: Any
    ) -> VoiceReceipt:
        """Nhận một tin thoại (F20): giữ âm thanh, cấp mã phiếu ngay; tiến trình nền phiên âm sau (``VoiceService``)."""
        return self.voice.ingest(audio, mime, channel, **who)

    def already_received(self, channel: Channel, idempotency_key: str) -> bool:
        with self.store.lock:
            return (channel.value, idempotency_key) in self.store.idempotency

    def _enqueue(
        self,
        text: str,
        channel: Channel,
        *,
        sender_kind: SenderKind = SenderKind.KHONG_RO,
        phone: str | None = None,
        reported_location: ReportedLocation | None = None,
        images: Sequence[ImageUpload] = (),
        image_ids: Sequence[str] | None = None,
        idempotency_key: str | None = None,
        address: str | None = None,
        contact_ref: str | None = None,
        source_ref: str | None = None,
        audio_refs: Sequence[str] = (),
        simulated: bool = False,
    ) -> IntakeReceipt:
        """Lưu tin, cấp biên nhận và xếp tin vào hàng của tiến trình nền."""
        accepted = self._accept(
            text,
            channel,
            sender_kind=sender_kind,
            phone=phone,
            reported_location=reported_location,
            images=images,
            image_ids=image_ids,
            idempotency_key=idempotency_key,
            address=address,
            contact_ref=contact_ref,
            source_ref=source_ref,
            audio_refs=audio_refs,
            simulated=simulated,
            wait_for_first=False,
        )
        if isinstance(accepted, IntakeReceipt):
            return accepted
        assert isinstance(accepted, tuple)
        return accepted[0]

    def _contact_of(self, phone: str | None, contact_ref: str | None, in_text: Sequence[str]) -> str | None:
        """Khóa liên lạc của một tin: số ở ô SĐT, rồi khóa của kênh, rồi số người gửi ghi trong tin.

        Ô SĐT ghi "không có", "0", "-" thì không phải số liên lạc: mọi ô như vậy từng băm ra CÙNG một contact_ref, làm tin
        của những người khác nhau bị gộp chắc chắn."""
        if phone and looks_like_phone(phone):
            return self.vault.store(phone)
        if contact_ref is not None:
            if in_text:
                self.vault.link_phone(contact_ref, in_text[0])
            return contact_ref
        return in_text[0] if in_text else None

    def _route_reply(
        self,
        text: str,
        channel: Channel,
        phone: str | None,
        idempotency_key: str | None,
        contact_ref: str | None = None,
    ) -> RouteResult | None:
        """(Dưới khóa kho) Kết quả định tuyến nếu tin là câu trả lời ngắn cho sự vụ mở của chính số này; ``None`` thì
        tin vào cổng tiếp nhận như thường. Bộ nối gửi lại cùng khóa thì nhận lại đúng kết quả lần đầu."""
        contact = self._contact_of(phone, contact_ref, ())
        if channel not in _REPLY_CHANNELS or contact is None:
            return None
        key = (
            (channel, idempotency_key, contact, hashlib.sha256(text.encode()).hexdigest())
            if idempotency_key
            else None
        )
        cached = self._bot_reply_results.get(key) if key is not None else None
        if cached is not None:
            return cached
        if (channel.value, idempotency_key) in self.store.idempotency:
            return None  # khóa đã là của một tin báo: lần gửi lại của tin đó
        routed = self.reply_router.try_route(text=text, contact_ref=contact, channel=channel, at=self.now())
        if routed.kind == "NOT_A_REPLY":
            return None
        if key is not None:
            self._bot_reply_results[key] = routed
        return routed

    # ------------------------------------------------------------------ F28 T073: kênh phản ánh
    def _route_data_request(
        self,
        text: str,
        channel: Channel,
        phone: str | None,
        idempotency_key: str | None,
        contact_ref: str | None = None,
    ) -> DataRequestReceipt | None:
        """(Dưới khóa kho) Biên nhận nếu tin là phản ánh về dữ liệu cá nhân (contracts/kenh-phan-anh.md mục 1, 2);
        ``None`` thì tin vào cổng tiếp nhận như thường. Tin có bất kỳ mối nguy nào theo bộ quy tắc luôn đi luồng cứu nạn,
        để một lời kêu cứu không bao giờ nằm lại ở hàng phản ánh."""
        if channel not in DATA_REQUEST_CHANNELS or not is_data_request(text):
            return None
        if len(text) > self.settings.intake_extract_max_chars:
            return None  # không đọc hết được tin dài dưới khóa kho thì để nó đi luồng cứu nạn
        clean = to_nfc_clean(text)
        findings = analyse(clean)
        # Hazard.KHAC là nhãn bộ quy tắc gán khi không nhận ra mối nguy cụ thể, nên không tính; mối nguy cụ thể, nhóm dễ
        # tổn thương hay từ ngữ kêu cứu đều giữ tin ở luồng cứu nạn.
        if (
            set(findings.hazards) - {Hazard.KHAC}
            or findings.vulnerable
            or sounds_like_rescue(clean)
            or life_danger(clean)
        ):
            return None
        # Như ``_accept``: chỉ là lần gửi lặp khi CÙNG nội dung. Người dân sửa lại rồi gửi thì là phản ánh mới.
        body_sha = hashlib.sha256(f"{clean}\x1f{phone or ''}\x1f{contact_ref or ''}".encode()).hexdigest()
        key = (channel, idempotency_key, body_sha) if idempotency_key else None
        if key is not None and key in self._data_request_receipts:
            return self._data_request_receipts[key]
        redacted, refs = redact_phones(clean, self.vault)
        contact = self._contact_of(phone, contact_ref, refs)
        at = self.now()
        related = next((code for code in mentioned_tickets(clean) if self._ticket_issued(code)), None)
        ticket = self._new_ticket()
        ack = self._data_request_ack(ticket, channel, contact)
        ack_template = ack.template_id if ack is not None else None
        request = DataSubjectRequest(
            request_id=new_id("dsr"),
            ticket_code=ticket,
            related_ticket=related,
            channel=channel,
            contact_ref=contact,
            text=redacted,
            received_at=at,
            reply_due_at=add_working_days(at, REPLY_WORKING_DAYS),
            ack_template=ack_template,
        )
        self.store.data_requests[request.request_id] = request
        if refs:
            self._text_contacts[request.request_id] = tuple(refs)
        self.ledger.append(
            actor_kind=ActorKind.SYSTEM,
            actor_id="cong-tiep-nhan",
            action="DSR:RECEIVED",
            payload={
                "request_id": request.request_id,
                "ticket_code": ticket,
                "channel": channel.value,
                "pii_masked": len(refs),
                "has_related_ticket": related is not None,
                "ack_template": ack_template,
            },
            at=at,
        )
        receipt = DataRequestReceipt(
            request.request_id,
            ticket,
            ack_template,
            ack.body_vi if ack is not None else None,
            sms_text(ack) if ack is not None else None,
        )
        if ack is not None:  # kênh nhắn tin nhận câu này qua hàng đợi tin ra; form web hiện nó ngay
            self._queue_outbound(ack, None, f"phan-anh:{request.request_id}")
        if key is not None:
            self._data_request_receipts[key] = receipt
        return receipt

    def _ticket_issued(self, code: str) -> bool:
        """Mã phiếu đã cấp thật: của sự vụ, của tin đang chờ xử lý, đã ghi ở ``MSG:RECEIVED``, hay của một phản ánh."""
        return (
            code in self.store.tickets
            or code in self.intake_queue.codes
            or code in self._logged_ticket_codes().values()
            or any(r.ticket_code == code for r in self.store.data_requests.values())
        )

    def _data_request_ack(self, ticket: str, channel: Channel, contact: str | None) -> CitizenMessage | None:
        """Tin xác nhận qua cổng POL-002: mẫu riêng khi đã duyệt, chưa duyệt thì mẫu ``TIEP_NHAN`` đã duyệt."""
        own = TEMPLATE_CATALOGUE.get(DATA_REQUEST_ACK)
        template_id = DATA_REQUEST_ACK if own is not None and own.approved else DATA_REQUEST_FALLBACK_ACK
        msg = render(template_id, ticket=ticket, channel=channel, contact_ref=contact)
        action = ProposedAction(
            action="GUI_TIN_DAN",
            actor_kind=ActorKind.SYSTEM,
            actor_id="cong-tiep-nhan",
            payload={
                "template_id": template_id,
                **_template_version(template_id),
                "body_vi": msg.body_vi,
                "slots": ["ticket"],
            },
        )
        return msg if self.policy.check(action).allowed else None

    def _data_request(self, request_id: str) -> DataSubjectRequest:
        request = self.store.data_requests.get(request_id)
        if request is None:
            raise NotFoundError(request_id)
        return request

    def data_requests(self, actor: Actor) -> list[dict[str, Any]]:
        """Hàng phản ánh, mới nhất trước; cờ quá hạn tính lúc đọc (contracts/kenh-phan-anh.md mục 3)."""
        with self.store.lock:
            self.check_role("data_request.handle", actor, None, "xem hàng phản ánh")
            now = self.now()
            return [
                _data_request_view(r, now, self.vault.has_phone(r.contact_ref))
                for r in reversed(self.store.data_requests.values())
            ]

    def respond_data_request(self, request_id: str, kind: DataRequestKind, actor: Actor) -> dict[str, Any]:
        """Người xử lý đã liên hệ người phản ánh và xếp loại yêu cầu; hạn làm xong tính theo loại (mục 4)."""
        with self.store.lock:
            self.check_role("data_request.handle", actor, None, "phản hồi phản ánh")
            request = self._data_request(request_id)
            if request.state == DataRequestState.DA_DONG:
                raise DataRequestStateError("Phản ánh này đã đóng")
            now = self.now()
            responded_at = request.responded_at or now
            due = done_due(request.received_at, kind)
            request = request.model_copy(
                update={
                    "state": DataRequestState.DA_PHAN_HOI,
                    "kind": kind,
                    "responded_at": responded_at,
                    "done_due_at": due,
                    "handled_by": actor.actor_id,
                }
            )
            self.store.data_requests[request_id] = request
            self.ledger.append(
                actor_kind=actor.kind,
                actor_id=actor.actor_id,
                action="DSR:RESPONDED",
                payload={
                    "request_id": request_id,
                    "kind": kind.value,
                    "done_due_at": due.isoformat(),
                    "late": responded_at > request.reply_due_at,
                },
                at=now,
            )
            return _data_request_view(request, now, self.vault.has_phone(request.contact_ref))

    def close_data_request(
        self, request_id: str, outcome: DataRequestOutcome, note: str | None, actor: Actor
    ) -> dict[str, Any]:
        """Đóng phản ánh đã phản hồi. Không làm theo yêu cầu thì ghi đã báo người yêu cầu thế nào (Luật 91/2025/QH15
        Điều 13 khoản 3, Điều 14 khoản 5); ghi chú được che số, không vào nhật ký."""
        with self.store.lock:
            self.check_role("data_request.handle", actor, None, "đóng phản ánh")
            request = self._data_request(request_id)
            if request.state == DataRequestState.DA_DONG:
                raise DataRequestStateError("Phản ánh này đã đóng")
            kind, due = request.kind, request.done_due_at
            if kind is None or due is None:
                raise DataRequestStateError("Phản ánh chưa phản hồi: phản hồi và xếp loại trước khi đóng")
            problem = close_problem(kind, outcome, note)
            if problem is not None:
                raise ValueError(problem)
            now = self.now()
            masked = (
                redact_phones(to_nfc_clean(note).strip(), self.vault)[0] if note and note.strip() else None
            )
            request = request.model_copy(
                update={
                    "state": DataRequestState.DA_DONG,
                    "outcome": outcome,
                    "outcome_note": masked,
                    "closed_at": now,
                    "handled_by": actor.actor_id,
                }
            )
            self.store.data_requests[request_id] = request
            self.ledger.append(
                actor_kind=actor.kind,
                actor_id=actor.actor_id,
                action="DSR:CLOSED",
                payload={
                    "request_id": request_id,
                    "outcome": outcome.value,
                    "late": now > due,
                },
                at=now,
            )
            return _data_request_view(request, now, self.vault.has_phone(request.contact_ref))

    def data_request_contact(self, request_id: str, actor: Actor) -> str:
        """Số thật để gọi lại người phản ánh: chỉ người chỉ huy, mỗi lần xem có một ``DSR:CONTACT_REVEALED``."""
        with self.store.lock:
            self.check_role("data_request.contact", actor, None, "xem số người phản ánh")
            request = self._data_request(request_id)
            phone = self.vault.reveal(request.contact_ref) if request.contact_ref is not None else None
            if phone is None or not looks_like_phone(phone):
                raise NotFoundError(f"{request_id}: không có số liên lạc")
            self.ledger.append(
                actor_kind=actor.kind,
                actor_id=actor.actor_id,
                action="DSR:CONTACT_REVEALED",
                payload={"request_id": request_id},
                at=self.now(),
            )
            return phone

    def accept_call(self, text: str, phone: str | None, actor: Actor) -> IntakeReceipt:
        """Cán bộ trực nhập một cuộc gọi (F05 T041, AC-F05-20): kênh hotline, số vào kho dữ liệu cá nhân, một bản ghi
        ``CALL:ENTERED`` đứng tên người nhập."""
        with self.store.lock:  # RLock: quyền, biên nhận và bản ghi người nhập là một bước
            self.check_role("intake.call", actor, None, "nhập cuộc gọi")
            receipt = self._enqueue(text, Channel.HOTLINE, phone=phone)  # tổng đài không có bot trả lời
            self.ledger.append(
                actor_kind=actor.kind,
                actor_id=actor.actor_id,
                action="CALL:ENTERED",
                payload={"msg_id": receipt.msg_id, "ticket_code": receipt.ticket_code},
                at=self.now(),
            )
            return receipt

    def run_once(self, *, voice: bool | None = None) -> IngestResult | None:
        """Xử lý một tin trong hàng của tiến trình nền: lượt thử lại đã tới giờ, rồi tin thường đến sớm nhất, tin gửi
        lặp xen vào sau (F05 T022). Hàng rỗng, hoặc tin vừa lỗi (đã hẹn thử lại hay vào hàng "Cần xử lý tay"), thì trả
        ``None``. ``voice``: chỉ làn tin thoại (F20), chỉ làn tin chữ, hay cả hai khi bỏ trống."""
        with self.store.lock:
            item = self.intake_queue.pop(self.now(), voice=voice)
            if item is None:
                return None
            if item.attempts:
                # Một lượt thử không được chặn các tin đã xếp hàng phía sau nó.
                self._intake_deferred.add(item.turn)
        return self._process_intake(item, queued=True)

    def _accept(
        self,
        text: str,
        channel: Channel,
        received_at: datetime | None = None,
        *,
        sender_kind: SenderKind = SenderKind.KHONG_RO,
        phone: str | None = None,
        source_ref: str | None = None,
        reported_location: ReportedLocation | None = None,
        images: Sequence[ImageUpload] = (),
        image_ids: Sequence[str] | None = None,
        idempotency_key: str | None = None,
        address: str | None = None,
        contact_ref: str | None = None,
        audio_refs: Sequence[str] = (),
        simulated: bool = False,
        on_stored: Callable[[RawMessage], None] | None = None,
        wait_for_first: bool,
    ) -> IngestResult | IntakeReceipt | tuple[IntakeReceipt, IntakeItem]:
        """Chặng 1 (dưới khóa kho): che SĐT, lưu tin, cấp biên nhận, ghi ``MSG:RECEIVED``, lấy số thứ tự nhận tin.

        Gửi lặp cùng (kênh, khóa) và cùng nội dung: ``wait_for_first`` thì chờ và trả kết quả của lần đầu (đường đồng
        bộ), không thì trả ngay biên nhận của lần đầu (đường hàng chờ).

        ``image_ids``: mã (băm nội dung) của mọi ảnh bên gửi khai, khi có ảnh không còn trong ``images`` vì kho giữ tạm đã
        hết hạn. Nhận ra tin lặp theo mã khai, không theo ảnh còn giữ: ảnh tạm hết hạn không biến lần gửi lại thành tin
        khác. ``None`` thì tính từ chính ``images``."""
        # Nửa emoji không mã hóa được, không được làm mất tin
        text, phone, address, idempotency_key = whole_data((text, phone, address, idempotency_key))
        if wordless := not strip_invisible(text).strip():
            if not images and not image_ids:
                raise ValueError("tin phải có nội dung hoặc ít nhất một ảnh")
            text = IMAGE_ONLY_TEXT
        idem = (channel.value, idempotency_key) if idempotency_key else None
        # Khóa do bên gửi chọn: chỉ coi là "tin lặp" khi CÙNG nội dung (cả ảnh). Trùng khóa mà khác nội dung thì vẫn
        # nhận như tin mới: không bao giờ nuốt một tin kêu cứu, cũng không trả mã phiếu của người khác.
        if image_ids is None:
            image_ids = [hashlib.sha256(i.data_b64.encode()).hexdigest() for i in images]
        image_sha = ",".join([*image_ids, *audio_refs])
        body = f"{text}\x1f{phone or ''}\x1f{sender_kind.value}\x1f{image_sha}\x1f{address or ''}"
        if reported_location is not None:  # gửi lại với vị trí đã sửa là tin mới, không phải lần gửi lặp
            body = f"{body}\x1f{reported_location.model_dump_json()}"
        body_sha = hashlib.sha256((body + (f"\x1f{contact_ref}" if contact_ref else "")).encode()).hexdigest()
        msg_id = new_id("msg")
        at = received_at or self.now()
        image_service = self.images
        # Lần gửi lặp đã biết thì không lưu lại ảnh: tệp không thuộc tin nào sẽ nằm lại trong kho ảnh (F05 x F21).
        known = self.store.idempotency.get(idem) if idem is not None else None
        repeat = known is not None and known[1] == body_sha
        stored = (
            image_service.store_uploads(images, msg_id=msg_id, received_at=at)
            if images and not repeat
            else []
        )
        with self.store.lock:
            seen = self.store.idempotency.get(idem) if idem is not None else None
            if idem is not None and seen is not None:
                key_hash = self.vault.identifier_hash(idem[1])  # khóa có thể mang mã người dùng của kênh
                first: IngestResult | IntakeReceipt | None = None
                if seen[1] == body_sha:
                    first = (
                        self._await_first_result(idem)
                        if wait_for_first
                        else (self._receipt_for(seen[0]) if seen[0] in self.store.messages else None)
                    )
                if first is not None:
                    self.ledger.append(
                        actor_kind=ActorKind.SYSTEM,
                        actor_id="cong-tiep-nhan",
                        action="MSG:DUPLICATE",
                        payload={"msg_id": first.msg_id, "channel": channel.value, "key_hash": key_hash},
                        at=self.now(),
                    )
                    return first
                if seen[1] != body_sha:
                    self.ledger.append(
                        actor_kind=ActorKind.SYSTEM,
                        actor_id="cong-tiep-nhan",
                        action="MSG:IDEMPOTENCY_MISMATCH",
                        payload={"first_msg_id": seen[0], "channel": channel.value, "key_hash": key_hash},
                        at=self.now(),
                    )
                    idem = None  # nhận như tin thường; khóa vẫn thuộc về tin đầu
            if wordless and not images:  # không phải lần gửi lặp, chữ không có và ảnh khai đã hết hạn giữ
                raise ImagesExpiredError("tin chỉ có ảnh mà không ảnh nào còn giữ")
            # Đưa về NFC và bỏ ký tự vô hình TRƯỚC khi che (F06 AC-F06-09): "0900\u200b000123" dán từ Zalo không khớp mẫu SĐT, số thô lọt vào bản
            # lưu, tới LLM và qua cả POL-003. Bản lưu không có ký tự vô hình; quy tắc vốn đã bỏ chúng khi so khớp.
            if (
                repeat and images and not stored
            ):  # lần đầu đã lỗi và khóa đã gỡ: đây là tin mới, lưu ảnh (hiếm)
                stored = image_service.store_uploads(images, msg_id=msg_id, received_at=at)
            redacted, refs = redact_phones(to_nfc_clean(text), self.vault)
            addr, addr_refs = (
                redact_phones(to_nfc_clean(address).strip(), self.vault)
                if address and address.strip()
                else ("", [])
            )
            refs = [*refs, *addr_refs]
            contact = self._contact_of(phone, contact_ref, refs)
            msg = RawMessage(
                msg_id=msg_id,
                attachments=[*(a.image_id for a in stored), *audio_refs],
                channel=channel,
                received_at=at,
                text=redacted,
                sender_kind=sender_kind,
                contact_ref=contact,
                source_ref=source_ref,
                reported_location=reported_location,  # F08 AC-F08-25: ghim hay vị trí thiết bị kèm tin
                address_hint=addr[:200] or None,
                simulated=simulated,
            )
            self.store.messages[msg.msg_id] = msg
            if refs:
                self._text_contacts[msg.msg_id] = tuple(refs)
            # F05 GĐ1: mã phiếu cấp ngay lúc lưu tin, trước trích xuất; sự vụ nhận mã này khi được lập (``step_fuse``)
            receipt = self._issue_receipt(msg)
            self.ledger.append(
                actor_kind=ActorKind.SYSTEM,
                actor_id="cong-tiep-nhan",
                action="MSG:RECEIVED",
                payload={
                    "msg_id": msg.msg_id,
                    "channel": channel.value,
                    "source_ref": source_ref,
                    "pii_masked": len(refs),
                    "ticket_code": receipt.ticket_code,
                    **({"has_address": True} if msg.address_hint else {}),
                    **({"has_audio": True} if audio_refs else {}),
                },
                at=self.now(),
            )
            self._note_truncation(msg)
            deferred = self._flag_flood(msg)
            if stored and image_service is self.images:
                image_service.record_received(stored, self.now())
            if on_stored is not None:
                on_stored(msg)
            turn = next(self._intake_tickets)
            # Tin xếp sau không giữ chỗ trong thứ tự ghi (tin thường đến sau không phải chờ nó), nhưng vẫn được theo dõi.
            # Tin thoại cũng vậy: phiên âm mất nhiều giây (F20).
            voice = bool(audio_refs)
            (self._intake_deferred if deferred or voice else self._intake_pending).add(turn)
            self.intake_queue.accepted.add(msg.msg_id)
            # Ghi chỉ mục cùng lần giữ khóa với lúc lưu tin (hợp đồng intake-gateway), nhưng chỉ khi mọi bước trên đã xong:
            # khóa của tin chưa nhận xong mà đã ghi thì lần gửi lại được báo "đã nhận" trong khi không ai xử lý tin
            if idem is not None:
                self.store.idempotency[idem] = (msg.msg_id, body_sha)
            item = IntakeItem(msg.msg_id, self.store.boot_id, turn, idem, deferred, voice=voice)
            if (
                not wait_for_first
            ):  # cùng lần giữ khóa với số thứ tự: tin sau không được chạy trước rồi chờ tin này
                self.intake_queue.push(item)
            return receipt, item

    def _issue_receipt(self, msg: RawMessage) -> IntakeReceipt:
        """(Dưới khóa kho) Cấp biên nhận cho tin vừa lưu."""
        receipt = IntakeReceipt(
            ticket_code=self._new_ticket(),
            msg_id=msg.msg_id,
            issued_at=max(self.now(), msg.received_at),
            received_at=msg.received_at,
        )
        self.intake_queue.record(receipt)
        return receipt

    def _receipt_for(self, msg_id: str) -> IntakeReceipt:
        """(Dưới khóa kho) Biên nhận của tin. Biên nhận chỉ sống trong phiên; sau khi khởi động lại (kho bền), mã phiếu
        lấy lại từ bản ghi ``MSG:RECEIVED`` của tin để người dân giữ đúng mã đã nhận. Tin chưa có bản ghi nào thì được
        cấp mã mới."""
        receipt = self.intake_queue.receipts.get(msg_id)
        if receipt is not None:
            return receipt
        msg = self.store.messages[msg_id]
        code = self._logged_ticket_codes().get(msg_id)
        if code is None:
            return self._issue_receipt(msg)
        receipt = IntakeReceipt(
            ticket_code=code, msg_id=msg_id, issued_at=msg.received_at, received_at=msg.received_at
        )
        self.intake_queue.record(receipt)
        incident_id = self.store.msg_to_incident.get(msg_id)
        if incident_id is not None and incident_id in self.store.incidents:
            primary = self.store.incidents[incident_id].ticket_code == code
            receipt = self.intake_queue.link(msg_id, incident_id, primary=primary)
        return receipt

    def _logged_ticket_codes(self) -> dict[str, str]:
        """msg_id → mã phiếu theo các bản ghi ``MSG:RECEIVED`` của chuỗi hiện tại; dựng một lần mỗi phiên."""
        if self._ticket_codes_from_ledger is None:
            self._ticket_codes_from_ledger = {
                e.payload["msg_id"]: e.payload["ticket_code"]
                for e in self.ledger
                if e.action == "MSG:RECEIVED" and "ticket_code" in e.payload
            }
        return self._ticket_codes_from_ledger

    def _process_intake(self, item: IntakeItem, *, queued: bool = False) -> IngestResult | None:
        """Chặng 2 và 3 cho một tin đã có biên nhận, kèm gốc vết "Tiếp nhận tin" khi bật truy vết (F25 T009).

        ``queued``: tin của tiến trình nền. Lỗi thì không ném ra mà hẹn thử lại, hết lượt thì vào hàng "Cần xử lý tay";
        trả ``None`` (F05 T022). Đường ``ingest`` vẫn ném lỗi cho bên gọi như cũ."""
        with self.tracing.span("Tiếp nhận tin", root=True) as span, collecting() as model_calls:
            waiting_since = time.perf_counter()
            with self.store.lock:
                if self.store.boot_id != item.boot_id:
                    if queued:
                        return None
                    raise IntakeSupersededError(INTAKE_SUPERSEDED_VI)
                msg = self.store.messages[item.msg_id]
                graph, pending, image_service = self.intake_graph, self._intake_pending, self.images
                self._trace_intake(span, msg, (time.perf_counter() - waiting_since) * 1000)
            result = self._run_intake(
                msg,
                item.idem,
                item.turn,
                pending,
                item.boot_id,
                graph,
                image_service,
                queued=item if queued else None,
            )
            if result is None:
                return None
            set_attrs(
                span,
                **{
                    "cuunan.incident_id": result.incident_id,
                    "cuunan.state": result.state,
                    "cuunan.priority": result.priority,
                    "cuunan.is_new": not result.merged,
                    **root_cost_attrs(model_calls),  # tổng chi phí của tin (AC-F25-06, AC-F25-07)
                },
            )
            return result

    def _trace_intake(self, span: Span | None, msg: RawMessage, lock_wait_ms: float) -> None:
        if span is None:
            return
        set_attrs(
            span,
            **{
                "cuunan.msg_id": msg.msg_id,
                "cuunan.channel": msg.channel.value,
                "cuunan.mode": self.mode.value,
                "cuunan.scenario_time": self.now().isoformat(),
                "cuunan.lock_wait_ms": lock_wait_ms,
            },
        )

    def _flag_flood(self, msg: RawMessage) -> bool:
        """(Dưới khóa kho) Cửa sổ trượt theo khóa liên lạc (F05 T022, AC-F05-10). Tin vượt ngưỡng mang cờ và được xử lý
        sau tin thường, trừ khi bộ quy tắc tính mạng thấy dấu hiệu nguy hiểm: tin đó đi tiếp ngay. Tin vẫn được lưu và
        đi qua đủ bộ quy tắc; cờ không bao giờ hạ mức hay bỏ tin. Trả ``True`` khi tin được xếp sau."""
        if msg.contact_ref is None:
            return False
        window = timedelta(seconds=self.settings.intake_flood_window_s)
        times = self._flood.setdefault(msg.contact_ref, deque())
        while times and times[0] <= msg.received_at - window:
            times.popleft()
        times.append(msg.received_at)
        if len(times) <= self.settings.intake_flood_max:
            return False
        # tin quá dài không đọc hết dưới khóa kho được: coi như có thể nguy hiểm, không xếp sau
        deferred = len(msg.text) <= self.settings.intake_extract_max_chars and not life_danger(msg.text)
        self.ledger.append(
            actor_kind=ActorKind.SYSTEM,
            actor_id="cong-tiep-nhan",
            action="MSG:FLAGGED_FLOOD",
            payload={
                "msg_id": msg.msg_id,
                "count": len(times),
                "window_s": self.settings.intake_flood_window_s,
                "deferred": deferred,
            },
            at=self.now(),
        )
        return deferred

    def _note_truncation(self, msg: RawMessage) -> None:
        """(Dưới khóa kho) Tin dài hơn ``intake_extract_max_chars``: bản lưu giữ nguyên văn, chỉ phần đầu vào trích
        xuất (``step_extract``); ghi ``MSG:TRUNCATED`` (F05 T016, AC-F05-09; F01 AC-F01-26)."""
        cap = self.voice.read_limit(msg.msg_id)
        if len(msg.text) > cap:
            self.ledger.append(
                actor_kind=ActorKind.SYSTEM,
                actor_id="cong-tiep-nhan",
                action="MSG:TRUNCATED",
                payload={"msg_id": msg.msg_id, "chars": len(msg.text), "kept": cap},
                at=self.now(),
            )

    def _run_intake(
        self,
        msg: RawMessage,
        idem: tuple[str, str] | None,
        turn: int,
        pending: set[int],
        boot: str,
        graph: Any,
        image_service: ImageService,
        *,
        queued: IntakeItem | None = None,
    ) -> IngestResult | None:
        """Chặng 2 và 3 của ``ingest`` cho một tin đã nằm trong kho (tin vừa nhận, hoặc tin dở dang của lần chạy trước).

        ``queued``: mục hàng đợi của tiến trình nền (F05 T022). Lỗi thì hẹn thử lại, lượt thử chạy tiếp từ điểm lưu của
        đồ thị để bước đã ghi không chạy lại; hết ``_MAX_INTAKE_ATTEMPTS`` lượt thì ghi ``MSG:PROCESS_FAILED`` và tin vào
        hàng "Cần xử lý tay". Khi đó trả ``None``."""
        msg_id = msg.msg_id
        config: RunnableConfig = {"configurable": {"thread_id": f"msg:{msg_id}"}}
        retry_scheduled = False
        try:
            saved = graph.get_state(config) if queued is not None and queued.attempts else None
            # Chặng 2, ngoài khóa: đồ thị chạy nút "extract" rồi dừng (interrupt_after).
            if saved is None or not saved.values:
                graph.invoke({"msg_id": msg_id}, config)
            elif saved.next == ("extract",):
                graph.invoke(None, config)
            with self._intake_turn:
                self._await_turn(turn, pending, boot)
                if self.store.boot_id != boot:
                    raise IntakeSupersededError(INTAKE_SUPERSEDED_VI)
                # Chặng 3, dưới khóa: đồ thị chạy tiếp fuse → triage → notify.
                if saved is not None and saved.next == ("fuse",) and msg_id not in self._extracted:
                    raise IntakeProcessingFailedError("không chạy lại bước gộp có thể đã ghi một phần")
                out = (
                    saved.values
                    if saved is not None and saved.values and not saved.next
                    else graph.invoke(None, config)
                )
                inc = self.incident(out["incident_id"])
                result = IngestResult(
                    msg_id=msg.msg_id,
                    incident_id=inc.incident_id,
                    ticket_code=self._receipt_for(msg.msg_id).ticket_code,  # mã phiếu của chính tin này (F05)
                    state=inc.state.value,
                    priority=inc.triage.category.value if inc.triage else None,
                    merged=not out.get("is_new", True),
                    image_ids=_image_ids(msg),
                )
                if idem is not None:
                    self.store.ingest_results[msg.msg_id] = result
        except Exception as exc:
            if queued is None:
                raise
            retry_scheduled = self._intake_failed(queued, exc, boot)
            return None
        finally:
            with self._intake_turn:
                # Lần đầu lỗi giữa chừng: gỡ khóa để lần gửi lại được xử lý như tin mới, không chờ mãi. Tin của tiến
                # trình nền giữ khóa: lần gửi lại nhận đúng biên nhận cũ trong lúc chờ thử lại hay chờ xử lý tay.
                if (
                    queued is None
                    and idem is not None
                    and msg.msg_id not in self.store.ingest_results
                    and self.store.idempotency.get(idem, ("",))[0] == msg.msg_id
                ):
                    del self.store.idempotency[idem]
                pending.discard(turn)
                self._intake_deferred.discard(turn)
                # Tin bị bỏ hoặc lỗi giữa chừng: không để kết quả trích xuất mồ côi (lượt thử lại còn cần nó).
                if not retry_scheduled:
                    self._extracted.pop(msg.msg_id, None)
                    self._judged.pop(msg.msg_id, None)
                self._intake_turn.notify_all()
        # Ngoài khóa kho: mô tả ảnh không chặn bàn trực, không đổi mức hay trạng thái đã trả về ở trên.
        if _image_ids(msg) and image_service is self.images:
            image_service.submit(result.msg_id, result.incident_id)
        # F11 US3 (T022): viết lý do xếp mức bằng mô hình chỉ ở ONLINE, ngoài khóa kho sau khi TRIAGE đã ghi.
        if self._rationale_writer is not None:
            self.enrich_rationale(result.incident_id)
        return result

    def _intake_failed(self, item: IntakeItem, exc: Exception, boot: str) -> bool:
        """Tin của tiến trình nền vừa lỗi: hẹn lượt thử kế tiếp (trả ``True``) hoặc, khi hết lượt, ghi
        ``MSG:PROCESS_FAILED`` chỉ với loại lỗi (chuỗi lỗi có thể chứa chữ trong tin) và đưa tin vào hàng "Cần xử lý
        tay"."""
        with self._intake_turn:
            if self.store.boot_id != boot:
                return False
            attempts = item.attempts + 1
            now = self.now()
            kind = type(exc).__name__
            if attempts < _MAX_INTAKE_ATTEMPTS:
                log.warning("tin %s lỗi ở lượt %d (%s), hẹn thử lại", item.msg_id, attempts, kind)
                self.intake_queue.schedule_retry(replace(item, attempts=attempts), now)
                return True
            log.error("tin %s lỗi sau %d lượt (%s): chuyển xử lý tay", item.msg_id, attempts, kind)
            # Trước khi ghi nhật ký: nhật ký hỏng thì người trực vẫn phải thấy tin
            self.intake_queue.failed[item.msg_id] = IntakeFailure(now, kind, attempts)
            self.ledger.append(
                actor_kind=ActorKind.SYSTEM,
                actor_id="cong-tiep-nhan",
                action="MSG:PROCESS_FAILED",
                payload={"msg_id": item.msg_id, "error_type": kind, "attempts": attempts},
                at=now,
            )
            return False

    def resume_interrupted(self) -> int:
        """Làm nốt việc mà lần chạy trước bỏ dở, theo thứ tự nhận tin (F03 FR-009); trả số tin đã xử lý.

        Tin đã lưu mà chưa có sự vụ (tiến trình tắt lúc mô hình đang đọc) chạy lại từ bước trích xuất: bước đó không có
        tác dụng phụ. Tin nào vẫn lỗi thì vào hàng "Cần người xem", không bị bỏ im lặng. Ảnh chưa mô tả được xếp lại.
        Gọi ngoài khóa kho, từ luồng nền của ứng dụng: lời gọi mô hình có thể lâu.
        """
        with self.store.lock:
            boot, graph, pending = self.store.boot_id, self.intake_graph, self._intake_pending
            image_service = self.images
            # Tin nhận trong phiên này đang nằm ở hàng chờ hoặc đang xử lý: không chạy hai lần. Không xét theo biên nhận: người
            # gửi bấm gửi lại một tin dở thì tin có biên nhận mà không ở hàng nào.
            waiting = [
                m
                for m in self.store.messages.values()
                if m.msg_id not in self.store.msg_to_incident and m.msg_id not in self.intake_queue.accepted
            ]
            waiting.sort(
                key=lambda m: bool(voice_refs(m))
            )  # F20: tin thoại sau cùng, tin mới không phải chờ chúng
            jobs = [(msg, next(self._intake_tickets)) for msg in waiting]
            pending.update(turn for msg, turn in jobs if not voice_refs(msg))
            keys = {first[0]: key for key, first in self.store.idempotency.items()}
        done = 0
        for i, (msg, turn) in enumerate(jobs):
            if self._closing.is_set():
                with self._intake_turn:  # tắt giữa chừng: các tin còn lại chờ lần khởi động sau
                    pending.difference_update(t for _, t in jobs[i:])
                    self._intake_turn.notify_all()
                break
            self.checkpointer.delete_thread(f"msg:{msg.msg_id}")
            try:
                self._run_intake(msg, keys.get(msg.msg_id), turn, pending, boot, graph, image_service)
                with self.store.lock:
                    self.needs_review.settle_lost(msg.msg_id)
                done += 1
            except IntakeSupersededError:
                return done  # dữ liệu demo vừa được làm mới: các tin này không còn
            except Exception:
                log.exception("chạy lại tin dở dang %s lỗi", msg.msg_id)
                with self.store.lock:
                    if self.store.boot_id == boot:
                        self.needs_review.flag_lost(msg.msg_id)
        if not self._closing.is_set() and image_service is self.images:
            image_service.resume()
        return done

    def _await_first_result(self, idem: tuple[str, str]) -> IngestResult | None:
        """(Đang giữ khóa kho) Chờ lần nhận đầu của cặp (kênh, khóa) xử lý xong và trả kết quả của nó.

        Trả ``None`` khi lần đầu đã lỗi và khóa được gỡ: bên gọi xử lý tin như tin mới. Dữ liệu demo được làm mới
        trong lúc chờ: ``IntakeSupersededError`` như mọi tin đang xử lý dở.
        """
        first_id, boot = self.store.idempotency[idem][0], self.store.boot_id

        def settled() -> bool:
            return (
                first_id in self.store.ingest_results
                or first_id in self.intake_queue.failed
                or self.store.idempotency.get(idem, ("",))[0] != first_id
                or self.store.boot_id != boot
            )

        with self._intake_turn:
            if not self._intake_turn.wait_for(settled, _ORDER_WAIT_LLM_CALLS * self.settings.llm_timeout_s):
                raise TimeoutError(f"tin cùng khóa idempotency trên kênh {idem[0]} vẫn đang xử lý")
            if self.store.boot_id != boot:
                raise IntakeSupersededError(INTAKE_SUPERSEDED_VI)
            if first_id in self.intake_queue.failed:
                raise IntakeProcessingFailedError("tin cần xử lý tay")
            return self.store.ingest_results.get(first_id)

    def _await_turn(self, turn: int, pending: set[int], boot: str) -> None:
        """Chờ (đang giữ ``_intake_turn``) tới khi mọi tin nhận trước ``turn`` đã ghi xong, hoặc dữ liệu được làm mới.

        Lúc chờ, khóa kho được nhả. Quá ``_ORDER_WAIT_LLM_CALLS`` lần ``llm_timeout_s`` thì thôi chờ, ghi cảnh báo, và
        các tin đến sau cũng không chờ những tin trễ đó nữa (chúng ghi khi xong, không theo thứ tự).
        """

        def my_turn() -> bool:
            return self.store.boot_id != boot or turn not in pending or min(pending) == turn

        limit = _ORDER_WAIT_LLM_CALLS * self.settings.llm_timeout_s
        if not self._intake_turn.wait_for(my_turn, limit):
            late = sorted(t for t in pending if t < turn)
            pending.difference_update(late)
            log.warning(
                "bỏ thứ tự nhận tin: tin số %d ghi trước các tin số %s nhận trước nó, vì chúng trích xuất quá %.1f s",
                turn,
                late,
                limit,
            )

    DISPATCHING = frozenset({S.PROPOSED, S.ASSIGNED, S.EN_ROUTE, S.BLOCKED, S.ESCALATED})

    @staticmethod
    def own_evidence(report_id: str) -> Callable[[EvidenceItem], bool]:
        """Bằng chứng sinh riêng từ một tin (``_evidence_of_report``)."""
        return lambda e: _evidence_of_report(e, report_id)

    # ------------------------------------------------------------------ thân các nút đồ thị tiếp nhận
    def step_extract(self, msg_id: str) -> dict[str, Any]:
        """Chạy NGOÀI khóa kho: quy tắc, rồi LLM tới ``llm_timeout_s``. Không sửa kho, không ghi nhật ký quyết định
        của tin (chỉ POL-003 ghi phán quyết khi gọi LLM đám mây; nhật ký có khóa riêng). Ngoại lệ: tin thoại được phiên
        âm trước, ``voice.transcribe`` ghi bản phiên âm dưới khóa rồi nhả (F20).

        Kết quả chờ ở ``_extracted`` để ``step_fuse`` ghi dưới khóa. Tin đã mất vì dữ liệu demo vừa được làm mới thì
        không trích xuất nữa; ``ingest`` bỏ nó.
        """
        self.voice.transcribe(msg_id)
        msg = self.store.messages.get(msg_id)
        if msg is None:
            return {}
        # Chỉ truyền rules_only khi dừng, để lời gọi lúc chạy bình thường không đổi (kiểm thử vẫn thay được ``extract``)
        stopped = self.automation.stopped
        rules_only = stopped or self.voice.nothing_to_read(msg)
        full_text = msg.text
        if (said := citizen_words(msg)) != full_text:
            msg = msg.model_copy(update={"text": said})
        cap = self.voice.read_limit(msg_id)  # tin dài: chỉ phần đầu vào trích xuất (F05 AC-F05-09)
        if len(msg.text) > cap:
            msg = msg.model_copy(update={"text": msg.text[:cap]})
        if rules_only:
            outcome = self.extraction.extract(msg, rules_only=True)
        elif self.voice.stays_here(msg_id):  # F20 FR-017
            outcome = self.extraction.extract(msg, local_only=True)
        else:
            outcome = self.extraction.extract(msg)
        self._extracted[msg_id] = self.voice.cap(msg_id, outcome)
        if self.dedup.semantic is not None:
            self.dedup.semantic.prepare(full_text)  # vector tính ở đây, ngoài khóa; ``decide`` chỉ đọc bộ đệm
        if not stopped:
            self._judge_border_pair(msg_id, outcome.request)
        return {"source": outcome.request.source.value}

    def _judge_border_pair(self, msg_id: str, req: ExtractedRequest) -> None:
        """Hỏi mô hình về cặp vùng biên khớp nhất của tin mới, trước khi gộp và NGOÀI khóa kho (F09 T044).

        Chạy trước khi có sự vụ mới nên mô hình không bao giờ phải đóng một sự vụ: "cùng hộ" thì tin đi thẳng vào sự vụ
        cũ. ``step_fuse`` quyết lại từ đầu dưới khóa; kết luận chỉ được dùng nếu cặp vẫn còn ở vùng biên lúc đó.
        """
        writer = self._pair_writer
        if self.settings.dedup_adjudication == "tat" or writer is None or self.mode == OperatingMode.OFFLINE:
            return
        with self.store.lock:
            msg = self.store.messages.get(msg_id)
            if msg is None or msg_id in self.store.msg_to_incident:
                return  # dữ liệu demo vừa làm mới, hoặc chạy lại một tin đã có sự vụ (F03 T022)
            text = msg.text
            decision = self.dedup.decide(req, text, self._merge_candidates(msg_id), msg.address_hint)
            pairs = [c for c in decision.candidates if c.adjudicable] if decision.kind == MatchKind.CO else []
            if not pairs:
                return
            best = max(pairs, key=lambda c: c.score)
            known = [
                m for r in self.incident(best.incident_id).report_ids if (m := self.store.messages.get(r))
            ]
        if writer.cloud:  # F20 FR-017: bản phiên âm không đánh dấu tổng hợp không ra khỏi máy
            known = [] if self.voice.stays_here(msg_id) else known
            known = [m for m in known if not self.voice.stays_here(m.msg_id)]
        if not known:
            return
        words = tokens(text)
        other = max(known, key=lambda m: jaccard(words, tokens(m.text)))
        result = adjudicate_pair(
            other.text,
            text,
            writer=writer,
            mode=self.mode,
            cloud_check=self._cloud_pair_check,
            cache=self._pair_cache,
            timeout_s=ADJUDICATE_TIMEOUT_S,
        )
        self._judged[msg_id] = _Judged(best.incident_id, other.msg_id, result)

    def _cloud_pair_check(self, text: str) -> str | None:
        """POL-003 trước khi gửi một cặp tin tới mô hình ngoài máy (F09 T044)."""
        decision = self.policy.check(
            ProposedAction(
                action="GOI_LLM_DAM_MAY",
                actor_kind=ActorKind.SYSTEM,
                actor_id="hop-nhat",
                payload={"text": text},
            )
        )
        return None if decision.allowed else ("; ".join(decision.reasons_vi) or decision.verdict.value)

    def _apply_judgement(self, decision: MatchDecision, judged: _Judged | None) -> MatchDecision:
        """Ghép kết luận của mô hình vào quyết định vừa tính lại dưới khóa, chỉ dưới dạng gợi ý.

        Mô hình không bao giờ đổi cờ thành gộp (Vai A quyết ngày 23/12/2026, F09 research Q2): ý kiến của mô hình (chỉ mã
        lý do, không trích văn bản) vào lý do cờ để người trực quyết.
        """
        pair = next(
            (
                c
                for c in decision.candidates
                if judged is not None and c.adjudicable and c.incident_id == judged.incident_id
            ),
            None,
        )
        if judged is None or pair is None or decision.kind != MatchKind.CO:
            return decision
        if judged.report_id not in self.incident(judged.incident_id).report_ids:
            return decision  # tin được trích dẫn vừa bị tách sang sự vụ khác
        verdict = judged.result.verdict
        rest = tuple(c for c in decision.candidates if c is not pair)
        if verdict is not None:
            opinion = {
                SameHousehold.CO: Reason(
                    "mô hình gợi ý cùng hộ, chờ người trực quyết", ReasonCode.MO_HINH_CUNG_HO
                ),
                SameHousehold.KHONG: Reason("mô hình cho là không cùng hộ", ReasonCode.MO_HINH_KHAC_HO),
                SameHousehold.KHONG_CHAC: Reason(
                    "mô hình không chắc có cùng hộ", ReasonCode.MO_HINH_KHONG_CHAC
                ),
            }[verdict.same_household]
        elif judged.result.fault is not None:
            fault = FAULT_VI.get(judged.result.fault, judged.result.fault)
            opinion = Reason(f"mô hình không phân xử được: {fault}", ReasonCode.MO_HINH_LOI)
        else:
            return decision
        noted = replace(pair, reasons=(*pair.reasons, opinion))
        return replace(decision, candidates=(noted, *rest))

    def _open_incidents(self) -> list[Incident]:
        return [i for i in self.store.incidents.values() if i.state != S.RESOLVED]

    def _merge_candidates(self, msg_id: str) -> list[Incident]:
        """Sự vụ đang mở mà tin này có thể thuộc về: trừ sự vụ của hộ khác khi tin là câu trả lời điểm danh."""
        others = self.checkin.incidents_of_other_homes(msg_id)
        return [i for i in self._open_incidents() if i.incident_id not in others]

    def _record_extraction(self, msg_id: str) -> ExtractedRequest:
        """Đầu chặng ghi (dưới khóa): nhận kết quả của ``step_extract`` và ghi ``EXTRACT`` vào nhật ký."""
        outcome = self._extracted.pop(msg_id)
        provenance: dict[str, Origin] = dict(outcome.provenance)
        # F32 R-05: câu trả lời điểm danh của một hộ: điền trường còn trống từ sổ hộ, trước khi ghi EXTRACT
        req = self.checkin.apply_household_hint(msg_id, outcome.request, provenance)
        for attempt, fault in outcome.rejected:  # AC-F03-08: mỗi lần validator loại một đầu ra, chỉ ghi mã
            self.ledger.append(
                actor_kind=ActorKind.SYSTEM,
                actor_id="validator",
                action="EXTRACT:LOAI",
                payload={"msg_id": msg_id, "reason": fault, "attempt": attempt},
                at=self.now(),
            )
        if outcome.review_reason is not None:
            self.needs_review.note(msg_id, outcome.review_reason, min(outcome.attempts - 1, 2))
        self._requests[msg_id] = req
        self._provenance[msg_id] = provenance
        self._model_only[msg_id] = outcome.model_only  # ghi cả khi rỗng: chạy lại thì thay kết quả cũ
        self.voice.flag_unsure(msg_id, req)  # F20 T031
        self.ledger.append(
            actor_kind=ActorKind.MODEL if req.source.value != "rules" else ActorKind.SYSTEM,
            actor_id="intake",
            action="EXTRACT",
            payload={
                "msg_id": msg_id,
                "source": req.source.value,
                "confidence": req.extraction_confidence,
                "missing": req.missing_fields,
                "llm_error": outcome.llm_error,
                "escalated": outcome.escalated,
                "attempts": outcome.attempts,  # F07 T041: số lần gọi mô hình, gồm cả các lượt thử lại
                "needs_review": outcome.needs_review,
                # F08: tin nêu một xã mà tọa độ ở xa xã đó; câu đầy đủ nằm ở sự vụ, nhật ký chỉ ghi cờ
                **({"location_doubt": True} if req.location.doubt_vi else {}),
                # F07 T018: tên trường mà mô hình và quy tắc bất đồng (chỉ tên trường, không có văn bản tin)
                "disagreements": list(outcome.disagreements),
                "mode": outcome.mode,  # chế độ đã dùng cho tin này (F19 T016)
                # F19 T024: đường trích xuất ở DEGRADED (đám mây nhỏ, cục bộ, quy tắc); chế độ khác không có khóa này
                **({"route": outcome.route} if outcome.route else {}),
                # F07 T044, T046: nguồn từng trường, giá trị chỉ do mô hình, và đoạn địa chỉ bị bỏ (chỉ mã, không văn bản)
                "provenance": provenance,
                "model_only": list(outcome.model_only),
                "address_hint_dropped": outcome.address_hint_dropped,
                **({"capped_by_transcript": True} if outcome.capped_by_transcript else {}),  # F20 AC-F20-11
                **({"reread_fields": unsure} if (unsure := self.voice.unsure_fields(msg_id)) else {}),
                "normaliser_version": NORMALISER_VERSION,  # F06 T035: bộ chuẩn hóa tiếng Việt đã dùng
            },
            model_version=req.model_version,
            at=self.now(),
        )
        return req

    def step_fuse(self, msg_id: str) -> dict[str, Any]:
        req = self._record_extraction(msg_id)
        judged = self._judged.pop(msg_id, None)
        msg, now = self.store.messages[msg_id], self.now()
        # F10 GĐ1: dấu vân tay để tin trùng chữ tính một người quan sát
        req = req.model_copy(update={"text_fingerprint": text_fingerprint(msg.text)})
        # F21 T024: ảnh được chuyển tiếp qua nhiều số không phải nhiều người tận mắt thấy
        req = req.model_copy(update={"image_origins": self.images.origin_keys(msg_id)})
        # F10: người gửi tự khai là người thân trên form thì tính gián tiếp, trừ khi lời nhắn nói chính họ gặp nạn
        if msg.sender_kind == SenderKind.NGUOI_THAN and req.reporter_is_victim is not True:
            req = req.model_copy(update={"sender_kind": SenderKind.NGUOI_THAN})
        if (
            known := self.store.msg_to_incident.get(msg_id)
        ) is not None:  # F03 T022: chạy lại một tin đã có sự vụ
            inc = self.incident(known)
            req = self._one_wording(inc, req)
            self.needs_review.replace_report(inc, req, now)
            if inc.state == S.NEED_INFO:
                self._after_new_info(inc, req)
            return {"incident_id": inc.incident_id, "is_new": False}
        candidates = self._merge_candidates(msg_id)
        # Câu trả lời chỉ nêu thôn: tra thôn đó trong xã mà sự vụ của cùng số đã biết (F08 FR-010)
        placed = place_in_known_commune(req, msg.text, candidates, self.resolver)
        decision = self.dedup.decide(placed, msg.text, candidates, msg.address_hint)
        decision = self._apply_judgement(decision, judged)
        match = decision.target if decision.kind == MatchKind.GOP else None
        if match is not None:
            req = placed
        if match is not None:
            inc = self.incident(match.incident_id)
            located_before = inc.location
            req = self._one_wording(inc, req)
            merge_into(inc, req, now)
            if inc.location is not located_before:  # tin gộp mang vị trí tốt hơn (F10 T034)
                refresh_zone_evidence(inc, self.flood, now, f"vị trí tốt hơn từ tin {req.report_id}")
            self._merge_reasons[msg_id] = tuple(str(r) for r in match.reasons)
            self.ledger.append(
                actor_kind=ActorKind.SYSTEM,  # gộp tự động chỉ do quy tắc; mô hình chỉ gợi ý (F09 Q2)
                actor_id="hop-nhat",
                action="MERGE",
                incident_id=inc.incident_id,
                payload={"msg_id": msg_id, "score": match.score, "reasons": ledger_codes(match.reasons)},
                at=now,
            )
            self._flag_sources(inc, req, now)  # trước khi xếp lại, để C tính theo nhãn mới
            self._after_new_info(inc, req)
            is_new = False
        else:
            inc = new_incident(req)  # ở RECEIVED; các bước sau đều qua transition() và có bản ghi (I7)
            inc.ticket_code = self._receipt_for(msg_id).ticket_code  # mã phiếu đã cấp lúc nhận tin (F05)
            self.store.incidents[inc.incident_id] = inc
            self._walk(inc, [S.NORMALISED], SYSTEM, "đã chuẩn hóa và trích xuất")
            if (why := _needs_place(req.location)) is not None:
                self._walk(inc, [S.NEED_INFO], SYSTEM, why)
            else:
                self._walk(inc, [S.CLUSTERED, S.UNCONFIRMED], SYSTEM, "sự vụ mới, chưa xác minh")
            self._flag_sources(inc, req, now)
            is_new = True
        self.dedup.remember(inc.incident_id, msg.text, msg.address_hint)
        # F32 AC-F32-13: câu "Cần giúp" của một hộ đã có sự vụ mở khác thì gắn thêm cờ "cùng hộ"
        flags = (*decision.candidates, *self.checkin.household_flags(msg_id, inc.incident_id))
        self._flag_duplicates(inc, flags, msg_id, now)
        self.store.msg_to_incident[msg_id] = inc.incident_id
        # Mỗi tin một mã phiếu (F05): mã của tin gộp vào sự vụ có sẵn cũng tra ra sự vụ đó
        self._receipt_for(msg_id)
        receipt = self.intake_queue.link(msg_id, inc.incident_id, primary=is_new)
        self.store.tickets[receipt.ticket_code] = inc.incident_id
        if (closed := followed_ticket(msg.source_ref)) is not None:
            # Người dân chỉ biết mã cũ: từ nay mã đó tra ra sự vụ mới, câu trả lời sau cũng tới sự vụ mới
            self.store.tickets[closed] = inc.incident_id
        if (safe_at := self._early_safe.pop(msg_id, None)) is not None:
            self._citizen_safe_at.setdefault(inc.incident_id, safe_at)
        inc.evidence = [*inc.evidence, *evidence_for_report(inc, req, self.flood, now)]
        self.checkin.link_incident(
            msg_id, inc.incident_id
        )  # F32 R-05: tin từ câu trả lời điểm danh gắn theo mã hộ
        self.households.auto_link(inc.incident_id)  # F38 R-04: chỉ gắn khi đúng một hộ trong bán kính
        return {"incident_id": inc.incident_id, "is_new": is_new}

    def _card(self, card_id: str) -> TaskCard:
        card = self.store.cards.get(card_id)
        if card is None:
            raise NotFoundError(f"không có thẻ nhiệm vụ {card_id}")
        return card

    def _team_of(self, actor: Actor) -> str | None:
        """Đội của đội trưởng theo tài khoản đăng nhập; ``None`` ở chế độ demo, nơi đội là do người gọi tự khai."""
        scope = self.scope_of(actor) if self.scope_of is not None else None
        return scope.team_id if scope is not None else None

    def _deny_card(
        self, op: str, actor: Actor, card: TaskCard | None, why: str, *, incident_id: str | None = None
    ) -> None:
        """Đúng vai mà sai đội, hoặc thẻ không còn hiệu lực: một ``AUTH:TU_CHOI`` cùng dạng với nút "Đã kiểm tra"."""
        self.ledger.append(
            actor_kind=actor.kind,
            actor_id=actor.actor_id,
            action=DENIAL_ACTION,
            incident_id=card.incident_id if card is not None else incident_id,
            payload={
                "op": op,
                "role": actor.role.value if actor.role else None,
                "required_roles": [r.value for r in PERMISSIONS[op].roles],
                "reason": "pham_vi_doi",
                "chi_tiet": why,
                **({"card_id": card.card_id} if card is not None else {}),
            },
            at=self.now(),
        )

    def team_cards(self, team_id: str, actor: Actor, *, include_revoked: bool = False) -> list[TaskCard]:
        """F15 T007: thẻ hiệu lực của một đội, mới nhất trước; vai đã xét ở điểm vào.

        Đội trưởng chỉ xem được đội của mình. Bàn trực xem mọi đội, trong xã của tài khoản. Thẻ thu hồi trong 24 giờ
        [Mục tiêu] trả kèm khi được hỏi, để đội cũ biết nhiệm vụ đã chuyển; với đội trưởng thì đã lược dữ liệu của hộ.
        """
        with self.store.lock:
            own = self._team_of(actor)
            if own is not None and own != team_id:
                self._deny_card("card.read", actor, None, "sai_doi")
                raise TeamActionError(
                    "TEAM:KHONG_DUNG_DOI", "Thẻ này của đội khác. Liên hệ bàn trực nếu cần.", 403
                )
            if team_id not in self.store.teams:
                raise NotFoundError(f"không có đội {team_id}")
            since = self.now() - _REVOKED_CARD_SHOWN
            leader = actor.role == Role.DOI_TRUONG
            rows: list[TaskCard] = []
            for card in self.store.cards.values():
                if card.team_id != team_id:
                    continue
                if card.status == "hieu_luc":
                    if self.sees(actor, card.incident_id):
                        rows.append(card)
                elif include_revoked and card.updated_at >= since:
                    if leader:
                        rows.append(revoked_notice(card))
                    elif self.sees(actor, card.incident_id):
                        rows.append(card)
            return sorted(rows, key=lambda c: c.created_at, reverse=True)

    def card_contact(self, card_id: str, actor: Actor) -> dict[str, Any]:
        """F15 T018 (AC-F15-03, AC-F15-12): số của người báo cho bàn trực và đội trưởng của đội đang được giao.

        Đội trưởng phải đăng nhập, đúng đội cầm thẻ, và sự vụ còn ở ``ASSIGNED`` hoặc ``EN_ROUTE``. Mỗi lần xem ghi một
        ``CONTACT:XEM`` trước khi trả số; bản ghi chỉ mang mã thẻ và mã tin, vì nhật ký không xóa được (F02 quy tắc 2).
        """
        op = "card.contact"
        with self.store.lock:
            self.check_role(op, actor, None)
            card = self._card(card_id)
            inc = self.incident(card.incident_id)
            if actor.role == Role.DOI_TRUONG:
                own = self._team_of(actor)
                on_task = card.status == "hieu_luc" and inc.assigned_team_id == card.team_id
                refusal: tuple[str, str] | None = None
                if own is None:
                    refusal = (
                        "can_dang_nhap",
                        "Cần đăng nhập bằng tài khoản của đội để xem số. Gọi qua bàn trực.",
                    )
                elif own != card.team_id:
                    refusal = "sai_doi", "Nhiệm vụ này đã giao cho đội khác. Liên hệ bàn trực nếu cần."
                elif not on_task or inc.state not in {S.ASSIGNED, S.EN_ROUTE}:
                    refusal = "the_thu_hoi", _TEAM_ACTION_ENDED
                if refusal is not None:
                    self._deny_card(op, actor, card, refusal[0])
                    raise TeamActionError("CONTACT:" + refusal[0].upper(), refusal[1], 403)
            else:
                self.check_scope(op, actor, inc.incident_id)
            found = self._callable_report(inc)
            if found is None:
                raise TeamActionError(
                    "CONTACT:KHONG_CO_SO", "Người báo không để lại số. Gọi bàn trực để được hỗ trợ.", 404
                )
            report, phone = found
            now = self.now()
            self.ledger.append(
                actor_kind=actor.kind,
                actor_id=actor.actor_id,
                action="CONTACT:XEM",
                incident_id=inc.incident_id,
                payload={"card_id": card_id, "report_id": report.report_id},
                at=now,
            )
            return {
                "card_id": card_id,
                "phone": phone,
                "sender_kind": report.sender_kind,
                "valid_until": now + _CONTACT_VALID,
            }

    def _callable_report(self, inc: Incident) -> tuple[ExtractedRequest, str] | None:
        """Tin có số gọi được: của chính người gặp nạn trước, rồi tới tin mới nhất. Khóa của bộ nối Zalo không phải số."""
        found: list[tuple[ExtractedRequest, str]] = []
        for r in inc.requests:
            phone = self.vault.reveal(r.contact_ref) if r.contact_ref is not None else None
            if phone is not None and looks_like_phone(phone):
                found.append((r, phone))
        return max(
            found, key=lambda x: (x[0].sender_kind == SenderKind.NAN_NHAN, x[0].received_at), default=None
        )

    def card_households(self, card_id: str, team_id: str, actor: Actor) -> list[dict[str, Any]]:
        """F15 T028: hộ trong phạm vi thẻ (theo liên kết hộ của F38), chỉ cho đội trưởng của đội cầm thẻ."""
        with self.store.lock:
            self.check_role("household.mark_checked", actor, None, "xem hộ trên thẻ nhiệm vụ")
            card = self._card(card_id)
            # Đội xét theo tài khoản: ``team_id`` là người gọi tự gửi
            self.check_scope("household.mark_checked", actor, card.incident_id)
            if card.team_id != (self._team_of(actor) or team_id):
                self._deny_card("household.mark_checked", actor, card, "sai_doi")
                raise TeamActionError(
                    "TEAM:KHONG_DUNG_DOI", "Thẻ này của đội khác. Liên hệ bàn trực nếu cần.", 403
                )
            return self.households.card_scope(card.incident_id)

    def mark_household_from_card(
        self, card_id: str, household_id: str, team_id: str, actor: Actor
    ) -> HouseholdStatus:
        """Nút "Đã kiểm tra" từng nhà trên thẻ (F15 T028, AC-F15-18, AC-F15-19): gọi dịch vụ sổ hộ của F38, không tự ghi
        sổ. Thẻ đã thu hồi hay của đội khác thì bị từ chối như đội khác (contracts/check-incident.md đường B)."""
        with self.store.lock:
            card = self._card(card_id)
            return self.households.mark_checked_by_team(
                household_id,
                card.incident_id,
                self._team_of(actor) or team_id,
                actor,
                card_team_id=card.team_id,
                card_revoked=card.status == "thu_hoi",
            )

    def create_check_incident(self, household_id: str, actor: Actor, note: str = "") -> tuple[str, bool]:
        """Nút "Đi kiểm tra" một hộ (F38 US3, R-03, contracts/check-incident.md): tạo một sự vụ kiểm tra, trả (mã, mới tạo?).

        Yêu cầu dựng từ dữ kiện của hộ (vị trí nhà, người yếu thế, số người, "mất liên lạc"), không qua mô hình và không
        qua gộp trùng; sự vụ đi đúng ``RECEIVED → NORMALISED → CLUSTERED → UNCONFIRMED`` rồi bộ quy tắc F11 xếp mức như
        mọi sự vụ. Không gửi tin cho người dân (không có khóa liên lạc), không tạo đề xuất điều động: điều động đi theo F14
        và chỉ có lệnh khi người chỉ huy duyệt. Hộ đã có sự vụ kiểm tra đang mở thì trả sự vụ đó (AC-F38-12).
        """
        with self.store.lock:
            self.check_role("household.check", actor, None, "đi kiểm tra hộ")
            hh = self.households
            household = hh.household(household_id)
            self.check_household_scope("household.check", actor, household_id, household.commune_code)
            open_id = hh.open_check_incident(household_id)
            if open_id is not None:
                return open_id, False
            now = self.now()
            state = hh.current_state(household_id, now)
            lat, lon = household.lat, household.lon
            in_flood = lat is not None and lon is not None and self.flood.zone_at(lat, lon) is not None
            req = ExtractedRequest(
                report_id=new_id("kiem-tra"),
                channel=Channel.RA_SOAT,  # F38 Q3, Vai A duyệt 22/12/2026; bảng liên kết vẫn trỏ sự vụ về hộ
                received_at=now,
                people_count=household.members,
                vulnerable=list(household.vulnerable),
                hazards=[Hazard.NUOC_DANG] if in_flood else [Hazard.KHAC],
                contact_lost=state == HouseholdState.MAT_LIEN_LAC,
                contact_ref=None,
                location=self.checkin.house_location(household),
                extraction_confidence=1.0,
                source=ResultSource.RULES,
                model_version="so-ho-f38",
            )

            def attach(iid: str) -> None:
                hh.link(household_id, iid, "kiem_tra", actor.actor_id, actor_kind=actor.kind)

            return self._open_check(req, actor, household_id, note, attach, "sự vụ kiểm tra hộ"), True

    def create_area_check(self, value: str, actor: Actor, note: str = "") -> tuple[str, bool]:
        """Nút "Đề nghị khảo sát vùng" trên một ô im lặng (F38 AC-F38-19): sự vụ kiểm tra ở tâm ô, độ phân giải cấp vùng.

        Đi đúng đường của sự vụ kiểm tra hộ (``_open_check``). Không có hộ, người hay "mất liên lạc" nào được giả định: bộ
        quy tắc xếp mức theo những gì có (ô trong vùng ngập). Ô đã có sự vụ khảo sát đang mở thì trả sự vụ đó.
        """
        with self.store.lock:
            self.check_role("household.check", actor, None, "đề nghị khảo sát vùng")
            cell = parse_cell_id(value)
            if cell is None or not self.silence.has_cell(value):
                raise NotFoundError(f"không có ô {value} trong lớp số nhà")
            lat, lon = cell_center(cell)
            commune = self.resolver.area.commune_at(lat, lon)
            self.check_commune_scope(
                "household.check",
                actor,
                commune.code if commune else None,
                {"cell": value},
                OUT_OF_SCOPE_CELL_VI,
            )
            open_id = self.silence.open_check(value)
            if open_id is not None:
                return open_id, False
            now = self.now()
            loc = Location(
                raw_text=f"Ô lưới {value} (khảo sát vùng im lặng)",
                lat=lat,
                lon=lon,
                plus_code=pluscode.encode(lat, lon),
                commune_code=commune.code if commune else None,
                commune_name=commune.name if commune else None,
                province_name=commune.province if commune else None,
                # F38 Q7, Vai A duyệt 22/12/2026: cấp thôn/tổ, không thêm mức "vùng" vào lõi miền
                resolution=LocationResolution.THON_TO,
                confidence=0.5,
                uncertainty_m=142.0,  # nửa đường chéo ô 200 m
                in_area=self.resolver.area.contains(lat, lon),
            )
            req = ExtractedRequest(
                report_id=new_id("khao-sat"),
                channel=Channel.RA_SOAT,  # như sự vụ kiểm tra hộ
                received_at=now,
                hazards=[Hazard.NUOC_DANG] if self.silence.in_flood(value) else [Hazard.KHAC],
                contact_ref=None,
                location=loc,
                extraction_confidence=1.0,
                source=ResultSource.RULES,
                model_version="so-ho-f38",
            )

            def attach(iid: str) -> None:
                self.silence.record_check(value, iid)

            return self._open_check(req, actor, value, note, attach, "khảo sát vùng im lặng"), True

    def _open_check(
        self,
        req: ExtractedRequest,
        actor: Actor,
        target: str,
        note: str,
        attach: Callable[[str], None],
        what: str,
    ) -> str:
        """Đường tạo chung của sự vụ kiểm tra (contracts/check-incident.md bước 4–7). Gọi dưới khóa kho."""
        now = req.received_at
        inc = new_incident(req)
        inc.ticket_code = self._new_ticket()
        self.store.incidents[inc.incident_id] = inc
        self.store.tickets[inc.ticket_code] = inc.incident_id
        # Các bước tiếp nhận là của hệ thống (bảng tác nhân); người yêu cầu nằm ở HOUSEHOLD:CHECK_REQUESTED
        self._walk(inc, [S.NORMALISED], SYSTEM, f"{what} từ hàng rà soát")
        if (why := _needs_place(req.location)) is not None:
            self._walk(inc, [S.NEED_INFO], SYSTEM, why)
        else:
            self._walk(inc, [S.CLUSTERED, S.UNCONFIRMED], SYSTEM, f"{what}, chưa xác minh")
        inc.evidence = [*inc.evidence, *evidence_for_report(inc, req, self.flood, now)]
        self.ledger.append(
            actor_kind=actor.kind,
            actor_id=actor.actor_id,
            action="HOUSEHOLD:CHECK_REQUESTED",
            incident_id=inc.incident_id,
            payload={"target": target, "incident_id": inc.incident_id, "note": note},
            at=now,
        )
        attach(inc.incident_id)
        if inc.state == S.UNCONFIRMED:
            self._retriage(inc)
        self._emit(inc)
        return inc.incident_id

    def _flag_duplicates(
        self, inc: Incident, candidates: tuple[FlagCandidate, ...], msg_id: str, now: datetime
    ) -> None:
        """Cờ "có thể trùng" hai chiều (F09 T017): mỗi cặp một bản ghi DEDUP_FLAG, chỉ một lần cho mỗi cặp.

        Cờ chỉ để người trực xem: không đổi mức, trạng thái hay đội của sự vụ nào (AC-F09-14).
        """
        for cand in candidates:
            other = self.store.incidents.get(cand.incident_id)
            if other is None or other is inc or other.state == S.RESOLVED:
                continue
            if any(c.incident_id == other.incident_id for c in inc.possible_duplicates):
                continue  # cặp đã có cờ: không gắn lại, không ghi lại
            if not self.dedup.pair_allowed(inc.incident_id, other.incident_id):
                continue  # cặp đã được người tách (AC-F09-16)
            common = {"score": round(cand.score, 4), "kind": cand.kind.value}
            shown = [str(r) for r in cand.reasons]
            inc.possible_duplicates = [
                *inc.possible_duplicates,
                DuplicateCandidate(
                    incident_id=other.incident_id,
                    ticket_code=other.ticket_code,
                    msg_id=msg_id,
                    flagged_at=now,
                    reasons=shown,
                    **common,
                ),
            ]
            other.possible_duplicates = [
                *other.possible_duplicates,
                DuplicateCandidate(
                    incident_id=inc.incident_id,
                    ticket_code=inc.ticket_code,
                    msg_id=msg_id,
                    flagged_at=now,
                    reasons=shown,
                    **common,
                ),
            ]
            self.ledger.append(
                actor_kind=ActorKind.SYSTEM,
                actor_id="hop-nhat",
                action="DEDUP_FLAG",
                incident_id=inc.incident_id,
                payload={
                    "msg_id": msg_id,
                    "other_incident_id": other.incident_id,
                    "reasons": ledger_codes(cand.reasons),
                    **common,
                },
                at=now,
            )
            self._emit(other)

    def _after_new_info(self, inc: Incident, req: ExtractedRequest) -> None:
        """Tin mới gắn vào sự vụ cũ có thể mở lại hoặc gỡ chặn nó."""
        if inc.state == S.NEED_INFO and _needs_place(inc.location) is None:
            self._walk(inc, [S.NORMALISED, S.CLUSTERED, S.UNCONFIRMED], SYSTEM, "người dân bổ sung vị trí")
        elif inc.state == S.REJECTED and not req.says_already_safe:
            self._walk(inc, [S.TRIAGED], SYSTEM, "có tin mới mâu thuẫn với quyết định bác bỏ (I6)")
        elif inc.state == S.STALE and not req.says_already_safe:
            inc.last_confirmed_at = self.now()  # như khi dân trả lời CON: I5 không đưa về STALE ngay nhịp sau
            self._walk(inc, [S.TRIAGED], SYSTEM, "có tin mới: còn nguy hiểm")

    def step_triage(self, incident_id: str, msg_id: str | None = None) -> dict[str, Any]:
        inc = self.incident(incident_id)
        self._retriage(inc)
        if msg_id is not None:
            self.needs_review.flag(inc, msg_id)
        return {"state": inc.state.value}

    @property
    def conformal_version(self) -> str | None:
        """Phiên bản ngưỡng hiệu chuẩn đang dùng (F11 T028); ``None``: chỉ θ1, θ2."""
        return self._conformal.version if self._conformal is not None else None

    def _score(self, inc: Incident, now: datetime) -> tuple[TriageDecision, dict[str, float], dict[str, Any]]:
        """Chỗ duy nhất gọi bộ chấm: lần xếp mức lúc nhận tin và vòng chấm lại định kỳ dùng cùng cấu hình (θ, ngưỡng
        bất định), để hai đường không lệch nhau khi cấu hình đổi (Luân rà #103).

        Trả (quyết định, thành phần độ tin cậy, nguồn R của F22: ``risk_snapshot``, ``commune_score``, ``r_source``);
        ``_triage_payload`` đưa ba trường của F22 vào bản ghi TRIAGE, không thêm bản ghi.
        """
        inc.credibility, parts = credibility(inc)
        risk, r_source = self._commune_risk(inc, now)
        computed = triage(
            inc,
            now,
            abstain_below_confidence=self.settings.abstain_below_extraction_confidence,
            commune_risk=risk,
            theta1=self.settings.triage_theta1,
            theta2=self.settings.triage_theta2,
            unsupported=self._unsupported(inc),
            conformal=self._conformal,
        )
        if risk is not None:
            if computed.model_version.endswith("+cr"):
                r_source = "diem_xa"
            else:
                r_source = "xu_huong_nuoc" if risk.in_validity else "ngoai_thoi_han"
        risk_info = {
            "risk_snapshot": risk.snapshot_version if risk else None,
            "commune_score": risk.score if risk else None,
            "r_source": r_source,
        }
        return computed, parts, risk_info

    def _unsupported(self, inc: Incident) -> dict[str, tuple[str, ...]]:
        """Mã tin → giá trị chỉ do mô hình, không có căn cứ trong tin, mà người trực chưa tự đặt (F07 T044)."""
        confirmed = {c for rid in inc.report_ids for c in self._human_set.get(rid, ())}
        left = {
            rid: tuple(c for c in self._model_only.get(rid, ()) if c not in confirmed)
            for rid in inc.report_ids
        }
        return {rid: claims for rid, claims in left.items() if claims}

    def confirm_claims(self, inc: Incident, field: str, values: Collection[str]) -> None:
        """Người trực đã tự đặt ``field``: các giá trị này là của người, kể cả khi tin sau chỉ có mô hình nêu chúng."""
        for rid in inc.report_ids:
            kept = {c for c in self._human_set.get(rid, ()) if c.partition(":")[0] != field}
            self._human_set[rid] = kept | {f"{field}:{v}" for v in values}

    def _commune_risk(self, inc: Incident, now: datetime) -> tuple[CommuneRiskScore | None, str]:
        """Điểm xã cho bộ chấm (F22 T019) và nguồn R khi không có điểm. Cờ tắt thì không đọc lớp."""
        if not self.settings.commune_risk_in_triage:
            return None, "tat"
        code = inc.location.commune_code
        if code is None:
            return None, "chua_ro_xa"
        snap = self.risk_layer.snapshot
        if snap is None:
            return None, "chua_co_du_lieu"
        risk = score_for(snap, code, count_open(self.store.incidents.values(), code), now)
        return risk, "chua_co_du_lieu"

    def _load_risk_layer(self, ref: Path) -> RiskLayerResult:
        """Nạp lớp nguy cơ (F22 T014). Lớp đã tính: một bản ghi RISK_SNAPSHOT_LOADED hoặc RISK_SNAPSHOT_REJECTED; cùng
        phiên bản mà khác băm so với lần nạp trước trong nhật ký thì từ chối. Lớp minh họa không ghi gì (AC-F22-05)."""
        computed_path = self.settings.commune_risk_file or ref / "commune_risk_s1.json"
        path = computed_path if computed_path.exists() else ref / "commune_risk_static.json"
        if path != computed_path and self.settings.commune_risk_file is not None:
            log.warning("không thấy tệp lớp nguy cơ đã cấu hình: %s", computed_path)
        res = load_risk_layer(path, self.resolver.area.commune_radius_m.keys())
        snap = res.snapshot
        if path != computed_path or (snap is not None and snap.kind != "da_tinh"):
            return res
        if snap is not None:
            earlier = {
                e.payload.get("content_hash")
                for e in self.ledger
                if e.action == "RISK_SNAPSHOT_LOADED" and e.payload.get("version") == snap.version
            }
            if earlier and snap.content_hash not in earlier:
                res = RiskLayerResult(
                    "tu_choi",
                    reason_vi=f"phiên bản {snap.version} đã nạp trước đây với nội dung khác: đặt phiên bản mới",
                    version=snap.version,
                )
        snap = res.snapshot
        if snap is not None:
            payload: dict[str, Any] = {
                "version": snap.version,
                "kind": snap.kind,
                "content_hash": snap.content_hash,
                "data_time": snap.data_time.isoformat(),
                "valid_from": snap.valid_from.isoformat(),
                "valid_to": snap.valid_to.isoformat(),
                "communes_scored": sum(1 for e in snap.entries if not e.no_data),
                "communes_no_data": sum(1 for e in snap.entries if e.no_data),
                "source": snap.source,
                "license": snap.license,
            }
            action = "RISK_SNAPSHOT_LOADED"
        else:
            payload, action = {"version": res.version, "reason": res.reason_vi}, "RISK_SNAPSHOT_REJECTED"
            log.warning("lớp nguy cơ %s bị từ chối: %s", path.name, res.reason_vi)
        self.ledger.append(
            actor_kind=ActorKind.SYSTEM, actor_id="risk_layer", action=action, payload=payload, at=self.now()
        )
        return res

    def risk_layer_view(self) -> dict[str, Any]:
        """GeoJSON của lớp nguy cơ cho bàn trực (F22 T007, T015, T024): n đếm lúc gọi, đồng hồ của bộ điều phối."""
        with self.store.lock:
            incidents = list(self.store.incidents.values())
            now = self.now()
        return layer_geojson(
            self.risk_layer,
            now,
            open_count=lambda code: count_open(incidents, code),
            score=score_for,
            boundaries=self._risk_boundaries,
        )

    def _triage_payload(
        self, decision: TriageDecision, parts: dict[str, float], risk: dict[str, Any]
    ) -> dict[str, Any]:
        """Trường chung của mọi dòng ``TRIAGE`` (FR-006: đọc lại được vì sao ra mức này)."""
        return {
            "category": decision.category.value,
            "urgency": decision.urgency,
            "credibility": decision.credibility,
            "credibility_parts": parts,
            "rule_hits": decision.rule_hits,
            "abstained": decision.abstained,
            "decided_by": decision.decided_by.value,
            # ngưỡng đang chạy, cùng ruleset/model_version, để đọc lại được vì sao ra mức này (F11 FR-006)
            "theta1": self.settings.triage_theta1,
            "theta2": self.settings.triage_theta2,
            **({"conformal_version": self.conformal_version} if self.conformal_version else {}),
            **risk,  # F22: risk_snapshot, commune_score, r_source
        }

    def _retriage(self, inc: Incident) -> None:
        now = self.now()
        if self.rain is not None:  # mọi đường đổi tin hay đổi vị trí đều đi qua đây (F10 US6)
            sync_rain_evidence(inc, self.rain, now)
        if self.automation.stopped and inc.triage is not None and not is_stop_decision(inc.triage):
            self._emit(
                inc
            )  # tự động hóa đang dừng: sự vụ đã có mức giữ nguyên mức, tin mới không xếp lại (F13 R7)
            return
        computed, parts, risk = self._score(inc, now)
        decision, old = computed, inc.triage
        if self.automation.stopped:
            decision = self.automation.stopped_decision(old, computed) or computed
        elif old is not None and old.category == Priority.P1 and computed.category != Priority.P1:
            # P1 do ai đặt cũng vậy: đề nghị hạ của hệ thống bị cổng chặn, sự vụ giữ P1 và giữ trạng thái
            self._block_system_downgrade(inc, computed)
            decision, _ = keep_p1_floor(old, computed)
        elif old is not None and old.decided_by == ActorKind.HUMAN:
            # ``old.rule_hits`` là tập luật lúc người quyết (nhánh giữ bên dưới không làm mới nó): chỉ luật tính mạng
            # MỚI so với tập đó mới nâng mức của người lên P1 (AC-F13-06, FR-003).
            new_life = {h for h in computed.rule_hits if h.startswith("R_TINH_MANG")} - set(old.rule_hits)
            if decision.category == Priority.P1 and old.category != Priority.P1 and new_life:
                note = " Nâng lên P1 do tin mới (người trực đã xếp mức thấp hơn)."
                decision = decision.model_copy(update={"rationale_vi": (decision.rationale_vi + note)[:800]})
            else:  # giữ quyết định của người, chỉ làm mới số liệu
                decision = old.model_copy(
                    update={
                        "urgency": decision.urgency,
                        "credibility": decision.credibility,
                        "criteria": decision.criteria,
                        "evidence_ids": decision.evidence_ids,
                    }
                )
        held_p1 = decision.category == Priority.P1 and computed.category != Priority.P1
        inc.triage = decision
        payload = {**self._triage_payload(decision, parts, risk), "sources": _source_counts(inc)}
        if held_p1:
            payload["p1_held"] = {"recomputed": computed.category.value}
        self.ledger.append(
            actor_kind=ActorKind.SYSTEM,
            actor_id="triage",
            action="TRIAGE",
            incident_id=inc.incident_id,
            payload=payload,
            model_version=decision.model_version,
            at=now,
        )
        if inc.state in {S.UNCONFIRMED, S.CONFIRMED}:
            self._walk(inc, [S.TRIAGED], SYSTEM, f"xếp mức {decision.category.value}")
        # Giữ P1 không đổi trạng thái (AC-F01-14, AC-F18-06): sự vụ ở TRIAGED ở lại hàng chờ điều động (REVIEW rời hàng
        # chờ đó), sự vụ ở bước khác (chờ vị trí, chờ duyệt, đã vào phương án, đội đang đi...) giữ bước đó. Người xử
        # lý thấy lý do giữ P1 trong phần diễn giải, dòng TRIAGE (``p1_held``) và dòng POLICY:CHAN của POL-001.
        if decision.abstained and inc.state == S.TRIAGED:
            self._walk(inc, [S.REVIEW], SYSTEM, "bất định vượt ngưỡng: cần người duyệt")
        if inc.state == S.REVIEW:
            self._open_review(inc)
        self._emit(inc)

    def _cloud_rationale_check(self, text: str) -> str | None:
        """POL-003 trước khi gửi đầu vào viết lý do tới mô hình ngoài máy (F11 T022)."""
        decision = self.policy.check(
            ProposedAction(
                action="GOI_LLM_DAM_MAY",
                actor_kind=ActorKind.SYSTEM,
                actor_id="triage-rationale",
                payload={"text": text},
            )
        )
        return None if decision.allowed else ("; ".join(decision.reasons_vi) or decision.verdict.value)

    def enrich_rationale(
        self,
        incident_id: str,
        *,
        proposal: TriageRationale | Mapping[str, Any] | None = None,
    ) -> TriageRationale:
        """F11 US3 (T021, T022): áp cổng lý do hoặc gọi mô hình ở ONLINE ngoài khóa kho.

        Không bao giờ thay đổi ``category``, ``urgency``, ``rule_hits`` hay ``abstained`` của quyết định.
        Nếu đề xuất sai hoặc quá giờ → giữ lý do theo mẫu (``rules``) và ghi đúng một ``RATIONALE_FALLBACK``
        (không chứa văn bản mô hình).
        """
        with self.store.lock:
            inc = self.incident(incident_id)
            if inc.triage is None:
                raise KeyError(f"sự vụ {incident_id} chưa có quyết định xếp mức")
            inc_snap = inc.model_copy(deep=True)
            decision_snap = inc.triage.model_copy(deep=True)
            valid_ids = {e.evidence_id for e in inc_snap.evidence} or set(decision_snap.evidence_ids)
            mode = self.mode
            writer = self._rationale_writer

        # Ngoài khóa kho: chạy kiểm đề xuất hoặc gọi mô hình (chỉ ONLINE).
        if proposal is not None:
            rationale, fallback_reason = gate_rationale(decision_snap, valid_ids, proposal)
            attempted_model = (
                proposal.model_version
                if isinstance(proposal, TriageRationale)
                else str(proposal.get("model_version") or "unknown")
            )
        else:
            rationale, fallback_reason = generate_rationale(
                inc_snap,
                decision_snap,
                writer=writer,
                mode=mode,
                cloud_check=self._cloud_rationale_check,
                cache=self._rationale_cache,
            )
            attempted_model = writer.model if writer is not None else "template"

        with self.store.lock:
            inc_cur = self.store.incidents.get(incident_id)
            if inc_cur is None or inc_cur.triage is None:
                return template_rationale(decision_snap)
            cur = inc_cur.triage
            if fallback_reason is not None:
                self.ledger.append(
                    actor_kind=ActorKind.SYSTEM,
                    actor_id="triage-rationale",
                    action="RATIONALE_FALLBACK",
                    incident_id=incident_id,
                    payload={"reason": fallback_reason, "model_version": attempted_model},
                    at=self.now(),
                )
                return template_rationale(cur)
            # Chỉ cập nhật câu diễn giải và nhãn nguồn khi quyết định chưa bị đổi; không bao giờ đổi mức hay U.
            if (
                cur.category == decision_snap.category
                and cur.urgency == decision_snap.urgency
                and cur.rule_hits == decision_snap.rule_hits
                and cur.abstained == decision_snap.abstained
            ):
                inc_cur.triage = cur.model_copy(
                    update={
                        "rationale_vi": rationale.text_vi,
                        "rationale_source": rationale.source,
                        "rationale_model_version": rationale.model_version,
                    }
                )
                self._emit(inc_cur)
            return rationale

    def _rescore_waiting(self, inc: Incident, now: datetime) -> None:
        """F11 T035 (AC-F11-15, FR-016): vòng định kỳ chấm lại sự vụ TRIAGED do hệ thống xếp, theo thời gian chờ mới.

        Chỉ nhận mức cao hơn theo thứ tự P3 < P2 < CHO_NGUOI_DUYET < P1, nên không bao giờ hạ mức (sàn P1 của F01 giữ
        nguyên vì P1 không được chấm lại). Mức do người đặt không bị đụng. Mức không đổi thì không ghi gì; mức đổi thì
        đúng một bản ghi ``TRIAGE`` (``trigger`` = ``cham_lai_dinh_ky``), và "chờ người duyệt" chuyển sang REVIEW qua
        transition().
        """
        old = inc.triage
        if (
            self.automation.stopped  # đang dừng tự động hóa: sự vụ đã có mức giữ nguyên mức (F13 R7)
            or inc.state != S.TRIAGED
            or old is None
            or old.decided_by == ActorKind.HUMAN
            or old.category == Priority.P1
        ):
            return
        computed, parts, risk = self._score(inc, now)
        if _RESCORE_RANK[computed.category] <= _RESCORE_RANK[old.category]:
            return
        inc.triage = computed
        self.ledger.append(
            actor_kind=ActorKind.SYSTEM,
            actor_id="triage",
            action="TRIAGE",
            incident_id=inc.incident_id,
            payload={
                **self._triage_payload(computed, parts, risk),
                "sources": _source_counts(inc),
                "from": old.category.value,
                "trigger": "cham_lai_dinh_ky",
            },
            model_version=computed.model_version,
            at=now,
        )
        if computed.abstained or computed.category == Priority.CHO_NGUOI_DUYET:
            self._walk(inc, [S.REVIEW], SYSTEM, "chấm lại định kỳ: cần người duyệt")
            self._open_review(inc)
        self._emit(inc)

    def _block_system_downgrade(self, inc: Incident, computed: TriageDecision) -> None:
        """AC-F18-06: đề nghị hạ P1 của bước xếp mức đi qua cổng như mọi lần đổi mức; POL-001 chặn và ghi một dòng.

        Kết quả của cổng không đổi gì ở đây: sàn P1 nằm ở ``_retriage`` (giữ P1 dù cổng nói gì), cổng là lớp chặn thứ
        hai và là nơi ghi lần chặn vào nhật ký, cùng dạng với mọi lần chặn khác.
        """
        self.policy.check(
            ProposedAction(
                action="DOI_MUC_UU_TIEN",
                actor_kind=ActorKind.SYSTEM,
                actor_id="triage",
                incident_id=inc.incident_id,
                payload={"from": Priority.P1.value, "to": computed.category.value},
            )
        )

    def step_notify(self, incident_id: str, is_new: bool, msg_id: str | None = None) -> dict[str, Any]:
        """Câu xác nhận gửi theo biên nhận của chính tin (F05, F16 AC-F16-03): tin gộp vào sự vụ có sẵn mà người gửi có
        số liên lạc cũng nhận câu xác nhận với mã phiếu của mình. Không có ``msg_id`` (sự vụ tách ra, F09) thì gửi theo
        mã phiếu của sự vụ như GĐ0."""
        inc = self.incident(incident_id)
        if msg_id is None:
            if is_new:
                self._send("TIEP_NHAN", inc)
                if inc.state == S.NEED_INFO:
                    self._send("HOI_VI_TRI", inc)
            return {}
        receipt = self._receipt_for(msg_id)
        acked = is_new or self.store.messages[msg_id].contact_ref is not None
        # Mỗi câu tự động một lần cho mỗi tin: bước này chạy lại khi tin được thử lại hay chạy lại từ "Cần người xem"
        if acked:
            self._send("TIEP_NHAN", inc, receipt=receipt, once=f"tiep-nhan:{msg_id}")
        ask = self._unread_template(self.store.messages[msg_id])
        key = f"f05-chua-doc-duoc:{msg_id}"
        asked = self.ledger.find(key) is not None or (
            ask is not None and self._send(ask, inc, receipt=receipt, ask_human=False, once=key)
        )
        if is_new and inc.state == S.NEED_INFO and not asked:  # câu xin nhắn chữ đã hỏi thôn, xã
            self._send("HOI_VI_TRI", inc, receipt=receipt)
        if acked:
            self._wait_guidance(inc, receipt)
        return {}

    def _unread_template(self, msg: RawMessage) -> str | None:
        """F05 T032: mẫu xin nhắn chữ khi hệ thống chưa nghe hay chưa đọc được tin. Chỉ khi câu trả lời tới được người gửi
        ngay lúc này: web và tổng đài không có đường nhắn lại; mất mạng thì Zalo, Telegram không gửi được."""
        if msg.channel not in _REPLY_CHANNELS or msg.contact_ref is None:
            return None
        if self.mode == OperatingMode.OFFLINE and msg.channel != Channel.SMS:
            return None
        if voice_refs(msg):
            heard = self.store.transcripts.get(msg.msg_id)
            return "XIN_NHAN_CHU" if heard is None or heard.placeholder else None
        return "KHONG_DOC_DUOC" if msg.text == UNREADABLE_TEXT else None

    def _wait_guidance(self, inc: Incident, receipt: IntakeReceipt | None) -> None:
        """F16 US6 (AC-F16-20, AC-F16-22): sau tin xác nhận của sự vụ có luật nguy hiểm tính mạng kích hoạt, gửi câu
        hướng dẫn trong lúc chờ đã duyệt (chỉ khi hợp với sự vụ, ``comms/wait_guidance.py``) rồi câu hỏi pin, mỗi câu một
        lần mỗi sự vụ (khóa chống lặp trong nhật ký, nên vẫn đúng sau khi khởi động lại).

        Câu hỏi pin chỉ đi theo tin do chính người gặp nạn gửi qua kênh trả lời được: pin máy của người thân ở xa không
        phải "lần cuối thấy" của người đang kẹt. Người thân vẫn nhận câu hướng dẫn để nhắn lại cho người đang kẹt.

        Khi tự động hóa đang dừng (F13 US6), chỉ tiếp nhận, che dữ liệu cá nhân và tin ``TIEP_NHAN`` còn chạy: không
        gửi hai câu này. Khóa chống lặp chưa dùng, nên sau khi bật lại, tin kế tiếp của sự vụ vẫn kéo theo hai câu."""
        if self.automation.stopped:
            return
        if inc.triage is None or not any(hit.startswith(_LIFE_RULE) for hit in inc.triage.rule_hits):
            return
        if advise_high_ground(inc):  # sạt lở, cấp cứu: không khuyên lên cao (Vai A chốt 24/12)
            self._send("HUONG_DAN_CHO", inc, once=f"f16-huong-dan-cho:{inc.incident_id}", receipt=receipt)
        if receipt is None:
            return
        source = self.store.messages[receipt.msg_id]
        if (
            source.sender_kind == SenderKind.NAN_NHAN
            and source.contact_ref is not None
            and source.channel in _REPLY_CHANNELS
        ):
            self._send("HOI_PIN", inc, once=f"f16-hoi-pin:{inc.incident_id}", receipt=receipt)

    # ------------------------------------------------------------------ tin cho người dân
    def _send(
        self,
        template_id: str,
        inc: Incident,
        *,
        once: str | None = None,
        receipt: IntakeReceipt | None = None,
        ask_human: bool = True,
        **slots: object,
    ) -> bool:
        """``once``: khóa chống lặp của tin (F03 T018); khóa đã có trong nhật ký thì tin đã gửi, không gửi nữa.
        ``receipt``: gửi cho đúng người gửi của tin đó, theo kênh và mã phiếu của tin (F05)."""
        ticket = receipt.ticket_code if receipt is not None else inc.ticket_code
        if not ticket or (once is not None and self.ledger.find(once) is not None):
            return False
        if receipt is not None:
            source = self.store.messages[receipt.msg_id]
            channel, contact = source.channel, source.contact_ref
        else:
            channel = inc.requests[0].channel if inc.requests else Channel.WEB
            contact = _latest_contact(inc)
        try:
            msg = render(
                template_id,
                ticket=ticket,
                channel=channel,
                contact_ref=contact,
                **slots,
            )
        except TemplateError:
            log.exception("mẫu tin lỗi")
            return False
        decision = self._gate_feedback(msg, inc, slots, ask_human=ask_human)
        if decision is None:
            return False
        self._deliver(msg, inc.incident_id, decision, once=once)
        return True

    def _gate_feedback(
        self, msg: CitizenMessage, inc: Incident, slots: Iterable[str], *, ask_human: bool = True
    ) -> PolicyDecision | None:
        """Cổng chính sách của một tin gửi người dân (POL-002, POL-009): trả quyết định khi được gửi ngay. ``HOI_NGUOI``
        vào hàng "Chờ người có thẩm quyền" (F18 T044: tin cần người duyệt không bị bỏ; gửi đúng một lần khi người chỉ
        huy duyệt), trừ khi ``ask_human`` tắt cho tin chỉ có nghĩa ngay lúc đó (tin hỏi chọn mã phiếu)."""
        action = ProposedAction(
            action="GUI_TIN_DAN",
            actor_kind=ActorKind.SYSTEM,
            actor_id="truyen-thong",
            incident_id=inc.incident_id,
            # POL-009 xét khe giờ đến theo trạng thái sự vụ lúc gửi.
            payload={
                "template_id": msg.template_id,
                **_template_version(msg.template_id),
                "body_vi": msg.body_vi,
                "slots": sorted({"ticket", *slots}),
                "ticket_code": msg.ticket_code,  # người nhận: tin chờ duyệt tới đúng người có mã này
                "incident_state": inc.state.value,
            },
        )
        decision = self.policy.check(action)
        if decision.verdict == Verdict.HOI_NGUOI:
            if ask_human:
                self._ask_human(action, decision)
            return None
        return decision if decision.allowed else None

    # ------------------------------------------------------------------ F16 GĐ1: tin theo lần chuyển, trả lời qua bot
    def _feedback_recipients(self, incident_id: str) -> list[Recipient]:
        """Người báo của sự vụ, mỗi người một lần (tin mới nhất của mỗi số), kèm mã phiếu và kênh của tin họ gửi
        (F16 T031). Tin không có số liên lạc vẫn là một người nhận: tin nằm ở hộp thư đi, tra được bằng mã phiếu."""
        recipients: list[Recipient] = []
        seen: set[str] = set()
        for report_id in reversed(self.incident(incident_id).report_ids):
            raw = self.store.messages.get(report_id)
            if raw is None:
                continue
            if raw.contact_ref is not None:
                if raw.contact_ref in seen:
                    continue
                seen.add(raw.contact_ref)
            receipt = self._receipt_for(report_id)
            recipients.append(Recipient(raw.contact_ref, receipt.ticket_code, raw.channel))
        return recipients

    def _feedback_incident(self, ticket: str) -> str | None:
        """Sự vụ đang giữ mã phiếu của một tin gửi đi. Mã của sự vụ đã gộp tay thuộc sự vụ giữ lại: tin, bản ghi và câu
        trả lời của người báo phải theo sự vụ đang mở, không theo sự vụ đã đóng."""
        if ticket not in self.store.tickets:
            return None
        return self._ticket_incident(ticket)[1].incident_id

    def _authorize_feedback(self, msg: CitizenMessage) -> bool:
        incident_id = self._feedback_incident(msg.ticket_code)
        if incident_id is None:
            return False
        slots = ("eta",) if msg.template_id == "DOI_DANG_DEN_ETA" else ()
        decision = self._gate_feedback(msg, self.incident(incident_id), slots)
        if decision is None:
            return False
        self._feedback_decisions[id(msg)] = decision
        return True

    def _enqueue_feedback(self, item: OutboundItem) -> bool:
        """Xếp tin vào hộp thư đi đúng một lần: khóa của tin nằm trên bản ghi ``OUTBOX`` (nhật ký bền), nên chạy lại
        sau sự cố không gửi lần hai."""
        with self.store.lock:
            msg = item.message
            decision = self._feedback_decisions.pop(id(msg), None)
            incident_id = self._feedback_incident(msg.ticket_code)
            once = f"tin-dan:{item.idempotency_key[:32]}"
            if decision is None or incident_id is None or self.ledger.find(once) is not None:
                return False
            self._deliver(msg, incident_id, decision, once=once, queue_key=item.idempotency_key)
            return True

    def _send_reply_choice(self, msg: CitizenMessage) -> bool:
        """Tin ``CHON_MA`` khi một số có nhiều sự vụ mở (F16 T032). Không vào hàng chờ người duyệt: câu hỏi chỉ có
        nghĩa lúc này; cổng không cho thì bộ định tuyến báo lỗi cho bộ nối."""
        incident_id = self._feedback_incident(msg.ticket_code)
        if incident_id is None:
            return False
        decision = self._gate_feedback(msg, self.incident(incident_id), (), ask_human=False)
        if decision is None:
            return False
        self._deliver(msg, incident_id, decision)
        return True

    def _state_for_reply(self, incident_id: str) -> IncidentState | None:
        inc = self.store.incidents.get(incident_id)
        return inc.state if inc else None

    def _apply_bot_reply(self, reply: CitizenReply) -> None:
        """(Dưới khóa kho) Câu "an toàn" hay "còn nguy hiểm" qua bot đi đúng đường của nút trả lời theo mã phiếu: sự
        vụ STALE báo còn nguy hiểm thì về hàng đợi. Báo an toàn thì không tự đóng (quyết định 16/12: dân báo, người
        trực đóng) mà thành bằng chứng mâu thuẫn, cờ gọi lại, và sự vụ đã xếp mức vào hàng duyệt, như điểm danh F32.
        Câu trả lời pin chỉ làm mới giao diện sự vụ trên bàn trực ("lần cuối thấy", F16 T047)."""
        if reply.kind == "pin":
            inc = self.store.incidents.get(reply.incident_id)
            if inc is not None:
                self.store.emit("incident.upserted", self.now(), self._view(inc))
            return
        if reply.kind not in ("an_toan", "con_nguy_hiem"):
            return
        recipient = next(
            (r for r in self._feedback_recipients(reply.incident_id) if r.contact_ref == reply.contact_ref),
            None,
        )
        if recipient is None:
            return
        self.citizen_reply(recipient.ticket_code, reply.kind)
        if reply.kind == "an_toan":
            self.note_citizen_safe(
                reply.incident_id,
                f"Người dân báo đã an toàn qua kênh tiếp nhận (trả lời bot, mã phiếu {recipient.ticket_code})",
                reply.received_at,
            )

    def _deliver(
        self,
        msg: CitizenMessage,
        incident_id: str,
        decision: PolicyDecision,
        extra: dict[str, Any] | None = None,
        *,
        once: str | None = None,
        queue_key: str | None = None,
    ) -> None:
        """Đưa tin vào hộp thư đi và ghi ``OUTBOX`` kèm dấu vết của cổng (AC-F18-15); tin có kênh đẩy thì thêm một dòng
        vào hàng đợi gửi (F16 T038), khóa là ``queue_key`` hoặc băm của tin và bản ghi ``OUTBOX``."""
        self.store.outbox.append(msg)
        entry = self.ledger.append(
            actor_kind=ActorKind.SYSTEM,
            actor_id="truyen-thong",
            action="OUTBOX",
            incident_id=incident_id,
            payload={
                "template_id": msg.template_id,
                **_template_version(msg.template_id),  # F16 US7 (AC-F16-23): bản câu chữ đã gửi
                "has_contact": msg.contact_ref is not None,
                **decision.trace,
                **(extra or {}),
            },
            at=self.now(),
            idempotency_key=once,
        )
        self.store.emit("outbox", self.now(), {"incident_id": incident_id, **msg.model_dump(mode="json")})
        if queue_key is None:
            parts = [msg.contact_ref, msg.ticket_code, incident_id, msg.template_id, entry.seq]
            queue_key = hashlib.sha256(json.dumps(parts, separators=(",", ":")).encode()).hexdigest()
        self._queue_outbound(msg, incident_id, queue_key)
        if (
            msg.template_id in _PROMPT_TEMPLATES
            and msg.contact_ref is not None
            and msg.channel in _REPLY_CHANNELS
        ):
            # F16 T032, T046: câu trả lời ngắn sau tin này được hiểu là trả lời cho đúng sự vụ này
            self.reply_router.record_prompt(
                ReplyPrompt(incident_id, msg.contact_ref, msg.ticket_code, msg.template_id, self.now())
            )

    def _queue_outbound(self, msg: CitizenMessage, incident_id: str | None, key: str) -> None:
        """(Dưới khóa kho) Tin phát lại vào hàng ở ``da_gui``, không bao giờ tới bộ nối (AC-F16-06); tin của kênh đẩy có
        khóa liên lạc thì ``cho_gui``. Tin trang web và tin không có khóa liên lạc không có kênh đẩy: chỉ ở hộp thư đi."""
        if msg.channel == Channel.REPLAY:
            status = "da_gui"
        elif msg.channel in _REPLY_CHANNELS and msg.contact_ref is not None:
            status = "cho_gui"
        else:
            return
        self.store.outbound.add(
            OutboundItem(
                item_id=new_id("out"),
                idempotency_key=key,
                message=msg,
                status=status,
                next_attempt_at=self.now(),
                incident_id=incident_id,
                sms=sms_text(msg),
            )
        )

    @property
    def outbound(self) -> MemoryOutbox:
        """Hàng đợi gửi của hộp thư đi (một dòng mỗi tin có kênh đẩy)."""
        return self.store.outbound

    def outbound_worker(self, adapters: Mapping[Channel, ChannelAdapter]) -> OutboundWorker:
        """Tiến trình gửi trên hàng đợi của kho (F16 T038), dưới khóa kho để kho bền ghi xuống đĩa mỗi lượt. Chỉ dựng
        khi có bộ nối; ở OFFLINE không dựng, tin nằm ở ``cho_gui`` (contracts/outbound-queue.md bước 5)."""
        return OutboundWorker(
            self.store.outbound,
            adapters,
            clock=self.now,
            can_sms=self._can_sms,
            on_failed=self._outbound_failed,
            lock=self.store.lock,
        )

    def _can_sms(self, contact_ref: str | None) -> bool:
        """Khóa liên lạc có số điện thoại trong kho PII (tài khoản nhắn tin chưa ghi số thì không)."""
        return self.vault.has_phone(contact_ref)

    def _outbound_failed(self, item: OutboundItem) -> None:
        """(Dưới khóa kho) Hết đường gửi: một ``OUTBOX:FAILED``, không ghi số, khóa liên lạc hay nội dung tin."""
        self.ledger.append(
            actor_kind=ActorKind.SYSTEM,
            actor_id="truyen-thong",
            action="OUTBOX:FAILED",
            incident_id=item.incident_id,
            payload={
                "template_id": item.message.template_id,
                "attempts": item.attempts,
                "channel": item.message.channel.value,
            },
            at=self.now(),
        )

    # ------------------------------------------------------------------ hàng chờ hỏi người (F18 US5)
    def _ask_human(self, action: ProposedAction, decision: PolicyDecision) -> str:
        """Đưa hành động ``HOI_NGUOI`` vào hàng "Chờ người có thẩm quyền"; trả ``action_id`` (F18 T043, T044).

        Khóa chống lặp: cùng loại hành động, sự vụ, mẫu tin hoặc định dạng, người yêu cầu, và mã phiếu của người nhận (tin
        gửi dân) thì trả lại mục đang chờ, không thêm mục, không thêm bản ghi. Mục đã có quyết định thì yêu cầu mới mở mục
        mới.
        """
        self._expire_pending()  # mục cũ đã quá hạn không được trả lại cho yêu cầu mới
        target = action.payload.get("template_id") or action.payload.get("format")
        parts = [action.action, action.incident_id, target, f"{action.actor_kind}:{action.actor_id}"]
        if ticket := action.payload.get("ticket_code"):  # mỗi người báo một tin riêng, một mục riêng
            parts.append(ticket)
        key = json.dumps(parts)
        base = "pa-" + hashlib.sha256(key.encode()).hexdigest()[:16]
        same = [
            p
            for p in self.store.pending.values()
            if p.action_id == base or p.action_id.startswith(base + "-")
        ]
        waiting = next((p for p in same if p.status == "CHO"), None)
        if waiting is not None:
            return waiting.action_id
        action_id = f"{base}-{len(same) + 1}" if same else base
        now = self.now()
        item = PendingPolicyAction(
            action_id=action_id,
            action=action,
            rules=[v for v in decision.verdicts if v.verdict == Verdict.HOI_NGUOI],
            requested_at=now,
            expires_at=now + pending_ttl(action.action),
        )
        self.store.pending[action_id] = item
        rules = [v.model_dump(mode="json") for v in item.rules]
        self.ledger.append(
            actor_kind=ActorKind.SYSTEM,
            actor_id="policy-guardian",
            action="POLICY_QUEUE:CHO",
            incident_id=action.incident_id,
            payload={
                "action_id": action_id,
                "requested": action.action,
                "by": item.requested_by,
                "rules": rules,
                "policy_version": POLICY_VERSION,
            },
            at=now,
        )
        self.store.emit(
            "policy.pending", now, {"action_id": action_id, "action": action.action, "rules": rules}
        )
        return action_id

    def _expire_pending(self) -> None:
        """(Dưới khóa kho) Chuyển mục ``CHO`` đã tới ``expires_at`` sang ``HET_HAN`` (F18 T056).

        Mỗi mục có đúng một bản ghi ``POLICY_QUEUE:HET_HAN`` và một sự kiện ``policy.decided``. Hạn được xét mỗi khi hàng
        được đọc, có quyết định hay nhận yêu cầu mới, nên không cần việc chạy nền: một mục quá hạn không bao giờ chạy được.
        """
        now = self.now()
        for item in sorted(self.store.pending.values(), key=lambda p: (p.requested_at, p.action_id)):
            if item.status != "CHO":
                continue
            deadline = item.expires_at or item.requested_at + pending_ttl(item.action.action)
            if now < deadline:
                continue
            self.store.pending[item.action_id] = item.model_copy(
                update={"status": "HET_HAN", "decided_at": now}
            )
            self.ledger.append(
                actor_kind=ActorKind.SYSTEM,
                actor_id="policy-guardian",
                action="POLICY_QUEUE:HET_HAN",
                incident_id=item.action.incident_id,
                payload={
                    "action_id": item.action_id,
                    "requested": item.action.action,
                    "by": item.requested_by,
                    "expires_at": deadline.isoformat(),
                },
                at=now,
            )
            self.store.emit("policy.decided", now, {"action_id": item.action_id, "status": "HET_HAN"})

    def pending_actions(self) -> list[PendingPolicyAction]:
        """Hàng "Chờ người có thẩm quyền", cũ trước mới sau (mọi vai xem được; chỉ ``chi_huy`` quyết). Mục quá hạn hiện
        là ``HET_HAN``."""
        with self.store.lock:
            self._expire_pending()
            return sorted(self.store.pending.values(), key=lambda p: (p.requested_at, p.action_id))

    def decide_pending(self, action_id: str, approve: bool, note: str, actor: Actor) -> PendingPolicyAction:
        """Người chỉ huy duyệt hoặc từ chối một mục đang chờ (contracts/policy-api.md mục 3).

        Duyệt thì hành động chạy ngay, đúng một lần, dưới danh nghĩa người duyệt (cổng xét lại với danh tính đó). Từ chối
        thì hủy. Mục không còn chờ: ``ValueError`` (API 409). Ghi ``POLICY_QUEUE:DA_DUYET`` hoặc ``POLICY_QUEUE:TU_CHOI``.
        """
        with self.store.lock:
            item = self.store.pending.get(action_id)
            if item is None:
                raise NotFoundError(action_id)
            self.check_role(
                "policy.decide", actor, item.action.incident_id, "duyệt hành động chờ người có thẩm quyền"
            )
            self._expire_pending()  # F18 T056: mục quá hạn không còn duyệt được
            item = self.store.pending[action_id]
            if item.status != "CHO":
                raise ValueError(f"mục {action_id} không còn chờ quyết định ({item.status})")
            result: dict[str, Any] | None = None
            if approve:
                result, document = self._run_pending(item, actor)
                if document is not None:
                    self._pending_docs[action_id] = document
            now = self.now()
            status: Literal["DA_DUYET", "TU_CHOI"] = "DA_DUYET" if approve else "TU_CHOI"
            item = item.model_copy(
                update={
                    "status": status,
                    "decided_by": actor.actor_id,
                    "decided_at": now,
                    "note": note,
                    "result": result,
                }
            )
            self.store.pending[action_id] = item
            self.ledger.append(
                actor_kind=actor.kind,
                actor_id=actor.actor_id,
                action=f"POLICY_QUEUE:{status}",
                incident_id=item.action.incident_id,
                payload={
                    "action_id": action_id,
                    "requested": item.action.action,
                    "by": item.requested_by,
                    "role": actor.role.value if actor.role else None,
                    "note": note,
                    "result": result,
                },
                at=now,
                approver_id=actor.actor_id,
            )
            self.store.emit("policy.decided", now, {"action_id": action_id, "status": status})
            return item

    def _pending_message(self, item: PendingPolicyAction) -> tuple[CitizenMessage, str]:
        """Tin của một mục ``GUI_TIN_DAN`` và sự vụ nhận nó. Bản xem trước và lần gửi cùng dựng ở đây nên không lệch nhau."""
        payload = item.action.payload
        inc = self.incident(str(item.action.incident_id))
        ticket = payload.get("ticket_code") or inc.ticket_code or ""
        if (now_at := self._feedback_incident(ticket)) is not None:  # đã gộp hay tách trong lúc chờ duyệt
            inc = self.incident(now_at)
        own = next(
            (
                m
                for rid in inc.report_ids
                if (m := self.store.messages.get(rid)) is not None
                and self._receipt_for(rid).ticket_code == ticket
            ),
            None,
        )
        to = own
        if to is None:  # mã cấp cho sự vụ tách ra (F09): người nhận là người báo của tin mở sự vụ đó
            holder = self.store.incidents.get(self.store.tickets.get(ticket, ""))
            to = holder.requests[0] if holder is not None and holder.requests else None
        msg = CitizenMessage(
            ticket_code=ticket,
            contact_ref=to.contact_ref if to else None,  # không rõ chủ mã thì không gửi cho ai khác
            channel=to.channel if to else Channel.WEB,
            template_id=payload["template_id"],
            body_vi=payload["body_vi"],  # đúng câu người chỉ huy đã thấy khi duyệt
        )
        return msg, inc.incident_id

    def pending_preview(self, item: PendingPolicyAction, actor: Actor) -> dict[str, Any] | None:
        """(Dưới khóa kho) Nội dung sẽ rời hệ thống nếu mục được duyệt (F18 T063), theo đúng quyền ở nơi nội dung đó vốn
        hiện: tin gửi dân theo ``outbox.read``, thẻ đối tác theo F36 và phần che của đánh giá độc lập (F13).

        ``None`` khi mục không còn chờ, người gọi không có quyền, loại việc không có bản xem trước, hoặc không dựng được
        nội dung. Không bao giờ có khóa liên lạc hay số điện thoại.
        """
        if item.status != "CHO":
            return None
        kind = item.action.action
        try:
            if kind == "GUI_TIN_DAN" and is_allowed("outbox.read", actor):
                msg, _ = self._pending_message(item)
                pushed = msg.channel in _REPLY_CHANNELS and msg.contact_ref is not None
                by_sms = pushed and (msg.channel == Channel.SMS or self._can_sms(msg.contact_ref))
                return {
                    "kind": kind,
                    "template_id": msg.template_id,
                    "ticket_code": msg.ticket_code,
                    "channel": msg.channel.value,
                    "pushed": pushed,  # False: tin chỉ nằm ở hộp thư đi, không kênh nào đẩy tới máy người báo
                    "body_vi": msg.body_vi,
                    "sms": sms_text(msg) if by_sms else None,  # kênh SMS, hoặc dự phòng khi kênh chính hỏng
                }
            if kind == "GUI_DOI_TAC" and is_allowed("interop.send.propose", actor):
                card = self.interop.card(str(item.action.payload.get("handoff_id")), actor)
                shown = {
                    "partner_name_vi",
                    "simulated",
                    "card_version",
                    "fields",
                    "hidden_fields",
                    "data_drift",
                }
                return {"kind": kind, **card.model_dump(mode="json", include=shown)}
        except (NotFoundError, ValueError):
            log.exception("không dựng được bản xem trước của mục %s", item.action_id)
        return None

    def _run_pending(
        self, item: PendingPolicyAction, approver: Actor
    ) -> tuple[dict[str, Any], tuple[str, str] | None]:
        """Chạy hành động của một mục vừa được duyệt, dựng từ chính mục đó: mục nạp lại sau khi khởi động chạy y như vậy.

        Trả mô tả kết quả (ghi vào mục và nhật ký) và tài liệu đã phát hành nếu có, dạng (media type, nội dung).
        """
        action, payload = item.action, item.action.payload
        if action.action == "XUAT_BAO_CAO":
            extra = {"requested_by": item.requested_by, "pending_action_id": item.action_id}
            xml, meta = self._release_cap(approver, extra, payload.get("communes"))
            return meta, ("application/xml", xml)
        if action.action == "GUI_TIN_DAN" and action.incident_id is not None:
            msg, incident_id = self._pending_message(item)
            extra = {"pending_action_id": item.action_id, "approved_by": approver.actor_id}
            asked = PolicyDecision(Verdict.HOI_NGUOI, tuple(item.rules))
            self._deliver(msg, incident_id, asked, extra)
            return {"template_id": msg.template_id}, None
        if action.action == "GUI_DOI_TAC":  # F36: duyệt chỉ ghi thẻ là đã duyệt; ``interop.pump`` gửi sau
            return self.interop.approved(item, approver), None
        raise ValueError(f"chưa có cách chạy hành động {action.action} từ hàng chờ")

    def pending_result(self, action_id: str, actor: Actor) -> tuple[str, str]:
        """Tài liệu do một mục đã duyệt phát hành, dạng (media type, nội dung); không có thì ``NotFoundError``."""
        with self.store.lock:
            if action_id not in self._pending_docs:
                raise NotFoundError(action_id)
            item = self.store.pending.get(action_id)
            released = self.store.reports.get(str(((item.result if item else None) or {}).get("report_id")))
            if released is not None:
                ref = {"report_id": released.report_id}
                self._check_report_scope("report.view", actor, released.communes, ref)
            return self._pending_docs[action_id]

    # ------------------------------------------------------------------ duyệt của con người
    def receive(
        self,
        text: str,
        channel: Channel,
        at: datetime | None = None,
        *,
        contact_ref: str,
        simulated: bool = False,
    ) -> dict[str, Any]:
        """Cổng nhận của bộ nối kênh khi biết khóa liên lạc của người gửi (F32 R-06): câu trả lời điểm danh được định
        tuyến (``kind = "checkin"``), mọi tin khác vào cổng tiếp nhận như thường (``kind = "intake"``)."""
        return self.checkin.receive(text, channel, at, contact_ref=contact_ref, simulated=simulated)

    def note_citizen_safe(self, incident_id: str, detail: str, at: datetime) -> None:
        """Người dân báo an toàn cho một hộ đang có sự vụ mở (F32 AC-F32-16): bằng chứng mâu thuẫn, cờ "người dân báo an
        toàn" của F16 để bàn trực gọi lại, và hàng chờ duyệt khi sự vụ đã xếp mức. Không bao giờ tự đóng sự vụ."""
        with self.store.lock:
            inc = self.store.incidents.get(incident_id)
            if inc is None or inc.state in (S.RESOLVED, S.REJECTED):
                return
            ev = EvidenceItem(type=EvidenceType.MAU_THUAN, detail=detail, source="điểm danh an toàn", at=at)
            inc.evidence = [*inc.evidence, ev]
            self._citizen_safe_at.setdefault(incident_id, at)
            if inc.state == S.TRIAGED:
                self._walk(
                    inc, [S.REVIEW], SYSTEM, "người dân báo an toàn qua điểm danh trong khi sự vụ còn mở"
                )
            if inc.state == S.REVIEW:
                self._open_review(inc)
            self._emit(inc)

    def _open_review(self, inc: Incident) -> None:
        if inc.incident_id in self._review_open:
            return
        self._review_open.add(inc.incident_id)
        with self._flow_root("Duyệt sự vụ", **{"cuunan.incident_id": inc.incident_id}):
            self.review_graph.invoke(
                {"incident_id": inc.incident_id}, {"configurable": {"thread_id": f"review:{inc.incident_id}"}}
            )

    @contextmanager
    def _flow_root(self, name: str, **attrs: str | None) -> Iterator[Span | None]:
        """F25 T013: gốc vết của một lượt chạy đồ thị duyệt hoặc điều động (data-model.md mục 1.2)."""
        with self.tracing.span(name, root=True) as span:
            set_attrs(
                span,
                **attrs,
                **{"cuunan.mode": self.mode.value, "cuunan.scenario_time": self.now().isoformat()},
            )
            yield span

    def pending_reviews(self) -> list[str]:
        with self.store.lock:
            return sorted(self._review_open)

    def review(self, incident_id: str, decision: ReviewDecision, actor: Actor) -> dict[str, Any]:
        from langgraph.types import Command

        with self.store.lock:
            inc = self.incident(incident_id)
            if incident_id not in self._review_open or inc.state != S.REVIEW:
                raise ValueError("sự vụ không ở hàng chờ duyệt")
            if actor.kind != ActorKind.HUMAN:
                raise PermissionError("chỉ con người được duyệt")
            self._precheck_review(inc, decision, actor)
            self.check_role("incident.review", actor, incident_id, "duyệt sự vụ")
            resume = {
                "decision": decision.model_dump(mode="json"),
                "actor_id": actor.actor_id,
                "role": actor.role.value if actor.role else None,
                # Phân biệt các lần duyệt của cùng một sự vụ (cùng luồng review:<id>) trong khóa chống lặp (D12)
                "round": len(self.ledger),
            }
            thread = f"review:{incident_id}"
            try:
                with self._flow_root("Duyệt sự vụ", **{"cuunan.incident_id": incident_id}):
                    self.review_graph.invoke(Command(resume=resume), {"configurable": {"thread_id": thread}})
            except Exception:
                # Nút áp dụng lỗi giữa chừng: hỏi lại từ đầu, nếu không sự vụ kẹt ở REVIEW mà không ai duyệt được nữa
                if inc.state == S.REVIEW:
                    self._review_open.discard(incident_id)
                    self.checkpointer.delete_thread(thread)
                    self._open_review(inc)
                raise
            return self._view(inc, detail=True, viewer=actor.actor_id)

    def _precheck_review(self, inc: Incident, d: ReviewDecision, actor: Actor) -> None:
        if d.action == "bac_bo":
            self.policy.enforce(
                ProposedAction(
                    action="DAT_TRANG_THAI",
                    actor_kind=actor.kind,
                    actor_id=actor.actor_id,
                    actor_role=actor.role,
                    incident_id=inc.incident_id,
                    payload={
                        "to": "REJECTED",
                        "rule_hits": inc.triage.rule_hits if inc.triage else [],
                        "reason": d.reason,  # POL-005: bác bỏ phải có lý do không rỗng (AC-F18-07)
                    },
                )
            )
            return
        target = d.priority or (inc.triage.category if inc.triage else None)
        self._check_priority_change(inc, target, d.reason, actor)

    def _check_priority_change(
        self, inc: Incident, new: Priority | None, reason: str, actor: Actor
    ) -> PolicyDecision:
        """POL-001: hạ P1 chỉ do người có vai trò, có lý do. Ném ``PolicyViolationError`` nếu bị chặn."""
        if new is None or new == Priority.CHO_NGUOI_DUYET:
            raise ValueError("người duyệt phải chọn P1, P2 hoặc P3")
        old = inc.triage.category if inc.triage else None
        allowed = self.policy.enforce(
            ProposedAction(
                action="DOI_MUC_UU_TIEN",
                actor_kind=actor.kind,
                actor_id=actor.actor_id,
                actor_role=actor.role,
                incident_id=inc.incident_id,
                payload={"from": old.value if old else None, "to": new.value, "reason": reason},
            )
        )
        # Sau cổng, để lý do hạ P1 bị POL-001 chặn (403); mọi lần đổi mức khác cũng không được để lý do rỗng (AC-F13-11).
        if not strip_invisible(reason).strip():
            raise ValueError("phải ghi lý do khi đổi mức ưu tiên")
        return allowed

    def apply_review(
        self, incident_id: str, payload: dict[str, Any], idempotency_key: str | None = None
    ) -> None:
        """Thân nút sau ``interrupt()`` của đồ thị duyệt.

        ``idempotency_key`` (F02 D12, AC-F02-19) nằm trên bản ghi cuối của nút. Nút chạy lại sau sự cố mà khóa đã có
        trong nhật ký thì quyết định đã được áp dụng: không làm gì, không ghi trùng.
        """
        if idempotency_key is not None and self.ledger.find(idempotency_key) is not None:
            return
        inc = self.incident(incident_id)
        d = ReviewDecision.model_validate(payload["decision"])
        role = Role(payload["role"]) if payload.get("role") else None
        actor = Actor(ActorKind.HUMAN, payload["actor_id"], role)
        self._review_open.discard(incident_id)
        self.needs_review.close_for(inc)  # người trực đã xem sự vụ
        if d.action == "bac_bo":
            self._walk(inc, [S.REJECTED], actor, d.reason, idempotency_key)
        else:
            current = inc.triage.category if inc.triage else Priority.P2
            self._human_priority(inc, d.priority or current, d.reason, actor)
            self._walk(inc, [S.TRIAGED], actor, d.reason, idempotency_key)
        self._emit(inc)

    def _human_priority(self, inc: Incident, new: Priority, reason: str, actor: Actor) -> None:
        """Nơi DUY NHẤT người đổi mức: luôn qua POL-001 ngay tại đây, kể cả khi bên gọi đã kiểm trước."""
        assert inc.triage is not None
        allowed = self._check_priority_change(inc, new, reason, actor)
        old = inc.triage.category
        overridden = inputs_hash(inc.triage.model_dump(mode="json"))  # F02 D4: quyết định mức bị ghi đè
        rationale = f"{new.value} do {actor.actor_id} quyết: {reason}. (Hệ thống đề xuất {old.value}.) "
        decided = inc.triage.model_copy(
            update={
                "category": new,
                "abstained": False,
                "decided_by": ActorKind.HUMAN,
                "override_reason": reason,
                "rationale_vi": (rationale + inc.triage.rationale_vi)[:800],
            }
        )
        self.ledger.append(
            actor_kind=ActorKind.HUMAN,
            actor_id=actor.actor_id,
            action="PRIORITY_OVERRIDE",
            incident_id=inc.incident_id,
            payload={
                "from": old.value,
                "to": new.value,
                "reason": reason,
                "role": actor.role.value if actor.role else None,
                **allowed.trace,  # luật đã cho phép (ví dụ POL-001) và phiên bản bộ luật
            },
            at=self.now(),
            approver_id=actor.actor_id,
            inputs_hash=overridden,
        )
        inc.triage = decided  # sau nhật ký: ghi lỗi thì mức giữ nguyên, không có lần hạ P1 nào thiếu bản ghi

    def set_priority(self, incident_id: str, priority: Priority, reason: str, actor: Actor) -> dict[str, Any]:
        with self.store.lock:
            inc = self.incident(incident_id)
            if inc.triage is None:
                raise ValueError("sự vụ chưa được xếp mức")
            # POL-001 trước: hạ P1 sai vai là lần chặn của lá chắn (một POLICY:CHAN), không phải lần từ chối vai.
            self._check_priority_change(inc, priority, reason, actor)
            self.check_role("incident.review", actor, incident_id, "đổi mức ưu tiên")
            if priority == inc.triage.category and inc.triage.decided_by == ActorKind.HUMAN:
                # Đổi sang đúng mức người đã đặt là không làm gì: từ chối, không bản ghi. Người xác nhận mức
                # do máy đặt (P1 giữ sàn) vẫn được: việc đó chuyển quyết định sang người (F01 test_p1_floor).
                raise ValueError(f"sự vụ đã ở mức {priority.value} do người quyết, không có gì để đổi")
            self._human_priority(inc, priority, reason, actor)
            self._emit(inc)
            return self._view(inc, detail=True, viewer=actor.actor_id)

    # ------------------------------------------------------------------ nhãn nguồn (F10 US5)
    def _false_history_contacts(self) -> set[str]:
        """Số liên lạc của các tin đã có khi lần gọi lại có thông tin gần nhất của sự vụ báo "sai thông tin"."""
        out: set[str] = set()
        for inc in self.store.incidents.values():
            call = latest_informative_callback(inc)
            if call is not None and call.callback_result == CallbackResult.SAI_THONG_TIN:
                out |= {r.contact_ref for r in inc.requests if r.contact_ref and r.received_at <= call.at}
        return out

    def _one_wording(self, inc: Incident, req: ExtractedRequest) -> ExtractedRequest:
        """F10 T052: tin chép lại một tin đã có trong sự vụ rồi sửa vài chữ thì không thành nguồn mới (research.md R-11)."""
        texts = self.store.messages
        if (msg := texts.get(req.report_id)) is None:  # sự vụ kiểm tra (F38) không có tin gốc
            return req
        earlier = [
            (r.text_fingerprint, texts[r.report_id].text)
            for r in inc.requests
            if r.report_id != req.report_id and r.report_id in texts
        ]
        return req.model_copy(update={"text_fingerprint": first_wording(msg.text, earlier)})

    def _live_incidents(self) -> list[Incident]:
        """Sự vụ chưa bị gộp vào sự vụ khác: tin của sự vụ bị gộp đã nằm ở sự vụ giữ lại."""
        return [i for i in self.store.incidents.values() if i.merged_into is None]

    def _flag_sources(self, inc: Incident, req: ExtractedRequest, now: datetime) -> None:
        """Tin vừa gắn vào sự vụ có làm lộ đợt "đồng loạt" hay đến từ số từng báo sai không (AC-F10-14, AC-F10-19).

        Chỉ đổi số nguồn (và qua đó C). Không chặn số, không bỏ tin; mức không bao giờ hạ vì nhãn: ``_retriage`` giữ sàn
        P1, còn C thấp chỉ đẩy sự vụ về người duyệt.
        """
        labels: dict[str, SourceExclusion] = {}
        asked = (
            self.checkin.link_of
        )  # chính hệ thống đã hỏi các số này: trả lời giống nhau không phải tin dựng sẵn
        if req.text_fingerprint:
            history = [
                r for other in self._live_incidents() for r in other.requests if asked(r.report_id) is None
            ]
            for report_id in burst_report_ids(
                history,
                req.text_fingerprint,
                min_numbers=self.settings.credibility_burst_min_numbers,
                window=timedelta(minutes=self.settings.credibility_burst_window_minutes),
            ):
                labels[report_id] = SourceExclusion.DONG_LOAT
        if (
            self.settings.credibility_false_report_flag
            and req.contact_ref
            and req.contact_ref in self._false_history_contacts()
        ):
            labels[req.report_id] = SourceExclusion.BAO_SAI
        if not labels:
            return
        kinds = {
            SourceExclusion.DONG_LOAT: SourceFlagKind.DONG_LOAT,
            SourceExclusion.BAO_SAI: SourceFlagKind.SO_TUNG_BAO_SAI,
        }
        for other in self._live_incidents():
            changed = False
            for why, kind in kinds.items():
                fresh = [
                    r for r in other.report_ids if labels.get(r) == why and r not in other.excluded_reports
                ]
                if not fresh:
                    continue
                changed = True
                other.excluded_reports = {**other.excluded_reports, **dict.fromkeys(fresh, why)}
                other.source_flags = _merge_source_flags(
                    other.source_flags, [SourceFlag(kind=kind, report_ids=fresh, at=now)]
                )
                self.ledger.append(
                    actor_kind=ActorKind.SYSTEM,
                    actor_id="dem-nguon",
                    action="SOURCE_FLAG",
                    incident_id=other.incident_id,
                    payload={"kind": kind.value, "report_ids": fresh},
                    at=now,
                )
            if not changed:
                continue
            other.independent_sources = count_sources(other)
            # sự vụ đang nhận tin được xếp mức ở bước sau; sự vụ khác đã có mức thì xếp lại ngay
            if other is not inc and other.triage is not None and other.state not in (S.RESOLVED, S.REJECTED):
                self._retriage(other)

    # ------------------------------------------------------------------ gọi lại & ghim vị trí
    def record_callback(
        self,
        incident_id: str,
        result: CallbackResult,
        note: str,
        actor: Actor,
        answers: Mapping[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Ghi một lần gọi lại. ``answers``: bốn câu cố định (F10 GĐ1: ``who``, ``where``, ``people``, ``danger``, đã
        kiểm ở lược đồ API); chữ tự do trong đó được che bằng hàm của F02 trước khi vào sổ bằng chứng và nhật ký."""
        with self.store.lock:
            inc = self.incident(incident_id)
            self.check_role("incident.review", actor, incident_id, "ghi kết quả gọi lại")
            now = self.now()
            note = redact_free_text(note)  # sổ bằng chứng hiện cho mọi người xem sự vụ, như bốn câu trả lời
            masked = _mask_answers(answers)
            inc.evidence = [
                *inc.evidence,
                callback_evidence(result, actor.actor_id, note, now, _answers_vi(masked)),
            ]
            payload: dict[str, Any] = {"result": result.value, "note": note}
            if masked is not None:
                payload["answers"] = masked
            self.ledger.append(
                actor_kind=actor.kind,
                actor_id=actor.actor_id,
                action="CALLBACK",
                incident_id=incident_id,
                payload=payload,
                at=now,
            )
            if result != CallbackResult.CHUA_LIEN_LAC_DUOC:
                self.citizen_danger.settle(inc)
            if result == CallbackResult.XAC_NHAN:
                inc.last_confirmed_at = now
                if inc.state == S.UNCONFIRMED:
                    # POL-008 (F18 T015): cổng xét lời đề nghị đặt CONFIRMED trước khi chuyển; bằng chứng vừa ghi ở trên.
                    self.policy.enforce(
                        ProposedAction(
                            action="DAT_TRANG_THAI",
                            actor_kind=actor.kind,
                            actor_id=actor.actor_id,
                            actor_role=actor.role,
                            incident_id=incident_id,
                            payload={
                                "to": S.CONFIRMED.value,
                                "has_successful_callback": inc.has_successful_callback,
                            },
                        )
                    )
                    self._walk(inc, [S.CONFIRMED], actor, "gọi lại xác nhận còn nguy hiểm")
                elif inc.state == S.STALE:
                    self._walk(inc, [S.TRIAGED], actor, "gọi lại xác nhận còn nguy hiểm")
            elif result == CallbackResult.DA_AN_TOAN:
                path = {
                    # chưa có vị trí mà đã nói chuyện được, người dân an toàn: không còn lý do hỏi vị trí
                    S.NEED_INFO: [
                        S.NORMALISED,
                        S.CLUSTERED,
                        S.UNCONFIRMED,
                        S.TRIAGED,
                        S.STALE,
                        S.RESOLVED,
                    ],
                    S.UNCONFIRMED: [S.TRIAGED, S.STALE, S.RESOLVED],
                    S.TRIAGED: [S.STALE, S.RESOLVED],
                    S.REVIEW: [S.TRIAGED, S.STALE, S.RESOLVED],
                    S.STALE: [S.RESOLVED],
                    S.ESCALATED: [S.RESOLVED],
                }.get(inc.state)
                if path:
                    self._review_open.discard(incident_id)
                    self._walk(inc, path, actor, "gọi lại: người dân đã an toàn")
                    self._citizen_safe_at.pop(incident_id, None)
            elif result == CallbackResult.SAI_THONG_TIN and inc.state == S.TRIAGED:
                self._walk(inc, [S.REVIEW], actor, "gọi lại: thông tin sai, cần duyệt")
            if inc.state == S.RESOLVED:
                inc.credibility, _ = credibility(inc)
                self._emit(inc)
            else:
                self._retriage(inc)
            return self._view(inc, detail=True, viewer=actor.actor_id)

    def record_on_site(self, incident_id: str, who_role: str, note: str, actor: Actor) -> dict[str, Any]:
        """Xác nhận của người tại chỗ (F10 GĐ1, ``nguoi_tai_cho``): cộng một nguồn trực tiếp rồi xếp lại.

        Không phải gọi lại: không đổi nhãn xác minh, không chuyển trạng thái, không mở đường tới CONFIRMED (I2).
        """
        with self.store.lock:
            inc = self.incident(incident_id)
            self.check_role("incident.review", actor, incident_id, "ghi xác nhận tại chỗ")
            now = self.now()
            note = redact_free_text(note)
            inc.evidence = [*inc.evidence, on_site_evidence(who_role, actor.actor_id, note, now)]
            inc.independent_sources = count_sources(inc)
            self.citizen_danger.settle(inc)
            self.ledger.append(
                actor_kind=actor.kind,
                actor_id=actor.actor_id,
                action="ON_SITE",
                incident_id=incident_id,
                payload={"who_role": who_role, "note": note},
                at=now,
            )
            if inc.state == S.RESOLVED:
                inc.credibility, _ = credibility(inc)
                self._emit(inc)
            else:
                self._retriage(inc)
            return self._view(inc, detail=True, viewer=actor.actor_id)

    def callback_queue(self, actor: Actor) -> list[dict[str, Any]]:
        """Danh sách cần gọi lại (F10 GĐ1): sự vụ mở chưa xác minh, theo mức, rồi C tăng dần, rồi chờ lâu trước. Người dân
        vừa báo "đã an toàn" hay "vẫn còn nguy hiểm" thì sự vụ có mặt ở đây dù đã xác minh.

        Chỉ đọc; không đổi thứ tự danh sách sự vụ chính. ``flags``: cờ nguồn của sự vụ (đồng loạt, số từng báo sai).
        """
        with self.store.lock:
            self.check_role("callback_queue.view", actor, None)
            now = self.now()
            rows = []
            for inc in self.store.incidents.values():
                if not self.sees(actor, inc.incident_id):  # F26 T022, T010
                    continue
                safe_at = self._citizen_safe_at.get(inc.incident_id)
                danger_at = self.citizen_danger.last_at(inc)
                status = verification_status(inc)
                if inc.state in (S.RESOLVED, S.REJECTED) or (
                    status != VerificationStatus.CHUA_XAC_MINH and safe_at is None and danger_at is None
                ):
                    continue
                waiting = max(0, int((now - inc.first_reported_at).total_seconds() // 60))
                # F13 FR-015: ca chờ người này đánh giá thì không nói mức, và lên đầu theo giờ chờ để thứ tự cũng không nói
                hide = bool(self.blind.hides(inc, actor.actor_id))
                rows.append(
                    (
                        not hide,
                        0 if hide else sort_key(inc)[0],
                        0.0 if hide else inc.credibility,
                        -waiting,
                        inc.incident_id,
                        {
                            "incident_id": inc.incident_id,
                            "priority": inc.triage.category.value if inc.triage and not hide else None,
                            "credibility": None if hide else inc.credibility,
                            "waiting_minutes": waiting,
                            "verification": status.value,
                            "flags": sorted({f.kind.value for f in inc.source_flags}),
                            # F16: người giữ mã phiếu báo "đã an toàn"; gọi lại xác nhận rồi mới đóng
                            "citizen_reported_safe_at": safe_at.isoformat() if safe_at else None,
                            "citizen_reported_danger_at": danger_at.isoformat() if danger_at else None,
                        },
                    )
                )
            return [row[-1] for row in sorted(rows, key=lambda r: r[:-1])]

    def split_report(self, incident_id: str, report_id: str, reason: str, actor: Actor) -> dict[str, Any]:
        """Người trực tách một tin khỏi sự vụ sang sự vụ mới (F09 GĐ0, research.md R5).

        Sự vụ gốc được dựng lại từ các tin còn lại và xếp lại (sàn P1 giữ P1); đang điều động thì giữ vị trí và đội,
        kèm cảnh báo. Sự vụ mới đi lại các bước tiếp nhận, có mã phiếu mới, được xếp mức và người báo nhận tin "đã
        nhận yêu cầu". Lịch sử gộp giữ nguyên (nhật ký chỉ ghi thêm); cặp gốc, mới không bị gộp hay gắn cờ lại.
        """
        with self.store.lock:
            origin = self.incident(incident_id)
            self.check_role("incident.split", actor, incident_id, "tách tin khỏi sự vụ")
            reason = reason.strip()
            if len(reason) < 3:
                raise ValueError("cần lý do tách (ít nhất 3 ký tự)")
            if report_id not in origin.report_ids:
                raise ValueError(f"tin {report_id} không thuộc sự vụ {origin.ticket_code or incident_id}")
            if len(origin.report_ids) < 2:
                raise ValueError("sự vụ chỉ có một tin, không tách được")
            now = self.now()
            moved = next(r for r in origin.requests if r.report_id == report_id)
            rest = [r for r in origin.requests if r.report_id != report_id]
            keep_location = origin.state in _DISPATCHING
            keep_pin = not keep_location and _pinned_place(origin) is not None
            moved_label = origin.excluded_reports.get(report_id)  # F10 GĐ1: đọc trước khi dựng lại sự vụ gốc
            moved_flags = [
                f.model_copy(update={"report_ids": [report_id]})
                for f in origin.source_flags
                if report_id in f.report_ids
            ]
            located_before = origin.location
            rebuild_from_requests(origin, rest, now, keep_location=keep_location or keep_pin)
            restore_edits(self, origin)
            if origin.location != located_before:
                refresh_zone_evidence(origin, self.flood, now, "vị trí sau khi tách tin")
            origin.first_reported_at = min(
                r.received_at for r in rest
            )  # sau gộp tay, tin đầu có thể không đứng đầu
            origin.evidence = [e for e in origin.evidence if not _evidence_of_report(e, report_id)]
            # đếm lại sau khi bỏ bằng chứng của tin vừa tách
            origin.independent_sources = count_sources(origin)
            # Sự vụ kiểm tra hộ (F38) có yêu cầu không xuất phát từ tin nhắn: không có văn bản để gộp trùng
            self.dedup.rebuild(
                origin.incident_id,
                (
                    (m.text, m.address_hint)
                    for r in rest
                    if (m := self.store.messages.get(r.report_id)) is not None
                ),
            )

            new = new_incident(moved)
            if moved_label is not None:
                new.excluded_reports = {report_id: moved_label}
                new.source_flags = moved_flags
                new.independent_sources = count_sources(new)
            new.split_from = origin.incident_id
            new.ticket_code = self._new_ticket()
            self.store.incidents[new.incident_id] = new
            self.store.tickets[new.ticket_code] = new.incident_id
            self.store.msg_to_incident[report_id] = new.incident_id
            self._merge_reasons.pop(report_id, None)  # tin không còn nằm trong sự vụ mà nó từng được gộp vào
            # Mã phiếu riêng của tin (F05) đi theo tin sang sự vụ mới. Biên nhận chỉ sống trong phiên: sau khi khởi động
            # lại, ``_receipt_for`` dựng lại nó từ bản ghi ``MSG:RECEIVED`` (tin cũ không có mã riêng thì bỏ qua).
            if report_id in self.intake_queue.receipts or report_id in self._logged_ticket_codes():
                self._receipt_for(report_id)
                moved_receipt = self.intake_queue.link(report_id, new.incident_id, primary=False)
                self.store.tickets[moved_receipt.ticket_code] = new.incident_id
                self.reply_router.move(origin.incident_id, new.incident_id, moved_receipt.ticket_code)
            why = f"tách khỏi sự vụ {origin.ticket_code}: {reason}"
            # các bước tiếp nhận là của hệ thống (bảng tác nhân); người tách được ghi ở bản ghi SPLIT
            self._walk(new, [S.NORMALISED], SYSTEM, why)
            if (place := _needs_place(moved.location)) is not None:
                self._walk(new, [S.NEED_INFO], SYSTEM, place)
            else:
                self._walk(new, [S.CLUSTERED, S.UNCONFIRMED], SYSTEM, why)
            if (split_msg := self.store.messages.get(report_id)) is not None:
                self.dedup.remember(new.incident_id, split_msg.text, split_msg.address_hint)
            self.dedup.forbid_pair(origin.incident_id, new.incident_id)
            new.evidence = evidence_for_report(new, moved, self.flood, now)
            give_back(self, origin, new, report_id)

            warnings = (
                ["Vị trí sự vụ gốc giữ nguyên vì đang điều động; đội và phương án không đổi"]
                if keep_location
                else ["Sự vụ gốc giữ vị trí người trực đã ghim; kiểm lại nếu điểm đó là của tin vừa tách"]
                if keep_pin
                else []
            )
            self.ledger.append(
                actor_kind=actor.kind,
                actor_id=actor.actor_id,
                action="SPLIT",
                incident_id=origin.incident_id,
                payload={
                    "report_id": report_id,
                    "new_incident_id": new.incident_id,
                    "new_ticket_code": new.ticket_code,
                    "reason": reason,  # F02 che số trong lý do
                    "role": actor.role.value if actor.role else None,
                    "origin_kept_location": keep_location,
                },
                at=now,
            )
            self._retriage(origin)
            self._retriage(new)
            self.step_notify(new.incident_id, is_new=True)
            return {
                "origin": {
                    "incident_id": origin.incident_id,
                    "ticket_code": origin.ticket_code,
                    "report_count": len(origin.report_ids),
                    "priority": origin.triage.category.value if origin.triage else None,
                },
                "new": {
                    "incident_id": new.incident_id,
                    "ticket_code": new.ticket_code,
                    "state": new.state.value,
                    "priority": new.triage.category.value if new.triage else None,
                },
                "warnings": warnings,
            }

    def merge_incidents(self, kept_id: str, absorb_id: str, reason: str, actor: Actor) -> dict[str, Any]:
        """Người trực gộp tay sự vụ ``absorb_id`` vào ``kept_id`` (F09 GĐ1, AC-F09-18).

        Tin của sự vụ bị gộp dồn về sự vụ giữ lại; mức của sự vụ giữ lại không thấp hơn mức cao nhất của hai sự vụ.
        Sự vụ bị gộp được chính người đó đóng qua máy trạng thái (research.md R6: REVIEW rồi REJECTED, lý do "đã gộp
        vào <mã phiếu>"; chờ xác nhận ở F09 T028), mã phiếu cũ vẫn tra được và trỏ sang sự vụ giữ lại. Đảo ngược bằng
        ``split_report``. Một bản ghi MANUAL_MERGE.
        """
        with self.store.lock:
            kept, absorbed = self.incident(kept_id), self.incident(absorb_id)
            self.check_role("incident.merge", actor, kept_id, "gộp tay hai sự vụ")
            self.check_scope(
                "incident.merge", actor, absorb_id
            )  # sự vụ bị gộp sẽ đóng: cũng phải thuộc phạm vi
            reason = reason.strip()
            if len(reason) < 3:
                raise ValueError("cần lý do gộp (ít nhất 3 ký tự)")
            if kept is absorbed:
                raise ValueError("không gộp một sự vụ vào chính nó")
            if absorbed.state not in (S.TRIAGED, S.REVIEW):
                raise ValueError(
                    f"chỉ gộp được sự vụ đang chờ điều động (TRIAGED hoặc REVIEW); sự vụ "
                    f"{absorbed.ticket_code or absorb_id} đang ở {absorbed.state.value}"
                )
            if kept.state in (S.RESOLVED, S.REJECTED):
                raise ValueError(f"sự vụ giữ lại đã đóng ({kept.state.value})")
            closing = f"đã gộp vào {kept.ticket_code}: {reason}"
            self.policy.enforce(  # POL-005: đóng sự vụ có dấu hiệu tính mạng phải do người có vai, có lý do
                ProposedAction(
                    action="DAT_TRANG_THAI",
                    actor_kind=actor.kind,
                    actor_id=actor.actor_id,
                    actor_role=actor.role,
                    incident_id=absorb_id,
                    payload={
                        "to": "REJECTED",
                        "rule_hits": absorbed.triage.rule_hits if absorbed.triage else [],
                        "reason": closing,
                    },
                )
            )
            now = self.now()
            moved = list(absorbed.report_ids)
            kept.excluded_reports = {**kept.excluded_reports, **absorbed.excluded_reports}
            kept.source_flags = _merge_source_flags(kept.source_flags, absorbed.source_flags)
            pin, own_pin, located_before = _pinned_place(absorbed), _pinned_place(kept), kept.location
            if own_pin is not None:
                # điểm ghim của sự vụ giữ lại cũng theo tin của nó, để tách ra thì về đúng nhà
                kept.requests = [r.model_copy(update={"location": own_pin}) for r in kept.requests]
            for req in absorbed.requests:
                if (
                    pin is not None
                ):  # điểm người trực đã ghim đi theo tin: sang sự vụ giữ lại, và theo ra nếu sau này tách
                    req = req.model_copy(update={"location": pin})
                merge_into(kept, self._one_wording(kept, req), now)
                self.store.msg_to_incident[req.report_id] = kept_id
                if (
                    absorbed_msg := self.store.messages.get(req.report_id)
                ) is not None:  # F38: sự vụ kiểm tra
                    self.dedup.remember(kept_id, absorbed_msg.text, absorbed_msg.address_hint)
            # Chờ tính từ tin đầu tiên của hai sự vụ: cảnh báo P1 quá hạn (I4) không đếm lại từ đầu
            kept.first_reported_at = min(kept.first_reported_at, absorbed.first_reported_at)
            kept.evidence = [
                *kept.evidence,
                *(e for e in absorbed.evidence if any(_evidence_of_report(e, r) for r in moved)),
            ]
            carry_over(self, absorbed, kept)
            if kept.location is not located_before:
                refresh_zone_evidence(kept, self.flood, now, "vị trí tốt hơn từ sự vụ đã gộp")
            # cờ giữa hai sự vụ đã được người xử lý: bỏ ở cả hai phía
            kept.possible_duplicates = [c for c in kept.possible_duplicates if c.incident_id != absorb_id]
            absorbed.possible_duplicates = [
                c for c in absorbed.possible_duplicates if c.incident_id != kept_id
            ]
            floor, own = _higher_priority(kept.triage, absorbed.triage), kept.triage
            if (
                floor is None
                and own is not None
                and own.category != Priority.P1
                and own.decided_by != ActorKind.HUMAN
            ):
                # tin vừa dời sang làm điểm tụt (ví dụ "nước đang rút"): lệnh gộp không hạ mức của sự vụ giữ lại
                floor = _higher_priority(self._score(kept, now)[0], own)
            if floor is not None:  # sàn mức do người gộp đặt: lần xếp lại dưới đây không hạ dưới mức này
                kept.triage = floor.model_copy(
                    update={
                        "incident_id": kept_id,
                        "decided_by": ActorKind.HUMAN,
                        "override_reason": f"giữ mức cao nhất khi gộp tay sự vụ {absorbed.ticket_code}: {reason}",
                    }
                )
            self.reply_router.move(absorb_id, kept_id)
            self.dedup.retire(absorb_id)
            absorbed.merged_into = kept_id
            self.households.move_links(
                absorb_id, kept_id, actor
            )  # F38: hộ đi theo tin, trước khi sự vụ cũ đóng
            path = [S.REVIEW, S.REJECTED] if absorbed.state == S.TRIAGED else [S.REJECTED]
            self._walk(absorbed, path, actor, closing)
            self._review_open.discard(absorb_id)
            self.ledger.append(
                actor_kind=actor.kind,
                actor_id=actor.actor_id,
                action="MANUAL_MERGE",
                incident_id=kept_id,
                payload={
                    "absorbed_incident_id": absorb_id,
                    "absorbed_ticket_code": absorbed.ticket_code,
                    "moved_report_ids": moved,
                    "reason": reason,  # F02 che số trong lý do
                    "role": actor.role.value if actor.role else None,
                    "priority_floor": floor.category.value if floor else None,
                },
                at=now,
            )
            if kept.state == S.NEED_INFO and _needs_place(kept.location) is None:
                # vị trí tới từ sự vụ bị gộp: rời NEED_INFO như khi ghim, kẻo sự vụ P1 không bao giờ được đề xuất đội
                self._walk(
                    kept, [S.NORMALISED, S.CLUSTERED, S.UNCONFIRMED], actor, "có vị trí từ sự vụ đã gộp"
                )
            # Như khi tin tự gộp (FR-010): sự vụ giữ lại đang STALE hay đã bác bỏ thì tin vừa dời sang mở lại nó
            for req in absorbed.requests:
                self._after_new_info(kept, req)
            self._retriage(kept)
            self._emit(absorbed)
            return {
                "kept": {
                    "incident_id": kept_id,
                    "ticket_code": kept.ticket_code,
                    "report_count": len(kept.report_ids),
                    "priority": kept.triage.category.value if kept.triage else None,
                },
                "absorbed": {
                    "incident_id": absorb_id,
                    "ticket_code": absorbed.ticket_code,
                    "state": absorbed.state.value,
                },
            }

    def set_location(
        self,
        incident_id: str,
        lat: float,
        lon: float,
        actor: Actor,
        note: str = "",
        *,
        source: LocationSource = "ghim",
        provider: str | None = None,
        label: str | None = None,
        place_ref: str | None = None,
        resolution: LocationResolution | None = None,
    ) -> dict[str, Any]:
        """Người trực đặt vị trí: ``ghim`` (kéo ghim, coi như tọa độ) hoặc ``goi_y_dia_chi`` (chọn gợi ý).

        Xã của điểm mới tính lại theo ranh giới (F08 FR-015). Gợi ý chỉ ở cấp xã thì điểm là tâm một xã, có thể là xã cũ,
        nên xã lấy từ nhãn bằng danh bạ cục bộ. Độ phân giải và độ tin cậy theo đúng gợi ý (thôn ≠ tọa độ). Nhật ký ghi xã
        trước và sau, nguồn và nhà cung cấp.
        """
        with self.store.lock:
            inc = self.incident(incident_id)
            self.check_role("incident.review", actor, incident_id, "ghim vị trí")
            area = self.resolver.area
            in_area = area.contains(lat, lon)
            if in_area is False:  # hợp đồng C2: không đưa sự vụ ngoài địa bàn vào hàng điều đội
                other = area.neighbour_at(lat, lon)
                where = f"thuộc {other.name}, {other.province}," if other else "nằm"
                raise ValueError(
                    f"{OUT_OF_AREA_VI}: điểm ghim {where} ngoài địa bàn hoạt động"
                    f" ({', '.join(self.settings.operating_provinces)}). Kiểm tra lại vị trí; sự vụ ở tỉnh khác cần"
                    " chuyển cho địa phương đó."
                )
            old = inc.location
            commune = (old.commune_code, old.commune_name, old.province_name, old.old_admin_text)
            if source == "goi_y_dia_chi":
                res = (
                    resolution
                    if resolution is not None and resolution in _PICK_CONFIDENCE
                    else LocationResolution.THON_TO
                )
                conf = _PICK_CONFIDENCE[res]
                admin = self.resolver.resolve(label) if label else None
                if admin is not None and admin.score >= 2:
                    commune = (
                        admin.ward_code,
                        admin.ward,
                        admin.province,
                        admin.old_text or old.old_admin_text,
                    )
                raw = label or note or "chọn từ gợi ý địa chỉ"
                radius = (
                    area.radius_of(commune[0]) if res == LocationResolution.XA else _PICK_UNCERTAINTY_M[res]
                )
            else:
                res, conf, raw = LocationResolution.TOA_DO, 0.95, note or "ghim vị trí bởi người trực"
                radius = PIN_UNCERTAINTY_M
            inside = area.commune_at(lat, lon) if res != LocationResolution.XA else None
            if inside is not None and inside.code != commune[0]:
                commune = (inside.code, inside.name, inside.province, None)  # tên cũ là của xã kia
            inc.location = Location(
                raw_text=raw[:300],
                lat=lat,
                lon=lon,
                plus_code=pluscode.encode(lat, lon),  # F08 mục 3: điểm thật, đội đọc được qua điện thoại
                commune_code=commune[0],
                commune_name=commune[1],
                province_name=commune[2],
                old_admin_text=commune[3],
                resolution=res,
                confidence=conf,
                uncertainty_m=radius,
                in_area=in_area,
            )
            self.ledger.append(
                actor_kind=actor.kind,
                actor_id=actor.actor_id,
                action="SET_LOCATION",
                incident_id=incident_id,
                # AC-F02-10: không tọa độ thô trong nhật ký (không xóa được); tọa độ đầy đủ chỉ ở kho sự vụ. Chọn gợi ý
                # địa chỉ (#16) ghi thêm nguồn và nhà cung cấp, không ghi nhãn hay mã địa điểm (tra ngược ra tọa độ).
                payload={
                    "from": old.resolution.value,
                    "to": inc.location.resolution.value,
                    "commune_from": old.commune_code,
                    "commune_code": inc.location.commune_code,
                    "loc_hash": self.vault.location_hash(lat, lon),
                    "source": source,
                    **({"provider": provider} if source == "goi_y_dia_chi" and provider else {}),
                },
                at=self.now(),
            )
            # F10 T034: bằng chứng vùng ngập theo điểm ghim; bằng chứng cũ được giữ với nhãn đã thay (AC-F10-21)
            refresh_zone_evidence(inc, self.flood, self.now(), PINNED_BY_VI)
            self.households.auto_link(incident_id)  # F38 R-04: vị trí mới có thể khớp đúng một hộ
            self.voice.settle_flags(inc, {"location"}, "corrected")  # F20 AC-F20-16
            if inc.state == S.NEED_INFO:
                self._walk(inc, [S.NORMALISED, S.CLUSTERED, S.UNCONFIRMED], actor, "người trực ghim vị trí")
            self._retriage(inc)
            return self._view(inc, detail=True, viewer=actor.actor_id)

    # ------------------------------------------------------------------ leo thang (F01 US6, AC-F01-10, AC-F01-21)
    def escalate(self, incident_id: str, reason: str, actor: Actor) -> dict[str, Any]:
        """Người chỉ huy đề nghị cấp trên hỗ trợ: ``TRIAGED → ESCALATED`` (I4)."""
        return self._human_move(
            incident_id, S.ESCALATED, reason, actor, "incident.escalate", "đề nghị cấp trên hỗ trợ"
        )

    def return_to_queue(self, incident_id: str, reason: str, actor: Actor) -> dict[str, Any]:
        """Người chỉ huy rút đề nghị: ``ESCALATED → TRIAGED``, sự vụ về hàng chờ xã và được xét ở lần đề xuất kế tiếp."""
        return self._human_move(
            incident_id,
            S.TRIAGED,
            reason,
            actor,
            "incident.return_to_queue",
            "trả sự vụ về hàng chờ xã",
            S.ESCALATED,
        )

    def resolve_escalated(self, incident_id: str, reason: str, actor: Actor) -> dict[str, Any]:
        """Người xác nhận người dân đã an toàn: ``ESCALATED → RESOLVED``."""
        return self._human_move(
            incident_id,
            S.RESOLVED,
            reason,
            actor,
            "incident.resolve",
            "đóng sự vụ đã đề nghị cấp trên hỗ trợ",
            S.ESCALATED,
        )

    # ------------------------------------------------------------------ chuyển giao (F14 US6, AC-F14-20, FR-018)
    def _handover_table_path(self) -> Path:
        return self.settings.data_dir / "reference" / "handover_targets.json"

    def handover_card(self, incident_id: str, actor: Actor) -> dict[str, Any]:
        """Gợi ý nơi tiếp nhận và lập thẻ chuyển giao. Chỉ đọc: không gửi, không gọi, không ghi nhật ký.

        Bảng được đọc lại mỗi lần, nên sửa bảng (kể cả lần Vai A duyệt) có hiệu lực không cần khởi động lại."""
        with self.store.lock:
            self.check_role("incident.handover", actor, incident_id)
            inc = self.incident(incident_id)
            hide = bool(self.blind.hides(inc, actor.actor_id))
            table = load_table(self._handover_table_path())
            card = build_card(inc, table, hide_proposal=hide)
            return card.model_copy(update={"handed_over": self._handovers(inc, table)}).model_dump(
                mode="json"
            )

    def _handovers(self, inc: Incident, table: HandoverTable) -> list[HandoverRecord]:
        """Các lần đã chuyển giao của sự vụ, đọc từ nhật ký theo thứ tự ghi."""
        names = {t.target: t.name_vi for t in table.targets}
        return [
            HandoverRecord(
                target=(target := str(e.payload.get("target", ""))),
                target_name_vi=names.get(target, target),
                handed_over_by=str(e.payload.get("handed_over_by") or e.actor_id),
                at=e.at,
            )
            for e in self.ledger.for_incident(inc.incident_id)
            if e.action == "HANDOVER"
        ]

    def record_handover(self, incident_id: str, target: str, actor: Actor, note: str = "") -> dict[str, Any]:
        """Cán bộ đã gọi nơi nhận và bấm "Đã chuyển": ghi ``HANDOVER`` (nơi nhận, người chuyển, thời điểm).

        Sự vụ giữ nguyên trạng thái và tiếp tục được theo dõi tới khi đóng; hệ thống không gửi gì cho nơi nhận. Ghi
        chú của người bị che số điện thoại trước khi vào nhật ký."""
        with self.store.lock:
            self.check_role("incident.handover", actor, incident_id)
            inc = self.incident(incident_id)
            table = load_table(self._handover_table_path())
            chosen = table.get(target)
            hide = bool(self.blind.hides(inc, actor.actor_id))
            # Bấm "Đã chuyển" lại cho cùng nơi nhận (bấm đúp, mạng chậm): đúng một bản ghi (AC-F12-20); trả lại thẻ đã
            # ghi. Chuyển thêm sang nơi khác là việc khác, có bản ghi riêng.
            done = next(
                (
                    e
                    for e in self.ledger.for_incident(inc.incident_id)
                    if e.action == "HANDOVER" and e.payload.get("target") == chosen.target
                ),
                None,
            )
            if done is not None:
                return (
                    build_card(inc, table, hide_proposal=hide)
                    .model_copy(
                        update={
                            "target": chosen.target,
                            "target_name_vi": chosen.name_vi,
                            "call": chosen.call,
                            "handed_over_by": done.payload.get("handed_over_by"),
                            "at": done.at,
                            "handed_over": self._handovers(inc, table),
                        }
                    )
                    .model_dump(mode="json")
                )
            now = self.now()
            clean_note, _ = redact_phones(strip_invisible(note).strip(), self.vault)
            self.ledger.append(
                actor_kind=actor.kind,
                actor_id=actor.actor_id,
                action="HANDOVER",
                incident_id=inc.incident_id,
                payload={
                    "target": chosen.target,
                    "handed_over_by": actor.actor_id,
                    "role": actor.role.value if actor.role else None,
                    "table_version": table.version,
                    "suggested": table.suggest(inc.hazards) is chosen,
                    "note": clean_note,
                },
                at=now,
            )
            card = build_card(inc, table, hide_proposal=hide).model_copy(
                update={
                    "target": chosen.target,
                    "target_name_vi": chosen.name_vi,
                    "call": chosen.call,
                    "handed_over_by": actor.actor_id,
                    "at": now,
                    "handed_over": self._handovers(inc, table),
                }
            )
            self._emit(inc)
            return card.model_dump(mode="json")

    # ------------------------------------------------------------------ vùng chặn đường (F23 US4, routing-api mục 2–4)
    def _closures_file(self) -> Path:
        return self.settings.state_dir / "closures.jsonl"

    def _load_closures(self) -> None:
        """Lớp chặn lúc khởi động: vùng ngập lưu sẵn (đúng tệp đang dùng làm bằng chứng), rồi phát lại tệp vùng do
        người vẽ (chỉ nối thêm, lý do đã che).

        Tệp hỏng ở bất kỳ dòng nào thì không dùng vùng người vẽ nào (``closures_restored = False``, màn điều động báo
        chưa khôi phục): lớp đang dùng chỉ là vùng ngập lưu sẵn, và ``closures_snapshot`` nói đúng lớp đó."""
        now = self.now()
        flood_path = self.flood.path  # None: không có lớp ngập nào
        try:
            fc = json.loads(flood_path.read_text(encoding="utf-8")) if flood_path else {"features": []}
            base = layer_from_flood_geojson(fc, CLOSURE_LAYER_ID, created_at=now)
        except (ValueError, KeyError, TypeError):
            log.exception("lớp vùng ngập không dựng được thành lớp chặn: %s", flood_path)
            base = ClosureLayer.build(CLOSURE_LAYER_ID, [], created_at=now)
        self.closures, self.closures_restored = base, True
        path = self._closures_file()
        if not path.is_file():
            return
        drawn: dict[str, ClosurePolygon] = {}
        try:
            for line in path.read_text(encoding="utf-8").splitlines():
                if not line.strip():
                    continue
                rec = json.loads(line)
                if rec["op"] == "THEM":
                    poly = ClosurePolygon.model_validate(rec["polygon"])
                    drawn[poly.closure_id] = poly
                elif rec["op"] == "GO":
                    drawn.pop(rec["closure_id"])
                else:
                    raise ValueError(f"thao tác lạ {rec['op']!r}")
            layer = ClosureLayer.build(
                CLOSURE_LAYER_ID,
                [*base.polygons, *drawn.values()],
                flood_source_version=base.flood_source_version,
                created_at=now,
            )
        except (ValueError, KeyError, TypeError):
            log.exception("không khôi phục được vùng chặn do người vẽ từ %s", path)
            self.closures_restored = False
            return
        self.closures = layer

    def _persist_closure(self, record: dict[str, Any]) -> None:
        path = self._closures_file()
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(record, ensure_ascii=False) + "\n")
            fh.flush()

    def _flag_pending_plans(self) -> list[str]:
        flagged: list[str] = []
        for plan_id, plan in list(self.store.plans.items()):
            if plan.status == "DE_XUAT":
                self.store.plans[plan_id] = plan.model_copy(update={"closures_changed": True})
                flagged.append(plan_id)
        return flagged

    def _closures_changed(self, flagged: list[str], now: datetime) -> None:
        self.store.emit(
            "closures.changed",
            now,
            {"closures_snapshot": closures_snapshot(self.closures), "pending_plans_flagged": flagged},
        )

    def closures_view(self) -> dict[str, Any]:
        """``GET /api/reference/closures``: GeoJSON, không có ``reason`` hay ``drawn_by``."""
        layer = self.closures
        return {
            "type": "FeatureCollection",
            "layer_id": layer.layer_id,
            "content_hash": layer.content_hash,
            "closures_snapshot": closures_snapshot(layer),
            "restored": self.closures_restored,
            "features": [
                {
                    "type": "Feature",
                    "properties": {
                        "closure_id": p.closure_id,
                        "kind": p.kind,
                        "source": p.source,
                        "depth_class": p.depth_class,
                        "captured_at": p.captured_at.isoformat() if p.captured_at else None,
                        "label_vi": "Vùng chặn do người vẽ" if p.kind == "nguoi_ve" else "Vùng ngập lưu sẵn",
                    },
                    "geometry": {"type": "Polygon", "coordinates": [[list(v) for v in r] for r in p.rings]},
                }
                for p in layer.polygons
            ],
        }

    def add_closure(self, ring: list[list[float]], reason: str, actor: Actor) -> dict[str, Any]:
        """Người trực hoặc người chỉ huy thêm vùng chặn đường. Cùng đa giác đã có thì trả mã cũ, không ghi gì."""
        with self.store.lock:
            self.check_role("closure.edit", actor, None)
            clean, _ = redact_phones(strip_invisible(reason).strip(), self.vault)
            if not clean:
                raise ClosureRejectedError("vùng chặn đường phải có lý do")
            try:
                points = [(float(x), float(y)) for x, y in ring]
            except (TypeError, ValueError):
                raise ClosureRejectedError("đa giác phải là danh sách cặp [kinh độ, vĩ độ]") from None
            canon = json.dumps([[round(x, 6), round(y, 6)] for x, y in points], separators=(",", ":"))
            closure_id = "cl-" + hashlib.sha256(canon.encode()).hexdigest()[:10]
            if any(p.closure_id == closure_id for p in self.closures.polygons):
                return {
                    "created": False,
                    "closure_id": closure_id,
                    "closures_snapshot": closures_snapshot(self.closures),
                    "pending_plans_flagged": [],
                }
            now = self.now()
            try:
                poly = ClosurePolygon(
                    closure_id=closure_id,
                    kind="nguoi_ve",
                    rings=[points],
                    source="nguoi_ve",
                    captured_at=now,
                    drawn_by=actor.actor_id,
                    reason=clean,
                )
            except ValidationError as exc:
                raise ClosureRejectedError(
                    "; ".join(e["msg"].removeprefix("Value error, ") for e in exc.errors())
                ) from None
            layer = add_closure_to_layer(self.closures, poly, self.resolver.area, created_at=now)
            self._persist_closure(
                {"op": "THEM", "at": now.isoformat(), "polygon": poly.model_dump(mode="json")}
            )
            self.closures = layer
            flagged = self._flag_pending_plans()
            snap = closures_snapshot(layer)
            self.ledger.append(
                actor_kind=actor.kind,
                actor_id=actor.actor_id,
                action="CLOSURE:THEM",
                payload={
                    "closure_id": closure_id,
                    "closures_snapshot": snap,
                    "reason_hash": hashlib.sha256(clean.encode("utf-8")).hexdigest(),
                    "vertices": len(points),
                    "pending_plans_flagged": flagged,
                },
                at=now,
            )
            self._closures_changed(flagged, now)
            return {
                "created": True,
                "closure_id": closure_id,
                "closures_snapshot": snap,
                "pending_plans_flagged": flagged,
            }

    def remove_closure(self, closure_id: str, reason: str, actor: Actor) -> dict[str, Any]:
        """Gỡ vùng chặn do người vẽ. Vùng ngập lưu sẵn chỉ đổi khi thay lớp dữ liệu (409)."""
        with self.store.lock:
            self.check_role("closure.edit", actor, None)
            target = next((p for p in self.closures.polygons if p.closure_id == closure_id), None)
            if target is None:
                raise NotFoundError(closure_id)
            if target.kind != "nguoi_ve":
                raise ValueError("vùng ngập lưu sẵn chỉ đổi khi thay lớp dữ liệu")
            clean, _ = redact_phones(strip_invisible(reason).strip(), self.vault)
            if not clean:
                raise ClosureRejectedError("gỡ vùng chặn đường phải có lý do")
            now = self.now()
            layer = ClosureLayer.build(
                self.closures.layer_id,
                [p for p in self.closures.polygons if p.closure_id != closure_id],
                flood_source_version=self.closures.flood_source_version,
                created_at=now,
            )
            self._persist_closure({"op": "GO", "at": now.isoformat(), "closure_id": closure_id})
            self.closures = layer
            flagged = self._flag_pending_plans()
            snap = closures_snapshot(layer)
            self.ledger.append(
                actor_kind=actor.kind,
                actor_id=actor.actor_id,
                action="CLOSURE:GO",
                payload={
                    "closure_id": closure_id,
                    "closures_snapshot": snap,
                    "reason_hash": hashlib.sha256(clean.encode("utf-8")).hexdigest(),
                    "pending_plans_flagged": flagged,
                },
                at=now,
            )
            self._closures_changed(flagged, now)
            return {"closure_id": closure_id, "closures_snapshot": snap, "pending_plans_flagged": flagged}

    def _human_move(
        self,
        incident_id: str,
        to: IncidentState,
        reason: str,
        actor: Actor,
        op: str,
        action_vi: str,
        only_from: IncidentState | None = None,
    ) -> dict[str, Any]:
        """Một quyết định của người, một lần ``transition()``: kiểm vai (F26) → lý do → chuyển. Sai bước nào thì sự vụ
        không đổi; sai vai còn có đúng một bản ghi ``AUTH:TU_CHOI``."""
        with self.store.lock:
            inc = self.incident(incident_id)
            self.check_role(op, actor, incident_id, action_vi)
            if not reason.strip():
                raise ValueError(f"cần ghi lý do để {action_vi}")
            if only_from is not None and inc.state != only_from:
                # Cùng đích có thể tới từ trạng thái khác (TRIAGED từ PROPOSED, RESOLVED từ STALE); thao tác này chỉ
                # dành cho sự vụ đang ở ``only_from``, nên từ chối bằng chính lỗi của bảng chuyển.
                raise TransitionError(f"{action_vi}: sự vụ đang ở {inc.state}, không phải {only_from}")
            self._walk(inc, [to], actor, reason.strip())
            if to == S.RESOLVED:
                self._review_open.discard(incident_id)
                inc.credibility, _ = credibility(inc)
            self._emit(inc)
            return self._view(inc, detail=True, viewer=actor.actor_id)

    def location_candidates(self, incident_id: str, requested_by: Actor) -> dict[str, Any]:
        """Ứng viên vị trí (cục bộ / bộ đệm / Goong) cho một sự vụ, do ``requested_by`` yêu cầu.

        Không giữ khóa kho khi gọi mạng: chụp vị trí và tin (đã che SĐT) dưới khóa, gọi ngoài khóa.
        Dòng nhật ký đứng tên người yêu cầu (ai khiến thẻ địa danh rút từ tin người dân rời hệ thống,
        Luật 91/2025), chỉ ghi băm truy vấn, nguồn và số kết quả — không ghi truy vấn thô.
        """
        with self.store.lock:
            inc = self.incident(incident_id)
            # cùng vai với ghim vị trí (F26): lời gọi có thể tốn lượt Goong và gửi thẻ địa danh ra ngoài
            self.check_role("incident.review", requested_by, incident_id, "tìm ứng viên vị trí")
            loc = inc.location.model_copy()
            texts: list[str] = []
            for r in inc.requests:
                msg = self.store.messages.get(r.report_id)
                if msg is not None:
                    texts += [t for t in (msg.address_hint, msg.text) if t]
        result = self.geo.candidates_for_incident(loc, texts)
        status = self.geo.status()
        self.ledger.append(
            actor_kind=requested_by.kind,
            actor_id=requested_by.actor_id,
            action="GEO:CANDIDATES",
            incident_id=incident_id,
            payload={
                "kind": "candidates",
                "requested_by": _actor_ref(requested_by),
                "service": GEO_ACTOR_ID,
                "provider": self.geo.provider,
                "sources": result.sources,
                "query_sha256": result.query_sha256,
                "result_count": len(result.items),
                "live_calls": result.live_calls,
                "cache_hits": result.cache_hits,
            },
            at=self.now(),
        )
        return {
            "incident_id": incident_id,
            "items": [c.to_dict() for c in result.items],
            "live_calls": result.live_calls,
            "cache_hits": result.cache_hits,
            "sources": result.sources,
            "note_vi": result.note_vi,
            "geo_active": status.active,
            "geo_reason_vi": status.reason_vi,
        }

    # ------------------------------------------------------------------ điều động
    def propose_dispatch(self, requested_by: Actor | None = None) -> dict[str, Any]:
        """Chạy solver và để kế hoạch ở DE_XUAT, hoặc KHONG_CO_LENH khi không giao được lệnh nào (C7).

        ``requested_by`` được ghi vào nhật ký (ai bấm đề xuất) và phải là cán bộ trực hoặc người chỉ huy (F26);
        ``None`` là hệ thống tự chạy bộ giải, như trước. Tuyến tránh ngập (F23) và ma trận Goong (#16, nếu bật) đều lấy
        NGOÀI khóa kho, và solver cũng chạy ngoài khóa trên bản chụp (``_solve_ahead``). Có tuyến tránh ngập thì không gọi Goong: tuyến
        của bộ định tuyến cục bộ đã tránh vùng ngập, Goong thì chưa."""
        if requested_by is not None:
            with self.store.lock:
                self.check_role("plan.propose", requested_by)
        flood = self._prefetch_routes()  # F23 R11: chờ bộ định tuyến NGOÀI khóa kho
        matrix = self._prefetch_matrix() if flood is None else None
        solved = self._solve_ahead(requested_by, flood, matrix)  # F14 SC-002: giải NGOÀI khóa, lúc lưu so lại
        with self.store.lock:
            self.automation.require_running()  # nút dừng: không sinh phương án mới (F13 AC-F13-21)
            thread = f"dispatch:{secrets.token_hex(5)}"
            self._propose_requester[thread] = requested_by
            self._propose_flood[thread] = flood
            if matrix is not None:
                self._propose_matrix[thread] = matrix
            self._propose_solved[thread] = solved
            try:
                with self._flow_root("Điều động") as root:
                    out = self.dispatch_graph.invoke(
                        {"thread": thread}, {"configurable": {"thread_id": thread}}
                    )
                    set_attrs(root, **{"cuunan.plan_id": out.get("plan_id")})
            finally:
                self._propose_requester.pop(thread, None)
                self._propose_flood.pop(thread, None)
                self._propose_matrix.pop(thread, None)
                self._propose_solved.pop(thread, None)
            view = self.plan_view(self.store.plans[out["plan_id"]])
        return self._explain_by_model(view["plan_id"]) or view

    def _explain_template(
        self,
        plan: DispatchPlan,
        reserved: Mapping[str, str],
        free: Sequence[Team],
        road: RoadTable | None,
        requester: Actor | None,
    ) -> PlanExplanation | None:
        """Lời theo mẫu cho phương án vừa lập (F14 T032), trong khóa kho. Lỗi ở đây không bao giờ chặn phương án."""
        try:
            inside = set(self._plan_incidents(plan))
            hidden = [iid for iid in inside if self.blind.masks_interrupt(self.incident(iid))]
            left_out = any(
                i.incident_id not in inside
                and i.assigned_team_id is None
                and i.state not in {S.RESOLVED, S.REJECTED}
                and i.triage is not None
                and (i.triage.category != Priority.P3 or self.blind.masks_interrupt(i))
                and self.sees(requester, i.incident_id)
                for i in self.store.incidents.values()
            )
            facts = plan_facts(
                plan,
                self.store.incidents,
                self.store.teams,
                reserved=reserved,
                hidden=hidden,
                free=free,
                road=road,
                left_out=left_out,
            )
            explanation = template_explanation(facts)
        except Exception:
            log.exception("không viết được lời diễn giải cho phương án %s", plan.plan_id)
            return None
        if self._explain_writer is not None:
            self._explain_facts[plan.plan_id] = facts
        return explanation

    def _explain_by_model(self, plan_id: str) -> dict[str, Any] | None:
        """Hỏi mô hình viết lại lời diễn giải, NGOÀI khóa kho: phương án đã lưu và đã báo bàn trực với câu theo mẫu.

        Chỉ trường ``explanation`` được thay, và chỉ khi phương án chưa ai quyết. Trả biểu diễn mới của phương án, hoặc
        ``None`` khi không đổi gì."""
        facts, writer = self._explain_facts.pop(plan_id, None), self._explain_writer
        if facts is None or writer is None:
            return None
        try:
            explanation, reason = explain_plan(
                facts,
                writer=writer,
                mode=self.mode,
                cloud_check=lambda text: self._cloud_text_check(text, "dieu-dong-dien-giai"),
                cache=self._explain_cache,
            )
        except Exception:
            log.exception("không hỏi được mô hình diễn giải cho phương án %s", plan_id)
            return None
        if explanation.source == ResultSource.RULES and reason is None:
            return None  # không có gì để hỏi (OFFLINE với mô hình ngoài máy, phương án rỗng, đang che mức)
        with self.store.lock:
            plan = self.store.plans.get(plan_id)
            if plan is None:  # phiên đã làm mới trong lúc chờ
                return None
            if reason is None and plan.status not in {"DE_XUAT", "KHONG_CO_LENH"}:
                explanation, reason = plan.explanation, "decided_first"
            now = self.now()
            self.ledger.append(
                actor_kind=ActorKind.SYSTEM,
                actor_id="dieu-dong-dien-giai",
                action="PLAN_EXPLANATION",
                payload={
                    "plan_id": plan_id,
                    "source": explanation.source.value if explanation else None,
                    "model_version": writer.model,
                    "reason": reason,
                    "explanation_hash": _explanation_hash(explanation),
                },
                at=now,
            )
            if reason is not None:
                return self.plan_view(plan)
            plan = plan.model_copy(update={"explanation": explanation})
            self.store.plans[plan_id] = plan
            self.store.emit("plan.proposed", now, self.plan_view(plan))
            return self.plan_view(plan)

    def _configured_router(self) -> Router | None:
        """``CUUNAN_ROUTER=local``: mạng đường dựng sẵn trong ``data/reference/road_graph`` (ADR-0010). Thiếu tệp thì vẫn
        có bộ định tuyến: mỗi lần đề xuất rơi về ước lượng, có cờ cắt vùng ngập và ghi đúng lý do.
        ``CUUNAN_ROUTER=valhalla``: dịch vụ cục bộ ở ``router_url`` qua ``cuunan.geo.valhalla`` (T013, Vai D). Mô-đun
        chưa có thì không có bộ định tuyến và phương án như GĐ0; nhãn trên màn điều động vẫn nói đúng."""
        if self.settings.router == "none":
            return None
        if self.settings.router == "local":
            local = LocalRoadRouter(
                self.settings.data_dir / "reference" / "road_graph",
                timeout_s=self.settings.router_timeout_s,
                # Xa mép hơn dung sai của phép kiểm lại, để tuyến đi sát vùng chặn không bị chính phép kiểm đó loại
                clearance_m=self.settings.closure_tolerance_m + 5.0,
            )
            if local.missing():
                log.warning("CUUNAN_ROUTER=local nhưng %s; nơi đó dùng ước lượng", local.missing())
            return local
        try:
            module = importlib.import_module("cuunan.geo.valhalla")
            return module.ValhallaRouter(self.settings.router_url, timeout_s=self.settings.router_timeout_s)
        except (ImportError, AttributeError):
            log.warning(
                "CUUNAN_ROUTER=%s nhưng chưa có bộ nối dịch vụ định tuyến; dùng ước lượng",
                self.settings.router,
            )
            return None

    def _not_reached(self) -> frozenset[tuple[str, str]]:
        """Cặp (đội, sự vụ) mà đội đã đi và báo không tiếp cận được, đọc từ thẻ nhiệm vụ đã thu hồi."""
        return (
            frozenset(
                (c.team_id, c.incident_id)
                for c in self.store.cards.values()
                if c.revoked_reason in NOT_REACHED_REASONS
            )
            | self.team_presses.not_reached()
        )

    def _prefetch_routes(self) -> FloodRouting | None:
        """Chụp đội, sự vụ và lớp chặn dưới khóa, rồi hỏi bộ định tuyến ngoài khóa (F23 R11)."""
        router = self.router
        if router is None:
            return None
        with self.store.lock:
            teams = list(self.store.teams.values())
            incidents = [i.model_copy() for i in self.store.incidents.values()]
            layer = self.closures
        flood = prefetch_routes(
            router,
            layer,
            teams,
            incidents,
            max_km=self.settings.dispatch_max_km,
            tolerance_m=self.settings.closure_tolerance_m,
        )
        self._router_last = flood
        return flood

    def _prefetch_matrix(self) -> PrefetchedMatrix | None:
        """Chụp bài toán dưới khóa kho, gọi Goong ngoài khóa (#16). ``None``: solver dùng bảng theo đường hoặc ước lượng.

        Bài toán gồm mọi sự vụ ``step_propose`` có thể đưa vào bộ giải (chờ điều động và P1 chờ người xem lại); thừa vài
        ô không sao vì solver tra từng cặp điểm.

        F23 T032 (AC-F23-14): lớp chặn có đa giác trong vùng hoạt động thì đội đường bộ không dùng Goong (Goong không
        tránh vùng ngập): không gọi mạng, nhãn nói lý do. Lớp chụp cùng lúc với bài toán."""
        if self.routing is None:
            return None
        with self.store.lock:
            blocked = CLOSURES_REASON if closures_block_online(self.closures, self.resolver.area) else None
            candidates = [
                i
                for i in self.store.incidents.values()
                if (
                    i.state in {S.TRIAGED, S.ESCALATED}
                    or (i.state == S.REVIEW and i.triage is not None and i.triage.category == Priority.P1)
                )
                and self._routable(i)
            ]
            req = matrix_request(
                candidates, list(self.store.teams.values()), max_km=self.settings.dispatch_max_km
            )
        return self.routing.prefetch(req, blocked_reason=blocked) if req is not None else None

    def _routable(self, inc: Incident, *, record: bool = True) -> bool:
        """POL-010 (F18 T035): đã qua bước kiểm chứng là đã có điểm tin cậy (quyết định xếp mức) và sổ bằng chứng.
        ``record=False``: không ghi lần chặn vào nhật ký (lần chụp để giải trước; lúc lưu sẽ kiểm lại và ghi)."""
        return self.policy.check(
            ProposedAction(
                action="GIAO_NHIEM_VU",
                actor_kind=ActorKind.SYSTEM,
                actor_id="solver",
                incident_id=inc.incident_id,
                payload={"stage": "de_xuat", "verified": bool(inc.evidence) and inc.triage is not None},
            ),
            record=record,
        ).allowed

    def _proposal_inputs(
        self,
        requester: Actor | None,
        flood: FloodRouting | None,
        matrix: PrefetchedMatrix | None,
        *,
        record: bool = True,
    ) -> ProposalInputs:
        """Chụp bài toán điều động, dưới khóa kho. ``record``: xem ``_routable``."""
        # ESCALATED vẫn được xét: đang chờ cấp trên mà đội xã rảnh thì người chỉ huy được đề xuất ngay.
        # POL-010: chỉ sự vụ đã qua bước kiểm chứng vào bộ giải; sự vụ bị chặn vẫn ở hàng đợi.
        # F26 T022: chỉ sự vụ trong xã của người bấm đề xuất.
        asked = [
            i
            for i in self.store.incidents.values()
            if (
                i.state in {S.TRIAGED, S.ESCALATED}
                or (i.state == S.REVIEW and i.triage is not None and i.triage.category == Priority.P1)
            )
            and self._routable(i, record=record)
            and self.sees(requester, i.incident_id)
        ]
        kept = self._kept_teams()
        return ProposalInputs(
            ready=[solver_view(i) for i in asked if i.state != S.REVIEW],
            # P1 đã có đội giữ trong một phương án còn mở thì vẫn giữ đội đó, không lấy thêm đội thứ hai
            held=[solver_view(i) for i in asked if i.state == S.REVIEW and i.incident_id not in kept],
            # F14 T021 (AC-F14-13): đội đang nằm trong một phương án DE_XUAT khác (lệnh hoặc giữ cho P1 chờ người xem lại)
            # được tính là bận, không phải bị gạt khỏi danh sách: sự vụ chỉ có đội đó trong tầm với mang lý do "thiếu đội".
            teams=mark_busy(self.store.teams.values(), self._reserved_teams()),
            max_km=self.settings.dispatch_max_km,  # F14 T010: ngưỡng tầm với từ cấu hình
            # F14 T026 (AC-F14-14): bảng kỹ năng đã duyệt, đọc lại mỗi lần đề xuất; chưa duyệt hay chưa có thì None
            skills=load_skill_table(self.settings.data_dir / "reference" / "dispatch_skills.json"),
            road=self._road_table(),  # F14 T029 (AC-F14-16): bảng thời gian theo đường, None thì ước lượng
            # F23: tuyến tránh ngập đã hỏi trước, trừ tuyến tới chỗ cũ của sự vụ vừa đổi vị trí; None thì như GĐ0
            flood=drop_moved(flood, self.store.teams.values(), asked) if flood is not None else None,
            matrix=matrix,  # #16: ma trận Goong đã lấy trước; None thì bảng hoặc ước lượng
            failed=self._not_reached(),
            held_off=self.team_contact.held_off(),
        )

    def _solve_ahead(
        self, requester: Actor | None, flood: FloodRouting | None, matrix: PrefetchedMatrix | None
    ) -> tuple[ProposalInputs, Proposal]:
        """Giải trên bản chụp, ngoài khóa kho: tin mới vẫn vào được trong lúc bộ giải chạy (F14 SC-002)."""
        with self.store.lock:
            self.automation.require_running()  # nút dừng: không tốn công giải (F13 AC-F13-21)
            inputs, now = self._proposal_inputs(requester, flood, matrix, record=False), self.now()
        return inputs, solve(inputs, now)

    def step_propose(self, thread: str) -> str:
        now = self.now()
        requester = self._propose_requester.get(thread)
        matrix = self._propose_matrix.get(thread)
        inputs = self._proposal_inputs(requester, self._propose_flood.get(thread), matrix)
        skills, road, failed, flood = inputs.skills, inputs.road, inputs.failed, inputs.flood
        before = self._propose_solved.get(thread)
        # Có thay đổi trong lúc giải (hoặc gọi thẳng bước này) thì giải trên số liệu đang có, trong khóa.
        solved = before[1] if before and still_fits(before[0], inputs) else solve(inputs, now)
        plan, waiting = solved.plan, solved.waiting
        # Lớp chặn mà phương án đã xét: bản chụp của bộ định tuyến, hoặc lớp đang dùng khi không có tuyến tránh nào
        layer = flood.layer if flood is not None else self.closures
        plan = mark_crossings(
            plan, layer, self.store.teams, self.store.incidents, self.settings.closure_tolerance_m
        )
        reserved = {
            iid: team_id for iid, team_id in self._kept_teams().items() if self.sees(requester, iid)
        } | solved.reserved
        plan = plan.model_copy(
            update={
                "unassigned": plan.unassigned + list(waiting),
                "unassigned_reasons": {**plan.unassigned_reasons, **waiting},
                "held_for_review": list(reserved),
                "created_at": now,
                # C7: không có lệnh nào thì không có gì để duyệt: kết thúc ngay, không đăng ký chờ quyết định.
                "status": "DE_XUAT" if plan.assignments else "KHONG_CO_LENH",
                # F23 FR-004: lớp chặn đổi trong lúc chờ bộ định tuyến; phương án vẫn dùng phiên bản đã chụp
                "closures_changed": layer.content_hash != self.closures.content_hash,
            }
        )
        # F14 T032: lời theo mẫu có ngay cùng phương án. Chỉ so "đội tới sớm nhất" khi thời gian tính lại được ở đây.
        # So với mọi đội còn hiện "sẵn sàng", kể cả đội đang giữ cho phương án khác hay cho P1 chờ người xem lại.
        free = [] if flood is not None or matrix is not None else list(self.store.teams.values())
        explanation = self._explain_template(plan, reserved, free, road, requester)
        plan = plan.model_copy(update={"explanation": explanation})
        routes = build_routes(plan, flood) if flood is not None else []
        self.store.routes[plan.plan_id] = routes
        for a in plan.assignments:
            self._walk(self.incident(a.incident_id), [S.PROPOSED], SYSTEM, f"solver đề xuất đội {a.team_id}")
        self.store.plans[plan.plan_id] = plan
        if plan.assignments:
            self._plan_threads[plan.plan_id] = thread
            self._held_teams[plan.plan_id] = reserved
            self._proposed[plan.plan_id] = ProposedPlan.of(
                plan, self.store.incidents, self._plan_version(plan)
            )
        self.ledger.append(
            actor_kind=ActorKind.SYSTEM,
            actor_id="dieu-dong",
            action="PLAN:DE_XUAT",
            payload={
                "plan_id": plan.plan_id,
                "requested_by": _actor_ref(self._propose_requester.get(thread)),
                "solver": plan.solver,
                "solver_version": plan.solver_version,
                "assignments": [a.model_dump(mode="json") for a in plan.assignments],
                # F14 T027 (AC-F14-15): đội hỗ trợ của sự vụ được tách, mỗi lệnh ghi số người đội đó chở
                "support_assignments": [a.model_dump(mode="json") for a in plan.support_assignments],
                "unassigned": plan.unassigned,
                "unassigned_reasons": {k: v.value for k, v in plan.unassigned_reasons.items()},  # F14 T013
                "held_for_review": reserved,
                # đội từng báo không tiếp cận được mà vẫn phải đề xuất lại vì không còn đội nào khác
                "same_team_again": [
                    a.incident_id for a in plan.assignments if (a.team_id, a.incident_id) in failed
                ],
                "matrix": plan.closures_snapshot,
                # F14 T026, T029: phiên bản bảng kỹ năng đã dùng; nguồn và phiên bản thời gian di chuyển
                "skills_table": skills.version if skills else None,
                "travel_time_source": plan.travel_time_source,
                "explanation_hash": _explanation_hash(plan.explanation),
                # F23 (research.md R5): phiên bản lớp chặn, và chỉ mã tuyến với băm hình học, không tọa độ
                "closures_snapshot": plan.closures_snapshot,
                "fallback_pairs": plan.fallback_pairs,
                "routes": {r.route_ref: r.geometry_hash for r in routes},
                # chỉ số đếm của ma trận Goong (không tọa độ); không có khi dùng đường chim bay mặc định
                **({"routing": matrix.summary()} if matrix is not None else {}),
            },
            at=now,
            inputs_hash=plan_inputs_hash(plan),
        )
        self.store.emit("plan.proposed", now, self.plan_view(plan))
        for a in plan.assignments:
            self._emit(self.incident(a.incident_id))
        for iid, team_id in reserved.items():
            self._alert_p1_waiting_review(self.incident(iid), plan.plan_id, team_id, now)
        for iid in plan.unassigned:
            inc = self.incident(iid)
            if inc.triage and inc.triage.category == Priority.P1:
                self._alert_p1_no_team(inc, plan.plan_id, plan.unassigned_reasons[iid], now)
        return plan.plan_id

    def _alert_p1_waiting_review(self, inc: Incident, plan_id: str, team_id: str, now: datetime) -> None:
        """P1 đang chờ người xem lại đã có đội phù hợp: đội được giữ, người chỉ huy được báo để duyệt rồi đề xuất lại."""
        self.ledger.append(
            actor_kind=ActorKind.SYSTEM,
            actor_id="dieu-dong",
            action="ALERT:P1_CHO_DUYET",
            incident_id=inc.incident_id,
            payload={"plan_id": plan_id, "reserved_team_id": team_id},
            at=now,
        )
        self.store.emit(
            "alert",
            now,
            {
                "kind": "P1_CHO_DUYET",
                "incident_id": inc.incident_id,
                "plan_id": plan_id,
                "team_id": team_id,
                "message_vi": P1_WAITING_REVIEW_VI.format(team=self.store.teams[team_id].name),
            },
        )

    def _alert_p1_no_team(self, inc: Incident, plan_id: str, reason: UnassignedReason, now: datetime) -> None:
        """Cảnh báo, không đổi trạng thái: chỉ người chỉ huy mới chuyển sự vụ sang ESCALATED.

        Cảnh báo mang lý do chưa có đội (F14, AC-F14-06: bàn trực thấy "ngoài địa bàn, cần kiểm lại vị trí")."""
        self.ledger.append(
            actor_kind=ActorKind.SYSTEM,
            actor_id="dieu-dong",
            action="ALERT:P1_KHONG_DU_DOI",
            incident_id=inc.incident_id,
            payload={"plan_id": plan_id, "state": inc.state.value, "unassigned_reason": reason.value},
            at=now,
        )
        self.store.emit(
            "alert",
            now,
            {
                "kind": "P1_KHONG_DU_DOI",
                "incident_id": inc.incident_id,
                "plan_id": plan_id,
                "unassigned_reason": reason.value,
                "message_vi": f"{P1_NO_TEAM_VI} Lý do: {UNASSIGNED_REASON_VI[reason]}.",
            },
        )

    def _swapped_order(self, a: Assignment, inc: Incident, *, routed_plan: bool) -> Assignment:
        """Lệnh sau khi đổi đội: cờ cắt vùng chặn tính cho đội mới, trên lớp đang dùng. Trong phương án có tuyến (F23) đội
        mới chưa có tuyến nào, nên thời gian là ước lượng và lệnh không mang ``route_ref`` của đội cũ."""
        if routed_plan:
            source = "mat_nuoc" if a.mode == TeamMode.CA_NO else "uoc_luong"
            a = Assignment(
                **(a.model_dump() | {"route_ref": None, "access_point_only": False, "route_source": source})
            )
        team = self.store.teams[a.team_id]
        line = [(team.lat, team.lon), (inc.location.lat or 0.0, inc.location.lon or 0.0)]
        return mark_crossing(a, line, self.closures, self.settings.closure_tolerance_m)

    def plan_routes(self, plan_id: str, actor: Actor) -> dict[str, Any]:
        """``GET /api/dispatch/{plan_id}/routes`` (contracts/routing-api.md mục 5): chỉ bàn trực. Chỉ trả tuyến của lệnh
        còn trong phương án (đổi đội thì tuyến của đội cũ không còn). Không có phương án: ``KeyError``."""
        with self.store.lock:
            self.check_role("routes.view", actor, None)
            plan = self.store.plans[plan_id]
            self.check_plan_scope("routes.view", actor, plan)  # F26 T022, T010
            orders = (*plan.assignments, *plan.support_assignments)
            live = {a.route_ref for a in orders if a.route_ref is not None}
            routes = [r for r in self.store.routes.get(plan_id, []) if r.route_ref in live]
            return feature_collection(plan, routes)

    def routing_status(self) -> dict[str, Any]:
        """``GET /api/routing/status`` (contracts/routing-api.md mục 1). ``reachable`` theo lần hỏi gần nhất: chưa hỏi
        lần nào thì coi là tới được nếu đã cấu hình; không gọi mạng ở đây."""
        with self.store.lock:
            layer = self.closures
        return {
            **self.router_health(),
            "closures_snapshot": closures_snapshot(layer),
            "closures_count": len(layer.polygons),
            "mode": self.mode.value,
            "source_label": "live",
        }

    def router_health(self) -> dict[str, Any]:
        """Bộ định tuyến đang dùng, cho ``/health`` và màn điều động. ``note_vi``: vì sao chưa có tuyến tránh ngập."""
        last, wanted = self._router_last, self.settings.router
        local = self.router if isinstance(self.router, LocalRoadRouter) else None
        missing = local.missing() if local is not None else None
        partly = local is not None and bool(local.regions)  # hỏng một tệp, vùng của tệp khác vẫn có tuyến
        down = last is not None and last.router_down
        note = None
        if wanted == "none":
            note = "chưa bật bộ định tuyến; thời gian đi chưa tránh vùng ngập"
        elif self.router is None:
            note = "chưa có bộ nối dịch vụ định tuyến; thời gian đi là ước lượng"
        elif down:
            note = "bộ định tuyến không trả lời lần gần nhất; thời gian đi là ước lượng"
        elif missing:
            where = "trong vùng của tệp đó, " if partly else ""
            note = f"{missing}; {where}thời gian đi là ước lượng"
        return {
            "router": wanted if self.router is not None else "none",
            "reachable": self.router is not None and (partly or not missing) and not down,
            "graph_version": last.router_source if last is not None else getattr(self.router, "name", None),
            "note_vi": note,
        }

    def _road_table(self) -> RoadTable | None:
        """Bảng của địa bàn đang chạy. Kịch bản có thư mục tham chiếu riêng không mượn bảng của Đắk Lắk: bảng đó không phủ
        điểm nào ở tỉnh khác mà vẫn làm phương án mang nhãn "theo đường"."""
        area = self.settings.area_reference_dir or self.settings.data_dir / "reference"
        return load_road_table(area / "travel_time" / "travel_times.json")

    def _open_plans(self) -> dict[str, DispatchPlan]:
        """Phương án DE_XUAT còn chờ duyệt."""
        found = {plan_id: self.store.plans.get(plan_id) for plan_id in self._plan_threads}
        return {plan_id: p for plan_id, p in found.items() if p is not None and p.status == "DE_XUAT"}

    def _kept_teams(self) -> dict[str, str]:
        """P1 đang chờ người xem lại → đội mà một phương án còn mở đã giữ cho nó."""
        return {
            iid: team_id
            for plan_id in self._open_plans()
            for iid, team_id in self._still_held(plan_id).items()
        }

    def _reserved_teams(self, exclude: str | None = None) -> dict[str, str]:
        """Đội đang được giữ: team_id → plan_id của phương án DE_XUAT còn chờ duyệt (F14 T021, AC-F14-13).

        Gồm đội của mọi lệnh trong phương án và đội giữ cho P1 đang chờ người xem lại. ``exclude``: bỏ một phương án
        (khi kiểm đổi đội trong chính phương án đó)."""
        out: dict[str, str] = {}
        for plan_id, plan in self._open_plans().items():
            if plan_id == exclude:
                continue
            for a in [*plan.assignments, *plan.support_assignments]:  # F14 T027: đội hỗ trợ cũng được giữ
                out.setdefault(a.team_id, plan_id)
            for team_id in self._still_held(plan_id).values():
                out.setdefault(team_id, plan_id)
        return out

    def _still_held(self, plan_id: str) -> dict[str, str]:
        """Đội giữ cho P1 của một phương án (incident_id → team_id), chỉ khi P1 đó còn chờ người xem lại.

        P1 rời REVIEW (xem xong, đổi mức, bác bỏ) thì đội được nhả ngay, không chờ phương án được quyết: lần đề xuất
        sau giao đội đó cho chính P1 ấy, hoặc người chỉ huy đổi sang được (lỗi 1 Tiến tìm ở #103)."""
        held = self._held_teams.get(plan_id, {})
        return {
            iid: team_id
            for iid, team_id in held.items()
            if (inc := self.store.incidents.get(iid)) is not None and inc.state == S.REVIEW
        }

    def _check_swaps(self, plan: DispatchPlan, decision: PlanDecision) -> None:
        """F14 T020 (AC-F14-13): đổi đội không hợp lệ thì từ chối cả quyết định, trước khi đồ thị chạy tiếp.

        Thứ tự kiểm theo contracts/dispatch-api.md bước 4; lỗi là ``ValueError`` (409) với lời tiếng Việt nêu lý do.
        Đổi sang chính đội đã đề xuất không phải đổi, nên không kiểm."""
        orders = {a.incident_id: a for a in plan.assignments}
        others = self._reserved_teams(exclude=plan.plan_id)
        # F14 T027: đội hỗ trợ của sự vụ sẽ được duyệt trong chính phương án này
        helpers = {
            s.team_id: s.incident_id for s in plan.support_assignments if s.incident_id in decision.approve
        }
        split = {s.incident_id for s in plan.support_assignments}
        held_here = {t: iid for iid, t in self._still_held(plan.plan_id).items()}
        # Đội của mọi lệnh sẽ được duyệt, sau khi đổi: đổi sang đội đã có lệnh được duyệt khác thì từ chối, vì lệnh sau
        # khi đổi chỉ tính một chặng từ căn cứ (lỗi 2 ở #103). Đổi chéo vẫn được: mỗi đội vẫn một lệnh.
        final = {
            a.incident_id: decision.swaps.get(a.incident_id, a.team_id)
            for a in plan.assignments
            if a.incident_id in decision.approve
        }
        for incident_id, team_id in decision.swaps.items():
            if incident_id not in orders:
                raise ValueError(
                    f"không đổi được đội: sự vụ {incident_id} không có trong phương án {plan.plan_id}"
                )
            if team_id == orders[incident_id].team_id:
                continue
            if incident_id not in decision.approve:
                raise ValueError(f"không đổi được đội: chỉ đổi đội cho lệnh được duyệt ({incident_id})")
            if incident_id in split:
                # Thiết kế Vai A duyệt 18/12/2026: đổi đội cho sự vụ đã tách chưa làm ở GĐ1 (đội chính và đội hỗ trợ
                # được chọn cùng nhau theo sức chứa). Bỏ duyệt lệnh này rồi đề xuất lại.
                raise ValueError(
                    f"không đổi được đội: sự vụ {incident_id} đã tách cho nhiều đội, GĐ1 chưa đổi đội cho sự vụ "
                    "đã tách; bỏ duyệt lệnh này rồi đề xuất lại"
                )
            team = self.store.teams.get(team_id)
            if team is None:
                raise ValueError(f"không đổi được đội: không có đội {team_id}")
            # Người chỉ huy đọc câu này trên màn điều động nên câu nêu tên đội, không nêu mã.
            if team_id in helpers:
                raise ValueError(
                    f"không đổi được đội: {team.name} là đội hỗ trợ cho sự vụ {helpers[team_id]} trong phương án này"
                )
            if team.status != TeamStatus.SAN_SANG:
                raise ValueError(f"không đổi được đội: {team.name} đang làm nhiệm vụ, chưa sẵn sàng")
            if team_id in others:
                raise ValueError(
                    f"không đổi được đội: {team.name} đang được giữ cho phương án {others[team_id]} còn chờ duyệt"
                )
            if team_id in held_here:
                raise ValueError(
                    f"không đổi được đội: {team.name} đang được giữ cho sự vụ P1 {held_here[team_id]} chờ người xem lại"
                )
            clash = sorted(iid for iid, t in final.items() if t == team_id and iid != incident_id)
            if clash:
                raise ValueError(
                    f"không đổi được đội: {team.name} đã có lệnh khác được duyệt trong phương án này "
                    f"(sự vụ {', '.join(clash)}); đổi chéo hoặc bỏ duyệt lệnh kia trước"
                )

    def decide_plan(self, plan_id: str, decision: PlanDecision, actor: Actor) -> dict[str, Any]:
        from langgraph.types import Command

        with self.store.lock:
            plan = self.store.plans.get(plan_id)
            if plan is None:
                raise NotFoundError(plan_id)
            if plan.status in {"DA_DUYET", "TU_CHOI"}:
                raise PlanDecidedError(self._decided_at(plan_id))
            if plan.status != "DE_XUAT" or plan_id not in self._plan_threads:
                raise ValueError("kế hoạch không còn chờ duyệt")
            # Kiểm quyền TRƯỚC khi tiếp tục đồ thị: sai quyền thì đồ thị vẫn đứng chờ ở interrupt().
            self.policy.enforce(
                ProposedAction(
                    action="GIAO_NHIEM_VU",
                    actor_kind=actor.kind,
                    actor_id=actor.actor_id,
                    actor_role=actor.role,
                    payload={"plan_status": "DA_DUYET", "approver_id": actor.actor_id, "plan_id": plan_id},
                )
            )
            # Sau luật POL-004 (người không phải chỉ huy vẫn bị chặn bằng POLICY:CHAN như trước): bảng quyền là nơi duy nhất
            # nói ai được duyệt, nên đổi dòng `plan.decide` thì hành vi đổi theo, không chỉ phụ thuộc vào luật cứng.
            self.check_role("plan.decide", actor)
            self.check_plan_scope("plan.decide", actor, plan)  # F26 T022, T010
            if plan_id in self._broken_plans and decision.approve:
                raise ValueError(PLAN_BROKEN_VI)
            if decision.approve and decision.seen_version not in {None, self._plan_version(plan)}:
                raise ValueError(PLAN_CHANGED_VI)
            self._check_swaps(plan, decision)
            resume = {
                **decision.model_dump(exclude={"seen_version"}),
                "actor_id": actor.actor_id,
                "role": actor.role.value if actor.role else None,
            }
            before = remember(self, plan)
            try:
                with self._flow_root("Điều động", **{"cuunan.plan_id": plan_id}):
                    self.dispatch_graph.invoke(
                        Command(resume=resume),
                        {"configurable": {"thread_id": self._plan_threads.pop(plan_id)}},
                    )
            except Exception:
                # Nút áp dụng lỗi giữa chừng: phương án còn chờ thì mở lại luồng, để người chỉ huy trả được sự vụ về hàng
                # chờ; nếu không, sự vụ P1 kẹt ở PROPOSED và không phương án nào nhận nó nữa.
                undo_half_applied(self, before)
                if self.store.plans[plan_id].status == "DE_XUAT":
                    self.durable.reopen_plan(plan_id)
                raise
            self._broken_plans.discard(plan_id)
        if not self._cards_have_a_sender:
            self.deliver_cards()
        with self.store.lock:
            return self.plan_view(self.store.plans[plan_id])

    def _plan_version(self, plan: DispatchPlan) -> str:
        return plan_version(plan, self.store.incidents, self._closures_now(plan))

    def _closures_now(self, plan: DispatchPlan) -> str | None:
        """Lớp chặn đang dùng, khi nó đã khác lớp phương án đã xét."""
        return closures_snapshot(self.closures) if plan.closures_changed else None

    def plan_view(self, plan: DispatchPlan) -> dict[str, Any]:
        """Phương án cho màn hình, kèm ``version`` để bản duyệt nói đúng bản đã xem. Gọi trong khóa kho.

        Phương án còn chờ duyệt có thêm ``proposed_version`` và ``moved_m`` (sự vụ → số mét đã dời, ``None`` khi mất vị trí):
        người chỉ huy mở màn sau khi dữ kiện đã đổi vẫn phải được báo, không phụ thuộc màn hình đã mở từ lúc nào."""
        view = {
            **plan_view(plan),
            "version": self._plan_version(plan),
            "closures_now": self._closures_now(plan),
        }
        proposed = self._proposed.get(plan.plan_id) if plan.status == "DE_XUAT" else None
        if proposed is not None:
            view["proposed_version"] = proposed.version
            view["moved_m"] = moved_since(proposed, self.store.incidents)
        return view

    def _decided_at(self, plan_id: str) -> datetime | None:
        """Thời điểm phương án được quyết, theo nhật ký."""
        return next(
            (
                e.at
                for e in reversed(list(self.ledger))
                if e.action in {"PLAN:DA_DUYET", "PLAN:TU_CHOI"} and e.payload.get("plan_id") == plan_id
            ),
            None,
        )

    def apply_plan_decision(
        self, plan_id: str, payload: dict[str, Any], idempotency_key: str | None = None
    ) -> None:
        """Thân nút sau ``interrupt()`` của đồ thị điều động.

        ``idempotency_key`` (F02 D12, AC-F02-19) nằm trên bản ghi ``PLAN:*`` cuối nút. Nút chạy lại sau sự cố mà khóa
        đã có thì kế hoạch đã được quyết: không làm gì, nên kế hoạch đã duyệt không bị ghi đè thành từ chối.
        """
        if idempotency_key is not None and self.ledger.find(idempotency_key) is not None:
            return
        plan = self.store.plans[plan_id]
        if plan.status != "DE_XUAT":
            return
        role = Role(payload["role"]) if payload.get("role") else None
        actor = Actor(ActorKind.HUMAN, payload["actor_id"], role)
        d = PlanDecision(
            approve=payload.get("approve", []), note=payload.get("note", ""), swaps=payload.get("swaps", {})
        )
        approved: list[str] = []
        final: list[Assignment] = []  # các lệnh sau khi người chỉ huy đổi đội (bản đã sửa, AC-F14-03)
        swapped: dict[str, dict[str, str]] = {}
        routed_plan = any(
            x.route_ref is not None for x in plan.assignments
        )  # F23: bảng theo đường chưa tránh ngập
        road = None if routed_plan else self._road_table()
        estimated = 0  # số lệnh sau khi đổi có thời gian ước lượng (AC-F14-12: không ghi "theo đường" cho số ước lượng)
        applied: set[str] = set()  # mã luật đã cho phép các lệnh giao đội của kế hoạch (AC-F18-15)
        thread = idempotency_key.partition(":apply:")[0] if idempotency_key is not None else None
        for proposed in plan.assignments:
            inc = self.incident(proposed.incident_id)
            a = proposed
            new_team = d.swaps.get(a.incident_id)
            if new_team is not None and new_team != a.team_id and a.incident_id in d.approve:
                a, by_estimate = order_with_source(inc, self.store.teams[new_team], road)
                a = self._swapped_order(a, inc, routed_plan=routed_plan)
                estimated += a.mode in ROUTED_MODES if routed_plan else by_estimate
                swapped[a.incident_id] = {"from": proposed.team_id, "to": new_team}
            final.append(a)
            if inc.state != S.PROPOSED:
                continue
            if a.incident_id in d.approve:
                applied.update(
                    self.policy.enforce(
                        ProposedAction(
                            action="GIAO_NHIEM_VU",
                            actor_kind=actor.kind,
                            actor_id=actor.actor_id,
                            actor_role=actor.role,
                            incident_id=inc.incident_id,
                            payload={
                                "plan_status": "DA_DUYET",
                                "approver_id": actor.actor_id,
                                "plan_id": plan_id,  # bộ nạp đối chiếu với phương án đang chờ trong kho (F18 T036)
                                "team_id": a.team_id,
                            },
                        )
                    ).rule_ids
                )
                self._walk(
                    inc,
                    [S.ASSIGNED],
                    actor,
                    f"chỉ huy duyệt giao đội {a.team_id}",
                    # F03 T018: nút chạy lại sau sự cố thì tin "đã giao đội" không gửi lần hai
                    notify_once=f"{thread}:DA_GIAO_DOI:{inc.incident_id}" if thread else None,
                )
                inc.assigned_team_id = a.team_id
                inc.arrived_at = None
                # F14 T027 (AC-F14-15): đội hỗ trợ đi cùng lệnh chính; lệnh chính vẫn là lệnh duy nhất chạy máy trạng thái
                inc.support_team_ids = [
                    s.team_id for s in plan.support_assignments if s.incident_id == a.incident_id
                ]
                for team_id in [a.team_id, *inc.support_team_ids]:
                    team = self.store.teams.get(team_id)
                    if team is not None:
                        self.store.teams[team_id] = team.model_copy(
                            update={"status": TeamStatus.DANG_LAM_NHIEM_VU}
                        )
                approved.append(a.incident_id)
            else:  # không duyệt → quay lại hàng chờ, chờ phương án khác
                self._walk(
                    inc, [S.TRIAGED], actor, "chỉ huy không duyệt phương án: " + (d.note or "không ghi chú")
                )
            self._emit(inc)
        status = "DA_DUYET" if approved else "TU_CHOI"
        self._held_teams.pop(plan_id, None)
        self._proposed.pop(plan_id, None)
        source = plan.travel_time_source
        if estimated and (source.startswith(("bang-theo-duong:", "goong-ma-tran:")) or routed_plan):
            source = f"{source}+doi-doi-uoc-luong({estimated} lenh)"
        explanation = plan.explanation
        if explanation is not None and (swapped or len(approved) < len(plan.assignments)):
            explanation = after_changes(explanation)
        self.store.plans[plan_id] = plan.model_copy(
            update={
                "status": status,
                "approver_id": actor.actor_id,
                "assignments": final,
                "travel_time_source": source,
                "explanation": explanation,
            }
        )
        approved_at = self.now()
        self.ledger.append(
            actor_kind=ActorKind.HUMAN,
            actor_id=actor.actor_id,
            action=f"PLAN:{status}",
            payload={
                "plan_id": plan_id,
                "approved": approved,
                "note": d.note,
                "swaps": swapped,  # bản đề xuất nằm ở PLAN:DE_XUAT; đây là phần người chỉ huy sửa
                "assignments": [a.model_dump(mode="json") for a in final],
                # F14 T027: đội hỗ trợ đã đi cùng các lệnh được duyệt
                "support_assignments": [
                    s.model_dump(mode="json") for s in plan.support_assignments if s.incident_id in approved
                ],
                "travel_time_source": source,
                # F23: lớp chặn đường đã đổi sau khi lập phương án mà người chỉ huy vẫn quyết
                **({"closures_changed": True} if plan.closures_changed else {}),
                "explanation_hash": _explanation_hash(plan.explanation),  # câu trên màn hình lúc duyệt
                "policy": sorted(applied),
                "policy_version": POLICY_VERSION,
            },
            at=self.now(),
            approver_id=actor.actor_id,
            inputs_hash=plan_inputs_hash(plan),  # trùng bản ghi PLAN:DE_XUAT của cùng kế hoạch (AC-F02-03)
            idempotency_key=idempotency_key,
        )
        for assignment in self.store.plans[
            plan_id
        ].assignments:  # phân công cuối, sau khi người chỉ huy đổi đội
            if assignment.incident_id not in approved or assignment.incident_id in self.store.active_card_ids:
                continue
            card = build_task_card(
                self.incident(assignment.incident_id),
                assignment,
                plan_id,
                actor.actor_id,
                approved_at,
                support=[s for s in plan.support_assignments if s.incident_id == assignment.incident_id],
                has_contact=self._has_phone(self.incident(assignment.incident_id)),
                drill=self.rehearsal_mode,
            )
            self.ledger.append(
                actor_kind=ActorKind.SYSTEM,
                actor_id="the-nhiem-vu",
                action="CARD:TAO",
                incident_id=card.incident_id,
                payload={
                    "card_id": card.card_id,
                    "idempotency_key": card.idempotency_key,
                    "plan_id": plan_id,
                    "team_id": card.team_id,
                    "approver_id": actor.actor_id,
                },
                at=approved_at,
            )
            self.store.cards[card.card_id] = card
            self.store.active_card_ids[card.incident_id] = card.card_id
            self._emit_card(card, approved_at)
        self.store.emit("plan.decided", self.now(), self.plan_view(self.store.plans[plan_id]))

    # ------------------------------------------------------------------ đội hiện trường
    def team_update(
        self,
        team_id: str,
        incident_id: str,
        status: TeamActionStatus,
        actor: Actor,
        note: str = "",
        *,
        client_action_id: str | None = None,
    ) -> dict[str, Any]:
        with self.store.lock:
            inc = self.incident(incident_id)
            presses = self.team_presses
            if (again := presses.answered(inc, team_id, status, actor, client_action_id)) is not None:
                return again
            presses.refuse_late(inc, team_id, status, actor, note)
            # F26: sai vai ghi AUTH:TU_CHOI như bàn trực. GĐ0 chưa có danh sách thành viên đội nên chỉ kiểm vai; GĐ1
            # kiểm thêm người gọi thuộc đúng đội (phạm vi ``doi_minh``).
            self.check_role("team.update", actor, incident_id)
            own = self._team_of(actor)
            if own is not None and own != team_id:
                # Đội hỗ trợ cũng qua được phạm vi ``doi_minh``: đội xét theo tài khoản, không theo mã người gọi tự gửi
                self._deny_card(
                    "team.update",
                    actor,
                    self.store.cards.get(self.store.active_card_ids.get(incident_id, "")),
                    "sai_doi",
                    incident_id=incident_id,
                )
                self._refuse_wrong_team(inc, own)
            self.team_contact.pressed(own or team_id, status, actor)
            if inc.assigned_team_id != team_id:
                if inc.assigned_team_id is None:
                    raise TeamActionError(_TEAM_ACTION_WRONG_STEP, _TEAM_ACTION_ENDED)
                self._refuse_wrong_team(inc, team_id)
            if inc.state not in {S.ASSIGNED, S.EN_ROUTE}:
                raise TeamActionError(_TEAM_ACTION_WRONG_STEP, _TEAM_ACTION_ENDED)
            helpers = list(inc.support_team_ids)  # F14 T027: nhả cùng lệnh chính
            by_team = actor.role == Role.DOI_TRUONG
            revoked: str | None = None
            if status == "nhan":
                if inc.state != S.ASSIGNED:
                    raise TeamActionError(_TEAM_ACTION_WRONG_STEP, "Đội đã nhận nhiệm vụ này.")
                self._walk(inc, [S.EN_ROUTE], actor, "đội bấm Nhận")
            elif inc.state != S.EN_ROUTE:
                raise TeamActionError(_TEAM_ACTION_WRONG_STEP, "Bấm Nhận trước khi báo tiến độ.")
            elif status == "da_toi":
                if inc.arrived_at is not None:
                    raise TeamActionError(
                        _TEAM_ACTION_WRONG_STEP,
                        f"Đã ghi giờ tới lúc {inc.arrived_at.astimezone(VN_TZ):%H:%M}.",
                    )
                arrived_at = self.now()
                self.ledger.append(
                    actor_kind=actor.kind,
                    actor_id=actor.actor_id,
                    action="TEAM:DA_TOI",
                    incident_id=incident_id,
                    payload={"team_id": team_id, "arrived_at": arrived_at.isoformat()},
                    at=arrived_at,
                )
                inc.arrived_at = arrived_at
            elif status == "da_an_toan":
                # F10 T042: đội đã thấy tận nơi, nên là một nguồn trực tiếp; không phải lần xác minh (I2)
                said = "; ".join(p for p in ("đã đưa người tới nơi an toàn", redact_free_text(note)) if p)
                inc.evidence = [
                    *inc.evidence,
                    on_site_evidence("doi_cuu_ho", actor.actor_id, said, self.now()),
                ]
                inc.independent_sources = count_sources(inc)
                self._walk(inc, [S.RESOLVED], actor, note or "đội báo đã đưa người tới nơi an toàn")
                inc.credibility, _ = credibility(inc)
                revoked = None if by_team else CARD_CLOSED_BY_DESK_VI
            else:
                if not note.strip():
                    raise TeamActionError(
                        "TEAM:THIEU_GHI_CHU",
                        "Ghi ngắn lý do không tiếp cận được để bàn trực phân công lại.",
                        422,
                    )
                self._walk(inc, [S.BLOCKED, S.TRIAGED], actor, note)
                inc.assigned_team_id = None
                inc.support_team_ids = []  # về hàng chờ: lần đề xuất sau tách lại từ đầu
                inc.arrived_at = None
                # thẻ giữ cặp đội–sự vụ này cho lần đề xuất sau
                revoked = CARD_NOT_REACHED_VI if by_team else CARD_NOT_REACHED_BY_DESK_VI
            for released in (team_id, *helpers):
                self.free_team(released)
            self._emit(inc, actor, revoked)
            result = self._view(inc, detail=True, viewer=actor.actor_id)
            if client_action_id is not None:
                presses.remember(incident_id, team_id, status, actor, client_action_id)
            return result

    def _refuse_wrong_team(self, inc: Incident, team_id: str) -> NoReturn:
        """403 cho đội không cầm lệnh chính của sự vụ, nói riêng khi đội đang đi hỗ trợ."""
        if team_id in inc.support_team_ids and inc.state in _TEAM_BUSY_STATES:
            # F14 T027: chỉ lệnh chính chạy máy trạng thái (thiết kế Vai A duyệt 18/12/2026)
            raise TeamActionError(
                "TEAM:DOI_HO_TRO",
                f"Đội đang là đội hỗ trợ; tiến độ do đội chính {inc.assigned_team_id} báo. "
                "Liên hệ bàn trực nếu cần.",
                403,
            )
        raise TeamActionError(
            "TEAM:KHONG_DUNG_DOI", "Nhiệm vụ này đã giao cho đội khác. Liên hệ bàn trực nếu cần.", 403
        )

    def team_channel_reply(
        self,
        card_id: str,
        status: TeamActionStatus,
        sender_ref: str,
        note: str = "",
        *,
        client_action_id: str | None = None,
    ) -> dict[str, Any] | None:
        """Nút bấm trong ứng dụng nhắn tin (F15 AC-F15-16): đi qua ``team_update`` như trang hiện trường, cùng luật.

        Người gửi chưa liên kết thì bỏ qua và ghi ``AUTH:TU_CHOI`` với mã người gửi đã băm có khóa (F02 quy tắc 3). Nút
        trên tin của một thẻ đã thu hồi bị từ chối, kể cả khi sự vụ vừa được giao lại cho đúng đội đó.
        """
        with self.store.lock:
            link = self.team_channel.link(sender_ref) if self.team_channel is not None else None
            if link is None:
                self.ledger.append(
                    actor_kind=ActorKind.SYSTEM,
                    actor_id="kenh-doi",
                    action=DENIAL_ACTION,
                    payload={
                        "op": "team.update",
                        "role": None,
                        "required_roles": [r.value for r in PERMISSIONS["team.update"].roles],
                        "reason": "pham_vi_doi",
                        "chi_tiet": "chua_lien_ket",
                        "sender_hash": self.vault.identifier_hash(sender_ref),
                    },
                    at=self.now(),
                )
                return None
            self.team_contact.heard(link.team_id, "kenh_nhan_tin")
            card = self._card(card_id)
            actor = Actor(ActorKind.HUMAN, link.user_id, Role.DOI_TRUONG)
            if card.status == "thu_hoi":
                inc, team = self.incident(card.incident_id), link.team_id
                again = self.team_presses.answered(inc, team, status, actor, client_action_id)
                if again is not None:
                    return again
                self.team_presses.refuse_late(inc, team, status, actor, note)
                raise TeamActionError(_TEAM_ACTION_WRONG_STEP, _TEAM_ACTION_ENDED)
            return self.team_update(
                link.team_id, card.incident_id, status, actor, note, client_action_id=client_action_id
            )

    def _team_tasks(self, team_id: str) -> list[str]:
        """Sự vụ đội còn phải làm, cả khi là đội hỗ trợ (F14 T027). Solver giao mỗi đội tới 3 việc, nên xong một việc chưa
        chắc đã rảnh."""
        return [
            i.incident_id
            for i in self.store.incidents.values()
            if (i.assigned_team_id == team_id or team_id in i.support_team_ids)
            and i.state in _TEAM_BUSY_STATES
        ]

    def free_team(self, team_id: str) -> None:
        """Đội không còn việc nào thì về "sẵn sàng"."""
        team = self.store.teams.get(team_id)
        if team is not None and not self._team_tasks(team_id):
            self.store.teams[team_id] = team.model_copy(update={"status": TeamStatus.SAN_SANG})

    # ------------------------------------------------------------------ báo cáo gửi ra ngoài
    # ------------------------------------------------------------------ báo cáo nhanh và CAP (F17)
    def create_report(self, actor: Actor, communes: list[str] | None = None) -> SitRep:
        """Lập bản nháp báo cáo nhanh (contracts/report-api.md mục 1): ảnh chụp bảng số, văn, neo nhật ký và CAP.

        Bản CAP của nháp lấy vòng đời theo bản đã phát hành gần nhất (F17 R5). Trạng thái ``Actual`` xét với giả định
        "đã duyệt" vì bản nháp chỉ ra ngoài được sau khi chỉ huy duyệt đúng dấu vết này (POL-006); ba điều kiện còn lại
        (cấu hình, dữ liệu thật, không phát lại) xét ngay lúc lập. Ghi ``REPORT:NHAP`` chỉ với mã, dấu vết và neo.

        Đếm các sự vụ trong xã của người lập (F26 FR-012). ``communes``: phạm vi của người đã yêu cầu xuất, khi chỉ huy
        duyệt yêu cầu đó thay cho họ.
        """
        with self.store.lock:
            self.check_role("report.draft", actor, action_vi="lập báo cáo nhanh")
            # Đồng hồ máy chủ chạy UTC: bản ra ngoài ghi giờ Việt Nam (CAP 1.2 cũng cấm "+00:00")
            now = self.now().astimezone(VN_TZ)
            if communes is None:
                communes = self.report_communes(actor)
            incidents, area = self.report_basis(communes)
            numbers = sitrep_numbers(incidents, list(self.store.teams.values()), now)
            anchor = ledger_anchor(self.ledger)
            mode, scenario, boot = self.mode, self.data_scenario, self.store.boot_id
            drill = self.reports_are_drills
            cap, areas = self._draft_cap(
                incidents,
                now,
                approved=True,
                note=report_service.cap_anchor_note(anchor, now),
                area=area,
                previous=self._last_caps.get(report_scope.series_key(communes)),
            )
        # Ngoài khóa kho: mô hình viết có thể mất cả phút, tin và lệnh khác không phải chờ
        rewrite = rewrite_sitrep(
            numbers,
            self.sitrep_template.render_body(numbers),
            writer=self.text_writer,
            mode=mode,
            enabled=self.settings.sitrep_rewrite_enabled,
            cloud_check=self._cloud_text_check,
        )
        with self.store.lock:
            if self.store.boot_id != boot:
                raise ValueError("Dữ liệu vừa được làm mới trong lúc lập báo cáo. Hãy lập lại báo cáo.")
            text = sitrep_text(
                numbers,
                area=area,
                anchor=anchor,
                mode=mode.value,
                scenario=scenario,
                template=self.sitrep_template,
                body=rewrite.body,
                body_label=model_label(rewrite.model) if rewrite.model else None,
                drill=drill,
            )
            report = SitRep.build(
                report_id=report_service.new_report_id(),
                created_at=now,
                created_by=actor.actor_id,
                numbers=numbers,
                text_vi=text,
                text_source="mo_hinh" if rewrite.body is not None else "mau",
                template_id=self.sitrep_template.template_id,
                mode=mode.value,
                scenario_source=scenario,
                communes=communes,
                ledger_anchor=anchor,
                anchor_taken_at=now if anchor is not None else None,
                cap=cap,
            )
            self.store.reports[report.report_id] = report
            self._report_areas[report.report_id] = [i.incident_id for i in areas]
            self.ledger.append(
                actor_kind=actor.kind,
                actor_id=actor.actor_id,
                action="REPORT:NHAP",
                payload={
                    "report_id": report.report_id,
                    "fingerprint": report.fingerprint,
                    "ledger_anchor": dict(anchor) if anchor is not None else None,
                    "role": actor.role.value if actor.role else None,
                    "cap_identifier": cap.identifier,
                    "cap_status": cap.status,
                    "text_source": report.text_source,
                    "text_model": rewrite.model,
                    "rewrite_reason": rewrite.reason,
                },
                at=now,
            )
            self.store.emit("report", now, {"event": "draft", "report_id": report.report_id})
            return report

    def _cloud_text_check(self, text: str, actor_id: str = "sitrep") -> str | None:
        """POL-003 trước khi gửi văn tổng hợp tới mô hình ngoài máy: lý do chặn, hoặc None nếu được gửi."""
        decision = self.policy.check(
            ProposedAction(
                action="GOI_LLM_DAM_MAY",
                actor_kind=ActorKind.SYSTEM,
                actor_id=actor_id,
                payload={"text": text},
            )
        )
        return None if decision.allowed else ("; ".join(decision.reasons_vi) or decision.verdict.value)

    def _draft_cap(
        self,
        incidents: list[Incident],
        now: datetime,
        *,
        approved: bool,
        note: str | None,
        area: str,
        previous: CAPAlert | None,
    ) -> tuple[CAPAlert, list[Incident]]:
        """Dựng bản CAP cho một bản nháp và giữ mã của nó (mã không dùng lại trong phiên). ``previous``: bản phát hành gần
        nhất của cùng phạm vi, bản này thay nó."""
        identifier = self._cap_identifier(now)
        self._cap_ids.add(identifier)
        status, status_reason = cap_status_for(
            self.settings.cap_status,
            synthetic=self.data_synthetic,
            replaying=self.replay_running,
            approved=approved,
        )
        msg_type: Literal["Alert", "Update"] = "Update" if previous is not None else "Alert"
        references = [previous.reference] if previous is not None else []
        sender = self.settings.cap_sender
        areas = cap_incidents(incidents)
        xml = build_cap(
            incidents,
            sender=sender,
            identifier=identifier,
            now=now,
            area_name=area,
            status=status,
            msg_type=msg_type,
            references=references,
            note=note,
        )
        if status_reason:
            self._cap_status_reasons[identifier] = status_reason
        cap = CAPAlert(
            identifier=identifier,
            sender=sender,
            sent=now.replace(microsecond=0),
            status=status,  # type: ignore[arg-type]  # cap_status_for trả giá trị của cấu hình hoặc Exercise
            msg_type=msg_type,
            references=references,
            area_count=len(areas),
            xml=xml,
        )
        return cap, areas

    def get_report(self, report_id: str) -> SitRep:
        with self.store.lock:
            report = self.store.reports.get(report_id)
            if report is None:
                raise NotFoundError(report_id)
            return report

    def check_report_anchor(self, report_id: str, actor: Actor | None = None) -> dict[str, Any]:
        """Đối chiếu neo của một báo cáo với nhật ký hiện tại (contracts mục 5, F17 T028).

        ``result`` là kết quả ``check_anchor`` của F02; ``first_bad_seq`` là số thứ tự đứt đầu tiên mà phép kiểm chứng
        chuỗi tìm thấy (``None`` khi chuỗi tự khớp, kể cả khi bị cắt đuôi hay viết lại toàn bộ).
        """
        with self.store.lock:
            report = self.get_report(report_id)
            if actor is not None:
                self.check_role("report.view", actor, action_vi="đối chiếu neo nhật ký của báo cáo")
                self._check_report_scope("report.view", actor, report.communes, {"report_id": report_id})
            anchor: Anchor | None = (
                {"seq": report.ledger_anchor.seq, "hash": report.ledger_anchor.hash}
                if report.ledger_anchor
                else None
            )
            status: AnchorStatus = check_anchor(self.ledger, anchor) if anchor is not None else "missing"
            verdict = self.ledger.check()
            first_bad = None if verdict["valid"] else verdict["broken_seq"]
            return {
                "result": status,
                "anchor": dict(anchor) if anchor is not None else None,
                "first_bad_seq": first_bad,
                "message_vi": report_service.anchor_check_vi(anchor, status, first_bad),
            }

    def view_report(self, report_id: str, actor: Actor) -> SitRep:
        """Xem một bản (contracts mục 2): vai của bàn trực hoặc quản trị; giao diện ghi "nháp nội bộ" hay "đã duyệt"."""
        with self.store.lock:
            report = self.get_report(report_id)
            self.check_role("report.view", actor, action_vi="xem báo cáo nhanh")
            self._check_report_scope("report.view", actor, report.communes, {"report_id": report_id})
            return report

    def approve_report(self, report_id: str, fingerprint: str, actor: Actor) -> ReportApproval:
        """Chỉ huy duyệt đúng bản mình đang thấy (contracts mục 3). Mỗi lần duyệt có hiệu lực ghi đúng một ``REPORT:DUYET``.

        Dấu vết khác bản trong kho: ``ReportConflictError`` (409), không ghi gì. Bản đã duyệt: 409 nêu giờ và người đã
        duyệt, không ghi bản ghi mới. Hai người duyệt cùng lúc: khóa kho xếp lượt, người sau nhận 409.
        """
        with self.store.lock:
            report = self.get_report(report_id)
            self.check_role("report.approve", actor, action_vi="duyệt báo cáo gửi ra ngoài")
            self._check_report_scope("report.approve", actor, report.communes, {"report_id": report_id})
            if report.status == "da_duyet":
                raise ReportConflictError(report_service.already_approved_vi(report))
            if fingerprint != report.fingerprint:
                raise ReportConflictError(report_service.FINGERPRINT_CHANGED_VI)
            now = self.now()
            approval = ReportApproval(
                approval_id=report_service.new_approval_id(),
                report_id=report_id,
                fingerprint=report.fingerprint,
                approver_id=actor.actor_id,
                approved_at=now,
            )
            self.store.reports[report_id] = report.approve(approval)
            self.ledger.append(
                actor_kind=actor.kind,
                actor_id=actor.actor_id,
                action="REPORT:DUYET",
                payload={
                    "report_id": report_id,
                    "approval_id": approval.approval_id,
                    "fingerprint": report.fingerprint,
                    "role": actor.role.value if actor.role else None,
                },
                at=now,
                approver_id=actor.actor_id,
            )
            self.store.emit("report", now, {"event": "approved", "report_id": report_id})
            return approval

    def export_report(
        self, report_id: str, fmt: ReportFormat, audience: str, actor: Actor
    ) -> tuple[str, str, str]:
        """Tải một bản báo cáo (contracts mục 4); trả (media type, nội dung, tên tệp).

        Cổng POL-006 nhận ``audience``, ``format``, ``report_id``, ``approval_id``, ``fingerprint``; bản đã duyệt do cổng
        nạp từ kho. Ra ngoài (mọi ``audience`` khác ``noi_bo``) chỉ với bản đã duyệt, trả đúng ảnh chụp đó và ghi
        ``REPORT:SITREP`` hoặc ``REPORT:XUAT_CAP``. Nội bộ trả cùng nội dung, tên tệp ghi "nhap-noi-bo" nếu chưa duyệt.
        """
        return self._export_report(report_id, fmt, audience, actor)

    def _export_report(
        self,
        report_id: str,
        fmt: ReportFormat,
        audience: str,
        actor: Actor,
        extra: dict[str, Any] | None = None,
    ) -> tuple[str, str, str]:
        with self.store.lock:
            report = self.get_report(report_id)
            approval = report.approval
            request = {
                "audience": audience,
                "format": report_service.POLICY_FORMAT[fmt],
                "report_id": report_id,
                "approval_id": approval.approval_id if approval else None,
                "fingerprint": report.fingerprint,
            }
            allowed = self.policy.enforce(
                ProposedAction(
                    action="XUAT_BAO_CAO",
                    actor_kind=actor.kind,
                    actor_id=actor.actor_id,
                    actor_role=actor.role,
                    payload=request,
                )
            )
            self.check_role("report.view", actor, action_vi="tải báo cáo nhanh")
            self._check_report_scope("report.view", actor, report.communes, {"report_id": report_id})
            content = report_service.body(report, fmt)
            filename = report_service.export_filename(report, fmt, audience)
            if audience != report_service.INTERNAL:
                self._record_release(report, fmt, request, actor, allowed, content, extra)
            return report_service.media_type(fmt), content, filename

    def _record_release(
        self,
        report: SitRep,
        fmt: ReportFormat,
        request: dict[str, Any],
        actor: Actor,
        allowed: PolicyDecision,
        content: str,
        extra: dict[str, Any] | None,
    ) -> None:
        """Ghi lần gửi ra ngoài (data-model mục 5) và chốt vòng đời CAP khi bản CAP rời hệ thống lần đầu."""
        now = self.now()
        common = {
            **request,
            "role": actor.role.value if actor.role else None,
            **allowed.trace,
            "sha256": hashlib.sha256(content.encode()).hexdigest(),
            **(extra or {}),
        }
        if fmt == "sitrep":
            self.ledger.append(
                actor_kind=actor.kind, actor_id=actor.actor_id, action="REPORT:SITREP", payload=common, at=now
            )
            return
        cap = report.cap
        self.ledger.append(
            actor_kind=actor.kind,
            actor_id=actor.actor_id,
            action="REPORT:XUAT_CAP",
            payload={
                **common,
                "identifier": cap.identifier,
                "status": cap.status,
                "status_reason": self._cap_status_reasons.get(cap.identifier),
                "msg_type": cap.msg_type,
                "references": list(cap.references),
                "sender": cap.sender,
                "area_count": cap.area_count,
                "incident_ids": self._report_areas.get(report.report_id, []),
            },
            at=now,
        )
        if cap.identifier not in self._released_caps:
            self._released_caps.add(cap.identifier)
            self._last_caps[report_scope.series_key(report.communes)] = cap

    def latest_approved_report(self, communes: list[str] | None = None) -> SitRep | None:
        """Bản đã duyệt mới nhất của đúng phạm vi ``communes``."""
        with self.store.lock:
            approved = [
                r for r in self.store.reports.values() if r.approval is not None and r.communes == communes
            ]
            return max(approved, key=lambda r: (r.approval.approved_at, r.created_at), default=None)  # type: ignore[union-attr]

    def export_cap(self, actor: Actor) -> str:
        """CAP 1.2 gửi cấp trên (``GET /api/reports/cap``, contracts mục 0): lối tắt cho bản đã duyệt mới nhất.

        Chưa có bản nào được duyệt thì POL-006 trả ``HOI_NGUOI``: không xuất bản chưa duyệt. Yêu cầu vào hàng "Chờ người
        có thẩm quyền" (F18 T044) và API trả 403 kèm ``action_id``; chỉ huy duyệt mục đó là ký một bản nháp lập ngay lúc
        duyệt, rồi bản ấy mới được phát hành (``REPORT:NHAP``, ``REPORT:DUYET``, ``REPORT:XUAT_CAP``).
        """
        with self.store.lock:
            communes = self.report_communes(actor)
            latest = self.latest_approved_report(communes)
            if latest is not None and latest.approval is not None:
                request: dict[str, Any] = {
                    "audience": "cap_tren",
                    "format": "CAP-1.2",
                    "report_id": latest.report_id,
                    "approval_id": latest.approval.approval_id,
                    "fingerprint": latest.fingerprint,
                }
            else:
                request = {
                    "audience": "cap_tren",
                    "format": "CAP-1.2",
                    "report_id": None,
                    "approval_id": None,
                    **({} if communes is None else {"communes": communes}),
                }
            action = ProposedAction(
                action="XUAT_BAO_CAO",
                actor_kind=actor.kind,
                actor_id=actor.actor_id,
                actor_role=actor.role,
                payload=request,
            )
            decision = self.policy.check(action)
            if decision.allowed and latest is not None:
                return self._export_report(latest.report_id, "cap", "cap_tren", actor)[1]
            if decision.verdict != Verdict.HOI_NGUOI:
                raise PolicyViolationError(decision)  # CHAN: mô hình đề nghị gửi ra ngoài
            raise PolicyViolationError(decision, pending_action_id=self._ask_human(action, decision))

    def _release_cap(
        self, approver: Actor, extra: dict[str, Any] | None = None, communes: list[str] | None = None
    ) -> tuple[str, dict[str, Any]]:
        """Phát hành CAP khi chỉ huy duyệt một yêu cầu xuất đang chờ: lập nháp cho đúng các xã của người yêu cầu, chỉ huy ký
        đúng dấu vết, rồi xuất."""
        with self.store.lock:
            if communes is not None:
                self._check_report_scope("report.approve", approver, communes, {})
            report = self.create_report(approver, communes)
            self.approve_report(report.report_id, report.fingerprint, approver)
            _, xml, _ = self._export_report(report.report_id, "cap", "cap_tren", approver, extra)
            meta = {
                "identifier": report.cap.identifier,
                "report_id": report.report_id,
                "sha256": hashlib.sha256(xml.encode()).hexdigest(),
            }
            return xml, meta

    def export_ledger(
        self, actor: Actor, audience: Literal["noi_bo", "ben_ngoai"] = "noi_bo"
    ) -> tuple[dict[str, Any], list[DecisionLogEntry]]:
        """Xuất toàn bộ nhật ký (F02 T035, contracts/ledger-api.md mục 3): dòng tóm tắt và mọi bản ghi từ seq 0.

        Thứ tự: POL-006 qua ``XUAT_BAO_CAO`` (ra ngoài cần chỉ huy; bị chặn thì nhật ký có dòng ``POLICY:…``), rồi ma
        trận vai ``ledger.export`` (chỉ huy, quản trị; sai vai thì ``AUTH:TU_CHOI``), rồi kiểm chứng và chốt chuỗi
        trong một lần giữ khóa (đứt thì ``LedgerIntegrityError``, API trả 409, không xuất). Cuối cùng ghi một bản ghi
        ``EXPORT``; bản ghi này nằm sau phần đã chốt nên không có trong tệp vừa xuất.
        """
        with self.store.lock:
            request = {"audience": audience, "format": "jsonl", "report": "nhat_ky_quyet_dinh"}
            allowed = self.policy.enforce(
                ProposedAction(
                    action="XUAT_BAO_CAO",
                    actor_kind=actor.kind,
                    actor_id=actor.actor_id,
                    actor_role=actor.role,
                    payload=request,
                )
            )
            self.check_role("ledger.export", actor)
            entries = self.ledger.verified_snapshot()
            now = self.now()
            head = entries[-1].hash if entries else self.ledger.head
            to_seq = entries[-1].seq if entries else None
            summary = {
                "kind": "summary",
                "entries": len(entries),
                "head": head,
                "to_seq": to_seq,
                "exported_at": now.astimezone(UTC).isoformat().replace("+00:00", "Z"),
                "canonical_version": CANONICAL_VERSION,
                "audience": audience,
                "approver_id": actor.actor_id,
            }
            self.ledger.append(
                actor_kind=actor.kind,
                actor_id=actor.actor_id,
                action="EXPORT",
                payload={
                    "audience": audience,
                    "entries": len(entries),
                    "head": head,
                    "to_seq": to_seq,
                    "canonical_version": CANONICAL_VERSION,
                    "role": actor.role.value if actor.role else None,
                    **allowed.trace,
                },
                at=now,
                approver_id=actor.actor_id,
            )
            return summary, entries

    # ------------------------------------------------------------------ diễn tập
    def authorize_reset(self, actor: Actor) -> tuple[dict[str, int], PolicyDecision]:
        """POL-011 cho lệnh làm mới dữ liệu demo; bị chặn thì ghi nhật ký và ném ``PolicyViolationError`` (API: 403).

        Trình phát lại gọi riêng hàm này trước khi trả 409 "đang phát lại", để người không đủ quyền luôn nhận 403 và
        lần thử của họ luôn vào nhật ký.
        """
        with self.store.lock:
            counts = {
                "incidents": len(self.store.incidents),
                "messages": len(self.store.messages),
                "plans": len(self.store.plans),
                "outbox": len(self.store.outbox),
            }
            allowed = self.policy.enforce(
                ProposedAction(
                    action="LAM_MOI_DU_LIEU_DEMO",
                    actor_kind=actor.kind,
                    actor_id=actor.actor_id,
                    actor_role=actor.role,
                    payload={"data_status": self.settings.cap_status, **counts},
                )
            )
            return counts, allowed

    def reset_demo(self, actor: Actor) -> str:
        """Làm mới dữ liệu demo (hợp đồng C4); trả ``boot_id`` của thế hệ dữ liệu mới.

        Qua POL-011: người không đủ quyền, hoặc dữ liệu không phải diễn tập, nhận ``PolicyViolationError`` (API trả
        403) và không có gì bị xóa. Nhật ký không bị sửa hay xóa: dòng ``DEMO_RESET`` khép chuỗi hiện tại, chuỗi được
        cất vào ``<state_dir>/ledger-archive/``, rồi chuỗi mới mở bằng ``LEDGER:CHUOI_MOI`` ghi băm cuối của chuỗi
        cũ. Sự vụ, tin, kế hoạch, hộp thư đi và trạng thái phiên được xóa; đội nạp lại; đồng hồ thôi theo giờ kịch
        bản; luồng SSE đang mở nhận ``stream.reset``. Bên gọi bảo đảm không có buổi phát lại nào đang chạy.
        """
        with self.store.lock:
            counts, allowed = self.authorize_reset(actor)
            old_boot, boot_id = self.store.boot_id, new_boot_id()
            stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
            archive = self.settings.state_dir / "ledger-archive" / f"ledger-{stamp}-{old_boot}.jsonl"
            role = actor.role.value if actor.role else None
            closing = {
                "actor_kind": actor.kind,
                "actor_id": actor.actor_id,
                "action": "DEMO_RESET",
                "payload": {
                    **counts,
                    "role": role,
                    **allowed.trace,
                    "boot_id": old_boot,
                    "next_boot_id": boot_id,
                    "archive": archive.name,
                },
                "at": self.now(),
            }
            # Bước có thể lỗi (chuyển tệp nhật ký) đi trước mọi thay đổi: lỗi thì không có gì bị xóa, đồng hồ giữ nguyên,
            # và nhật ký không ghi một lần làm mới chưa xảy ra. DEMO_RESET chỉ vào chuỗi cũ khi tệp đã cất được.
            try:
                self.ledger.rotate(
                    archive,
                    closing=closing,
                    actor_kind=ActorKind.SYSTEM,
                    actor_id="nhat-ky",
                    action="LEDGER:CHUOI_MOI",
                    # F04 AC-F04-24: bản ghi đầu của phiên mới ghi mã phiên cũ, để nối hai chuỗi khi kiểm toán
                    payload={
                        "reason": "DEMO_RESET",
                        "by": _actor_ref(actor),
                        "boot_id": boot_id,
                        "previous_boot_id": old_boot,
                    },
                    at=self._base_clock(),
                )
            except LEDGER_IO_ERRORS as exc:
                log.warning("làm mới dữ liệu demo thất bại: không cất được nhật ký (%s)", type(exc).__name__)
                try:
                    self.ledger.append(
                        actor_kind=actor.kind,
                        actor_id=actor.actor_id,
                        action="DEMO_RESET:THAT_BAI",
                        payload={"role": role, "boot_id": old_boot, "error": type(exc).__name__},
                        at=self.now(),
                    )
                except LEDGER_IO_ERRORS as again:  # ổ còn đầy: người bấm vẫn phải nhận được câu nói rõ lý do
                    log.error("không ghi được cả dòng DEMO_RESET:THAT_BAI (%s)", type(again).__name__)
                raise DemoResetFailedError(
                    DEMO_RESET_DISK_FULL_VI if is_disk_full(exc) else DEMO_RESET_FAILED_VI
                ) from exc
            self._clock = self._base_clock
            self.simulated_outage = False  # diễn tập lại từ đầu thì không còn mạng giả
            self.store.reset(boot_id)
            self.checkpointer = clear_checkpoints(self.checkpointer)
            self.tracing.clear_flows()
            self._start_session()
            self._intake_turn.notify_all()  # tin đang chờ lượt ghi thuộc thế hệ cũ: đánh thức để chúng bỏ đi
            return boot_id

    def close(self) -> None:
        """Tắt bàn trực: dừng việc nền, ghi nốt rồi nhả mọi tệp trạng thái (kho, kho PII, điểm lưu, nhật ký)."""
        self.stop_background()
        self.images.stop()
        self.geo.close()  # máy khách Goong (nếu đã tạo) và bộ đệm bản đồ
        self.store.close()
        self.vault.close()
        close_checkpointer(self.checkpointer)
        self.ledger.close()  # gộp WAL vào tệp kho nhật ký

    def stop_background(self) -> None:
        """Bảo ``resume_interrupted`` dừng trước tin kế tiếp."""
        self._closing.set()

    # ------------------------------------------------------------------ bất biến theo thời gian
    def tick(self) -> list[str]:
        """I4 (P1 quá hạn → cảnh báo lên trên, một lần cho mỗi lần chờ đội) và I5 (báo hộ lâu không xác nhận → STALE).

        I5 chờ tới lượt sau khi còn tin đã nhận mà chưa ghi xong (đang trích xuất ngoài khóa): tin đó có thể là xác nhận
        mới của chính sự vụ, nên STALE và tin "còn nguy hiểm không" lúc này có thể sai. Hoãn I5 là hướng an toàn (sự vụ
        ở lại hàng chờ). Tin đã hết lượt thử chỉ hoãn I5 của sự vụ đã gắn tin đó (F05 T022). I4 không hoãn.
        """
        alerts: list[str] = []
        with self.store.lock:
            now = self.now()
            intake_settled = not (self._intake_pending or self._intake_deferred or self.intake_queue.retries)
            failed_messages = self.intake_queue.failed.keys()
            for inc in list(self.store.incidents.values()):
                overdue = p1_overdue(inc, now, self.settings.p1_escalation_minutes)
                if overdue and inc.incident_id not in self.store.alerts_sent:
                    self.ledger.append(
                        actor_kind=ActorKind.SYSTEM,
                        actor_id="giam-sat-thoi-gian",
                        action="ALERT:P1_QUA_HAN",
                        incident_id=inc.incident_id,
                        payload={"minutes": self.settings.p1_escalation_minutes},
                        at=now,
                    )
                    self.store.alerts_sent.add(inc.incident_id)  # sau khi ghi được: lần ghi hỏng thì báo lại
                    self.store.emit(
                        "alert",
                        now,
                        {
                            "kind": "P1_QUA_HAN",
                            "incident_id": inc.incident_id,
                            "message_vi": P1_OVERDUE_VI.format(minutes=self.settings.p1_escalation_minutes),
                        },
                    )
                    alerts.append(inc.incident_id)
                self._rescore_waiting(inc, now)
                if (
                    intake_settled
                    and should_go_stale(inc, now, self.settings.stale_after_hours)
                    and failed_messages.isdisjoint(inc.report_ids)
                ):
                    self._walk(inc, [S.STALE], SYSTEM, "báo hộ quá lâu chưa có xác nhận mới (I5)")
                    self._emit(inc)
            # F38 T027 (AC-F38-04, R-08): "ở lại, an toàn" tới hạn thành sự kiện "hết hạn" trong sổ hộ và nhật ký
            self.households.expire(now)
            self.team_contact.check_silence(now)  # F29 AC-F29-03: chỉ báo, không đổi trạng thái
        # F32: gửi tin điểm danh đang chờ, chạy câu trả lời giả tới giờ, đóng đợt quá hạn. Ngoài khóa: câu trả lời giả đi
        # qua cổng tiếp nhận như tin thật, và cổng không được chạy khi bên gọi còn giữ khóa kho.
        self.checkin.tick(self.now())
        self.interop.pump()  # F36: gửi thẻ đã duyệt tới bàn 113 mô phỏng, hỏi trạng thái; cũng ngoài khóa
        if not self._cards_have_a_sender:  # kênh thật chờ mạng ở luồng riêng, không làm trễ lượt canh P1 sau
            self.deliver_cards()  # F15 T024: thử lại các thẻ kênh của đội chưa nhận
        return alerts

    # ------------------------------------------------------------------ truy vấn
    # Đọc kho luôn dưới khóa: luồng khác (phát lại, I4/I5, lệnh của người) đang thêm phần tử thì duyệt dict sẽ
    # ném RuntimeError (HTTP 500), hoặc trả về sự vụ đang sửa dở. Bên đọc nhận bản dựng xong, không giữ tham chiếu.
    def queue(self, viewer: str | None = None) -> list[dict[str, Any]]:
        with self.store.lock:
            ordered = sorted(self.store.incidents.values(), key=sort_key)
            hides = [(i, self.blind.hides(i, viewer)) for i in ordered]
            if self.blind.enabled:  # nhóm "Chờ bạn đánh giá" lên đầu, sắp theo thời gian chờ (AC-F13-18)
                ordered = self.blind.order(hides)
            rows = []
            for i in ordered:
                row = self._view(i, viewer=viewer)
                row["image_count"], row["open_image_flags"] = self.images.counts(i.incident_id)  # F21
                rows.append(row)
            return rows

    # ------------------------------------------------------------------ F21: ảnh
    def set_image_mode(self, mode: Literal["sync", "thread"]) -> None:
        """``thread``: mô tả ảnh ở luồng nền (API); ``sync``: trước khi ``ingest`` trả về (kiểm thử, phát lại)."""
        self._image_mode = mode
        self.images.mode = mode

    IMAGE_ROLES = (Role.TRUC_XA, Role.CHI_HUY)

    def require_image_role(self, actor: Actor) -> None:
        """F21 tự kiểm vai cho tới khi F26 thay bằng đăng nhập và phân quyền (contracts/image-api.md)."""
        if actor.role not in self.IMAGE_ROLES:
            raise RoleDeniedError("image", "vai này không được xem ảnh")

    def review_image_flag(
        self, flag_id: str, conclusion: FlagConclusion, note: str | None, actor: Actor
    ) -> dict[str, Any]:
        """Ghi kết luận cờ ảnh. Không gọi review(), set_priority() hay transition(): mức, trạng thái, C không đổi."""
        from cuunan.service.images import REVIEW_HINT_VI, flag_view

        self.require_image_role(actor)
        role = actor.role
        assert role is not None  # require_image_role đã kiểm
        with self.store.lock:
            try:
                incident_id = self.images.flag(flag_id).incident_id
            except KeyError:
                raise NotFoundError(flag_id) from None
            self.check_scope("incident.review", actor, incident_id)  # F26 T022, T010
            flag = self.images.review_flag(
                flag_id,
                conclusion,
                note,
                actor_id=actor.actor_id,
                role=role,
                redact=lambda t: redact_phones(strip_invisible(t), self.vault)[0],
            )
            return {"flag": flag_view(flag), "hint_vi": REVIEW_HINT_VI}

    def _ticket_incident(self, code: str) -> tuple[str, Incident, str | None]:
        """Mã phiếu → (mã đã chuẩn hóa, sự vụ đang giữ, mã phiếu sự vụ giữ lại nếu phiếu này đã bị gộp).

        Cắt khoảng trắng TRƯỚC khi viết hoa (AC-F16-07): mã dán từ tin nhắn hay dính dấu cách. Mã phiếu cũ của sự vụ đã
        gộp trỏ sang sự vụ giữ lại (F09 GĐ1).
        """
        norm = code.strip().upper()
        iid = self.store.tickets.get(norm)
        if iid is None:
            raise NotFoundError(norm)
        inc = self.incident(iid)
        merged_into = None
        while inc.merged_into is not None:
            inc = self.incident(inc.merged_into)
            merged_into = inc.ticket_code
        return norm, inc, merged_into

    def failed_intake(self, actor: Actor) -> list[dict[str, Any]]:
        """Hàng "Cần xử lý tay" (F05 T022): tin của tiến trình nền đã hết lượt thử, mới nhất trước. Chữ trong tin đã che
        số, tên và tọa độ; không có chuỗi lỗi."""
        with self.store.lock:
            self.check_role("incident.review", actor, None, "xem tin cần xử lý tay")
            rows: list[dict[str, Any]] = []
            for msg_id, failure in reversed(self.intake_queue.failed.items()):
                msg = self.store.messages[msg_id]
                rows.append(
                    {
                        "msg_id": msg_id,
                        "status_vi": "Cần xử lý tay",
                        "channel": msg.channel,
                        "received_at": msg.received_at,
                        "text_redacted": redact_free_text(msg.text),
                        "attempts": failure.attempts,
                    }
                )
            return rows

    def _waiting_message(self, norm: str) -> str | None:
        """(Dưới khóa kho) Mã tin của một mã phiếu đã cấp mà tin chưa có sự vụ; ``None``: đã có sự vụ, hoặc mã lạ."""
        if norm in self.store.tickets:
            return None
        if norm not in self.intake_queue.codes:
            # Biên nhận chỉ sống trong phiên: tin dở của phiên trước còn mã ở nhật ký
            for msg_id, logged in self._logged_ticket_codes().items():
                if logged == norm and msg_id in self.store.messages:
                    self._receipt_for(msg_id)
        return self.intake_queue.codes.get(norm)

    def ticket_status(self, code: str) -> dict[str, Any]:
        with self.store.lock:
            norm = code.strip().upper()
            if (msg_id := self._waiting_message(norm)) is not None:
                # Đã cấp biên nhận, tiến trình nền chưa lập sự vụ (F05 GĐ1): "Đã nhận"
                return {
                    "ticket_code": norm,
                    "status_vi": PUBLIC_STATUS_VI[S.RECEIVED],
                    "updated_at": self.intake_queue.receipts[msg_id].issued_at.isoformat(),
                    "merged_into": None,
                }
            norm, inc, merged_into = self._ticket_incident(code)
            status = PUBLIC_STATUS_VI[inc.state]
            return {
                "ticket_code": norm,
                "status_vi": f"{status} (đã gộp vào {merged_into})" if merged_into else status,
                "updated_at": inc.last_update_at.isoformat(),
                "merged_into": merged_into,
            }

    def citizen_reply(self, code: str, kind: Literal["an_toan", "con_nguy_hiem"]) -> dict[str, Any]:
        """Người giữ mã phiếu trả lời "Tôi đã an toàn" / "Tôi vẫn còn nguy hiểm" (F16 GĐ0, contracts/ticket-http.md mục 2).

        Tác nhân là người, không có vai nội bộ (research.md R-03), nên không vượt được I1, I6 hay kiểm vai của F13.
        Báo an toàn không bao giờ tự đóng: đóng nhầm một sự vụ đang xử lý là có thể bỏ sót người kẹt cùng nhà (spec mục
        Clarifications). Báo còn nguy hiểm thì sự vụ ``STALE`` hay đã bị bác bỏ (I6) về lại hàng chờ; sự vụ đã đóng không
        mở lại được nên lời báo vào cổng như một tin mới; mọi trường hợp chưa đóng thì bàn trực được báo ngay và lời báo ở
        lại trên phiếu tới khi có người liên lạc (``service/citizen_danger.py``). Mọi câu trả lời đều vào nhật ký.
        """
        with self.store.lock:
            waiting = self._waiting_message(code.strip().upper())
            if waiting is not None:
                return self._reply_before_incident(code.strip().upper(), waiting, kind)
            norm, inc, merged_into = self._ticket_incident(code)
            actor = Actor(ActorKind.HUMAN, f"dan:{norm}", role=None)
            now = self.now()
            before = inc.state
            follow_up: str | None = None
            back = kind == "con_nguy_hiem" and before in (S.STALE, S.REJECTED)
            still_open = before != S.RESOLVED
            if kind == "con_nguy_hiem":  # hai câu trái nhau: câu sau thắng (spec mục Trường hợp biên)
                self._citizen_safe_at.pop(inc.incident_id, None)
                if still_open:
                    # I5 tính mốc xác nhận lại từ lúc này, không đưa sự vụ về STALE
                    inc.last_confirmed_at = now
            else:
                self.citizen_danger.withdraw(norm)
            if back:
                # Người dân không có vai nội bộ (bảng tác nhân F01 FR-014), nên hệ thống chuyển theo lời báo; bản ghi
                # CITIZEN:REPLY bên dưới giữ người báo là tác nhân.
                self._walk(inc, [S.TRIAGED], SYSTEM, "người dân báo vẫn còn nguy hiểm")
                ack = "DA_DUA_LAI_HANG_DOI"
            elif before == S.RESOLVED:
                ack = "DA_AN_TOAN_TRUOC" if kind == "an_toan" else "DANG_XU_LY"
                if kind == "con_nguy_hiem":
                    follow_up = self._report_again(norm, inc)
            elif kind == "an_toan":
                # Không tự đóng, kể cả khi STALE: ai biết mã phiếu cũng bấm được, và sự vụ đã gộp còn tin của người
                # khác. Người trực gọi lại xác nhận rồi đóng qua kết quả gọi lại "đã an toàn" (F10).
                self._citizen_safe_at.setdefault(inc.incident_id, now)
                ack = "SE_GOI_LAI"
            else:
                ack = "DANG_XU_LY"
            self.ledger.append(
                actor_kind=actor.kind,
                actor_id=actor.actor_id,
                action="CITIZEN:REPLY",
                incident_id=inc.incident_id,
                payload={
                    "kind": kind,
                    "state": before.value,
                    "ack": ack,
                    "via_merged_ticket": merged_into is not None,
                    **({"follow_up_msg_id": follow_up} if follow_up else {}),
                },
                at=now,
            )
            if kind == "con_nguy_hiem" and still_open:
                self.citizen_danger.report(norm, inc)
            if back:
                self._retriage(inc)
            elif still_open:  # cờ trên phiếu và danh sách gọi lại vừa đổi
                self._emit(inc)
            return {
                "ticket_code": norm,
                "status_vi": PUBLIC_STATUS_VI[inc.state],
                "message_vi": REPLY_ACK[ack],
                "closed": inc.state == S.RESOLVED and before != S.RESOLVED,
            }

    def _reply_before_incident(
        self, norm: str, msg_id: str, kind: Literal["an_toan", "con_nguy_hiem"]
    ) -> dict[str, Any]:
        """(Dưới khóa kho) Trả lời khi tin đã có mã phiếu mà sự vụ chưa lập xong (đang trích xuất, chờ thử lại hay chờ xử
        lý tay). Lời báo chờ rồi thành cờ trên phiếu và danh sách gọi lại khi lập xong; câu sau thắng."""
        now = self.now()
        if kind == "an_toan":
            self._early_safe.setdefault(msg_id, now)
            self.citizen_danger.withdraw(norm)
        else:
            self._early_safe.pop(msg_id, None)
            self.citizen_danger.report(norm, None)
        ack = "SE_GOI_LAI" if kind == "an_toan" else "DANG_XU_LY"
        self.ledger.append(
            actor_kind=ActorKind.HUMAN,
            actor_id=f"dan:{norm}",
            action="CITIZEN:REPLY",
            payload={
                "kind": kind,
                "state": S.RECEIVED.value,
                "ack": ack,
                "via_merged_ticket": False,
                "msg_id": msg_id,
            },
            at=now,
        )
        return {
            "ticket_code": norm,
            "status_vi": PUBLIC_STATUS_VI[S.RECEIVED],
            "message_vi": REPLY_ACK[ack],
            "closed": False,
        }

    def _report_again(self, norm: str, inc: Incident) -> str:
        """(Dưới khóa kho) "Vẫn còn nguy hiểm" cho một sự vụ đã đóng: gửi lại tin gốc của mã phiếu vào cổng như một tin
        mới, mở đầu bằng mã phiếu cũ để bàn trực thấy liên hệ. Trả mã tin.

        Bấm nhiều lần trong lúc tin mới còn chờ thì vẫn là một tin (khóa gửi lặp). Tin gốc nói đã an toàn thì dùng tin
        khác của sự vụ, để lời dẫn và phần chữ không trái nhau; tin đã bị xóa theo hạn lưu thì chỉ còn lời dẫn."""
        source = f"{CLOSED_TICKET_REF}{norm}"
        safe = {r.report_id for r in inc.requests if r.says_already_safe}
        reports = [m for r in inc.report_ids if r not in safe and (m := self.store.messages.get(r))]
        mine = (
            m for m in reports if m.source_ref == source or self._receipt_for(m.msg_id).ticket_code == norm
        )
        first = next(mine, None) or next(iter(reports), None)
        lead = STILL_IN_DANGER_LEAD_VI.format(ticket=norm)
        said = citizen_words(first).removeprefix(lead) if first else ""
        receipt = self._enqueue(
            f"{lead} {said}".strip()[:_MESSAGE_MAX_CHARS],
            first.channel if first else Channel.WEB,
            sender_kind=first.sender_kind if first else SenderKind.KHONG_RO,
            reported_location=first.reported_location if first else None,
            address=first.address_hint if first else None,
            contact_ref=first.contact_ref if first else None,
            source_ref=source,
            idempotency_key=f"{source}:{inc.incident_id}",
            simulated=first.simulated if first else False,
        )
        return receipt.msg_id


__all__ = [
    "CommandCenter",
    "DemoResetFailedError",
    "IngestResult",
    "IntakeSupersededError",
    "NotFoundError",
    "PlanDecision",
    "PolicyViolationError",
    "ReviewDecision",
    "make_llm_client",
]


PINNED_BY_VI = "vị trí ghim"  # nhãn "đã thay bởi ..." của bằng chứng vùng ngập khi người trực ghim vị trí


def _mask_answers(answers: Mapping[str, Any] | None) -> dict[str, Any] | None:
    """Bốn câu trả lời với chữ tự do đã che số, tên, tọa độ (F02), cho sổ bằng chứng và nhật ký."""
    if answers is None:
        return None
    return {k: redact_free_text(v) if isinstance(v, str) else v for k, v in answers.items()}


def _answers_vi(answers: Mapping[str, Any] | None) -> str:
    if not answers:
        return ""
    return (
        f"Ai: {answers['who']}; Ở đâu: {answers['where']}; {answers['people']} người; "
        f"Nguy hiểm: {answers['danger']}"
    )


# Sự vụ đang trong quá trình điều động: tách tin không đổi vị trí và đội của sự vụ gốc (F09 R5)
_DISPATCHING = CommandCenter.DISPATCHING


def _merge_source_flags(old: list[SourceFlag], new: list[SourceFlag]) -> list[SourceFlag]:
    """Mỗi loại cờ một dòng trên sự vụ: gộp danh sách tin, giữ thời điểm gắn đầu tiên."""
    out = {f.kind: f for f in old}
    for f in new:
        known = out.get(f.kind)
        out[f.kind] = (
            f
            if known is None
            else known.model_copy(
                update={"report_ids": list(dict.fromkeys([*known.report_ids, *f.report_ids]))}
            )
        )
    return list(out.values())


def _source_counts(inc: Incident) -> dict[str, int]:
    """Số nguồn ghi vào dòng ``TRIAGE`` (F10 T023): đọc lại được vì sao C ra như vậy."""
    tally = tally_sources(inc)
    return {"direct": tally.direct, "indirect": tally.indirect, "excluded": len(tally.excluded)}


def desk_only(entry: DecisionLogEntry) -> bool:
    """Dòng nhật ký chỉ bàn trực được thấy trong chi tiết sự vụ: cờ số từng báo sai (F10 research.md R-09)."""
    return entry.action == "SOURCE_FLAG" and entry.payload.get("kind") == SourceFlagKind.SO_TUNG_BAO_SAI.value


def _evidence_of_report(e: EvidenceItem, report_id: str) -> bool:
    """Bằng chứng sinh riêng từ một tin (tin báo, tin nói đã an toàn, ảnh kèm tin): đi theo tin khi tin bị tách."""
    if e.type == EvidenceType.ANH:
        return e.source.startswith(f"ảnh kèm tin {report_id},")
    from_report = (EvidenceType.BAO_CAO_DOC_LAP, EvidenceType.MAU_THUAN, EvidenceType.HO_SO_HO)
    return e.type in from_report and e.detail.startswith(f"Tin {report_id} ")


_RANK = {Priority.P1: 0, Priority.CHO_NGUOI_DUYET: 1, Priority.P2: 2, Priority.P3: 3}


def _higher_priority(kept: TriageDecision | None, absorbed: TriageDecision | None) -> TriageDecision | None:
    """Quyết định của sự vụ bị gộp khi nó xếp cao hơn sự vụ giữ lại (bỏ qua "chờ người duyệt", vốn không phải mức)."""
    if absorbed is None or absorbed.category == Priority.CHO_NGUOI_DUYET:
        return None
    if kept is None or _RANK[absorbed.category] < _RANK[kept.category]:
        return absorbed
    return None
