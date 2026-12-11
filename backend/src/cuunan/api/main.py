"""API cho bàn điều hành xã, cổng người dân và ứng dụng đội. Chạy: ``uv run cuunan-api``."""

from __future__ import annotations

import asyncio
import ipaddress
import json
import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager, suppress
from typing import Annotated, Any

from fastapi import FastAPI, Header, HTTPException, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import PlainTextResponse, Response
from pydantic import ValidationError
from sse_starlette.sse import EventSourceResponse
from starlette.types import ASGIApp

from cuunan import RULESET_VERSION, __version__
from cuunan.api.deps import ActorDep, CenterDep, OptionalActorDep, RehearsalDep, RunnerDep
from cuunan.api.ratelimit import LIMIT_MESSAGE_VI, SlidingWindowLimiter
from cuunan.api.schemas import (
    CallbackIn,
    CallIn,
    CitizenReplyIn,
    CitizenReplyOut,
    LocationIn,
    MessageIn,
    PriorityIn,
    ReplayIn,
    TeamUpdateIn,
    TicketReceiptOut,
)
from cuunan.auth import RoleDeniedError
from cuunan.comms.templates import APPROVED_TEMPLATES, render
from cuunan.config import get_settings
from cuunan.domain import enums
from cuunan.intake.worker import IntakeWorker
from cuunan.ledger import LedgerIntegrityError
from cuunan.policy import POLICY_VERSION, PolicyViolationError
from cuunan.replay.runner import ReplayConflictError, ReplayRunner
from cuunan.replay.scenario import list_scenarios, load_scenario
from cuunan.reports import sitrep_numbers, sitrep_text
from cuunan.service.center import (
    CommandCenter,
    DemoResetFailedError,
    NotFoundError,
    PlanDecision,
    ReviewDecision,
)
from cuunan.service.views import incident_view, plan_view
from cuunan.triage import CRITERIA_VI, WEIGHTS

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


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    settings = get_settings()
    center = CommandCenter(settings)
    app.state.center = center
    app.state.ticket_limiter = SlidingWindowLimiter()
    app.state.runner = ReplayRunner(center)
    intake = IntakeWorker(center)
    intake_task = asyncio.create_task(intake.run(), name="cuunan-intake")
    app.state.ticker = ticker = asyncio.create_task(
        _tick_forever(center, settings.tick_interval_s), name="cuunan-tick"
    )
    try:
        yield
    finally:
        ticker.cancel()
        with suppress(asyncio.CancelledError):
            await ticker
        intake.stop()
        app.state.runner.stop()
        try:
            await intake_task
        finally:
            await asyncio.to_thread(center.tracing.shutdown)


app = FastAPI(
    title="[Tên dự án] — API điều phối cứu nạn",
    version=__version__,
    description="AI đề xuất – con người quyết định – hệ thống chứng minh. Bản GĐ0 (demo, dữ liệu tổng hợp).",
    lifespan=lifespan,
)


class _ConfiguredCORS(CORSMiddleware):
    """CORS theo ``CUUNAN_CORS_ORIGINS`` (mặc định chỉ web trên chính máy này), đọc khi ứng dụng dựng middleware."""

    def __init__(self, app: ASGIApp) -> None:
        super().__init__(
            app, allow_origins=get_settings().cors_origins, allow_methods=["*"], allow_headers=["*"]
        )


app.add_middleware(_ConfiguredCORS)


@app.exception_handler(NotFoundError)
async def _not_found(_: Request, exc: NotFoundError) -> Response:
    return PlainTextResponse(f"không tìm thấy: {exc.args[0]}", status_code=404)


@app.exception_handler(PolicyViolationError)
async def _policy(_: Request, exc: PolicyViolationError) -> Response:
    body = {"detail": str(exc), "verdict": exc.decision.verdict.value, "rules": exc.decision.reasons_vi}
    return Response(json.dumps(body, ensure_ascii=False), status_code=403, media_type="application/json")


