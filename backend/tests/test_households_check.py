"""F38 US3: "đi kiểm tra" một hộ tạo sự vụ kiểm tra qua máy trạng thái và cổng duyệt (contracts/check-incident.md).

AC-F38-03, AC-F38-11, AC-F38-12, AC-F38-13, AC-F38-28. Hộ là tổng hợp; vùng ngập của đồ gá: vĩ 12.86–12.92, kinh
109.22–109.30.
"""

from __future__ import annotations

from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from cuunan.api import main as api
from cuunan.domain.enums import ActorKind, Channel, IncidentState, LocationResolution, Priority, Role
from cuunan.domain.households import HouseholdState, StatusSource
from cuunan.domain.state_machine import Actor
from cuunan.geo.precision import PRECISE_MAX_M, is_precise
from cuunan.service import PlanDecision, ReviewDecision
from cuunan.service.center import RoleDeniedError
from tests.test_api import TRUC
from tests.test_household_review import hh

S = HouseholdState
TRUC_ACTOR = Actor(ActorKind.HUMAN, "truc-xa-b", Role.TRUC_XA)
BED = {"cannot_self_move": True, "single_storey": True, "vulnerable": ["nam_liet", "nguoi_gia"], "members": 2}


@pytest.fixture
def client(settings, monkeypatch) -> Iterator[TestClient]:
    monkeypatch.setattr(api, "get_settings", lambda: settings)
    with TestClient(api.app) as c:
        yield c


def _lost(center, hid: str = "H-0001", **kw):
    svc = center.households
    svc.load([hh(hid, **{**BED, **kw})])
    svc.record_status(hid, S.MAT_LIEN_LAC, StatusSource.CAN_BO, "truc-xa", center.now())
    return svc


def _moves(center, iid) -> list[str]:
    return [e.action for e in center.ledger.for_incident(iid) if e.action.startswith("STATE:")]


def test_check_incident_goes_through_gates(client):
    center = api.app.state.center
    _lost(center)
    r = client.post("/api/households/H-0001/check", headers=TRUC, json={"note": "gọi không được"})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["created"] is True
    iid = body["incident_id"]
    inc = center.incident(iid)
    # Đi qua đúng các bước của máy trạng thái, mỗi bước một bản ghi, rồi bộ quy tắc xếp mức
    assert _moves(center, iid)[:3] == [
        "STATE:RECEIVED->NORMALISED",
        "STATE:NORMALISED->CLUSTERED",
        "STATE:CLUSTERED->UNCONFIRMED",
    ]
    assert inc.state in {IncidentState.TRIAGED, IncidentState.REVIEW}
    assert inc.triage is not None
    (req,) = [e for e in center.ledger if e.action == "HOUSEHOLD:CHECK_REQUESTED"]
    assert req.payload["target"] == "H-0001"
    assert req.payload["incident_id"] == iid
    assert req.actor_id == "truc-b"
    # Không lệnh điều đội nào trước khi người chỉ huy duyệt; không tin nào gửi người dân
    assert inc.assigned_team_id is None
    assert all(p.status != "DA_DUYET" for p in center.store.plans.values())
    assert center.store.outbox == []
    # Hộ sang "cần hỗ trợ" gắn sự vụ này; dòng rà soát của hộ biến mất
    assert center.households.current_state("H-0001") == S.CAN_HO_TRO
    assert center.households.history("H-0001")[-1].incident_id == iid
    assert center.households.review_queue() == []
    # Vai không phải bàn trực thì 403
    assert (
        client.post(
            "/api/households/H-0001/check", headers={"X-Actor-Id": "d", "X-Actor-Role": "doi_truong"}
        ).status_code
        == 403
    )


