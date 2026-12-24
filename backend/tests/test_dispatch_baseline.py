"""Hồi quy: phương án của bộ giải trên đầu vào S1 đóng băng không được đổi khi không ai định đổi.

``fixtures/s1_dispatch_baseline.json`` đóng băng đầu vào solver (sự vụ + đội của S1 sau khi phát lại
bằng bộ quy tắc) cùng đầu ra của solver trên ``feat/khung-du-an`` tại f93f1bf, ngay TRƯỚC khi gộp #16 (sinh lại ngày
18/12/2026; bản #16 đóng băng ở f79e2cc, trước bộ giải theo tầng của F14). Ngày 24/12/2026 hai phương án "all" và
"triaged" sinh lại vì mục tiêu đổi sang giờ tới nơi (F14 ``research.md`` quyết định 6); "greedy_all" giữ nguyên. Sự vụ mang
mã cố định: S1 có nhiều phương án bằng nhau ở mọi dòng trừ dòng hòa theo mã, nên mã ngẫu nhiên làm kiểm thử lúc xanh lúc đỏ. Đóng băng
đầu vào để kiểm thử không vỡ khi bước trích xuất/xếp mức thay đổi. Ma trận Goong đi vào bộ giải dưới dạng ``PrefetchedMatrix`` lấy sẵn ngoài khóa kho.
"""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any

import pytest

from cuunan.dispatch import plan_dispatch
from cuunan.dispatch.solver import _queued, _solve_greedy, matrix_request
from cuunan.domain.enums import IncidentState, LocationResolution, Priority, TeamMode, TeamStatus
from cuunan.domain.models import DispatchPlan, Incident, Location, Team, TriageDecision
from cuunan.geo.matrix import (
    ModeResult,
    PrefetchedMatrix,
    closures_text,
    fallback_note,
    matrix_needs,
    point_key,
    travel_s,
)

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
        incident_id=f"inc-{row['ref']}",  # mã cố định: hai phương án hòa thì chọn theo mã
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
def test_default_plan_is_identical_to_frozen_plan(pool):
    incidents, teams = s1_inputs()
    if pool == "triaged":
        incidents = [i for i in incidents if i.state == IncidentState.TRIAGED]
    plan = plan_dispatch(incidents, teams, NOW)
    assert dump(plan, incidents) == BASELINE["plans"][pool]


def test_greedy_fallback_is_identical_to_pre_matrix_solver():
    incidents, teams = s1_inputs()
    free = [t for t in teams if t.status == TeamStatus.SAN_SANG]
    plan = _solve_greedy(_queued(incidents), free, NOW)
    assert dump(plan, incidents) == BASELINE["plans"]["greedy_all"]


def _goong_like(incidents: list[Incident], teams: list[Team], drop: int = 0) -> PrefetchedMatrix:
    """Ma trận "Goong" cho đội đường bộ mà mỗi ô bằng đúng ước lượng đường chim bay; ``drop`` ô cuối bị thiếu."""
    req = matrix_request(incidents, teams)
    assert req is not None
    rows, cols = req.needs[TeamMode.DUONG_BO]
    keys = [point_key(p) for p in req.points]
    pairs = sorted({(keys[i], keys[j]) for i in rows for j in cols if keys[i] != keys[j]})
    at = {point_key(p): p for p in req.points}
    table: dict = {(a, b): travel_s(at[a], at[b], TeamMode.DUONG_BO) for a, b in pairs[: len(pairs) - drop]}
    return PrefetchedMatrix({TeamMode.DUONG_BO: ModeResult([], "Goong car (live)", table, live_calls=1)})


def test_goong_matrix_equal_to_estimate_gives_same_plan_with_readable_per_mode_note():
    incidents, teams = s1_inputs()
    plan = plan_dispatch(incidents, teams, NOW, matrix=_goong_like(incidents, teams))
    got, want = dump(plan, incidents), BASELINE["plans"]["all"]
    assert got["assignments"] == want["assignments"]
    assert got["unassigned"] == want["unassigned"]
    assert plan.closures_snapshot == (
        "duong_bo: Goong car (live) · ca_no: ước lượng đường chim bay ×1,4 ở 12 km/h · chưa tính vùng ngập"
    )
    assert plan.travel_time_source == "goong-ma-tran:duong_bo+uoc-luong-duong-chim-bay-x1.4"


def test_failed_fetch_falls_back_per_mode_with_reason():
    incidents, teams = s1_inputs()
    failed = PrefetchedMatrix(
        {TeamMode.DUONG_BO: ModeResult([], fallback_note(TeamMode.DUONG_BO, "nguồn ma trận lỗi"), None)}
    )
    plan = plan_dispatch(incidents, teams, NOW, matrix=failed)
    got, want = dump(plan, incidents), BASELINE["plans"]["all"]
    assert got["assignments"] == want["assignments"]  # rơi về ước lượng, kế hoạch như mặc định
    assert plan.closures_snapshot.count("không dùng Goong: nguồn ma trận lỗi") == 1
    assert plan.travel_time_source == "uoc-luong-duong-chim-bay-x1.4"  # không ghi "goong" cho số ước lượng


def test_matrix_missing_a_cell_drops_the_whole_mode():
    """Sự vụ tới sau lúc lấy ma trận: thiếu dù một ô thì cả phương tiện dùng ước lượng (không trộn hai nguồn)."""
    incidents, teams = s1_inputs()
    plan = plan_dispatch(incidents, teams, NOW, matrix=_goong_like(incidents, teams, drop=1))
    assert dump(plan, incidents)["assignments"] == BASELINE["plans"]["all"]["assignments"]
    assert "duong_bo: " + fallback_note(TeamMode.DUONG_BO, "danh sách điểm đổi trong lúc lấy ma trận") in (
        plan.closures_snapshot
    )
    assert not plan.travel_time_source.startswith("goong")


def test_goong_minutes_drive_the_road_teams():
    """Ô Goong khác ước lượng thì ETA của lệnh đường bộ theo Goong (bộ giải đọc thật, không chỉ ghi nhãn)."""
    incidents, teams = s1_inputs()
    pre = _goong_like(incidents, teams)
    table = pre.results[TeamMode.DUONG_BO].table
    assert table is not None
    for pair in table:
        table[pair] = 60  # mọi chặng đường bộ đúng 1 phút
    plan = plan_dispatch(incidents, teams, NOW, matrix=pre)
    road = [a for a in plan.assignments if a.mode == TeamMode.DUONG_BO]
    assert road
    assert min(a.eta_minutes for a in road) == 1.0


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


def test_solver_and_goong_matrix_share_speed_and_detour():
    """Hai nơi giữ tốc độ và hệ số đường vòng (solver dùng khi không có ma trận; geo.matrix dùng khi Goong thiếu một
    phương tiện). Lệch nhau thì phương án trộn hai nguồn sẽ xếp ETA không nhất quán; web cũng đọc hằng số ở solver.py."""
    from cuunan.dispatch import solver
    from cuunan.geo import matrix

    assert matrix.SPEED_KMH == solver.SPEED_KMH
    assert matrix.DETOUR == solver.DETOUR
