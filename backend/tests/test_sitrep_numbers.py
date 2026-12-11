"""F17 T001 (AC-F17-01, AC-F17-04, AC-F17-05): mọi con số của báo cáo nhanh khớp kho.

Phép đếm kỳ vọng viết riêng trong kiểm thử theo định nghĩa ở data-model.md mục 1, không gọi lại mã đang kiểm.
"""

from __future__ import annotations

from datetime import timedelta

from cuunan.domain.enums import Priority
from cuunan.reports import sitrep_numbers
from tests.conftest import T0
from tests.report_data import S, incident, twelve_p1_store

OPEN_EXCLUDED = {S.RESOLVED, S.REJECTED}
WITH_TEAM = {S.ASSIGNED, S.EN_ROUTE}


def _expected(incs, teams, now) -> dict:
    """Đếm theo bảng data-model mục 1, bằng vòng lặp thường."""
    opened = [i for i in incs if i.state not in OPEN_EXCLUDED]
    by_priority: dict[str, int] = {}
    by_commune: dict[str, int] = {}
    vulnerable: dict[str, int] = {}
    people = 0
    p1_waiting = []
    for i in opened:
        if i.triage is not None:
            by_priority[i.triage.category.value] = by_priority.get(i.triage.category.value, 0) + 1
        name = i.location.commune_name or "Chưa rõ vị trí"
        by_commune[name] = by_commune.get(name, 0) + 1
        for v in i.vulnerable:
            vulnerable[v.value] = vulnerable.get(v.value, 0) + 1
        if i.state not in WITH_TEAM and i.people_count:
            people += i.people_count
        if i.triage is not None and i.triage.category == Priority.P1 and i.state not in WITH_TEAM:
            p1_waiting.append(i)
    by_state: dict[str, int] = {}
    for i in incs:
        by_state[i.state.value] = by_state.get(i.state.value, 0) + 1
    waits = [(now - i.first_reported_at).total_seconds() / 60 for i in p1_waiting]
    return {
        "at": now.isoformat(),
        "incidents_total": len(incs),
        "incidents_open": len(opened),
        "resolved": len([i for i in incs if i.state == S.RESOLVED]),
        "rejected": len([i for i in incs if i.state == S.REJECTED]),
        "reports_total": sum(len(i.report_ids) for i in incs),
        "by_priority": by_priority,
        "by_state": by_state,
        "by_commune": by_commune,
        "people_waiting_known": people,
        "vulnerable": vulnerable,
        "p1_unassigned": len(p1_waiting),
        "oldest_p1_wait_min": round(max(waits)) if waits else 0,
        "need_location": len([i for i in incs if i.state == S.NEED_INFO]),
        "escalated": len([i for i in incs if i.state == S.ESCALATED]),
        "teams_total": len(teams),
        "teams_busy": len([t for t in teams if t.status.value == "dang_lam_nhiem_vu"]),
    }


def test_every_number_matches_store():
    incs, teams = twelve_p1_store()
    numbers = sitrep_numbers(incs, teams, T0)
    expected = _expected(incs, teams, T0)
    for key, want in expected.items():
        assert numbers[key] == want, key
    # AC-F17-01 nói rõ: 12 P1 đang mở, 3 chưa có đội
    assert numbers["by_priority"]["P1"] == 12
    assert numbers["p1_unassigned"] == 3
    assert numbers["oldest_p1_wait_min"] == 70


def test_empty_store_numbers_zero():
    numbers = sitrep_numbers([], [], T0)
    for key, value in numbers.items():
        if key == "at":
            continue
        assert value in (0, {}), key


def test_numbers_at_creation_time():
    incs, teams = twelve_p1_store()
    first = sitrep_numbers(incs, teams, T0)
    later = T0 + timedelta(minutes=10)
    incs.append(incident(S.TRIAGED, Priority.P1, minutes_ago=5))
    second = sitrep_numbers(incs, teams, later)
    assert (first["at"], second["at"]) == (T0.isoformat(), later.isoformat())
    assert second["p1_unassigned"] == first["p1_unassigned"] + 1
    assert second["oldest_p1_wait_min"] == first["oldest_p1_wait_min"] + 10
