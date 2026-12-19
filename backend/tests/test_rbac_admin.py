"""F26 US4, T011 (AC-F26-12, AC-F26-13): ``quan_tri`` có việc rõ ràng, tách khỏi quyền chỉ huy.

Theo làm rõ 2 của spec: quản trị xem nhật ký và hộp thư đi, kiểm chứng và xuất nhật ký nội bộ, tạo nháp báo cáo, bắt đầu
và dừng phát lại, đổi chế độ (F19); không duyệt điều động, không hạ P1, không bác bỏ, không duyệt báo cáo gửi ra ngoài.
Các thao tác bàn trực khác đã kiểm ở ``test_rbac_matrix.py``; ở đây là những ô còn lại và vế "làm được thì sổ ghi đúng
mã người". Ca này chạy ở chế độ demo, nơi đọc nhật ký và hộp thư đi mở cho mọi người gọi, nên chỉ kiểm quản trị đọc
được. Khóa đọc theo vai ở chế độ đăng nhập (T009) có kiểm thử riêng ở ``test_auth_read_guard.py``."""

from __future__ import annotations

from collections.abc import Iterator
from typing import Any

import pytest
from fastapi.testclient import TestClient

from cuunan.api import main as api
from cuunan.domain.enums import Channel
from tests.test_api import DOI, QUAN_TRI, TRUC, _slow_scenario
from tests.test_center_flow import MSG_A, RESHARE

REFUSALS = {"AUTH:TU_CHOI", "POLICY:CHAN"}
REASON = "Quản trị thử thao tác ngoài quyền"


@pytest.fixture
def client(settings, monkeypatch) -> Iterator[TestClient]:
    monkeypatch.setattr(api, "get_settings", lambda: settings)
    with TestClient(api.app) as c:
        yield c


def _ingest(client: TestClient, text: str) -> str:
    return client.app.state.center.ingest(text, Channel.ZALO).incident_id


def _ledger(client: TestClient) -> list[dict[str, Any]]:
    return client.get("/api/ledger", params={"limit": 5000}).json()


def _incident(client: TestClient, incident_id: str) -> dict[str, Any]:
    return client.get(f"/api/incidents/{incident_id}").json()


def _refused_once_by(client: TestClient, seen: int, who: dict[str, str]) -> None:
    """Đúng một bản ghi mới, là bản ghi từ chối, chỉ ra người thử: ``AUTH:TU_CHOI`` đứng tên người ấy, ``POLICY:CHAN`` do
    lá chắn chính sách ghi và nêu người thử ở ``payload.by``."""
    added = _ledger(client)[seen:]
    assert len(added) == 1, [e["action"] for e in added]
    [entry] = added
    assert entry["action"] in REFUSALS
    named = entry["actor_id"] if entry["action"] == "AUTH:TU_CHOI" else entry["payload"]["by"]
    assert named.endswith(who["X-Actor-Id"]), (entry["action"], named)


@pytest.mark.parametrize("who", [QUAN_TRI, DOI], ids=["quan_tri", "doi_truong"])
def test_admin_cannot_approve_downgrade_reject(client, who):
    """AC-F26-12: duyệt điều động, hạ mức P1, bác bỏ sự vụ đều bị từ chối, có dấu trong sổ, trạng thái không đổi."""
    p1 = _ingest(client, MSG_A)
    waiting = _ingest(client, RESHARE)  # tin chia sẻ lại: chờ người xem, là chỗ bác bỏ được
    plan = client.post("/api/dispatch/propose", headers=TRUC).json()
    approve = [a["incident_id"] for a in plan["assignments"]]
    assert approve, "không có lệnh nào thì không có gì để duyệt"
    before = {i: _incident(client, i) for i in (p1, waiting)}

    attempts = (
        (f"/api/dispatch/{plan['plan_id']}/decision", {"approve": approve}),
        (f"/api/incidents/{p1}/priority", {"priority": "P2", "reason": REASON}),
        (f"/api/incidents/{waiting}/review", {"action": "bac_bo", "reason": REASON}),
    )
    for path, body in attempts:
        seen = len(_ledger(client))
        r = client.post(path, json=body, headers=who)
        assert r.status_code == 403, (path, r.text)
        _refused_once_by(client, seen, who)

    for incident_id, old in before.items():
        now = _incident(client, incident_id)
        for key in ("state", "priority", "assigned_team_id", "decided_by"):
            assert now.get(key) == old.get(key), (incident_id, key)
    [still] = client.get("/api/dispatch/plans").json()
    assert still["status"] == plan["status"]
    assert client.get("/api/ledger/verify").json()["valid"] is True


def test_admin_cannot_approve_a_report_for_release(client):
    """Làm rõ 2: quản trị lập được nháp nhưng không duyệt cho xuất ra ngoài."""
    draft = client.post("/api/reports/drafts", headers=QUAN_TRI).json()
    seen = len(_ledger(client))
    r = client.post(
        f"/api/reports/{draft['report_id']}/approve",
        json={"fingerprint": draft["fingerprint"]},
        headers=QUAN_TRI,
    )
    assert r.status_code == 403, r.text
    _refused_once_by(client, seen, QUAN_TRI)


def test_admin_operations_logged_with_user_id(client, data_dir):
    """AC-F26-13: thao tác được giao thì thành công, và mỗi thao tác có ghi sổ đều đứng tên quản trị."""
    admin = QUAN_TRI["X-Actor-Id"]
    assert client.get("/api/ledger", headers=QUAN_TRI).status_code == 200
    assert client.get("/api/outbox", headers=QUAN_TRI).status_code == 200

    def done(action: str, call) -> None:
        seen = len(_ledger(client))
        r = call()
        assert r.status_code < 300, (action, r.status_code, r.text)
        mine = [e for e in _ledger(client)[seen:] if e["action"] == action]
        assert mine, (action, [e["action"] for e in _ledger(client)[seen:]])
        assert all(e["actor_id"] == admin for e in mine), [(e["action"], e["actor_id"]) for e in mine]

    # Phát lại đứng trước: kịch bản mang giờ cũ, nên sổ đã có bản ghi mới hơn thì bị từ chối (đồng hồ không được lùi).
    scenario = _slow_scenario(data_dir)  # kịch bản tổng hợp của kiểm thử, chạy chậm để còn dừng được
    done("REPLAY:BAT_DAU", lambda: client.post("/api/replay/start", json=scenario, headers=QUAN_TRI))
    done("REPLAY:DUNG", lambda: client.post("/api/replay/stop", headers=QUAN_TRI))
    done("REPORT:NHAP", lambda: client.post("/api/reports/drafts", headers=QUAN_TRI))
    done("EXPORT", lambda: client.get("/api/ledger/export", params={"audience": "noi_bo"}, headers=QUAN_TRI))
    for from_mode, to_mode in (("OFFLINE", "DEGRADED"), ("DEGRADED", "OFFLINE")):
        body = {"from_mode": from_mode, "to_mode": to_mode, "reason": "Quản trị đổi chế độ theo F19"}
        done("MODE:DOI", lambda body=body: client.post("/api/mode", json=body, headers=QUAN_TRI))
