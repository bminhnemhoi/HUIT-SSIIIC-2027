"""Trung tâm điều phối: nơi DUY NHẤT nối các bước, giữ khóa, và đi qua máy trạng thái.

Mọi thay đổi trạng thái sự vụ đều qua ``transition`` (bất biến 5 + I7); mọi tác dụng phụ ra
ngoài đều qua ``PolicyEngine`` (bất biến 3). Thứ tự các bước do đồ thị LangGraph trong
``cuunan.graph`` quyết (supervisor tất định); các hàm ``step_*`` dưới đây là thân của các nút.
"""

from __future__ import annotations

import hashlib
import itertools
import json
import logging
import secrets
import threading
from collections import deque
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any, Literal

from pydantic import BaseModel, Field

from cuunan.auth.permissions import DENIAL_ACTION, PERMISSIONS, RoleDeniedError, denial_message, is_allowed
from cuunan.comms.notifier import STATUS_TEMPLATES, CitizenNotifier, OutboundItem, Recipient
from cuunan.comms.replies import CitizenReply, ReplyPrompt, ReplyRouter, RouteResult
from cuunan.comms.templates import REPLY_ACK, TemplateError, render
from cuunan.config import LlmProvider, OperatingMode, Settings, get_settings
from cuunan.dispatch import plan_dispatch
from cuunan.dispatch.solver import UNASSIGNED_REASON_VI
from cuunan.domain.enums import (
    ActorKind,
    CallbackResult,
    Channel,
    EvidenceType,
    IncidentState,
    LocationResolution,
    Priority,
    Role,
    SenderKind,
    TeamStatus,
    UnassignedReason,
)
from cuunan.domain.models import (
    OUT_OF_AREA_VI,
    CitizenMessage,
    EvidenceItem,
    ExtractedRequest,
    Incident,
    Location,
    ProposedAction,
    RawMessage,
    ReportedLocation,
    Team,
    TriageDecision,
)
from cuunan.domain.state_machine import SYSTEM, Actor, p1_overdue, should_go_stale, transition
from cuunan.extraction import (
    AnthropicClient,
    ExtractionOutcome,
    ExtractionService,
    JsonCache,
    LlmClient,
    LlmError,
    OllamaClient,
    OpenAICompatibleClient,
)
from cuunan.fusion import (
    Deduplicator,
    callback_evidence,
    credibility,
    evidence_for_report,
    merge_into,
    new_incident,
)
from cuunan.geo import AdminResolver, FloodLayer, pluscode
from cuunan.intake.models import TICKET_ALPHABET, IntakeReceipt
from cuunan.intake.queue import IntakeItem, IntakeQueue
from cuunan.ledger import DecisionLedger
from cuunan.nlp.normalize import PiiVault, looks_like_phone, redact_phones, strip_invisible
from cuunan.policy import PolicyDecision, PolicyEngine, PolicyViolationError
from cuunan.reports import build_cap, cap_incidents
from cuunan.service.views import incident_view, plan_view
from cuunan.store import MemoryStore, new_boot_id
from cuunan.triage import ILLUSTRATIVE_ZONE_RULE, sort_key, triage

log = logging.getLogger(__name__)
S = IncidentState
_REPLY_CHANNELS = frozenset({Channel.ZALO, Channel.SMS, Channel.TELEGRAM})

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


class ReviewDecision(BaseModel):
    action: Literal["giu_muc", "doi_muc", "bac_bo"]
    priority: Priority | None = None
    reason: str = Field(min_length=3, max_length=500)


class PlanDecision(BaseModel):
    approve: list[str] = Field(default_factory=list)  # incident_id được duyệt; còn lại quay về hàng chờ
    note: str = ""


@dataclass(frozen=True, slots=True)
class IngestResult:
    msg_id: str
    incident_id: str
    ticket_code: str | None
    state: str
    priority: str | None
    merged: bool


class NotFoundError(KeyError):
    pass


INTAKE_SUPERSEDED_VI = (
    "Dữ liệu demo vừa được làm mới trong lúc hệ thống đang xử lý tin này, nên tin không được đưa vào dữ liệu mới."
    " Hãy gửi lại tin."
)


DEMO_RESET_FAILED_VI = (
    "Không làm mới được dữ liệu demo: không cất được tệp nhật ký (có thể đang bị chương trình khác mở)."
    " Dữ liệu và nhật ký vẫn như trước. Đóng chương trình đang mở tệp nhật ký rồi thử lại."
)


class DemoResetFailedError(RuntimeError):
    """Không cất được nhật ký nên không làm mới dữ liệu demo; không có gì thay đổi (API: 409)."""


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


# Sự vụ ở các trạng thái này vẫn là việc của đội mang assigned_team_id; còn việc thì đội chưa rảnh.
_TEAM_BUSY_STATES = frozenset({S.ASSIGNED, S.EN_ROUTE, S.BLOCKED})
# Tin đến sau chờ mọi tin nhận trước nó ghi xong. Một tin mất lâu nhất hai lần gọi LLM (mô hình nhỏ rồi mô hình lớn),
# mỗi lần tới ba lượt thử, mỗi lượt tới ``llm_timeout_s``. Quá mức đó (LLM treo bất thường) thì tin sau đi trước,
# có ghi cảnh báo, thay vì chờ mãi.
_ORDER_WAIT_LLM_CALLS = 6
PIN_UNCERTAINTY_M = 30.0  # người trực ghim trên bản đồ (hợp đồng C2)
CAP_SENDER = "cuunan@example.com"  # GĐ0: địa chỉ tổng hợp; GĐ1 dùng địa chỉ của Ban Chỉ huy (CAP ký số)


def _needs_place(loc: Location) -> str | None:
    """Lý do sự vụ phải chờ ở NEED_INFO vì vị trí, hoặc None nếu vị trí đủ để đi tiếp."""
    if loc.resolution == LocationResolution.KHONG_RO:
        return "thiếu vị trí"
    if loc.in_area is False:
        return OUT_OF_AREA_VI
    return None


def _actor_ref(actor: Actor | None) -> str | None:
    return None if actor is None else f"{actor.kind}:{actor.actor_id}:{actor.role}"


# Bất biến 4 / I3 (AC-F01-14, AC-F18-06): hệ thống không bao giờ tự hạ P1. Tin mới làm mức tính lại thấp hơn thì
# đề nghị hạ mức của hệ thống đi qua cổng chính sách và bị POL-001 chặn (một dòng POLICY:CHAN); sự vụ giữ P1 và giữ
# nguyên trạng thái, nên sự vụ ở TRIAGED vẫn nằm trong hàng chờ điều động. Chỉ người có vai trò, có lý do, qua POL-001
# mới hạ được P1.
P1_HOLD_VI = "hệ thống đề xuất hạ mức, chờ người quyết"

# Bảng chuyển, dòng 19: hệ thống không tự đề nghị cấp trên hỗ trợ thay người chỉ huy, chỉ cảnh báo.
# P1 ở lại hàng chờ nên lần đề xuất sau (khi có đội rảnh) vẫn xét nó.
# GĐ0 chưa có lệnh API đưa sự vụ vào ESCALATED, nên lời nhắc nói rõ việc đề nghị cấp trên làm ngoài hệ thống.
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
    "P1 đang chờ người trực xem lại nên chưa được đề xuất. Đội {team} được giữ cho sự vụ này, không giao cho sự vụ"
    " khác trong phương án. Xem lại sự vụ (giữ hoặc đổi mức) rồi đề xuất lại."
)


