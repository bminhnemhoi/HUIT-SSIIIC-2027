"""F01 US6 (T037, T038): leo thang, trả về hàng chờ, đóng sự vụ đã leo thang (AC-F01-10, AC-F01-21).

Mỗi thao tác của bộ điều phối gọi ``transition()`` đúng một lần; bản ghi mang lý do và vai của người làm. Endpoint chỉ
gọi bộ điều phối (contracts/http-state-surface.md mục 3): sai vai 403 với một ``AUTH:TU_CHOI``, sai trạng thái 409,
thiếu lý do 422; trong cả ba trường hợp sự vụ không đổi.
"""

from __future__ import annotations

from collections.abc import Iterator
from typing import Any

import pytest
from fastapi.testclient import TestClient

from cuunan.api import main as api
from cuunan.auth.permissions import RoleDeniedError
from cuunan.domain.enums import Channel, IncidentState, SenderKind
from cuunan.domain.state_machine import TransitionError
from tests.intake_helpers import deliver
from tests.test_api import CHI_HUY, DOI, QUAN_TRI, TRUC
from tests.test_center_flow import MSG_A

S = IncidentState
DENIAL = "AUTH:TU_CHOI"


def _triaged(center) -> str:
    iid = center.ingest(MSG_A, Channel.ZALO, sender_kind=SenderKind.NAN_NHAN).incident_id
    assert center.incident(iid).state == S.TRIAGED
    return iid


def _actions(center, since: int) -> list[str]:
    return [e.action for e in list(center.ledger)[since:]]


# ------------------------------------------------------------------ bộ điều phối
def test_commander_escalates_and_returns_the_incident_to_the_commune_queue(center, commander, operator):
    iid = _triaged(center)
    seen = len(center.ledger)
    with pytest.raises(RoleDeniedError):
        center.escalate(iid, "xã hết đội", operator)
    assert center.incident(iid).state == S.TRIAGED
    assert _actions(center, seen) == [DENIAL]

    seen = len(center.ledger)
    view = center.escalate(iid, "xã hết xuồng, đề nghị huyện hỗ trợ", commander)
    assert view["state"] == S.ESCALATED.value
    entry = center.ledger.last()
    assert entry is not None
    assert (entry.action, entry.actor_id, entry.approver_id) == (
        "STATE:TRIAGED->ESCALATED",
        "chi-huy-a",
        "chi-huy-a",
    )
    assert entry.payload == {"reason": "xã hết xuồng, đề nghị huyện hỗ trợ", "role": "chi_huy"}

    view = center.return_to_queue(iid, "đội xã đã về, xã tự xử lý", commander)
    assert view["state"] == S.TRIAGED.value
    assert _actions(center, seen) == ["STATE:TRIAGED->ESCALATED", "STATE:ESCALATED->TRIAGED"]

    plan = center.propose_dispatch()  # sự vụ được xét lại trong lần đề xuất kế tiếp
    assert plan["status"] == "DE_XUAT"
    assert center.incident(iid).state == S.PROPOSED


def test_any_desk_person_closes_an_escalated_incident_once_people_are_safe(center, commander, operator):
    iid = _triaged(center)
    center.escalate(iid, "đề nghị huyện hỗ trợ", commander)
    view = center.resolve_escalated(iid, "huyện đã đưa người ra, gọi lại xác nhận an toàn", operator)
    assert view["state"] == S.RESOLVED.value
    # F16 T029: sau bước đóng còn bản ghi OUTBOX của tin "đã an toàn" cho người báo
    entry = next(e for e in reversed(list(center.ledger)) if e.action.startswith("STATE:"))
    assert (entry.action, entry.payload["role"]) == ("STATE:ESCALATED->RESOLVED", "truc_xa")


def test_only_the_commander_returns_an_escalation_to_the_queue(center, commander, operator, team_lead):
    iid = _triaged(center)
    center.escalate(iid, "đề nghị huyện hỗ trợ", commander)
    for who in (operator, team_lead):
        seen = len(center.ledger)
        with pytest.raises(RoleDeniedError):
            center.return_to_queue(iid, "trả về", who)
        assert _actions(center, seen) == [DENIAL]
    assert center.incident(iid).state == S.ESCALATED


