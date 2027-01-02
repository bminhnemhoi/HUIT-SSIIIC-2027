"""F02 T010 và T043: kho lưu bền cho nhật ký (AC-F02-01, AC-F02-02, AC-F02-05, AC-F02-06, AC-F02-18).

Cùng một bộ kiểm thử chạy trên hai kho (``kit``):
- ``sqlite``: kho một tệp của bản demo (research.md D3). Lệnh SQL đi qua một kết nối riêng, như người có quyền trên máy
  mở tệp bằng công cụ khác.
- ``postgres``: kho thí điểm (T043, ``cuunan.store.ledger_pg``). Ứng dụng đăng nhập bằng ``cuunan_app_login``; lệnh "có
  toàn quyền" đi bằng tài khoản quản trị. Mỗi kiểm thử một CSDL mới (``tests/pilot_db.py``); thiếu CSDL thì bỏ qua.

Phần chỉ có ở kho một tệp (cấu trúc SQLite, xoay chuỗi bằng cách chuyển tệp) vẫn kiểm riêng ở cuối tệp.
"""

from __future__ import annotations

import json
import sqlite3
import threading
from contextlib import closing
from datetime import timedelta
from pathlib import Path
from typing import Any

import pytest

from cuunan.domain.enums import ActorKind
from cuunan.ledger import GENESIS, DecisionLedger, LedgerIntegrityError
from cuunan.ledger.store import SqliteLedgerStore
from tests.conftest import T0
from tests.pilot_db import ADMIN_URL, connect


def _sql(path: Path, statement: str, *args: object) -> None:
    with closing(sqlite3.connect(path)) as db, db:
        db.execute(statement, args)


def _store(tmp_path: Path) -> Path:
    return tmp_path / "ledger.sqlite3"


def _fill(ledger: DecisionLedger, n: int) -> DecisionLedger:
    """Như fixture ``ledger_with`` của conftest: ``n`` bản ghi hệ thống tổng hợp."""
    for k in range(n):
        ledger.append(
            actor_kind=ActorKind.SYSTEM,
            actor_id="kiem-thu",
            action=f"TEST:{k}",
            payload={"k": k, "vi": "Hòa Thịnh"},
            at=T0 + timedelta(seconds=k),
        )
    return ledger


class SqliteKit:
    name = "sqlite"
    refused_edit = "chỉ ghi thêm"
    refused_link = "không nối đúng đầu chuỗi"
    error: type[BaseException] = sqlite3.DatabaseError

    def __init__(self, tmp_path: Path) -> None:
        self.path = _store(tmp_path)

    def open(self, **kwargs: Any) -> DecisionLedger:
        return DecisionLedger(self.path, **kwargs)

    def app_sql(self, statement: str) -> None:
        _sql(self.path, statement)

    def update_row(self, seq: int) -> str:
        return f"UPDATE decision_log SET action = 'SUA' WHERE seq = {seq}"

    def delete_row(self, seq: int) -> str:
        return f"DELETE FROM decision_log WHERE seq = {seq}"

    def insert_raw(self, seq: int, prev_hash: str, hash_: str) -> None:
        _sql(
            self.path,
            "INSERT INTO decision_log (seq, at, incident_id, action, prev_hash, hash, entry_json)"
            " VALUES (?, ?, ?, ?, ?, ?, ?)",
            seq,
            "2025-11-19T01:00:00Z",
            None,
            "GIA",
            prev_hash,
            hash_,
            "{}",
        )

    def entry_json(self, seq: int) -> str:
        with closing(sqlite3.connect(self.path)) as db:
            return db.execute("SELECT entry_json FROM decision_log WHERE seq = ?", (seq,)).fetchone()[0]

    def privileged_set(self, seq: int, column: str, value: str) -> None:
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("DROP TRIGGER decision_log_no_update")
            db.execute(f"UPDATE decision_log SET {column} = ? WHERE seq = ?", (value, seq))

    def privileged_delete(self, seq: int) -> None:
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("DROP TRIGGER decision_log_no_delete")
            db.execute("DELETE FROM decision_log WHERE seq = ?", (seq,))


