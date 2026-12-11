"""F02 T040: kho thí điểm Postgres vẫn chỉ ghi thêm khi ứng dụng đăng nhập bằng tài khoản quyền tối thiểu.

- AC-F02-17: tài khoản ứng dụng ghi được bản ghi nối đúng đầu chuỗi; sửa, xóa, làm rỗng ``audit_log`` đều bị từ chối;
  bản ghi nối sai đầu chuỗi bị từ chối.
- AC-F02-18: hai phiên cùng đọc một đầu chuỗi rồi cùng ghi bản kế tiếp: đúng một bản được nhận, bản kia bị từ chối,
  đọc lại đầu chuỗi rồi ghi lại sau; chuỗi không phân nhánh.

Các lệnh SQL ở đây đi thẳng qua ``pg8000`` bằng tài khoản ``cuunan_app_login``, như một tiến trình ứng dụng bất kỳ, không
qua ``DecisionLedger``. Mỗi kiểm thử chạy trên một CSDL mới (``tests/pilot_db.py``); thiếu CSDL thí điểm thì bỏ qua.
"""

from __future__ import annotations

import json
import threading
from datetime import timedelta

import pytest

from cuunan import RULESET_VERSION
from cuunan.domain.enums import ActorKind
from cuunan.domain.models import DecisionLogEntry
from cuunan.ledger import GENESIS
from cuunan.ledger.ledger import entry_hash, verify_lines
from tests.conftest import T0
from tests.pilot_db import requires_pilot

pytestmark = requires_pilot

INSERT = (
    "INSERT INTO cuunan.audit_log (seq, at, actor_kind, actor_id, action, incident_id, payload, ruleset_version,"
    " model_version, approver_id, inputs_hash, idempotency_key, prev_hash, hash, entry_json)"
    " VALUES (:seq, CAST(:at AS timestamptz), CAST(:actor_kind AS cuunan.actor_kind), :actor_id, :action,"
    " :incident_id, CAST(:payload AS jsonb), :ruleset_version, :model_version, :approver_id, :inputs_hash,"
    " :idempotency_key, :prev_hash, :hash, :entry_json)"
)


def _entry(seq: int, prev: str, tag: str) -> DecisionLogEntry:
    draft = DecisionLogEntry(
        seq=seq,
        at=T0 + timedelta(seconds=seq),
        actor_kind=ActorKind.SYSTEM,
        actor_id="kiem-thu",
        action=f"TEST:{tag}",
        payload={"k": seq, "vi": "Hòa Thịnh", "tag": tag},
        ruleset_version=RULESET_VERSION,
        prev_hash=prev,
        hash="",
    )
    return draft.model_copy(update={"hash": entry_hash(draft)})


COLUMNS = (
    "seq", "at", "actor_kind", "actor_id", "action", "incident_id", "ruleset_version", "model_version",
    "approver_id", "inputs_hash", "idempotency_key", "prev_hash", "hash",
)  # fmt: skip


def _insert(con, entry: DecisionLogEntry) -> None:
    raw = json.loads(entry_json := entry.model_dump_json())
    params = {k: raw[k] for k in COLUMNS}
    con.run(INSERT, **params, payload=json.dumps(raw["payload"], ensure_ascii=False), entry_json=entry_json)


def _head(con) -> tuple[int, str]:
    rows = con.run("SELECT seq, hash FROM cuunan.audit_log ORDER BY seq DESC LIMIT 1")
    return (rows[0][0], rows[0][1]) if rows else (-1, GENESIS)


def _append(con, tag: str) -> DecisionLogEntry:
    seq, prev = _head(con)
    entry = _entry(seq + 1, prev, tag)
    _insert(con, entry)
    return entry


def _lines(con) -> list[str]:
    return [row[0] for row in con.run("SELECT entry_json FROM cuunan.audit_log ORDER BY seq")]


def test_app_role_cannot_update_or_delete(pilot_db):
    from pg8000.exceptions import DatabaseError

    con = pilot_db.connect()
    try:
        assert con.run("SELECT current_user, rolsuper FROM pg_roles WHERE rolname = current_user") == [
            ["cuunan_app_login", False]
        ]
        written = [_append(con, f"ung-dung-{k}") for k in range(3)]
        assert _head(con) == (2, written[-1].hash)
        for statement in (
            "UPDATE cuunan.audit_log SET action = 'SUA' WHERE seq = 1",
            "DELETE FROM cuunan.audit_log WHERE seq = 1",
            "TRUNCATE cuunan.audit_log",
        ):
            with pytest.raises(DatabaseError):
                con.run(statement)
        with pytest.raises(DatabaseError, match="chuỗi băm đứt"):
            _insert(con, _entry(3, "e" * 64, "gia-dau-chuoi"))  # nối sai băm trước
        with pytest.raises(DatabaseError, match="chuỗi băm đứt"):
            _insert(con, _entry(7, written[-1].hash, "nhay-so"))  # nhảy số thứ tự
        lines = _lines(con)
        assert verify_lines(lines) == [e.hash for e in written]
    finally:
        con.close()


def test_concurrent_writers_do_not_fork(pilot_db):
    from pg8000.exceptions import DatabaseError

    a, b = pilot_db.connect(), pilot_db.connect()
    try:
        seed = _append(a, "goc")
        assert _head(a) == _head(b) == (0, seed.hash)  # hai phiên cùng thấy một đầu chuỗi
        from_a, from_b = _entry(1, seed.hash, "phien-a"), _entry(1, seed.hash, "phien-b")
        a.run("BEGIN")
        _insert(a, from_a)  # a giữ lượt ghi tới khi xác nhận
        outcome: dict[str, BaseException] = {}

        def write_b() -> None:
            try:
                _insert(b, from_b)
            except BaseException as exc:
                outcome["error"] = exc

        writer = threading.Thread(target=write_b)
        writer.start()
        writer.join(0.5)
        assert writer.is_alive(), "phiên b phải chờ phiên a, không được ghi song song"
        a.run("COMMIT")
        writer.join(10)
        assert not writer.is_alive()
        assert isinstance(outcome.get("error"), DatabaseError), "bản ghi đến sau phải bị từ chối"
        retried = _append(b, "phien-b-ghi-lai")  # b đọc lại đầu chuỗi rồi ghi lại
        assert (retried.seq, retried.prev_hash) == (2, from_a.hash)
        lines = _lines(a)
        assert verify_lines(lines) == [seed.hash, from_a.hash, retried.hash]
        assert [json.loads(line)["action"] for line in lines] == [
            "TEST:goc",
            "TEST:phien-a",
            "TEST:phien-b-ghi-lai",
        ]
    finally:
        a.close()
        b.close()
