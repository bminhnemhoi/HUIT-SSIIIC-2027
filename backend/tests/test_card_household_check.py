"""F15 US6: đội đánh dấu từng hộ "đã kiểm tra" trên thẻ nhiệm vụ (AC-F15-18, AC-F15-19; F38 contracts/check-incident.md
đường B). Thẻ gọi dịch vụ sổ hộ của F38, không tự ghi sổ."""

from __future__ import annotations

from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from cuunan.api import main as api
from cuunan.domain.enums import Channel
from cuunan.domain.households import HouseholdState, StatusSource
from cuunan.domain.models import ReportedLocation
from cuunan.service import PlanDecision
from tests.test_household_review import hh, load

DOI = {"X-Actor-Id": "doi-truong-c", "X-Actor-Role": "doi_truong"}
TEXT = "Cứu với, nước lên tới mái, nhà có bà 85 tuổi nằm liệt"


@pytest.fixture
def client(settings, monkeypatch) -> Iterator[TestClient]:
    monkeypatch.setattr(api, "get_settings", lambda: settings)
    with TestClient(api.app) as c:
        yield c


def _card(commander) -> tuple[str, str, str]:
    """Sự vụ sát hộ H-0007 (gắn tự động), đã duyệt cho một đội: (mã thẻ, mã đội, mã sự vụ)."""
    center = api.app.state.center
    load(center, hh("H-0007", at=(12.8800, 109.2400)))
    r = center.ingest(
        TEXT,
        Channel.WEB,
        reported_location=ReportedLocation(lat=12.8800, lon=109.2400, accuracy_m=10, source="pin"),
    )
    plan = center.propose_dispatch()
    center.decide_plan(plan["plan_id"], PlanDecision(approve=[r.incident_id]), commander)
    inc = center.incident(r.incident_id)
    assert inc.assigned_team_id is not None
    return center.store.active_card_ids[r.incident_id], inc.assigned_team_id, r.incident_id


def test_team_marks_household_checked(client, commander):
    card, team, iid = _card(commander)
    listed = client.get(f"/api/cards/{card}/households", params={"team_id": team}, headers=DOI)
    assert listed.status_code == 200, listed.text
    (row,) = listed.json()
    assert row["household_id"] == "H-0007"
    assert row["checked"] is False
    assert "lat" not in row  # thẻ dẫn đường bằng Plus Code, như thông tin sự vụ trên thẻ
    r = client.post(f"/api/cards/{card}/households/H-0007/checked", json={"team_id": team}, headers=DOI)
    assert r.status_code == 200, r.text
    center = api.app.state.center
    last = center.households.history("H-0007")[-1]
    assert (last.state, last.source, last.actor_id, last.incident_id) == (
        HouseholdState.DA_KIEM_TRA,
        StatusSource.DOI_DANH_DAU,
        "doi-truong-c",
        iid,
    )
    assert abs((center.now() - last.at).total_seconds()) < 5  # giờ bấm (đồng hồ của máy chủ)
    assert "H-0007" not in [row.household_id for row in center.households.review_queue()]
    (entry,) = [
        e for e in center.ledger if e.action == "HOUSEHOLD:STATUS" and e.payload["state"] == "da_kiem_tra"
    ]
    assert set(entry.payload) <= {"household_id", "state", "source", "expires_at", "incident_id"}  # chỉ mã hộ
    again = client.post(f"/api/cards/{card}/households/H-0007/checked", json={"team_id": team}, headers=DOI)
    assert again.status_code == 200
    assert again.json()["event_id"] == r.json()["event_id"]
    assert client.get(f"/api/cards/{card}/households", params={"team_id": team}, headers=DOI).json()[0][
        "checked"
    ]


def test_other_team_cannot_mark(client, commander):
    card, team, _ = _card(commander)
    center = api.app.state.center
    other = next(t for t in center.store.teams if t != team)
    r = client.post(f"/api/cards/{card}/households/H-0007/checked", json={"team_id": other}, headers=DOI)
    assert r.status_code == 403
    assert r.json()["code"] == "HOUSEHOLD:SAI_DOI"
    assert "đội khác" in r.json()["message_vi"]
    assert center.households.current_state("H-0007") == HouseholdState.CAN_HO_TRO
    (denied,) = [e for e in center.ledger if e.action == "AUTH:TU_CHOI"]
    assert denied.payload["reason"] == "pham_vi_doi"
    assert denied.payload["chi_tiet"] == "sai_doi"
    assert denied.payload["household_id"] == "H-0007"
    # Cán bộ trực không đánh dấu thay đội
    truc = {"X-Actor-Id": "truc-b", "X-Actor-Role": "truc_xa"}
    assert (
        client.post(
            f"/api/cards/{card}/households/H-0007/checked", json={"team_id": team}, headers=truc
        ).status_code
        == 403
    )
    assert (
        client.post(
            "/api/cards/card-khong-co/households/H-0007/checked", json={"team_id": team}, headers=DOI
        ).status_code
        == 404
    )


def test_revoked_card_cannot_mark(client, commander, team_lead):
    """Thẻ đã thu hồi (đội báo không tiếp cận được, sự vụ giao lại) không đánh dấu được, kể cả khi giao lại cùng đội."""
    card, team, iid = _card(commander)
    center = api.app.state.center
    center.team_update(team, iid, "nhan", team_lead)
    center.team_update(team, iid, "khong_tiep_can", team_lead, "nước chảy xiết")
    plan = center.propose_dispatch()
    center.decide_plan(plan["plan_id"], PlanDecision(approve=[iid]), commander)
    new_team = center.incident(iid).assigned_team_id
    assert center.store.active_card_ids[iid] != card
    r = client.post(f"/api/cards/{card}/households/H-0007/checked", json={"team_id": new_team}, headers=DOI)
    assert r.status_code == 403
    assert [e.payload["chi_tiet"] for e in center.ledger if e.action == "AUTH:TU_CHOI"] == ["the_thu_hoi"]
    assert center.households.current_state("H-0007") == HouseholdState.CAN_HO_TRO
