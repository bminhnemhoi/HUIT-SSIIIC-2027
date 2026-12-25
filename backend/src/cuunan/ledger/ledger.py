"""Nhật ký quyết định chỉ ghi thêm, nối chuỗi băm SHA-256 (tầng L5, bất biến I7).

Mỗi dòng chứa băm của dòng trước, nên mọi lần sửa hoặc xóa đều làm đứt chuỗi và bị
``verify()`` phát hiện. Khác với chữ ký HMAC rút gọn dùng khóa mặc định, cách này không
cần bí mật để kiểm tra và ghi đủ: ai làm gì, với phiên bản quy tắc/mô hình nào.
"""

from __future__ import annotations

import hashlib
import json
import os
import threading
from collections.abc import Iterable, Iterator
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Literal

from cuunan import RULESET_VERSION
from cuunan.domain.enums import ActorKind
from cuunan.domain.models import OPTIONAL_HASH_KEYS, STORED_ENTRY, DecisionLogEntry
from cuunan.ledger.redact import redact_payload
from cuunan.ledger.store import (
    LedgerConflictError,
    LedgerStore,
    SqliteLedgerStore,
    SyncMode,
    discard_wal,
    is_store_path,
)
from cuunan.nlp.normalize import whole_data

# Phiên bản dạng chuẩn hóa (contracts/ledger-canonical-form.md); đổi băm của bản ghi đã có thì phải tăng, kèm ADR.
CANONICAL_VERSION = "1"
GENESIS = "0" * 64
# Số lần ghi lại khi kho dùng chung từ chối vì tiến trình khác vừa ghi trước (F02 AC-F02-18); mỗi lần thua là một lần
# tiến trình khác đã ghi được, nên không thể kẹt mãi khi số tiến trình hữu hạn.
CONFLICT_RETRIES = 50

# Loại lỗi toàn vẹn (specs/002-decision-ledger/data-model.md mục 6); ``column_mismatch`` chỉ có ở kho SQLite.
BreakReason = Literal["seq_gap", "prev_mismatch", "hash_mismatch", "column_mismatch", "parse_error"]


def _canonical(data: Any) -> bytes:
    return json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(",", ":"), default=str).encode()


def _digest(body: dict[str, Any]) -> str:
    """Băm dạng chuẩn hóa phiên bản 1 (contracts/ledger-canonical-form.md mục 2) của một bản ghi đã bỏ ``hash``."""
    kept = {k: v for k, v in body.items() if not (k in OPTIONAL_HASH_KEYS and v is None)}
    return hashlib.sha256(_canonical(kept)).hexdigest()


def entry_hash(entry: DecisionLogEntry) -> str:
    """Băm của một bản ghi, tính lại từ chính nội dung của nó."""
    return _digest(entry.model_dump(mode="json", exclude={"hash"}))


def _write_lines(path: Path, entries: Iterable[DecisionLogEntry], mode: Literal["x", "a"]) -> None:
    with path.open(mode, encoding="utf-8") as fh:
        fh.writelines(e.model_dump_json() + "\n" for e in entries)


def _stored_hash(line: str) -> str | None:
    """Băm ghi trong một dòng đã lưu, chưa kiểm; ``None`` khi dòng không đọc được."""
    try:
        return json.loads(line)["hash"]
    except (ValueError, KeyError, TypeError):
        return None


def inputs_hash(obj: Any) -> str:
    """F02 D4: SHA-256 dạng chuẩn hóa của đầu vào quyết định (đối tượng đã ở dạng JSON, ví dụ ``model_dump(mode="json")``)."""
    return hashlib.sha256(_canonical(obj)).hexdigest()


class LedgerIntegrityError(RuntimeError):
    """Chuỗi băm đứt. ``seq`` là số thứ tự đứt đầu tiên (đếm từ 0), ``reason`` là loại lỗi của mục 6."""

    def __init__(self, seq: int, reason: BreakReason, detail: str = "") -> None:
        self.seq = seq
        self.reason: BreakReason = reason
        super().__init__(f"chuỗi băm đứt tại số thứ tự {seq} ({detail or reason})")


