"""Kho lưu bền một tệp cho nhật ký quyết định (F02 T016, research.md D3, data-model.md mục 4).

SQLite của thư viện chuẩn, không thêm phụ thuộc và chạy OFFLINE. Bảng ``decision_log`` chỉ ghi thêm: ba trigger chặn
sửa, xóa và dòng không nối đúng đầu chuỗi ngay tại kho (AC-F02-02). ``entry_json`` là chính bản ghi đã tuần tự hóa và là
nguồn để kiểm chứng; các cột tách riêng chỉ để truy vấn, lệch với ``entry_json`` là dấu hiệu can thiệp
(``column_mismatch``).

Giới hạn đã ghi ở mục Giả định của spec: ai giữ tệp vẫn ``DROP TRIGGER`` được. Phép kiểm chứng băm vẫn bắt được lần sửa
đó, và bản trong bộ nhớ của tiến trình đang chạy là neo.
"""

from __future__ import annotations

import errno
import json
import sqlite3
from contextlib import suppress
from pathlib import Path
from typing import Any, Literal, Protocol

from cuunan.domain.models import DecisionLogEntry

SyncMode = Literal["NORMAL", "FULL"]

SCHEMA = """
CREATE TABLE IF NOT EXISTS decision_log (
    seq             INTEGER PRIMARY KEY,
    at              TEXT    NOT NULL,
    incident_id     TEXT,
    action          TEXT    NOT NULL,
    idempotency_key TEXT    UNIQUE,
    prev_hash       TEXT    NOT NULL,
    hash            TEXT    NOT NULL UNIQUE,
    entry_json      TEXT    NOT NULL
) STRICT;

CREATE INDEX IF NOT EXISTS decision_log_incident ON decision_log (incident_id, seq);

CREATE TRIGGER IF NOT EXISTS decision_log_no_update
BEFORE UPDATE ON decision_log
BEGIN SELECT RAISE(ABORT, 'decision_log là chỉ ghi thêm: không được sửa'); END;

CREATE TRIGGER IF NOT EXISTS decision_log_no_delete
BEFORE DELETE ON decision_log
BEGIN SELECT RAISE(ABORT, 'decision_log là chỉ ghi thêm: không được xóa'); END;

CREATE TRIGGER IF NOT EXISTS decision_log_chain
BEFORE INSERT ON decision_log
WHEN NEW.seq IS NOT (SELECT COALESCE(MAX(seq) + 1, 0) FROM decision_log)
  OR NEW.prev_hash IS NOT COALESCE(
       (SELECT hash FROM decision_log ORDER BY seq DESC LIMIT 1),
       '0000000000000000000000000000000000000000000000000000000000000000')
BEGIN SELECT RAISE(ABORT, 'decision_log: bản ghi không nối đúng đầu chuỗi'); END;
"""

# Cột tách riêng và khóa tương ứng trong entry_json
COLUMNS = ("seq", "at", "incident_id", "action", "idempotency_key", "prev_hash", "hash")
_SELECT_ROWS = "SELECT seq, at, incident_id, action, idempotency_key, prev_hash, hash, entry_json FROM decision_log ORDER BY seq"


class LedgerConflictError(RuntimeError):
    """Kho dùng chung từ chối bản ghi vì một tiến trình khác vừa ghi số thứ tự này (F02 AC-F02-18, kho thí điểm).

    Không phải lỗi toàn vẹn: ``DecisionLedger`` đọc lại các bản ghi mới từ kho rồi ghi lại ở số kế tiếp.
    """


class LedgerStore(Protocol):
    """Giao diện kho lưu bền của ``DecisionLedger`` (F02 T043): kho một tệp SQLite hoặc kho thí điểm Postgres.

    ``shared``: nhiều tiến trình cùng ghi (kho thí điểm). Khi đó ``insert`` có thể ném ``LedgerConflictError`` và kho có
    thể chứa bản ghi do tiến trình khác ghi sau lần đọc trước.
    """

    shared: bool

    def rows(self) -> list[tuple[Any, ...]]: ...

    def lines(self) -> list[str]: ...

    def insert(self, entry: DecisionLogEntry) -> None: ...

    def first_column_mismatch(self) -> int | None: ...

    def close(self) -> None: ...


def is_store_path(path: Path) -> bool:
    return path.suffix in {".sqlite3", ".sqlite", ".db"}


