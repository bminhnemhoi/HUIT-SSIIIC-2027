"""F26 T015 (GĐ1): đăng nhập bằng tài khoản cục bộ.

Vai hiệu lực lấy từ tài khoản đã đăng nhập, tiêu đề tự khai bị bỏ qua (AC-F26-15); phiên hết hạn bị từ chối (AC-F26-17);
sai mật khẩu nhiều lần thì khóa tạm và nhật ký ghi lại (AC-F26-18); mật khẩu lưu dạng băm có muối (FR-014); tài khoản
demo bị chặn khi vận hành thật (FR-009). Hợp đồng ở ``specs/026-auth-rbac/contracts/auth-api.md``.

Mật khẩu trong tệp này là chuỗi tổng hợp chỉ dùng cho kiểm thử.
"""

from __future__ import annotations

import json
import secrets
import time
from collections.abc import Iterator
from pathlib import Path

import pytest
from cuunan.auth.accounts import Account, AccountBook, hash_password, verify_password
from fastapi.testclient import TestClient
from pydantic import SecretStr

from cuunan.api import main as api
from cuunan.config import Settings
from cuunan.domain.enums import Role

PASSWORD = "mat-khau-tong-hop-1"
SECRET = secrets.token_urlsafe(32)  # khóa phiên sinh lúc chạy kiểm thử, không nằm trong kho mã
COMMUNE = "22276"
EXPIRED = "Phiên đăng nhập đã hết hạn, vui lòng đăng nhập lại"


def make_account(user_id: str, *roles: Role, team_id: str | None = None, is_demo: bool = False) -> Account:
    return Account(
        user_id=user_id,
        display_name=f"Người dùng {user_id}",
        roles=list(roles),
        communes=[COMMUNE],
        team_id=team_id,
        password_hash=hash_password(PASSWORD),
        is_demo=is_demo,
    )


def write_accounts(path: Path, *accounts: Account) -> None:
    book = AccountBook()
    for account in accounts:
        book.put(account)
    book.save(path)


def login_settings(settings: Settings, tmp_path: Path, **overrides: object) -> Settings:
    update: dict[str, object] = {
        "auth_mode": "login",
        "session_secret": SecretStr(SECRET),
        "accounts_path": tmp_path / "accounts.json",
        "login_max_failures": 3,
        **overrides,
    }
    return settings.model_copy(update=update)


def write_default_accounts(path: Path) -> Path:
    write_accounts(
        path,
        make_account("truc-xa-a", Role.TRUC_XA),
        make_account("chi-huy-a", Role.CHI_HUY),
        make_account("hai-vai", Role.TRUC_XA, Role.CHI_HUY),
        make_account("demo-truc", Role.TRUC_XA, is_demo=True),
    )
    return path


@pytest.fixture
def accounts_file(tmp_path: Path) -> Path:
    return write_default_accounts(tmp_path / "accounts.json")


@pytest.fixture
def client(settings: Settings, tmp_path: Path, accounts_file: Path, monkeypatch) -> Iterator[TestClient]:
    configured = login_settings(settings, tmp_path)
    monkeypatch.setattr(api, "get_settings", lambda: configured)
    with TestClient(api.app) as c:
        yield c


def login(client: TestClient, user_id: str, password: str = PASSWORD, role: str | None = None):
    body: dict[str, object] = {"user_id": user_id, "password": password}
    if role is not None:
        body["role"] = role
    return client.post("/api/auth/login", json=body)


def ledger_actions(client: TestClient) -> list:
    return list(client.app.state.center.ledger)  # pyright: ignore


# ------------------------------------------------------------------ mật khẩu lưu dạng băm có muối (FR-014)
def test_password_is_stored_as_a_salted_hash(accounts_file: Path):
    first, second = hash_password(PASSWORD), hash_password(PASSWORD)
    assert first.startswith("scrypt$")
    assert second.startswith("scrypt$")
    assert first != second  # muối ngẫu nhiên cho mỗi lần băm
    assert verify_password(PASSWORD, first)
    assert not verify_password(PASSWORD + "x", first)
    on_disk = accounts_file.read_text(encoding="utf-8")
    assert PASSWORD not in on_disk
    rows = json.loads(on_disk)
    assert all(row["password_hash"].startswith("scrypt$") for row in rows)


def test_account_contract_rejects_a_team_leader_without_a_team():
    with pytest.raises(ValueError):
        make_account("doi-truong-a", Role.DOI_TRUONG)


# ------------------------------------------------------------------ vai lấy từ tài khoản (AC-F26-15)
def test_role_comes_from_the_account_not_the_header(client: TestClient):
    r = login(client, "truc-xa-a")
    assert r.status_code == 200
    assert r.json()["role"] == "truc_xa"
    assert "cuunan_phien" in r.cookies

    forged = {"X-Actor-Id": "chi-huy-gia", "X-Actor-Role": "chi_huy"}
    me = client.get("/api/auth/me", headers=forged)
    assert me.status_code == 200
    assert (me.json()["user_id"], me.json()["role"]) == ("truc-xa-a", "truc_xa")

    # Thao tác chỉ dành cho chỉ huy: tiêu đề tự khai "chi_huy" không làm người trực thành chỉ huy.
    denied = client.post("/api/blind-mode", json={"enabled": True}, headers=forged)
    assert denied.status_code == 403