def verify_lines(lines: list[str]) -> list[str]:
    """Kiểm một chuỗi đọc từ kho lưu (mỗi dòng một bản ghi JSON) như một bên kiểm chứng độc lập; trả băm từng bản ghi.

    Chỉ dùng thư viện chuẩn và đúng các bước của contracts/ledger-canonical-form.md mục 2, 3: không dựng
    ``DecisionLogEntry``, nên bản ghi bị sửa thành sai kiểu vẫn được báo đúng số thứ tự.
    """
    hashes: list[str] = []
    prev = GENESIS
    for i, line in enumerate(lines):
        try:
            raw = json.loads(line)
        except json.JSONDecodeError:
            raise LedgerIntegrityError(i, "parse_error", "dòng không đọc được") from None
        if not isinstance(raw, dict) or not {"seq", "prev_hash", "hash"} <= raw.keys():
            raise LedgerIntegrityError(i, "parse_error", "thiếu seq, prev_hash hoặc hash")
        action = raw.get("action", "?")
        if raw["seq"] != i:
            raise LedgerIntegrityError(i, "seq_gap", f"{action}: số thứ tự ghi là {raw['seq']}")
        if raw["prev_hash"] != prev:
            raise LedgerIntegrityError(i, "prev_mismatch", f"{action}: không nối với bản ghi trước")
        if _digest({k: v for k, v in raw.items() if k != "hash"}) != raw["hash"]:
            raise LedgerIntegrityError(i, "hash_mismatch", f"{action}: nội dung khác băm")
        prev = raw["hash"]
        hashes.append(prev)
    return hashes


