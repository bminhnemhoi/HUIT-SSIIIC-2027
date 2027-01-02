"""Kho dữ liệu cá nhân bền ở tệp riêng ``vault.sqlite`` (F03 T017, bất biến 6; data-model.md mục 3 của F03).

Tệp này là nơi duy nhất trên đĩa có số điện thoại thật và tọa độ ghi trong ảnh. Nó đứng riêng để không lẫn vào bản cất kịch
bản, bản sao lưu kho hay tệp xuất: ``cuunan.ops.reset`` xóa nó thay vì đưa vào kho lưu trữ, và làm mới dữ liệu demo cũng
xóa nó. Mỗi lần cất ghi xuống đĩa ngay, trước khi kho chính giữ khóa ``pii://…`` trỏ tới nó.

Giới hạn: SQLite của thư viện chuẩn không mã hóa. Máy thí điểm phải bật mã hóa ổ đĩa (docs/minh-bach/dpia.md).
"""

from __future__ import annotations

import secrets
import sqlite3
from pathlib import Path
from typing import Literal

from cuunan.nlp.normalize import PiiVault
from cuunan.store.sqlite import open_private_db

_SCHEMA = """
CREATE TABLE IF NOT EXISTS vault (ref TEXT PRIMARY KEY, value TEXT NOT NULL) STRICT;
CREATE TABLE IF NOT EXISTS salt (id INTEGER PRIMARY KEY CHECK (id = 1), value BLOB NOT NULL) STRICT;
"""


class SqliteVault(PiiVault):
    """``salt`` rỗng: muối sinh một lần và giữ trong tệp, để hai lần băm cùng một tọa độ còn đối chiếu được sau khi khởi
    động lại. ``wipe``: xóa mọi dữ liệu và muối của phiên trước (làm mới dữ liệu demo)."""

    def __init__(
        self,
        path: Path,
        salt: bytes | None = None,
        *,
        wipe: bool = False,
        sync: Literal["NORMAL", "FULL"] = "NORMAL",
        contact_key: bytes | None = None,
    ) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        self._db: sqlite3.Connection | None = open_private_db(path, sync=sync)
        self._db.executescript(_SCHEMA)
        if wipe:
            self._db.executescript("DELETE FROM vault; DELETE FROM salt;")  # secure_delete ghi đè dòng bị xóa
            self._db.execute("PRAGMA wal_checkpoint(TRUNCATE)")
        super().__init__(salt or self._own_salt(), contact_key=contact_key)
        self._data.update(self._db.execute("SELECT ref, value FROM vault"))

    def _own_salt(self) -> bytes:
        assert self._db is not None
        row = self._db.execute("SELECT value FROM salt").fetchone()
        if row is not None:
            return row[0]
        salt = secrets.token_bytes(16)
        self._db.execute("INSERT INTO salt (id, value) VALUES (1, ?)", (salt,))
        return salt

    def _put(self, ref: str, value: str) -> None:
        with self._lock:
            self._touch(ref)
            if self._data.get(ref) == value:
                return
            if self._db is not None:
                self._db.execute(
                    "INSERT INTO vault (ref, value) VALUES (?, ?)"
                    " ON CONFLICT (ref) DO UPDATE SET value = excluded.value",
                    (ref, value),
                )
            self._data[ref] = value  # sau khi ghi đĩa: ghi lỗi thì lần cất sau phải ghi lại

    def _erase(self, refs: list[str]) -> None:
        if self._db is None or not refs:
            return
        self._db.execute("BEGIN IMMEDIATE")
        try:
            self._db.executemany("DELETE FROM vault WHERE ref = ?", [(r,) for r in refs])
            self._db.execute("COMMIT")
        except BaseException:
            self._db.execute("ROLLBACK")
            raise
        self._db.execute("PRAGMA wal_checkpoint(TRUNCATE)")  # không để số cũ nằm lại trong tệp WAL

    def close(self) -> None:
        with self._lock:
            if self._db is not None:
                self._db.close()
                self._db = None
