"""Tài khoản cục bộ cho chế độ đăng nhập (F26 GĐ1, T019; ``specs/026-auth-rbac/data-model.md`` mục 2, research R5).

Tài khoản nằm trong ``<state_dir>/accounts.json`` (ngoài kho mã, thư mục ``backend/.state/`` đã có trong ``.gitignore``).
Máy chủ chỉ đọc tệp lúc khởi động; thêm hay sửa tài khoản bằng lệnh ``cuunan-account`` rồi khởi động lại máy chủ.

Lệnh không ghi nhật ký quyết định: kho nhật ký SQLite chỉ có một người ghi là máy chủ, ghi chen từ tiến trình khác sẽ
giành số thứ tự của chuỗi. Lệnh ghi ``updated_by`` và ``updated_at`` vào tài khoản; lúc khởi động, máy chủ ghi
``AUTH:TAI_KHOAN`` cho mỗi lần sửa chưa có trong nhật ký, tức đúng lúc thay đổi có hiệu lực
(``AuthService.record_account_changes``).

Mật khẩu băm bằng ``hashlib.scrypt`` của thư viện chuẩn, muối ngẫu nhiên 16 byte cho mỗi lần băm, lưu dạng
``scrypt$n$r$p$<muối base64>$<băm base64>``. Không nơi nào giữ mật khẩu gốc.
"""

from __future__ import annotations

import argparse
import base64
import getpass
import hashlib
import hmac
import json
import os
import secrets
import sys
import tempfile
from collections.abc import Iterator
from datetime import UTC, datetime
from pathlib import Path
from typing import Annotated

from pydantic import AwareDatetime, Field, StringConstraints, TypeAdapter, field_validator, model_validator

from cuunan.domain.enums import Role
from cuunan.domain.models import Strict
from cuunan.stdio import vietnamese_output

# research R5: n=2**14, r=8, p=1 (khoảng 16 MB bộ nhớ mỗi lần băm) [Mục tiêu: dưới 0,5 giây trên laptop demo, chưa đo]
SCRYPT_N = 2**14
SCRYPT_R = 8
SCRYPT_P = 1
_SALT_BYTES = 16
_KEY_BYTES = 32
_MAXMEM = 64 * 1024 * 1024

UserId = Annotated[str, StringConstraints(pattern=r"^[a-z0-9-]{3,64}$")]


def _b64(raw: bytes) -> str:
    return base64.b64encode(raw).decode("ascii")


def _scrypt(password: str, salt: bytes, n: int, r: int, p: int) -> bytes:
    return hashlib.scrypt(
        password.encode("utf-8"), salt=salt, n=n, r=r, p=p, maxmem=_MAXMEM, dklen=_KEY_BYTES
    )


def hash_password(password: str, *, n: int = SCRYPT_N, r: int = SCRYPT_R, p: int = SCRYPT_P) -> str:
    """Băm một mật khẩu với muối mới; hai lần băm cùng mật khẩu cho hai chuỗi khác nhau."""
    if not password:
        raise ValueError("mật khẩu rỗng")
    salt = secrets.token_bytes(_SALT_BYTES)
    return f"scrypt${n}${r}${p}${_b64(salt)}${_b64(_scrypt(password, salt, n, r, p))}"


def verify_password(password: str, encoded: str) -> bool:
    """Đúng khi ``password`` khớp chuỗi băm. Chuỗi băm hỏng thì sai, không ném lỗi (không lộ chi tiết nội bộ)."""
    try:
        scheme, n, r, p, salt, digest = encoded.split("$")
        if scheme != "scrypt":
            return False
        expected = base64.b64decode(digest, validate=True)
        actual = _scrypt(password, base64.b64decode(salt, validate=True), int(n), int(r), int(p))
    except (ValueError, TypeError):
        return False
    return hmac.compare_digest(actual, expected)


# Băm giả để tài khoản không tồn tại tốn cùng thời gian kiểm như tài khoản có thật: thời gian trả lời không cho biết mã
# người dùng nào có thật (contracts/auth-api.md: "không nói sai phần nào").
_DUMMY_HASH = hash_password(secrets.token_urlsafe(16))


def burn_time(password: str) -> None:
    verify_password(password, _DUMMY_HASH)


class Account(Strict):
    """Một tài khoản (data-model mục 2). ``display_name`` chỉ hiện trên giao diện, không vào nhật ký."""

    user_id: UserId
    display_name: str = Field(min_length=1, max_length=120)
    roles: list[Role] = Field(min_length=1)
    communes: list[str] = Field(min_length=1)
    team_id: str | None = None
    # Mã người dùng Telegram của đội trưởng (F15 T025): gửi thẻ và nhận nút bấm. Không vào nhật ký, không ra API.
    telegram_id: str | None = Field(default=None, pattern=r"^\d{1,20}$", repr=False)
    password_hash: str = Field(pattern=r"^scrypt\$\d+\$\d+\$\d+\$[A-Za-z0-9+/=]+\$[A-Za-z0-9+/=]+$")
    is_demo: bool = False
    disabled: bool = False
    # Ai sửa lần cuối và lúc nào (lệnh cuunan-account điền). Không phải bí mật; máy chủ dùng để ghi AUTH:TAI_KHOAN.
    updated_by: UserId | None = None
    updated_at: AwareDatetime | None = None

    @field_validator("roles")
    @classmethod
    def _distinct_roles(cls, roles: list[Role]) -> list[Role]:
        if len(set(roles)) != len(roles):
            raise ValueError("vai bị lặp trong tài khoản")
        return roles

    @model_validator(mode="after")
    def _team_for_team_leader(self) -> Account:
        if Role.DOI_TRUONG in self.roles and not self.team_id:
            raise ValueError("tài khoản đội trưởng phải có mã đội (team_id)")
        return self


