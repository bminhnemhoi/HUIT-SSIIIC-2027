"""API cho bàn điều hành xã, cổng người dân và ứng dụng đội. Chạy: ``uv run cuunan-api``."""

from __future__ import annotations

import asyncio
import hashlib
import ipaddress
import json
import logging
from collections.abc import AsyncIterator, Iterator
from contextlib import asynccontextmanager, suppress
from typing import Annotated, Any, Literal

from fastapi import Depends, FastAPI, Header, HTTPException, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, PlainTextResponse, Response, StreamingResponse
from pydantic import BaseModel, Field, ValidationError
from sse_starlette.sse import EventSourceResponse
from starlette.types import ASGIApp

from cuunan import RULESET_VERSION, __version__
from cuunan.api.body_limit import BodyLimit
from cuunan.api.checkins import router as checkins_router
from cuunan.api.deps import (
    ActorDep,
    CenterDep,
    OptionalActorDep,
    RehearsalDep,
    RunnerDep,
    refuse_replay,
    require,
    session_ended,
)
from cuunan.api.ratelimit import LIMIT_MESSAGE_VI, SlidingWindowLimiter
from cuunan.api.routes_attachments import router as attachments_router
from cuunan.api.routes_attachments import staged_uploads
from cuunan.api.routes_auth import router as auth_router
from cuunan.api.routes_blind import router as blind_router
from cuunan.api.routes_cards import router as cards_router
from cuunan.api.routes_communes import router as communes_router
from cuunan.api.routes_data_requests import router as data_requests_router
from cuunan.api.routes_drill_report import router as drill_report_router
from cuunan.api.routes_fields import router as fields_router
from cuunan.api.routes_hazards import router as hazards_router
from cuunan.api.routes_households import router as households_router
from cuunan.api.routes_human_override import router as human_override_router
from cuunan.api.routes_interop import handoff_refused
from cuunan.api.routes_interop import router as interop_router
from cuunan.api.routes_needs_review import router as needs_review_router
from cuunan.api.routes_replay_catalog import router as replay_catalog_router
from cuunan.api.routes_retention import router as retention_router
from cuunan.api.routes_search_area import router as search_area_router
from cuunan.api.routes_voice import router as voice_router
from cuunan.api.sandbox import router as sandbox_router
from cuunan.api.sandbox import sandbox_unavailable
from cuunan.api.schemas import (
    CallbackIn,
    CallIn,
    CitizenReplyIn,
    CitizenReplyOut,
    FailedIntakeOut,
    FlagReviewIn,
    GeoCandidateOut,
    GeoStatusOut,
    GeoSuggestOut,
    LocationCandidatesOut,
    LocationIn,
    MergeIncidentsIn,
    MessageIn,
    MessageReceiptOut,
    OnSiteIn,
    PendingDecisionIn,
    PriorityIn,
    ReasonIn,
    ReplayIn,
    ReplaySeekIn,
    ReportApproveIn,
    SimulateOutageRequest,
    SplitIn,
    TeamUpdateIn,
    TicketReceiptOut,
)
from cuunan.auth import RoleDeniedError
from cuunan.auth.accounts import AccountBook
from cuunan.auth.permissions import is_allowed
from cuunan.auth.sessions import MSG_NEED_REAUTH, AuthService
from cuunan.cards.channel_adapter import build_team_bot
from cuunan.comms.data_requests import DataRequestReceipt
from cuunan.comms.outbound import OutboundStatus
from cuunan.comms.outbound import statuses as outbound_statuses
from cuunan.comms.replies import RouteResult
from cuunan.comms.templates import APPROVED_TEMPLATES, render
from cuunan.config import Settings, get_settings
from cuunan.domain import enums
from cuunan.domain.enums import LocationResolution
from cuunan.domain.models import PendingPolicyAction, ReportApproval, SitRep
from cuunan.domain.state_machine import Actor
from cuunan.extraction.image_models import FlagStatus, ImageFlagKind, WaterLevel
from cuunan.extraction.second_reader import second_reader
from cuunan.fusion.evidence import CREDIBILITY_WEIGHTS
from cuunan.fusion.image_checks import IMAGE_RULES
from cuunan.geo.closures import ClosureRejectedError
from cuunan.geo.online import GoongError
from cuunan.geo.service import OPERATOR_ONLY_VI, GeoUnavailableError
from cuunan.intake.channels.runtime import build_channels
from cuunan.intake.worker import IntakeWorker
from cuunan.interop.service import HandoffRefusedError
from cuunan.ledger import LedgerIntegrityError
from cuunan.modes import ModeChangeRequest, ModeConflictError
from cuunan.policy import POLICY_VERSION, PolicyViolationError
from cuunan.policy.rules import pol_013_mode_change
from cuunan.replay.frozen import is_held_out, playable_scenarios
from cuunan.replay.runner import ReplayConflictError, ReplayRunner
from cuunan.replay.scenario import list_scenarios, load_scenario, settings_at_startup
from cuunan.reports import Anchor, anchor_message_vi, check_anchor, ledger_anchor, sitrep_numbers, sitrep_text
from cuunan.sandbox.dataset import SandboxDataError
from cuunan.service.center import (
    CommandCenter,
    DemoResetFailedError,
    NotFoundError,
    PlanDecidedError,
    PlanDecision,
    ReviewDecision,
    SimulationRefusedError,
    TeamActionError,
    desk_only,
)
from cuunan.service.images import FlagClosedError, ImagesExpiredError, ImageUpload, flag_view
from cuunan.store.media import VN_TZ
from cuunan.triage import CRITERIA_VI, TRIAGE_MODEL_VERSION, WEIGHTS

log = logging.getLogger(__name__)


async def _tick_forever(center: CommandCenter, interval_s: float) -> None:
    """I4 (P1 quá hạn chưa có đội → cảnh báo) và I5 (báo hộ lâu → STALE) chạy định kỳ.

    ``tick()`` dùng đồng hồ của hệ thống (giờ kịch bản khi đang phát lại, giờ thật khi không) và gọi
    lại cùng thời điểm thì không sinh gì thêm, nên chạy song song với trình phát lại vẫn đúng. Chạy
    trong luồng riêng để khóa kho dữ liệu không chặn vòng lặp sự kiện (SSE).
    """
    while True:
        await asyncio.sleep(interval_s)
        try:
            await asyncio.to_thread(center.tick)
        except Exception:  # một lượt lỗi không được làm tắt việc giám sát thời gian
            log.exception("tác vụ định kỳ I4/I5 lỗi; thử lại ở lượt sau")


async def _probe_forever(center: CommandCenter, interval_s: float) -> None:
    """F19 US4: một nhịp dò kết nối mỗi ``interval_s`` giây, ở luồng riêng vì lời dò chờ mạng tới hết giờ."""
    while True:
        await asyncio.sleep(interval_s)
        center.images.staged.drop_expired()  # F05 T038: nhịp này luôn chạy, kể cả khi chưa có bộ dò kết nối
        monitor = center.monitor
        if monitor is None:
            continue
        try:
            await asyncio.to_thread(monitor.step)
        except Exception:
            log.exception("nhịp dò kết nối lỗi; thử lại ở nhịp sau")


def refuse_demo_identity_in_actual_operation(settings: Settings) -> None:
    """F26 T021 (AC-F26-19): vận hành với dữ liệu thật (CAP ``Actual``) thì không nhận danh tính tự khai của bản demo.

    Kiểm ở đây, lúc máy chủ khởi động, chứ không ở ``Settings``: công cụ khác (xuất CAP, phát lại) vẫn đọc được cấu hình
    ``Actual`` mà không cần phần đăng nhập của API."""
    if settings.cap_status == "Actual" and settings.auth_mode != "login":
        raise RuntimeError(
            "Không khởi động máy chủ: vận hành với dữ liệu thật (CUUNAN_CAP_STATUS=Actual) phải bật đăng nhập "
            "(CUUNAN_AUTH_MODE=login, kèm CUUNAN_SESSION_SECRET và tệp tài khoản)"
        )


def make_auth(settings: Settings, center: CommandCenter) -> AuthService | None:
    """Phần đăng nhập khi ``auth_mode`` là login; ``None`` ở demo (các điểm ``/api/auth/*`` khi đó trả 404)."""
    if settings.auth_mode != "login":
        return None
    path = settings.accounts_file()
    book = AccountBook.load(path)
    if not len(book):
        log.warning(
            "chế độ đăng nhập nhưng chưa có tài khoản nào ở %s; thêm bằng lệnh cuunan-account add", path
        )
    auth = AuthService(settings, book, center.ledger, ledger_clock=center.now)
    auth.record_account_changes()  # thay đổi tài khoản có hiệu lực từ lần khởi động này (F26 data-model mục 6)
    center.scope_of = auth.scope_of  # F26 T022, T010: phạm vi xã hoặc đội theo tài khoản
    return auth


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    settings = settings_at_startup(get_settings())
    refuse_demo_identity_in_actual_operation(settings)
    # F21: mô tả ảnh chạy ở luồng nền để mã phiếu trả về ngay, không chờ mô hình đọc ảnh
    center = CommandCenter(settings)
    center.set_image_mode("thread")
    app.state.center = center
    app.state.auth = make_auth(settings, center)
    app.state.ticket_limiter = SlidingWindowLimiter()
    app.state.runner = ReplayRunner(center)
    app.state.ticker = ticker = (
        asyncio.create_task(_tick_forever(center, settings.tick_interval_s), name="cuunan-tick")
        if settings.tick_interval_s > 0
        else None
    )
    # luôn chạy: công tắc diễn tập (F19 T022) có thể gắn bộ theo dõi sau khi khởi động; chưa có thì mỗi nhịp bỏ qua
    app.state.prober = prober = asyncio.create_task(
        _probe_forever(center, settings.mode_probe_interval_s), name="cuunan-mode-probe"
    )
    # F03 FR-009: tin mà lần chạy trước nhận rồi chưa kịp dựng sự vụ. Ở luồng riêng vì có thể phải gọi mô hình.
    resuming = asyncio.create_task(asyncio.to_thread(center.resume_interrupted), name="cuunan-resume")
    # F05 GĐ1: form người dân nhận biên nhận ngay; tiến trình này xử lý hàng chờ theo thứ tự nhận
    intake = IntakeWorker(center)
    intake_task = asyncio.create_task(intake.run(), name="cuunan-intake")
    channels = build_channels(center)  # F05 T030: bot Zalo, Telegram; None khi chưa đặt khóa bot nào
    team_bot = build_team_bot(center)  # F15 T025: gửi thẻ cho đội; None khi chưa bật kênh thật
    runtimes = [r for r in (channels, team_bot) if r is not None]
    for runtime in runtimes:
        runtime.start()
    try:
        yield
    finally:
        for task in (ticker, prober):
            if task is not None:
                task.cancel()
                with suppress(asyncio.CancelledError):
                    await task
        intake.stop()
        for runtime in runtimes:
            await asyncio.to_thread(runtime.stop)
        center.stop_background()
        try:
            await resuming
        except Exception:
            log.exception("chạy lại các tin dở dang lỗi")
        app.state.runner.stop()
        try:
            await (
                intake_task
            )  # xong tin đang xử lý dở; tin còn trong hàng chạy lại ở lần khởi động sau (kho bền)
        finally:
            await asyncio.to_thread(center.tracing.shutdown)
            center.close()


