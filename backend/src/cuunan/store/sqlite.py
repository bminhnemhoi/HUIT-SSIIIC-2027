"""Kho bền một tệp (F03 T017, ADR-0005, specs/003-supervisor-graph/data-model.md mục 3).

``SqliteStore`` LÀ ``MemoryStore``: mọi phép đọc và ghi của bộ điều phối chạy trên bộ nhớ như cũ, và mã nghiệp vụ không
biết mình đang dùng kho nào. Phần thêm vào là bản chép xuống đĩa, theo ba quy tắc:

1. **Một lần giữ khóa kho là một giao dịch.** Khóa kho (``CommitLock``) chép mọi thay đổi xuống đĩa ngay trước khi nhả ở
   lớp ngoài cùng. Không chỗ ghi nào phải nhớ gọi "lưu", và tiến trình chết giữa một thao tác thì kho trên đĩa ở đúng
   trạng thái trước thao tác đó, không có trạng thái nửa chừng.
2. **Phát hiện thay đổi bằng nội dung.** Đối tượng chỉ bị thay (``model_copy``) thì so danh tính. Đối tượng bị gán trường
   tại chỗ (``Incident``, ``NeedsReviewItem``) thì so danh tính của từng trường và từng phần tử của danh sách (``_shape``);
   khác mới chép ra JSON để so. Vì vậy đối tượng nằm bên trong (vị trí, bằng chứng, yêu cầu) phải được thay, không sửa tại
   chỗ. Mỗi lần ghi còn soát kỹ thêm ``RECHECK_PER_COMMIT`` dòng theo vòng, nên một chỗ lỡ sửa tại chỗ vẫn xuống đĩa sau
   vài lần ghi; bộ kiểm thử soát mọi dòng ở mọi lần ghi và báo hỏng nếu ``_shape`` bỏ sót.
3. **Không đoán.** Tệp có dòng không đọc được, hoặc tiến trình khác đang giữ tệp, thì báo ``StoreError`` lúc mở.

Phần trạng thái phiên nằm ngoài các bảng chính (nguồn từng trường, phương án đang chờ, công tắc dừng tự động hóa…) được
bên giữ nó đăng ký qua ``attach``; nó đi cùng giao dịch với các bảng.

Dữ liệu cá nhân: tệp này có văn bản tin đã che số điện thoại, có thể còn tên và địa chỉ. Số điện thoại thật ở tệp riêng
(``store/vault.py``). ``secure_delete`` ghi đè dòng bị xóa.
"""

from __future__ import annotations

import json
import logging
import os
import sqlite3
import threading
from collections.abc import Callable, Mapping
from contextlib import suppress
from operator import is_
from pathlib import Path
from typing import Any, Literal, NamedTuple, cast

from pydantic import BaseModel, TypeAdapter, ValidationError

from cuunan.cards.builder import TaskCard
from cuunan.comms.outbound import OutboundItem
from cuunan.comms.replies import CitizenReply, LastSeen
from cuunan.domain.models import (
    CitizenMessage,
    DataSubjectRequest,
    DispatchPlan,
    ExtractedRequest,
    Incident,
    NeedsReviewItem,
    PendingPolicyAction,
    RawMessage,
    RereadFlag,
    SitRep,
    Team,
    Transcript,
)
from cuunan.nlp.normalize import whole_data, whole_text
from cuunan.store.memory import MemoryStore

log = logging.getLogger(__name__)

SCHEMA_VERSION = 1
# Một bảng cho mọi phần: ``part`` là tên bảng của kho (messages, incidents…) hay của trạng thái phiên đăng ký qua ``attach``.
SCHEMA = f"""
CREATE TABLE IF NOT EXISTS state (
    part TEXT NOT NULL,
    key  TEXT NOT NULL,
    doc  TEXT NOT NULL,
    PRIMARY KEY (part, key)
) STRICT;
PRAGMA user_version = {SCHEMA_VERSION};
"""


RECHECK_PER_COMMIT = 2  # số dòng mỗi phần được so bằng JSON ở mỗi lần ghi dù ``_shape`` nói không đổi


