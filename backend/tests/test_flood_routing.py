"""F23 User Story 2 (GĐ1): hợp đồng tuyến của lệnh và phương án (T009 phần hợp đồng, T016; data-model.md mục 3, 4).

- ``Assignment.route_ref`` là mã tham chiếu ``route:<plan_id>:<incident_id>:<team_id>``, không chứa hình học: tọa độ người
  bị nạn không được vào nhật ký (nguyên tắc VI của hiến pháp, research.md R5).
- ``route_source`` nói thời gian lấy từ đâu; ``crosses_closure`` chỉ có nghĩa với ước lượng; ``access_point_only`` chỉ cho
  đội đường bộ. Ca nô không bao giờ "tránh ngập theo đường bộ".
- ``DispatchPlan``: có lệnh tránh ngập thì ``closures_snapshot`` phải mang phiên bản lớp chặn (``@``); phương án nói
  "chưa áp dụng vùng ngập" thì không lệnh nào được gọi là tránh ngập.

Mọi giá trị là dữ liệu tổng hợp.
"""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from cuunan.domain.enums import TeamMode
from cuunan.domain.models import Assignment, DispatchPlan
from tests.conftest import T0

REF = "route:plan-1:inc-1:doi-1"


def _a(**kw):
    base = {"incident_id": "inc-1", "team_id": "doi-1", "mode": TeamMode.DUONG_BO, "eta_minutes": 12.0}
    return Assignment(**{**base, **kw})


def test_new_route_fields_default_to_the_gd0_meaning():
    a = _a()
    assert (a.route_ref, a.route_source, a.access_point_only, a.crosses_closure) == (
        None,
        "uoc_luong",
        False,
        False,
    )


@pytest.mark.parametrize(
    ("fields", "message"),
    [
        ({"route_source": "tranh_ngap"}, "route_ref"),
        ({"route_source": "tranh_ngap", "route_ref": REF, "mode": TeamMode.CA_NO}, "ca nô"),
        ({"route_source": "bang_luu_san", "mode": TeamMode.CA_NO}, "ca nô"),
        ({"route_source": "tranh_ngap", "route_ref": REF, "crosses_closure": True}, "crosses_closure"),
        (
            {"route_source": "mat_nuoc", "mode": TeamMode.CA_NO, "crosses_closure": True},
            "crosses_closure",
        ),
        ({"crosses_drawn": True}, "crosses_drawn"),
        ({"access_point_only": True, "mode": TeamMode.CA_NO}, "access_point_only"),
        ({"route_ref": '{"type": "LineString", "coordinates": [[109.2, 12.9], [109.3, 13.0]]}'}, "route_ref"),
        ({"route_ref": "route:plan-1:inc-1"}, "route_ref"),
    ],
    ids=[
        "tranh-ngap-thieu-ref",
        "ca-no-tranh-ngap",
        "ca-no-bang-duong",
        "tranh-ngap-ma-cat",
        "ca-no-cat-vung",
        "cat-vung-ve-ma-khong-cat-lop",
        "ca-no-diem-tiep-can",
        "ref-chua-hinh-hoc",
        "ref-thieu-doi",
    ],
)
def test_assignment_route_fields_validated(fields, message):
    with pytest.raises(ValidationError, match=message):
        _a(**fields)


@pytest.mark.parametrize(
    "fields",
    [
        {"route_source": "tranh_ngap", "route_ref": REF},
        {"route_source": "tranh_ngap", "route_ref": REF, "access_point_only": True},
        {"route_source": "uoc_luong", "crosses_closure": True},
        {"route_source": "mat_nuoc", "mode": TeamMode.CA_NO},
        {"route_source": "uoc_luong", "mode": TeamMode.CA_NO},
        {"route_source": "bang_luu_san"},
        {"route_source": "bang_luu_san", "crosses_closure": True, "crosses_drawn": True},
    ],
)
def test_valid_route_fields_are_accepted(fields):
    _a(**fields)


def _plan(snapshot, *assignments):
    return DispatchPlan(
        solver="vroom",
        solver_version="kiem-thu",
        closures_snapshot=snapshot,
        assignments=list(assignments),
        created_at=T0,
    )


def test_a_flood_avoiding_order_needs_a_versioned_closure_layer():
    routed = _a(route_source="tranh_ngap", route_ref=REF)
    assert _plan("lop-chan-S1@0123456789ab", routed).fallback_pairs == 0
    with pytest.raises(ValidationError, match="closures_snapshot"):
        _plan("chưa áp dụng vùng ngập: chưa có bộ định tuyến", routed)
    with pytest.raises(ValidationError, match="closures_snapshot"):
        _plan("none", routed)


