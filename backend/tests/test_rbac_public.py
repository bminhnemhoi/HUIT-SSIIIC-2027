"""Điểm vào công khai của F26 (T007): dùng được khi không có danh tính, và không lộ dữ liệu cá nhân.

Hai kiểm thử đầu khóa hành vi đang đúng ở GĐ0 (xanh trên mã hiện tại). `test_public_routes_listed` chờ F26 T009
(`PUBLIC_ROUTES` ở `backend/src/cuunan/api/main.py`); nó là xfail strict nên sẽ đỏ ngay khi T009 xong mà chưa gỡ dấu.
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from cuunan.api import main as api
from tests.test_center_flow import MSG_A

# Danh sách theo F26 data-model.md mục 1. `POST /api/auth/login` chỉ có từ GĐ1 (T020), `GET /docs` và
# `GET /openapi.json` do FastAPI tạo.
SPEC_PUBLIC_ROUTES = {
    ("GET", "/health"),
    ("GET", "/api/meta"),
    ("GET", "/api/reference/flood-zones"),
    ("POST", "/api/messages"),
    ("GET", "/api/tickets/{code}"),
    ("POST", "/api/auth/login"),
    ("GET", "/docs"),
    ("GET", "/openapi.json"),
}
PHONE = "0900000123"


@pytest.fixture
def client(settings, monkeypatch):
    monkeypatch.setattr(api, "get_settings", lambda: settings)
    with TestClient(api.app) as c:
        yield c


def test_public_routes_work_without_identity(client):
    """Không gửi tiêu đề danh tính nào: gửi tin, tra cứu phiếu, tình trạng máy chủ, danh mục vùng ngập đều dùng được."""
    assert client.get("/health").status_code == 200
    assert client.get("/api/meta").status_code == 200
    assert client.get("/api/reference/flood-zones").status_code == 200
    posted = client.post("/api/messages", json={"text": MSG_A, "channel": "web"})
    assert posted.status_code == 201
    assert client.get(f"/api/tickets/{posted.json()['ticket_code']}").status_code == 200


def test_ticket_lookup_has_no_personal_data(client):
    """AC-F26-09: tra cứu theo mã phiếu chỉ trả mã, trạng thái và giờ cập nhật; không có số điện thoại, nơi ở, tọa độ."""
    posted = client.post("/api/messages", json={"text": MSG_A, "channel": "web", "phone": PHONE}).json()
    r = client.get(f"/api/tickets/{posted['ticket_code']}")
    assert r.status_code == 200
    body = r.json()
    assert set(body) == {
        "ticket_code",
        "status_vi",
        "updated_at",
        "merged_into",
    }  # merged_into: mã phiếu công khai (F09 GĐ1)
    text = r.text
    for secret in (PHONE, "Mỹ Xuân", "Hòa Thịnh", "85 tuổi"):
        assert secret in MSG_A, f"{secret!r} phải có trong tin gửi, nếu không kiểm tra này vô nghĩa"
        assert secret not in text, secret


def test_unknown_ticket_code_is_404_and_leaks_nothing(client):
    """Mã không có thì 404; thân phản hồi không kể gì về sự vụ khác (kể cả khi đã có sự vụ trong kho)."""
    client.post("/api/messages", json={"text": MSG_A, "channel": "web", "phone": PHONE})
    r = client.get("/api/tickets/ZZZ999")
    assert r.status_code == 404
    for secret in (PHONE, "Mỹ Xuân", "Hòa Thịnh", "85 tuổi"):
        assert secret in MSG_A
        assert secret not in r.text


@pytest.mark.xfail(strict=True, reason="chờ F26 T009: khai báo PUBLIC_ROUTES", raises=ImportError)
def test_public_routes_listed():
    from cuunan.api.main import PUBLIC_ROUTES  # type: ignore[attr-defined]

    assert {(m.upper(), p) for m, p in PUBLIC_ROUTES} == SPEC_PUBLIC_ROUTES