def test_check_incident_priority_from_rules(center):
    _lost(center)
    iid, created = center.create_check_incident("H-0001", TRUC_ACTOR)
    assert created
    inc = center.incident(iid)
    assert inc.triage is not None
    assert inc.triage.category == Priority.P1
    assert "R_TINH_MANG_MAT_LIEN_LAC_VUNG_NGAP" in inc.triage.rule_hits
    # Nhãn "kiểm tra hộ" và trỏ về hộ
    view = center.incident_detail(iid, TRUC_ACTOR.actor_id)
    assert view["household_check"] == {"household_id": "H-0001", "label_vi": "Kiểm tra hộ"}
    (row,) = [
        r for r in center.queue(TRUC_ACTOR.actor_id) if r["incident_id"] == iid
    ]  # nhãn có cả trên hàng đợi
    assert row["household_check"] == {"household_id": "H-0001", "label_vi": "Kiểm tra hộ"}
    (link,) = center.households.links_for(iid)
    assert (link.household_id, link.method, link.active) == ("H-0001", "kiem_tra", True)
    # Kênh riêng cho sự vụ mở từ rà soát hộ (F38 T022, Q3 Vai A duyệt 22/12/2026), không mượn kênh tổng đài
    assert [r.channel for r in inc.requests] == [Channel.RA_SOAT]


def test_second_check_reuses_open_incident(center, commander):
    _lost(center)
    first, created = center.create_check_incident("H-0001", TRUC_ACTOR)
    assert created
    again, created_again = center.create_check_incident("H-0001", commander)
    assert (again, created_again) == (first, False)
    assert len(center.store.incidents) == 1
    assert len([e for e in center.ledger if e.action == "HOUSEHOLD:CHECK_REQUESTED"]) == 1
    with pytest.raises(RoleDeniedError):
        center.create_check_incident("H-0001", Actor(ActorKind.HUMAN, "doi-c", Role.DOI_TRUONG))


def _assigned_check(center, commander):
    _lost(center)
    iid, _ = center.create_check_incident("H-0001", TRUC_ACTOR)
    if center.incident(iid).state == IncidentState.REVIEW:
        center.review(iid, _approve(), commander)
    plan = center.propose_dispatch()
    center.decide_plan(plan["plan_id"], PlanDecision(approve=[iid]), commander)
    inc = center.incident(iid)
    assert inc.state == IncidentState.ASSIGNED
    return iid, inc.assigned_team_id


def _approve():
    return ReviewDecision(action="giu_muc", reason="đã gọi tổ trưởng, cần đi kiểm tra")


def test_check_resolution_updates_household(center, commander, team_lead):
    iid, team = _assigned_check(center, commander)
    center.team_update(team, iid, "nhan", team_lead)
    center.team_update(team, iid, "khong_tiep_can", team_lead, "nước chảy xiết")
    assert center.incident(iid).state == IncidentState.TRIAGED  # sự vụ về hàng đợi
    assert center.households.current_state("H-0001") == S.CAN_HO_TRO  # hộ giữ "cần hỗ trợ"

    plan = center.propose_dispatch()
    center.decide_plan(plan["plan_id"], PlanDecision(approve=[iid]), commander)
    team = center.incident(iid).assigned_team_id
    center.team_update(team, iid, "nhan", team_lead)
    center.team_update(team, iid, "da_an_toan", team_lead)
    last = center.households.history("H-0001")[-1]
    assert (last.state, last.source, last.incident_id) == (S.DA_KIEM_TRA, StatusSource.DOI_DANH_DAU, iid)


def test_close_after_card_mark_adds_no_second_event(center, commander, team_lead):
    iid, team = _assigned_check(center, commander)
    center.team_update(team, iid, "nhan", team_lead)
    center.households.mark_checked_by_team("H-0001", iid, team, team_lead)  # nút "Đã kiểm tra" trên thẻ (F15)
    marks = len([e for e in center.ledger if e.action == "HOUSEHOLD:STATUS"])
    center.team_update(team, iid, "da_an_toan", team_lead)
    assert len([e for e in center.ledger if e.action == "HOUSEHOLD:STATUS"]) == marks
    last = center.households.history("H-0001")[-1]
    assert (last.state, last.source, last.incident_id) == (S.DA_KIEM_TRA, StatusSource.DOI_DANH_DAU, iid)