def test_fallback_pairs_is_never_negative():
    with pytest.raises(ValidationError):
        DispatchPlan(solver="vroom", solver_version="x", assignments=[], created_at=T0, fallback_pairs=-1)


# ------------------------------------------------------------------ bộ giải có tuyến tránh ngập (T009–T012, T015, T017)
# Địa hình tổng hợp: căn cứ đội ở tây, sự vụ ở đông; một "bức tường" ngập cắt ngang đường thẳng nhưng chừa lối vòng
# phía bắc và nam. Không phải đường thật: mạng đường là lưới của bộ định tuyến giả lập.
WALL = [[109.09, 12.97], [109.11, 12.97], [109.11, 13.03], [109.09, 13.03], [109.09, 12.97]]
POCKET = [
    [109.14, 12.99],
    [109.16, 12.99],
    [109.16, 13.01],
    [109.14, 13.01],
    [109.14, 12.99],
]  # bao quanh sự vụ
BASE = (13.00, 109.05)


def _layer(*rings, layer_id="lop-chan-kiem-thu"):
    from cuunan.domain.models import ClosureLayer, ClosurePolygon

    polys = [
        ClosurePolygon(
            closure_id=f"cl-{k:02d}", kind="vung_ngap", rings=[[tuple(p) for p in r]], source="tong-hop"
        )
        for k, r in enumerate(rings)
    ]
    return ClosureLayer.build(layer_id, polys, created_at=T0)


def _road(team_id="xe-1", lat=BASE[0], lon=BASE[1]):
    from cuunan.domain.models import Team

    return Team(team_id=team_id, name="Xe", mode=TeamMode.DUONG_BO, capacity=8, lat=lat, lon=lon)


def _boat(team_id="ca-no-1", lat=BASE[0], lon=BASE[1]):
    from cuunan.domain.models import Team

    return Team(team_id=team_id, name="Ca nô", mode=TeamMode.CA_NO, capacity=8, lat=lat, lon=lon)


def _solve(incs, teams, layer, router=None):
    from cuunan.dispatch import plan_dispatch
    from cuunan.dispatch.flood import prefetch_routes
    from tests.fakes.grid_router import GridRouter

    router = router or GridRouter()
    flood = prefetch_routes(router, layer, teams, incs)
    return plan_dispatch(incs, teams, T0, flood=flood), flood


def _p(cat, lat, lon):
    from tests.test_dispatch import _inc

    return _inc(cat, lat, lon)


def test_route_avoids_flood_polygon():
    from cuunan.dispatch.routes import build_routes
    from cuunan.geo.closures import crosses, snapshot

    layer = _layer(WALL)
    inc = _p("P1", 13.00, 109.15)
    plan, flood = _solve([inc], [_road()], layer)
    [a] = plan.assignments
    assert a.route_source == "tranh_ngap"
    assert a.route_ref == f"route:{plan.plan_id}:{inc.incident_id}:xe-1"
    assert plan.closures_snapshot == snapshot(layer)
    assert crosses(layer, [BASE, (13.00, 109.15)])  # đường thẳng cắt vùng ngập...
    [route] = build_routes(plan, flood)
    assert not crosses(layer, [(lat, lon) for lon, lat in route.coords])  # ...tuyến của lệnh thì không
    assert route.geometry_hash
    assert route.route_ref == a.route_ref
    assert a.eta_minutes == pytest.approx(route.duration_s / 60.0, abs=0.1)


def test_incident_inside_polygon_stops_at_edge():
    from itertools import pairwise

    from cuunan.dispatch.routes import build_routes
    from cuunan.geo.closures import containing, crosses
    from cuunan.geo.coords import haversine_m

    layer = _layer(POCKET)
    inc = _p("P1", 13.00, 109.15)
    plan, flood = _solve([inc], [_road()], layer)
    [a] = plan.assignments
    assert (a.route_source, a.access_point_only) == ("tranh_ngap", True)
    [route] = build_routes(plan, flood)
    end_lon, end_lat = route.coords[-1]
    assert containing(layer, end_lat, end_lon) is None  # dừng ở mép, ngoài vùng ngập
    assert not crosses(layer, [(lat, lon) for lon, lat in route.coords])
    assert "chặng cuối cần đường thủy" in route.label_vi
    # Thời gian tới nơi đúng bằng chiều dài tuyến tới mép chia tốc độ: chặng cuối không bị tính như đi xe.
    line = [(lat, lon) for lon, lat in route.coords]
    meters = sum(haversine_m(*p, *q) for p, q in pairwise(line))
    assert a.eta_minutes == pytest.approx(meters / 1000 / 20.0 * 60, abs=0.2)  # 20 km/h