app = FastAPI(
    title="Kairos — API điều phối cứu nạn",
    version=__version__,
    description="AI đề xuất – con người quyết định – hệ thống chứng minh. Bản GĐ0 (demo, dữ liệu tổng hợp).",
    lifespan=lifespan,
)
# F26 T009 (data-model mục 1): điểm vào không cần danh tính. Mọi điểm khác gắn ``require(op)``; điểm đọc dùng
# ``read=True`` (chỉ kiểm khi CUUNAN_AUTH_MODE=login). ``tests/test_rbac_routes.py`` duyệt mọi điểm theo danh sách này.
PUBLIC_ROUTES: frozenset[tuple[str, str]] = frozenset(
    {
        ("GET", "/health"),
        ("GET", "/api/meta"),
        ("GET", "/api/reference/flood-zones"),
        ("POST", "/api/messages"),
        ("POST", "/api/messages/audio"),  # F20: tin thoại, như tin chữ
        ("POST", "/api/attachments"),  # F05 T038: ảnh của form người dân, tải lên trước khi gửi tin
        ("GET", "/api/tickets/{code}"),
        ("POST", "/api/auth/login"),
        ("GET", "/docs"),
        ("GET", "/openapi.json"),
    }
)
app.include_router(auth_router)  # F26 GĐ1: chỉ có tác dụng khi CUUNAN_AUTH_MODE=login
app.include_router(blind_router)
app.include_router(fields_router)
app.include_router(needs_review_router)


class _ConfiguredCORS(CORSMiddleware):
    """CORS theo ``CUUNAN_CORS_ORIGINS`` (mặc định chỉ web trên chính máy này), đọc khi ứng dụng dựng middleware.

    Ở chế độ đăng nhập, trình duyệt phải gửi cookie phiên sang API: bật ``allow_credentials`` (an toàn vì danh sách
    nguồn không bao giờ là ``*``, xem ``Settings._parse_origins``)."""

    def __init__(self, app: ASGIApp) -> None:
        settings = get_settings()
        super().__init__(
            app,
            allow_origins=settings.cors_origins,
            allow_methods=["*"],
            allow_headers=["*"],
            allow_credentials=settings.auth_mode == "login",
        )


app.add_middleware(BodyLimit)  # thêm trước CORS nên nằm trong: trả lời 413 vẫn có tiêu đề CORS cho form web
app.add_middleware(_ConfiguredCORS)
app.include_router(human_override_router)
app.include_router(cards_router)  # F15 T007, T018: thẻ của đội và số liên lạc
app.include_router(data_requests_router)  # F28 T073: hàng phản ánh về dữ liệu cá nhân
app.include_router(voice_router)  # F20: nghe lại và xóa tin thoại
app.include_router(attachments_router)  # F05 T038: ảnh tải lên trước khi gửi tin
app.include_router(retention_router)  # F28: xóa dữ liệu theo hạn lưu
app.include_router(communes_router)  # F12 T041
app.include_router(search_area_router)  # F08 US8: nên tìm ở đâu trước
app.include_router(households_router)  # F12 T047
app.include_router(sandbox_router)  # F40
app.add_exception_handler(SandboxDataError, sandbox_unavailable)
app.include_router(checkins_router)  # F32
app.include_router(interop_router)  # F36: bàn 113 mô phỏng
app.include_router(drill_report_router)  # F35: báo cáo sau diễn tập, chỉ đọc
app.include_router(hazards_router)  # lớp thiên tai của bản đồ, chỉ để xem
app.include_router(replay_catalog_router)  # F04 T049: vai trò tập và kênh gốc mô phỏng của từng kịch bản


@app.exception_handler(NotFoundError)
async def _not_found(_: Request, exc: NotFoundError) -> Response:
    return PlainTextResponse(f"không tìm thấy: {exc.args[0]}", status_code=404)


@app.exception_handler(PolicyViolationError)
async def _policy(_: Request, exc: PolicyViolationError) -> Response:
    body: dict[str, Any] = {
        "detail": str(exc),
        "verdict": exc.decision.verdict.value,
        "rules": exc.decision.reasons_vi,
        "reason_codes": exc.decision.reason_codes,  # F18 T060: cùng thứ tự với ``rules``
    }
    if exc.pending_action_id:  # F18 T044: hành động đã vào hàng "Chờ người có thẩm quyền"
        body["action_id"] = exc.pending_action_id
    return Response(json.dumps(body, ensure_ascii=False), status_code=403, media_type="application/json")


@app.exception_handler(RoleDeniedError)
async def _role_denied(_: Request, exc: RoleDeniedError) -> Response:
    """Sai vai theo ma trận quyền (F26 ``contracts/auth-api.md``): thông báo nêu vai cần có, kèm mã thao tác."""
    body = {"detail": str(exc), "op": exc.op}
    return Response(json.dumps(body, ensure_ascii=False), status_code=403, media_type="application/json")


@app.exception_handler(SimulationRefusedError)
async def _simulation_refused(_: Request, exc: SimulationRefusedError) -> Response:
    return JSONResponse({"detail": str(exc), "message_vi": str(exc)}, status_code=409)


@app.exception_handler(ModeConflictError)
async def _mode_conflict(_: Request, exc: ModeConflictError) -> Response:
    body = {"detail": str(exc), "mode": exc.current.value}
    return Response(json.dumps(body, ensure_ascii=False), status_code=409, media_type="application/json")


@app.exception_handler(GeoUnavailableError)
async def _geo_unavailable(_: Request, exc: GeoUnavailableError) -> Response:
    body = {"detail": str(exc), "code": "GEO_UNAVAILABLE"}
    return Response(json.dumps(body, ensure_ascii=False), status_code=503, media_type="application/json")


@app.exception_handler(GoongError)
async def _goong(_: Request, exc: GoongError) -> Response:
    # GoongError không chứa URL/khóa; vẫn chỉ trả mã + câu tiếng Việt
    body = {"detail": exc.message_vi, "code": exc.code}
    return Response(json.dumps(body, ensure_ascii=False), status_code=503, media_type="application/json")


app.add_exception_handler(HandoffRefusedError, handoff_refused)  # F36: việc không thuộc 113


@app.exception_handler(PermissionError)
async def _forbidden(_: Request, exc: PermissionError) -> Response:
    return Response(
        json.dumps({"detail": str(exc)}, ensure_ascii=False), status_code=403, media_type="application/json"
    )


@app.exception_handler(PlanDecidedError)
async def _plan_decided(_: Request, exc: PlanDecidedError) -> Response:
    """F03 AC-F03-11 (contracts/needs-review-api.md mục 3): người quyết sau biết phương án đã có quyết định lúc nào."""
    return JSONResponse({"code": exc.code, "message_vi": str(exc), "detail": str(exc)}, status_code=409)


@app.exception_handler(TeamActionError)
async def _team_action_error(_: Request, exc: TeamActionError) -> Response:
    return JSONResponse({"code": exc.code, "message_vi": str(exc)}, status_code=exc.status_code)


# Lỗi kiểm tra dữ liệu: nêu trường và lý do bằng tiếng Việt, KHÔNG lặp lại giá trị đã gửi (tin có thể chứa SĐT, địa chỉ).
_VI_ERRORS = {
    "missing": "thiếu trường bắt buộc",
    "string_type": "phải là chuỗi ký tự",
    "extra_forbidden": "không được gửi trường này",
    "enum": "giá trị không thuộc danh sách cho phép",
    "literal_error": "giá trị không thuộc danh sách cho phép",
    "datetime_parsing": "không đọc được thời điểm, dùng dạng 2025-11-19T21:00:00+07:00",
    "datetime_from_date_parsing": "không đọc được thời điểm, dùng dạng 2025-11-19T21:00:00+07:00",
    "datetime_type": "không đọc được thời điểm, dùng dạng 2025-11-19T21:00:00+07:00",
    "int_parsing": "phải là số nguyên",
    "float_parsing": "phải là số",
    "bool_parsing": "phải là true hoặc false",
    "json_invalid": "JSON không hợp lệ",
    "model_attributes_type": "phải là một đối tượng JSON",
    "dict_type": "phải là một đối tượng JSON",
    "list_type": "phải là một danh sách",
}


