"""Hợp đồng chung của kho (F03 T017, ADR-0005): mỗi ca chạy trên bản bộ nhớ và bản SQLite.

Phần cuối kiểm riêng bản SQLite: đóng mở lại còn nguyên, một lần giữ khóa là một giao dịch, hỏng thì báo chứ không đoán.
"""

from __future__ import annotations

import ast
import sqlite3
import threading
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path

import pytest
from pydantic import BaseModel

from cuunan.comms.replies import CitizenReply, LastSeen
from cuunan.domain import models
from cuunan.domain.enums import Channel, EvidenceType, ResultSource, SourceExclusion, TeamMode
from cuunan.domain.models import (
    CitizenMessage,
    EvidenceItem,
    Incident,
    Location,
    RawMessage,
    RereadFlag,
    Team,
    Transcript,
    TranscriptSegment,
)
from cuunan.service import CommandCenter
from cuunan.store import MemoryStore
from cuunan.store import sqlite as sqlite_store
from cuunan.store.sqlite import SqliteStore, StoreError
from cuunan.store.vault import SqliteVault
from tests.durable_tools import durable, kill

AT = datetime(2025, 11, 19, 21, 0, tzinfo=UTC)
SRC = Path(__file__).resolve().parents[2] / "src" / "cuunan"


@pytest.fixture(params=["memory", "sqlite"])
def store(request, tmp_path):
    made = MemoryStore() if request.param == "memory" else SqliteStore(tmp_path / "store.sqlite")
    yield made
    made.close()


def message(msg_id: str = "m1", text: str = "nước lên tới mái") -> RawMessage:
    return RawMessage(msg_id=msg_id, channel=Channel.WEB, received_at=AT, text=text)


def team(team_id: str = "doi-1") -> Team:
    return Team(
        team_id=team_id, name="Đội 1 (tổng hợp)", mode=TeamMode.CA_NO, capacity=8, lat=12.9, lon=109.2
    )


def reply(n: int) -> CitizenMessage:
    return CitizenMessage(
        ticket_code=f"PHIEU{n}",
        contact_ref=None,
        channel=Channel.WEB,
        template_id="TIEP_NHAN",
        body_vi=f"câu {n}",
    )


# ------------------------------------------------------------------ chung cho hai bản
def test_rows_are_read_back_in_insertion_order(store):
    with store.lock:
        for i in (3, 1, 2):
            store.messages[f"m{i}"] = message(f"m{i}")
        store.msg_to_incident["m3"] = "sv-1"
    assert list(store.messages) == ["m3", "m1", "m2"]
    assert store.msg_to_incident == {"m3": "sv-1"}


def test_the_lock_is_reentrant_and_works_with_a_condition(store):
    turn, seen = threading.Condition(store.lock), []

    def waiter() -> None:
        with turn, store.lock:
            turn.wait_for(lambda: "m1" in store.messages, timeout=5)
            seen.append(list(store.messages))

    thread = threading.Thread(target=waiter)
    thread.start()
    with store.lock, turn:
        store.messages["m1"] = message()
        turn.notify_all()
    thread.join(5)
    assert seen == [["m1"]]
    with pytest.raises(RuntimeError):
        store.lock.release()  # không ai giữ: báo lỗi như ``RLock``


def test_reset_empties_every_table_and_starts_a_new_boot(store):
    with store.lock:
        store.messages["m1"] = message()
        store.outbox.append(reply(1))
        store.alerts_sent.add("sv-1")
        store.idempotency[("web", "k")] = ("m1", "dau-van")
    old = store.boot_id
    new = store.reset()
    assert new == store.boot_id != old
    assert [len(t) for t in (store.messages, store.outbox, store.alerts_sent, store.idempotency)] == [0] * 4


def test_events_are_numbered_and_never_persisted(store):
    first = store.emit("incident", AT, {"id": "sv-1"})
    second = store.emit("incident", AT, {"id": "sv-2"})
    assert second.seq == first.seq + 1


