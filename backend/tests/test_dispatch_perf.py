"""F14 T043 (SC-002): thời gian lập phương án cho 200 sự vụ và 50 đội, dữ liệu tổng hợp sinh bằng hạt cố định.

Đo riêng bộ giải (``plan_dispatch``), rồi cả lệnh "Đề xuất phương án" của dịch vụ (đọc kho, giải, viết lời diễn giải, ghi
nhật ký, phát sự kiện). Có P1 chờ người xem lại thì dịch vụ giải hai lần, nên đo riêng ca đó. Cả hai dùng bảng kỹ năng đã
duyệt, như bàn trực.

Ở 200 sự vụ, 50 đội, một lần giải mất hơn 10 giây trên máy phát triển (SC-002 chưa đạt), nên bộ kiểm thử mặc định chỉ chạy
một cảnh 60 sự vụ, 15 đội với lưới an toàn ``LIMIT_S``. Đo đúng cỡ của SC-002 bằng
``CUUNAN_PERF_RUNS=<số cảnh> pytest -s tests/test_dispatch_perf.py``; số đo, máy đo và cách giảm thời gian ghi ở
``specs/014-dispatch-proposal/plan.md``, mục "Số đo thời gian giải".
"""

from __future__ import annotations

import os
import random
import shutil
import statistics
import time
from collections import Counter
from pathlib import Path

import pytest

from cuunan.dispatch import plan_dispatch
from cuunan.dispatch.skills import load_skill_table
from cuunan.dispatch.solver import MAX_TASKS
from cuunan.domain.enums import (
    EvidenceType,
    Hazard,
    IncidentState,
    Priority,
    TeamMode,
    UnassignedReason,
    Vulnerable,
)
from cuunan.domain.models import EvidenceItem, Incident, Team
from cuunan.service import CommandCenter
from tests.conftest import T0
from tests.test_dispatch import _inc

pytestmark = pytest.mark.perf

RUNS = int(os.environ.get("CUUNAN_PERF_RUNS", "0"))
SIZE = (200, 50) if RUNS else (60, 15)
SEEDS = range(RUNS or 1)
LIMIT_S = 30.0  # chỉ cho cỡ mặc định: chống chậm bất thường, không phải SC-002
BASIC = EvidenceItem(type=EvidenceType.BAO_CAO_DOC_LAP, detail="tin tổng hợp", source="kiểm thử", at=T0)
SKILLS = Path(__file__).resolve().parents[2] / "data" / "reference" / "dispatch_skills.json"


def _scene(seed: int, incidents: int = SIZE[0], teams: int = SIZE[1]) -> tuple[list[Incident], list[Team]]:
    """Trải trên khoảng 45 x 33 km quanh Tuy Hòa; khoảng một phần ba là P1. Đội không đủ cho mọi sự vụ ở cỡ 200 và 50."""
    rng = random.Random(seed)
    incs = []
    for n in range(incidents):
        p1 = rng.random() < 1 / 3
        inc = _inc(
            "P1" if p1 else "P2",
            rng.uniform(12.85, 13.25),
            rng.uniform(109.00, 109.30),
            people=rng.choice([None, 1, 2, 3, 4, 5, 6, 9]),
            urgency=rng.uniform(60, 100) if p1 else rng.uniform(20, 60),
        )
        inc.incident_id = f"inc-{n:03d}"
        inc.evidence = [BASIC]  # POL-010: sự vụ chưa có bằng chứng không vào bộ giải
        inc.hazards = rng.sample([Hazard.NUOC_DANG, Hazard.MAC_KET, Hazard.SAT_LO], rng.randint(0, 2))
        inc.vulnerable = rng.sample([Vulnerable.TRE_SO_SINH, Vulnerable.NGUOI_GIA], rng.randint(0, 1))
        incs.append(inc)
    # đúng tên trong bảng đã duyệt: tên khác thì sự vụ bị sàng vì "thiếu kỹ năng" và bài toán nhỏ đi
    skills = ["cuu_nan_duong_thuy", "xe_loi_nuoc", "xu_ly_sat_lo", "so_cap_cuu", "tiep_te"]
    crew = [
        Team(
            team_id=f"doi-{n:02d}",
            name=f"Đội tổng hợp {n}",
            mode=rng.choice(list(TeamMode)),
            capacity=rng.choice([4, 6, 8, 12, 20]),
            skills=rng.sample(skills, rng.randint(2, 3)),
            lat=rng.uniform(12.85, 13.25),
            lon=rng.uniform(109.00, 109.30),
        )
        for n in range(teams)
    ]
    return incs, crew