class DecisionLedger:
    """Nhật ký trong bộ nhớ, tùy chọn lưu bền để giữ qua các lần chạy.

    ``path`` đuôi ``.sqlite3`` dùng kho chỉ ghi thêm có trigger (F02 T016); đuôi khác là tệp JSONL ghi thêm (GĐ0 cũ, và
    là định dạng của tệp lưu trữ khi xoay chuỗi). ``store`` là một kho đã mở sẵn, ví dụ kho thí điểm Postgres
    (``cuunan.store.ledger_pg``, F02 T043). ``legacy`` là tệp JSONL cũ, nhập một lần vào kho còn rỗng. Mở kho là kiểm cả
    chuỗi trước khi nhận ghi mới (AC-F02-06): chuỗi đứt thì từ chối, báo số thứ tự đứt.

    Kho dùng chung (``store.shared``): tiến trình khác có thể ghi xen vào. Bản ghi bị kho từ chối vì lý do đó thì nhật ký
    đọc lại các bản ghi mới rồi ghi lại ở số kế tiếp; khi kiểm chứng, bản ghi mới của tiến trình khác được nhận nếu phần
    đầu chuỗi khớp đúng bản trong bộ nhớ.
    """

    def __init__(
        self,
        path: Path | None = None,
        *,
        store: LedgerStore | None = None,
        legacy: Path | None = None,
        sync: SyncMode = "NORMAL",
    ) -> None:
        self._entries: list[DecisionLogEntry] = []
        self._keys: dict[str, int] = {}  # idempotency_key → seq của chuỗi hiện tại (D12)
        self._lock = threading.Lock()
        self._path: Path | None = None
        self._store: LedgerStore | None = None
        self._sync: SyncMode = sync
        if store is None and path is not None and is_store_path(path):
            store = SqliteLedgerStore(path, sync=sync)
        if store is not None:
            self._store = store
            try:
                self._import_legacy(legacy)
                lines = self._store.lines()
                self._store_hashes()
            except BaseException:
                self._store.close()  # nhả tệp kho: không giữ khóa trên một chuỗi bị từ chối
                raise
            self._entries = [
                DecisionLogEntry.model_validate_json(line, context=STORED_ENTRY) for line in lines
            ]
            self._index_keys()
            return
        self._path = path
        if path is not None and path.exists():
            lines = self._read_lines(path)
            verify_lines(lines)
            self._entries = [
                DecisionLogEntry.model_validate_json(line, context=STORED_ENTRY) for line in lines
            ]
            self._index_keys()

    def _index_keys(self) -> None:
        self._keys = {e.idempotency_key: e.seq for e in self._entries if e.idempotency_key is not None}

    def find(self, idempotency_key: str) -> DecisionLogEntry | None:
        """Bản ghi mang khóa chống lặp này trong chuỗi hiện tại, hoặc ``None``."""
        with self._lock:
            seq = self._keys.get(idempotency_key)
            return None if seq is None else self._entries[seq]

    def _import_legacy(self, legacy: Path | None) -> None:
        """D3: kho rỗng mà có JSONL cũ thì nhập nguyên từng bản ghi (băm giữ nguyên), rồi đổi tên tệp cũ.

        Lần nhập trước bị cắt giữa chừng thì kho đang giữ đúng phần đầu của chuỗi cũ: nhập nốt phần còn lại. Kho đã có
        chuỗi khác thì không trộn hai chuỗi."""
        store = self._store
        if store is None or legacy is None or not legacy.exists():
            return
        lines, done = self._read_lines(legacy), store.lines()
        if len(done) > len(lines) or [_stored_hash(x) for x in done] != [
            _stored_hash(x) for x in lines[: len(done)]
        ]:
            return
        verify_lines(lines)  # chuỗi cũ đứt thì không nhập; tệp giữ nguyên làm bằng chứng
        for line in lines[len(done) :]:
            store.insert(DecisionLogEntry.model_validate_json(line, context=STORED_ENTRY))
        legacy.replace(legacy.with_name(legacy.name + ".da-nhap"))

    def _store_hashes(self) -> list[str]:
        """Kiểm chuỗi trong kho; báo lỗi ở số thứ tự nhỏ nhất giữa lỗi băm và cột lệch ``entry_json``."""
        assert self._store is not None
        chain_error: LedgerIntegrityError | None = None
        hashes: list[str] = []
        try:
            hashes = verify_lines(self._store.lines())
        except LedgerIntegrityError as exc:
            chain_error = exc
        column = self._store.first_column_mismatch()
        if column is not None and (chain_error is None or column < chain_error.seq):
            raise LedgerIntegrityError(column, "column_mismatch", "cột tách riêng khác nội dung bản ghi")
        if chain_error is not None:
            raise chain_error
        return hashes

    def close(self) -> None:
        """Đóng kho (nếu có). Nhật ký trong bộ nhớ vẫn đọc được; ghi tiếp sau khi đóng là lỗi."""
        with self._lock:
            if self._store is not None:
                self._store.close()

    def __len__(self) -> int:
        return len(self._entries)

    def __iter__(self) -> Iterator[DecisionLogEntry]:
        return iter(list(self._entries))

    @property
    def head(self) -> str:
        return self._entries[-1].hash if self._entries else GENESIS

    def append(
        self,
        *,
        actor_kind: ActorKind,
        actor_id: str,
        action: str,
        incident_id: str | None = None,
        payload: dict[str, Any] | None = None,
        model_version: str | None = None,
        at: datetime | None = None,
        approver_id: str | None = None,
        inputs_hash: str | None = None,
        idempotency_key: str | None = None,
    ) -> DecisionLogEntry:
        """Ghi một bản ghi. Có ``idempotency_key`` mà khóa đã có trong chuỗi thì trả bản ghi cũ, không ghi mới (D12)."""
        # Nửa emoji không mã hóa được: không để một lý do người trực gõ làm hỏng thao tác đang ghi nhật ký.
        actor_id, payload, idempotency_key = whole_data((actor_id, payload, idempotency_key))
        with self._lock:
            if idempotency_key is not None and (seq := self._keys.get(idempotency_key)) is not None:
                return self._entries[seq]
            return self._append(
                actor_kind,
                actor_id,
                action,
                incident_id,
                payload,
                model_version,
                at,
                approver_id,
                inputs_hash,
                idempotency_key,
            )

    def _append(
        self,
        actor_kind: ActorKind,
        actor_id: str,
        action: str,
        incident_id: str | None,
        payload: dict[str, Any] | None,
        model_version: str | None,
        at: datetime | None,
        approver_id: str | None = None,
        inputs_hash: str | None = None,
        idempotency_key: str | None = None,
    ) -> DecisionLogEntry:
        """Ghi một dòng; bên gọi đang giữ ``_lock``. Trình kiểm tra ngữ nghĩa của bản ghi chạy ở đây (F02 D4, D5)."""
        for attempt in range(CONFLICT_RETRIES):
            entry = self._draft(
                actor_kind,
                actor_id,
                action,
                incident_id,
                payload,
                model_version,
                at,
                approver_id,
                inputs_hash,
                idempotency_key,
            )
            try:
                self._commit(entry)
            except LedgerConflictError:
                if self._store is None or not self._store.shared or attempt == CONFLICT_RETRIES - 1:
                    raise
                self._catch_up()  # tiến trình khác vừa ghi: đọc bản ghi mới rồi ghi lại ở số kế tiếp
                if idempotency_key is not None and (seq := self._keys.get(idempotency_key)) is not None:
                    return self._entries[seq]  # tiến trình khác đã ghi đúng quyết định này (D12)
                continue
            return entry
        raise AssertionError("không tới được")  # vòng lặp luôn trả về hoặc ném lỗi

    def _catch_up(self) -> None:
        """Kho dùng chung: kiểm cả chuỗi trong kho, rồi thêm vào bộ nhớ các bản ghi tiến trình khác đã ghi sau lần đọc
        trước; bên gọi giữ ``_lock``. Phần đầu chuỗi trong kho phải trùng từng băm với bản trong bộ nhớ."""
        assert self._store is not None
        stored = self._store_hashes()
        for i, kept in enumerate(self._entries):
            if i >= len(stored):
                raise LedgerIntegrityError(len(stored), "seq_gap", "kho thiếu bản ghi đã ghi")
            if stored[i] != kept.hash:
                raise LedgerIntegrityError(i, "hash_mismatch", "kho khác bản đã ghi")
        lines = self._store.lines()
        for line in lines[len(self._entries) :]:
            self._entries.append(DecisionLogEntry.model_validate_json(line, context=STORED_ENTRY))
        self._index_keys()

    def _draft(
        self,
        actor_kind: ActorKind,
        actor_id: str,
        action: str,
        incident_id: str | None,
        payload: dict[str, Any] | None,
        model_version: str | None,
        at: datetime | None,
        approver_id: str | None = None,
        inputs_hash: str | None = None,
        idempotency_key: str | None = None,
    ) -> DecisionLogEntry:
        """Dựng bản ghi kế tiếp (số thứ tự, băm trước, băm) mà chưa ghi ở đâu."""
        draft = DecisionLogEntry(
            seq=len(self._entries),
            at=at or datetime.now(UTC),
            actor_kind=actor_kind,
            actor_id=actor_id,
            action=action,
            incident_id=incident_id,
            # che SĐT, tên trong chữ tự do TRƯỚC khi băm (AC-F02-09); mọi dòng đi qua đây, kể cả dòng khép chuỗi và dòng
            # mở chuỗi mới khi xoay (POL-011). Bản ghi luôn được ghi.
            payload=redact_payload(payload or {}),
            ruleset_version=RULESET_VERSION,
            model_version=model_version,
            approver_id=approver_id,
            inputs_hash=inputs_hash,
            idempotency_key=idempotency_key,
            prev_hash=self.head,
            hash="",
        )
        # Băm đúng dạng JSON sẽ được lưu, để verify() tính lại ra cùng kết quả.
        return draft.model_copy(update={"hash": entry_hash(draft)})

    def _commit(self, entry: DecisionLogEntry) -> None:
        """Ghi vào kho lưu trước, rồi mới thêm vào bộ nhớ: ghi lỗi thì bản trong bộ nhớ không đi trước kho."""
        if self._store is not None:
            self._store.insert(entry)
        elif self._path is not None:
            self._path.parent.mkdir(parents=True, exist_ok=True)
            with self._path.open("a", encoding="utf-8") as fh:
                fh.write(entry.model_dump_json() + "\n")
        self._entries.append(entry)
        if entry.idempotency_key is not None:
            self._keys[entry.idempotency_key] = entry.seq

    def rotate(
        self,
        archive: Path,
        *,
        actor_kind: ActorKind,
        actor_id: str,
        action: str,
        payload: dict[str, Any] | None = None,
        at: datetime | None = None,
        closing: dict[str, Any] | None = None,
    ) -> DecisionLogEntry:
        """Cất chuỗi hiện tại vào ``archive`` và mở chuỗi mới; không sửa hay xóa dòng nào.

        Tệp đang dùng được chuyển nguyên vẹn sang ``archive``; nhật ký chỉ nằm trong bộ nhớ thì được ghi ra đó. Dòng
        đầu của chuỗi mới (``action``) ghi băm cuối, số dòng và tên tệp của chuỗi cũ, nên hai chuỗi nối được với
        nhau và mỗi chuỗi tự kiểm được bằng ``verify()``. Không bao giờ ghi đè một tệp lưu trữ đã có.

        ``closing`` (các tham số của ``append``, ví dụ dòng ``DEMO_RESET``) là dòng cuối của chuỗi cũ, ghi thẳng vào phần
        lưu trữ. Mọi lỗi (Windows: tệp đang bị chương trình khác mở; ổ đĩa hết chỗ) được ném ra sau khi đã trả mọi thứ về
        như trước khi gọi: chuỗi đang dùng không đổi và vẫn ghi được, không có dòng khép chuỗi cho một lần xoay chưa xảy ra.
        """
        with self._lock:
            if self._store is not None and not isinstance(self._store, SqliteLedgerStore):
                raise NotImplementedError(
                    "xoay chuỗi chuyển tệp kho đi; kho thí điểm dùng chung không hỗ trợ"
                )
            if archive.exists():
                raise FileExistsError(archive)
            archive.parent.mkdir(parents=True, exist_ok=True)
            # Dựng sẵn mọi dòng trong bộ nhớ; bộ nhớ chỉ đổi sau khi mọi bước ghi đĩa đã xong.
            tail = [self._closing_entry(closing)] if closing is not None else []
            closed = [*self._entries, *tail]
            first = DecisionLedger()._draft(  # chuỗi mới, chưa có dòng nào
                actor_kind,
                actor_id,
                action,
                None,
                {
                    **(payload or {}),
                    "previous_head": closed[-1].hash if closed else GENESIS,
                    "previous_entries": len(closed),
                    "archive": archive.name,
                },
                None,
                at,
            )
            if self._store is not None:
                self._rotate_store(archive, closed, tail, first)
            else:
                self._rotate_file(archive, closed, tail, first)
            self._entries = [first]
            self._keys = {}  # khóa chống lặp thuộc từng chuỗi
            return first

    def _rotate_file(
        self,
        archive: Path,
        closed: list[DecisionLogEntry],
        tail: list[DecisionLogEntry],
        first: DecisionLogEntry,
    ) -> None:
        """Xoay chuỗi khi nhật ký là tệp JSONL hoặc chỉ nằm trong bộ nhớ; lỗi ở bước nào cũng trả tệp về như trước."""
        live = self._path
        if live is None or not live.exists():
            # Tệp lưu trữ chưa có (kiểm ở ``rotate``, trong khóa), nên ghi dở thì bỏ được: không để lại tệp rỗng.
            try:
                _write_lines(archive, closed, "x")
                if live is not None:
                    live.parent.mkdir(parents=True, exist_ok=True)
                    _write_lines(live, [first], "x")
            except BaseException:
                archive.unlink(missing_ok=True)
                if live is not None:
                    live.unlink(missing_ok=True)
                raise
            return
        live.replace(archive)
        size = archive.stat().st_size
        try:
            _write_lines(live, [first], "x")
            _write_lines(archive, tail, "a")
        except BaseException:
            os.truncate(archive, size)  # bỏ dòng khép chuỗi ghi dở
            archive.replace(live)
            raise

    def _rotate_store(
        self,
        archive: Path,
        closed: list[DecisionLogEntry],
        tail: list[DecisionLogEntry],
        first: DecisionLogEntry,
    ) -> None:
        """Xoay chuỗi khi dùng kho: niêm tệp kho cũ cạnh ``archive`` và mở kho mới; bên gọi giữ ``_lock``.

        Kho chỉ ghi thêm nên dòng khép chuỗi đã vào thì không rút ra được: nó là bước cuối cùng có thể lỗi. Lỗi ở bất kỳ
        bước nào trước đó, kể cả hết chỗ lúc gộp WAL hay lúc ghi dòng đầu của chuỗi mới, thì kho cũ về đúng chỗ cũ.
        """
        assert isinstance(self._store, SqliteLedgerStore)
        live = self._store.path
        sealed = archive.with_suffix(".sqlite3")
        if sealed.exists():
            raise FileExistsError(sealed)
        self._store.checkpoint()  # cần chỗ trên đĩa: hỏng ở đây thì kho vẫn đang mở, chưa đụng gì
        fresh: SqliteLedgerStore | None = None
        try:
            self._store.close()
            live.replace(sealed)
            _write_lines(archive, closed, "x")
            fresh = SqliteLedgerStore(live, sync=self._sync)
            fresh.insert(first)
            if tail:
                old = SqliteLedgerStore(sealed, sync=self._sync)
                try:
                    for entry in tail:
                        old.insert(entry)
                finally:
                    old.close_quietly()  # dòng đã ghi xong thì gộp WAL hỏng không làm mất nó
        except BaseException:
            if fresh is not None:
                fresh.close_quietly()
            if sealed.exists():  # kho cũ đã chuyển đi: bỏ kho mới, chuyển kho cũ về
                for path in (live, sealed):
                    discard_wal(path)  # WAL của kho mới mà nằm cạnh kho cũ thì SQLite đọc nhầm
                sealed.replace(live)
            archive.unlink(missing_ok=True)
            # Mở lại ở lần dùng kế tiếp: đĩa còn đầy thì mở ngay cũng hỏng, và lỗi đó sẽ che mất lỗi thật
            self._store = SqliteLedgerStore(live, sync=self._sync, lazy=True)
            raise
        self._store = fresh

    def _closing_entry(self, closing: dict[str, Any]) -> DecisionLogEntry:
        return self._draft(
            closing["actor_kind"],
            closing["actor_id"],
            closing["action"],
            closing.get("incident_id"),
            closing.get("payload"),
            closing.get("model_version"),
            closing.get("at"),
            closing.get("approver_id"),
            closing.get("inputs_hash"),
        )

    @staticmethod
    def _read_lines(path: Path) -> list[str]:
        with path.open(encoding="utf-8") as fh:
            return [line for line in fh if line.strip()]

    def verify(self) -> bool:
        """Kiểm toàn chuỗi; ném ``LedgerIntegrityError`` mang số thứ tự đứt đầu tiên và loại lỗi (F02 T015).

        Có tệp lưu thì đọc lại tệp, nên can thiệp vào kho bị bắt mà không cần khởi động lại (AC-F02-01, AC-F02-05).
        Bản trong bộ nhớ là neo: tệp tự khớp nhưng khác bản đã ghi (sửa rồi tính lại mọi băm phía sau, cắt đuôi, thêm
        bản ghi lạ) vẫn bị báo ở số thứ tự khác nhau đầu tiên.
        """
        with self._lock:
            return self._verify_locked()

    def verified_snapshot(self) -> list[DecisionLogEntry]:
        """Kiểm chứng rồi chốt danh sách bản ghi trong cùng một lần giữ khóa (xuất nhật ký, F02 T035).

        Bản ghi ghi sau lúc chốt không vào danh sách; chuỗi đứt thì ném ``LedgerIntegrityError`` như ``verify()``.
        """
        with self._lock:
            self._verify_locked()
            return list(self._entries)

    def last(self) -> DecisionLogEntry | None:
        with self._lock:
            return self._entries[-1] if self._entries else None

    def at(self, seq: int) -> DecisionLogEntry | None:
        """Bản ghi có số thứ tự ``seq`` trong chuỗi hiện tại, hoặc ``None`` nếu chuỗi ngắn hơn."""
        with self._lock:
            return self._entries[seq] if 0 <= seq < len(self._entries) else None

    def _verify_locked(self) -> bool:
        memory = self._verify_memory()
        if self._store is not None and self._store.shared:
            self._catch_up()  # bản ghi của tiến trình khác không phải bản ghi lạ; phần đầu phải khớp bộ nhớ
            return True
        if self._store is not None:
            stored = self._store_hashes()
        elif self._path is not None and self._path.exists():
            stored = verify_lines(self._read_lines(self._path))
        else:
            return True
        for i, (kept, found) in enumerate(zip(memory, stored, strict=False)):
            if kept != found:
                raise LedgerIntegrityError(i, "hash_mismatch", "tệp lưu khác bản đã ghi")
        if len(stored) < len(memory):
            raise LedgerIntegrityError(len(stored), "seq_gap", "tệp lưu thiếu bản ghi")
        if len(stored) > len(memory):
            raise LedgerIntegrityError(len(memory), "seq_gap", "tệp lưu có bản ghi không do hệ thống ghi")
        return True

    def _verify_memory(self) -> list[str]:
        prev = GENESIS
        for i, e in enumerate(self._entries):
            if e.seq != i:
                raise LedgerIntegrityError(i, "seq_gap", e.action)
            if e.prev_hash != prev:
                raise LedgerIntegrityError(i, "prev_mismatch", e.action)
            if entry_hash(e) != e.hash:
                raise LedgerIntegrityError(i, "hash_mismatch", e.action)
            prev = e.hash
        return [e.hash for e in self._entries]

    def check(self) -> dict[str, Any]:
        """Kết quả kiểm chứng có cấu trúc cho API và ``/health`` (data-model.md mục 6, contracts/ledger-api.md mục 2)."""
        result: dict[str, Any] = {"valid": True, "entries": len(self), "head": self.head}
        try:
            self.verify()
        except LedgerIntegrityError as exc:
            result.update(valid=False, broken_seq=exc.seq, reason=exc.reason, error=str(exc))
        return result

    def for_incident(self, incident_id: str) -> list[DecisionLogEntry]:
        return [e for e in self._entries if e.incident_id == incident_id]
