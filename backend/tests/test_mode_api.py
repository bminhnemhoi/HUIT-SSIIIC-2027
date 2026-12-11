"""API đổi chế độ vận hành (F19 T008, AC-F19-06, AC-F19-07, AC-F19-09), theo `contracts/mode-api.md`.

`GET /api/mode` và `POST /api/mode` chưa có (F19 T011 đến T016), nên mọi ca là xfail strict: khi API xong chúng XPASS
và bộ kiểm đỏ để nhắc gỡ dấu. Chỉ dùng HTTP công khai và nhật ký, không phụ thuộc cách cài đặt bên trong. Kiểm thử
sự kiện `mode.changed` trên luồng SSE nằm ở bước giao diện (T010).
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from cuunan.api import main as api
from tests.test_api import CHI_HUY, DOI, QUAN_TRI, TRUC

# `raises=AssertionError`: hiện mọi ca đỏ ở lần kiểm mã trạng thái (đường dẫn chưa có). Lỗi khác trong chính kiểm thử
# (gõ sai, thiếu fixture) sẽ làm đỏ bộ kiểm chứ không bị coi nhầm là "chưa cài".
pytestmark = pytest.mark.xfail(
    strict=True, reason="chờ F19 T011 đến T016: GET và POST /api/mode, POL-013", raises=AssertionError
)

REASON = "Mạng hội trường đã ổn định, chỉ huy cho đổi chế độ"


@pytest.fixture
def client(settings, monkeypatch):
    monkeypatch.setattr(api, "get_settings", lambda: settings)
    with TestClient(api.app) as c:
        yield c


def _post(client, headers, from_mode, to_mode, reason=REASON):
    return client.post(
        "/api/mode", json={"from_mode": from_mode, "to_mode": to_mode, "reason": reason}, headers=headers
    )


def _entries(client, action):
    return [e for e in client.get("/api/ledger").json() if e["action"] == action]


def _mode(client) -> str:
    return client.get("/api/mode").json()["mode"]


def test_get_mode_is_public_and_starts_offline(client):
    r = client.get("/api/mode")  # không gửi danh tính: mọi màn hình đều hiện nhãn chế độ
    assert r.status_code == 200
    body = r.json()
    assert body["mode"] == "OFFLINE"
    assert body["kind"] == "khoi_dong"
    assert body["allowed"] == {"ha": ["truc_xa", "chi_huy", "quan_tri"], "nang": ["chi_huy", "quan_tri"]}


def test_commander_changes_mode_with_exactly_one_ledger_entry(client):
    r = _post(client, CHI_HUY, "OFFLINE", "DEGRADED")
    assert r.status_code == 200
    assert r.json()["mode"] == "DEGRADED"
    assert _mode(client) == "DEGRADED"
    assert client.get("/health").json()["mode"] == "DEGRADED"
    changed = _entries(client, "MODE:DOI")
    assert len(changed) == 1
    assert changed[0]["payload"]["from_mode"] == "OFFLINE"
    assert changed[0]["payload"]["to_mode"] == "DEGRADED"
    assert changed[0]["payload"]["kind"] == "tay"


def test_desk_officer_cannot_raise_the_mode(client):
    r = _post(client, TRUC, "OFFLINE", "ONLINE")
    assert r.status_code == 403
    assert _mode(client) == "OFFLINE"
    assert _entries(client, "MODE:DOI") == []
    assert _entries(client, "POLICY:CHAN")  # cổng chính sách ghi lần chặn


def test_desk_officer_can_lower_the_mode(client):
    assert _post(client, CHI_HUY, "OFFLINE", "ONLINE").status_code == 200
    r = _post(client, TRUC, "ONLINE", "OFFLINE")
    assert r.status_code == 200
    assert _mode(client) == "OFFLINE"
    assert len(_entries(client, "MODE:DOI")) == 2


def test_admin_can_raise_and_lower(client):
    assert _post(client, QUAN_TRI, "OFFLINE", "ONLINE").status_code == 200
    assert _mode(client) == "ONLINE"
    assert _post(client, QUAN_TRI, "ONLINE", "DEGRADED").status_code == 200
    assert _mode(client) == "DEGRADED"


def test_team_lead_cannot_change_the_mode(client):
    assert _post(client, DOI, "OFFLINE", "ONLINE").status_code == 403
    assert _mode(client) == "OFFLINE"


def test_missing_identity_is_401_and_changes_nothing(client):
    r = client.post("/api/mode", json={"from_mode": "OFFLINE", "to_mode": "ONLINE", "reason": REASON})
    assert r.status_code == 401
    assert _mode(client) == "OFFLINE"


def test_stale_from_mode_is_a_conflict_and_is_recorded(client):
    assert _post(client, CHI_HUY, "OFFLINE", "DEGRADED").status_code == 200
    r = _post(client, CHI_HUY, "OFFLINE", "ONLINE")  # người này vẫn thấy OFFLINE
    assert r.status_code == 409
    assert r.json()["mode"] == "DEGRADED"
    assert "DEGRADED" in r.json()["detail"]
    assert _mode(client) == "DEGRADED"
    assert len(_entries(client, "MODE:XUNG_DOT")) == 1
    assert len(_entries(client, "MODE:DOI")) == 1


def test_same_mode_is_ok_and_leaves_no_record(client):
    r = _post(client, CHI_HUY, "OFFLINE", "OFFLINE")
    assert r.status_code == 200
    assert _entries(client, "MODE:DOI") == []


def test_authorization_is_checked_before_the_conflict(client):
    """Spec mục 5: cổng chính sách trước, so `from_mode` sau. Người không có quyền không biết chế độ hiện tại
    và không để lại bản ghi xung đột."""
    assert _post(client, CHI_HUY, "OFFLINE", "DEGRADED").status_code == 200
    for who in (DOI, TRUC):
        r = _post(client, who, "OFFLINE", "ONLINE")  # from_mode cũ và muốn nâng
        assert r.status_code == 403
        assert "mode" not in r.json()
    assert _entries(client, "MODE:XUNG_DOT") == []


@pytest.mark.parametrize("reason", ["", "ab", "   "])
def test_short_reason_is_422_and_changes_nothing(client, reason):
    r = _post(client, CHI_HUY, "OFFLINE", "DEGRADED", reason)
    assert r.status_code == 422
    assert _mode(client) == "OFFLINE"


def test_unknown_mode_is_422(client):
    assert _post(client, CHI_HUY, "OFFLINE", "TURBO").status_code == 422


def test_reason_is_masked_before_it_reaches_the_ledger(client):
    r = _post(client, CHI_HUY, "OFFLINE", "DEGRADED", "Gọi anh Ba 0900000123 báo mạng đã ổn định")
    assert r.status_code == 200
    [changed] = _entries(client, "MODE:DOI")
    assert "0900000123" not in client.get("/api/ledger").text
    assert "[SĐT]" in changed["payload"]["reason"]  # lý do vẫn được ghi, chỉ che phần nhạy cảm
