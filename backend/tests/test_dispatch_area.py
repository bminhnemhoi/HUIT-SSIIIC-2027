"""F14 T007, T010, T011: điều động không giao đội cho sự vụ ngoài địa bàn hay ngoài tầm với, mỗi sự vụ chưa có đội có đúng
một lý do, và số người không bị cắt im lặng cho vừa sức chứa.

Lỗi đã thấy (rà soát GĐ0): tin ở Hà Nội vẫn được giao cho đội cách 941 km; sự vụ ngoài địa bàn không có lệnh mà cũng
không nằm trong danh sách chưa có đội; sự vụ 60 người được ghi như thể một chuyến xuồng 20 chỗ là đủ.
Mọi dữ liệu là tổng hợp.
"""

from __future__ import annotations

import pytest

from cuunan.config import Settings
from cuunan.dispatch import plan_dispatch, solver
from cuunan.dispatch.solver import DEFAULT_MAX_KM, UNASSIGNED_REASON_VI, _solve_greedy
from cuunan.domain.enums import LocationResolution, TeamMode, TeamStatus, UnassignedReason
from cuunan.domain.models import Assignment, DispatchPlan, Location
from cuunan.geo import haversine_m
from tests.conftest import T0
from tests.test_dispatch import TEAM, _inc

R = LocationResolution
U = UnassignedReason
HA_NOI = (21.0285, 105.8542)
# Trong tỉnh Đắk Lắk mới (vùng Buôn Ma Thuột) nhưng cách căn cứ ở ven biển Phú Yên cũ hơn 130 km.
BUON_MA_THUOT = (12.6667, 108.0378)
COAST_BOAT = TEAM  # ca nô, sức chứa 8, căn cứ 12.95, 109.27
INLAND_TEAM = TEAM.model_copy(
    update={"team_id": "doi-bmt", "mode": TeamMode.DUONG_BO, "lat": BUON_MA_THUOT[0], "lon": BUON_MA_THUOT[1]}
)


def _at(cat, lat, lon, *, in_area, people=3, urgency=None):
    i = _inc(cat, lat, lon, people=people, urgency=urgency)
    i.location = Location(lat=lat, lon=lon, resolution=R.TOA_DO, confidence=0.9, in_area=in_area)
    return i


def _km(plan: DispatchPlan, a: Assignment, teams, incidents) -> float:
    team = {t.team_id: t for t in teams}[a.team_id]
    inc = {i.incident_id: i for i in incidents}[a.incident_id]
    return haversine_m(team.lat, team.lon, inc.location.lat, inc.location.lon) / 1000.0


def _vroom_fails(monkeypatch):
    def boom(*_a, **_k):
        raise RuntimeError("VROOM lỗi giả lập")

    monkeypatch.setattr(solver, "_solve_vroom", boom)


# --- AC-F14-06, lớp 1: vùng hoạt động (F01, ``Location.in_area`` dựng từ OperatingArea)
@pytest.mark.parametrize("fallback", [False, True], ids=["vroom", "du-phong"])
def test_out_of_area_incident_never_assigned(monkeypatch, fallback):
    far = _at("P1", *HA_NOI, in_area=False)
    near = _at("P2", 12.93, 109.26, in_area=True)
    if fallback:
        _vroom_fails(monkeypatch)
    plan = plan_dispatch([far, near], [COAST_BOAT, INLAND_TEAM], T0)
    assert plan.solver == ("greedy" if fallback else "vroom")
    assert far.incident_id not in {a.incident_id for a in plan.assignments}
    assert near.incident_id in {a.incident_id for a in plan.assignments}  # sự vụ khác vẫn được đề xuất
    assert plan.unassigned == [far.incident_id]  # không bỏ tin: nằm trong danh sách chưa có đội
    assert plan.unassigned_reasons == {far.incident_id: U.NGOAI_DIA_BAN}
    assert UNASSIGNED_REASON_VI[U.NGOAI_DIA_BAN] == "ngoài địa bàn, cần kiểm lại vị trí"


# --- AC-F14-06, lớp 2: tầm với của đội xã (chặn được cả khi chưa biết vùng hoạt động)
@pytest.mark.parametrize("fallback", [False, True], ids=["vroom", "du-phong"])
def test_beyond_reach_incident_never_assigned(monkeypatch, fallback):
    ha_noi_unknown_area = _at("P1", *HA_NOI, in_area=None)  # vùng hoạt động chưa dựng được: in_area là None
    inland = _at("P1", *BUON_MA_THUOT, in_area=True)  # trong tỉnh, nhưng mọi căn cứ cách hơn 80 km
    if fallback:
        _vroom_fails(monkeypatch)
    plan = plan_dispatch([ha_noi_unknown_area, inland], [COAST_BOAT], T0)
    assert plan.assignments == []
    assert plan.unassigned == [ha_noi_unknown_area.incident_id, inland.incident_id]
    assert plan.unassigned_reasons == {
        ha_noi_unknown_area.incident_id: U.NGOAI_TAM_VOI,
        inland.incident_id: U.NGOAI_TAM_VOI,
    }
    assert UNASSIGNED_REASON_VI[U.NGOAI_TAM_VOI] == "ngoài tầm với của đội xã"
    assert DEFAULT_MAX_KM == 80.0  # [Mục tiêu] của AC-F14-06


