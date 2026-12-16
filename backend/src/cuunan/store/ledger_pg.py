"""Kho nhật ký quyết định trên CSDL thí điểm Postgres (F02 T043, research.md D11, data-model.md mục 5).

Ghi vào bảng ``cuunan.audit_log`` của ``infra/db/schema.sql`` bằng tài khoản đăng nhập của ứng dụng
(``cuunan_app_login``), chỉ có quyền thêm và đọc. Trigger của bảng chặn sửa, xóa, làm rỗng và dòng không nối đúng đầu
chuỗi; khóa tư vấn trong trigger xếp hàng các lần ghi nên hai tiến trình không thể cùng nối vào một đầu chuỗi.

Cùng giao diện ``LedgerStore`` với kho một tệp SQLite: ``entry_json`` là chính bản ghi đã băm và là nguồn để kiểm chứng,
các cột còn lại chỉ để truy vấn; cột lệch với ``entry_json`` là dấu hiệu can thiệp (``column_mismatch``).

Khác kho một tệp: nhiều tiến trình cùng ghi (``shared = True``). Bản ghi đến sau một tiến trình khác bị bảng từ chối;
lỗi đó được đổi thành ``LedgerConflictError`` để ``DecisionLedger`` đọc lại rồi ghi lại.

Trình điều khiển ``pg8000`` (BSD-3-Clause, thuần Python) ở nhóm phụ thuộc tùy chọn ``pilot``; bản demo không cần nó.
"""

from __future__ import annotations

import contextlib
import json
from collections.abc import Callable
from datetime import datetime
from typing import TYPE_CHECKING, Any, TypeVar
from urllib.parse import unquote, urlsplit

from cuunan.domain.models import DecisionLogEntry
from cuunan.ledger.store import LedgerConflictError

if TYPE_CHECKING:
    import pg8000.native  # pyright: ignore[reportMissingImports]  # tùy chọn: uv sync --extra pilot

# Cột tách riêng, theo đúng thứ tự của _SELECT_ROWS và _INSERT; khóa tương ứng trong entry_json trùng tên.
COLUMNS = (
    "seq",
    "at",
    "actor_kind",
    "actor_id",
    "action",
    "incident_id",
    "payload",
    "ruleset_version",
    "model_version",
    "approver_id",
    "inputs_hash",
    "idempotency_key",
    "prev_hash",
    "hash",
)
_SELECT_ROWS = (
    "SELECT seq, at, actor_kind, actor_id, action, incident_id, payload, ruleset_version, model_version, approver_id,"
    " inputs_hash, idempotency_key, prev_hash, hash, entry_json FROM cuunan.audit_log ORDER BY seq"
)
_SELECT_LINES = "SELECT entry_json FROM cuunan.audit_log ORDER BY seq"
_SELECT_ANY = "SELECT 1 FROM cuunan.audit_log LIMIT 1"
_INSERT = (
    "INSERT INTO cuunan.audit_log (seq, at, actor_kind, actor_id, action, incident_id, payload, ruleset_version,"
    " model_version, approver_id, inputs_hash, idempotency_key, prev_hash, hash, entry_json)"
    " VALUES (:seq, CAST(:at AS timestamptz), CAST(:actor_kind AS cuunan.actor_kind), :actor_id, :action, :incident_id,"
    " CAST(:payload AS jsonb), :ruleset_version, :model_version, :approver_id, :inputs_hash, :idempotency_key,"
    " :prev_hash, :hash, :entry_json)"
)
_SELECT_HASH = "SELECT hash FROM cuunan.audit_log WHERE seq = :seq"
# Postgres ``jsonb`` không nhận ``\u0000``. Cột ``payload`` chỉ để truy vấn (``entry_json`` mới là bản đã băm), nên ký
# tự NUL trong chuỗi được thay bằng ký tự thay thế ở cột này, và phép so cột áp dụng cùng phép thay.
_NUL, _NUL_STANDIN = "\x00", "\ufffd"
T = TypeVar("T")


def _jsonb_safe(value: Any) -> Any:
    if isinstance(value, str):
        return value.replace(_NUL, _NUL_STANDIN)
    if isinstance(value, list):
        return [_jsonb_safe(v) for v in value]
    if isinstance(value, dict):
        return {k.replace(_NUL, _NUL_STANDIN): _jsonb_safe(v) for k, v in value.items()}
    return value


# Mã lỗi Postgres của một lần ghi thua tiến trình khác: trigger nối chuỗi (RAISE EXCEPTION) và trùng khóa duy nhất.
_CONFLICT_CODES = frozenset({"P0001", "23505"})


def _connect(url: str, timeout: float) -> pg8000.native.Connection:
    import pg8000.native  # pyright: ignore[reportMissingImports]  # tùy chọn: uv sync --extra pilot

    parts = urlsplit(url)
    if parts.scheme not in {"postgresql", "postgres"}:
        raise ValueError("URL kho thí điểm phải có dạng postgresql://người:mật-khẩu@máy:cổng/csdl")
    kwargs: dict[str, Any] = {
        "user": unquote(parts.username or ""),
        "host": parts.hostname or "127.0.0.1",
        "port": parts.port or 5432,
        "database": parts.path.lstrip("/") or None,
        "timeout": timeout,
    }
    if parts.password is not None:
        kwargs["password"] = unquote(parts.password)
    return pg8000.native.Connection(**kwargs)