class StoreError(RuntimeError):
    """Không mở được kho bền: tệp đang bị giữ, hỏng, hoặc có dòng không đọc được theo hợp đồng hiện tại."""


class CommitLock:
    """``RLock`` của kho, gọi ``commit`` khi luồng đang giữ nhả lớp ngoài cùng (kể cả lúc chờ ``Condition``).

    ``commit`` chạy khi khóa còn được giữ, nên không luồng nào thấy hay sửa kho giữa lúc chép. Nó không bao giờ ném lỗi.
    """

    def __init__(self, commit: Callable[[], None]) -> None:
        self._lock: Any = threading.RLock()  # Any: ba hàm mà ``Condition`` dùng không có trong khai báo kiểu
        self._commit = commit
        self._depth = 0  # chỉ luồng đang giữ khóa đọc và sửa

    def acquire(self, blocking: bool = True, timeout: float = -1) -> bool:
        got = self._lock.acquire(blocking, timeout)
        if got:
            self._depth += 1
        return got

    def release(self) -> None:
        if not self._lock._is_owned():
            raise RuntimeError("cannot release un-acquired lock")
        try:
            if self._depth == 1:
                self._commit()
        finally:  # Ctrl+C giữa lần ghi không được để khóa bị giữ mãi
            self._depth -= 1
            self._lock.release()

    def __enter__(self) -> bool:
        return self.acquire()

    def __exit__(self, *_: object) -> None:
        self.release()

    # ``threading.Condition`` nhả và lấy lại trọn khóa qua ba hàm này khi chờ.
    def _is_owned(self) -> bool:
        return self._lock._is_owned()

    def _release_save(self) -> tuple[Any, int]:
        self._commit()
        depth, self._depth = self._depth, 0
        return self._lock._release_save(), depth

    def _acquire_restore(self, state: tuple[Any, int]) -> None:
        self._lock._acquire_restore(state[0])
        self._depth = state[1]


def _shape(value: Any) -> list[Any] | None:
    """Tham chiếu của mọi trường, danh sách và dict trải ra một lớp; ``None`` khi loại này phải so bằng JSON.

    Giữ tham chiếu nên hai lần chụp giống nhau từng danh tính nghĩa là không trường nào bị gán lại và không danh sách nào đổi.
    """
    if type(value) is list:
        return list(value)
    if not isinstance(value, BaseModel):
        return None
    out: list[Any] = []
    for field in value.__dict__.values():
        kind = type(field)
        if kind is list:
            out.append(len(field))
            out += field
        elif kind is dict:
            out.append(len(field))
            out += field
            out += field.values()
        else:
            out.append(field)
    return out


class _Row(NamedTuple):
    """Một dòng ở lần ghi cuối."""

    value: Any
    doc: str
    shape: list[Any] | None = None

    def untouched(self, shape: list[Any] | None) -> bool:
        old = self.shape
        return old is not None and shape is not None and len(old) == len(shape) and all(map(is_, old, shape))


