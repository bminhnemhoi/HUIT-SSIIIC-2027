"""Hồi quy: solver mặc định (ma trận đường chim bay) phải cho ĐÚNG từng byte kế hoạch như trước.

``fixtures/s1_dispatch_baseline.json`` đóng băng đầu vào solver (sự vụ + đội của S1 sau khi phát lại
bằng bộ quy tắc) cùng đầu ra của solver TRƯỚC khi tách ma trận thời gian ra ``cuunan.geo.matrix``.
Đóng băng đầu vào để kiểm thử không vỡ khi bước trích xuất/xếp mức thay đổi.
"""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any

import pytest

from cuunan.dispatch import plan_dispatch
from cuunan.dispatch.solver import _solve_greedy, eligible
from cuunan.domain.enums import IncidentState, LocationResolution, Priority, TeamStatus
from cuunan.domain.models import DispatchPlan, Incident, Location, Team, TriageDecision

BASELINE = json.loads((Path(__file__).parent / "fixtures" / "s1_dispatch_baseline.json").read_text("utf-8"))
NOW = datetime.fromisoformat(BASELINE["now"])


def _incident(row: dict[str, Any]) -> Incident:
    loc = (
        Location(
            lat=row["lat"], lon=row["lon"], resolution=LocationResolution(row["resolution"]), confidence=0.5
        )
        if row["lat"] is not None
        else Location()
    )
    inc = Incident(
        report_ids=[row["ref"]],
        state=IncidentState(row["state"]),
        location=loc,
        first_reported_at=NOW,
        last_update_at=NOW,
        people_count=row["people_count"],
    )
    if row["category"] is not None:
        cat = Priority(row["category"])
        inc.triage = TriageDecision(
            incident_id=inc.incident_id,
            urgency=row["urgency"],
            credibility=0.5,
            actionability=0.5,
            criteria={},
            category=cat,
            abstained=cat == Priority.CHO_NGUOI_DUYET,
            rule_hits=["R_TINH_MANG_X"] if cat == Priority.P1 else [],
            rationale_vi="x",
            evidence_ids=["e"],
            ruleset_version="r",
            model_version="m",
        )
    return inc


def s1_inputs() -> tuple[list[Incident], list[Team]]:
    return [_incident(r) for r in BASELINE["incidents"]], [Team(**t) for t in BASELINE["teams"]]


def dump(plan: DispatchPlan, incidents: list[Incident]) -> dict[str, Any]:
    ref = {i.incident_id: i.report_ids[0] for i in incidents}
    return {
        "solver": plan.solver,
        "solver_version": plan.solver_version,
        "closures_snapshot": plan.closures_snapshot,
        "assignments": [
            [ref[a.incident_id], a.team_id, a.mode.value, a.eta_minutes] for a in plan.assignments
        ],
        "unassigned": [ref[i] for i in plan.unassigned],
    }


@pytest.mark.parametrize("pool", ["all", "triaged"])
def test_default_plan_is_identical_to_pre_matrix_solver(pool):
    incidents, teams = s1_inputs()
    if pool == "triaged":
        incidents = [i for i in incidents if i.state == IncidentState.TRIAGED]
    plan = plan_dispatch(incidents, teams, NOW)
    assert dump(plan, incidents) == BASELINE["plans"][pool]


def test_greedy_fallback_is_identical_to_pre_matrix_solver():
    incidents, teams = s1_inputs()
    free = [t for t in teams if t.status == TeamStatus.SAN_SANG]
    plan = _solve_greedy(eligible(incidents), free, NOW)
    assert dump(plan, incidents) == BASELINE["plans"]["greedy_all"]
