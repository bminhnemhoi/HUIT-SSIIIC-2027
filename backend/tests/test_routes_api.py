"""F23 User Story 4 (GĐ1): tuyến của phương án ở kho tuyến, không ở nhật ký hay thẻ đội (T022, T025; research.md R5, R11).

- ``PLAN:DE_XUAT`` ghi ``closures_snapshot``, ``route_ref`` và băm hình học của từng lệnh; không có tọa độ nào.
- ``GET /api/dispatch/{plan_id}/routes`` chỉ cho ``truc_xa`` và ``chi_huy``; đội nhận tuyến qua thẻ nhiệm vụ sau duyệt.
- Bộ định tuyến được gọi NGOÀI ``store.lock``; lớp chặn đổi trong lúc chờ thì phương án mang cờ ``closures_changed``.
- ``GET /api/routing/status`` cho màn điều động biết đang dùng bộ định tuyến nào và lớp chặn nào.

Bộ định tuyến là lưới giả lập (``tests/fakes/grid_router.py``); tin và số điện thoại là dữ liệu tổng hợp.
"""

from __future__ import annotations

import json
import threading
from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from cuunan.api import main as api
from cuunan.auth.permissions import RoleDeniedError
from cuunan.dispatch.solver import _travel_s
from cuunan.domain.enums import Channel, Role, TeamMode, TeamStatus
from cuunan.domain.state_machine import Actor
from cuunan.service import PlanDecision
from tests.fakes.grid_router import GridRouter
from tests.intake_helpers import deliver
from tests.test_center_flow import MSG_A

# Vùng chặn thứ hai, tổng hợp, trong địa bàn và xa sự vụ của MSG_A
EXTRA = [[109.10, 13.05], [109.12, 13.05], [109.12, 13.07], [109.10, 13.07], [109.10, 13.05]]


def _road_only(center):
    for tid, t in list(center.store.teams.items()):
        if t.mode != TeamMode.DUONG_BO:
            center.store.teams[tid] = t.model_copy(update={"status": TeamStatus.DANG_LAM_NHIEM_VU})


def _proposed(center, commander, router=None):
    center.router = router or GridRouter()
    inc = center.ingest(MSG_A, Channel.ZALO, phone="0900000123")
    _road_only(center)
    return inc.incident_id, center.propose_dispatch(commander)


def test_ledger_has_route_ref_not_coordinates(center, commander):
    iid, plan = _proposed(center, commander)
    [a] = plan["assignments"]
    assert (a["incident_id"], a["route_source"], a["access_point_only"]) == (iid, "tranh_ngap", True)
    [row] = [e for e in center.ledger if e.action == "PLAN:DE_XUAT"]
    assert row.payload["closures_snapshot"] == plan["closures_snapshot"]
    assert "@" in plan["closures_snapshot"]
    routes = center.plan_routes(plan["plan_id"], commander)["features"]
    assert row.payload["routes"] == {
        f["properties"]["route_ref"]: f["properties"]["geometry_hash"] for f in routes
    }
    raw = json.dumps(row.payload, ensure_ascii=False)
    inc = center.incident(iid)
    coords = [(inc.location.lon, inc.location.lat)] + [
        tuple(p) for f in routes for p in f["geometry"]["coordinates"]
    ]
    for lon, lat in coords:
        assert f"{lat:.4f}"[:-1] not in raw
        assert f"{lon:.4f}"[:-1] not in raw


def test_support_team_routes_are_shown_too(center, commander):
    """Sự vụ đông người tách cho nhiều đội (F14 T027): người chỉ huy phải thấy tuyến của cả đội hỗ trợ (AC-F23-12)."""
    center.router = GridRouter()
    center.ingest(
        MSG_A.replace("có bà 85 tuổi", "60 người kẹt, có bà 85 tuổi"), Channel.ZALO, phone="0900000123"
    )
    plan = center.propose_dispatch(commander)
    orders = [*plan["assignments"], *plan["support_assignments"]]
    assert plan["support_assignments"], "tin 60 người phải cần thêm đội"
    shown = {f["properties"]["route_ref"] for f in center.plan_routes(plan["plan_id"], commander)["features"]}
    assert shown == {a["route_ref"] for a in orders}


def test_routes_endpoint_needs_desk_role(center, commander, team_lead):
    _, plan = _proposed(center, commander)
    with pytest.raises(RoleDeniedError):
        center.plan_routes(plan["plan_id"], team_lead)
    assert any(e.action == "AUTH:TU_CHOI" for e in center.ledger)
    with pytest.raises(KeyError):
        center.plan_routes("plan-khong-co", commander)


def test_no_route_reaches_team_before_approval(center, commander, team_lead):
    """Thẻ nhiệm vụ của đội (F15) chưa có; cho tới khi có, đội không thấy hình học tuyến ở đâu cả: phương án mọi vai
    đọc được chỉ mang mã tham chiếu, và kho tuyến từ chối đội trưởng."""
    _, plan = _proposed(center, commander)
    assert plan["status"] == "DE_XUAT"
    raw = json.dumps(plan, ensure_ascii=False)
    assert "LineString" not in raw
    assert "coordinates" not in raw
    with pytest.raises(RoleDeniedError):
        center.plan_routes(plan["plan_id"], team_lead)


