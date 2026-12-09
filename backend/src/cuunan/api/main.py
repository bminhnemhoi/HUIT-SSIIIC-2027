"""API cho bàn điều hành xã, cổng người dân và ứng dụng đội. Chạy: ``uv run cuunan-api``."""

from __future__ import annotations

import asyncio
import json
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import asdict
from typing import Any

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import PlainTextResponse, Response
from sse_starlette.sse import EventSourceResponse

from cuunan import RULESET_VERSION, __version__
from cuunan.api.deps import ActorDep, CenterDep, OptionalActorDep, RunnerDep
from cuunan.api.schemas import (
    CallbackIn,
    GeoCandidateOut,
    GeoStatusOut,
    GeoSuggestOut,
    LocationCandidatesOut,
    LocationIn,
    MessageIn,
    MessageOut,
    PriorityIn,
    ReplayIn,
    TeamUpdateIn,
)
from cuunan.comms.templates import APPROVED_TEMPLATES
from cuunan.config import get_settings
from cuunan.domain import enums
from cuunan.domain.enums import LocationResolution
from cuunan.geo.online import GoongError
from cuunan.geo.service import OPERATOR_ONLY_VI, GeoUnavailableError
from cuunan.ledger import LedgerIntegrityError
from cuunan.policy import POLICY_VERSION, PolicyViolationError
from cuunan.replay.runner import ReplayRunner
from cuunan.replay.scenario import list_scenarios, load_scenario
from cuunan.reports import build_cap, sitrep_numbers, sitrep_text
from cuunan.service.center import CommandCenter, NotFoundError, PlanDecision, ReviewDecision
from cuunan.service.views import incident_view, plan_view
from cuunan.triage import CRITERIA_VI, WEIGHTS


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    center = CommandCenter(get_settings())
    app.state.center = center
    app.state.runner = ReplayRunner(center)
    yield
    app.state.runner.stop()
    center.geo.close()