def _vi_error(err: Any) -> str:
    kind, ctx = err.get("type", ""), err.get("ctx") or {}
    if kind == "value_error":
        return str(err.get("msg", "")).removeprefix("Value error, ")
    if kind == "string_too_short":
        return f"quá ngắn, tối thiểu {ctx.get('min_length')} ký tự"
    if kind == "string_too_long":
        return f"quá dài, tối đa {ctx.get('max_length')} ký tự"
    if kind in ("greater_than", "greater_than_equal"):
        return f"phải {'>' if kind == 'greater_than' else '≥'} {ctx.get('gt', ctx.get('ge'))}"
    if kind in ("less_than", "less_than_equal"):
        return f"phải {'<' if kind == 'less_than' else '≤'} {ctx.get('lt', ctx.get('le'))}"
    return _VI_ERRORS.get(kind, "giá trị không hợp lệ")


@app.exception_handler(RequestValidationError)
async def _invalid_request(_: Request, exc: RequestValidationError) -> Response:
    """422 cùng dạng FastAPI (``detail`` là danh sách ``loc``/``msg``, web đọc dạng này), bỏ ``input``."""
    items = [
        {"loc": list(e.get("loc", ())), "msg": _vi_error(e), "type": e.get("type", "")} for e in exc.errors()
    ]
    return Response(
        json.dumps({"detail": items}, ensure_ascii=False), status_code=422, media_type="application/json"
    )


@app.exception_handler(ValidationError)
async def _invalid_data(_: Request, exc: ValidationError) -> Response:
    """Dữ liệu không qua được một model bên trong (trước đây rơi vào nhánh ValueError → 409, kèm giá trị gốc)."""
    parts = "; ".join(f"{'.'.join(str(p) for p in e['loc'])}: {_vi_error(e)}" for e in exc.errors())
    body = {"detail": f"dữ liệu không hợp lệ: {parts}"}
    return Response(json.dumps(body, ensure_ascii=False), status_code=422, media_type="application/json")


@app.exception_handler(ClosureRejectedError)
async def _closure_rejected(_: Request, exc: ClosureRejectedError) -> Response:
    """Vùng chặn hỏng hay ngoài địa bàn: 422 (contracts/routing-api.md mục 3), lớp giữ phiên bản cũ."""
    return Response(
        json.dumps({"detail": str(exc)}, ensure_ascii=False), status_code=422, media_type="application/json"
    )


@app.exception_handler(ValueError)
async def _bad(_: Request, exc: ValueError) -> Response:
    return Response(
        json.dumps({"detail": str(exc)}, ensure_ascii=False), status_code=409, media_type="application/json"
    )


# ------------------------------------------------------------------ hệ thống
@app.get("/health")
def health(center: CenterDep) -> dict[str, Any]:
    ledger_ok = center.ledger.check()[
        "valid"
    ]  # cùng phép kiểm với /api/ledger/verify: đọc lại kho lưu (F02 T015)
    geo = center.geo.status()
    mode = (
        center.mode_state.get()
    )  # một lần đọc cho cả ba trường: nhãn, ghi chú và giờ không lệch nhau khi chế độ vừa đổi
    return {
        "status": "ok",
        "version": __version__,
        "mode": mode.mode.value,  # chế độ lúc chạy (F19), không phải chỉ chế độ cấu hình
        "mode_note": center.mode_note(mode.mode),
        "mode_changed_at": mode.changed_at.isoformat(),
        "llm_provider": center.llm_provider,
        "llm_model": center.llm_model,  # F07 T009: mô hình đang ghim; None khi chỉ dùng quy tắc
        "second_reader": second_reader().version if center.settings.second_reader else None,  # F07 T053
        "llm_cache_entries": len(center.cache),
        "incidents": len(center.store.incidents),
        "messages": len(center.store.messages),  # mọi tin đã nhận từ đầu phiên, kể cả tin đã gộp (F12 T018)
        "teams": len(center.store.teams),
        "ledger_entries": len(center.ledger),
        "ledger_valid": ledger_ok,
        "store_durable": center.store.durable,  # F03 T017: dữ liệu còn sau khi tắt máy
        "store_write_ok": center.store.write_ok,  # False: đĩa không ghi được, dữ liệu mới chỉ còn trong bộ nhớ
        "boot_id": center.store.boot_id,  # thế hệ dữ liệu, như trong stream.hello (hợp đồng C1)
        "last_seq": center.store.last_seq,  # số thứ tự sự kiện cuối, như trong stream.hello
        "flood_layer": center.flood.version,
        "flood_layer_kind": center.flood.kind,  # F10 T031: quan_trac, minh_hoa hay khong_co
        "now": center.now().isoformat(),  # đồng hồ hệ thống (giờ kịch bản khi đang phát lại)
        "geo": {  # không bao giờ chứa khóa
            "provider": geo.provider,
            "active": geo.active,
            "reason": geo.reason_vi,
            "quota_remaining": geo.quota_remaining,
            "calls_today": geo.calls_today,
            "cache_entries": geo.cache_entries,
        },
        "routing": center.router_health(),  # F23: đang tránh vùng ngập bằng gì, và vì sao nếu chưa
        # F25 T022 (contracts/health-tracing.md): không có địa chỉ đích hay khóa của dịch vụ truy vết.
        "tracing": center.tracing.health(),
        "asr": center.asr.status(),  # F20: chưa bật thì có câu cho bàn trực; không có đường dẫn trên máy chủ
    }


def _mode_view(center: CommandCenter) -> dict[str, Any]:
    snap = center.mode_state.get()
    return {
        "mode": snap.mode.value,
        "mode_note": center.mode_note(snap.mode),
        "changed_at": snap.changed_at.isoformat(),
        "changed_by": snap.changed_by,
        "kind": snap.kind,
        "reason": snap.reason,
        "upgrade_suggested": snap.upgrade_suggested,
        "simulated_outage": center.simulated_outage,  # F19 T022: giao diện ghi "mô phỏng" khi True
        # Cho giao diện biết hiện công tắc với vai nào; quyền thật vẫn do POL-013 quyết ở POST.
        "allowed": {
            "ha": [r.value for r in enums.Role if r in pol_013_mode_change.LOWER_ROLES],
            "nang": [r.value for r in enums.Role if r in pol_013_mode_change.RAISE_ROLES],
        },
    }


@app.get("/api/mode", dependencies=[Depends(require("console.read", read=True))])
def get_mode(center: CenterDep) -> dict[str, Any]:
    """Chế độ vận hành hiện tại. Công khai: mọi màn hình đều hiện nhãn chế độ (F19, ``contracts/mode-api.md``)."""
    return _mode_view(center)


@app.post("/api/mode")
def change_mode(body: ModeChangeRequest, center: CenterDep, actor: ActorDep) -> dict[str, Any]:
    """Đổi chế độ theo kiểu so rồi đặt: POL-013 trước (403), lệch ``from_mode`` thì 409 và ghi ``MODE:XUNG_DOT``."""
    center.modes.change(body, actor)
    return _mode_view(center)


@app.post(
    "/api/mode/simulate-outage",
    dependencies=[Depends(require("mode.raise", action_vi="mô phỏng mất mạng"))],
)
def simulate_outage(body: SimulateOutageRequest, center: CenterDep, actor: ActorDep) -> dict[str, Any]:
    """Công tắc diễn tập mất mạng (F19 T022): chỉ với dữ liệu tổng hợp; hạ chế độ vẫn qua bộ theo dõi và POL-013."""
    center.set_simulated_outage(body.on, actor)
    return _mode_view(center)


@app.get("/api/meta")
def meta(center: CenterDep) -> dict[str, Any]:
    """Từ vựng cho giao diện: mã trạng thái, nhóm, trọng số công thức và ngưỡng xếp mức đang chạy (minh bạch)."""
    s = center.settings
    return {
        "ruleset_version": RULESET_VERSION,
        "policy_version": POLICY_VERSION,
        "states": [s.value for s in enums.IncidentState],
        "priorities": [p.value for p in enums.Priority],
        "hazards": [h.value for h in enums.Hazard],
        "vulnerable": [v.value for v in enums.Vulnerable],
        "roles": [r.value for r in enums.Role],
        "auth_mode": s.auth_mode,  # F26 T024: giao diện hỏi trước để biết có phải đăng nhập và gửi cookie phiên không
        "callback_results": [c.value for c in enums.CallbackResult],
        "urgency_weights": WEIGHTS,
        "credibility_weights": CREDIBILITY_WEIGHTS,  # F10 T048: công thức C công khai
        "burst_threshold": {  # F10 T048: ngưỡng "đồng loạt" công khai
            "min_numbers": s.credibility_burst_min_numbers,
            "window_minutes": s.credibility_burst_window_minutes,
        },
        "rain_threshold_mm": s.rain_threshold_mm,  # F10 AC-F10-15: ngưỡng mưa 6 giờ công khai [Mục tiêu]
        "criteria_vi": CRITERIA_VI,
        "triage_thresholds": {
            "theta1": s.triage_theta1,
            "theta2": s.triage_theta2,
            "abstain_below_extraction_confidence": s.abstain_below_extraction_confidence,
        },
        "triage_model_version": TRIAGE_MODEL_VERSION,
        "second_reader": second_reader().version if s.second_reader else None,
        "conformal_version": center.conformal_version,  # F11 T028; null khi chưa có tệp ngưỡng
        "templates": APPROVED_TEMPLATES,
        # F21: bảng luật đối chiếu ảnh công khai (research.md R-07), mức nước và loại cờ ảnh
        "image_rules": list(IMAGE_RULES),
        "water_levels": [w.value for w in WaterLevel],
        "image_flag_kinds": [k.value for k in ImageFlagKind],
    }