@pytest.mark.parametrize("fallback", [False, True], ids=["vroom", "du-phong"])
def test_far_team_never_sent_even_when_the_near_one_is_full(monkeypatch, fallback):
    """Hai P1 ven biển, một ca nô ven biển đủ chỗ cho một nhà; đội thứ hai đóng ở Buôn Ma Thuột (~135 km). Đội xa không
    được đi thay: P1 thứ hai chưa có đội với lý do thiếu đội (đội trong tầm với đã nhận P1 kia)."""
    a = _at("P1", 12.89, 109.25, in_area=True, people=8)
    b = _at("P1", 12.90, 109.25, in_area=True, people=8)
    teams = [COAST_BOAT, INLAND_TEAM]
    if fallback:
        _vroom_fails(monkeypatch)
    plan = plan_dispatch([a, b], teams, T0)
    assert [x.team_id for x in plan.assignments] == [COAST_BOAT.team_id]
    assert all(_km(plan, x, teams, [a, b]) <= DEFAULT_MAX_KM for x in plan.assignments)
    [left] = plan.unassigned
    assert plan.unassigned_reasons == {left: U.THIEU_DOI}


def test_reach_threshold_comes_from_configuration(monkeypatch):
    inland = _at("P1", *BUON_MA_THUOT, in_area=True)
    assert plan_dispatch([inland], [COAST_BOAT], T0).unassigned_reasons == {
        inland.incident_id: U.NGOAI_TAM_VOI
    }
    wide = plan_dispatch([inland], [COAST_BOAT], T0, max_km=200.0)
    assert [x.incident_id for x in wide.assignments] == [inland.incident_id]
    assert wide.unassigned == []
    monkeypatch.setenv("CUUNAN_DISPATCH_MAX_KM", "150")
    assert Settings(_env_file=None).dispatch_max_km == 150.0  # type: ignore[call-arg]
    monkeypatch.delenv("CUUNAN_DISPATCH_MAX_KM")
    assert Settings(_env_file=None).dispatch_max_km == DEFAULT_MAX_KM  # type: ignore[call-arg]
    with pytest.raises(ValueError):
        Settings(_env_file=None, dispatch_max_km=0)  # type: ignore[call-arg]


# --- AC-F14-04: thiếu đội cho mọi P1 → chưa có đội, đúng một lý do mỗi sự vụ
def test_p1_without_team_listed_with_reason():
    p1s = [_at("P1", 12.89 + 0.005 * k, 109.25, in_area=True, people=8) for k in range(3)]
    p2 = _at("P2", 12.94, 109.27, in_area=True, people=2)
    plan = plan_dispatch([p2, *p1s], [COAST_BOAT], T0)  # một ca nô, sức chứa 8: chỉ chở được một nhà P1
    served = {a.incident_id for a in plan.assignments}
    assert len(served) == 1
    assert served <= {i.incident_id for i in p1s}
    assert set(plan.unassigned) == {i.incident_id for i in [p2, *p1s]} - served
    assert set(plan.unassigned_reasons) == set(plan.unassigned)  # khóa trùng đúng tập chưa có đội
    assert set(plan.unassigned_reasons.values()) == {U.THIEU_DOI}
    assert not served & set(plan.unassigned)

    busy = COAST_BOAT.model_copy(update={"status": TeamStatus.DANG_LAM_NHIEM_VU})
    none_free = plan_dispatch(p1s, [busy], T0)  # không đội nào sẵn sàng: mọi sự vụ "thiếu đội"
    assert none_free.assignments == []
    assert none_free.unassigned_reasons == {i.incident_id: U.THIEU_DOI for i in p1s}
    assert plan_dispatch(p1s, [], T0).unassigned_reasons == {i.incident_id: U.THIEU_DOI for i in p1s}


def test_plan_rejects_missing_or_extra_reasons():
    with pytest.raises(ValueError, match="lý do"):
        DispatchPlan(solver="vroom", solver_version="x", assignments=[], unassigned=["inc-1"], created_at=T0)
    with pytest.raises(ValueError, match="lý do"):
        DispatchPlan(
            solver="vroom",
            solver_version="x",
            assignments=[],
            unassigned=[],
            unassigned_reasons={"inc-1": U.THIEU_DOI},
            created_at=T0,
        )
    with pytest.raises(ValueError, match="vừa có lệnh vừa chưa có đội"):
        DispatchPlan(
            solver="vroom",
            solver_version="x",
            assignments=[Assignment(incident_id="inc-1", team_id="t1", mode=TeamMode.CA_NO, eta_minutes=5)],
            unassigned=["inc-1"],
            unassigned_reasons={"inc-1": U.THIEU_DOI},
            created_at=T0,
        )