def test_both_stores_say_whether_data_survives(store):
    assert store.durable is isinstance(store, SqliteStore)
    assert store.restored is False
    assert store.write_ok is True


# ------------------------------------------------------------------ riêng bản SQLite
@pytest.fixture
def reopen(tmp_path) -> Callable[[], SqliteStore]:
    """Mở (lại) cùng một tệp; bản mở trước được đóng như khi tiến trình chết."""
    opened: list[SqliteStore] = []

    def open_again() -> SqliteStore:
        for s in opened:
            s.close(commit=False)
        opened.append(SqliteStore(tmp_path / "store.sqlite"))
        return opened[-1]

    yield open_again  # type: ignore[misc]
    for s in opened:
        s.close(commit=False)


def test_everything_written_under_the_lock_survives(reopen):
    store = reopen()
    with store.lock:
        store.messages["m2"], store.messages["m1"] = message("m2"), message("m1")
        store.teams["doi-1"] = team()
        store.outbox += [reply(1), reply(2)]
        store.idempotency[("web", "khóa")] = ("m1", "dau-van")
        store.alerts_sent.add("sv-1")
    again = reopen()
    assert again.restored
    assert list(again.messages) == ["m2", "m1"]
    assert again.messages["m1"] == message("m1")
    assert again.teams == {"doi-1": team()}
    assert [m.body_vi for m in again.outbox] == ["câu 1", "câu 2"]
    assert again.idempotency == {("web", "khóa"): ("m1", "dau-van")}
    assert again.alerts_sent == {"sv-1"}


def test_a_citizen_reply_survives_with_everything_else(reopen):
    """Câu trả lời ngắn của người dân (F16 T032) ghi được xuống đĩa: một kiểu chưa dựng xong mà làm hỏng lần ghi thì cả
    giao dịch hỏng theo, mã phiếu và mọi thay đổi khác cùng lần giữ khóa cũng mất."""
    store = reopen()
    received = CitizenReply("reply-1", "sv-1", "ref-1", "pin", Channel.ZALO, AT, battery_pct=15)
    with store.lock:
        store.tickets["ABC234"] = "sv-1"
        store.citizen_replies["reply-1"] = received
    assert store.write_ok
    again = reopen()
    assert again.tickets == {"ABC234": "sv-1"}
    assert again.citizen_replies == {"reply-1": received}


def test_last_seen_keeps_one_row_per_incident(reopen):
    """F16 T047: "lần cuối thấy" là bảng riêng, một dòng mỗi sự vụ; câu trả lời mới hơn ghi đè, còn sau lần mở lại."""
    store = reopen()
    with store.lock:
        store.last_seen["sv-1"] = LastSeen("sv-1", AT, 15)
    with store.lock:
        store.last_seen["sv-1"] = LastSeen("sv-1", AT.replace(minute=10), 12)
    again = reopen()
    assert again.last_seen == {"sv-1": LastSeen("sv-1", AT.replace(minute=10), 12)}


def test_transcript_and_reread_flags_survive(reopen):
    """F20: bản phiên âm và cờ "đọc lại" còn sau khi mở lại, kể cả khi người trực vừa gỡ cờ; làm mới dữ liệu thì mất."""
    said = TranscriptSegment(start_s=0, end_s=2, text="sáu người", confidence=0.4, speaker="nguoi_goi")
    transcript = Transcript(
        msg_id="m1",
        duration_s=2,
        segments=[said],
        engine="fake",
        model_version="fake@1",
        params_version="p1",
        source=ResultSource.LIVE,
        synthetic=True,
    )
    flag = RereadFlag(field="people_count", reason="low_confidence", heard=["6"], chosen="6")
    store = reopen()
    with store.lock:
        store.transcripts["m1"], store.reread_flags["m1"] = transcript, [flag]
    with store.lock:
        store.reread_flags["m1"] = [flag.model_copy(update={"status": "confirmed"})]
    again = reopen()
    assert again.transcripts == {"m1": transcript}
    assert [f.status for f in again.reread_flags["m1"]] == ["confirmed"]
    again.reset()
    assert (again.transcripts, again.reread_flags) == ({}, {})


