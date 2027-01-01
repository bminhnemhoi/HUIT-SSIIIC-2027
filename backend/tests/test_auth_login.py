"""F26 T015 (GĐ1): đăng nhập bằng tài khoản cục bộ.

Vai hiệu lực lấy từ tài khoản đã đăng nhập, tiêu đề tự khai bị bỏ qua (AC-F26-15); phiên hết hạn bị từ chối (AC-F26-17);
sai mật khẩu nhiều lần thì khóa tạm và nhật ký ghi lại (AC-F26-18); mật khẩu lưu dạng băm có muối (FR-014); tài khoản
demo bị chặn khi vận hành thật (FR-009). Hợp đồng ở ``specs/026-auth-rbac/contracts/auth-api.md``.

Mật khẩu trong tệp này là chuỗi tổng hợp chỉ dùng cho kiểm thử.
"""

from __future__ import annotations

import io
import json
import secrets
import threading
import time
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr

from cuunan.api import main as api
from cuunan.auth import sessions
from cuunan.auth.accounts import Account, AccountBook, hash_password, verify_password
from cuunan.auth.accounts import main as accounts_cli
from cuunan.config import Settings
from cuunan.domain.enums import ActorKind, Role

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


def test_a_logged_out_cookie_does_not_come_back_in_another_spelling(client: TestClient):
    """Base64 đọc được nhiều cách viết của cùng một chuỗi byte: bản sao cookie thêm dấu ``=`` hay đổi vài bit thừa ở cuối vẫn
    đúng chữ ký, nên phải bị từ chối như chính cookie đã đăng xuất."""
    cookie = login(client, "truc-xa-a").cookies["cuunan_phien"]
    body, _, signature = cookie.partition(".")
    assert client.post("/api/auth/logout").status_code == 204
    client.cookies.clear()
    for copy in (
        cookie,
        cookie + "=",
        cookie + "====",
        f"{body}=.{signature}",
        cookie[:-1] + chr(ord(cookie[-1]) + 1),
    ):
        r = client.get("/api/auth/me", headers={"Cookie": f"cuunan_phien={copy}"})
        assert r.status_code == 401, copy[-6:]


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
    denied = client.post("/api/blind-assessment/mode", json={"on": True, "reason": "thử vai"}, headers=forged)
    assert denied.status_code == 403


def test_headers_alone_are_not_an_identity_in_login_mode(client: TestClient):
    r = client.get("/api/intake/failed", headers={"X-Actor-Id": "truc-xa-a", "X-Actor-Role": "truc_xa"})
    assert r.status_code == 401


def test_wrong_password_and_unknown_user_get_the_same_answer(client: TestClient):
    wrong = login(client, "truc-xa-a", "sai-mat-khau")
    unknown = login(client, "khong-co-ai", PASSWORD)
    assert wrong.status_code == unknown.status_code == 401
    assert wrong.json()["detail"] == unknown.json()["detail"] == "Mã người dùng hoặc mật khẩu không đúng"


def test_a_password_typed_into_the_user_field_never_reaches_the_ledger(client: TestClient):
    assert login(client, "mat-khau-go-nham", "x").status_code == 401
    failures = [e for e in ledger_actions(client) if e.action == "AUTH:DANG_NHAP_SAI"]
    assert failures[-1].payload == {"user_id": None, "tai_khoan_co_that": False, "so_lan": 1}
    assert "mat-khau-go-nham" not in json.dumps([e.payload for e in ledger_actions(client)])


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
    copied = client.cookies.get("cuunan_phien")
    assert client.post("/api/auth/logout").status_code == 204
    assert client.get("/api/auth/me").status_code == 401
    # Bản sao cookie còn hạn (ví dụ bị lộ) cũng không dùng lại được sau khi đăng xuất
    client.cookies.clear()
    client.cookies.set("cuunan_phien", copied)
    assert client.get("/api/auth/me").status_code == 401


def test_logout_with_an_unreadable_cookie_still_answers(client: TestClient):
    for cookie in ("khong-phai-phien", "a.b"):
        r = client.post("/api/auth/logout", headers={"Cookie": f"cuunan_phien={cookie}"})
        assert r.status_code == 204