def _lock_held(lock) -> bool:
    got: list[bool] = []

    def probe():
        ok = lock.acquire(blocking=False)
        got.append(ok)
        if ok:
            lock.release()

    t = threading.Thread(target=probe)
    t.start()
    t.join()
    return not got[0]


def test_router_is_never_called_under_store_lock(center, commander):
    seen: list[bool] = []

    class Watching(GridRouter):
        def route(self, origin, dest, *, exclude):
            seen.append(_lock_held(center.store.lock))
            return super().route(origin, dest, exclude=exclude)

    _proposed(center, commander, Watching())
    assert seen
    assert not any(seen)


def test_closure_added_while_routing_flags_the_plan(center, commander, operator):
    before = center.closures_view()["closures_snapshot"]

    class Racing(GridRouter):
        def route(self, origin, dest, *, exclude):
            if self.calls == 0:
                center.add_closure(EXTRA, "Đội báo cầu tràn, xe không qua được", operator)
            return super().route(origin, dest, exclude=exclude)

    _, plan = _proposed(center, commander, Racing())
    assert plan["closures_snapshot"] == before  # phương án dùng phiên bản đã chụp...
    assert plan["closures_changed"] is True  # ...và nói rõ lớp chặn đã đổi


def test_incident_moved_while_routing_does_not_keep_the_old_route(center, commander):
    """Người trực sửa vị trí trong lúc bộ định tuyến trả lời: tuyến đã hỏi dẫn tới chỗ cũ, nên lệnh tính lại bằng ước
    lượng tới chỗ mới, không mang thời gian, cờ mép nước hay hình học của chỗ cũ."""
    moved = (13.0800, 109.2000)

    class Racing(GridRouter):
        def route(self, origin, dest, *, exclude):
            with center.store.lock:
                [inc] = center.store.incidents.values()
                inc.location = inc.location.model_copy(update={"lat": moved[0], "lon": moved[1]})
            return super().route(origin, dest, exclude=exclude)

    _, plan = _proposed(center, commander, Racing())
    [a] = plan["assignments"]
    team = center.store.teams[a["team_id"]]
    minutes = _travel_s((team.lat, team.lon), moved, team.mode) / 60
    assert (a["route_source"], a["access_point_only"]) == ("uoc_luong", False)
    assert a["eta_minutes"] == pytest.approx(minutes, abs=0.1)
    assert plan["fallback_pairs"] == 1
    [line] = center.plan_routes(plan["plan_id"], commander)["features"]
    assert line["geometry"]["coordinates"][-1] == [moved[1], moved[0]]


def test_swap_drops_the_stale_route(center, commander):
    iid, plan = _proposed(center, commander)
    boat = next(t for t in center.store.teams.values() if t.mode == TeamMode.CA_NO)
    center.store.teams[boat.team_id] = boat.model_copy(update={"status": TeamStatus.SAN_SANG})
    decided = center.decide_plan(
        plan["plan_id"], PlanDecision(approve=[iid], swaps={iid: boat.team_id}), commander
    )
    [a] = decided["assignments"]
    assert (a["team_id"], a["route_source"], a["route_ref"]) == (boat.team_id, "mat_nuoc", None)
    assert center.plan_routes(plan["plan_id"], commander)["features"] == []


def test_without_a_router_plans_carry_no_routes(center, commander):
    center.ingest(MSG_A, Channel.ZALO, phone="0900000123")
    plan = center.propose_dispatch(commander)
    assert all(a["route_ref"] is None for a in plan["assignments"])
    assert center.plan_routes(plan["plan_id"], commander)["features"] == []


# ------------------------------------------------------------------ API
@pytest.fixture
def client(settings, monkeypatch) -> Iterator[TestClient]:
    monkeypatch.setattr(api, "get_settings", lambda: settings)
    with TestClient(api.app) as c:
        yield c


def _h(role: Role, actor="nguoi-1"):
    return {"X-Actor-Id": actor, "X-Actor-Role": role.value}


def test_routes_api_roles_and_missing_plan(client):
    deliver(client, MSG_A, "zalo")
    plan = client.post("/api/dispatch/propose", headers=_h(Role.CHI_HUY)).json()
    url = f"/api/dispatch/{plan['plan_id']}/routes"
    body = client.get(url, headers=_h(Role.TRUC_XA)).json()
    assert (body["type"], body["plan_id"]) == ("FeatureCollection", plan["plan_id"])
    assert client.get(url, headers=_h(Role.DOI_TRUONG)).status_code == 403
    assert client.get(url).status_code == 401
    assert client.get("/api/dispatch/plan-khong-co/routes", headers=_h(Role.CHI_HUY)).status_code == 404


def test_routing_status(client):
    body = client.get("/api/routing/status").json()
    assert body["router"] == "none"
    assert body["reachable"] is False
    assert body["closures_count"] == 1
    assert body["closures_snapshot"].startswith("lop-chan@")
    assert body["mode"] == "OFFLINE"
    assert body["source_label"] == "live"


def test_actor_fixture_roles_are_what_the_tests_assume(commander, team_lead):
    assert isinstance(commander, Actor)
    assert (commander.role, team_lead.role) == (Role.CHI_HUY, Role.DOI_TRUONG)
