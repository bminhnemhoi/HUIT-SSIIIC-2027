"""Khóa các ô của ma trận quyền mà mã GĐ0 đã làm đúng (F26 T001, AC-F26-01, AC-F26-04).

Ma trận ở ``specs/026-auth-rbac/spec.md`` (mục "Ma trận quyền"):

- "Duyệt hoặc từ chối phương án điều động": chỉ Người chỉ huy. Ô này do lá chắn chính sách giữ (POL-004, bất biến I1),
  và lá chắn chạy TRƯỚC khi đồ thị điều động được tiếp tục, nên sai vai thì phương án vẫn đứng chờ ở ``interrupt()``.
- "Cập nhật trạng thái nhiệm vụ của đội": Người chỉ huy và Đội trưởng, không có Cán bộ trực xã hay Quản trị.

Các ô của bàn trực (duyệt, đổi mức, gọi lại, ghim, đề xuất) đã được khóa ở ``test_rbac_matrix.py`` (PR #61); ô hạ P1
và bác bỏ do F18-T012 kiểm. Tệp này không lặp lại các ô đó.
"""

from __future__ import annotations

from collections.abc import Iterator
from typing import Any

import pytest
from fastapi.testclient import TestClient

from cuunan.api import main as api
from tests.test_api import CHI_HUY, DOI, QUAN_TRI, TRUC
from tests.test_center_flow import MSG_A

POL_004_NOT_COMMANDER = "POL-004: Chỉ người chỉ huy mới được giao nhiệm vụ"


@pytest.fixture
def client(settings, monkeypatch) -> Iterator[TestClient]:
    monkeypatch.setattr(api, "get_settings", lambda: settings)
    with TestClient(api.app) as c:
        yield c


def _ledger(client: TestClient) -> list[dict[str, Any]]:
    return client.get("/api/ledger", params={"limit": 5000}).json()


def _proposed_plan(client: TestClient) -> tuple[str, str]:
    """Một sự vụ P1 và một phương án đang chờ duyệt có giao đội cho nó."""
    iid = client.post("/api/messages", json={"text": MSG_A, "channel": "zalo"}).json()["incident_id"]
    plan = client.post("/api/dispatch/propose", headers=TRUC).json()
    assert plan["status"] == "DE_XUAT", plan
    assert client.get(f"/api/incidents/{iid}").json()["state"] == "PROPOSED"
    return iid, plan["plan_id"]


def _plan_status(client: TestClient, plan_id: str) -> str:
    return next(p["status"] for p in client.get("/api/dispatch/plans").json() if p["plan_id"] == plan_id)


# (tên ô, thân yêu cầu, trạng thái phương án sau khi Người chỉ huy quyết, trạng thái sự vụ sau đó)
DECISIONS = [
    ("duyet", lambda iid: {"approve": [iid]}, "DA_DUYET", "ASSIGNED"),
    ("tu_choi", lambda _iid: {"approve": [], "note": "chờ đội gần hơn"}, "TU_CHOI", "TRIAGED"),
]


@pytest.mark.parametrize(
    ("cell", "body", "plan_after", "incident_after"), DECISIONS, ids=[d[0] for d in DECISIONS]
)
def test_enforced_cells_gd0(client, cell, body, plan_after, incident_after):
    """Duyệt hoặc từ chối phương án: ba vai không phải chỉ huy nhận 403 của POL-004, không đổi gì, mỗi lần thử có đúng
    một ``POLICY:CHAN``; phương án vẫn chờ, nên Người chỉ huy quyết ngay sau đó vẫn được."""
    iid, plan_id = _proposed_plan(client)

    for who in (TRUC, DOI, QUAN_TRI):
        seen = len(_ledger(client))
        r = client.post(f"/api/dispatch/{plan_id}/decision", json=body(iid), headers=who)
        assert r.status_code == 403, (cell, who["X-Actor-Role"], r.text)
        assert r.json()["verdict"] == "CHAN"
        assert r.json()["rules"] == [POL_004_NOT_COMMANDER]
        added = _ledger(client)[seen:]
        assert [e["action"] for e in added] == ["POLICY:CHAN"], (cell, who["X-Actor-Role"])
        # Lần chặn do lá chắn ghi (bước tự động, AC-F26-06), payload giữ người đã thử (AC-F26-03).
        assert (added[0]["actor_kind"], added[0]["actor_id"]) == ("system", "policy-guardian")
        assert added[0]["payload"]["requested"] == "GIAO_NHIEM_VU"
        assert added[0]["payload"]["by"] == f"human:{who['X-Actor-Id']}"
        assert _plan_status(client, plan_id) == "DE_XUAT"
        inc = client.get(f"/api/incidents/{iid}").json()
        assert inc["state"] == "PROPOSED"
        assert inc["assigned_team_id"] is None

    r = client.post(f"/api/dispatch/{plan_id}/decision", json=body(iid), headers=CHI_HUY)
    assert r.status_code == 200, r.text
    assert r.json()["status"] == plan_after
    assert client.get(f"/api/incidents/{iid}").json()["state"] == incident_after
    decided = [
        e for e in _ledger(client) if e["action"].startswith("PLAN:") and e["action"] != "PLAN:DE_XUAT"
    ]
    assert [(e["actor_kind"], e["actor_id"]) for e in decided] == [("human", CHI_HUY["X-Actor-Id"])]
    assert client.get("/api/ledger/verify").json()["valid"] is True


@pytest.mark.parametrize(
    ("who", "allowed"),
    [(TRUC, False), (CHI_HUY, True), (DOI, True), (QUAN_TRI, False)],
    ids=["truc_xa", "chi_huy", "doi_truong", "quan_tri"],
)
def test_team_update_cells_gd0(client, who, allowed):
    """Cập nhật trạng thái nhiệm vụ của đội: đúng bốn ô của ma trận GĐ0 (◐ của Đội trưởng là "đội của mình", phần phạm
    vi đó thuộc GĐ1, F26 T003)."""
    iid, plan_id = _proposed_plan(client)
    client.post(f"/api/dispatch/{plan_id}/decision", json={"approve": [iid]}, headers=CHI_HUY)
    team_id = client.get(f"/api/incidents/{iid}").json()["assigned_team_id"]
    seen = len(_ledger(client))
    r = client.post(f"/api/teams/{team_id}/status", json={"incident_id": iid, "status": "nhan"}, headers=who)
    assert r.status_code == (200 if allowed else 403), r.text
    assert client.get(f"/api/incidents/{iid}").json()["state"] == ("EN_ROUTE" if allowed else "ASSIGNED")
    transitions = [e for e in _ledger(client)[seen:] if e["action"] == "STATE:ASSIGNED->EN_ROUTE"]
    if allowed:  # chuyển trạng thái do người làm: ghi human và đúng mã người
        assert [(e["actor_kind"], e["actor_id"]) for e in transitions] == [("human", who["X-Actor-Id"])]
    else:  # bị từ chối: không có chuyển trạng thái nào, chỉ một dòng từ chối vai
        assert transitions == []
        assert [e["action"] for e in _ledger(client)[seen:]] == ["AUTH:TU_CHOI"]