@app.get("/api/reference/flood-zones")
def flood_zones(center: CenterDep) -> Response:
    """Lớp vùng ngập đang dùng làm bằng chứng (GeoJSON), đúng tệp bộ điều phối đã nạp. Bản demo là dữ liệu TỔNG HỢP."""
    path = center.flood.path
    body = (
        path.read_text(encoding="utf-8")
        if path is not None and path.exists()
        else '{"type":"FeatureCollection","features":[]}'
    )
    return Response(body, media_type="application/geo+json")


@app.get("/api/reference/commune-risk", dependencies=[Depends(require("console.read", read=True))])
def commune_risk(center: CenterDep) -> Response:
    """Lớp nguy cơ theo xã (F22, contracts/commune-risk-api.md): tệp lưu sẵn qua bộ nạp có kiểm, luôn ``cached``.

    Lớp không dùng được vẫn trả 200 với ``layer.status`` (``tu_choi`` kèm lý do, hoặc ``khong_co``) để bàn trực chạy
    tiếp. Đọc không ghi nhật ký, không đổi sự vụ. GeoJSON thô nên không có trong OpenAPI (như vùng ngập).
    """
    return Response(
        json.dumps(center.risk_layer_view(), ensure_ascii=False), media_type="application/geo+json"
    )


# ------------------------------------------------------------------ tiếp nhận (người dân)
@app.post(
    "/api/messages", response_model=MessageReceiptOut, response_model_exclude_none=True, status_code=201
)
def post_message(
    body: MessageIn,
    center: CenterDep,
    idempotency_key: Annotated[
        str | None,
        Header(
            alias="Idempotency-Key",
            min_length=8,
            max_length=128,
            description="Tùy chọn (F05 T012): gửi lặp cùng khóa trả lại đúng kết quả của lần đầu, không tạo tin mới",
        ),
    ] = None,
) -> MessageReceiptOut:
    images = [ImageUpload(i.mime, i.data_b64) for i in body.images]
    image_ids = [hashlib.sha256(i.data_b64.encode()).hexdigest() for i in images]
    image_ids += dict.fromkeys(body.attachment_ids)
    images += staged_uploads(center.images.staged, body.attachment_ids)
    try:
        receipt = center.accept(
            body.text,
            enums.Channel.WEB,
            sender_kind=body.sender_kind,
            phone=body.phone,
            images=images,
            image_ids=image_ids,
            reported_location=body.location.to_reported()
            if body.location
            else None,  # nút "Gửi vị trí" (T037)
            # Vùng tên riêng: khóa người ngoài chọn không trùng được update_id mà bộ nối kênh đưa vào cổng.
            idempotency_key=f"http:{idempotency_key}" if idempotency_key else None,
            address=body.address,
        )
    except ImagesExpiredError as e:
        raise HTTPException(422, "Ảnh đã hết hạn giữ tạm. Hãy chọn lại ảnh hoặc nhắn vài chữ") from e
    if isinstance(receipt, RouteResult):
        raise RuntimeError("cổng web không định tuyến câu trả lời bot")
    if isinstance(receipt, DataRequestReceipt):  # F28 T073: tin phản ánh, câu xác nhận đã qua cổng POL-002
        return MessageReceiptOut(ticket_code=receipt.ticket_code, ack_vi=receipt.ack_vi or "")
    ack = render("TIEP_NHAN", ticket=receipt.ticket_code, channel=enums.Channel.WEB, contact_ref=None)
    # Đếm ở tin đã lưu, không ở lần gọi này: lần gửi lặp phải nói đúng số ảnh của lần đầu dù ảnh tạm đã hết hạn.
    msg = center.store.messages.get(receipt.msg_id)
    return MessageReceiptOut(
        ticket_code=receipt.ticket_code,
        ack_vi=ack.body_vi,
        images_received=(len(msg.attachments) if msg else len(images)) if image_ids else None,
    )


@app.post("/api/intake/calls", response_model=TicketReceiptOut, status_code=201)
def post_call(
    body: CallIn,
    center: CenterDep,
    # F26: điểm ghi có kiểm vai; ``accept_call`` tự gọi ``check_role`` nên lời gọi trong máy cũng không vượt được
    actor: Annotated[Actor, Depends(require("intake.call", enforce="service"))],
) -> TicketReceiptOut:
    """Cán bộ trực nhập tay một cuộc gọi vào cổng tiếp nhận (F05 T041); chỉ vai ``truc_xa``."""
    receipt = center.accept_call(body.text, body.phone, actor)
    ack = render("TIEP_NHAN", ticket=receipt.ticket_code, channel=enums.Channel.HOTLINE, contact_ref=None)
    return TicketReceiptOut(ticket_code=receipt.ticket_code, ack_vi=ack.body_vi)


TICKET_NOT_FOUND_VI = "Không tìm thấy mã này"


def _guard_ticket_probe(request: Request, code: str) -> str:
    """Chặn dò mã phiếu (AC-F16-24): tra và trả lời dùng chung một giới hạn theo địa chỉ người gọi."""
    host = request.client.host if request.client else "unknown"
    if not request.app.state.ticket_limiter.allow(host, code.strip().upper()):
        raise HTTPException(429, LIMIT_MESSAGE_VI)
    return host


def _forgive_ticket(request: Request, host: str, code: str) -> None:
    request.app.state.ticket_limiter.forgive(host, code.strip().upper())


@app.get("/api/tickets/{code}")
def ticket(code: str, request: Request, center: CenterDep) -> dict[str, Any]:
    """Tra cứu công khai theo mã phiếu: đúng ba trường (AC-F16-03); mã lạ trả câu tiếng Việt (AC-F16-07)."""
    host = _guard_ticket_probe(request, code)
    try:
        result = center.ticket_status(code)
        _forgive_ticket(request, host, code)  # mã thật không tính vào ngưỡng dò
        return result
    except NotFoundError:
        raise HTTPException(404, TICKET_NOT_FOUND_VI) from None


@app.post("/api/tickets/{code}/reply")
def ticket_reply(code: str, body: CitizenReplyIn, request: Request, center: CenterDep) -> CitizenReplyOut:
    """Người giữ mã phiếu báo "đã an toàn" hoặc "vẫn còn nguy hiểm" (F16, contracts/ticket-http.md mục 2).

    Công khai như điểm tra cứu, không cần header danh tính: tác nhân ghi vào nhật ký là ``dan:<mã phiếu>``.
    """
    host = _guard_ticket_probe(request, code)
    try:
        out = CitizenReplyOut(**center.citizen_reply(code, body.kind))
        _forgive_ticket(request, host, code)
        return out
    except NotFoundError:
        raise HTTPException(404, TICKET_NOT_FOUND_VI) from None


# ------------------------------------------------------------------ bàn trực xã
@app.get("/api/intake/failed", dependencies=[Depends(require("incident.review", read=True))])
def failed_intake(center: CenterDep, actor: ActorDep) -> list[FailedIntakeOut]:
    return [FailedIntakeOut.model_validate(row) for row in center.failed_intake(actor)]


@app.get("/api/incidents", dependencies=[Depends(require("incident.read", read=True))])
def incidents(
    center: CenterDep,
    viewer: OptionalActorDep,
    state: str | None = None,
    priority: str | None = None,
) -> list[dict[str, Any]]:
    rows = center.queue(viewer.actor_id)
    with center.store.lock:  # F26 T022, T010: chỉ sự vụ trong xã hoặc đội của người đăng nhập (demo: tất cả)
        rows = [r for r in rows if center.sees(viewer, r["incident_id"])]
    if state:
        rows = [r for r in rows if r["state"] == state]
    if priority:
        rows = [r for r in rows if r["priority"] == priority]
    return rows


@app.get("/api/incidents/{incident_id}", dependencies=[Depends(require("incident.read", read=True))])
def incident(incident_id: str, center: CenterDep, viewer: OptionalActorDep) -> dict[str, Any]:
    # Nguyên văn tin (đã che số) chỉ cho bàn trực; vai đội hay quản trị không thấy địa chỉ thô (F15 FR-006, AC-F15-03).
    return center.incident_detail(incident_id, viewer.actor_id, show_text=_is_desk(viewer))


def _is_desk(viewer: Actor) -> bool:
    """Bàn trực và chỉ huy. Thiếu header danh tính là bàn trực GĐ0 trên web (chưa đăng nhập tới F26), giữ như cũ."""
    return viewer.role is None or viewer.role in (enums.Role.TRUC_XA, enums.Role.CHI_HUY)


# ------------------------------------------------------------------ F21: ảnh kèm tin (contracts/image-api.md)
_MEDIA_TYPES = {"image/jpeg", "image/png", "image/webp"}


@app.get("/api/media/{image_id}", dependencies=[Depends(require("incident.read", read=True))])
def media(image_id: str, center: CenterDep, actor: ActorDep) -> Response:
    """Byte ảnh ĐÃ xóa EXIF. Bản gốc không được lưu, nên không có điểm cuối nào trả ảnh gốc."""
    center.require_image_role(actor)
    att = center.images.attachments.get(image_id)
    if att is None:
        raise HTTPException(404, "không có ảnh này")
    with center.store.lock:  # F26 T022, T010: ảnh của sự vụ ngoài phạm vi thì từ chối như mở chính sự vụ đó
        center.check_scope("incident.read", actor, center.store.msg_to_incident.get(att.msg_id))
    if att.mime not in _MEDIA_TYPES:
        body = {
            "detail": "ảnh có định dạng chưa đọc được",
            "reason_vi": "Định dạng ảnh chưa đọc được, cần người xem",
        }
        return Response(json.dumps(body, ensure_ascii=False), status_code=415, media_type="application/json")
    try:
        data = center.images.media.path_of(att.stored_ref).read_bytes()
    except OSError:
        raise HTTPException(404, "tệp ảnh không còn trong kho") from None
    return Response(data, media_type=att.mime, headers={"Cache-Control": "no-store"})