# --- AC-F14-10: 60 người, đội lớn nhất chở 20: ghi đủ số người và cảnh báo, không cắt
@pytest.mark.parametrize("fallback", [False, True], ids=["vroom", "du-phong"])
def test_over_capacity_flagged_not_truncated(monkeypatch, fallback):
    big = _at("P1", 12.89, 109.25, in_area=True, people=60)
    small = _at("P2", 12.93, 109.26, in_area=True, people=3)
    truck = COAST_BOAT.model_copy(update={"team_id": "doi-xe-20", "mode": TeamMode.DUONG_BO, "capacity": 20})
    # Ca nô đóng xa hơn xe: cả bộ giải lẫn phương án dự phòng giao xe cho nhà 60 người.
    boat = COAST_BOAT.model_copy(update={"lat": 13.08})
    if fallback:
        _vroom_fails(monkeypatch)
    plan = plan_dispatch([big, small], [truck, boat], T0)
    by_incident = {a.incident_id: a for a in plan.assignments}
    order = by_incident[big.incident_id]
    assert order.team_id == truck.team_id
    assert order.people_total == 60
    assert order.capacity_warning == "cần nhiều chuyến hoặc nhiều đội: 60 người, đội chở 20"
    fits = by_incident[small.incident_id]
    assert fits.people_total == 3
    assert fits.capacity_warning is None


@pytest.mark.parametrize("fallback", [False, True], ids=["vroom", "du-phong"])
def test_far_big_team_does_not_block_near_small_team(monkeypatch, fallback):
    """Số người đưa vào bộ giải được kẹp theo đội TRONG TẦM VỚI của sự vụ, không theo đội lớn nhất cả danh sách. Đội xe
    20 chỗ đóng ở Buôn Ma Thuột (~135 km, quá tầm với) không được làm P1 20 người thành bài toán vô nghiệm với ca nô 8
    chỗ ven biển: ca nô vẫn nhận lệnh kèm cảnh báo, như khi không có đội xa."""
    p1 = _at("P1", 12.89, 109.25, in_area=True, people=20)
    far_big = INLAND_TEAM.model_copy(update={"capacity": 20})
    if fallback:
        _vroom_fails(monkeypatch)
    plan = plan_dispatch([p1], [COAST_BOAT, far_big], T0)
    alone = plan_dispatch([p1], [COAST_BOAT], T0)
    assert plan.solver == alone.solver == ("greedy" if fallback else "vroom")
    [order] = plan.assignments
    assert order.team_id == COAST_BOAT.team_id
    assert order.people_total == 20
    assert order.capacity_warning == "cần nhiều chuyến hoặc nhiều đội: 20 người, đội chở 8"
    assert plan.unassigned == []
    assert plan.unassigned_reasons == {}
    assert [a.model_dump() for a in plan.assignments] == [a.model_dump() for a in alone.assignments]


def test_unknown_head_count_is_not_invented():
    unknown = _at("P1", 12.89, 109.25, in_area=True)
    unknown.people_count = None
    [order] = plan_dispatch([unknown], [COAST_BOAT], T0).assignments
    assert order.people_total is None
    assert order.capacity_warning is None


def test_greedy_called_directly_keeps_its_contract():
    """``_solve_greedy`` gọi thẳng (không qua bước sàng lọc) vẫn ra phương án hợp lệ, có lý do cho sự vụ chưa có đội."""
    incs = [_at("P1", 12.89, 109.25, in_area=True), _at("P1", 12.90, 109.25, in_area=True)]
    plan = _solve_greedy(incs, [COAST_BOAT], T0)
    assert len(plan.assignments) == 1
    assert plan.unassigned_reasons == dict.fromkeys(plan.unassigned, U.THIEU_DOI)


def test_center_reads_the_reach_threshold_from_settings(settings, clock):
    """Bước đề xuất dùng ngưỡng của cấu hình: ngưỡng 1 km thì P1 ở Hòa Thịnh (đội gần nhất ~8 km) không được giao đội,
    ở lại hàng chờ với lý do "ngoài tầm với", và cảnh báo cho bàn trực nói lý do đó."""
    from cuunan.domain.enums import Channel, IncidentState
    from cuunan.service import CommandCenter
    from tests.test_center_flow import MSG_A

    center = CommandCenter(
        settings.model_copy(update={"dispatch_max_km": 1.0}), use_configured_client=False, clock=clock
    )
    iid = center.ingest(MSG_A, Channel.ZALO).incident_id
    plan = center.propose_dispatch()
    assert plan["assignments"] == []
    assert plan["unassigned_reasons"] == {iid: "NGOAI_TAM_VOI"}
    assert center.incident(iid).state == IncidentState.TRIAGED
    [alert] = [e for e in center.ledger.for_incident(iid) if e.action == "ALERT:P1_KHONG_DU_DOI"]
    assert alert.payload["unassigned_reason"] == "NGOAI_TAM_VOI"
    [sse] = [
        ev.data
        for ev in center.store.events_since(0)
        if ev.kind == "alert" and ev.data.get("incident_id") == iid
    ]
    assert sse["message_vi"].endswith("Lý do: ngoài tầm với của đội xã.")
