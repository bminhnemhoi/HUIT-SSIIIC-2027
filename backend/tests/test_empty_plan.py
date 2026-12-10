"""Hợp đồng C7: phương án không có lệnh nào là trạng thái kết thúc ``KHONG_CO_LENH``, không chờ ai duyệt.

Trước đây phương án 0 phân công nằm mãi ở ``DE_XUAT``: không vào luồng chờ duyệt, duyệt thì nhận 409, và bản web
liệt kê nó như "chờ chỉ huy duyệt" mà không có nút nào, đẩy phương án mới xuống dưới. Nay nó được lưu thẳng ở
``KHONG_CO_LENH``; nhật ký vẫn ghi ``PLAN:DE_XUAT`` y như cũ (dấu vết kiểm toán không đổi) kèm danh sách chưa có đội
và cảnh báo P1.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from cuunan.api import main as api
from cuunan.domain.enums import Channel, IncidentState, Priority, TeamMode
from cuunan.domain.models import Assignment, DispatchPlan
from cuunan.service import CommandCenter, PlanDecision
from tests.conftest import FLOOD, T0, TEAMS
from tests.test_center_flow import MSG_A
from tests.test_p1_no_team import SECOND_P1

S = IncidentState
CHI_HUY = {"X-Actor-Id": "chi-huy-a", "X-Actor-Role": "chi_huy"}
DOI = {"X-Actor-Id": "doi-c", "X-Actor-Role": "doi_truong"}


@pytest.fixture
def data_dir(tmp_path: Path) -> Path:
    """Chỉ một đội: phương án đầu đã duyệt là dùng hết mọi đội."""
    ref = tmp_path / "data" / "reference"
    ref.mkdir(parents=True)
    (ref / "teams.json").write_text(json.dumps(TEAMS[:1], ensure_ascii=False), encoding="utf-8")
    (ref / "flood_zones.geojson").write_text(json.dumps(FLOOD), encoding="utf-8")
    return tmp_path / "data"


def _use_every_team(center: CommandCenter, commander) -> str:  # type: ignore[no-untyped-def]
    a = center.ingest(MSG_A, Channel.ZALO)
    plan = center.propose_dispatch(commander)
    assert plan["status"] == "DE_XUAT"
    center.decide_plan(plan["plan_id"], PlanDecision(approve=[a.incident_id]), commander)
    assert center.incident(a.incident_id).state == S.ASSIGNED
    return a.incident_id


def test_proposal_without_any_assignment_is_stored_as_no_order(center, clock, commander):
    first = _use_every_team(center, commander)
    clock.advance(minutes=5)
    b = center.ingest(SECOND_P1, Channel.ZALO)
    assert b.priority == Priority.P1.value
    assert not b.merged
    before = len(list(center.ledger))

    plan = center.propose_dispatch(commander)
    assert plan["assignments"] == []
    assert plan["unassigned"] == [b.incident_id]
    assert plan["status"] == "KHONG_CO_LENH"
    assert plan["approver_id"] is None  # không ai duyệt: không có lệnh nào để duyệt
    assert center.store.plans[plan["plan_id"]].status == "KHONG_CO_LENH"
    assert center.incident(b.incident_id).state == S.TRIAGED  # vẫn ở hàng chờ cho lần đề xuất sau

    # Nhật ký giữ đúng dấu vết như trước: một dòng PLAN:DE_XUAT và một cảnh báo P1, không dòng nào khác.
    added = list(center.ledger)[before:]
    assert [e.action for e in added] == ["PLAN:DE_XUAT", "ALERT:P1_KHONG_DU_DOI"]
    assert added[0].payload["plan_id"] == plan["plan_id"]
    assert added[0].payload["assignments"] == []
    assert added[0].payload["unassigned"] == [b.incident_id]
    assert added[1].incident_id == b.incident_id
    assert added[1].payload["plan_id"] == plan["plan_id"]

    events = [ev for ev in center.store.events_since(0) if ev.data.get("plan_id") == plan["plan_id"]]
    proposed = [ev.data for ev in events if ev.kind == "plan.proposed"]
    assert len(proposed) == 1
    assert proposed[0]["status"] == "KHONG_CO_LENH"
    assert proposed[0]["unassigned"] == [b.incident_id]
    alerts = [ev.data for ev in events if ev.kind == "alert"]
    assert [a["kind"] for a in alerts] == ["P1_KHONG_DU_DOI"]
    assert not [ev for ev in events if ev.kind == "plan.decided"]

    with pytest.raises(ValueError, match="không còn chờ duyệt"):
        center.decide_plan(plan["plan_id"], PlanDecision(approve=[b.incident_id]), commander)
    assert center.store.plans[plan["plan_id"]].status == "KHONG_CO_LENH"
    assert center.incident(first).state == S.ASSIGNED
    assert center.ledger.verify()


def test_a_later_proposal_works_normally_once_a_team_frees_up(center, clock, commander, team_lead):
    first = _use_every_team(center, commander)
    team = center.incident(first).assigned_team_id
    assert team is not None
    clock.advance(minutes=5)
    b = center.ingest(SECOND_P1, Channel.ZALO)
    empty = center.propose_dispatch(commander)
    assert empty["status"] == "KHONG_CO_LENH"

    center.team_update(team, first, "nhan", team_lead)
    center.team_update(team, first, "da_an_toan", team_lead)
    plan = center.propose_dispatch(commander)
    assert plan["status"] == "DE_XUAT"
    assert [x["incident_id"] for x in plan["assignments"]] == [b.incident_id]
    decided = center.decide_plan(plan["plan_id"], PlanDecision(approve=[b.incident_id]), commander)
    assert decided["status"] == "DA_DUYET"
    assert center.incident(b.incident_id).state == S.ASSIGNED
    assert center.store.plans[empty["plan_id"]].status == "KHONG_CO_LENH"  # trạng thái kết thúc, không đổi
    assert center.ledger.verify()


def test_api_answers_409_in_vietnamese_for_a_no_order_plan(settings, monkeypatch):
    monkeypatch.setattr(api, "get_settings", lambda: settings)
    with TestClient(api.app) as client:
        a = client.post("/api/messages", json={"text": MSG_A}).json()["incident_id"]
        plan = client.post("/api/dispatch/propose", headers=CHI_HUY).json()
        r = client.post(f"/api/dispatch/{plan['plan_id']}/decision", json={"approve": [a]}, headers=CHI_HUY)
        assert r.json()["status"] == "DA_DUYET"
        b = client.post("/api/messages", json={"text": SECOND_P1}).json()["incident_id"]
        empty = client.post("/api/dispatch/propose", headers=CHI_HUY).json()
        assert empty["status"] == "KHONG_CO_LENH"
        listed = {p["plan_id"]: p["status"] for p in client.get("/api/dispatch/plans").json()}
        assert listed[empty["plan_id"]] == "KHONG_CO_LENH"
        r = client.post(f"/api/dispatch/{empty['plan_id']}/decision", json={"approve": [b]}, headers=CHI_HUY)
        assert r.status_code == 409
        assert r.json()["detail"] == "kế hoạch không còn chờ duyệt"


def test_no_order_plan_needs_no_approver_and_cannot_carry_assignments():
    plan = DispatchPlan(
        solver="greedy", solver_version="none", assignments=[], status="KHONG_CO_LENH", created_at=T0
    )
    assert plan.approver_id is None
    with pytest.raises(ValueError, match="KHONG_CO_LENH không được có phân công"):
        DispatchPlan(
            solver="greedy",
            solver_version="none",
            assignments=[
                Assignment(incident_id="inc-1", team_id="doi-ca-no-1", mode=TeamMode.CA_NO, eta_minutes=5)
            ],
            status="KHONG_CO_LENH",
            created_at=T0,
        )
