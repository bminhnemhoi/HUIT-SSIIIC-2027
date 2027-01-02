"""F38 T054, T055: đường ghi "đã kiểm tra" của F15 vào sổ hộ (AC-F38-26, AC-F38-27, AC-F38-28).

F15 chỉ gọi giao diện công khai ``mark_checked_by_team`` của dịch vụ sổ hộ; dịch vụ tự kiểm vai, đội và chống ghi lặp.
"""

from __future__ import annotations

import ast
from pathlib import Path

import pytest

from cuunan.domain.enums import ActorKind, Channel, Role
from cuunan.domain.households import HouseholdState, StatusSource
from cuunan.domain.models import ReportedLocation
from cuunan.domain.state_machine import Actor
from cuunan.service import PlanDecision
from cuunan.service.center import RoleDeniedError, TeamActionError
from tests.test_household_review import hh, load

S = HouseholdState
SRC = Path(__file__).resolve().parents[1] / "src" / "cuunan"


def _assigned(center, commander) -> tuple[str, str]:
    load(center, hh("H-0007", at=(12.8800, 109.2400)))
    r = center.ingest(
        "Cứu với, nước lên tới mái, nhà có bà 85 tuổi nằm liệt",
        Channel.WEB,
        reported_location=ReportedLocation(lat=12.8800, lon=109.2400, accuracy_m=10, source="pin"),
    )
    plan = center.propose_dispatch()
    center.decide_plan(plan["plan_id"], PlanDecision(approve=[r.incident_id]), commander)
    team = center.incident(r.incident_id).assigned_team_id
    assert team is not None
    return r.incident_id, team


def _status_entries(center):
    return [e for e in center.ledger if e.action == "HOUSEHOLD:STATUS"]


def test_card_mark_uses_record_status_only(center, commander, team_lead):
    iid, team = _assigned(center, commander)
    before = len(_status_entries(center))
    event = center.households.mark_checked_by_team("H-0007", iid, team, team_lead)
    assert (event.state, event.source, event.actor_id, event.incident_id) == (
        S.DA_KIEM_TRA,
        StatusSource.DOI_DANH_DAU,
        team_lead.actor_id,
        iid,
    )
    assert len(_status_entries(center)) == before + 1
    # Mã thẻ của F15 không nhập kho sổ hộ: chỉ đi qua giao diện công khai của dịch vụ
    for path in (SRC / "cards").rglob("*.py"):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        names = {a.name for n in ast.walk(tree) if isinstance(n, ast.ImportFrom) for a in n.names}
        modules = {n.module for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)}
        assert "cuunan.service.households" not in modules, path
        assert "HouseholdService" not in names, path


def test_only_assigned_team_leader_can_mark(center, commander, team_lead):
    iid, team = _assigned(center, commander)
    other_team = next(t for t in center.store.teams if t != team)
    truc = Actor(ActorKind.HUMAN, "truc-xa-b", Role.TRUC_XA)
    with pytest.raises(TeamActionError, match="đội khác"):
        center.households.mark_checked_by_team("H-0007", iid, other_team, team_lead)
    with pytest.raises(RoleDeniedError):
        center.households.mark_checked_by_team("H-0007", iid, team, truc)
    assert center.households.current_state("H-0007") == S.CAN_HO_TRO  # sổ hộ không đổi
    denials = [e for e in center.ledger if e.action == "AUTH:TU_CHOI"]
    assert [e.payload["reason"] for e in denials] == ["pham_vi_doi", "vai"]  # sai đội rồi sai vai (F26)
    assert denials[0].payload["chi_tiet"] == "sai_doi"
    # Thẻ bị thu hồi (đội không còn được giao): cũng bị từ chối
    center.team_update(team, iid, "nhan", team_lead)
    center.team_update(team, iid, "khong_tiep_can", team_lead, "nước chảy xiết")
    with pytest.raises(TeamActionError):
        center.households.mark_checked_by_team("H-0007", iid, team, team_lead)
    assert center.households.current_state("H-0007") == S.CAN_HO_TRO
    last = [e for e in center.ledger if e.action == "AUTH:TU_CHOI"][-1]
    assert last.payload["chi_tiet"] == "the_thu_hoi"


def test_repeat_mark_adds_no_second_event(center, commander, team_lead):
    iid, team = _assigned(center, commander)
    first = center.households.mark_checked_by_team("H-0007", iid, team, team_lead)
    count = len(_status_entries(center))
    again = center.households.mark_checked_by_team("H-0007", iid, team, team_lead)
    assert again.event_id == first.event_id
    assert len(_status_entries(center)) == count


def test_mark_after_close_returns_current_state(center, commander, team_lead):
    """Đường A đến trước (contracts/check-incident.md ý 3): sự vụ đã đóng, đội trưởng bấm sau thì nhận trạng thái hiện tại."""
    iid, team = _assigned(center, commander)
    center.team_update(team, iid, "nhan", team_lead)
    center.team_update(team, iid, "da_an_toan", team_lead)
    closed = center.households.history("H-0007")[-1]
    count = len(_status_entries(center))
    again = center.households.mark_checked_by_team("H-0007", iid, team, team_lead)
    assert again.event_id == closed.event_id
    assert len(_status_entries(center)) == count
    assert [e for e in center.ledger if e.action == "AUTH:TU_CHOI"] == []


def test_record_status_keys_team_check_by_household_and_incident(center, clock):
    """Ý 1 của hợp đồng: ``record_status`` tự giữ khóa (mã hộ, mã sự vụ) cho ``da_kiem_tra`` nguồn ``doi_danh_dau``."""
    svc = load(center, hh("H-0007", at=(12.8800, 109.2400)))
    first = svc.record_status(
        "H-0007", S.DA_KIEM_TRA, StatusSource.DOI_DANH_DAU, "doi-c", clock(), incident_id="inc-1"
    )
    count = len(_status_entries(center))
    again = svc.record_status(
        "H-0007", S.DA_KIEM_TRA, StatusSource.DOI_DANH_DAU, "doi-c", clock(), incident_id="inc-1"
    )
    assert again.event_id == first.event_id
    assert len(_status_entries(center)) == count
    other = svc.record_status(
        "H-0007", S.DA_KIEM_TRA, StatusSource.DOI_DANH_DAU, "doi-c", clock(), incident_id="inc-2"
    )
    assert other.event_id != first.event_id  # sự vụ khác là khóa khác