# Lỗi đọc ghi nhật ký mà bên gọi có thể gặp; mã nghiệp vụ không nhập ``sqlite3`` (ADR-0005)
LEDGER_IO_ERRORS: tuple[type[Exception], ...] = (OSError, sqlite3.Error)


def is_disk_full(exc: BaseException) -> bool:
    """Hết chỗ trên ổ đĩa, dù lỗi đến từ hệ điều hành hay từ SQLite."""
    if isinstance(exc, sqlite3.Error):
        return getattr(exc, "sqlite_errorcode", None) == sqlite3.SQLITE_FULL
    return isinstance(exc, OSError) and exc.errno == errno.ENOSPC


def discard_wal(path: Path) -> None:
    """Bỏ tệp WAL và tệp chỉ mục còn sót cạnh một kho đã đóng."""
    for suffix in ("-wal", "-shm"):
        path.with_name(path.name + suffix).unlink(missing_ok=True)


class SqliteLedgerStore:
    """Một kết nối, dùng dưới khóa của ``DecisionLedger`` (kể cả từ luồng của máy chủ web)."""

    shared = False  # một tiến trình giữ tệp

    def __init__(self, path: Path, *, sync: SyncMode = "NORMAL", lazy: bool = False) -> None:
        """``lazy``: mở tệp ở lần dùng đầu tiên thay vì ngay lúc này."""
        self.path = path
        self._sync: SyncMode = sync
        self._closed = False
        self._db: sqlite3.Connection | None = None if lazy else self._connect()

    def _connect(self) -> sqlite3.Connection:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        # isolation_level=None: mỗi câu lệnh tự xác nhận; ghi một dòng là một giao dịch (AC-F02-06).
        db = sqlite3.connect(self.path, isolation_level=None, check_same_thread=False)
        try:
            db.execute("PRAGMA journal_mode=WAL")
            db.execute("PRAGMA synchronous=FULL" if self._sync == "FULL" else "PRAGMA synchronous=NORMAL")
            db.executescript(SCHEMA)
        except BaseException:
            db.close()  # nhả tệp: mở dở mà giữ khóa thì không chuyển hay xóa tệp được
            raise
        return db

    @property
    def db(self) -> sqlite3.Connection:
        if self._closed:
            raise RuntimeError("kho nhật ký đã đóng")
        if self._db is None:
            self._db = self._connect()
        return self._db

    def rows(self) -> list[tuple[Any, ...]]:
        """Mọi dòng theo ``seq`` tăng dần: các cột tách riêng, cuối cùng là ``entry_json``."""
        return self.db.execute(_SELECT_ROWS).fetchall()

    def lines(self) -> list[str]:
        return [row[-1] for row in self.rows()]

    def insert(self, entry: DecisionLogEntry) -> None:
        self.db.execute(
            "INSERT INTO decision_log (seq, at, incident_id, action, idempotency_key, prev_hash, hash, entry_json)"
            " VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (*_columns(json.loads(entry_json := entry.model_dump_json())), entry_json),
        )

    def first_column_mismatch(self) -> int | None:
        """Số thứ tự đầu tiên có cột tách riêng khác ``entry_json`` (dòng không đọc được thì bỏ qua: phép kiểm băm báo)."""
        for i, row in enumerate(self.rows()):
            try:
                raw = json.loads(row[-1])
            except json.JSONDecodeError:
                continue
            if not isinstance(raw, dict) or tuple(row[:-1]) != _columns(raw):
                return i
        return None

    def checkpoint(self) -> None:
        """Gộp WAL vào tệp chính; lỗi (hết chỗ) thì kho vẫn mở và không mất dòng nào."""
        self.db.execute("PRAGMA wal_checkpoint(TRUNCATE)")

    def close(self) -> None:
        """Gộp WAL vào tệp chính rồi đóng, để tệp kho chuyển đi được nguyên vẹn (xoay chuỗi)."""
        self._closed = True
        if self._db is None:
            return
        db, self._db = self._db, None
        try:
            db.execute("PRAGMA wal_checkpoint(TRUNCATE)")
        finally:
            db.close()

    def close_quietly(self) -> None:
        """Đóng khi không còn làm gì được với lỗi gộp WAL; dòng đã ghi vẫn nằm trong WAL cạnh tệp kho."""
        with suppress(sqlite3.Error):
            self.close()


def _columns(raw: dict[str, Any]) -> tuple[Any, ...]:
    return tuple(raw.get(k) for k in COLUMNS)