class PostgresKit:
    name = "postgres"
    refused_edit = "permission denied"  # cuunan_app không có quyền UPDATE, DELETE trên audit_log
    refused_link = "chuỗi băm đứt"

    def __init__(self, db: Any) -> None:
        from pg8000.exceptions import DatabaseError

        self.db = db
        self.error = DatabaseError

    def open(self, **kwargs: Any) -> DecisionLedger:
        from cuunan.store.ledger_pg import PostgresLedgerStore

        return DecisionLedger(store=PostgresLedgerStore(self.db.url), **kwargs)

    def _run(self, url: str | None, statement: str, **params: Any) -> list[Any]:
        assert url is not None
        con = connect(url, database=self.db.name)
        try:
            return con.run(statement, **params)
        finally:
            con.close()

    def app_sql(self, statement: str) -> None:
        self._run(self.db.url, statement)

    def update_row(self, seq: int) -> str:
        return f"UPDATE cuunan.audit_log SET action = 'SUA' WHERE seq = {seq}"

    def delete_row(self, seq: int) -> str:
        return f"DELETE FROM cuunan.audit_log WHERE seq = {seq}"

    def insert_raw(self, seq: int, prev_hash: str, hash_: str) -> None:
        self._run(
            self.db.url,
            "INSERT INTO cuunan.audit_log (seq, at, actor_kind, actor_id, action, ruleset_version, prev_hash, hash,"
            " entry_json) VALUES (:seq, CAST('2025-11-19T01:00:00Z' AS timestamptz), 'system', 'gia', 'GIA', 'x',"
            " :prev, :hash, '{}')",
            seq=seq,
            prev=prev_hash,
            hash=hash_,
        )

    def entry_json(self, seq: int) -> str:
        return self._run(self.db.url, "SELECT entry_json FROM cuunan.audit_log WHERE seq = :seq", seq=seq)[0][
            0
        ]

    def privileged_set(self, seq: int, column: str, value: str) -> None:
        self._run(ADMIN_URL, "ALTER TABLE cuunan.audit_log DISABLE TRIGGER audit_log_no_update")
        self._run(ADMIN_URL, f"UPDATE cuunan.audit_log SET {column} = :v WHERE seq = :seq", v=value, seq=seq)

    def privileged_delete(self, seq: int) -> None:
        self._run(ADMIN_URL, "ALTER TABLE cuunan.audit_log DISABLE TRIGGER audit_log_no_update")
        self._run(ADMIN_URL, "DELETE FROM cuunan.audit_log WHERE seq = :seq", seq=seq)


Kit = SqliteKit | PostgresKit


@pytest.fixture(params=["sqlite", "postgres"])
def kit(request: pytest.FixtureRequest, tmp_path: Path) -> Kit:
    if request.param == "sqlite":
        return SqliteKit(tmp_path)
    return PostgresKit(request.getfixturevalue("pilot_db"))


def test_store_rejects_update(kit: Kit):
    _fill(kit.open(), 3).close()
    with pytest.raises(kit.error, match=kit.refused_edit):
        kit.app_sql(kit.update_row(1))
    assert kit.open().verify()


def test_store_rejects_delete(kit: Kit):
    _fill(kit.open(), 3).close()
    with pytest.raises(kit.error, match=kit.refused_edit):
        kit.app_sql(kit.delete_row(1))
    assert len(kit.open()) == 3


def test_store_rejects_broken_link(kit: Kit):
    """Dòng chèn thêm phải mang đúng số kế tiếp và băm của dòng cuối; bản ghi giả không vào được bảng."""
    _fill(kit.open(), 3).close()
    with pytest.raises(kit.error, match=kit.refused_link):
        kit.insert_raw(3, GENESIS, "f" * 64)
    with pytest.raises(kit.error, match=kit.refused_link):
        kit.insert_raw(7, "e" * 64, "f" * 64)
    assert len(kit.open()) == 3


