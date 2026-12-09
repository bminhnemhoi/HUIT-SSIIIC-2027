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
from cuunan.domain.enums import IncidentState, LocationResolution, Priority, TeamMode, TeamStatus
from cuunan.domain.models import DispatchPlan, Incident, Location, Team, TriageDecision
from cuunan.geo.matrix import HaversineMatrix, closures_text, matrix_needs, travel_s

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


def test_explicit_haversine_matrix_gives_same_plan_with_readable_per_mode_note():
    incidents, teams = s1_inputs()
    plan = plan_dispatch(incidents, teams, NOW, matrix=HaversineMatrix())
    got, want = dump(plan, incidents), BASELINE["plans"]["all"]
    assert got["assignments"] == want["assignments"]
    assert got["unassigned"] == want["unassigned"]
    assert plan.closures_snapshot == (
        "duong_bo: ước lượng đường chim bay ×1,4 ở 20 km/h"
        " · ca_no: ước lượng đường chim bay ×1,4 ở 12 km/h"
        " · chưa tính vùng ngập"
    )


class _Broken:
    def durations_s(self, points, mode, *, rows=None, cols=None):
        if mode == TeamMode.DUONG_BO:
            raise RuntimeError("nguồn hỏng")
        return [[0] * (len(points) - 1)], "sai kích thước"


def test_broken_matrix_source_falls_back_to_haversine_per_mode():
    incidents, teams = s1_inputs()
    plan = plan_dispatch(incidents, teams, NOW, matrix=_Broken())
    got, want = dump(plan, incidents), BASELINE["plans"]["all"]
    assert got["assignments"] == want["assignments"]  # cả hai phương tiện rơi về đường chim bay
    assert plan.closures_snapshot.count("không dùng Goong: nguồn ma trận lỗi") == 2


def test_matrix_needs_lists_only_cells_the_solver_reads():
    modes = [TeamMode.CA_NO, TeamMode.DUONG_BO, TeamMode.CA_NO]
    needs = matrix_needs(modes, 2)
    assert needs == {
        TeamMode.DUONG_BO: ([1, 3, 4], [3, 4]),
        TeamMode.CA_NO: ([0, 2, 3, 4], [3, 4]),
    }
    assert list(needs) == [TeamMode.DUONG_BO, TeamMode.CA_NO]  # thứ tự cố định theo TeamMode


def test_closures_text_order_and_separator():
    text = closures_text({TeamMode.DI_BO: "b", TeamMode.DUONG_BO: "a"})
    assert text == "duong_bo: a · di_bo: b · chưa tính vùng ngập"
    assert travel_s((12.9, 109.2), (12.9, 109.2), TeamMode.DUONG_BO) == 0