def test_every_part_of_a_durable_center_has_a_complete_schema(settings, tmp_path):
    """Mọi phần mà bàn trực đăng ký vào kho SQLite có lược đồ Pydantic dựng xong (kiểu nhập chỉ khi kiểm kiểu thì không
    dựng được, và lần ghi đầu tiên có phần đó sẽ hỏng cả giao dịch)."""
    center = CommandCenter(durable(settings, state_dir=tmp_path), use_configured_client=False)
    try:
        assert isinstance(center.store, SqliteStore)
        parts = center.store._parts
        assert "citizen_replies" in parts
        incomplete = sorted(name for name, part in parts.items() if not part._type.pydantic_complete)
        assert incomplete == []
    finally:
        kill(center)


def test_no_field_hidden_from_the_api_is_lost_on_disk(reopen):
    """Trường ``exclude=True`` không có trong JSON của hợp đồng: thêm một trường như vậy thì phải lưu nó riêng."""
    hidden = {
        f"{model.__name__}.{name}"
        for model in vars(models).values()
        if isinstance(model, type) and issubclass(model, BaseModel)
        for name, field in model.model_fields.items()
        if field.exclude
    }
    assert hidden == {"Incident.requests"}
    assert "incident_requests" in reopen()._parts


def test_an_edit_and_a_removal_survive(reopen):
    store = reopen()
    with store.lock:
        store.messages["m1"], store.messages["m2"] = message("m1"), message("m2")
    with store.lock:
        store.messages["m1"] = message("m1", "nước rút rồi")
        del store.messages["m2"]
    again = reopen()
    assert {k: m.text for k, m in again.messages.items()} == {"m1": "nước rút rồi"}


def test_dying_while_holding_the_lock_leaves_the_state_before_it(reopen, tmp_path):
    """Một lần giữ khóa là một giao dịch: chết giữa chừng thì không thay đổi nào của lần đó còn lại."""
    store = reopen()
    with store.lock:
        store.messages["m1"] = message("m1")
    store.lock.acquire()
    store.messages["m2"] = message("m2")
    store.msg_to_incident["m1"] = "sv-1"
    again = reopen()
    assert list(again.messages) == ["m1"]
    assert again.msg_to_incident == {}


def test_waiting_on_a_condition_saves_first(reopen):
    """Luồng chờ lượt ghi (``_intake_turn.wait_for``) nhả khóa: phần đã ghi phải xuống đĩa như mọi lần nhả khóa khác."""
    store = reopen()
    turn = threading.Condition(store.lock)
    with turn:
        store.messages["m1"] = message("m1")
        turn.wait(timeout=0.01)
        again_rows = store._db.execute("SELECT key FROM state WHERE part = 'messages'").fetchall()  # type: ignore[union-attr]
    assert again_rows == [("m1",)]


def test_a_second_process_is_refused(reopen, tmp_path):
    reopen()
    with pytest.raises(StoreError, match="tiến trình khác"):
        SqliteStore(tmp_path / "store.sqlite")


def test_a_broken_file_is_reported_and_kept(tmp_path):
    path = tmp_path / "store.sqlite"
    path.write_bytes(b"khong phai sqlite " * 500)
    with pytest.raises(StoreError, match="hỏng"):
        SqliteStore(path)
    assert path.read_bytes().startswith(b"khong phai sqlite")