_ACCOUNTS = TypeAdapter(list[Account])


class AccountBook:
    """Sổ tài khoản trong bộ nhớ, đọc và ghi tệp JSON. Ghi tệp là ghi trọn rồi đổi tên, không để tệp dở dang."""

    def __init__(self, accounts: list[Account] | None = None) -> None:
        self._accounts: dict[str, Account] = {}
        for account in accounts or []:
            self.put(account)

    @classmethod
    def load(cls, path: Path) -> AccountBook:
        """Đọc sổ; tệp chưa có thì sổ rỗng (không ai đăng nhập được). Tệp hỏng thì ném lỗi ngay lúc khởi động."""
        if not path.exists():
            return cls()
        accounts = _ACCOUNTS.validate_json(path.read_bytes())
        if len({a.user_id for a in accounts}) != len(accounts):
            raise ValueError(f"tệp tài khoản {path.name} có mã người dùng bị lặp")
        return cls(accounts)

    def get(self, user_id: str) -> Account | None:
        return self._accounts.get(user_id)

    def put(self, account: Account) -> None:
        self._accounts[account.user_id] = account

    def __len__(self) -> int:
        return len(self._accounts)

    def __iter__(self) -> Iterator[Account]:
        return iter(sorted(self._accounts.values(), key=lambda a: a.user_id))

    def save(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        rows = [a.model_dump(mode="json") for a in sorted(self._accounts.values(), key=lambda a: a.user_id)]
        data = json.dumps(rows, ensure_ascii=False, indent=2).encode("utf-8")
        with tempfile.NamedTemporaryFile(dir=path.parent, delete=False, suffix=".tmp") as tmp:
            tmp.write(data)
            temporary = Path(tmp.name)
        os.replace(temporary, path)


# ------------------------------------------------------------------ lệnh dòng lệnh
def _read_password(from_stdin: bool) -> str:
    if from_stdin:
        return sys.stdin.readline().rstrip("\r\n")
    first = getpass.getpass("Mật khẩu: ")
    if first != getpass.getpass("Nhập lại mật khẩu: "):
        raise SystemExit("Hai lần nhập mật khẩu không khớp")
    return first


def main(argv: list[str] | None = None) -> int:
    """``cuunan-account add``: thêm hoặc thay một tài khoản trong tệp của cấu hình hiện hành.

    Nhật ký ghi ``AUTH:TAI_KHOAN`` ở lần khởi động máy chủ kế tiếp, khi thay đổi có hiệu lực (xem đầu tệp)."""
    from cuunan.config import get_settings

    vietnamese_output()
    parser = argparse.ArgumentParser(
        prog="cuunan-account", description="Quản lý tài khoản đăng nhập cục bộ (F26)"
    )
    sub = parser.add_subparsers(dest="command", required=True)
    add = sub.add_parser("add", help="thêm hoặc thay một tài khoản")
    add.add_argument("--user-id", required=True)
    add.add_argument("--name", required=True, help="tên hiển thị trên giao diện")
    add.add_argument("--role", action="append", required=True, choices=[r.value for r in Role])
    add.add_argument(
        "--commune", action="append", required=True, help="mã xã phụ trách, lặp lại nếu nhiều xã"
    )
    add.add_argument("--team-id", default=None)
    add.add_argument("--telegram-id", default=None, help="mã người dùng Telegram của đội trưởng (F15)")
    add.add_argument("--demo", action="store_true", help="tài khoản demo: bị chặn khi vận hành thật")
    add.add_argument("--by", required=True, help="mã người quản trị chạy lệnh; nhật ký ghi tên này")
    add.add_argument("--password-stdin", action="store_true", help="đọc mật khẩu từ một dòng ở đầu vào chuẩn")
    args = parser.parse_args(argv)

    settings = get_settings()
    path = settings.accounts_file()
    book = AccountBook.load(path)
    password = _read_password(args.password_stdin)
    account = Account(
        user_id=args.user_id,
        display_name=args.name,
        roles=[Role(r) for r in args.role],
        communes=args.commune,
        team_id=args.team_id,
        telegram_id=args.telegram_id,
        password_hash=hash_password(password),
        is_demo=args.demo,
        updated_by=args.by,
        updated_at=datetime.now(UTC),
    )
    book.put(account)
    book.save(path)
    print(f"Đã ghi tài khoản {account.user_id} vào {path}. Khởi động lại máy chủ để áp dụng.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
