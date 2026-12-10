"""F02 T010: kho lưu bền một tệp cho nhật ký (AC-F02-01, AC-F02-02, AC-F02-05, AC-F02-06).

Kho là SQLite của thư viện chuẩn (research.md D3): bảng chỉ ghi thêm, trigger chặn sửa, xóa và nối sai đầu chuỗi. Các
lệnh SQL ở đây đi qua một kết nối riêng, như người có quyền trên máy mở tệp bằng công cụ khác.
"""

import json
import sqlite3
from contextlib import closing
from pathlib import Path

import pytest

from cuunan.domain.enums import ActorKind
from cuunan.ledger import GENESIS, DecisionLedger, LedgerIntegrityError


def _sql(path: Path, statement: str, *args: object) -> None:
    with closing(sqlite3.connect(path)) as db, db:
        db.execute(statement, args)


def _store(tmp_path: Path) -> Path:
    return tmp_path / "ledger.sqlite3"


def test_store_rejects_update(tmp_path, ledger_with):
    path = _store(tmp_path)
    ledger_with(3, path).close()
    with pytest.raises(sqlite3.DatabaseError, match="chỉ ghi thêm"):
        _sql(path, "UPDATE decision_log SET action = 'SUA' WHERE seq = 1")
    assert DecisionLedger(path).verify()


def test_store_rejects_delete(tmp_path, ledger_with):
    path = _store(tmp_path)
    ledger_with(3, path).close()
    with pytest.raises(sqlite3.DatabaseError, match="chỉ ghi thêm"):
        _sql(path, "DELETE FROM decision_log WHERE seq = 1")
    assert len(DecisionLedger(path)) == 3


def test_store_rejects_broken_link(tmp_path, ledger_with):
    """Dòng chèn thêm phải mang đúng số kế tiếp và băm của dòng cuối; bản ghi giả không vào được bảng."""
    path = _store(tmp_path)
    ledger_with(3, path).close()
    insert = "INSERT INTO decision_log (seq, at, incident_id, action, prev_hash, hash, entry_json) VALUES (?, ?, ?, ?, ?, ?, ?)"
    with pytest.raises(sqlite3.DatabaseError, match="không nối đúng đầu chuỗi"):
        _sql(path, insert, 3, "2025-11-19T01:00:00Z", None, "GIA", GENESIS, "f" * 64, "{}")
    with pytest.raises(sqlite3.DatabaseError, match="không nối đúng đầu chuỗi"):
        _sql(path, insert, 7, "2025-11-19T01:00:00Z", None, "GIA", "e" * 64, "f" * 64, "{}")
    assert len(DecisionLedger(path)) == 3


def test_reopen_continues_chain(tmp_path, ledger_with):
    """AC-F02-06: tiến trình bị tắt đột ngột (không đóng kho) với 30 bản ghi; mở lại nạp đủ 30, kiểm chứng, ghi số 30."""
    path = _store(tmp_path)
    killed = ledger_with(30, path)  # không gọi close(): như tiến trình chết giữa chừng
    head = killed.head
    reopened = DecisionLedger(path)
    assert len(reopened) == 30
    assert reopened.verify()
    nxt = reopened.append(actor_kind=ActorKind.SYSTEM, actor_id="kiem-thu", action="TEST:SAU")
    assert (nxt.seq, nxt.prev_hash) == (30, head)
    reopened.close()
    assert len(DecisionLedger(path)) == 31


def test_store_verify_pinpoints_a_privileged_edit_at_seq_50(tmp_path, ledger_with):
    """AC-F02-01 trên kho: người có toàn quyền gỡ trigger rồi sửa bản ghi 50; phép kiểm chứng chỉ đúng 50."""
    path = _store(tmp_path)
    ledger = ledger_with(100, path)
    with closing(sqlite3.connect(path)) as db, db:
        db.execute("DROP TRIGGER decision_log_no_update")
        row = db.execute("SELECT entry_json FROM decision_log WHERE seq = 50").fetchone()
        forged = json.loads(row[0])
        forged["payload"]["k"] = 5000
        db.execute("UPDATE decision_log SET entry_json = ? WHERE seq = 50", (json.dumps(forged),))
    with pytest.raises(LedgerIntegrityError) as err:
        ledger.verify()
    assert (err.value.seq, err.value.reason) == (50, "hash_mismatch")
    with pytest.raises(LedgerIntegrityError) as reopen:
        DecisionLedger(path)  # từ chối khởi động trên chuỗi đứt
    assert reopen.value.seq == 50


def test_store_verify_pinpoints_a_privileged_delete_at_seq_50(tmp_path, ledger_with):
    """AC-F02-05 trên kho: gỡ trigger, xóa bản ghi 50; số thứ tự đứt đầu tiên là 50."""
    path = _store(tmp_path)
    ledger = ledger_with(100, path)
    with closing(sqlite3.connect(path)) as db, db:
        db.execute("DROP TRIGGER decision_log_no_delete")
        db.execute("DELETE FROM decision_log WHERE seq = 50")
    with pytest.raises(LedgerIntegrityError) as err:
        ledger.verify()
    assert (err.value.seq, err.value.reason) == (50, "seq_gap")


def test_store_reports_a_column_that_disagrees_with_the_entry(tmp_path, ledger_with):
    """data-model.md mục 4: cột tách riêng lệch với entry_json cũng là dấu hiệu can thiệp."""
    path = _store(tmp_path)
    ledger = ledger_with(10, path)
    with closing(sqlite3.connect(path)) as db, db:
        db.execute("DROP TRIGGER decision_log_no_update")
        db.execute("UPDATE decision_log SET action = 'PLAN:DA_DUYET' WHERE seq = 4")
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


def test_legacy_jsonl_is_imported_once(tmp_path, ledger_with):
    """D3: kho rỗng mà có tệp JSONL cũ thì nhập một lần, giữ nguyên băm; tệp cũ được đổi tên để không nhập lại."""
    legacy = tmp_path / "ledger.jsonl"
    old = list(ledger_with(5, legacy))
    path = _store(tmp_path)
    ledger = DecisionLedger(path, legacy=legacy)
    assert [e.hash for e in ledger] == [e.hash for e in old]
    assert not legacy.exists()
    assert (tmp_path / "ledger.jsonl.da-nhap").exists()
    ledger.append(actor_kind=ActorKind.SYSTEM, actor_id="kiem-thu", action="TEST:SAU")
    ledger.close()
    assert len(DecisionLedger(path, legacy=legacy)) == 6


def test_a_broken_legacy_jsonl_is_not_imported(tmp_path, ledger_with):
    legacy = tmp_path / "ledger.jsonl"
    ledger_with(3, legacy)
    legacy.write_text(legacy.read_text(encoding="utf-8").replace('"k":1', '"k":7'), encoding="utf-8")
    with pytest.raises(LedgerIntegrityError) as err:
        DecisionLedger(_store(tmp_path), legacy=legacy)
    assert err.value.seq == 1
    assert legacy.exists()  # bằng chứng giữ nguyên để người xem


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