def test_reopen_continues_chain(kit: Kit):
    """AC-F02-06: tiến trình bị tắt đột ngột (không đóng kho) với 30 bản ghi; mở lại nạp đủ 30, kiểm chứng, ghi số 30."""
    killed = _fill(kit.open(), 30)  # không gọi close(): như tiến trình chết giữa chừng
    head = killed.head
    reopened = kit.open()
    assert len(reopened) == 30
    assert reopened.verify()
    nxt = reopened.append(actor_kind=ActorKind.SYSTEM, actor_id="kiem-thu", action="TEST:SAU")
    assert (nxt.seq, nxt.prev_hash) == (30, head)
    reopened.close()
    assert len(kit.open()) == 31


def test_store_verify_pinpoints_a_privileged_edit_at_seq_50(kit: Kit):
    """AC-F02-01 trên kho: người có toàn quyền gỡ chặn sửa rồi sửa bản ghi 50; phép kiểm chứng chỉ đúng 50."""
    ledger = _fill(kit.open(), 100)
    forged = json.loads(kit.entry_json(50))
    forged["payload"]["k"] = 5000
    kit.privileged_set(50, "entry_json", json.dumps(forged))
    with pytest.raises(LedgerIntegrityError) as err:
        ledger.verify()
    assert (err.value.seq, err.value.reason) == (50, "hash_mismatch")
    with pytest.raises(LedgerIntegrityError) as reopen:
        kit.open()  # từ chối khởi động trên chuỗi đứt
    assert reopen.value.seq == 50


def test_store_verify_pinpoints_a_privileged_delete_at_seq_50(kit: Kit):
    """AC-F02-05 trên kho: gỡ chặn xóa, xóa bản ghi 50; số thứ tự đứt đầu tiên là 50."""
    ledger = _fill(kit.open(), 100)
    kit.privileged_delete(50)
    with pytest.raises(LedgerIntegrityError) as err:
        ledger.verify()
    assert (err.value.seq, err.value.reason) == (50, "seq_gap")


def test_store_reports_a_column_that_disagrees_with_the_entry(kit: Kit):
    """data-model.md mục 4: cột tách riêng lệch với entry_json cũng là dấu hiệu can thiệp."""
    ledger = _fill(kit.open(), 10)
    kit.privileged_set(4, "action", "PLAN:DA_DUYET")
    with pytest.raises(LedgerIntegrityError) as err:
        ledger.verify()
    assert (err.value.seq, err.value.reason) == (4, "column_mismatch")


