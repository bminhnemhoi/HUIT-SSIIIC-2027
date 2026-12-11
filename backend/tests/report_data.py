"""Dữ liệu kiểm thử dùng chung cho F17 (báo cáo nhanh, CAP): dựng kho bằng tay để đếm độc lập với mã đang kiểm."""

from __future__ import annotations

from datetime import timedelta

from cuunan.domain.enums import IncidentState, LocationResolution, Priority, TeamMode, TeamStatus, Vulnerable
from cuunan.domain.models import Incident, Location, Team, TriageDecision
from tests.conftest import T0

S = IncidentState


def incident(
    state: IncidentState,
    category: Priority | None,
    *,
    commune: str | None = "Hòa Đồng",
    people: int | None = 3,
    minutes_ago: int = 30,
    vulnerable: tuple[Vulnerable, ...] = (),
    reports: int = 1,
    lat: float | None = 12.95,
    uncertainty_m: float | None = 250.0,
    ticket: str | None = None,
) -> Incident:
    location = (
        Location(
            lat=lat,
            lon=109.27,
            resolution=LocationResolution.TOA_DO,
            confidence=0.9,
            commune_name=commune,
            uncertainty_m=uncertainty_m,
        )
        if lat is not None
        else Location(commune_name=commune)
    )
    inc = Incident(
        report_ids=[f"m{k}" for k in range(reports)],
        location=location,
        first_reported_at=T0 - timedelta(minutes=minutes_ago),
        last_update_at=T0,
        people_count=people,
        vulnerable=list(vulnerable),
        state=state,
        ticket_code=ticket,
    )
    if category is not None:
        inc.triage = TriageDecision(
            incident_id=inc.incident_id,
            urgency=90 if category == Priority.P1 else 50,
            credibility=0.5,
            actionability=0.5,
            criteria={},
            category=category,
            abstained=category == Priority.CHO_NGUOI_DUYET,
            rule_hits=["R_TINH_MANG_X"] if category == Priority.P1 else [],
            rationale_vi="x",
            evidence_ids=["e"],
            ruleset_version="r",
            model_version="m",
        )
    return inc


def team(team_id: str, busy: bool) -> Team:
    return Team(
        team_id=team_id,
        name=team_id,
        mode=TeamMode.CA_NO,
        capacity=6,
        lat=12.95,
        lon=109.27,
        status=TeamStatus.DANG_LAM_NHIEM_VU if busy else TeamStatus.SAN_SANG,
    )


def twelve_p1_store() -> tuple[list[Incident], list[Team]]:
    """AC-F17-01: 12 P1 đang mở, 3 chưa có đội; thêm P2, P3, chờ duyệt, thiếu vị trí, đã an toàn, đã đóng."""
    incs: list[Incident] = []
    for k in range(3):  # 3 P1 chưa có đội, chờ 20, 45, 70 phút
        incs.append(
            incident(
                S.TRIAGED, Priority.P1, minutes_ago=20 + 25 * k, people=2 + k, vulnerable=(Vulnerable.TRE_EM,)
            )
        )
    for k in range(9):  # 9 P1 đã có đội
        state = S.ASSIGNED if k % 2 else S.EN_ROUTE
        incs.append(incident(state, Priority.P1, commune="Hòa Thịnh", people=4, minutes_ago=90, reports=2))
    incs += [
        incident(S.TRIAGED, Priority.P2, commune="Phú Lâm", people=5, vulnerable=(Vulnerable.NGUOI_GIA,)),
        incident(S.PROPOSED, Priority.P2, people=None),
        incident(S.TRIAGED, Priority.P3, commune=None, lat=None),
        incident(
            S.REVIEW, Priority.CHO_NGUOI_DUYET, people=1, vulnerable=(Vulnerable.THAI_PHU, Vulnerable.TRE_EM)
        ),
        incident(S.NEED_INFO, None, commune=None, lat=None, people=None),
        incident(S.RESOLVED, Priority.P1, people=6),
        incident(S.REJECTED, Priority.P3, people=1),
    ]
    teams = [team(f"doi-{k}", busy=k < 4) for k in range(6)]
    return incs, teams


def signed_cap(center, commander) -> str:
    """F17 T014: CAP ra ngoài chỉ từ bản đã duyệt. Lập nháp, chỉ huy duyệt đúng dấu vết, rồi tải bản ra ngoài."""
    report = center.create_report(commander)
    center.approve_report(report.report_id, report.fingerprint, commander)
    return center.export_report(report.report_id, "cap", "cap_tren", commander)[1]