class _Part:
    """Một phần được chép xuống đĩa: khóa → JSON của hợp đồng Pydantic."""

    missed = 0  # số lần soát kỹ thấy một thay đổi mà ``_shape`` bỏ sót (cộng ở lớp, kiểm thử đọc)

    def __init__(
        self, name: str, kind: Any, live: Callable[[], Mapping[Any, Any]], *, mutable: bool, pair: bool
    ) -> None:
        self.name = name
        self.live = live
        self.mutable = mutable  # đối tượng bị sửa tại chỗ: danh tính không đổi mà nội dung đổi
        self._pair = pair  # khóa là cặp chuỗi
        self._type = TypeAdapter(kind)
        self._saved: dict[Any, _Row] = {}
        self._turn = 0  # dòng kế tiếp được soát kỹ
        self.leftover = False

    @classmethod
    def left_over(cls, name: str, rows: list[tuple[str, str]]) -> _Part:
        """Phần của phiên đã bị xóa mà chưa bên nào đăng ký: lần ghi tới xóa hết dòng của nó."""
        part = cls(name, Any, dict, mutable=False, pair=False)
        part._saved = {key: _Row(None, doc) for key, doc in rows}
        part.leftover = True
        return part

    def key_out(self, key: Any) -> str:
        return whole_text(json.dumps(list(key), ensure_ascii=False) if self._pair else str(key))

    def _key_in(self, raw: str) -> Any:
        return tuple(json.loads(raw)) if self._pair else raw

    def load(self, rows: list[tuple[str, str]]) -> dict[Any, Any]:
        out: dict[Any, Any] = {}
        for raw, doc in rows:
            try:
                key, value = self._key_in(raw), self._type.validate_json(doc)
            except (ValidationError, ValueError) as exc:
                # Không in nội dung dòng: nó có thể là văn bản tin.
                raise StoreError(
                    f"kho bền có một dòng không đọc được ở phần {self.name} ({type(exc).__name__})"
                ) from None
            out[key] = value
            self._saved[key] = _Row(value, doc, _shape(value) if self.mutable else None)
        return out

    def diff(self) -> tuple[dict[Any, _Row], list[Any]]:
        """Các dòng phải ghi và các khóa phải xóa so với lần ghi cuối."""
        # Bản sao: vài bảng (dấu vân tay ảnh) được ghi thêm ngoài khóa kho, đổi cỡ giữa vòng lặp là hỏng cả lần ghi
        live, saved = dict(self.live()), self._saved
        upserts: dict[Any, _Row] = {}
        due = range(self._turn, self._turn + RECHECK_PER_COMMIT)
        for i, (key, value) in enumerate(live.items()):
            old = saved.get(key)
            same = old is not None and old.value is value
            if same and not self.mutable:
                continue
            # Chụp trước khi chép ra JSON: ai đó sửa xen giữa thì lần ghi sau thấy khác
            shape = _shape(value) if self.mutable else None
            untouched = same and old is not None and old.untouched(shape)
            if untouched and i not in due:
                continue
            row = _Row(value, self._doc(value), shape)
            if old is None or old.doc != row.doc:
                upserts[key] = row
                if untouched:
                    _Part.missed += 1
                    log.error("phần %s có đối tượng bên trong bị sửa tại chỗ; vẫn được ghi", self.name)
            else:
                saved[key] = row  # nội dung như cũ
        self._turn = due.stop if due.stop < len(live) else 0
        gone = [k for k in saved if k not in live] if len(saved) + len(upserts) != len(live) else []
        return upserts, gone

    def _doc(self, value: Any) -> str:
        try:
            return self._type.dump_json(value).decode()
        except ValueError:  # nửa emoji: một dòng hỏng không được chặn mọi dòng khác
            return json.dumps(whole_data(self._type.dump_python(value, mode="json")), ensure_ascii=False)

    def mark_saved(self, upserts: dict[Any, _Row], gone: list[Any]) -> None:
        self._saved.update(upserts)
        for key in gone:
            del self._saved[key]