@app.get("/api/image-flags", dependencies=[Depends(require("incident.read", read=True))])
def image_flags(
    center: CenterDep,
    actor: ActorDep,
    status: FlagStatus = FlagStatus.MO,
    incident_id: str | None = None,
) -> list[dict[str, Any]]:
    """Hàng "Cần người xem" tạm cho ảnh: cờ dấu hiệu tính mạng đứng đầu, cùng loại thì cờ cũ trước."""
    center.require_image_role(actor)
    with center.store.lock:
        flags = center.images.flags(status=status, incident_id=incident_id)
        return [flag_view(f) for f in flags if center.sees(actor, f.incident_id)]  # F26 T022, T010


@app.post("/api/image-flags/{flag_id}/review")
def review_image_flag(flag_id: str, body: FlagReviewIn, center: CenterDep, actor: ActorDep) -> dict[str, Any]:
    try:
        return center.review_image_flag(flag_id, body.conclusion, body.note, actor)
    except FlagClosedError as exc:
        raise HTTPException(409, str(exc)) from None


@app.post("/api/incidents/{incident_id}/review")
def review(
    incident_id: str,
    body: ReviewDecision,
    center: CenterDep,
    actor: Annotated[Actor, Depends(require("incident.review", enforce="service"))],
) -> dict[str, Any]:
    return center.review(incident_id, body, actor)


@app.post("/api/incidents/{incident_id}/priority")
def set_priority(
    incident_id: str,
    body: PriorityIn,
    center: CenterDep,
    actor: Annotated[Actor, Depends(require("incident.review", enforce="service"))],
) -> dict[str, Any]:
    return center.set_priority(incident_id, body.priority, body.reason, actor)


@app.post("/api/incidents/{incident_id}/split")
def split(
    incident_id: str,
    body: SplitIn,
    center: CenterDep,
    actor: Annotated[Actor, Depends(require("incident.split", enforce="service"))],
) -> dict[str, Any]:
    """Tách một tin khỏi sự vụ sang sự vụ mới có mã phiếu riêng (F09 GĐ0); chỉ truc_xa và chi_huy."""
    return center.split_report(incident_id, body.report_id, body.reason, actor)


@app.post("/api/incidents/{incident_id}/merge")
def merge(
    incident_id: str,
    body: MergeIncidentsIn,
    center: CenterDep,
    actor: Annotated[Actor, Depends(require("incident.merge", enforce="service"))],
) -> dict[str, Any]:
    """Gộp tay một sự vụ vào sự vụ này (F09 GĐ1); chỉ truc_xa và chi_huy; đảo ngược bằng lệnh tách."""
    return center.merge_incidents(incident_id, body.absorb_incident_id, body.reason, actor)


@app.post("/api/incidents/{incident_id}/callback")
def callback(
    incident_id: str,
    body: CallbackIn,
    center: CenterDep,
    actor: Annotated[Actor, Depends(require("incident.review", enforce="service"))],
) -> dict[str, Any]:
    needs_answers = body.result in (enums.CallbackResult.XAC_NHAN, enums.CallbackResult.SAI_THONG_TIN)
    if needs_answers and body.answers is None and center.settings.callback_answers_required:
        raise HTTPException(
            422,
            [
                {
                    "loc": ["body", "answers"],
                    "msg": "cần đủ bốn câu trả lời (ai, ở đâu, bao nhiêu người, nguy hiểm gì) khi xác nhận hoặc "
                    "báo sai thông tin",
                    "type": "missing",
                }
            ],
        )
    answers = body.answers.model_dump() if body.answers else None
    return center.record_callback(incident_id, body.result, body.note, actor, answers)


@app.post("/api/incidents/{incident_id}/on-site")
def on_site(
    incident_id: str,
    body: OnSiteIn,
    center: CenterDep,
    actor: Annotated[Actor, Depends(require("incident.review", enforce="service"))],
) -> dict[str, Any]:
    """Xác nhận của người tại chỗ (F10 GĐ1): một nguồn trực tiếp; không đổi nhãn xác minh, không chuyển trạng thái."""
    return center.record_on_site(incident_id, body.who_role, body.note, actor)


@app.get("/api/callback-queue", dependencies=[Depends(require("callback_queue.view", read=True))])
def callback_queue(center: CenterDep, actor: ActorDep) -> list[dict[str, Any]]:
    """Danh sách cần gọi lại (F10 GĐ1) cho bàn trực và chỉ huy; không đổi ``/api/incidents``."""
    return center.callback_queue(actor)


@app.post("/api/incidents/{incident_id}/location")
def set_location(
    incident_id: str,
    body: LocationIn,
    center: CenterDep,
    actor: Annotated[Actor, Depends(require("incident.review", enforce="service"))],
) -> dict[str, Any]:
    return center.set_location(
        incident_id,
        body.lat,
        body.lon,
        actor,
        body.note,
        source=body.source,
        provider=body.provider,
        label=body.label,
        place_ref=body.place_ref,
        resolution=LocationResolution(body.resolution) if body.resolution else None,
    )


@app.post("/api/incidents/{incident_id}/location-candidates", response_model=LocationCandidatesOut)
def location_candidates(
    incident_id: str,
    center: CenterDep,
    actor: Annotated[Actor, Depends(require("incident.review", enforce="service"))],
) -> dict[str, Any]:
    """Ứng viên vị trí: tâm xã (danh bạ cục bộ) + thôn/xóm từ Goong hoặc bộ đệm khi được phép.

    POST vì có tác dụng phụ: có thể tốn lượt Goong và luôn ghi một dòng ``GEO:CANDIDATES`` vào nhật ký
    (người yêu cầu, băm truy vấn, nguồn, số kết quả). Chỉ gửi thẻ địa danh (tên thôn, xã, tỉnh) ra
    ngoài, không gửi nguyên văn tin. Cùng vai với ghim vị trí (``incident.review``); dịch vụ kiểm vai.
    """
    return center.location_candidates(incident_id, actor)


# Hàng "Chờ người có thẩm quyền" (F18 T043, contracts/policy-api.md mục 3).
def _pending_view(p: PendingPolicyAction, center: CommandCenter, viewer: Actor) -> dict[str, Any]:
    payload = p.action.payload
    # Người chỉ huy phải đọc đúng thứ sẽ gửi trước khi duyệt (F18 T045): nguyên văn tin gửi người dân, từng dòng của thẻ 113
    # (thẻ nằm ở ``interop``, không chép vào hành động)
    body = payload.get("body_vi")
    if p.action.action == "GUI_DOI_TAC":
        body = center.interop.text_of(str(payload.get("handoff_id")), viewer)
    return {
        "action_id": p.action_id,
        "action": p.action.action,
        "incident_id": p.action.incident_id,
        "requested_by": p.requested_by,
        "requested_at": p.requested_at.isoformat(),
        "expires_at": p.expires_at.isoformat() if p.expires_at else None,  # F18 T056
        "rules": [r.model_dump(mode="json") for r in p.rules],
        "body_vi": body,
        "status": p.status,
        "decided_by": p.decided_by,
        "decided_at": p.decided_at.isoformat() if p.decided_at else None,
        "note": p.note,
        "result": p.result,
    }


@app.get("/api/policy/pending", dependencies=[Depends(require("review.read", read=True))])
def policy_pending(center: CenterDep, actor: ActorDep) -> list[dict[str, Any]]:
    """Hành động cổng trả HOI_NGUOI, cũ trước mới sau. Mọi vai có danh tính xem được; chỉ người chỉ huy quyết."""
    with center.store.lock:  # F26 T022, T010: hành động gắn sự vụ ngoài phạm vi thì không hiện
        return [
            _pending_view(p, center, actor)
            for p in center.pending_actions()
            if center.sees(actor, p.action.incident_id)
        ]


@app.post("/api/policy/pending/{action_id}/decision")
def policy_decide(
    action_id: str,
    body: PendingDecisionIn,
    center: CenterDep,
    actor: Annotated[Actor, Depends(require("policy.decide", enforce="service"))],
) -> dict[str, Any]:
    """Duyệt (hành động chạy đúng một lần) hoặc từ chối (hủy). Vai khác: 403; mục đã quyết: 409; mã lạ: 404."""
    item = center.decide_pending(action_id, body.approve, body.note, actor)
    center.interop.pump()  # F36: thẻ vừa duyệt đi ngay, không đợi tick (30 giây)
    return _pending_view(item, center, actor)


@app.get("/api/policy/pending/{action_id}/result", dependencies=[Depends(require("report.view", read=True))])
def policy_pending_result(action_id: str, center: CenterDep, actor: ActorDep) -> Response:
    """Tài liệu do một mục đã duyệt phát hành (ví dụ bản tin CAP), để người yêu cầu tải đúng bản người chỉ huy đã duyệt."""
    media_type, content = center.pending_result(action_id, actor)
    return Response(content, media_type=media_type)


# Leo thang (F01 T038, contracts/http-state-surface.md mục 3): endpoint chỉ gọi bộ điều phối, không tự đổi trạng thái.
@app.post("/api/incidents/{incident_id}/escalate")
def escalate(
    incident_id: str,
    body: ReasonIn,
    center: CenterDep,
    actor: Annotated[Actor, Depends(require("incident.escalate", enforce="service"))],
) -> dict[str, Any]:
    """Người chỉ huy đề nghị cấp trên hỗ trợ (TRIAGED → ESCALATED). Vai khác: 403; sai trạng thái: 409."""
    return center.escalate(incident_id, body.reason, actor)