@app.exception_handler(RoleDeniedError)
async def _role_denied(_: Request, exc: RoleDeniedError) -> Response:
    """Sai vai theo ma trận quyền (F26 ``contracts/auth-api.md``): thông báo nêu vai cần có, kèm mã thao tác."""
    body = {"detail": str(exc), "op": exc.op}
    return Response(json.dumps(body, ensure_ascii=False), status_code=403, media_type="application/json")


@app.exception_handler(PermissionError)
async def _forbidden(_: Request, exc: PermissionError) -> Response:
    return Response(
        json.dumps({"detail": str(exc)}, ensure_ascii=False), status_code=403, media_type="application/json"
    )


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


@app.exception_handler(ValueError)
async def _bad(_: Request, exc: ValueError) -> Response:
    return Response(
        json.dumps({"detail": str(exc)}, ensure_ascii=False), status_code=409, media_type="application/json"
    )


# ------------------------------------------------------------------ hệ thống
@app.get("/health")
def health(center: CenterDep) -> dict[str, Any]:
    try:
        ledger_ok = center.ledger.verify()
    except LedgerIntegrityError:
        ledger_ok = False
    return {
        "status": "ok",
        "version": __version__,
        "mode": center.settings.mode.value,
        "llm_provider": center.llm_provider,
        "llm_cache_entries": len(center.cache),
        "incidents": len(center.store.incidents),
        "teams": len(center.store.teams),
        "ledger_entries": len(center.ledger),
        "ledger_valid": ledger_ok,
        "boot_id": center.store.boot_id,  # thế hệ dữ liệu, như trong stream.hello (hợp đồng C1)
        "flood_layer": center.flood.version,
        "now": center.now().isoformat(),  # đồng hồ hệ thống (giờ kịch bản khi đang phát lại)
        # F25 T022 (contracts/health-tracing.md): không có địa chỉ đích hay khóa của dịch vụ truy vết.
        "tracing": center.tracing.health(),
    }


@app.get("/api/meta")
def meta() -> dict[str, Any]:
    """Từ vựng cho giao diện: mã trạng thái, nhóm, trọng số công thức (minh bạch)."""
    return {
        "ruleset_version": RULESET_VERSION,
        "policy_version": POLICY_VERSION,
        "states": [s.value for s in enums.IncidentState],
        "priorities": [p.value for p in enums.Priority],
        "hazards": [h.value for h in enums.Hazard],
        "vulnerable": [v.value for v in enums.Vulnerable],
        "roles": [r.value for r in enums.Role],
        "callback_results": [c.value for c in enums.CallbackResult],
        "urgency_weights": WEIGHTS,
        "criteria_vi": CRITERIA_VI,
        "templates": APPROVED_TEMPLATES,
    }


@app.get("/api/reference/flood-zones")
def flood_zones(center: CenterDep) -> Response:
    """Lớp vùng ngập đang dùng làm bằng chứng (GeoJSON). Bản demo là dữ liệu TỔNG HỢP."""
    path = center.settings.data_dir / "reference" / "flood_zones.geojson"
    body = path.read_text(encoding="utf-8") if path.exists() else '{"type":"FeatureCollection","features":[]}'
    return Response(body, media_type="application/geo+json")


# ------------------------------------------------------------------ tiếp nhận (người dân)
@app.post("/api/messages", response_model=TicketReceiptOut, status_code=201)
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
) -> TicketReceiptOut:
    receipt = center.accept(
        body.text,
        enums.Channel.WEB,
        sender_kind=body.sender_kind,
        phone=body.phone,
        reported_location=body.location.to_reported() if body.location else None,
        # Vùng tên riêng: khóa người ngoài chọn không trùng được update_id mà bộ nối kênh đưa vào cổng.
        idempotency_key=f"http:{idempotency_key}" if idempotency_key else None,
    )
    ack = render("TIEP_NHAN", ticket=receipt.ticket_code, channel=enums.Channel.WEB, contact_ref=None)
    return TicketReceiptOut(ticket_code=receipt.ticket_code, ack_vi=ack.body_vi)