def _error_code(exc: Exception) -> str | None:
    detail = exc.args[0] if exc.args else None
    return detail.get("C") if isinstance(detail, dict) else None


def _dropped() -> tuple[type[BaseException], ...]:
    """Lỗi của một kết nối đã đứt (máy chủ khởi động lại, mạng chập chờn), khác lỗi do câu lệnh."""
    from pg8000.exceptions import InterfaceError  # pyright: ignore[reportMissingImports]

    return (InterfaceError, OSError)


class PostgresLedgerStore:
    """Một kết nối, dùng dưới khóa của ``DecisionLedger``. ``url`` có mật khẩu: không ghi ra nhật ký hay thông báo lỗi.

    Kết nối đứt thì nối lại một lần rồi chạy lại câu lệnh (rà #91). Câu ghi có thể đã tới máy chủ trước khi đứt: lần ghi
    lại bị từ chối vì đã có bản ghi cùng số thì đối chiếu băm, khớp là đã ghi, không ghi thêm."""

    shared = True

    def __init__(self, url: str, *, timeout: float = 10.0) -> None:
        self._url, self._timeout = url, timeout
        self._closed = False
        self._con: pg8000.native.Connection | None = _connect(url, timeout)

    def _reconnect(self) -> None:
        old, self._con = self._con, None
        if old is not None:
            with contextlib.suppress(Exception):  # kết nối cũ đã hỏng: đóng được hay không cũng bỏ
                old.close()
        self._con = _connect(self._url, self._timeout)

    def _call(self, fn: Callable[[pg8000.native.Connection], T]) -> T:
        try:
            return fn(self.con)
        except _dropped():
            if self._closed:
                raise
            self._reconnect()
            return fn(self.con)

    @property
    def con(self) -> pg8000.native.Connection:
        if self._con is None or self._closed:
            raise RuntimeError("kho nhật ký đã đóng")
        return self._con

    def rows(self) -> list[tuple[Any, ...]]:
        """Mọi dòng theo ``seq`` tăng dần: các cột tách riêng, cuối cùng là ``entry_json``."""
        return [tuple(row) for row in self._call(lambda c: c.run(_SELECT_ROWS))]

    def lines(self) -> list[str]:
        return [row[0] for row in self._call(lambda c: c.run(_SELECT_LINES))]

    def is_empty(self) -> bool:
        return not self._call(lambda c: c.run(_SELECT_ANY))

    def insert(self, entry: DecisionLogEntry) -> None:
        from pg8000.exceptions import DatabaseError  # pyright: ignore[reportMissingImports]

        raw = json.loads(entry_json := entry.model_dump_json())
        params = {k: raw.get(k) for k in COLUMNS}
        params["payload"] = json.dumps(_jsonb_safe(raw.get("payload", {})), ensure_ascii=False)
        retried = False

        def write(con: pg8000.native.Connection) -> None:
            nonlocal retried
            if con is not first:
                retried = True
            con.run(_INSERT, **params, entry_json=entry_json)

        first = self.con
        try:
            self._call(write)
        except DatabaseError as exc:
            if _error_code(exc) in _CONFLICT_CODES:
                if retried and self._stored_hash(entry.seq) == entry.hash:
                    return  # lần ghi trước khi đứt đã tới máy chủ
                raise LedgerConflictError(
                    f"kho thí điểm từ chối bản ghi số {entry.seq}: {exc.args[0].get('M')}"
                ) from exc
            raise

    def _stored_hash(self, seq: int) -> str | None:
        rows = self._call(lambda c: c.run(_SELECT_HASH, seq=seq))
        return rows[0][0] if rows else None

    def first_column_mismatch(self) -> int | None:
        """Số thứ tự đầu tiên có cột tách riêng khác ``entry_json`` (dòng không đọc được thì bỏ qua: phép kiểm băm báo)."""
        for i, row in enumerate(self.rows()):
            try:
                raw = json.loads(row[-1])
            except json.JSONDecodeError:
                continue
            if not isinstance(raw, dict) or not _row_matches(row[:-1], raw):
                return i
        return None

    def close(self) -> None:
        self._closed = True
        if self._con is None:
            return
        try:
            self._con.close()
        finally:
            self._con = None


def _row_matches(columns: tuple[Any, ...], raw: dict[str, Any]) -> bool:
    for name, value in zip(COLUMNS, columns, strict=True):
        expected = raw.get(name, {} if name == "payload" else None)
        if name == "payload":
            expected = _jsonb_safe(expected)
        if name == "at":
            try:
                expected = datetime.fromisoformat(expected) if isinstance(expected, str) else None
            except ValueError:
                return False
        if value != expected:
            return False
    return True