def test_survey_cell_creates_area_check(client):
    """AC-F38-19: khảo sát một vùng im lặng tạo sự vụ kiểm tra ở tâm ô, độ phân giải cấp vùng, qua cùng cổng như AC-F38-03."""
    from cuunan.geo.grid import cell_center, cell_id, cell_of

    center = api.app.state.center
    cell = cell_of(12.8800, 109.2500)
    center.silence.load_cells({cell_id(cell): 35}, source="tong_hop")
    r = client.post(
        f"/api/silence-cells/{cell_id(cell)}/check", headers=TRUC, json={"note": "cả xóm chưa ai báo"}
    )
    assert r.status_code == 200, r.text
    assert r.json()["created"] is True
    iid = r.json()["incident_id"]
    inc = center.incident(iid)
    assert _moves(center, iid)[:3] == [
        "STATE:RECEIVED->NORMALISED",
        "STATE:NORMALISED->CLUSTERED",
        "STATE:CLUSTERED->UNCONFIRMED",
    ]
    assert inc.triage is not None
    lat, lon = cell_center(cell)
    assert (round(inc.location.lat, 6), round(inc.location.lon, 6)) == (round(lat, 6), round(lon, 6))
    # Q7 (Vai A duyệt 22/12/2026): cấp thôn/tổ với bán kính nửa đường chéo ô 200 m, không thêm mức "vùng"
    assert (inc.location.resolution.value, inc.location.uncertainty_m) == ("thon_to", 142.0)
    assert [r.channel for r in inc.requests] == [Channel.RA_SOAT]
    (req,) = [e for e in center.ledger if e.action == "HOUSEHOLD:CHECK_REQUESTED"]
    assert req.payload["target"] == cell_id(cell)
    assert center.store.outbox == []
    (row,) = [x for x in center.queue("truc-b") if x["incident_id"] == iid]
    assert row["area_check"] == {"cell_id": cell_id(cell), "label_vi": "Khảo sát vùng"}
    again = client.post(f"/api/silence-cells/{cell_id(cell)}/check", headers=TRUC, json={"note": "bấm lại"})
    assert again.json() == {"incident_id": iid, "created": False}
    assert client.post("/api/silence-cells/g200:1:1/check", headers=TRUC, json={}).status_code == 404


def test_review_row_points_to_open_check(center):
    """Hộ có sự vụ kiểm tra đang mở rồi tổ trưởng báo mất liên lạc: dòng rà soát trỏ sự vụ đó, không mời tạo sự vụ mới."""
    _lost(center)
    iid, _ = center.create_check_incident("H-0001", TRUC_ACTOR)
    center.households.write_status(
        "H-0001", S.MAT_LIEN_LAC, StatusSource.TO_TRUONG, TRUC_ACTOR, "tổ trưởng gọi không được"
    )
    (row,) = center.households.review_queue()
    assert row.open_check_incident_id == iid


@pytest.mark.parametrize(
    ("known", "resolution", "metres", "exact"),
    [("nha", LocationResolution.SO_NHA, 30.0, True), ("thon", LocationResolution.THON_TO, 1000.0, False)],
)
def test_check_incident_keeps_how_well_the_home_is_known(client, known, resolution, metres, exact):
    """F08 AC-F08-18: hộ mà sổ chỉ ghi tới thôn không được mang "số nhà, sai số 30 m" dù có tọa độ.

    Bước gộp tin, bằng chứng vùng ngập và vòng tròn CAP đều hỏi bán kính này (``geo/precision.py``).
    """
    center = api.app.state.center
    _lost(center, location_resolution=known)
    iid, _ = center.create_check_incident("H-0001", TRUC_ACTOR)
    loc = center.incident(iid).location
    assert (loc.resolution, loc.uncertainty_m) == (resolution, metres)
    assert is_precise(loc, PRECISE_MAX_M) is exact