@app.post("/api/intake/calls", response_model=TicketReceiptOut, status_code=201)
def post_call(body: CallIn, center: CenterDep, actor: ActorDep) -> TicketReceiptOut:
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
@app.get("/api/incidents")
def incidents(
    center: CenterDep,
    state: str | None = None,
    priority: str | None = None,
) -> list[dict[str, Any]]:
    rows = center.queue()
    if state:
        rows = [r for r in rows if r["state"] == state]
    if priority:
        rows = [r for r in rows if r["priority"] == priority]
    return rows


@app.get("/api/incidents/{incident_id}")
def incident(incident_id: str, center: CenterDep) -> dict[str, Any]:
    with center.store.lock:  # sự vụ, nhật ký và hàng duyệt của cùng một thời điểm
        view = incident_view(center.incident(incident_id), detail=True)
        view["ledger"] = [e.model_dump(mode="json") for e in center.ledger.for_incident(incident_id)]
        view["pending_review"] = incident_id in center.pending_reviews()
        return view


@app.post("/api/incidents/{incident_id}/review")
def review(incident_id: str, body: ReviewDecision, center: CenterDep, actor: ActorDep) -> dict[str, Any]:
    return center.review(incident_id, body, actor)


@app.post("/api/incidents/{incident_id}/priority")
def set_priority(incident_id: str, body: PriorityIn, center: CenterDep, actor: ActorDep) -> dict[str, Any]:
    return center.set_priority(incident_id, body.priority, body.reason, actor)


@app.post("/api/incidents/{incident_id}/callback")
def callback(incident_id: str, body: CallbackIn, center: CenterDep, actor: ActorDep) -> dict[str, Any]:
    return center.record_callback(incident_id, body.result, body.note, actor)


@app.post("/api/incidents/{incident_id}/location")
def set_location(incident_id: str, body: LocationIn, center: CenterDep, actor: ActorDep) -> dict[str, Any]:
    return center.set_location(incident_id, body.lat, body.lon, actor, body.note)


@app.get("/api/reviews")
def reviews(center: CenterDep) -> list[str]:
    return center.pending_reviews()


# ------------------------------------------------------------------ điều động
@app.get("/api/teams")
def teams(center: CenterDep) -> list[dict[str, Any]]:
    with center.store.lock:
        return [t.model_dump(mode="json") for t in center.store.teams.values()]


@app.post("/api/dispatch/propose")
def propose(center: CenterDep, actor: ActorDep) -> dict[str, Any]:
    return center.propose_dispatch(actor)


@app.get("/api/dispatch/plans")
def plans(center: CenterDep) -> list[dict[str, Any]]:
    with center.store.lock:  # đề xuất mới thêm vào dict giữa lúc duyệt → RuntimeError (500)
        return [plan_view(p) for p in center.store.plans.values()]


@app.post("/api/dispatch/{plan_id}/decision")
def decide(plan_id: str, body: PlanDecision, center: CenterDep, actor: ActorDep) -> dict[str, Any]:
    return center.decide_plan(plan_id, body, actor)


@app.post("/api/teams/{team_id}/status")
def team_status(team_id: str, body: TeamUpdateIn, center: CenterDep, actor: ActorDep) -> dict[str, Any]:
    return center.team_update(team_id, body.incident_id, body.status, actor, body.note)


# ------------------------------------------------------------------ nhật ký, báo cáo, hộp thư đi
@app.get("/api/ledger")
def ledger(
    center: CenterDep, incident_id: str | None = None, limit: int = Query(200, le=5000)
) -> list[dict[str, Any]]:
    entries = center.ledger.for_incident(incident_id) if incident_id else list(center.ledger)
    return [e.model_dump(mode="json") for e in entries[-limit:]]