app = FastAPI(
    title="[Tên dự án] — API điều phối cứu nạn",
    version=__version__,
    description="AI đề xuất – con người quyết định – hệ thống chứng minh. Bản GĐ0 (demo, dữ liệu tổng hợp).",
    lifespan=lifespan,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(NotFoundError)
async def _not_found(_: Request, exc: NotFoundError) -> Response:
    return PlainTextResponse(f"không tìm thấy: {exc.args[0]}", status_code=404)


@app.exception_handler(PolicyViolationError)
async def _policy(_: Request, exc: PolicyViolationError) -> Response:
    body = {"detail": str(exc), "verdict": exc.decision.verdict.value, "rules": exc.decision.reasons_vi}
    return Response(json.dumps(body, ensure_ascii=False), status_code=403, media_type="application/json")


@app.exception_handler(GeoUnavailableError)
async def _geo_unavailable(_: Request, exc: GeoUnavailableError) -> Response:
    body = {"detail": str(exc), "code": "GEO_UNAVAILABLE"}
    return Response(json.dumps(body, ensure_ascii=False), status_code=503, media_type="application/json")


@app.exception_handler(GoongError)
async def _goong(_: Request, exc: GoongError) -> Response:
    # GoongError không chứa URL/khóa; vẫn chỉ trả mã + câu tiếng Việt
    body = {"detail": exc.message_vi, "code": exc.code}
    return Response(json.dumps(body, ensure_ascii=False), status_code=503, media_type="application/json")


@app.exception_handler(PermissionError)
async def _forbidden(_: Request, exc: PermissionError) -> Response:
    return Response(
        json.dumps({"detail": str(exc)}, ensure_ascii=False), status_code=403, media_type="application/json"
    )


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
    geo = center.geo.status()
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
        "flood_layer": center.flood.version,
        "now": center.now().isoformat(),  # đồng hồ hệ thống (giờ kịch bản khi đang phát lại)
        "geo": {  # không bao giờ chứa khóa
            "provider": geo.provider,
            "active": geo.active,
            "reason": geo.reason_vi,
            "quota_remaining": geo.quota_remaining,
            "calls_today": geo.calls_today,
            "cache_entries": geo.cache_entries,
        },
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
@app.post("/api/messages", response_model=MessageOut, status_code=201)
def post_message(body: MessageIn, center: CenterDep) -> MessageOut:
    r = center.ingest(
        body.text,
        body.channel,
        body.received_at,
        sender_kind=body.sender_kind,
        phone=body.phone,
        address=body.address,
    )
    return MessageOut(**asdict(r))


@app.get("/api/tickets/{code}")
def ticket(code: str, center: CenterDep) -> dict[str, Any]:
    return center.ticket_status(code)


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
def location_candidates(incident_id: str, center: CenterDep, actor: ActorDep) -> dict[str, Any]:
    """Ứng viên vị trí: tâm xã (danh bạ cục bộ) + thôn/xóm từ Goong hoặc bộ đệm khi được phép.

    POST vì có tác dụng phụ: có thể tốn lượt Goong và luôn ghi một dòng ``GEO:CANDIDATES`` vào nhật ký
    (người yêu cầu, băm truy vấn, nguồn, số kết quả). Chỉ gửi thẻ địa danh (tên thôn, xã, tỉnh) ra
    ngoài, không gửi nguyên văn tin.
    """
    return center.location_candidates(incident_id, actor)


@app.get("/api/reviews")
def reviews(center: CenterDep) -> list[str]:
    return center.pending_reviews()


# ------------------------------------------------------------------ vị trí trực tuyến (Goong)
@app.get("/api/geo/status", response_model=GeoStatusOut)
def geo_status(center: CenterDep) -> dict[str, Any]:
    """Nhà cung cấp, có đang gọi trực tiếp được không (và vì sao), hạn mức, bộ đệm. Không chứa khóa."""
    return center.geo.status().to_dict()


@app.get("/api/geo/suggest", response_model=GeoSuggestOut)
def geo_suggest(
    center: CenterDep,
    actor: OptionalActorDep,
    q: str = Query(min_length=2, max_length=120),
    limit: int = Query(8, ge=1, le=15),
    live: bool = Query(
        False,
        description="true = thêm gợi ý Goong (khi được phép); cần X-Actor-Id / X-Actor-Role của người trực",
    ),
) -> dict[str, Any]:
    """Gợi ý địa danh: xã/phường cũ và mới (cục bộ, nhận chữ không dấu) + thôn/xóm từ Goong khi được phép.

    Mặc định chỉ danh bạ cục bộ. Gợi ý Goong chỉ dành cho bàn trực: thiếu danh tính thì trả gợi ý cục bộ
    kèm ``note_vi`` giải thích, không báo lỗi (ô địa chỉ không bao giờ bị chặn).
    """
    operator_only = live and actor is None
    r = center.geo.suggest(q, limit, live=live and not operator_only)
    note = f"{OPERATOR_ONLY_VI}: chỉ gợi ý từ danh bạ cục bộ" if operator_only else r.note_vi
    return {"q": q, "items": [s.to_dict() for s in r.items], "live_used": r.live_used, "note_vi": note}


@app.get("/api/geo/place", response_model=GeoCandidateOut)
def geo_place(
    center: CenterDep, actor: OptionalActorDep, ref: str = Query(min_length=7, max_length=600)
) -> dict[str, Any]:
    """Tọa độ của một gợi ý: ``local:<mã xã>[:<tên-xã-cũ>]`` hoặc ``goong:<place_id>``.

    404 nếu không thấy, mã sai dạng hoặc ngoài địa bàn; 503 nếu cần gọi Goong mà đang không được phép,
    không gọi được, hoặc yêu cầu không có danh tính người trực (khi đó chỉ trả được từ bộ đệm).
    """
    cand = center.geo.place(ref, live=actor is not None)
    if cand is None:
        raise NotFoundError(ref[:80])
    return cand.to_dict()


# ------------------------------------------------------------------ điều động
@app.get("/api/teams")
def teams(center: CenterDep) -> list[dict[str, Any]]:
    return [t.model_dump(mode="json") for t in center.store.teams.values()]


@app.post("/api/dispatch/propose")
def propose(center: CenterDep, actor: ActorDep) -> dict[str, Any]:
    return center.propose_dispatch(actor)


@app.get("/api/dispatch/plans")
def plans(center: CenterDep) -> list[dict[str, Any]]:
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
    return [m.model_dump(mode="json") for m in center.store.outbox[-limit:]]


@app.get("/api/reports/sitrep")
def sitrep(center: CenterDep) -> dict[str, Any]:
    nums = sitrep_numbers(
        list(center.store.incidents.values()), list(center.store.teams.values()), center.now()
    )
    return {
        "numbers": nums,
        "text_vi": sitrep_text(nums, area=", ".join(center.settings.operating_provinces)),
    }


@app.get("/api/reports/cap.xml")
def cap(center: CenterDep) -> Response:
    now = center.now()
    xml = build_cap(
        list(center.store.incidents.values()),
        sender="cuunan@example.com",
        identifier=f"cuunan-{now.strftime('%Y%m%dT%H%M%S')}",
        now=now,
        area_name=", ".join(center.settings.operating_provinces),
        status=center.settings.cap_status,
    )
    return Response(xml, media_type="application/xml")


# ------------------------------------------------------------------ trình phát lại
@app.get("/api/replay")
def replay_status(runner: RunnerDep, center: CenterDep) -> dict[str, Any]:
    return {**runner.status.__dict__, "available": list_scenarios(center.settings.data_dir)}


@app.post("/api/replay/start")
def replay_start(body: ReplayIn, runner: RunnerDep, center: CenterDep) -> dict[str, Any]:
    scenario = load_scenario(center.settings.data_dir, body.scenario or center.settings.scenario)
    try:
        runner.start(scenario, body.speed, body.limit)
    except RuntimeError as exc:  # đang phát lại kịch bản khác
        raise HTTPException(409, str(exc)) from None
    return runner.status.__dict__


@app.post("/api/replay/stop")
def replay_stop(runner: RunnerDep) -> dict[str, Any]:
    runner.stop()
    return runner.status.__dict__


# ------------------------------------------------------------------ luồng sự kiện
@app.get("/api/events")
async def events(request: Request, center: CenterDep, since: int = 0) -> EventSourceResponse:
    async def gen() -> AsyncIterator[dict[str, str]]:
        seq = since
        while not await request.is_disconnected():
            for ev in center.store.events_since(seq):
                seq = ev.seq
                yield {
                    "id": str(ev.seq),
                    "event": ev.kind,
                    "data": json.dumps(ev.data, ensure_ascii=False, default=str),
                }
            await asyncio.sleep(0.5)

    return EventSourceResponse(gen(), ping=15)


def run() -> None:
    import uvicorn

    uvicorn.run("cuunan.api.main:app", host="127.0.0.1", port=8000, reload=False)


__all__ = ["CommandCenter", "ReplayRunner", "app", "run"]
