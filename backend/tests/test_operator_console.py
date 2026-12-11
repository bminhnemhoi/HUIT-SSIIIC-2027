"""F12 (bàn trực xã), phần máy chủ GĐ0: thứ tự hàng đợi, bộ đếm tin vào, bảng bằng chứng của chi tiết sự vụ."""

from __future__ import annotations

from cuunan.domain.enums import LocationResolution, Priority
from cuunan.domain.models import Incident, Location, TriageDecision
from tests.conftest import T0


def _incident(
    cat: Priority | None, urgency: float = 50, credibility: float = 0.5, name: str = "x"
) -> Incident:
    inc = Incident(
        report_ids=[f"m-{name}"],
        location=Location(lat=12.89, lon=109.25, resolution=LocationResolution.TOA_DO, confidence=0.9),
        first_reported_at=T0,
        last_update_at=T0,
        credibility=credibility,
        ticket_code=name.upper(),
    )
    if cat is not None:
        inc.triage = TriageDecision(
            incident_id=inc.incident_id,
            urgency=urgency,
            credibility=credibility,
            actionability=0.6,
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


# ------------------------------------------------------------------ T011: thứ tự hàng đợi (khóa hành vi)
def test_queue_order_priority_then_urgency(center):
    rows = [
        _incident(None, name="unrated"),
        _incident(Priority.P3, 90, name="p3"),
        _incident(Priority.P2, 40, name="p2-low"),
        _incident(Priority.P2, 70, name="p2-high"),
        _incident(Priority.CHO_NGUOI_DUYET, 30, name="review"),
        _incident(Priority.P1, 20, name="p1-low"),
        _incident(Priority.P1, 80, name="p1-high"),
    ]
    for r in rows:
        center.store.incidents[r.incident_id] = r
    order = [q["ticket_code"] for q in center.queue()]
    assert order == ["P1-HIGH", "P1-LOW", "REVIEW", "P2-HIGH", "P2-LOW", "P3", "UNRATED"]


def test_low_credibility_p1_stays_above_p2(center):
    p2 = _incident(Priority.P2, 95, credibility=0.9, name="p2")
    p1 = _incident(Priority.P1, 10, credibility=0.2, name="p1")
    for r in (p2, p1):
        center.store.incidents[r.incident_id] = r
    assert [q["ticket_code"] for q in center.queue()] == ["P1", "P2"]