def test_a_forged_cookie_is_refused(client: TestClient):
    login(client, "truc-xa-a")
    cookie = client.cookies.get("cuunan_phien")
    assert cookie is not None
    body, _, signature = cookie.partition(".")
    client.cookies.clear()  # set() thêm một cookie khác miền chứ không thay cookie thật
    client.cookies.set("cuunan_phien", body + "." + ("A" * len(signature)))
    assert client.get("/api/auth/me").status_code == 401
    client.cookies.clear()
    client.cookies.set("cuunan_phien", cookie)
    assert client.get("/api/auth/me").status_code == 200  # đúng cookie gốc thì vẫn dùng được


# ------------------------------------------------------------------ phiên hết hạn (AC-F26-17)
def test_an_expired_session_is_refused_and_nothing_is_logged_under_it(
    settings: Settings, tmp_path: Path, accounts_file: Path, monkeypatch
):
    configured = login_settings(settings, tmp_path, session_ttl_h=0.5 / 3600)  # nửa giây
    monkeypatch.setattr(api, "get_settings", lambda: configured)
    with TestClient(api.app) as c:
        assert login(c, "chi-huy-a").status_code == 200
        cookie = c.cookies.get("cuunan_phien")
        time.sleep(1.1)
        # Gửi lại đúng cookie cũ: máy chủ phải tự từ chối, không trông vào việc trình duyệt bỏ cookie hết hạn
        c.cookies.clear()
        c.cookies.set("cuunan_phien", cookie)
        me = c.get("/api/auth/me")
        assert me.status_code == 401
        assert me.json()["detail"] == EXPIRED
        before = len(ledger_actions(c))
        r = c.post("/api/blind-assessment/mode", json={"on": True, "reason": "thử hết hạn"})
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


def test_guesses_sent_together_do_not_get_past_the_lock(client: TestClient, monkeypatch):
    """Kiểm mật khẩu mất vài chục mili giây: cả chùm lượt đoán qua chỗ hỏi "đang khóa?" trước khi lượt sai nào được đếm."""
    auth = client.app.state.auth  # pyright: ignore[reportAttributeAccessIssue]
    guesses = [f"doan-{i}" for i in range(7)] + [PASSWORD]
    together, wrong_done = threading.Barrier(len(guesses), timeout=10), threading.Event()
    real = sessions.verify_password

    def slow(password: str, hashed: str) -> bool:
        together.wait()
        if password == PASSWORD:
            assert wrong_done.wait(10)
        return real(password, hashed)

    monkeypatch.setattr(sessions, "verify_password", slow)

    def guess(password: str) -> int:
        try:
            auth.login("truc-xa-a", password, None)
        except sessions.AuthError as exc:
            return exc.status
        return 200

    with ThreadPoolExecutor(len(guesses)) as pool:
        running = [pool.submit(guess, p) for p in guesses]
        wrong = [f.result(20) for f in running[:-1]]
        wrong_done.set()
        assert running[-1].result(20) == 423  # đúng mật khẩu, nhưng tài khoản đã khóa: không nói là đúng
    assert sorted(wrong) == [401] * 3 + [423] * 4
    rows = [e.action for e in ledger_actions(client)]
    assert (rows.count("AUTH:DANG_NHAP_SAI"), rows.count("AUTH:KHOA_TAM")) == (3, 1)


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


def test_a_demo_account_keeps_its_session_during_an_exercise(client: TestClient):
    assert login(client, "demo-truc").status_code == 200
    assert client.get("/api/auth/me").status_code == 200


def test_the_server_refuses_to_start_with_demo_identity_during_actual_operation(
    settings: Settings, monkeypatch
):
    configured = settings.model_copy(
        update={"cap_status": "Actual", "cap_sender": "ban-chi-huy.xa-hoa-thinh", "auth_mode": "demo"}
    )
    monkeypatch.setattr(api, "get_settings", lambda: configured)
    with pytest.raises(RuntimeError, match="đăng nhập"), TestClient(api.app):
        pass


def test_meta_tells_the_page_which_mode_the_server_runs(client: TestClient, settings: Settings, monkeypatch):
    """F26 T024: trang web hỏi ở đây rồi mới quyết định có gửi cookie; phải đọc được khi chưa đăng nhập."""
    assert client.get("/api/meta").json()["auth_mode"] == "login"
    monkeypatch.setattr(api, "get_settings", lambda: settings)
    with TestClient(api.app) as demo:
        assert demo.get("/api/meta").json()["auth_mode"] == "demo"


def test_auth_routes_do_not_exist_in_demo_mode(settings: Settings, monkeypatch):
    monkeypatch.setattr(api, "get_settings", lambda: settings)
    with TestClient(api.app) as c:
        assert (
            c.post("/api/auth/login", json={"user_id": "truc-xa-a", "password": PASSWORD}).status_code == 404
        )
        assert c.get("/api/auth/me").status_code == 404