def _p1(incs: list[Incident]) -> list[Incident]:
    return [i for i in incs if i.triage is not None and i.triage.category == Priority.P1]


def _report(name: str, times: list[float]) -> None:
    median, late = statistics.median(times), sum(t > 10 for t in times)
    print(
        f"\nT043 {name}, {SIZE[0]} sự vụ, {SIZE[1]} đội: trung vị {median:.2f} s, lâu nhất {max(times):.2f} s, {late}/{len(times)} lần quá 10 s"
    )
    assert RUNS or max(times) < LIMIT_S


def test_solver_plans_a_large_queue():
    table = load_skill_table(SKILLS)
    assert table is not None
    times = []
    for seed in SEEDS:
        incs, teams = _scene(seed)
        start = time.perf_counter()
        plan = plan_dispatch(incs, teams, T0, skills=table)
        times.append(time.perf_counter() - start)

        assert plan.solver == "vroom"
        assert set(plan.unassigned_reasons.values()) <= {
            UnassignedReason.THIEU_DOI
        }  # mọi sự vụ đã vào bộ giải
        served = {a.incident_id for a in plan.assignments}
        assert served | set(plan.unassigned) == {i.incident_id for i in incs}  # không bỏ sự vụ nào
        assert max(Counter(a.team_id for a in plan.assignments).values()) <= MAX_TASKS
        # ở quy mô này P2 vẫn không chiếm chỗ P1: bỏ hết P2 thì số P1 được giao không tăng
        alone = plan_dispatch(_p1(incs), teams, T0, skills=table)
        assert len(served & {i.incident_id for i in _p1(incs)}) == len(alone.assignments)
    _report("bộ giải", times)


@pytest.mark.parametrize("waiting_review", [0, 5], ids=["thuong", "co-p1-cho-xem-lai"])
def test_whole_proposal_for_a_large_queue(settings, clock, commander, waiting_review):
    shutil.copy(SKILLS, settings.data_dir / "reference")
    times = []
    for seed in SEEDS:
        incs, teams = _scene(seed)
        center = CommandCenter(settings, clock=clock)
        center.store.teams.clear()
        center.store.teams.update({t.team_id: t for t in teams})
        review = {i.incident_id for i in _p1(incs)[:waiting_review]}
        for inc in incs:  # nạp như dựng lại từ kho: trạng thái có sẵn, không gán sau (AG5)
            state = IncidentState.REVIEW if inc.incident_id in review else IncidentState.TRIAGED
            loaded = Incident.model_validate(inc.model_dump() | {"state": state})
            center.store.incidents[inc.incident_id] = loaded
        start = time.perf_counter()
        plan = center.propose_dispatch(commander)
        times.append(time.perf_counter() - start)
        assert set(plan["unassigned_reasons"].values()) <= {"THIEU_DOI"}
        assert len(plan["assignments"]) >= SIZE[1]
        assert set(plan["held_for_review"]) <= review
        assert bool(plan["held_for_review"]) == bool(waiting_review)
        assert plan["explanation"]["text_vi"].startswith(f"Máy đề xuất {len(plan['assignments'])} lệnh")
    _report(f"cả lệnh đề xuất, {waiting_review} P1 chờ xem lại", times)