def _hold_p1(old: TriageDecision, computed: TriageDecision) -> TriageDecision:
    """Giữ mức P1 (và người đã quyết, nếu có); chỉ làm mới số liệu và ghi rõ hệ thống tính ra gì."""
    shown = "chờ người duyệt" if computed.category == Priority.CHO_NGUOI_DUYET else computed.category.value
    who = f", người trực đã quyết: {old.override_reason}" if old.decided_by == ActorKind.HUMAN else ""
    note = (
        f"P1 (giữ nguyên{who}): {P1_HOLD_VI}. Tin mới khiến hệ thống tính lại ra {shown}, nhưng chỉ con người"
        " được hạ P1 (POL-001). Lần tính lại: "
    )
    # căn cứ của P1 vẫn hiện, kèm nhãn nếu căn cứ đó chỉ dựa vào vùng ngập minh họa
    life = [h for h in old.rule_hits if h.startswith("R_TINH_MANG") or h == ILLUSTRATIVE_ZONE_RULE]
    return old.model_copy(
        update={
            "urgency": computed.urgency,
            "credibility": computed.credibility,
            "actionability": computed.actionability,
            "criteria": computed.criteria,
            "evidence_ids": computed.evidence_ids,
            "rule_hits": list(dict.fromkeys([*life, *computed.rule_hits])),
            "rationale_vi": (note + computed.rationale_vi)[:800],
        }
    )