def test_an_unreadable_row_is_an_error_without_its_text(reopen, tmp_path):
    store = reopen()
    with store.lock:
        store.messages["m1"] = message("m1")
    store.close()
    with sqlite3.connect(tmp_path / "store.sqlite") as db:
        db.execute("UPDATE state SET doc = '{\"text\": \"nội dung riêng\"}' WHERE part = 'messages'")
    db.close()
    with pytest.raises(StoreError) as err:
        SqliteStore(tmp_path / "store.sqlite")
    assert "messages" in str(err.value)
    assert "nội dung riêng" not in str(err.value)


def test_a_newer_schema_is_refused(reopen, tmp_path):
    reopen().close()
    with sqlite3.connect(tmp_path / "store.sqlite") as db:
        db.execute("PRAGMA user_version = 99")
    db.close()
    with pytest.raises(StoreError, match="phiên bản 99"):
        SqliteStore(tmp_path / "store.sqlite")


def test_a_failed_write_is_reported_and_retried(reopen, monkeypatch):
    """Đĩa đầy không làm dừng bàn trực: cờ ``write_ok`` tắt, và thay đổi được ghi ở lần nhả khóa sau."""
    store = reopen()
    real, broken = store._write, True

    def flaky(changes):
        if broken:
            raise sqlite3.OperationalError("database or disk is full")
        real(changes)

    monkeypatch.setattr(store, "_write", flaky)
    with store.lock:
        store.messages["m1"] = message("m1")
    assert store.write_ok is False
    broken = False
    with store.lock:
        pass
    assert store.write_ok is True
    assert list(reopen().messages) == ["m1"]


def incident(n: int) -> Incident:
    return Incident(
        incident_id=f"sv-{n}",
        report_ids=[f"m{n}"],
        location=Location(raw_text="thôn Phú Hữu"),
        first_reported_at=AT,
        last_update_at=AT,
    )


def _serialised(store: SqliteStore, monkeypatch: pytest.MonkeyPatch) -> list[str]:
    """Tên phần của mỗi dòng được chép ra JSON từ lúc này."""
    seen: list[str] = []
    real = sqlite_store._Part._doc

    def counted(part, value):
        seen.append(part.name)
        return real(part, value)

    monkeypatch.setattr(sqlite_store._Part, "_doc", counted)
    return seen


def test_a_save_reads_only_the_incidents_that_changed(reopen, monkeypatch):
    """Mỗi lần nhả khóa mà chép lại mọi sự vụ thì bàn trực chậm dần theo số sự vụ (đo 72 giờ: 85 ms mỗi lần ghi)."""
    monkeypatch.setattr(sqlite_store, "RECHECK_PER_COMMIT", 0)
    store = reopen()
    with store.lock:
        store.incidents.update({f"sv-{n}": incident(n) for n in range(200)})
    seen = _serialised(store, monkeypatch)
    with store.lock:
        pass
    assert seen == []
    changed = store.incidents["sv-7"]
    with store.lock:
        changed.people_count = 4
        changed.evidence = [
            EvidenceItem(
                evidence_id="ev-1", type=EvidenceType.VUNG_NGAP, detail="mưa", source="kiểm thử", at=AT
            )
        ]
    with store.lock:
        changed.evidence.append(changed.evidence[0].model_copy(update={"evidence_id": "ev-2"}))
    with store.lock:
        changed.excluded_reports["m9"] = SourceExclusion.TRUNG_CHU
    assert seen == ["incidents"] * 3
    again = reopen().incidents["sv-7"]
    assert again == changed.model_copy(update={"requests": []})
    assert (len(again.evidence), list(again.excluded_reports)) == (2, ["m9"])