def test_headers_alone_are_not_an_identity_in_login_mode(client: TestClient):
    r = client.get("/api/intake/failed", headers={"X-Actor-Id": "truc-xa-a", "X-Actor-Role": "truc_xa"})
    assert r.status_code == 401


def test_wrong_password_and_unknown_user_get_the_same_answer(client: TestClient):
    wrong = login(client, "truc-xa-a", "sai-mat-khau")
    unknown = login(client, "khong-co-ai", PASSWORD)
    assert wrong.status_code == unknown.status_code == 401
    assert wrong.json()["detail"] == unknown.json()["detail"] == "Mã người dùng hoặc mật khẩu không đúng"


def test_an_account_with_two_roles_must_pick_one(client: TestClient):
    r = login(client, "hai-vai")
    assert r.status_code == 400
    assert r.json()["detail"] == "Vui lòng chọn vai cho phiên này"
    assert login(client, "hai-vai", role="doi_truong").status_code == 400
    ok = login(client, "hai-vai", role="chi_huy")
    assert ok.status_code == 200
    assert ok.json()["role"] == "chi_huy"


def test_logout_ends_the_session(client: TestClient):
    login(client, "chi-huy-a")
    assert client.get("/api/auth/me").status_code == 200
    assert client.post("/api/auth/logout").status_code == 204
    assert client.get("/api/auth/me").status_code == 401


def test_a_forged_cookie_is_refused(client: TestClient):
    login(client, "truc-xa-a")
    cookie = client.cookies.get("cuunan_phien")
    assert cookie is not None
    body, _, signature = cookie.partition(".")
    client.cookies.set("cuunan_phien", body + "." + ("A" * len(signature)))
    assert client.get("/api/auth/me").status_code == 401


# ------------------------------------------------------------------ phiên hết hạn (AC-F26-17)
def test_an_expired_session_is_refused_and_nothing_is_logged_under_it(
    settings: Settings, tmp_path: Path, accounts_file: Path, monkeypatch
):
    configured = login_settings(settings, tmp_path, session_ttl_h=0.5 / 3600)  # nửa giây
    monkeypatch.setattr(api, "get_settings", lambda: configured)
    with TestClient(api.app) as c:
        assert login(c, "chi-huy-a").status_code == 200
        time.sleep(1.1)
        me = c.get("/api/auth/me")
        assert me.status_code == 401
        assert me.json()["detail"] == EXPIRED
        before = len(ledger_actions(c))
        r = c.post("/api/blind-mode", json={"enabled": True})
        assert r.status_code == 401
        assert r.json()["detail"] == EXPIRED
        assert all(e.actor_id != "chi-huy-a" for e in ledger_actions(c)[before:])


# ------------------------------------------------------------------ khóa tạm sau nhiều lần sai (AC-F26-18)
def test_repeated_failures_lock_the_account_and_are_logged(client: TestClient):
    for _ in range(3):
        assert login(client, "truc-xa-a", "sai-mat-khau").status_code == 401
    locked = login(client, "truc-xa-a")  # đúng mật khẩu vẫn bị chặn khi đang khóa
    assert locked.status_code == 423
    assert locked.json()["detail"].startswith("Tài khoản tạm khóa tới ")

    entries = ledger_actions(client)
    failures = [e for e in entries if e.action == "AUTH:DANG_NHAP_SAI"]
    locks = [e for e in entries if e.action == "AUTH:KHOA_TAM"]
    assert [e.payload["so_lan"] for e in failures] == [1, 2, 3]
    assert len(locks) == 1
    assert locks[0].payload["user_id"] == "truc-xa-a"
    dumped = json.dumps([e.payload for e in entries], ensure_ascii=False)
    assert PASSWORD not in dumped
    assert "sai-mat-khau" not in dumped
    # Tài khoản khác không bị ảnh hưởng.
    assert login(client, "chi-huy-a").status_code == 200


# ------------------------------------------------------------------ danh tính demo khi vận hành thật (FR-009)
def test_a_demo_account_cannot_log_in_during_actual_operation(
    settings: Settings, tmp_path: Path, accounts_file: Path, monkeypatch
):
    configured = login_settings(
        settings, tmp_path, cap_status="Actual", cap_sender="ban-chi-huy.xa-hoa-thinh"
    )
    monkeypatch.setattr(api, "get_settings", lambda: configured)
    with TestClient(api.app) as c:
        r = login(c, "demo-truc")
        assert r.status_code == 403
        assert r.json()["detail"] == "Không dùng tài khoản demo khi vận hành với dữ liệu thật"
        assert login(c, "truc-xa-a").status_code == 200


def test_the_server_refuses_to_start_with_demo_identity_during_actual_operation(
    settings: Settings, monkeypatch
):
    configured = settings.model_copy(
        update={"cap_status": "Actual", "cap_sender": "ban-chi-huy.xa-hoa-thinh", "auth_mode": "demo"}
    )
    monkeypatch.setattr(api, "get_settings", lambda: configured)
    with pytest.raises(RuntimeError, match="đăng nhập"), TestClient(api.app):
        pass


def test_auth_routes_do_not_exist_in_demo_mode(settings: Settings, monkeypatch):
    monkeypatch.setattr(api, "get_settings", lambda: settings)
    with TestClient(api.app) as c:
        assert (
            c.post("/api/auth/login", json={"user_id": "truc-xa-a", "password": PASSWORD}).status_code == 404
        )
        assert c.get("/api/auth/me").status_code == 404