@app.post("/api/incidents/{incident_id}/return-to-queue")
def return_to_queue(
    incident_id: str,
    body: ReasonIn,
    center: CenterDep,
    actor: Annotated[Actor, Depends(require("incident.return_to_queue", enforce="service"))],
) -> dict[str, Any]:
    """Người chỉ huy trả sự vụ đã leo thang về hàng chờ xã (ESCALATED → TRIAGED)."""
    return center.return_to_queue(incident_id, body.reason, actor)


class ClosureIn(BaseModel):
    polygon: list[list[float]] = Field(min_length=4, max_length=500)  # [[kinh độ, vĩ độ], ...], khép kín
    reason: str = Field(min_length=1, max_length=500)


class ClosureRemoveIn(BaseModel):
    reason: str = Field(min_length=1, max_length=500)


# Vùng chặn đường (F23 US4, contracts/routing-api.md mục 2–4). Đọc lớp không cần danh tính; vẽ, gỡ: truc_xa, chi_huy.
@app.get("/api/reference/closures", dependencies=[Depends(require("console.read", read=True))])
def closures(center: CenterDep) -> dict[str, Any]:
    return center.closures_view()


@app.post("/api/closures")
def add_closure(
    body: ClosureIn,
    center: CenterDep,
    actor: Annotated[Actor, Depends(require("closure.edit", enforce="service"))],
) -> Response:
    """201 khi thêm vùng mới; 200 khi đúng đa giác đó đã có (không sinh phiên bản mới)."""
    out = center.add_closure(body.polygon, body.reason, actor)
    created = out.pop("created")
    return Response(
        json.dumps(out, ensure_ascii=False),
        status_code=201 if created else 200,
        media_type="application/json",
    )


@app.delete("/api/closures/{closure_id}")
def remove_closure(
    closure_id: str,
    body: ClosureRemoveIn,
    center: CenterDep,
    actor: Annotated[Actor, Depends(require("closure.edit", enforce="service"))],
) -> dict[str, Any]:
    return center.remove_closure(closure_id, body.reason, actor)


# Tuyến tránh ngập (F23 T025, contracts/routing-api.md mục 1 và 5)
@app.get("/api/routing/status", dependencies=[Depends(require("console.read", read=True))])
def routing_status(center: CenterDep) -> dict[str, Any]:
    """Bộ định tuyến và lớp chặn đang dùng; không cần danh tính (không có dữ liệu cá nhân)."""
    return center.routing_status()


@app.get("/api/dispatch/{plan_id}/routes", dependencies=[Depends(require("routes.view", read=True))])
def plan_routes(plan_id: str, center: CenterDep, actor: ActorDep) -> dict[str, Any]:
    """Hình học tuyến của phương án cho bản đồ màn điều động: chỉ ``truc_xa`` và ``chi_huy``; không có phương án: 404."""
    try:
        return center.plan_routes(plan_id, actor)
    except KeyError:
        raise HTTPException(404, f"không có phương án {plan_id}") from None


class HandoverIn(BaseModel):
    target: str = Field(min_length=1, max_length=16)
    note: str = Field(default="", max_length=500)


# Chuyển giao (F14 FR-018, contracts/dispatch-api.md mục GĐ1): gợi ý và ghi lần người bấm "Đã chuyển"; không gọi ra ngoài.
@app.get(
    "/api/incidents/{incident_id}/handover", dependencies=[Depends(require("incident.handover", read=True))]
)
def handover_card(incident_id: str, center: CenterDep, actor: ActorDep) -> dict[str, Any]:
    """Thẻ chuyển giao gợi ý cho bàn trực. Vai khác: 403; bảng chưa có hoặc chưa duyệt: 409."""
    return center.handover_card(incident_id, actor)


@app.post("/api/incidents/{incident_id}/handover")
def record_handover(
    incident_id: str,
    body: HandoverIn,
    center: CenterDep,
    actor: Annotated[Actor, Depends(require("incident.handover", enforce="service"))],
) -> dict[str, Any]:
    """Ghi ``HANDOVER`` khi cán bộ đã gọi nơi nhận. Nơi nhận ngoài bảng đã duyệt: 409."""
    return center.record_handover(incident_id, body.target, actor, body.note)


@app.post("/api/incidents/{incident_id}/resolve")
def resolve_escalated(
    incident_id: str,
    body: ReasonIn,
    center: CenterDep,
    actor: Annotated[Actor, Depends(require("incident.resolve", enforce="service"))],
) -> dict[str, Any]:
    """Người xác nhận người dân đã an toàn, đóng sự vụ đã leo thang (ESCALATED → RESOLVED)."""
    return center.resolve_escalated(incident_id, body.reason, actor)


@app.get("/api/reviews", dependencies=[Depends(require("review.read", read=True))])
def reviews(center: CenterDep, viewer: OptionalActorDep) -> list[str]:
    with center.store.lock:  # F26 T022, T010
        return [iid for iid in center.pending_reviews() if center.sees(viewer, iid)]


# ------------------------------------------------------------------ vị trí trực tuyến (Goong)
@app.get(
    "/api/geo/status", dependencies=[Depends(require("console.read", read=True))], response_model=GeoStatusOut
)
def geo_status(center: CenterDep) -> dict[str, Any]:
    """Nhà cung cấp, có đang gọi trực tiếp được không (và vì sao), hạn mức, bộ đệm. Không chứa khóa."""
    return center.geo.status().to_dict()


@app.get(
    "/api/geo/suggest",
    dependencies=[Depends(require("console.read", read=True))],
    response_model=GeoSuggestOut,
)
def geo_suggest(
    center: CenterDep,
    actor: OptionalActorDep,
    q: str = Query(min_length=2, max_length=120),
    limit: int = Query(8, ge=1, le=15),
    live: bool = Query(
        False,
        description="true = thêm gợi ý Goong (khi được phép); cần X-Actor-Id / X-Actor-Role của cán bộ trực xã "
        "hoặc người chỉ huy (thao tác geo.live)",
    ),
) -> dict[str, Any]:
    """Gợi ý địa danh: xã/phường cũ và mới (cục bộ, nhận chữ không dấu) + thôn/xóm từ Goong khi được phép.

    Mặc định chỉ danh bạ cục bộ. Gợi ý Goong chỉ dành cho bàn trực (vai trong dòng ``geo.live`` của ma trận quyền):
    thiếu danh tính hay sai vai thì trả gợi ý cục bộ kèm ``note_vi`` giải thích, không báo lỗi (ô địa chỉ không bao giờ
    bị chặn). Cổng người dân luôn gọi ``live=false``.
    """
    operator_only = live and not is_allowed("geo.live", actor)
    r = center.geo.suggest(q, limit, live=live and not operator_only)
    note = f"{OPERATOR_ONLY_VI}: chỉ gợi ý từ danh bạ cục bộ" if operator_only else r.note_vi
    return {"q": q, "items": [s.to_dict() for s in r.items], "live_used": r.live_used, "note_vi": note}


@app.get(
    "/api/geo/place",
    dependencies=[Depends(require("console.read", read=True))],
    response_model=GeoCandidateOut,
)
def geo_place(
    center: CenterDep, actor: OptionalActorDep, ref: str = Query(min_length=7, max_length=600)
) -> dict[str, Any]:
    """Tọa độ của một gợi ý: ``local:<mã xã>[:<tên-xã-cũ>]`` hoặc ``goong:<place_id>``.

    404 nếu không thấy, mã sai dạng hoặc ngoài địa bàn; 503 nếu cần gọi Goong mà đang không được phép,
    không gọi được, hoặc người gọi không có vai trong dòng ``geo.live`` (khi đó chỉ trả được từ bộ đệm).
    """
    cand = center.geo.place(ref, live=is_allowed("geo.live", actor))
    if cand is None:
        raise NotFoundError(ref[:80])
    return cand.to_dict()


# ------------------------------------------------------------------ điều động
@app.get("/api/teams", dependencies=[Depends(require("team.read", read=True))])
def teams(center: CenterDep) -> list[dict[str, Any]]:
    with center.store.lock:
        return [t.model_dump(mode="json") for t in center.store.teams.values()]


@app.post("/api/dispatch/propose")
def propose(center: CenterDep, actor: Annotated[Actor, Depends(require("plan.propose"))]) -> dict[str, Any]:
    return center.propose_dispatch(actor)


@app.get("/api/dispatch/plans", dependencies=[Depends(require("plan.read", read=True))])
def plans(center: CenterDep, viewer: OptionalActorDep) -> list[dict[str, Any]]:
    with center.store.lock:  # đề xuất mới thêm vào dict giữa lúc duyệt → RuntimeError (500)
        # F26 T022, T010: chỉ phương án mà mọi sự vụ thuộc phạm vi người xem
        return [center.plan_view(p) for p in center.store.plans.values() if center.sees_plan(viewer, p)]


@app.post("/api/dispatch/{plan_id}/decision")
def decide(
    plan_id: str,
    body: PlanDecision,
    request: Request,
    center: CenterDep,
    actor: Annotated[Actor, Depends(require("plan.decide", enforce="service"))],
    x_reauth_token: Annotated[str | None, Header()] = None,
) -> dict[str, Any]:
    # F26 T023 (FR-013): ở chế độ đăng nhập, người có quyền duyệt phải xác thực lại cho đúng phương án này. Người không
    # có quyền vẫn đi tiếp để bộ điều phối từ chối và ghi AUTH:TU_CHOI như mọi lần sai vai.
    auth: AuthService | None = getattr(request.app.state, "auth", None)
    if (
        auth is not None
        and is_allowed("plan.decide", actor)
        and not auth.consume_reauth(actor, plan_id, x_reauth_token)
    ):
        raise HTTPException(403, MSG_NEED_REAUTH)
    return center.decide_plan(plan_id, body, actor)