def test_wrong_state_or_blank_reason_changes_nothing(center, commander):
    iid = _triaged(center)
    seen = len(center.ledger)
    with pytest.raises(TransitionError):
        center.return_to_queue(iid, "chưa leo thang mà trả về", commander)
    with pytest.raises(TransitionError):
        center.resolve_escalated(iid, "chưa leo thang mà đóng", commander)
    with pytest.raises(ValueError, match="lý do"):
        center.escalate(iid, "   ", commander)
    assert center.incident(iid).state == S.TRIAGED
    assert len(center.ledger) == seen


# ------------------------------------------------------------------ API
@pytest.fixture
def client(settings, monkeypatch) -> Iterator[TestClient]:
    monkeypatch.setattr(api, "get_settings", lambda: settings)
    with TestClient(api.app) as c:
        yield c


def _post_incident(client: TestClient) -> str:
    iid = deliver(client, MSG_A, "zalo")["incident_id"]
    assert client.get(f"/api/incidents/{iid}").json()["state"] == S.TRIAGED.value
    return iid


def _ledger(client: TestClient) -> list[dict[str, Any]]:
    return client.get("/api/ledger", params={"limit": 5000}).json()


def _act(client: TestClient, iid: str, op: str, who: dict[str, str], reason: str = "lý do kiểm thử"):
    return client.post(f"/api/incidents/{iid}/{op}", json={"reason": reason}, headers=who)


@pytest.mark.parametrize("who", [TRUC, DOI, QUAN_TRI], ids=["truc_xa", "doi_truong", "quan_tri"])
def test_escalate_endpoint_is_for_the_commander_only(client, who):
    iid = _post_incident(client)
    seen = len(_ledger(client))
    r = _act(client, iid, "escalate", who)
    assert r.status_code == 403, r.text
    assert r.json()["op"] == "incident.escalate"
    assert [e["action"] for e in _ledger(client)[seen:]] == [DENIAL]
    assert client.get(f"/api/incidents/{iid}").json()["state"] == S.TRIAGED.value


def test_escalation_endpoints_walk_the_incident(client):
    iid = _post_incident(client)
    assert _act(client, iid, "return-to-queue", CHI_HUY).status_code == 409  # chưa leo thang
    r = _act(client, iid, "escalate", CHI_HUY, "xã hết xuồng")
    assert (r.status_code, r.json()["state"]) == (200, S.ESCALATED.value)
    assert _act(client, iid, "escalate", CHI_HUY).status_code == 409  # bấm hai lần: lần sau không đổi gì
    r = _act(client, iid, "return-to-queue", CHI_HUY, "xã tự xử lý")
    assert (r.status_code, r.json()["state"]) == (200, S.TRIAGED.value)
    assert _act(client, iid, "escalate", CHI_HUY).status_code == 200
    r = _act(client, iid, "resolve", TRUC, "gọi lại: người dân đã an toàn")
    assert (r.status_code, r.json()["state"]) == (200, S.RESOLVED.value)
    moves = [e["action"] for e in _ledger(client) if e["incident_id"] == iid and "ESCALATED" in e["action"]]
    assert moves == [
        "STATE:TRIAGED->ESCALATED",
        "STATE:ESCALATED->TRIAGED",
        "STATE:TRIAGED->ESCALATED",
        "STATE:ESCALATED->RESOLVED",
    ]


@pytest.mark.parametrize("op", ["escalate", "return-to-queue", "resolve"])
def test_escalation_endpoints_require_a_reason(client, op):
    iid = _post_incident(client)
    r = client.post(f"/api/incidents/{iid}/{op}", json={}, headers=CHI_HUY)
    assert r.status_code == 422
    r = client.post(f"/api/incidents/{iid}/{op}", json={"reason": ""}, headers=CHI_HUY)
    assert r.status_code == 422