def test_store_has_the_append_only_schema(tmp_path, ledger_with):
    path = _store(tmp_path)
    ledger_with(1, path).close()
    with closing(sqlite3.connect(path)) as db:
        triggers = {r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type = 'trigger'")}
        journal = db.execute("PRAGMA journal_mode").fetchone()[0]
    assert triggers == {"decision_log_no_update", "decision_log_no_delete", "decision_log_chain"}
    assert journal == "wal"


def test_legacy_jsonl_is_imported_once(kit: Kit, tmp_path, ledger_with):
    """D3: kho rỗng mà có tệp JSONL cũ thì nhập một lần, giữ nguyên băm; tệp cũ được đổi tên để không nhập lại."""
    legacy = tmp_path / "ledger.jsonl"
    old = list(ledger_with(5, legacy))
    ledger = kit.open(legacy=legacy)
    assert [e.hash for e in ledger] == [e.hash for e in old]
    assert not legacy.exists()
    assert (tmp_path / "ledger.jsonl.da-nhap").exists()
    ledger.append(actor_kind=ActorKind.SYSTEM, actor_id="kiem-thu", action="TEST:SAU")
    ledger.close()
    assert len(kit.open(legacy=legacy)) == 6


def test_an_import_cut_halfway_is_finished_on_the_next_open(tmp_path, ledger_with, monkeypatch):
    """D3: tiến trình chết khi mới nhập 3 trong 5 bản ghi. Lần mở sau nhập nốt, không mở chuỗi thiếu hai bản ghi cuối."""
    legacy, path = tmp_path / "ledger.jsonl", _store(tmp_path)
    old = [e.hash for e in ledger_with(5, legacy)]
    insert = SqliteLedgerStore.insert

    def cut(self, entry):  # type: ignore[no-untyped-def]
        if entry.seq == 3:
            raise KeyboardInterrupt
        insert(self, entry)

    with monkeypatch.context() as m:
        m.setattr(SqliteLedgerStore, "insert", cut)
        with pytest.raises(KeyboardInterrupt):
            DecisionLedger(path, legacy=legacy)
    assert legacy.exists()

    ledger = DecisionLedger(path, legacy=legacy)
    assert [e.hash for e in ledger] == old
    assert not legacy.exists()
    assert ledger.verify()
    ledger.close()


def test_a_later_jsonl_never_mixes_into_a_store_with_its_own_chain(tmp_path, ledger_with):
    legacy, path = tmp_path / "ledger.jsonl", _store(tmp_path)
    ledger_with(2, path).close()
    other = DecisionLedger(legacy)  # chuỗi khác, không phải phần nhập dở của kho này
    for k in range(4):
        other.append(actor_kind=ActorKind.SYSTEM, actor_id="kiem-thu", action=f"TEST:KHAC{k}")
    ledger = DecisionLedger(path, legacy=legacy)
    assert len(ledger) == 2
    assert legacy.exists()
    ledger.close()


def test_a_broken_legacy_jsonl_is_not_imported(kit: Kit, tmp_path, ledger_with):
    legacy = tmp_path / "ledger.jsonl"
    ledger_with(3, legacy)
    legacy.write_text(legacy.read_text(encoding="utf-8").replace('"k":1', '"k":7'), encoding="utf-8")
    with pytest.raises(LedgerIntegrityError) as err:
        kit.open(legacy=legacy)
    assert err.value.seq == 1
    assert legacy.exists()  # bằng chứng giữ nguyên để người xem
    assert len(kit.open()) == 0


def test_two_ledgers_on_one_pilot_store_do_not_fork(pilot_db):
    """AC-F02-18 ở tầng ứng dụng: hai tiến trình cùng mở kho thí điểm, cùng ghi bản kế tiếp từ một đầu chuỗi.

    Bản đến sau bị kho từ chối; nhật ký của tiến trình đó đọc lại các bản ghi mới từ kho rồi ghi lại ở số kế tiếp. Không
    bản ghi nào mất, chuỗi một nhánh, và cả hai tiến trình thấy cùng một chuỗi.
    """
    kit = PostgresKit(pilot_db)
    a, b = _fill(kit.open(), 2), kit.open()
    assert a.head == b.head
    first = a.append(actor_kind=ActorKind.SYSTEM, actor_id="tien-trinh-a", action="TEST:A")
    second = b.append(
        actor_kind=ActorKind.SYSTEM, actor_id="tien-trinh-b", action="TEST:B"
    )  # b chưa thấy bản của a
    assert (first.seq, second.seq, second.prev_hash) == (2, 3, first.hash)
    assert [e.action for e in b] == ["TEST:0", "TEST:1", "TEST:A", "TEST:B"]
    assert b.verify()
    assert a.verify()  # a thấy bản của b khi kiểm chứng, không coi là bản ghi lạ
    assert [e.hash for e in a] == [e.hash for e in b]
    results: list[int] = []
    errors: list[BaseException] = []

    def write(ledger: DecisionLedger, who: str) -> None:
        try:
            for k in range(10):
                results.append(
                    ledger.append(actor_kind=ActorKind.SYSTEM, actor_id=who, action=f"TEST:{who}:{k}").seq
                )
        except BaseException as exc:
            errors.append(exc)

    writers = [threading.Thread(target=write, args=(a, "a")), threading.Thread(target=write, args=(b, "b"))]
    for w in writers:
        w.start()
    for w in writers:
        w.join(60)
    assert errors == []
    assert sorted(results) == list(range(4, 24))
    final = kit.open()
    assert len(final) == 24
    assert final.verify()


def test_rotate_is_refused_on_the_pilot_store(pilot_db, tmp_path):
    """Xoay chuỗi chuyển tệp kho đi; kho thí điểm không phải tệp nên lệnh bị từ chối rõ ràng, chuỗi không đổi."""
    kit = PostgresKit(pilot_db)
    ledger = _fill(kit.open(), 3)
    head = ledger.head
    with pytest.raises(NotImplementedError, match="kho thí điểm"):
        ledger.rotate(
            tmp_path / "ledger-1.jsonl",
            actor_kind=ActorKind.SYSTEM,
            actor_id="nhat-ky",
            action="LEDGER:CHUOI_MOI",
        )
    assert (len(ledger), ledger.head) == (3, head)
    assert not (tmp_path / "ledger-1.jsonl").exists()
    assert len(kit.open()) == 3


def test_rotate_seals_the_store_and_opens_a_new_chain(tmp_path, ledger_with):
    """C4 với kho: chuỗi cũ (kèm dòng khép chuỗi) cất thành JSONL và tệp kho đã niêm; chuỗi mới nối băm cuối."""
    path = _store(tmp_path)
    ledger = ledger_with(4, path)
    old = list(ledger)
    archive = tmp_path / "ledger-archive" / "ledger-1.jsonl"
    closing_line = {
        "actor_kind": ActorKind.HUMAN,
        "actor_id": "chi-huy-a",
        "action": "DEMO_RESET",
        "payload": {},
    }
    first = ledger.rotate(
        archive,
        actor_kind=ActorKind.SYSTEM,
        actor_id="nhat-ky",
        action="LEDGER:CHUOI_MOI",
        closing=closing_line,
    )
    archived = list(DecisionLedger(archive))
    assert archived[:4] == old
    assert archived[-1].action == "DEMO_RESET"
    sealed = DecisionLedger(archive.with_suffix(".sqlite3"))
    assert [e.hash for e in sealed] == [e.hash for e in archived]
    assert (first.seq, first.prev_hash) == (0, GENESIS)
    assert first.payload["previous_head"] == archived[-1].hash
    assert first.payload["previous_entries"] == 5
    ledger.close()
    sealed.close()
    reopened = DecisionLedger(path)
    assert [e.action for e in reopened] == ["LEDGER:CHUOI_MOI"]


def test_rotate_that_cannot_move_the_store_changes_nothing(tmp_path, ledger_with, monkeypatch):
    path = _store(tmp_path)
    ledger = ledger_with(4, path)
    head = ledger.head
    archive = tmp_path / "ledger-archive" / "ledger-1.jsonl"

    def locked(self, target):  # type: ignore[no-untyped-def]
        raise PermissionError(32, "The process cannot access the file", str(self))

    monkeypatch.setattr(Path, "replace", locked)
    with pytest.raises(PermissionError):
        ledger.rotate(
            archive,
            actor_kind=ActorKind.SYSTEM,
            actor_id="nhat-ky",
            action="LEDGER:CHUOI_MOI",
            closing={"actor_kind": ActorKind.HUMAN, "actor_id": "chi-huy-a", "action": "DEMO_RESET"},
        )
    monkeypatch.undo()
    assert (len(ledger), ledger.head) == (4, head)
    assert not archive.exists()
    assert ledger.verify()
    ledger.append(actor_kind=ActorKind.SYSTEM, actor_id="kiem-thu", action="TEST:SAU")  # kho vẫn ghi được
    ledger.close()
    assert len(DecisionLedger(path)) == 5


def test_pilot_store_sql_lists_the_columns_in_order():
    """Không cần CSDL: câu đọc và câu ghi của kho thí điểm nêu đúng các cột của COLUMNS, đúng thứ tự, rồi entry_json."""
    import re

    from cuunan.store import ledger_pg

    selected = re.search(r"SELECT (.*) FROM", ledger_pg._SELECT_ROWS)
    inserted = re.search(r"audit_log \((.*?)\) VALUES \((.*)\)", ledger_pg._INSERT)
    assert selected
    assert inserted
    expected = [*ledger_pg.COLUMNS, "entry_json"]
    assert [c.strip() for c in selected.group(1).split(",")] == expected
    assert [c.strip() for c in inserted.group(1).split(",")] == expected
    placeholders = re.findall(r":(\w+)", inserted.group(2))
    assert placeholders == expected


# ------------------------------------------------------------------ rà #91 (Tiến, 14/12/2026)
def test_a_payload_with_a_nul_character_is_stored_and_verified(kit: Kit):
    """Postgres ``jsonb`` không nhận ký tự NUL (``\\u0000``), SQLite thì nhận. Bản ghi vẫn phải ghi được trên cả hai kho;
    ``entry_json`` giữ đúng bản đã băm, cột ``payload`` chỉ để truy vấn nên không bị coi là lệch."""
    ledger = kit.open()
    entry = ledger.append(
        actor_kind=ActorKind.SYSTEM,
        actor_id="kiem-thu",
        action="TEST:NUL",
        payload={"note": "trước\x00sau", "list": ["a\x00"]},
        at=T0,
    )
    assert ledger.verify()
    reopened = kit.open()
    assert reopened.verify()
    [stored] = list(reopened)
    assert stored.hash == entry.hash
    assert stored.payload == {"note": "trước\x00sau", "list": ["a\x00"]}


def test_pilot_store_reconnects_after_the_server_drops_the_connection(pilot_db):
    """Kho thí điểm dùng một kết nối. Máy chủ cắt kết nối (khởi động lại, mạng chập chờn) thì lần đọc hay ghi sau nối
    lại một lần rồi chạy tiếp, không mất bản ghi, không ghi trùng."""
    kit = PostgresKit(pilot_db)
    ledger = _fill(kit.open(), 3)
    store = ledger._store
    pid = store.con.run("SELECT pg_backend_pid()")[0][0]
    kit._run(ADMIN_URL, "SELECT pg_terminate_backend(:pid)", pid=pid)

    nxt = ledger.append(actor_kind=ActorKind.SYSTEM, actor_id="kiem-thu", action="TEST:SAU-NOI-LAI")
    assert nxt.seq == 3
    assert ledger.verify()
    assert [e.action for e in kit.open()] == ["TEST:0", "TEST:1", "TEST:2", "TEST:SAU-NOI-LAI"]


def test_pilot_store_does_not_write_twice_when_the_connection_drops_after_a_write(pilot_db, monkeypatch):
    """Mất kết nối ngay sau khi máy chủ đã nhận bản ghi: lần ghi lại gặp đúng bản đó thì coi là đã ghi, không ghi thêm."""
    from pg8000.exceptions import InterfaceError

    kit = PostgresKit(pilot_db)
    ledger = _fill(kit.open(), 2)
    store = ledger._store
    real_run = store.con.run
    dropped = {"done": False}

    def run_then_drop(sql: str, **params: Any) -> Any:
        out = real_run(sql, **params)
        if sql.startswith("INSERT") and not dropped["done"]:
            dropped["done"] = True
            raise InterfaceError("network error")
        return out

    monkeypatch.setattr(store.con, "run", run_then_drop)
    entry = ledger.append(actor_kind=ActorKind.SYSTEM, actor_id="kiem-thu", action="TEST:MOT-LAN")
    assert entry.seq == 2
    assert [e.action for e in kit.open()] == ["TEST:0", "TEST:1", "TEST:MOT-LAN"]