class SqliteStore(MemoryStore):
    """Kho bộ nhớ có bản chép bền ở ``path``. Một tiến trình giữ tệp (khóa độc quyền) cho tới khi ``close``."""

    durable = True

    def __init__(self, path: Path, *, sync: Literal["NORMAL", "FULL"] = "NORMAL") -> None:
        super().__init__()
        self.path = path
        self.lock = cast(threading.RLock, CommitLock(self.commit))
        self._compact = False
        self._parts: dict[str, _Part] = {}
        path.parent.mkdir(parents=True, exist_ok=True)
        self._db: sqlite3.Connection | None = open_private_db(path, sync=sync)
        try:
            self._unclaimed = self._open()
            self.restored = bool(self._unclaimed)
            self._attach_core()
        except BaseException as exc:
            self.close(commit=False)
            if isinstance(exc, sqlite3.DatabaseError):
                raise StoreError(f"{path.name} hỏng, không đọc được ({exc})") from exc
            raise

    # ------------------------------------------------------------------ mở và nạp
    def _open(self) -> dict[str, list[tuple[str, str]]]:
        """Kiểm phiên bản, tạo bảng nếu chưa có, và đọc mọi dòng đã lưu, theo từng phần."""
        db = self._db
        assert db is not None
        version = db.execute("PRAGMA user_version").fetchone()[0]
        if version not in (0, SCHEMA_VERSION):
            raise StoreError(
                f"kho bền ở phiên bản {version}, bản phần mềm này đọc phiên bản {SCHEMA_VERSION}"
            )
        db.executescript(SCHEMA)
        rows: dict[str, list[tuple[str, str]]] = {}
        # rowid giữ thứ tự thêm, như thứ tự của dict; sửa một dòng không đổi chỗ của nó
        for part, key, doc in db.execute("SELECT part, key, doc FROM state ORDER BY rowid"):
            rows.setdefault(part, []).append((key, doc))
        return rows

    def _attach_core(self) -> None:
        for name, kind, mutable in (
            ("messages", RawMessage, False),
            ("incidents", Incident, True),
            ("teams", Team, False),
            ("plans", DispatchPlan, False),
            ("pending", PendingPolicyAction, False),
            ("needs_review", NeedsReviewItem, True),
            ("reports", SitRep, False),
            ("cards", TaskCard, False),
            ("msg_to_incident", str, False),
            ("active_card_ids", str, False),
            ("tickets", str, False),
            ("citizen_replies", CitizenReply, False),  # F16 T032: câu trả lời ngắn của người dân
            ("last_seen", LastSeen, True),  # F16 T047: một dòng mỗi sự vụ, tin mới hơn ghi đè
            ("data_requests", DataSubjectRequest, True),  # F28 T073: phản ánh đổi trạng thái khi được xử lý
            ("transcripts", Transcript, False),  # F20: bản phiên âm không sửa, chỉ thay khi phiên âm lại
            ("reread_flags", list[RereadFlag], False),  # cờ đổi trạng thái thì thay cả danh sách
        ):
            table: dict[str, Any] = getattr(self, name)
            self.attach(name, kind, lambda t=table: t, table.update, mutable=mutable)
        # ``Incident.requests`` khai ``exclude=True`` (không ra API), nên JSON của sự vụ không có nó: lưu thành phần riêng
        self.attach(
            "incident_requests",
            list[ExtractedRequest],
            lambda: {iid: inc.requests for iid, inc in self.incidents.items()},
            self._restore_requests,
            mutable=True,
        )
        self.attach(
            "idempotency",
            tuple[str, str],
            lambda: self.idempotency,
            self.idempotency.update,
            pair=True,
        )
        self.attach(
            "outbox",
            CitizenMessage,
            lambda: {str(i): m for i, m in enumerate(self.outbox)},
            lambda rows: self.outbox.extend(rows.values()),
        )
        self.attach("outbound", OutboundItem, lambda: self.outbound.rows, self.outbound.restore, mutable=True)
        self.attach(
            "alerts_sent", bool, lambda: dict.fromkeys(self.alerts_sent, True), self.alerts_sent.update
        )

    def _restore_requests(self, rows: dict[str, list[ExtractedRequest]]) -> None:
        for incident_id, requests in rows.items():
            self.incidents[incident_id].requests = requests

    def attach(
        self,
        name: str,
        kind: Any,
        live: Callable[[], Mapping[Any, Any]],
        restore: Callable[[dict[Any, Any]], object],
        *,
        mutable: bool = False,
        pair: bool = False,
    ) -> None:
        known = self._parts.get(name)
        if known is not None and not known.leftover:
            # phiên mới trong cùng tiến trình: dòng cũ được xóa vì không còn trong bản sống
            known.live = live
            return
        part = _Part(name, kind, live, mutable=mutable, pair=pair)
        rows = self._unclaimed.pop(name, [])
        if rows:
            restore(part.load(rows))
        self._parts[name] = part

    def peek(self, name: str) -> dict[str, Any]:
        """Đọc thô một phần đã lưu trước khi bên giữ nó đăng ký (để quyết định có nạp phiên cũ không)."""
        return {key: json.loads(doc) for key, doc in self._unclaimed.get(name, [])}

    # ------------------------------------------------------------------ ghi
    def commit(self) -> None:
        """Chép mọi thay đổi trong một giao dịch. Lỗi ghi (đĩa đầy, tệp bị khóa) không làm dừng bàn trực: thay đổi vẫn ở
        bộ nhớ và được ghi lại ở lần nhả khóa sau; ``write_ok`` thành ``False`` và ``/health`` báo."""
        if self._db is None:
            return
        try:
            changes = [(p, *p.diff()) for p in self._parts.values()]
            changes = [c for c in changes if c[1] or c[2]]
            if changes:
                self._write(changes)
            if self._compact:  # vừa làm mới hay xóa dữ liệu: không để bản cũ nằm lại trong tệp WAL
                self._db.execute("PRAGMA wal_checkpoint(TRUNCATE)")
                self._compact = False
            self.write_ok = True
        except Exception:
            if self.write_ok:
                log.critical(
                    "không ghi được kho bền %s: dữ liệu chỉ còn trong bộ nhớ", self.path, exc_info=True
                )
            self.write_ok = False

    def _write(self, changes: list[tuple[_Part, dict[Any, _Row], list[Any]]]) -> None:
        db = self._db
        assert db is not None
        db.execute("BEGIN IMMEDIATE")
        try:
            for part, upserts, gone in changes:
                db.executemany(
                    "DELETE FROM state WHERE part = ? AND key = ?",
                    [(part.name, part.key_out(k)) for k in gone],
                )
                db.executemany(
                    "INSERT INTO state (part, key, doc) VALUES (?, ?, ?)"
                    " ON CONFLICT (part, key) DO UPDATE SET doc = excluded.doc",
                    [(part.name, part.key_out(k), row.doc) for k, row in upserts.items()],
                )
            db.execute("COMMIT")
        except BaseException:
            with suppress(sqlite3.Error):
                db.execute("ROLLBACK")
            raise
        for part, upserts, gone in changes:
            part.mark_saved(upserts, gone)

    def compact(self) -> None:
        self._compact = True

    def reset(self, boot_id: str | None = None) -> str:
        with self.lock:
            self._parts.update({n: _Part.left_over(n, rows) for n, rows in self._unclaimed.items()})
            self._unclaimed.clear()
            self._compact = True
            self.restored = False
            return super().reset(boot_id)

    def close(self, *, commit: bool = True) -> None:
        """Ghi nốt rồi đóng. ``commit=False``: đóng như khi tiến trình chết (kiểm thử khởi động lại)."""
        if self._db is None:
            return
        if commit:
            with self.lock:
                pass  # nhả khóa là ghi
        db, self._db = self._db, None
        db.close()


