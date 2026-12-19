"""F26 T009 (AC-F26-08): ở chế độ đăng nhập, mọi điểm đọc không công khai đòi phiên và kiểm vai.

Ở chế độ demo, điểm đọc giữ như cũ: danh tính chỉ là tiêu đề tự khai (ai cũng gõ được), nên kiểm vai ở điểm đọc không
thêm an toàn nào mà làm hỏng giao diện đang đọc không kèm danh tính (F12-T059 làm phía giao diện).
"""

from __future__ import annotations

import re
from collections.abc import Iterator
from pathlib import Path

import anyio
import pytest
from fastapi.testclient import TestClient

from cuunan.api import main as api
from cuunan.config import Settings
from cuunan.domain.enums import Role
from tests.intake_helpers import submit
from tests.test_auth_login import EXPIRED, ledger_actions, login, login_settings, make_account, write_accounts
from tests.test_center_flow import MSG_A
from tests.test_rbac_routes import EXEMPT, PUBLIC_NOW, _routes

# Điểm đọc tự kiểm danh tính theo cách riêng: phiên của chính người gọi
OWN_SESSION = {("GET", "/api/auth/me")}
READS = sorted(
    (m, p) for (m, p) in _routes() if m == "GET" and (m, p) not in PUBLIC_NOW | EXEMPT | OWN_SESSION
)


def _concrete(path: str) -> str:
    return re.sub(r"\{[^}]+\}", "khong-co", path)


@pytest.fixture
def login_client(settings: Settings, tmp_path: Path, monkeypatch) -> Iterator[TestClient]:
    write_accounts(
        tmp_path / "accounts.json",
        make_account("truc-xa-a", Role.TRUC_XA),
        make_account("doi-truong-a", Role.DOI_TRUONG, team_id="DOI-01"),
    )
    configured = login_settings(settings, tmp_path)
    monkeypatch.setattr(api, "get_settings", lambda: configured)
    with TestClient(api.app) as c:
        yield c


def test_the_audit_sees_the_reads():
    assert len(READS) >= 40, "bộ duyệt không thấy điểm đọc; cách liệt kê điểm vào đã đổi"


@pytest.mark.parametrize(("method", "path"), READS, ids=[f"{m} {p}" for m, p in READS])
def test_every_read_needs_a_session_in_login_mode(login_client: TestClient, method: str, path: str):
    r = login_client.request(method, _concrete(path))
    assert r.status_code == 401, f"{path}: {r.status_code} {r.text[:120]}"
    assert r.json()["detail"] == EXPIRED


def test_a_read_outside_the_role_is_refused_and_logged(login_client: TestClient):
    assert login(login_client, "doi-truong-a").status_code == 200
    r = login_client.get("/api/ledger")
    assert r.status_code == 403
    assert r.json()["op"] == "ledger.read"
    denials = [e for e in ledger_actions(login_client) if e.action == "AUTH:TU_CHOI"]
    assert [(e.actor_id, e.payload["op"]) for e in denials] == [("doi-truong-a", "ledger.read")]


def test_a_read_inside_the_role_works(login_client: TestClient):
    assert login(login_client, "truc-xa-a").status_code == 200
    assert login_client.get("/api/incidents").status_code == 200
    assert login_client.get("/api/ledger").status_code == 200
    assert login_client.get("/api/mode").status_code == 200


def test_demo_mode_reads_are_unchanged(settings: Settings, monkeypatch):
    monkeypatch.setattr(api, "get_settings", lambda: settings)
    with TestClient(api.app) as c:
        for path in ("/api/incidents", "/api/ledger", "/api/mode", "/api/teams", "/api/reviews"):
            assert c.get(path).status_code == 200, path


def _stream_status(client: TestClient, path: str) -> int:
    """Mã trạng thái của một điểm trả luồng, rồi ngắt kết nối ngay.

    ``TestClient`` chờ đọc hết thân trả lời, nên với luồng sự kiện đang mở nó chờ mãi. Ở đây gọi ứng dụng ASGI trực tiếp
    trong vòng sự kiện của ``TestClient`` (cùng nơi chạy lifespan), lấy mã ở ``http.response.start`` rồi gửi
    ``http.disconnect``; có hạn 10 giây để kiểm thử đỏ chứ không treo khi luồng mở mà không cần phiên."""

    async def run() -> int:
        seen: dict[str, int] = {}
        started = anyio.Event()
        asked = False

        async def receive() -> dict[str, object]:
            nonlocal asked
            if not asked:
                asked = True
                return {"type": "http.request", "body": b"", "more_body": False}
            await started.wait()
            return {"type": "http.disconnect"}

        async def send(message: dict[str, object]) -> None:
            if message["type"] == "http.response.start":
                seen["status"] = int(message["status"])  # type: ignore[arg-type]
                started.set()

        scope = {
            "type": "http",
            "asgi": {"version": "3.0"},
            "http_version": "1.1",
            "method": "GET",
            "scheme": "http",
            "path": path,
            "raw_path": path.encode(),
            "query_string": b"",
            "root_path": "",
            "headers": [(b"host", b"testserver")],
            "client": ("testclient", 50000),
            "server": ("testserver", 80),
        }
        with anyio.move_on_after(10):
            await client.app(scope, receive, send)
        return seen.get("status", 0)

    return client.portal.call(run)  # type: ignore[union-attr]


def test_the_event_stream_needs_a_session_in_login_mode(login_client: TestClient):
    """AC-F26-08: luồng sự kiện cũng đòi phiên (phía giao diện mở luồng kèm cookie là việc của F12-T059)."""
    assert _stream_status(login_client, "/api/events") == 401


def test_citizen_routes_work_without_a_session_in_login_mode(login_client: TestClient):
    """AC-F26-09: người dân không có tài khoản; gửi tin, tra mã phiếu và tình trạng máy chủ vẫn không cần phiên."""
    assert login_client.get("/health").status_code == 200
    posted = submit(login_client, {"text": MSG_A, "phone": "0900000123"})
    ticket = login_client.get(f"/api/tickets/{posted['ticket_code']}")
    assert ticket.status_code == 200
    assert "0900000123" not in ticket.text
