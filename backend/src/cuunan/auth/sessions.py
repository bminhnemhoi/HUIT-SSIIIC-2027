"""Phiên đăng nhập, khóa tạm và xác thực lại (F26 GĐ1, T020, T023; data-model mục 4, 5, 6; research R4, R5, R6).

- Phiên: cookie ``cuunan_phien`` = base64url(JSON) + "." + base64url(HMAC-SHA256(khóa, JSON)). Máy chủ không lưu phiên;
  sai chữ ký, hết hạn, tài khoản đã tắt hay vai không còn trong tài khoản thì 401.
- Khóa tạm: sai mật khẩu ``login_max_failures`` lần liên tiếp thì khóa ``login_lock_min`` phút. Bộ đếm ở bộ nhớ,
  khởi động lại thì về 0 (research R5). Lần sai khi xác thực lại cũng tính vào cùng bộ đếm.
- Xác thực lại: mã ngẫu nhiên gắn với một người và một phương án, dùng một lần, còn hạn ``reauth_ttl_min`` phút.

Thời hạn phiên, khóa tạm và mã xác thực lại theo GIỜ THẬT (``wall_clock``), không theo đồng hồ của ``CommandCenter``
vốn bị trình phát lại tua; bản ghi nhật ký vẫn lấy giờ của ``CommandCenter`` như mọi bản ghi khác.

Không bản ghi nhật ký, thông báo lỗi hay dòng log nào chứa mật khẩu, mã băm, cookie, mã xác thực lại hay tên hiển thị.
"""

from __future__ import annotations

import base64
import binascii
import hashlib
import hmac
import json
import secrets
import threading
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from zoneinfo import ZoneInfo

from cuunan.auth.accounts import Account, AccountBook, burn_time, verify_password
from cuunan.auth.scope import UserScope
from cuunan.config import Settings
from cuunan.domain.enums import ActorKind, Role
from cuunan.domain.state_machine import Actor
from cuunan.ledger.ledger import DecisionLedger

SESSION_COOKIE = "cuunan_phien"
SESSION_VERSION = 2
VN_TZ = ZoneInfo("Asia/Ho_Chi_Minh")

MSG_BAD_LOGIN = "Mã người dùng hoặc mật khẩu không đúng"
MSG_PICK_ROLE = "Vui lòng chọn vai cho phiên này"
MSG_DEMO_IN_ACTUAL = "Không dùng tài khoản demo khi vận hành với dữ liệu thật"
MSG_EXPIRED = "Phiên đăng nhập đã hết hạn, vui lòng đăng nhập lại"
MSG_BAD_PASSWORD = "Mật khẩu không đúng"  # noqa: S105 (câu báo lỗi, không phải mật khẩu)
MSG_NEED_REAUTH = "Cần xác thực lại trước khi duyệt điều động"


def wall_clock() -> datetime:
    return datetime.now(UTC)


class AuthError(Exception):
    """Lỗi trả cho người gọi: mã HTTP và câu tiếng Việt theo ``contracts/auth-api.md``."""

    def __init__(self, status: int, detail: str) -> None:
        super().__init__(detail)
        self.status = status
        self.detail = detail


@dataclass(frozen=True, slots=True)
class Session:
    uid: str
    role: Role
    exp: int  # giây kể từ mốc Unix
    pw: str  # dấu của mật khẩu lúc đăng nhập: đổi mật khẩu thì phiên cũ hết dùng được
    v: int = SESSION_VERSION