class CommandCenter:
    def __init__(
        self,
        settings: Settings | None = None,
        *,
        client: LlmClient | None = None,
        use_configured_client: bool = True,
        clock: Callable[[], datetime] | None = None,
    ) -> None:
        self.settings = s = settings or get_settings()
        if s.mode == OperatingMode.OFFLINE:
            from cuunan.graph import disable_remote_tracing

            disable_remote_tracing()  # không vết chạy nào rời máy, kể cả khi môi trường bật LangSmith
        ref = s.data_dir / "reference"
        self._base_clock = clock or (lambda: datetime.now(UTC))
        self._clock = self._base_clock
        self.ledger = DecisionLedger(s.state_dir / "ledger.jsonl" if s.persist_ledger else None)
        self.policy = PolicyEngine(self.ledger, clock=self.now)  # self.now theo cả set_clock (phát lại)
        self.resolver = AdminResolver(
            s.operating_provinces, ref / "admin_aliases.csv", area_hint=s.area_hint_old_provinces
        )
        self.flood = FloodLayer.load(ref / "flood_zones.geojson")
        self.cache = JsonCache(s.llm_cache_path, seed=s.llm_cache_seed_path)
        llm = client if client is not None else (make_llm_client(s) if use_configured_client else None)
        self.llm_provider = llm.provider if llm is not None else "none"
        self.extraction = ExtractionService(s, self.resolver, llm, self.cache, self.policy)
        self.store = MemoryStore()
        # Lượt ghi của tin tiếp nhận: số thứ tự lấy lúc nhận tin, chờ trên chính khóa kho (xem ``ingest``).
        self._intake_turn = threading.Condition(self.store.lock)
        self._intake_tickets = itertools.count(1)
        self._contact_key = s.load_contact_key()
        self._start_session()

    def _start_session(self) -> None:
        """Trạng thái của một phiên vận hành: lập khi khởi động, lập lại khi làm mới dữ liệu demo.

        Gồm kho PII, bộ gộp trùng, việc đang chờ người và trạng thái các đồ thị (checkpoint của ``interrupt()``).
        Đội nạp lại từ dữ liệu tham chiếu. Bộ đệm LLM được giữ (bộ đệm làm nóng cho kịch bản, dùng chung các phiên).
        """
        from cuunan.graph import build_dispatch_graph, build_intake_graph, build_review_graph

        s = self.settings
        self.vault = PiiVault(
            salt=s.ledger_salt.get_secret_value().encode() or None, contact_key=self._contact_key
        )
        self.dedup = Deduplicator(
            s.dedup_radius_m,
            s.dedup_window_min,
            s.dedup_text_threshold,
            flag_threshold=s.dedup_flag_threshold,
            admin_names=self.resolver.admin_names,
        )
        self._requests: dict[str, ExtractedRequest] = {}
        self._extracted: dict[str, ExtractionOutcome] = {}  # trích xuất xong, chờ ``step_fuse`` ghi dưới khóa
        self.intake_queue = IntakeQueue()
        self._feedback_outbox_keys: set[str] = set()
        self._bot_reply_results: dict[tuple[Channel, str, str, str], RouteResult] = {}
        self._citizen_callbacks: set[str] = set()
        self.reply_router = ReplyRouter(
            state_for=self._state_for_reply,
            apply_reply=self._apply_bot_reply,
            send_choice=self._send_reply_choice,
        )
        self.store.citizen_replies = self.reply_router.citizen_replies
        self.notifier = CitizenNotifier(
            recipients_for=self._feedback_recipients,
            authorize=self._authorize_feedback,
            enqueue=self._enqueue_feedback,
            clock=self.now,
        )
        self._flood: dict[
            str, deque[datetime]
        ] = {}  # contact_ref -> giờ nhận các tin trong cửa sổ trượt (F05 T022)
        self._intake_pending: set[int] = set()  # số thứ tự của các tin đã nhận, chưa ghi xong
        self._review_open: set[str] = set()
        self._plan_threads: dict[str, str] = {}
        self._propose_requester: dict[str, Actor | None] = {}
        self.load_teams()
        self.intake_graph = build_intake_graph(self)
        self.review_graph = build_review_graph(self)
        self.dispatch_graph = build_dispatch_graph(self)

    # ------------------------------------------------------------------ tiện ích
    def now(self) -> datetime:
        return self._clock()

    def set_clock(self, clock: Callable[[], datetime]) -> None:
        self._clock = clock

    def load_teams(self) -> None:
        path = self.settings.data_dir / "reference" / "teams.json"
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
            self.store.teams[team.team_id] = team

    def incident(self, incident_id: str) -> Incident:
        try:
            return self.store.incidents[incident_id]
        except KeyError:
            raise NotFoundError(incident_id) from None

    def _emit(self, inc: Incident) -> None:
        self.store.emit("incident.upserted", self.now(), incident_view(inc))

    def _new_ticket(self) -> str:
        while True:
            code = "".join(secrets.choice(TICKET_ALPHABET) for _ in range(6))
            if code not in self.store.tickets and code not in self.intake_queue.codes:
                return code

    def _walk(self, inc: Incident, path: list[IncidentState], actor: Actor, reason: str) -> None:
        prev = inc.state
        for to in path:
            transition(inc, to, actor=actor, ledger=self.ledger, reason=reason, at=self.now())
        if inc.state in {S.RESOLVED, S.REJECTED}:
            self._citizen_callbacks.discard(inc.incident_id)
        if inc.state in STATUS_TEMPLATES or (prev == S.EN_ROUTE and inc.state == S.TRIAGED):
            if not path:
                return
            final = f"STATE:{path[-2] if len(path) > 1 else prev}->{inc.state}"
            seq = next(
                entry.seq
                for entry in reversed(self.ledger.for_incident(inc.incident_id))
                if entry.action == final
            )
            self.notifier.on_transition(inc, prev, inc.state, seq)

    def _require_role(
        self, op: str, actor: Actor, incident_id: str | None = None, action_vi: str | None = None
    ) -> None:
        """Ma trận quyền của máy chủ (F26, F13 FR-005): sai vai thì ghi đúng một ``AUTH:TU_CHOI`` rồi ném lỗi (API: 403).

        Gọi SAU lá chắn chính sách ở những thao tác có luật riêng (hạ P1: POL-001, bác bỏ: POL-005), để lần chặn đó vẫn
        là một dòng ``POLICY:CHAN`` với thông báo của lá chắn (AC-F13-08, AC-F18-07), và TRƯỚC mọi thay đổi.
        """
        if is_allowed(op, actor):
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
        )
        raise RoleDeniedError(op, denial_message(op, action_vi))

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
        idempotency_key: str | None = None,
    ) -> IngestResult:
        """Đi qua cùng cổng tiếp nhận, xử lý ngay cho trình phát lại và hợp đồng GĐ0."""
        with self.store.lock:
            while True:
                _, item = self._accept(
                    text,
                    channel,
                    received_at,
                    sender_kind=sender_kind,
                    phone=phone,
                    source_ref=source_ref,
                    reported_location=reported_location,
                    idempotency_key=idempotency_key,
                )
                if item is not None:
                    break
                assert idempotency_key is not None
                result = self._await_first_result((channel.value, idempotency_key))
                if result is not None:
                    return result
        return self._process_intake(item)

    def accept(
        self,
        text: str,
        channel: Channel,
        received_at: datetime | None = None,
        *,
        sender_kind: SenderKind = SenderKind.KHONG_RO,
        phone: str | None = None,
        source_ref: str | None = None,
        reported_location: ReportedLocation | None = None,
        idempotency_key: str | None = None,
    ) -> IntakeReceipt | RouteResult:
        """Định tuyến câu trả lời bot, hoặc lưu tin mới và cấp mã trước khi trích xuất."""
        with self.store.lock:
            if channel in _REPLY_CHANNELS and phone and looks_like_phone(phone):
                contact = self.vault.store(phone)
                # Giữ kết quả khi bộ nối gửi lại cùng update_id, kể cả khi sự vụ đã đổi trạng thái.
                key = (
                    (channel, idempotency_key, contact, hashlib.sha256(text.encode()).hexdigest())
                    if idempotency_key
                    else None
                )
                cached = self._bot_reply_results.get(key) if key is not None else None
                if cached is not None:
                    return cached
                if (channel.value, idempotency_key) not in self.store.idempotency:
                    routed = self.reply_router.try_route(
                        text=text, contact_ref=contact, channel=channel, at=received_at or self.now()
                    )
                    if routed.kind != "NOT_A_REPLY":
                        if key is not None:
                            self._bot_reply_results[key] = routed
                        return routed
            receipt, item = self._accept(
                text,
                channel,
                received_at,
                sender_kind=sender_kind,
                phone=phone,
                source_ref=source_ref,
                reported_location=reported_location,
                idempotency_key=idempotency_key,
            )
            if item is not None:
                self.intake_queue.pending.append(item)
            return receipt

    def accept_call(self, text: str, phone: str | None, actor: Actor) -> IntakeReceipt:
        """Cán bộ trực nhập cuộc gọi (F05 T041, AC-F05-20): kênh hotline, tác nhân là người nhập, số vào kho PII."""
        with self.store.lock:
            self._require_role("intake.call", actor, None, "nhập cuộc gọi")
            receipt, item = self._accept(text, Channel.HOTLINE, phone=phone)
            self.ledger.append(
                actor_kind=actor.kind,
                actor_id=actor.actor_id,
                action="CALL:ENTERED",
                payload={"msg_id": receipt.msg_id, "ticket_code": receipt.ticket_code},
                at=self.now(),
            )
            if item is not None:
                self.intake_queue.pending.append(item)
            return receipt

    def run_once(self) -> IngestResult | None:
        """Lấy tin đến sớm nhất đang chờ và xử lý qua supervisor."""
        with self.store.lock:
            if not self.intake_queue.pending:
                return None
            item = self.intake_queue.pending.popleft()
        return self._process_intake(item)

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
        idempotency_key: str | None = None,
    ) -> tuple[IntakeReceipt, IntakeItem | None]:
        """Lưu tin đã che PII và ghi biên nhận dưới khóa kho."""
        idem = (channel.value, idempotency_key) if idempotency_key else None
        # Khóa do bên gửi chọn: chỉ coi là "tin lặp" khi CÙNG nội dung. Trùng khóa mà khác nội dung thì vẫn nhận như
        # tin mới: không bao giờ nuốt một tin kêu cứu, cũng không trả mã phiếu của người khác.
        body_sha = hashlib.sha256(f"{text}\x1f{phone or ''}\x1f{sender_kind.value}".encode()).hexdigest()
        seen = self.store.idempotency.get(idem) if idem is not None else None
        if idem is not None and seen is not None:
            key_sha = hashlib.sha256(idem[1].encode()).hexdigest()[
                :16
            ]  # khóa có thể mang mã người dùng của kênh
            first = self.intake_queue.receipts[seen[0]] if seen[1] == body_sha else None
            if first is not None:
                self.ledger.append(
                    actor_kind=ActorKind.SYSTEM,
                    actor_id="cong-tiep-nhan",
                    action="MSG:DUPLICATE",
                    payload={"msg_id": first.msg_id, "channel": channel.value, "key_sha256": key_sha},
                    at=self.now(),
                )
                return first, None
            if seen[1] != body_sha:
                self.ledger.append(
                    actor_kind=ActorKind.SYSTEM,
                    actor_id="cong-tiep-nhan",
                    action="MSG:IDEMPOTENCY_MISMATCH",
                    payload={"first_msg_id": seen[0], "channel": channel.value, "key_sha256": key_sha},
                    at=self.now(),
                )
                idem = None  # nhận như tin thường; khóa vẫn thuộc về tin đầu
        # Bỏ ký tự vô hình TRƯỚC khi che: "0900\u200b000123" dán từ Zalo không khớp mẫu SĐT, số thô lọt vào bản
        # lưu, tới LLM và qua cả POL-003. Bản lưu không có ký tự vô hình; quy tắc vốn đã bỏ chúng khi so khớp.
        redacted, refs = redact_phones(strip_invisible(text), self.vault)
        # Ô SĐT ghi "không có", "0", "-" thì không phải số liên lạc: mọi ô như vậy từng băm ra CÙNG một
        # contact_ref, làm tin của những người khác nhau bị gộp chắc chắn.
        contact = (
            self.vault.store(phone) if phone and looks_like_phone(phone) else (refs[0] if refs else None)
        )
        msg = RawMessage(
            channel=channel,
            received_at=received_at or self.now(),
            text=redacted,
            sender_kind=sender_kind,
            contact_ref=contact,
            source_ref=source_ref,
            reported_location=reported_location,
        )
        receipt = IntakeReceipt(
            ticket_code=self._new_ticket(),
            msg_id=msg.msg_id,
            issued_at=max(self.now(), msg.received_at),
            received_at=msg.received_at,
        )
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
            },
            at=self.now(),
        )
        self.store.messages[msg.msg_id] = msg
        self.intake_queue.record(receipt)
        self._flag_flood(msg)
        if idem is not None:
            self.store.idempotency[idem] = (msg.msg_id, body_sha)
        turn = next(self._intake_tickets)
        self._intake_pending.add(turn)
        return receipt, IntakeItem(msg.msg_id, self.store.boot_id, turn, idem)

    def _process_intake(self, item: IntakeItem) -> IngestResult:
        msg_id, boot, turn, idem = item.msg_id, item.boot_id, item.turn, item.idem
        with self.store.lock:
            if self.store.boot_id != boot:
                raise IntakeSupersededError(INTAKE_SUPERSEDED_VI)
            graph, pending = self.intake_graph, self._intake_pending
        thread = f"msg:{msg_id}"
        try:
            # Chặng 2, ngoài khóa: đồ thị chạy nút "extract" rồi dừng (interrupt_after).
            graph.invoke({"msg_id": msg_id}, {"configurable": {"thread_id": thread}})
            with self._intake_turn:
                self._await_turn(turn, pending, boot)
                if self.store.boot_id != boot:
                    raise IntakeSupersededError(INTAKE_SUPERSEDED_VI)
                # Chặng 3, dưới khóa: đồ thị chạy tiếp fuse → triage → notify.
                out = graph.invoke(None, {"configurable": {"thread_id": thread}})
                inc = self.incident(out["incident_id"])
                result = IngestResult(
                    msg_id=msg_id,
                    incident_id=inc.incident_id,
                    ticket_code=self.intake_queue.receipts[msg_id].ticket_code,
                    state=inc.state.value,
                    priority=inc.triage.category.value if inc.triage else None,
                    merged=not out.get("is_new", True),
                )
                if idem is not None:
                    self.store.ingest_results[msg_id] = result
                return result
        finally:
            with self._intake_turn:
                # Lần đầu lỗi giữa chừng: gỡ khóa để lần gửi lại được xử lý như tin mới, không chờ mãi.
                if (
                    idem is not None
                    and msg_id not in self.store.ingest_results
                    and self.store.idempotency.get(idem, ("",))[0] == msg_id
                ):
                    del self.store.idempotency[idem]
                pending.discard(turn)
                # Tin bị bỏ hoặc lỗi giữa chừng: không để kết quả trích xuất mồ côi.
                self._extracted.pop(msg_id, None)
                self._intake_turn.notify_all()

    def _await_first_result(self, idem: tuple[str, str]) -> IngestResult | None:
        """(Đang giữ khóa kho) Chờ lần nhận đầu của cặp (kênh, khóa) xử lý xong và trả kết quả của nó.

        Trả ``None`` khi lần đầu đã lỗi và khóa được gỡ: bên gọi xử lý tin như tin mới. Dữ liệu demo được làm mới
        trong lúc chờ: ``IntakeSupersededError`` như mọi tin đang xử lý dở.
        """
        first_id, boot = self.store.idempotency[idem][0], self.store.boot_id

        def settled() -> bool:
            return (
                first_id in self.store.ingest_results
                or self.store.idempotency.get(idem, ("",))[0] != first_id
                or self.store.boot_id != boot
            )

        with self._intake_turn:
            if not self._intake_turn.wait_for(settled, _ORDER_WAIT_LLM_CALLS * self.settings.llm_timeout_s):
                raise TimeoutError(f"tin cùng khóa idempotency trên kênh {idem[0]} vẫn đang xử lý")
            if self.store.boot_id != boot:
                raise IntakeSupersededError(INTAKE_SUPERSEDED_VI)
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

    # ------------------------------------------------------------------ thân các nút đồ thị tiếp nhận
    def _flag_flood(self, msg: RawMessage) -> None:
        """Cửa sổ trượt theo khóa liên lạc (F05 T022, AC-F05-10). Chỉ GẮN CỜ: tin vẫn được lưu và đi qua đủ bộ quy tắc,
        nên tin tính mạng của cùng số vẫn ra P1; cờ không bao giờ hạ mức ưu tiên hay bỏ tin."""
        if msg.contact_ref is None:
            return
        window = timedelta(seconds=self.settings.intake_flood_window_s)
        times = self._flood.setdefault(msg.contact_ref, deque())
        while times and times[0] <= msg.received_at - window:
            times.popleft()
        times.append(msg.received_at)
        if len(times) > self.settings.intake_flood_max:
            self.ledger.append(
                actor_kind=ActorKind.SYSTEM,
                actor_id="cong-tiep-nhan",
                action="MSG:FLAGGED_FLOOD",
                payload={
                    "msg_id": msg.msg_id,
                    "count": len(times),
                    "window_s": self.settings.intake_flood_window_s,
                },
                at=self.now(),
            )

    def _clip_for_extraction(self, msg: RawMessage) -> RawMessage:
        """Tin quá dài: lưu nguyên văn, chỉ phần đầu vào trích xuất; ghi MSG:TRUNCATED (F05 T022, AC-F05-09)."""
        cap = self.settings.intake_extract_max_chars
        if len(msg.text) <= cap:
            return msg
        self.ledger.append(
            actor_kind=ActorKind.SYSTEM,
            actor_id="cong-tiep-nhan",
            action="MSG:TRUNCATED",
            payload={"msg_id": msg.msg_id, "chars": len(msg.text), "kept": cap},
            at=self.now(),
        )
        return msg.model_copy(update={"text": msg.text[:cap]})

    def step_extract(self, msg_id: str) -> dict[str, Any]:
        """Chạy NGOÀI khóa kho: quy tắc, rồi LLM tới ``llm_timeout_s``. Không sửa kho, không ghi nhật ký quyết định
        của tin (chỉ POL-003 ghi phán quyết khi gọi LLM đám mây; nhật ký có khóa riêng).

        Kết quả chờ ở ``_extracted`` để ``step_fuse`` ghi dưới khóa. Tin đã mất vì dữ liệu demo vừa được làm mới thì
        không trích xuất nữa; ``ingest`` bỏ nó.
        """
        msg = self.store.messages.get(msg_id)
        if msg is None:
            return {}
        outcome = self.extraction.extract(self._clip_for_extraction(msg))
        self._extracted[msg_id] = outcome
        return {"source": outcome.request.source.value}

    def _record_extraction(self, msg_id: str) -> ExtractedRequest:
        """Đầu chặng ghi (dưới khóa): nhận kết quả của ``step_extract`` và ghi ``EXTRACT`` vào nhật ký."""
        outcome = self._extracted.pop(msg_id)
        req = outcome.request
        self._requests[msg_id] = req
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
                # F07 T018: tên trường mà mô hình và quy tắc bất đồng (chỉ tên trường, không có văn bản tin)
                "disagreements": list(outcome.disagreements),
            },
            model_version=req.model_version,
            at=self.now(),
        )
        return req

    def step_fuse(self, msg_id: str) -> dict[str, Any]:
        req = self._record_extraction(msg_id)
        msg, now = self.store.messages[msg_id], self.now()
        candidates = [i for i in self.store.incidents.values() if i.state != S.RESOLVED]
        match = self.dedup.best_match(req, msg.text, candidates)
        if match is not None:
            inc = self.incident(match.incident_id)
            merge_into(inc, req, now)
            self.ledger.append(
                actor_kind=ActorKind.SYSTEM,
                actor_id="hop-nhat",
                action="MERGE",
                incident_id=inc.incident_id,
                payload={"msg_id": msg_id, "score": match.score, "reasons": list(match.reasons)},
                at=now,
            )
            self._after_new_info(inc, req)
            is_new = False
        else:
            inc = new_incident(req)
            inc.state = S.RECEIVED
            inc.ticket_code = self.intake_queue.receipts[msg_id].ticket_code
            self.store.incidents[inc.incident_id] = inc
            self._walk(inc, [S.NORMALISED], SYSTEM, "đã chuẩn hóa và trích xuất")
            if (why := _needs_place(req.location)) is not None:
                self._walk(inc, [S.NEED_INFO], SYSTEM, why)
            else:
                self._walk(inc, [S.CLUSTERED, S.UNCONFIRMED], SYSTEM, "sự vụ mới, chưa xác minh")
            is_new = True
        self.dedup.remember(inc.incident_id, msg.text)
        self.store.msg_to_incident[msg_id] = inc.incident_id
        receipt = self.intake_queue.link(msg_id, inc.incident_id, primary=is_new)
        self.store.tickets[receipt.ticket_code] = inc.incident_id
        inc.evidence = [*inc.evidence, *evidence_for_report(inc, req, self.flood, now)]
        return {"incident_id": inc.incident_id, "is_new": is_new}

    def _after_new_info(self, inc: Incident, req: ExtractedRequest) -> None:
        """Tin mới gắn vào sự vụ cũ có thể mở lại hoặc gỡ chặn nó."""
        if inc.state == S.NEED_INFO and _needs_place(inc.location) is None:
            self._walk(inc, [S.NORMALISED, S.CLUSTERED, S.UNCONFIRMED], SYSTEM, "người dân bổ sung vị trí")
        elif inc.state == S.REJECTED and not req.says_already_safe:
            self._walk(inc, [S.TRIAGED], SYSTEM, "có tin mới mâu thuẫn với quyết định bác bỏ (I6)")
        elif inc.state == S.STALE and not req.says_already_safe:
            self._walk(inc, [S.TRIAGED], SYSTEM, "có tin mới: còn nguy hiểm")

    def step_triage(self, incident_id: str) -> dict[str, Any]:
        inc = self.incident(incident_id)
        self._retriage(inc)
        return {"state": inc.state.value}

    def _retriage(self, inc: Incident) -> None:
        now = self.now()
        inc.credibility, parts = credibility(inc)
        computed = triage(
            inc, now, abstain_below_confidence=self.settings.abstain_below_extraction_confidence
        )
        decision, old = computed, inc.triage
        if old is not None and old.category == Priority.P1 and computed.category != Priority.P1:
            # P1 do ai đặt cũng vậy: đề nghị hạ của hệ thống bị cổng chặn, sự vụ giữ P1 và giữ trạng thái
            self._block_system_downgrade(inc, computed)
            decision = _hold_p1(old, computed)
        elif old is not None and old.decided_by == ActorKind.HUMAN:
            if decision.category == Priority.P1 and old.category != Priority.P1:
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
        payload: dict[str, Any] = {
            "category": decision.category.value,
            "urgency": decision.urgency,
            "credibility": decision.credibility,
            "credibility_parts": parts,
            "rule_hits": decision.rule_hits,
            "abstained": decision.abstained,
            "decided_by": decision.decided_by.value,
        }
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

    def step_notify(self, incident_id: str, is_new: bool, msg_id: str) -> dict[str, Any]:
        inc = self.incident(incident_id)
        receipt = self.intake_queue.receipts[msg_id]
        if is_new or self.store.messages[msg_id].contact_ref is not None:
            self._send("TIEP_NHAN", inc, receipt=receipt)
        if is_new and inc.state == S.NEED_INFO:
            self._send("HOI_VI_TRI", inc, receipt=receipt)
        return {}

    # ------------------------------------------------------------------ tin cho người dân
    def _send(
        self, template_id: str, inc: Incident, *, receipt: IntakeReceipt | None = None, **slots: object
    ) -> bool:
        ticket = receipt.ticket_code if receipt else inc.ticket_code
        if ticket is None:
            return False
        if receipt is not None:
            source = self.store.messages[receipt.msg_id]
            contact, channel = source.contact_ref, source.channel
        else:
            contact = next((r.contact_ref for r in reversed(inc.requests) if r.contact_ref), None)
            channel = inc.requests[0].channel if inc.requests else Channel.WEB
        try:
            msg = render(template_id, ticket=ticket, channel=channel, contact_ref=contact, **slots)
        except TemplateError:
            log.exception("mẫu tin lỗi")
            return False
        if not self._authorize_feedback(msg):
            return False
        self._publish_feedback(msg, inc.incident_id)
        return True

    def _feedback_recipients(self, incident_id: str) -> list[Recipient]:
        recipients = []
        seen: set[str] = set()
        for report_id in reversed(self.incident(incident_id).report_ids):
            receipt = self.intake_queue.receipts.get(report_id)
            raw = self.store.messages.get(report_id)
            if receipt is None or raw is None:
                continue
            if raw.contact_ref is not None:
                if raw.contact_ref in seen:
                    continue
                seen.add(raw.contact_ref)
            recipients.append(Recipient(raw.contact_ref, receipt.ticket_code, raw.channel))
        return recipients

    def _authorize_feedback(self, msg: CitizenMessage) -> bool:
        incident_id = self.store.tickets.get(msg.ticket_code)
        if incident_id is None:
            return False
        decision = self.policy.check(
            ProposedAction(
                action="GUI_TIN_DAN",
                actor_kind=ActorKind.SYSTEM,
                actor_id="truyen-thong",
                incident_id=incident_id,
                payload={
                    "template_id": msg.template_id,
                    "body_vi": msg.body_vi,
                    "state": self.incident(incident_id).state.value,
                },
            )
        )
        return decision.allowed

    def _enqueue_feedback(self, item: OutboundItem) -> bool:
        with self.store.lock:
            if item.idempotency_key in self._feedback_outbox_keys:
                return False
            msg = item.message
            incident_id = self.store.tickets.get(msg.ticket_code)
            if incident_id is None:
                return False
            self._publish_feedback(msg, incident_id)
            self._feedback_outbox_keys.add(item.idempotency_key)
            return True

    def _publish_feedback(self, msg: CitizenMessage, incident_id: str) -> None:
        now = self.now()
        self.store.outbox.append(msg)
        self.ledger.append(
            actor_kind=ActorKind.SYSTEM,
            actor_id="truyen-thong",
            action="OUTBOX",
            incident_id=incident_id,
            payload={"template_id": msg.template_id, "has_contact": msg.contact_ref is not None},
            at=now,
        )
        self.store.emit("outbox", now, {"incident_id": incident_id, **msg.model_dump(mode="json")})
        if (
            msg.template_id == "CON_NGUY_HIEM"
            and msg.contact_ref is not None
            and msg.channel in _REPLY_CHANNELS
        ):
            self.reply_router.record_prompt(
                ReplyPrompt(incident_id, msg.contact_ref, msg.ticket_code, msg.template_id, now)
            )

    def _send_reply_choice(self, msg: CitizenMessage) -> bool:
        if not self._authorize_feedback(msg):
            return False
        self._publish_feedback(msg, self.store.tickets[msg.ticket_code])
        return True

    def _state_for_reply(self, incident_id: str) -> S | None:
        inc = self.store.incidents.get(incident_id)
        return inc.state if inc else None

    def _apply_bot_reply(self, reply: CitizenReply) -> None:
        inc = self.incident(reply.incident_id)
        receipt = next(
            item
            for item in self._feedback_recipients(inc.incident_id)
            if item.contact_ref == reply.contact_ref
        )
        if reply.kind != "an_toan" and reply.kind != "con_nguy_hiem":
            return
        before = inc.state
        self.citizen_reply(receipt.ticket_code, reply.kind)
        if reply.kind != "an_toan" or before == S.STALE:
            return
        inc.evidence = [
            *inc.evidence,
            EvidenceItem(
                type=EvidenceType.MAU_THUAN,
                detail="người dân báo đã an toàn",
                source="trả lời qua kênh tiếp nhận",
                at=reply.received_at,
            ),
        ]
        if inc.state == S.TRIAGED:
            actor = Actor(ActorKind.HUMAN, f"dan:{receipt.ticket_code}")
            self._walk(inc, [S.REVIEW], actor, "cần gọi lại xác nhận người dân đã an toàn")
        if inc.state == S.REVIEW:
            self._open_review(inc)
        else:
            # Đang phân công/điều động: giữ trạng thái đội. Bàn trực xác minh qua nghiệp vụ gọi lại.
            self._citizen_callbacks.add(inc.incident_id)
        self._emit(inc)

    # ------------------------------------------------------------------ duyệt của con người
    def _open_review(self, inc: Incident) -> None:
        if inc.incident_id in self._review_open:
            return
        self._review_open.add(inc.incident_id)
        self.review_graph.invoke(
            {"incident_id": inc.incident_id}, {"configurable": {"thread_id": f"review:{inc.incident_id}"}}
        )

    def pending_reviews(self) -> list[str]:
        with self.store.lock:
            return sorted(self._review_open | self._citizen_callbacks)

    def review(self, incident_id: str, decision: ReviewDecision, actor: Actor) -> dict[str, Any]:
        from langgraph.types import Command

        with self.store.lock:
            inc = self.incident(incident_id)
            if incident_id not in self._review_open or inc.state != S.REVIEW:
                raise ValueError("sự vụ không ở hàng chờ duyệt")
            if actor.kind != ActorKind.HUMAN:
                raise PermissionError("chỉ con người được duyệt")
            self._precheck_review(inc, decision, actor)
            self._require_role("incident.review", actor, incident_id, "duyệt sự vụ")
            resume = {
                "decision": decision.model_dump(mode="json"),
                "actor_id": actor.actor_id,
                "role": actor.role.value if actor.role else None,
            }
            self.review_graph.invoke(
                Command(resume=resume), {"configurable": {"thread_id": f"review:{incident_id}"}}
            )
            return incident_view(inc, detail=True)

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
        return self.policy.enforce(
            ProposedAction(
                action="DOI_MUC_UU_TIEN",
                actor_kind=actor.kind,
                actor_id=actor.actor_id,
                actor_role=actor.role,
                incident_id=inc.incident_id,
                payload={"from": old.value if old else None, "to": new.value, "reason": reason},
            )
        )

    def apply_review(self, incident_id: str, payload: dict[str, Any]) -> None:
        """Thân nút sau ``interrupt()`` của đồ thị duyệt."""
        inc = self.incident(incident_id)
        d = ReviewDecision.model_validate(payload["decision"])
        role = Role(payload["role"]) if payload.get("role") else None
        actor = Actor(ActorKind.HUMAN, payload["actor_id"], role)
        self._review_open.discard(incident_id)
        if d.action == "bac_bo":
            self._walk(inc, [S.REJECTED], actor, d.reason)
        else:
            current = inc.triage.category if inc.triage else Priority.P2
            self._human_priority(inc, d.priority or current, d.reason, actor)
            self._walk(inc, [S.TRIAGED], actor, d.reason)
        self._emit(inc)

    def _human_priority(self, inc: Incident, new: Priority, reason: str, actor: Actor) -> None:
        """Nơi DUY NHẤT người đổi mức: luôn qua POL-001 ngay tại đây, kể cả khi bên gọi đã kiểm trước."""
        assert inc.triage is not None
        allowed = self._check_priority_change(inc, new, reason, actor)
        old = inc.triage.category
        rationale = f"{new.value} do {actor.actor_id} quyết: {reason}. (Hệ thống đề xuất {old.value}.) "
        inc.triage = inc.triage.model_copy(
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
                "policy": [v.rule_id for v in allowed.verdicts],  # luật đã cho phép, ví dụ POL-001
            },
            at=self.now(),
        )

    def set_priority(self, incident_id: str, priority: Priority, reason: str, actor: Actor) -> dict[str, Any]:
        with self.store.lock:
            inc = self.incident(incident_id)
            if inc.triage is None:
                raise ValueError("sự vụ chưa được xếp mức")
            # POL-001 trước: hạ P1 sai vai là lần chặn của lá chắn (một POLICY:CHAN), không phải lần từ chối vai.
            self._check_priority_change(inc, priority, reason, actor)
            self._require_role("incident.review", actor, incident_id, "đổi mức ưu tiên")
            self._human_priority(inc, priority, reason, actor)
            self._emit(inc)
            return incident_view(inc, detail=True)

    # ------------------------------------------------------------------ gọi lại & ghim vị trí
    def record_callback(
        self, incident_id: str, result: CallbackResult, note: str, actor: Actor
    ) -> dict[str, Any]:
        with self.store.lock:
            inc = self.incident(incident_id)
            self._require_role("incident.review", actor, incident_id, "ghi kết quả gọi lại")
            now = self.now()
            inc.evidence = [*inc.evidence, callback_evidence(result, actor.actor_id, note, now)]
            if result != CallbackResult.CHUA_LIEN_LAC_DUOC:
                self._citizen_callbacks.discard(incident_id)
            self.ledger.append(
                actor_kind=actor.kind,
                actor_id=actor.actor_id,
                action="CALLBACK",
                incident_id=incident_id,
                payload={"result": result.value, "note": note},
                at=now,
            )
            if result == CallbackResult.XAC_NHAN:
                inc.last_confirmed_at = now
                if inc.state == S.UNCONFIRMED:
                    self._walk(inc, [S.CONFIRMED], actor, "gọi lại xác nhận còn nguy hiểm")
                elif inc.state == S.STALE:
                    self._walk(inc, [S.TRIAGED], actor, "gọi lại xác nhận còn nguy hiểm")
            elif result == CallbackResult.DA_AN_TOAN:
                path = {
                    S.UNCONFIRMED: [S.TRIAGED, S.STALE, S.RESOLVED],
                    S.TRIAGED: [S.STALE, S.RESOLVED],
                    S.REVIEW: [S.TRIAGED, S.STALE, S.RESOLVED],
                    S.STALE: [S.RESOLVED],
                    S.ESCALATED: [S.RESOLVED],
                }.get(inc.state)
                if path:
                    self._review_open.discard(incident_id)
                    self._walk(inc, path, actor, "gọi lại: người dân đã an toàn")
            elif result == CallbackResult.SAI_THONG_TIN and inc.state == S.TRIAGED:
                self._walk(inc, [S.REVIEW], actor, "gọi lại: thông tin sai, cần duyệt")
            if inc.state == S.RESOLVED:
                inc.credibility, _ = credibility(inc)
                self._emit(inc)
            else:
                self._retriage(inc)
            return incident_view(inc, detail=True)

    def set_location(
        self, incident_id: str, lat: float, lon: float, actor: Actor, note: str = ""
    ) -> dict[str, Any]:
        with self.store.lock:
            inc = self.incident(incident_id)
            self._require_role("incident.review", actor, incident_id, "ghim vị trí")
            in_area = self.resolver.area.contains(lat, lon)
            if in_area is False:  # hợp đồng C2: không đưa sự vụ ngoài địa bàn vào hàng điều đội
                area = ", ".join(self.settings.operating_provinces)
                raise ValueError(
                    f"{OUT_OF_AREA_VI}: điểm ghim nằm ngoài địa bàn hoạt động ({area}). Kiểm tra lại vị"
                    " trí; sự vụ ở tỉnh khác cần chuyển cho địa phương đó."
                )
            old = inc.location
            inc.location = Location(
                raw_text=note or "ghim vị trí bởi người trực",
                lat=lat,
                lon=lon,
                plus_code=pluscode.encode(lat, lon),  # F08 mục 3: điểm thật, đội đọc được qua điện thoại
                commune_code=old.commune_code,
                commune_name=old.commune_name,
                province_name=old.province_name,
                old_admin_text=old.old_admin_text,
                resolution=LocationResolution.TOA_DO,
                confidence=0.95,
                uncertainty_m=PIN_UNCERTAINTY_M,
                in_area=in_area,
            )
            self.ledger.append(
                actor_kind=actor.kind,
                actor_id=actor.actor_id,
                action="SET_LOCATION",
                incident_id=incident_id,
                # AC-F02-10: không tọa độ thô trong nhật ký (không xóa được); tọa độ đầy đủ chỉ ở kho sự vụ.
                payload={
                    "from": old.resolution.value,
                    "to": inc.location.resolution.value,
                    "commune_code": inc.location.commune_code,
                    "loc_hash": self.vault.location_hash(lat, lon),
                },
                at=self.now(),
            )
            if inc.state == S.NEED_INFO:
                self._walk(inc, [S.NORMALISED, S.CLUSTERED, S.UNCONFIRMED], actor, "người trực ghim vị trí")
            self._retriage(inc)
            return incident_view(inc, detail=True)

    # ------------------------------------------------------------------ điều động
    def propose_dispatch(self, requested_by: Actor | None = None) -> dict[str, Any]:
        """Chạy solver và để kế hoạch ở DE_XUAT, hoặc KHONG_CO_LENH khi không giao được lệnh nào (C7).

        ``requested_by`` được ghi vào nhật ký (ai bấm đề xuất) và phải là cán bộ trực hoặc người chỉ huy (F26);
        ``None`` là hệ thống tự chạy bộ giải, như trước."""
        with self.store.lock:
            if requested_by is not None:
                self._require_role("plan.propose", requested_by)
            thread = f"dispatch:{secrets.token_hex(5)}"
            self._propose_requester[thread] = requested_by
            try:
                out = self.dispatch_graph.invoke({"thread": thread}, {"configurable": {"thread_id": thread}})
            finally:
                self._propose_requester.pop(thread, None)
            return plan_view(self.store.plans[out["plan_id"]])

    def step_propose(self, thread: str) -> str:
        now = self.now()
        # ESCALATED vẫn được xét: đang chờ cấp trên mà đội xã rảnh thì người chỉ huy được đề xuất ngay.
        ready = [i for i in self.store.incidents.values() if i.state in {S.TRIAGED, S.ESCALATED}]
        # P1 đang chờ người xem lại vẫn được xếp trước mọi P2 (A3): solver xét nó như mọi P1, đội nó nhận được giữ.
        held = {
            i.incident_id
            for i in self.store.incidents.values()
            if i.state == S.REVIEW and i.triage is not None and i.triage.category == Priority.P1
        }
        teams = list(self.store.teams.values())
        reserved: dict[str, str] = {}
        # P1 chờ duyệt mà solver không tìm được đội: vào danh sách chưa có đội, kèm lý do của lần giải thứ nhất
        waiting: dict[str, UnassignedReason] = {}
        max_km = self.settings.dispatch_max_km  # F14 T010: ngưỡng tầm với từ cấu hình
        if held:
            first = plan_dispatch(
                ready + [self.incident(iid) for iid in sorted(held)], teams, now, max_km=max_km
            )
            reserved = {a.incident_id: a.team_id for a in first.assignments if a.incident_id in held}
            waiting = {iid: first.unassigned_reasons[iid] for iid in first.unassigned if iid in held}
        # Đội đang giữ cho P1 chờ duyệt không nhận thêm điểm nào. Giải lại phần còn lại trên các đội khác, để không
        # sự vụ nào từng đi chung tuyến với đội đó bị rơi khỏi phương án: nó nhận đội khác hoặc vào danh sách chưa
        # có đội (P1 thì có cảnh báo).
        # Đội đang giữ được tính là bận (không phải bị gạt khỏi danh sách), để sự vụ chỉ có đội đó trong tầm với mang lý
        # do "thiếu đội", không phải "ngoài tầm với".
        taken = set(reserved.values())
        busy = {"status": TeamStatus.DANG_LAM_NHIEM_VU}
        plan = plan_dispatch(
            ready, [t.model_copy(update=busy) if t.team_id in taken else t for t in teams], now, max_km=max_km
        )
        plan = plan.model_copy(
            update={
                "unassigned": plan.unassigned + list(waiting),
                "unassigned_reasons": {**plan.unassigned_reasons, **waiting},
                "held_for_review": list(reserved),
                # C7: không có lệnh nào thì không có gì để duyệt: kết thúc ngay, không đăng ký chờ quyết định.
                "status": "DE_XUAT" if plan.assignments else "KHONG_CO_LENH",
            }
        )
        for a in plan.assignments:
            self._walk(self.incident(a.incident_id), [S.PROPOSED], SYSTEM, f"solver đề xuất đội {a.team_id}")
        self.store.plans[plan.plan_id] = plan
        if plan.assignments:
            self._plan_threads[plan.plan_id] = thread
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
                "unassigned": plan.unassigned,
                "unassigned_reasons": {k: v.value for k, v in plan.unassigned_reasons.items()},  # F14 T013
                "held_for_review": reserved,
                "matrix": plan.closures_snapshot,
            },
            at=now,
        )
        self.store.emit("plan.proposed", now, plan_view(plan))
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
                "message_vi": P1_WAITING_REVIEW_VI.format(team=team_id),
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

    def decide_plan(self, plan_id: str, decision: PlanDecision, actor: Actor) -> dict[str, Any]:
        from langgraph.types import Command

        with self.store.lock:
            plan = self.store.plans.get(plan_id)
            if plan is None:
                raise NotFoundError(plan_id)
            if plan.status != "DE_XUAT" or plan_id not in self._plan_threads:
                raise ValueError("kế hoạch không còn chờ duyệt")
            # Kiểm quyền TRƯỚC khi tiếp tục đồ thị: sai quyền thì đồ thị vẫn đứng chờ ở interrupt().
            self.policy.enforce(
                ProposedAction(
                    action="GIAO_NHIEM_VU",
                    actor_kind=actor.kind,
                    actor_id=actor.actor_id,
                    actor_role=actor.role,
                    payload={"plan_status": "DA_DUYET", "approver_id": actor.actor_id},
                )
            )
            resume = {
                **decision.model_dump(),
                "actor_id": actor.actor_id,
                "role": actor.role.value if actor.role else None,
            }
            self.dispatch_graph.invoke(
                Command(resume=resume), {"configurable": {"thread_id": self._plan_threads.pop(plan_id)}}
            )
            return plan_view(self.store.plans[plan_id])

    def apply_plan_decision(self, plan_id: str, payload: dict[str, Any]) -> None:
        plan = self.store.plans[plan_id]
        role = Role(payload["role"]) if payload.get("role") else None
        actor = Actor(ActorKind.HUMAN, payload["actor_id"], role)
        d = PlanDecision(approve=payload.get("approve", []), note=payload.get("note", ""))
        approved: list[str] = []
        for a in plan.assignments:
            inc = self.incident(a.incident_id)
            if inc.state != S.PROPOSED:
                continue
            if a.incident_id in d.approve:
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
                            "team_id": a.team_id,
                        },
                    )
                )
                self._walk(inc, [S.ASSIGNED], actor, f"chỉ huy duyệt giao đội {a.team_id}")
                inc.assigned_team_id = a.team_id
                team = self.store.teams.get(a.team_id)
                if team is not None:
                    self.store.teams[a.team_id] = team.model_copy(
                        update={"status": TeamStatus.DANG_LAM_NHIEM_VU}
                    )
                approved.append(a.incident_id)
            else:  # không duyệt → quay lại hàng chờ, chờ phương án khác
                self._walk(
                    inc, [S.TRIAGED], actor, "chỉ huy không duyệt phương án: " + (d.note or "không ghi chú")
                )
            self._emit(inc)
        status = "DA_DUYET" if approved else "TU_CHOI"
        self.store.plans[plan_id] = plan.model_copy(update={"status": status, "approver_id": actor.actor_id})
        self.ledger.append(
            actor_kind=ActorKind.HUMAN,
            actor_id=actor.actor_id,
            action=f"PLAN:{status}",
            payload={"plan_id": plan_id, "approved": approved, "note": d.note},
            at=self.now(),
        )
        self.store.emit("plan.decided", self.now(), plan_view(self.store.plans[plan_id]))

    # ------------------------------------------------------------------ đội hiện trường
    def team_update(
        self,
        team_id: str,
        incident_id: str,
        status: Literal["nhan", "da_an_toan", "khong_tiep_can"],
        actor: Actor,
        note: str = "",
    ) -> dict[str, Any]:
        with self.store.lock:
            inc = self.incident(incident_id)
            # F26: sai vai ghi AUTH:TU_CHOI như bàn trực. GĐ0 chưa có danh sách thành viên đội nên chỉ kiểm vai; GĐ1
            # kiểm thêm người gọi thuộc đúng đội (phạm vi ``doi_minh``).
            self._require_role("team.update", actor, incident_id)
            if inc.assigned_team_id != team_id:
                raise ValueError("đội này không được giao sự vụ này")
            team = self.store.teams.get(team_id)
            if status == "nhan":
                self._walk(inc, [S.EN_ROUTE], actor, "đội bấm Nhận")
            elif status == "da_an_toan":
                self._walk(inc, [S.RESOLVED], actor, note or "đội báo đã đưa người tới nơi an toàn")
            else:
                self._walk(
                    inc, [S.BLOCKED, S.TRIAGED], actor, note or "đội không tiếp cận được: phân công lại"
                )
                inc.assigned_team_id = None
            if status != "nhan" and team is not None and not self._team_tasks(team_id):
                self.store.teams[team_id] = team.model_copy(update={"status": TeamStatus.SAN_SANG})
            self._emit(inc)
            return incident_view(inc, detail=True)

    def _team_tasks(self, team_id: str) -> list[str]:
        """Sự vụ đội còn phải làm. Solver giao mỗi đội tới 3 việc, nên xong một việc chưa chắc đã rảnh."""
        return [
            i.incident_id
            for i in self.store.incidents.values()
            if i.assigned_team_id == team_id and i.state in _TEAM_BUSY_STATES
        ]

    # ------------------------------------------------------------------ báo cáo gửi ra ngoài
    def export_cap(self, actor: Actor) -> str:
        """CAP 1.2 gửi cấp trên hoặc hệ thống khác (F17, hợp đồng C3).

        POL-006: chỉ người chỉ huy ký duyệt; người khác nhận ``PolicyViolationError`` (API trả 403) và nhật
        ký có dòng ``POLICY:HOI_NGUOI``. Bản được xuất ghi ``REPORT:XUAT_CAP``: ai xuất, những sự vụ nào và
        băm SHA-256 của đúng tệp đã phát hành.
        """
        with self.store.lock:
            now = self.now()
            identifier = f"cuunan-{now.strftime('%Y%m%dT%H%M%S')}"
            request = {"audience": "cap_tren", "format": "CAP-1.2", "identifier": identifier}
            allowed = self.policy.enforce(
                ProposedAction(
                    action="XUAT_BAO_CAO",
                    actor_kind=actor.kind,
                    actor_id=actor.actor_id,
                    actor_role=actor.role,
                    payload=request,
                )
            )
            incidents = list(self.store.incidents.values())
            xml = build_cap(
                incidents,
                sender=CAP_SENDER,
                identifier=identifier,
                now=now,
                area_name=", ".join(self.settings.operating_provinces),
                status=self.settings.cap_status,
            )
            self.ledger.append(
                actor_kind=actor.kind,
                actor_id=actor.actor_id,
                action="REPORT:XUAT_CAP",
                payload={
                    **request,
                    "status": self.settings.cap_status,
                    "role": actor.role.value if actor.role else None,
                    "policy": [v.rule_id for v in allowed.verdicts],
                    "incident_ids": [i.incident_id for i in cap_incidents(incidents)],
                    "sha256": hashlib.sha256(xml.encode()).hexdigest(),
                },
                at=now,
            )
            return xml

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
                    "policy": [v.rule_id for v in allowed.verdicts],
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
                    payload={"reason": "DEMO_RESET", "by": _actor_ref(actor), "boot_id": boot_id},
                    at=self._base_clock(),
                )
            except OSError as exc:
                log.warning("làm mới dữ liệu demo thất bại: không cất được nhật ký (%s)", type(exc).__name__)
                self.ledger.append(
                    actor_kind=actor.kind,
                    actor_id=actor.actor_id,
                    action="DEMO_RESET:THAT_BAI",
                    payload={"role": role, "boot_id": old_boot, "error": type(exc).__name__},
                    at=self.now(),
                )
                raise DemoResetFailedError(DEMO_RESET_FAILED_VI) from exc
            self._clock = self._base_clock
            self.store.reset(boot_id)
            self._start_session()
            self._intake_turn.notify_all()  # tin đang chờ lượt ghi thuộc thế hệ cũ: đánh thức để chúng bỏ đi
            return boot_id

    # ------------------------------------------------------------------ bất biến theo thời gian
    def tick(self) -> list[str]:
        """I4 (P1 quá hạn → cảnh báo lên trên) và I5 (báo hộ lâu không xác nhận → STALE).

        I5 chờ tới lượt sau khi còn tin đã nhận mà chưa ghi xong (đang trích xuất ngoài khóa): tin đó có thể là xác nhận
        mới của chính sự vụ, nên STALE và tin "còn nguy hiểm không" lúc này có thể sai. Hoãn I5 là hướng an toàn (sự vụ
        ở lại hàng chờ); I4 không hoãn.
        """
        alerts: list[str] = []
        with self.store.lock:
            now = self.now()
            intake_settled = not self._intake_pending
            for inc in list(self.store.incidents.values()):
                overdue = p1_overdue(inc, now, self.settings.p1_escalation_minutes)
                if overdue and inc.incident_id not in self.store.alerts_sent:
                    self.store.alerts_sent.add(inc.incident_id)
                    self.ledger.append(
                        actor_kind=ActorKind.SYSTEM,
                        actor_id="giam-sat-thoi-gian",
                        action="ALERT:P1_QUA_HAN",
                        incident_id=inc.incident_id,
                        payload={"minutes": self.settings.p1_escalation_minutes},
                        at=now,
                    )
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
                if intake_settled and should_go_stale(inc, now, self.settings.stale_after_hours):
                    self._walk(inc, [S.STALE], SYSTEM, "báo hộ quá lâu chưa có xác nhận mới (I5)")
                    self._emit(inc)
        return alerts

    # ------------------------------------------------------------------ truy vấn
    # Đọc kho luôn dưới khóa: luồng khác (phát lại, I4/I5, lệnh của người) đang thêm phần tử thì duyệt dict sẽ
    # ném RuntimeError (HTTP 500), hoặc trả về sự vụ đang sửa dở. Bên đọc nhận bản dựng xong, không giữ tham chiếu.
    def queue(self) -> list[dict[str, Any]]:
        with self.store.lock:
            return [incident_view(i) for i in sorted(self.store.incidents.values(), key=sort_key)]

    def _ticket_incident(self, code: str) -> tuple[str, Incident]:
        """Mã phiếu → sự vụ. Cắt khoảng trắng TRƯỚC khi viết hoa (AC-F16-07): mã dán từ tin nhắn hay dính dấu cách."""
        norm = code.strip().upper()
        iid = self.store.tickets.get(norm)
        if iid is None:
            raise NotFoundError(norm)
        return norm, self.incident(iid)

    def ticket_status(self, code: str) -> dict[str, Any]:
        with self.store.lock:
            norm = code.strip().upper()
            iid = self.store.tickets.get(norm)
            if iid is None:
                msg_id = self.intake_queue.codes.get(norm)
                if msg_id is None:
                    raise NotFoundError(norm)
                return {
                    "ticket_code": norm,
                    "status_vi": PUBLIC_STATUS_VI[S.RECEIVED],
                    "updated_at": self.intake_queue.receipts[msg_id].issued_at.isoformat(),
                }
            inc = self.incident(iid)
            return {
                "ticket_code": norm,
                "status_vi": PUBLIC_STATUS_VI[inc.state],
                "updated_at": inc.last_update_at.isoformat(),
            }

    def citizen_reply(self, code: str, kind: Literal["an_toan", "con_nguy_hiem"]) -> dict[str, Any]:
        """Người giữ mã phiếu trả lời "Tôi đã an toàn" / "Tôi vẫn còn nguy hiểm" (F16 GĐ0, contracts/ticket-http.md mục 2).

        Tác nhân là người, không có vai nội bộ (research.md R-03), nên không vượt được I1, I6 hay kiểm vai của F13.
        Chỉ sự vụ ``STALE`` mới đổi trạng thái: đóng nhầm một sự vụ đang xử lý là có thể bỏ sót người kẹt cùng nhà
        (spec mục Clarifications). Mọi câu trả lời đều vào nhật ký, kể cả khi không đổi gì.
        """
        with self.store.lock:
            norm, inc = self._ticket_incident(code)
            actor = Actor(ActorKind.HUMAN, f"dan:{norm}", role=None)
            now = self.now()
            before = inc.state
            if before == S.STALE and kind == "an_toan":
                self._review_open.discard(inc.incident_id)
                self._walk(inc, [S.RESOLVED], actor, "người dân báo an toàn")
                ack = "DA_GHI_AN_TOAN"
            elif before == S.STALE:
                # Người báo vừa xác nhận còn nguy hiểm: tính mốc xác nhận lại từ lúc này, để I5 không đưa sự vụ về
                # STALE ngay ở nhịp tick kế tiếp.
                inc.last_confirmed_at = now
                self._walk(inc, [S.TRIAGED], actor, "người dân báo vẫn còn nguy hiểm")
                ack = "DA_DUA_LAI_HANG_DOI"
            elif before == S.RESOLVED:
                ack = "DA_AN_TOAN_TRUOC" if kind == "an_toan" else "DANG_XU_LY"
            else:
                ack = "SE_GOI_LAI" if kind == "an_toan" else "DANG_XU_LY"
            self.ledger.append(
                actor_kind=actor.kind,
                actor_id=actor.actor_id,
                action="CITIZEN:REPLY",
                incident_id=inc.incident_id,
                payload={"kind": kind, "state": before.value, "ack": ack},
                at=now,
            )
            if before == S.STALE and kind == "con_nguy_hiem":
                self._retriage(inc)
            elif inc.state != before:
                self._emit(inc)
            return {
                "ticket_code": norm,
                "status_vi": PUBLIC_STATUS_VI[inc.state],
                "message_vi": REPLY_ACK[ack],
                "closed": inc.state == S.RESOLVED and before != S.RESOLVED,
            }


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