@app.get("/api/ledger/verify")
def ledger_verify(center: CenterDep) -> dict[str, Any]:
    try:
        return {"valid": center.ledger.verify(), "entries": len(center.ledger), "head": center.ledger.head}
    except LedgerIntegrityError as exc:
        return {"valid": False, "error": str(exc)}


@app.get("/api/outbox")
def outbox(center: CenterDep, limit: int = Query(100, le=1000)) -> list[dict[str, Any]]:
    with center.store.lock:
        return [m.model_dump(mode="json") for m in center.store.outbox[-limit:]]


@app.get("/api/reports/sitrep")
def sitrep(center: CenterDep) -> dict[str, Any]:
    with center.store.lock:  # mọi con số đếm trên cùng một trạng thái kho
        nums = sitrep_numbers(
            list(center.store.incidents.values()), list(center.store.teams.values()), center.now()
        )
    return {
        "numbers": nums,
        "text_vi": sitrep_text(nums, area=", ".join(center.settings.operating_provinces)),
    }


@app.get("/api/reports/cap")
def cap(center: CenterDep, actor: ActorDep) -> Response:
    """CAP 1.2 gửi ra ngoài (hợp đồng C3): chỉ người chỉ huy, qua POL-006, có ghi nhật ký; người khác nhận 403."""
    return Response(center.export_cap(actor), media_type="application/xml")


@app.get("/api/reports/cap.xml", deprecated=True)
def cap_legacy(center: CenterDep, actor: ActorDep) -> Response:
    """Đường cũ, giữ cho bản web trước C3. Cùng một cổng như ``/api/reports/cap``."""
    return cap(center, actor)


# ------------------------------------------------------------------ trình phát lại
@app.get("/api/replay")
def replay_status(runner: RunnerDep, center: CenterDep) -> dict[str, Any]:
    return {**runner.status.__dict__, "available": list_scenarios(center.settings.data_dir)}


@app.post("/api/replay/start")
def replay_start(body: ReplayIn, runner: RunnerDep, center: CenterDep, actor: RehearsalDep) -> dict[str, Any]:
    """Người xưng vai trò phải là chỉ huy hoặc quản trị (403 với vai trò khác); thiếu header thì nhật ký ghi
    ``khong-ro-danh-tinh``. Ghi ``REPLAY:BAT_DAU`` vào nhật ký."""
    scenario = load_scenario(center.settings.data_dir, body.scenario or center.settings.scenario)
    try:
        runner.start(scenario, body.speed, body.limit, requested_by=actor)
    except ReplayConflictError as exc:  # đang phát lại, hoặc lần trước chưa dừng hẳn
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


@app.get("/api/events")
async def events(
    request: Request,
    center: CenterDep,
    since: int = Query(0, ge=0),
    boot_id: str | None = Query(None, max_length=64),
) -> EventSourceResponse:
    """Luồng sự kiện SSE, tự phục hồi (hợp đồng C1).

    Mỗi lần nối, sự kiện đầu tiên là ``stream.hello`` (không có id) với ``{"boot_id", "last_seq"}``. Khi ``since``
    không thuộc thế hệ dữ liệu hiện tại (backend đã khởi động lại, dữ liệu demo đã làm mới, sự kiện đã rơi khỏi bộ
    đệm) hoặc ``boot_id`` (tùy chọn, lấy từ ``stream.hello`` trước đó) khác thế hệ hiện tại, backend gửi
    ``stream.reset`` (không có id, cùng dữ liệu) rồi phát lại từ 0. Luồng đang mở cũng nhận ``stream.reset`` khi dữ
    liệu demo được làm mới. Đọc bộ đệm không chờ khóa kho, nên một lời gọi LLM chậm không làm đứng luồng.
    """
    store = center.store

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
                yield _sse(ev.kind, ev.data, ev.seq)
            await asyncio.sleep(SSE_POLL_S)
            if await request.is_disconnected():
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