def _b64url(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def _unb64url(text: str) -> bytes:
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


class SessionCodec:
    """Ký và đọc nội dung cookie phiên."""

    def __init__(self, secret: bytes) -> None:
        if len(secret) < 32:
            raise ValueError("khóa phiên quá ngắn")
        self._secret = secret

    def _sign(self, body: bytes) -> bytes:
        return hmac.new(self._secret, body, hashlib.sha256).digest()

    def password_mark(self, account: Account) -> str:
        """Có khóa phiên, nên người giữ cookie không dò ngược được mã băm."""
        return _b64url(self._sign(b"mat-khau\0" + account.password_hash.encode("utf-8"))[:16])

    def encode(self, session: Session) -> str:
        body = json.dumps(
            {
                "uid": session.uid,
                "role": session.role.value,
                "exp": session.exp,
                "pw": session.pw,
                "v": session.v,
            },
            separators=(",", ":"),
            sort_keys=True,
        ).encode("utf-8")
        return f"{_b64url(body)}.{_b64url(self._sign(body))}"

    def decode(self, cookie: str, now: datetime) -> Session | None:
        """Phiên hợp lệ và còn hạn, hoặc ``None``. Không phân biệt lý do với người gọi."""
        body_text, sep, sig_text = cookie.partition(".")
        if not sep:
            return None
        try:
            body, signature = _unb64url(body_text), _unb64url(sig_text)
        except (binascii.Error, ValueError):
            return None
        if not hmac.compare_digest(signature, self._sign(body)):
            return None
        if (
            cookie != f"{_b64url(body)}.{_b64url(signature)}"
        ):  # một phiên chỉ có một cách viết, để thu hồi được
            return None
        try:
            data = json.loads(body)
            session = Session(
                uid=str(data["uid"]),
                role=Role(data["role"]),
                exp=int(data["exp"]),
                pw=str(data["pw"]),
                v=int(data["v"]),
            )
        except (ValueError, KeyError, TypeError):
            return None
        if session.v != SESSION_VERSION or session.exp <= int(now.timestamp()):
            return None
        return session


def _locked(until: datetime) -> AuthError:
    return AuthError(423, f"Tài khoản tạm khóa tới {until.astimezone(VN_TZ):%H:%M %d/%m/%Y}")


class LoginGuard:
    """Bộ đếm lần sai liên tiếp và giờ hết khóa theo mã người dùng (bộ nhớ, research R5)."""

    def __init__(self, max_failures: int, lock: timedelta) -> None:
        self._max = max_failures
        self._lock = lock
        self._failures: dict[str, int] = {}
        self._locked_until: dict[str, datetime] = {}
        self._mutex = threading.Lock()

    def locked_until(self, user_id: str, now: datetime) -> datetime | None:
        with self._mutex:
            until = self._locked_until.get(user_id)
            if until is not None and until <= now:
                del self._locked_until[user_id]
                return None
            return until

    def settle(self, user_id: str, ok: bool, now: datetime) -> tuple[int, datetime | None]:
        """Kết luận một lượt kiểm mật khẩu: số lần sai liên tiếp và giờ hết khóa nếu tài khoản đang khóa.

        Kiểm mật khẩu mất thời gian, nên lượt gửi cùng lúc có thể tới đây khi lượt khác đã làm tài khoản bị khóa: lượt đó
        không được tính, đúng hay sai, và trả ``(0, giờ hết khóa)``."""
        with self._mutex:
            held = self._locked_until.get(user_id)
            if held is not None and held > now:
                return 0, held
            if ok:
                self._failures.pop(user_id, None)
                return 0, None
            count = self._failures.get(user_id, 0) + 1
            if count >= self._max:
                self._failures.pop(user_id, None)
                until = now + self._lock
                self._locked_until[user_id] = until
                return count, until
            self._failures[user_id] = count
            return count, None


@dataclass(slots=True)
class _Grant:
    uid: str
    plan_id: str
    expires_at: datetime


class ReauthGrants:
    """Mã xác thực lại (data-model mục 5): gắn một người và một phương án, dùng một lần."""

    def __init__(self, ttl: timedelta) -> None:
        self._ttl = ttl
        self._grants: dict[str, _Grant] = {}
        self._mutex = threading.Lock()

    def issue(self, uid: str, plan_id: str, now: datetime) -> tuple[str, datetime]:
        token = secrets.token_urlsafe(24)
        with self._mutex:
            self._grants = {k: g for k, g in self._grants.items() if g.expires_at > now}
            self._grants[token] = _Grant(uid, plan_id, now + self._ttl)
        return token, now + self._ttl

    def consume(self, token: str | None, uid: str, plan_id: str, now: datetime) -> bool:
        if not token:
            return False
        with self._mutex:
            grant = self._grants.get(token)
            if grant is None or grant.uid != uid or grant.plan_id != plan_id:
                return False
            del self._grants[token]  # dùng một lần, kể cả khi đã hết hạn
            return grant.expires_at > now


@dataclass(frozen=True, slots=True)
class LoginResult:
    account: Account
    role: Role
    cookie: str
    expires_at: datetime


class AuthService:
    """Đăng nhập, đọc phiên và xác thực lại khi ``auth_mode`` là ``login``. Một bản cho mỗi lần khởi động máy chủ."""

    def __init__(
        self,
        settings: Settings,
        book: AccountBook,
        ledger: DecisionLedger,
        ledger_clock: Callable[[], datetime],
        clock: Callable[[], datetime] = wall_clock,
    ) -> None:
        self._settings = settings
        self._book = book
        self._ledger = ledger
        self._ledger_clock = ledger_clock
        self._clock = clock
        self._codec = SessionCodec(settings.session_secret.get_secret_value().encode("utf-8"))
        self._guard = LoginGuard(settings.login_max_failures, timedelta(minutes=settings.login_lock_min))
        self._grants = ReauthGrants(timedelta(minutes=settings.reauth_ttl_min))
        self._ttl = timedelta(hours=settings.session_ttl_h)
        # Phiên đã đăng xuất (băm của cookie → giờ hết hạn): thu hồi ở bộ nhớ tới khi phiên tự hết hạn
        self._revoked: dict[str, int] = {}
        self._revoked_mutex = threading.Lock()

    @property
    def session_ttl(self) -> timedelta:
        return self._ttl

    @staticmethod
    def _cookie_key(cookie: str) -> str:
        return hashlib.sha256(cookie.encode("utf-8")).hexdigest()

    def revoke(self, cookie: str | None) -> None:
        """Đăng xuất: phiên này hết dùng được ngay, kể cả khi ai đó còn giữ bản sao cookie. Mất khi khởi động lại."""
        session = self._codec.decode(cookie, self._clock()) if cookie else None
        if cookie is None or session is None:
            return
        now_s = int(self._clock().timestamp())
        with self._revoked_mutex:
            self._revoked = {k: exp for k, exp in self._revoked.items() if exp > now_s}
            self._revoked[self._cookie_key(cookie)] = session.exp

    def _is_revoked(self, cookie: str) -> bool:
        with self._revoked_mutex:
            return self._cookie_key(cookie) in self._revoked

    def record_account_changes(self) -> int:
        """Ghi ``AUTH:TAI_KHOAN`` cho mỗi tài khoản có lần sửa (``updated_at``) chưa có trong nhật ký; trả số bản ghi.

        Gọi một lần lúc khởi động, khi tệp tài khoản vừa có hiệu lực. Bản ghi không có mật khẩu, mã băm hay tên hiển thị
        (data-model mục 6). Tài khoản sửa tay trong tệp (không có ``updated_by``) ghi với tác nhân hệ thống."""
        seen = {
            (e.payload.get("user_id"), e.payload.get("cap_nhat_luc"))
            for e in self._ledger
            if e.action == "AUTH:TAI_KHOAN"
        }
        written = 0
        for account in self._book:
            changed_at = account.updated_at.isoformat() if account.updated_at else None
            if (account.user_id, changed_at) in seen:
                continue
            payload: dict[str, object] = {
                "user_id": account.user_id,
                "roles": [r.value for r in account.roles],
                "communes": list(account.communes),
                "team_id": account.team_id,
                "is_demo": account.is_demo,
                "disabled": account.disabled,
                "cap_nhat_luc": changed_at,
            }
            human = account.updated_by is not None
            self._ledger.append(
                actor_kind=ActorKind.HUMAN if human else ActorKind.SYSTEM,
                actor_id=account.updated_by or "auth",
                action="AUTH:TAI_KHOAN",
                payload=(payload | {"role": Role.QUAN_TRI.value}) if human else payload,
                at=self._ledger_clock(),
            )
            written += 1
        return written

    @property
    def actual_operation(self) -> bool:
        return self._settings.cap_status == "Actual"

    def account(self, user_id: str) -> Account | None:
        return self._book.get(user_id)

    def _check_password(self, user_id: str, account: Account | None, password: str) -> bool:
        """Kiểm mật khẩu; sai thì ghi ``AUTH:DANG_NHAP_SAI`` và, khi đủ ngưỡng, ``AUTH:KHOA_TAM``."""
        now = self._clock()
        if until := self._guard.locked_until(user_id, now):
            burn_time(password)
            raise _locked(until)
        if account is None:
            burn_time(password)  # mã người dùng không có thật tốn cùng thời gian như mật khẩu sai
            ok = False
        else:
            ok = verify_password(password, account.password_hash) and not account.disabled
        count, locked = self._guard.settle(user_id, ok, now)
        if locked is not None and not count:
            raise _locked(locked)
        if ok:
            return True
        # Mã không có thật không vào nhật ký: người dùng hay gõ nhầm mật khẩu vào ô mã, và nhật ký không xóa được.
        who: dict[str, object] = (
            {"user_id": user_id} if account is not None else {"user_id": None, "tai_khoan_co_that": False}
        )
        self._ledger.append(
            actor_kind=ActorKind.SYSTEM,
            actor_id="auth",
            action="AUTH:DANG_NHAP_SAI",
            payload=who | {"so_lan": count},
            at=self._ledger_clock(),
        )
        if locked is not None:
            self._ledger.append(
                actor_kind=ActorKind.SYSTEM,
                actor_id="auth",
                action="AUTH:KHOA_TAM",
                payload=who | {"het_khoa_luc": locked.isoformat()},
                at=self._ledger_clock(),
            )
        return False

    def login(self, user_id: str, password: str, role: Role | None) -> LoginResult:
        account = self._book.get(user_id)
        if not self._check_password(user_id, account, password):
            raise AuthError(401, MSG_BAD_LOGIN)
        assert account is not None
        if account.is_demo and self.actual_operation:
            raise AuthError(403, MSG_DEMO_IN_ACTUAL)
        if role is None:
            if len(account.roles) != 1:
                raise AuthError(400, MSG_PICK_ROLE)
            role = account.roles[0]
        elif role not in account.roles:
            raise AuthError(400, MSG_PICK_ROLE)
        expires_at = (self._clock() + self._ttl).replace(microsecond=0)
        cookie = self._codec.encode(
            Session(
                uid=account.user_id,
                role=role,
                exp=int(expires_at.timestamp()),
                pw=self._codec.password_mark(account),
            )
        )
        return LoginResult(account, role, cookie, expires_at)

    def session_actor(self, cookie: str | None) -> tuple[Actor, Account, datetime]:
        """Người gọi theo cookie phiên; mọi trường hợp không dùng được đều là 401 cùng một câu (AC-F26-17)."""
        session = self._codec.decode(cookie, self._clock()) if cookie else None
        account = self._book.get(session.uid) if session is not None else None
        if (
            cookie is None
            or session is None
            or self._is_revoked(cookie)
            or account is None
            or account.disabled
            or session.pw != self._codec.password_mark(account)
            or session.role not in account.roles
            or (account.is_demo and self.actual_operation)
        ):
            raise AuthError(401, MSG_EXPIRED)
        return (
            Actor(ActorKind.HUMAN, account.user_id, session.role),
            account,
            datetime.fromtimestamp(session.exp, UTC),
        )

    def reauth(self, actor: Actor, password: str, plan_id: str) -> tuple[str, datetime]:
        """Cấp mã xác thực lại cho ``plan_id`` (người gọi đã qua kiểm vai ``plan.decide``)."""
        account = self._book.get(actor.actor_id)
        if not self._check_password(actor.actor_id, account, password):
            raise AuthError(401, MSG_BAD_PASSWORD)
        token, expires_at = self._grants.issue(actor.actor_id, plan_id, self._clock())
        self._ledger.append(
            actor_kind=ActorKind.HUMAN,
            actor_id=actor.actor_id,
            action="AUTH:XAC_THUC_LAI",
            payload={"plan_id": plan_id},
            at=self._ledger_clock(),
        )
        return token, expires_at

    def consume_reauth(self, actor: Actor, plan_id: str, token: str | None) -> bool:
        return self._grants.consume(token, actor.actor_id, plan_id, self._clock())

    def scope_of(self, actor: Actor) -> UserScope | None:
        """Phạm vi xã hoặc đội của người đăng nhập (T022, T010). ``None`` cho hệ thống, mô hình và lời gọi trong máy
        không gắn tài khoản: các lời gọi đó không đi qua phiên đăng nhập."""
        if actor.kind != ActorKind.HUMAN:
            return None
        account = self._book.get(actor.actor_id)
        if account is None:
            return None
        team_id = account.team_id if actor.role == Role.DOI_TRUONG else None
        return UserScope(frozenset(account.communes), team_id)