def open_private_db(path: Path, *, sync: Literal["NORMAL", "FULL"] = "NORMAL") -> sqlite3.Connection:
    """Mở một tệp SQLite chỉ tiến trình này dùng: WAL, khóa độc quyền, ghi đè dòng bị xóa, quyền đọc chỉ của chủ tệp."""
    db = sqlite3.connect(path, isolation_level=None, check_same_thread=False, timeout=1.0)
    try:
        db.execute("PRAGMA locking_mode = EXCLUSIVE")
        db.execute("PRAGMA journal_mode = WAL")
        db.execute("PRAGMA synchronous = FULL" if sync == "FULL" else "PRAGMA synchronous = NORMAL")
        db.execute("PRAGMA secure_delete = ON")
        db.execute("BEGIN EXCLUSIVE")  # lấy khóa ngay: tiến trình thứ hai biết lúc mở, không phải lúc ghi
        db.execute("COMMIT")
    except sqlite3.OperationalError as exc:
        db.close()
        raise StoreError(
            f"không mở được {path.name}: một tiến trình khác đang dùng thư mục trạng thái này ({exc})"
        ) from exc
    except sqlite3.DatabaseError as exc:
        db.close()
        raise StoreError(f"{path.name} hỏng, không đọc được ({exc})") from exc
    with suppress(OSError):
        os.chmod(path, 0o600)
    return db