def test_unreachable_p1_stays_p1_with_reason():
    from cuunan.domain.enums import Priority, UnassignedReason

    # Căn cứ đội đường bộ nằm trong vùng ngập: mọi cặp của đội là "không tới được bằng đường bộ" (research.md R3).
    layer = _layer([[109.03, 12.98], [109.07, 12.98], [109.07, 13.02], [109.03, 13.02], [109.03, 12.98]])
    inc = _p("P1", 13.00, 109.15)
    plan, flood = _solve([inc], [_road()], layer)
    assert plan.assignments == []
    assert plan.unassigned_reasons[inc.incident_id] == UnassignedReason.KHONG_TOI_DUOC
    assert inc.triage.category == Priority.P1
    assert flood.fallback_pairs == 0
    assert plan.fallback_pairs == 0


def test_no_route_found_is_unreachable_not_estimated():
    from cuunan.domain.enums import UnassignedReason
    from cuunan.geo.routing import RouteNotFoundError

    class NoRoad:
        name = "khong-co-duong"
        calls = 0

        def route(self, origin, dest, *, exclude):
            self.calls += 1
            raise RouteNotFoundError("không có đường")

    inc = _p("P1", 13.00, 109.15)
    plan, flood = _solve([inc], [_road()], _layer(WALL), router=NoRoad())
    assert plan.assignments == []
    assert flood.fallback_pairs == 0
    assert plan.unassigned_reasons[inc.incident_id] == UnassignedReason.KHONG_TOI_DUOC


def test_boat_goes_on_water_and_keeps_its_estimate():
    from cuunan.dispatch import plan_dispatch

    inc = _p("P1", 13.00, 109.15)
    plain = plan_dispatch([inc], [_boat()], T0)
    plan, _ = _solve([inc], [_boat()], _layer(WALL))
    [a] = plan.assignments
    assert a.route_source == "mat_nuoc"
    assert not a.access_point_only
    assert a.eta_minutes == plain.assignments[0].eta_minutes


def test_boat_cost_is_straight_line_not_road_graph():
    """T018, AC-F23-03: thời gian ca nô chỉ phụ thuộc khoảng cách chim bay và tốc độ ca nô; không hỏi bộ định tuyến
    đường bộ. Hệ số 1,4 giữ theo quyết định của Vai A ngày 31/12/2026 (T020), nên nhãn tuyến phải nói hệ số đó."""
    from cuunan.dispatch.routes import build_routes
    from cuunan.dispatch.solver import DETOUR, SPEED_KMH
    from cuunan.geo.coords import haversine_m
    from tests.fakes.grid_router import GridRouter

    router = GridRouter()
    layer = _layer(WALL, POCKET)  # đường thẳng cắt cả hai vùng, sự vụ nằm trong vùng ngập
    etas = {}
    for lon in (109.15, 109.25):
        inc = _p("P1", 13.00, lon)
        plan, flood = _solve([inc], [_boat()], layer, router=router)
        [a] = plan.assignments
        straight_m = haversine_m(*BASE, 13.00, lon)
        assert a.route_source == "mat_nuoc"
        assert a.eta_minutes == pytest.approx(
            straight_m / 1000 * DETOUR / SPEED_KMH[TeamMode.CA_NO] * 60, abs=0.1
        )
        [route] = build_routes(plan, flood)
        assert route.coords == ((BASE[1], BASE[0]), (lon, 13.00))  # đoạn thẳng, không theo lưới đường
        assert route.length_m == round(straight_m)
        assert "ước lượng: khoảng cách thẳng × 1,4" in route.label_vi
        etas[lon] = a.eta_minutes
    assert etas[109.25] == pytest.approx(2 * etas[109.15], rel=0.01)  # gấp đôi quãng thẳng, gấp đôi thời gian
    assert router.calls == 0