@app.post("/api/teams/{team_id}/status")
def team_status(
    team_id: str,
    body: TeamUpdateIn,
    center: CenterDep,
    actor: Annotated[Actor, Depends(require("team.update", enforce="service"))],
) -> dict[str, Any]:
    return center.team_update(
        team_id, body.incident_id, body.status, actor, body.note, client_action_id=body.client_action_id
    )


# ------------------------------------------------------------------ nhật ký, báo cáo, hộp thư đi
@app.get("/api/ledger", dependencies=[Depends(require("ledger.read", read=True))])
def ledger(
    center: CenterDep,
    viewer: OptionalActorDep,
    incident_id: str | None = None,
    limit: int = Query(200, ge=1, le=5000),
) -> list[dict[str, Any]]:
    entries = center.ledger.for_incident(incident_id) if incident_id else list(center.ledger)
    entries = [e for e in entries if center.sees_entry(viewer, e)]  # F26 FR-012
    entries = center.blind.visible_ledger(entries, viewer.actor_id)  # đánh giá độc lập: che đề xuất của máy
    if not _is_desk(viewer):  # F10 research.md R-09
        entries = [e for e in entries if not desk_only(e)]
    return [e.model_dump(mode="json") for e in entries[-limit:]]


@app.get("/api/ledger/verify", dependencies=[Depends(require("ledger.verify_export", read=True))])
def ledger_verify(center: CenterDep) -> dict[str, Any]:
    """Hợp lệ: ``{valid, entries, head}``; đứt: thêm ``broken_seq``, ``reason``, ``error`` (contracts/ledger-api.md mục 2)."""
    return center.ledger.check()