# ------------------------------------------------------------------ lệnh thêm tài khoản và AUTH:TAI_KHOAN (T019)
def test_the_account_command_writes_a_hash_and_the_server_logs_the_change_once(
    settings: Settings, tmp_path: Path, monkeypatch, capsys
):
    configured = login_settings(settings, tmp_path, persist_ledger=True)
    monkeypatch.setattr("cuunan.config.get_settings", lambda: configured)
    monkeypatch.setattr("sys.stdin", io.StringIO(PASSWORD + "\n"))
    argv = ["add", "--user-id", "chi-huy-moi", "--name", "Chỉ huy thử", "--role", "chi_huy"]
    assert accounts_cli([*argv, "--commune", COMMUNE, "--by", "quan-tri-a", "--password-stdin"]) == 0
    assert PASSWORD not in capsys.readouterr().out
    stored = (tmp_path / "accounts.json").read_text(encoding="utf-8")
    assert PASSWORD not in stored
    account = AccountBook.load(tmp_path / "accounts.json").get("chi-huy-moi")
    assert account is not None
    assert verify_password(PASSWORD, account.password_hash)
    assert account.updated_by == "quan-tri-a"

    monkeypatch.setattr(api, "get_settings", lambda: configured)
    for _ in range(2):  # khởi động hai lần với cùng tệp: chỉ một bản ghi cho một lần sửa
        with TestClient(api.app) as c:
            assert login(c, "chi-huy-moi").status_code == 200
            changes = [e for e in ledger_actions(c) if e.action == "AUTH:TAI_KHOAN"]
    [entry] = changes
    assert (entry.actor_kind, entry.actor_id) == (ActorKind.HUMAN, "quan-tri-a")
    assert entry.payload["roles"] == ["chi_huy"]
    assert entry.payload["cap_nhat_luc"] == account.updated_at.isoformat()
    dumped = json.dumps(entry.payload, ensure_ascii=False)
    assert "scrypt" not in dumped
    assert "Chỉ huy thử" not in dumped


def test_changing_the_password_ends_the_sessions_opened_with_the_old_one(
    settings: Settings, tmp_path: Path, accounts_file: Path, monkeypatch
):
    """Đổi mật khẩu vì nghi lộ thì cookie đang nằm trong tay người khác phải hết dùng được, không đợi hết 8 giờ."""
    configured = login_settings(settings, tmp_path)
    monkeypatch.setattr(api, "get_settings", lambda: configured)
    with TestClient(api.app) as c:
        changed = login(c, "chi-huy-a").cookies["cuunan_phien"]
        untouched = login(c, "truc-xa-a").cookies["cuunan_phien"]
    book = AccountBook.load(accounts_file)
    account = book.get("chi-huy-a")
    assert account is not None
    book.put(account.model_copy(update={"password_hash": hash_password("mat-khau-tong-hop-2")}))
    book.save(accounts_file)
    with TestClient(api.app) as c:  # tệp tài khoản chỉ được đọc lúc khởi động
        old = c.get("/api/auth/me", headers={"Cookie": f"cuunan_phien={changed}"})
        assert (old.status_code, old.json()["detail"]) == (401, EXPIRED)
        assert c.get("/api/auth/me", headers={"Cookie": f"cuunan_phien={untouched}"}).status_code == 200
        assert login(c, "chi-huy-a", "mat-khau-tong-hop-2").status_code == 200
        assert c.get("/api/auth/me").status_code == 200


@pytest.mark.parametrize("command", ["start", "pause", "resume", "seek"])
def test_replay_controls_need_a_session_in_login_mode(client: TestClient, command: str):
    """FR-007, AC-F26-10: phát lại bơm tin tổng hợp vào bàn trực và đổi đồng hồ, nên người chưa đăng nhập không điều khiển
    được. Nút dừng vẫn mở (hướng an toàn, F04)."""
    body = {"to": "2025-11-19T18:00:00+07:00"} if command == "seek" else {"speed": 600}
    refused = client.post(f"/api/replay/{command}", json=body)
    assert (refused.status_code, refused.json()["detail"]) == (401, EXPIRED)
    assert not [e for e in ledger_actions(client) if e.action.startswith("REPLAY:")]
    assert client.post("/api/replay/stop").status_code == 200

    login(client, "chi-huy-a")
    assert client.post(f"/api/replay/{command}", json=body).status_code in {404, 409}  # qua được cổng quyền