def test_a_nested_edit_that_the_cheap_check_cannot_see_still_reaches_the_disk(reopen, monkeypatch, caplog):
    """Lưới an toàn: mã lỡ sửa thẳng một đối tượng bên trong thì vài lần ghi sau nó vẫn xuống đĩa, và nhật ký máy chủ có
    dòng báo. Lần ghi đầu chưa chắc có: vì vậy bộ kiểm thử soát mọi dòng (conftest)."""
    monkeypatch.setattr(sqlite_store, "RECHECK_PER_COMMIT", 2)
    store = reopen()
    with store.lock:
        store.incidents.update({f"sv-{n}": incident(n) for n in range(5)})
    store.incidents["sv-4"].location.raw_text = "thôn Mỹ Xuân"
    for _ in range(4):
        with store.lock:
            pass
    assert reopen().incidents["sv-4"].location.raw_text == "thôn Mỹ Xuân"
    assert sqlite_store._Part.missed == 1
    assert "sửa tại chỗ" in caplog.text
    assert "Mỹ Xuân" not in caplog.text  # nội dung sự vụ không vào nhật ký máy chủ
    monkeypatch.setattr(sqlite_store._Part, "missed", 0)


def test_reset_leaves_no_old_text_on_disk(reopen, tmp_path):
    store = reopen()
    with store.lock:
        store.messages["m1"] = message("m1", "cau chuyen rieng cua nha ong Ba")
    store.reset()
    store.close()
    for path in tmp_path.glob("store.sqlite*"):
        assert b"cau chuyen rieng" not in path.read_bytes()


def test_vault_keeps_references_and_salt_and_wipes_both(tmp_path):
    path = tmp_path / "vault.sqlite"
    vault = SqliteVault(path)
    ref, mark = vault.store("0900000123"), vault.location_hash(12.95, 109.27)
    vault.close()

    again = SqliteVault(path)
    assert again.reveal(ref) == "0900000123"
    assert again.location_hash(12.95, 109.27) == mark
    again.close()

    fresh = SqliteVault(path, wipe=True)
    assert fresh.reveal(ref) is None
    assert fresh.location_hash(12.95, 109.27) != mark
    fresh.close()
    for file in tmp_path.glob("vault.sqlite*"):
        assert b"0900000123" not in file.read_bytes()


def test_only_the_storage_layer_imports_a_database_driver():
    """ADR-0005: đổi sang Postgres chỉ được chạm ``store/``; nhật ký và lệnh đặt lại có tệp SQLite riêng của chúng.

    ``geo/admin.py`` chỉ đọc bảng đơn vị hành chính đi kèm thư viện ``vietnamadminunits``, không phải dữ liệu vận hành.
    """
    allowed = {"store", "ledger", "ops"}
    read_only_reference = {Path("geo/admin.py")}
    offenders = []
    for path in SRC.rglob("*.py"):
        if path.relative_to(SRC) in read_only_reference:
            continue
        package = path.relative_to(SRC).parts[0]
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            names = (
                [a.name for a in node.names]
                if isinstance(node, ast.Import)
                else [node.module or ""]
                if isinstance(node, ast.ImportFrom)
                else []
            )
            if package not in allowed and any(
                n.split(".")[0] in {"sqlite3", "psycopg", "asyncpg", "sqlalchemy"} for n in names
            ):
                offenders.append(str(path.relative_to(SRC)))
    assert offenders == []


def test_a_number_that_failed_to_reach_the_disk_is_written_at_the_next_try(tmp_path):
    """Đĩa đầy đúng lúc cất số: bộ nối kênh giao lại tin và cất lại số. Số phải xuống đĩa ở lần đó, nếu không thì sau khi
    khởi động lại không ai gọi được người báo tin."""
    vault = SqliteVault(tmp_path / "vault.sqlite3", contact_key=b"k" * 32)
    db = vault._db
    assert db is not None
    db.execute("PRAGMA query_only = ON")  # mọi lệnh ghi báo lỗi, như khi đĩa đầy
    with pytest.raises(sqlite3.OperationalError):
        vault.store("0900000123")
    db.execute("PRAGMA query_only = OFF")
    ref = vault.store("0900000123")
    vault.close()
    again = SqliteVault(tmp_path / "vault.sqlite3", contact_key=b"k" * 32)
    try:
        assert again.reveal(ref) == "0900000123"
    finally:
        again.close()