@app.get("/api/ledger/export", dependencies=[Depends(require("ledger.export", read=True))])
def ledger_export(
    center: CenterDep, actor: ActorDep, audience: Literal["noi_bo", "ben_ngoai"] = "noi_bo"
) -> Response:
    """Xuất toàn bộ nhật ký, mỗi dòng một bản ghi, dòng đầu là tóm tắt (contracts/ledger-api.md mục 3, F02 T035).

    Không có trần số bản ghi; trả theo luồng. Ra ngoài (``ben_ngoai``) cần chỉ huy (POL-006); bản nội bộ cần chỉ huy
    hoặc quản trị. Bị chặn: 403 và nhật ký có bản ghi chặn. Chuỗi đứt: 409 nêu ``broken_seq``, không xuất. Lần xuất ghi
    bản ghi ``EXPORT``. Kiểm lại tệp bằng ``python tools/verify_ledger.py <tệp>``.
    """
    try:
        summary, entries = center.export_ledger(actor, audience)
    except LedgerIntegrityError as exc:
        body = {"detail": f"Không xuất được: {exc}", "broken_seq": exc.seq, "reason": exc.reason}
        return Response(json.dumps(body, ensure_ascii=False), status_code=409, media_type="application/json")

    def lines() -> Iterator[str]:
        yield json.dumps(summary, ensure_ascii=False) + "\n"
        for entry in entries:
            yield entry.model_dump_json() + "\n"  # đúng như lưu trong kho

    filename = f"nhat-ky-{summary['head'][:12]}.jsonl"
    return StreamingResponse(
        lines(),
        media_type="application/x-ndjson",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@app.get("/api/ledger/anchor", dependencies=[Depends(require("ledger.read", read=True))])
def ledger_anchor_check(
    center: CenterDep,
    seq: int = Query(..., ge=0),
    hash: str = Query(..., pattern=r"^[0-9a-fA-F]{64}$"),
) -> dict[str, Any]:
    """Đối chiếu một neo đã in trên báo cáo nhanh với nhật ký hiện tại (AC-F02-15): ``ok``, ``missing``, ``mismatch``."""
    anchor: Anchor = {"seq": seq, "hash": hash.lower()}
    status = check_anchor(center.ledger, anchor)
    return {**anchor, "status": status, "message_vi": anchor_message_vi(anchor, status)}


@app.get("/api/outbox", dependencies=[Depends(require("outbox.read", read=True))])
def outbox(
    center: CenterDep, viewer: OptionalActorDep, limit: int = Query(100, ge=1, le=1000)
) -> list[dict[str, Any]]:
    with center.store.lock:  # F26 FR-012: tin gửi cho người báo của sự vụ xã khác thì không hiện
        tickets = center.store.tickets
        mine = [m for m in center.store.outbox if center.sees(viewer, tickets.get(m.ticket_code))]
        return [m.model_dump(mode="json") for m in mine[-limit:]]


@app.get("/api/outbox/delivery", dependencies=[Depends(require("outbox.read", read=True))])
def outbox_delivery(
    center: CenterDep,
    viewer: OptionalActorDep,
    status: Annotated[
        OutboundStatus | None, Query(description="lọc theo trạng thái gửi, ví dụ chua_gui_duoc")
    ] = None,
    limit: int = Query(100, ge=1, le=1000),
) -> dict[str, Any]:
    """F16 T038 (AC-F16-19): trạng thái gửi từng tin có kênh đẩy, để bàn trực thấy tin "chưa gửi được". Không có khóa
    liên lạc, số hay nội dung tin; nội dung xem ở ``/api/outbox``."""
    with center.store.lock:
        rows = [r for r in center.outbound.items() if center.sees(viewer, r.incident_id)]
        counts = outbound_statuses(rows)
        picked = [r for r in rows if status is None or r.status == status][-limit:]
        return {
            "counts": counts,
            "items": [
                {
                    "item_id": r.item_id,
                    "incident_id": r.incident_id,
                    "ticket_code": r.message.ticket_code,
                    "template_id": r.message.template_id,
                    "channel": r.message.channel.value,
                    "status": r.status,
                    "attempts": r.attempts,
                    "fallback_used": r.fallback_used,
                    "next_attempt_at": r.next_attempt_at.isoformat(),
                    "simulated": r.simulated,
                }
                for r in picked
            ],
        }


@app.get("/api/reports/sitrep", dependencies=[Depends(require("report.view", read=True))])
def sitrep(center: CenterDep, viewer: OptionalActorDep) -> dict[str, Any]:
    """Bản xem nội bộ trên bàn trực (contracts mục 0), không phải bản xuất; bản gửi đi lập và duyệt ở /drafts."""
    with center.store.lock:  # mọi con số đếm trên cùng một trạng thái kho
        incidents, area = center.report_basis(center.report_communes(viewer))  # F26 FR-012: xã của tài khoản
        nums = sitrep_numbers(
            incidents,
            list(center.store.teams.values()),
            center.now().astimezone(VN_TZ),  # người trực đọc "Thời điểm"; đồng hồ máy chủ chạy UTC
        )
    anchor = ledger_anchor(center.ledger)  # AC-F02-15: neo đầu chuỗi in kèm báo cáo
    text = sitrep_text(
        nums,
        area=area,
        anchor=anchor,
        mode=center.mode.value,  # F19: nhãn chế độ vận hành
        scenario=center.data_scenario,  # F04, R9: dữ liệu từ kịch bản phát lại, tới lần làm mới
        template=center.sitrep_template,  # F17 T024: cùng mẫu với bản nháp
        drill=center.reports_are_drills,
    )
    return {"numbers": nums, "anchor": anchor, "text_vi": text}


@app.get("/api/reports/cap", dependencies=[Depends(require("report.view", read=True))])
def cap(center: CenterDep, actor: ActorDep) -> Response:
    """CAP 1.2 gửi ra ngoài (hợp đồng C3): chỉ người chỉ huy, qua POL-006, có ghi nhật ký; người khác nhận 403."""
    return Response(center.export_cap(actor), media_type="application/xml")


@app.get("/api/reports/cap.xml", dependencies=[Depends(require("report.view", read=True))], deprecated=True)
def cap_legacy(center: CenterDep, actor: ActorDep) -> Response:
    """Đường cũ, giữ cho bản web trước C3. Cùng một cổng như ``/api/reports/cap``."""
    return cap(center, actor)


# Báo cáo nhanh có duyệt (F17, contracts/report-api.md mục 1–4). Khai báo sau các đường cố định ở trên để
# ``/api/reports/{report_id}`` không nuốt ``sitrep``, ``cap``, ``cap.xml``.
@app.post("/api/reports/drafts", status_code=201)
def create_report(
    center: CenterDep, actor: Annotated[Actor, Depends(require("report.draft", enforce="service"))]
) -> SitRep:
    """Lập bản nháp từ kho lúc gọi: bảng số, văn, neo nhật ký và CAP, kèm dấu vết nội dung."""
    return center.create_report(actor)


@app.get("/api/reports/{report_id}", dependencies=[Depends(require("report.view", read=True))])
def get_report(report_id: str, center: CenterDep, actor: ActorDep) -> SitRep:
    return center.view_report(report_id, actor)


@app.post("/api/reports/{report_id}/approve")
def approve_report(
    report_id: str,
    body: ReportApproveIn,
    center: CenterDep,
    actor: Annotated[Actor, Depends(require("report.approve", enforce="service"))],
) -> ReportApproval:
    """Chỉ huy duyệt đúng bản đang thấy; lệch dấu vết hoặc đã duyệt thì 409 kèm thông báo tiếng Việt."""
    return center.approve_report(report_id, body.fingerprint, actor)


@app.get("/api/reports/{report_id}/anchor-check", dependencies=[Depends(require("report.view", read=True))])
def report_anchor_check(report_id: str, center: CenterDep, actor: ActorDep) -> dict[str, Any]:
    """Đối chiếu neo nhật ký in trên báo cáo với nhật ký hiện tại; nêu bản ghi đầu tiên bị sửa nếu có."""
    return center.check_report_anchor(report_id, actor)


@app.get("/api/reports/{report_id}/export", dependencies=[Depends(require("report.view", read=True))])
def export_report(
    report_id: str,
    center: CenterDep,
    actor: ActorDep,
    format: Annotated[Literal["sitrep", "cap"], Query()] = "sitrep",
    audience: Annotated[str, Query(min_length=1, max_length=40, pattern=r"^[a-z_]+$")] = "noi_bo",
) -> Response:
    """Ra ngoài (mọi audience khác ``noi_bo``) chỉ với bản đã duyệt: trả đúng ảnh chụp đã duyệt (POL-006)."""
    media, content, filename = center.export_report(report_id, format, audience, actor)
    return Response(
        content, media_type=media, headers={"Content-Disposition": f'attachment; filename="{filename}"'}
    )


# ------------------------------------------------------------------ trình phát lại
@app.get("/api/replay", dependencies=[Depends(require("replay.read", read=True))])
def replay_status(runner: RunnerDep, center: CenterDep) -> dict[str, Any]:
    st = runner.status
    return {
        **st.__dict__,
        "available": playable_scenarios(center.settings.data_dir),
        # F04 T049: giờ kịch bản đang chạy; ``scenario_time`` chỉ là giờ của tin vừa tiêm nên đứng yên giữa hai tin
        "clock_now": center.now().isoformat() if st.scenario_id else None,
    }


@app.post("/api/replay/start")
def replay_start(body: ReplayIn, runner: RunnerDep, center: CenterDep, actor: RehearsalDep) -> dict[str, Any]:
    """Người xưng vai trò phải là chỉ huy hoặc quản trị (403 với vai trò khác); thiếu header thì nhật ký ghi
    ``khong-ro-danh-tinh``. Ghi ``REPLAY:BAT_DAU`` vào nhật ký."""
    name = body.scenario or center.settings.scenario
    if name not in list_scenarios(center.settings.data_dir):  # chỉ tên trong danh mục, không phải đường dẫn
        raise HTTPException(404, "Không có kịch bản này; danh sách kịch bản có ở GET /api/replay")
    if is_held_out(center.settings.data_dir, name):  # xét trước khi đọc tin
        raise refuse_replay(
            center,
            actor,
            "start",
            "tap_giu_rieng",
            "Kịch bản này thuộc tập giữ riêng, để dành cho một lần đo. Hãy chọn kịch bản khác",
        )
    try:
        scenario = load_scenario(center.settings.data_dir, name)
    except (ValueError, LookupError, TypeError, AttributeError):
        raise HTTPException(422, f"Kịch bản {name} bị hỏng, không đọc được") from None
    try:
        runner.start(scenario, body.speed, body.limit, requested_by=actor)
    except ReplayConflictError as exc:  # đang phát lại, hoặc lần trước chưa dừng hẳn
        raise HTTPException(409, str(exc)) from None
    return runner.status.__dict__


@app.post("/api/replay/pause")
def replay_pause(runner: RunnerDep, actor: RehearsalDep) -> dict[str, Any]:
    """Tạm dừng (F04 AC-F04-20): không tin nào được tiêm, giờ kịch bản đứng yên. 409 khi không có lượt phát nào."""
    try:
        runner.pause(actor)
    except ReplayConflictError as exc:
        raise HTTPException(409, str(exc)) from None
    return runner.status.__dict__


@app.post("/api/replay/resume")
def replay_resume(runner: RunnerDep, actor: RehearsalDep) -> dict[str, Any]:
    """Chạy tiếp từ đúng giờ kịch bản lúc dừng. 409 khi không có lượt phát nào."""
    try:
        runner.resume(actor)
    except ReplayConflictError as exc:
        raise HTTPException(409, str(exc)) from None
    return runner.status.__dict__


@app.post("/api/replay/seek")
def replay_seek(body: ReplaySeekIn, runner: RunnerDep, actor: RehearsalDep) -> dict[str, Any]:
    """Tua tới một mốc giờ kịch bản (F04 AC-F04-21): tin trước mốc được tiêm ngay theo thứ tự, ghi ``REPLAY:TUA``.
    409 khi tua lùi hoặc không có lượt phát nào."""
    try:
        runner.seek(body.to, actor)
    except ReplayConflictError as exc:
        raise HTTPException(409, str(exc)) from None
    return runner.status.__dict__


@app.post("/api/replay/stop")
def replay_stop(runner: RunnerDep, actor: OptionalActorDep) -> dict[str, Any]:
    """Ai cũng dừng được, kể cả khi thiếu header (hướng an toàn); đang chạy thì ghi ``REPLAY:DUNG`` vào nhật ký."""
    runner.stop(requested_by=actor)
    return runner.status.__dict__


@app.post("/api/demo/reset")
def demo_reset(runner: RunnerDep, actor: ActorDep) -> dict[str, Any]:
    """Làm mới dữ liệu demo (hợp đồng C4): chỉ người chỉ huy hoặc quản trị, qua POL-011 (403 với người khác).

    Trả 409 khi đang phát lại. Nhật ký cũ được cất nguyên vẹn vào ``ledger-archive/`` sau dòng ``DEMO_RESET``; chuỗi
    mới ghi băm cuối của nó. Luồng SSE đang mở nhận ``stream.reset``; ``boot_id`` trả về là thế hệ dữ liệu mới.
    """
    try:
        boot_id = runner.reset_demo(actor)
    except (ReplayConflictError, DemoResetFailedError) as exc:  # không cất được nhật ký: không có gì thay đổi
        raise HTTPException(409, str(exc)) from None
    return {"ok": True, "boot_id": boot_id}


# ------------------------------------------------------------------ luồng sự kiện
SSE_POLL_S = 0.5  # chu kỳ đọc bộ đệm sự kiện của mỗi luồng SSE


def _sse(kind: str, data: dict[str, Any], seq: int | None = None) -> dict[str, str]:
    msg = {"event": kind, "data": json.dumps(data, ensure_ascii=False, default=str)}
    if seq is not None:
        msg["id"] = str(seq)
    return msg


@app.get("/api/events", dependencies=[Depends(require("events.read", read=True))])
async def events(
    request: Request,
    center: CenterDep,
    viewer: OptionalActorDep,
    since: int | None = Query(None, ge=0),
    boot_id: str | None = Query(None, max_length=64),
) -> EventSourceResponse:
    """Luồng sự kiện SSE, tự phục hồi (hợp đồng C1).

    Mỗi lần nối, sự kiện đầu tiên là ``stream.hello`` (không có id) với ``{"boot_id", "last_seq"}``. Khi ``since``
    không thuộc thế hệ dữ liệu hiện tại (backend đã khởi động lại, dữ liệu demo đã làm mới, sự kiện đã rơi khỏi bộ
    đệm) hoặc ``boot_id`` (tùy chọn, lấy từ ``stream.hello`` trước đó) khác thế hệ hiện tại, backend gửi
    ``stream.reset`` (không có id, cùng dữ liệu) rồi phát lại từ 0. Luồng đang mở cũng nhận ``stream.reset`` khi dữ
    liệu demo được làm mới. Đọc bộ đệm không chờ khóa kho, nên một lời gọi LLM chậm không làm đứng luồng.

    Kết nối KHÔNG có ``since`` (F12 T015) bắt đầu từ số cuối, không phát lại lịch sử: giao diện đã tải trạng thái bằng
    các điểm đọc. ``since=0`` tường minh vẫn nhận cả bộ đệm.

    Ở chế độ đăng nhập, luồng cần cookie phiên như mọi điểm đọc và tự đóng khi phiên hết dùng được (đăng xuất, hết hạn):
    lần nối lại của trình duyệt sẽ nhận 401 (F12 T059).
    """
    store = center.store
    if since is None:
        since = store.last_seq

    async def gen() -> AsyncIterator[dict[str, str]]:
        batch = store.stream(since, boot_id)
        yield _sse("stream.hello", {"boot_id": batch.boot_id, "last_seq": batch.last_seq})
        seq = since
        while True:
            if batch.reset:
                yield _sse("stream.reset", {"boot_id": batch.boot_id, "last_seq": batch.last_seq})
                seq = 0
            for ev in batch.events:
                seq = ev.seq
                # F26 T022, T010: sự kiện ngoài phạm vi không chuyển
                if center.sees_event(viewer, ev.kind, ev.data):
                    yield _sse(ev.kind, ev.data, ev.seq)
            await asyncio.sleep(SSE_POLL_S)
            if await request.is_disconnected() or session_ended(request):
                return
            batch = store.stream(seq, batch.boot_id)

    return EventSourceResponse(gen(), ping=15)


def _loopback(host: str) -> bool:
    if host == "localhost":
        return True
    try:
        return ipaddress.ip_address(host).is_loopback
    except ValueError:  # tên máy: coi như mở ra ngoài
        return False


def run() -> None:
    """``cuunan-api``: lắng nghe ở ``CUUNAN_API_HOST:CUUNAN_API_PORT`` (mặc định 127.0.0.1:8000)."""
    import uvicorn

    s = get_settings()
    if not _loopback(s.api_host):
        log.warning(
            "API mở cho máy khác tại %s:%s. Danh tính demo (X-Actor-Id, X-Actor-Role) không phải xác thực: chỉ dùng "
            "trong mạng riêng của buổi demo (điểm phát Wi-Fi của chính máy), không dùng Wi-Fi chung.",
            s.api_host,
            s.api_port,
        )
    uvicorn.run("cuunan.api.main:app", host=s.api_host, port=s.api_port, reload=False)


__all__ = ["CommandCenter", "ReplayRunner", "app", "run"]
