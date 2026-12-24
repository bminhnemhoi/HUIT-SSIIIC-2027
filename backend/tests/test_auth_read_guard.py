"""F26 T009 (AC-F26-08): ở chế độ đăng nhập, mọi điểm đọc không công khai đòi phiên và kiểm vai.

Ở chế độ demo, điểm đọc giữ như cũ: danh tính chỉ là tiêu đề tự khai (ai cũng gõ được), nên kiểm vai ở điểm đọc không
thêm an toàn nào mà làm hỏng giao diện đang đọc không kèm danh tính (F12-T059 làm phía giao diện).
"""

from __future__ import annotations

import re
import threading
import time
from collections.abc import Iterator
from datetime import timedelta
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from cuunan.api import main as api
from cuunan.auth.sessions import SESSION_COOKIE
from cuunan.config import Settings
from cuunan.domain.enums import ActorKind, Channel, Role
from cuunan.domain.state_machine import Actor
from cuunan.policy import PolicyViolationError
from tests.asgi_stream import read_stream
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
        make_account("chi-huy-a", Role.CHI_HUY),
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


def _released_cap_url(client: TestClient, commander_id: str) -> str:
    center = client.app.state.center  # pyright: ignore
    commander = Actor(ActorKind.HUMAN, commander_id, Role.CHI_HUY)
    with pytest.raises(PolicyViolationError) as asked:
        center.export_cap(commander)
    action_id = asked.value.pending_action_id
    center.decide_pending(action_id, True, "đã đối chiếu", commander)
    return f"/api/policy/pending/{action_id}/result"


def test_a_released_report_has_one_role_rule_on_both_doors(login_client: TestClient):
    """Bản CAP phát hành từ hàng chờ (F18 T044) là báo cáo: vai không được xem báo cáo thì cũng không tải được ở đó."""
    url = _released_cap_url(login_client, "chi-huy-a")
    login(login_client, "doi-truong-a")
    assert login_client.get("/api/reports/cap").status_code == 403
    assert login_client.get(url).status_code == 403
    login_client.post("/api/auth/logout")
    login(login_client, "truc-xa-a")
    assert login_client.get(url).status_code == 200


def test_a_released_report_of_the_whole_station_is_closed_to_one_commune(login_client: TestClient):
    """Bản của cả trạm (người lập không theo xã) mang tọa độ P1, P2 của xã khác: tài khoản một xã không tải được."""
    url = _released_cap_url(login_client, "chi-huy-tram")
    login(login_client, "truc-xa-a")
    assert login_client.get(url).status_code == 403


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


def test_the_event_stream_needs_a_session_in_login_mode(login_client: TestClient):
    """AC-F26-08: luồng sự kiện cũng đòi phiên (phía giao diện mở luồng kèm cookie là việc của F12-T059)."""
    assert read_stream(login_client, "/api/events").status == 401


def _ticket_seen_by_an_open_stream(client: TestClient, monkeypatch, before_the_message) -> bool:
    """Mở luồng bằng phiên của ``client``, chạy ``before_the_message`` khi luồng đang mở, rồi có một sự vụ mới. Trả luồng
    ấy có nhận được sự vụ mới không."""
    monkeypatch.setattr(api, "SSE_POLL_S", 0.05)
    center = client.app.state.center  # pyright: ignore
    seen: list[str] = []

    def later() -> None:
        before_the_message()
        time.sleep(0.3)  # vài chu kỳ đọc bộ đệm: luồng có dịp thấy phiên đã hết
        seen.append(center.ingest(MSG_A, Channel.ZALO).incident_id)

    timer = threading.Timer(0.4, later)
    timer.start()
    got = read_stream(client, "/api/events", seconds=2.0)
    timer.join()
    assert got.status == 200
    assert "stream.hello" in got.text
    return seen[0] in got.text


def test_an_open_stream_keeps_running_while_the_session_is_good(login_client: TestClient, monkeypatch):
    assert login(login_client, "truc-xa-a").status_code == 200
    assert _ticket_seen_by_an_open_stream(login_client, monkeypatch, lambda: None)


def test_an_open_stream_ends_when_the_user_logs_out(login_client: TestClient, monkeypatch):
    """F12 T059: đăng xuất thì luồng đang mở cũng dừng, không chuyển tiếp sự vụ cho màn hình không còn ai đăng nhập."""
    assert login(login_client, "truc-xa-a").status_code == 200
    auth = login_client.app.state.auth  # pyright: ignore
    cookie = login_client.cookies.get(SESSION_COOKIE)
    assert not _ticket_seen_by_an_open_stream(login_client, monkeypatch, lambda: auth.revoke(cookie))


def test_an_open_stream_ends_when_the_session_expires(login_client: TestClient, monkeypatch):
    assert login(login_client, "truc-xa-a").status_code == 200
    auth = login_client.app.state.auth  # pyright: ignore
    later = auth._clock() + auth.session_ttl + timedelta(minutes=1)
    assert not _ticket_seen_by_an_open_stream(
        login_client, monkeypatch, lambda: monkeypatch.setattr(auth, "_clock", lambda: later)
    )


@pytest.mark.parametrize("mode", ["login", "demo"])
def test_the_browser_may_send_its_session_cookie_only_in_login_mode(
    settings: Settings, tmp_path: Path, monkeypatch, mode: str
):
    """Bàn trực chạy ở cổng khác với API: trình duyệt chỉ gửi cookie phiên (kể cả cho luồng sự kiện mở với
    ``withCredentials``) khi máy chủ nêu đích danh nguồn và cho phép kèm danh tính. Nguồn lạ thì không bao giờ."""
    write_accounts(tmp_path / "accounts.json", make_account("truc-xa-a", Role.TRUC_XA))
    configured = login_settings(settings, tmp_path) if mode == "login" else settings
    monkeypatch.setattr(api, "get_settings", lambda: configured)
    monkeypatch.setattr(api.app, "middleware_stack", None)  # dựng lại chuỗi middleware theo cấu hình này
    origin = configured.cors_origins[0]
    with TestClient(api.app) as c:
        ok = c.get("/health", headers={"Origin": origin})
        assert ok.headers["access-control-allow-origin"] == origin
        assert ok.headers.get("access-control-allow-credentials") == ("true" if mode == "login" else None)
        other = c.get("/health", headers={"Origin": "http://la-lam.example"})
        assert "access-control-allow-origin" not in other.headers


def test_citizen_routes_work_without_a_session_in_login_mode(login_client: TestClient):
    """AC-F26-09: người dân không có tài khoản; gửi tin, tra mã phiếu và tình trạng máy chủ vẫn không cần phiên."""
    assert login_client.get("/health").status_code == 200
    posted = submit(login_client, {"text": MSG_A, "phone": "0900000123"})
    ticket = login_client.get(f"/api/tickets/{posted['ticket_code']}")
    assert ticket.status_code == 200
    assert "0900000123" not in ticket.text