def test_road_closure_changes_road_eta_not_boat():
    """T019, AC-F23-10: thêm vùng chặn cắt đường bộ ngắn nhất thì đội xe đổi giờ hoặc không tới được; ca nô thì không."""
    from cuunan.domain.enums import UnassignedReason

    def box(lon0, lat0, lon1, lat1):
        return [[lon0, lat0], [lon1, lat0], [lon1, lat1], [lon0, lat1], [lon0, lat0]]

    far = box(109.30, 13.20, 109.32, 13.22)  # lớp chặn có sẵn, không chạm đường nào
    ring = [  # bốn dải ngập khép kín quanh sự vụ, sự vụ ở phần khô bên trong
        box(109.12, 12.97, 109.13, 13.03),
        box(109.17, 12.97, 109.18, 13.03),
        box(109.12, 12.965, 109.18, 12.975),
        box(109.12, 13.025, 109.18, 13.035),
    ]
    inc = _p("P1", 13.00, 109.15)

    def order(team, *rings):
        plan, _ = _solve([inc], [team], _layer(*rings))
        return plan, (plan.assignments[0] if plan.assignments else None)

    before, after = order(_road(), far)[1], order(_road(), far, WALL)[1]
    assert before.route_source == after.route_source == "tranh_ngap"
    assert after.eta_minutes > before.eta_minutes + 1.0
    cut, none = order(_road(), far, *ring)
    assert none is None
    assert cut.unassigned_reasons[inc.incident_id] == UnassignedReason.KHONG_TOI_DUOC

    boats = [order(_boat(), *rings)[1].eta_minutes for rings in ((far,), (far, WALL), (far, *ring))]
    assert len(set(boats)) == 1


def test_routed_road_team_takes_one_stop_per_plan():
    a, b = _p("P1", 13.00, 109.15), _p("P1", 13.001, 109.151)
    plan, _ = _solve([a, b], [_road()], _layer(WALL))
    assert len(plan.assignments) == 1  # chặng nối tiếp giữa hai sự vụ chưa có tuyến tránh ngập
    assert len(plan.unassigned) == 1


def test_routes_deterministic_without_llm():
    from cuunan.dispatch.routes import build_routes

    incs = [_p("P1", 13.00, 109.15), _p("P2", 13.05, 109.13)]
    teams = [_road(), _road("xe-2", 12.95, 109.05), _boat()]
    layer = _layer(WALL, POCKET)
    one, f1 = _solve(incs, teams, layer)
    two, f2 = _solve(incs, teams, layer)

    def shape(plan, flood):
        hashes = {(r.incident_id, r.team_id): r.geometry_hash for r in build_routes(plan, flood)}
        orders = sorted((a.incident_id, a.team_id, a.eta_minutes, a.route_source) for a in plan.assignments)
        return plan.closures_snapshot, orders, hashes

    assert shape(one, f1) == shape(two, f2)


def test_field_input_location_routed_at_hamlet_resolution():
    """Tin thực địa đã định vị mức thôn: tuyến tới đúng tọa độ đã giải, độ phân giải giữ nguyên trên sự vụ."""
    from cuunan.dispatch.routes import build_routes
    from cuunan.domain.enums import LocationResolution
    from cuunan.geo.closures import crosses

    inc = _p("P1", 13.00, 109.15)
    inc.location = inc.location.model_copy(update={"resolution": LocationResolution.THON_TO})
    layer = _layer(WALL)
    plan, flood = _solve([inc], [_road()], layer)
    [route] = build_routes(plan, flood)
    assert route.coords[-1] == pytest.approx((109.15, 13.00), abs=0.003)  # nút lưới gần nhất
    assert not crosses(layer, [(lat, lon) for lon, lat in route.coords])
    assert inc.location.resolution == LocationResolution.THON_TO


def test_resolve_records_new_closures_snapshot():
    from cuunan.geo.closures import snapshot

    inc = _p("P1", 13.00, 109.15)
    old_layer, new_layer = _layer(WALL), _layer(WALL, POCKET)
    old, _ = _solve([inc], [_road()], old_layer)
    new, _ = _solve([inc], [_road()], new_layer)
    assert old.closures_snapshot == snapshot(old_layer) != new.closures_snapshot == snapshot(new_layer)
    assert new.assignments[0].access_point_only
    assert not old.assignments[0].access_point_only


def test_without_a_router_the_plan_is_the_gd0_estimate():
    from cuunan.dispatch import plan_dispatch
    from cuunan.dispatch.solver import MATRIX_NOTE

    plan = plan_dispatch([_p("P1", 13.00, 109.15)], [_road()], T0, flood=None)
    assert plan.closures_snapshot == MATRIX_NOTE
    assert all(a.route_ref is None and a.route_source == "uoc_luong" for a in plan.assignments)
