import hashlib
import json
from datetime import UTC, datetime

import pytest
from pydantic import ValidationError

from cuunan.domain.enums import ActorKind
from cuunan.domain.models import DecisionLogEntry
from cuunan.ledger import GENESIS, DecisionLedger, LedgerIntegrityError


def _fill(ledger: DecisionLedger, n: int = 3) -> None:
    for k in range(n):
        ledger.append(
            actor_kind=ActorKind.SYSTEM, actor_id="t", action=f"A{k}", payload={"k": k, "vi": "Hòa Thịnh"}
        )


def test_chain_links_and_verifies():
    ledger = DecisionLedger()
    _fill(ledger)
    entries = list(ledger)
    assert entries[0].prev_hash == GENESIS
    assert all(entries[i].prev_hash == entries[i - 1].hash for i in range(1, 3))
    assert ledger.verify()


def test_tampering_is_detected():
    ledger = DecisionLedger()
    _fill(ledger)
    forged = ledger._entries[1].model_copy(update={"payload": {"k": 99}})
    ledger._entries[1] = forged
    with pytest.raises(LedgerIntegrityError, match="số thứ tự 1"):
        ledger.verify()


def test_deleting_an_entry_is_detected():
    ledger = DecisionLedger()
    _fill(ledger, 4)
    del ledger._entries[2]
    with pytest.raises(LedgerIntegrityError):
        ledger.verify()


def test_persists_and_reloads(tmp_path):
    path = tmp_path / "ledger.jsonl"
    a = DecisionLedger(path)
    _fill(a)
    b = DecisionLedger(path)
    assert len(b) == 3
    assert b.head == a.head


def test_reload_detects_file_edit(tmp_path):
    path = tmp_path / "ledger.jsonl"
    _fill(DecisionLedger(path))
    path.write_text(path.read_text(encoding="utf-8").replace('"k":1', '"k":7'), encoding="utf-8")
    with pytest.raises(LedgerIntegrityError):
        DecisionLedger(path)


# ------------------------------------------------------------------ xoay chuỗi khi làm mới dữ liệu demo (C4)
def _rotate(ledger: DecisionLedger, archive):
    return ledger.rotate(
        archive, actor_kind=ActorKind.SYSTEM, actor_id="nhat-ky", action="LEDGER:CHUOI_MOI", payload={"x": 1}
    )


def test_rotate_moves_the_persisted_chain_intact_and_links_the_new_one(tmp_path):
    path, archive = tmp_path / "ledger.jsonl", tmp_path / "ledger-archive" / "ledger-1.jsonl"
    ledger = DecisionLedger(path)
    _fill(ledger, 4)
    old_head, old_lines = ledger.head, path.read_text(encoding="utf-8")
    first = _rotate(ledger, archive)
    assert archive.read_text(encoding="utf-8") == old_lines  # cất nguyên vẹn, không sửa dòng nào
    closed = DecisionLedger(archive)  # nạp lại là kiểm cả chuỗi
    assert (len(closed), closed.head) == (4, old_head)
    assert (first.seq, first.prev_hash, first.action) == (0, GENESIS, "LEDGER:CHUOI_MOI")
    assert first.payload == {
        "x": 1,
        "previous_head": old_head,
        "previous_entries": 4,
        "archive": "ledger-1.jsonl",
    }
    reopened = DecisionLedger(path)  # tệp đang dùng chỉ còn chuỗi mới, vẫn kiểm được
    assert [e.hash for e in reopened] == [first.hash]
    assert ledger.verify()
    _fill(ledger, 1)
    assert len(DecisionLedger(path)) == 2


def test_rotate_writes_an_in_memory_chain_to_the_archive(tmp_path):
    archive = tmp_path / "a" / "ledger-mem.jsonl"
    ledger = DecisionLedger()
    _fill(ledger, 3)
    old = list(ledger)
    first = _rotate(ledger, archive)
    assert list(DecisionLedger(archive)) == old  # không mất dòng nào dù không bật lưu tệp
    assert list(ledger) == [first]
    assert first.payload["previous_head"] == old[-1].hash
    assert ledger.verify()


def test_rotate_never_overwrites_an_existing_archive(tmp_path):
    path, archive = tmp_path / "ledger.jsonl", tmp_path / "ledger-1.jsonl"
    archive.write_text("chuỗi cũ\n", encoding="utf-8")
    ledger = DecisionLedger(path)
    _fill(ledger, 2)
    with pytest.raises(FileExistsError):
        _rotate(ledger, archive)
    assert archive.read_text(encoding="utf-8") == "chuỗi cũ\n"
    assert len(ledger) == 2  # chuỗi đang dùng không đổi
    assert len(DecisionLedger(path)) == 2


def _closing() -> dict:
    return {
        "actor_kind": ActorKind.HUMAN,
        "actor_id": "chi-huy-a",
        "action": "DEMO_RESET",
        "payload": {"k": "x"},
    }


def test_rotate_closes_the_old_chain_in_the_archive_only(tmp_path):
    """Dòng khép chuỗi (DEMO_RESET) nằm cuối chuỗi cũ trong tệp lưu trữ, không ở chuỗi đang dùng."""
    path, archive = tmp_path / "ledger.jsonl", tmp_path / "ledger-archive" / "ledger-1.jsonl"
    ledger = DecisionLedger(path)
    _fill(ledger, 2)
    old_head = ledger.head
    first = ledger.rotate(
        archive,
        closing=_closing(),
        actor_kind=ActorKind.SYSTEM,
        actor_id="nhat-ky",
        action="LEDGER:CHUOI_MOI",
    )
    closed = list(DecisionLedger(archive))
    assert [e.action for e in closed] == ["A0", "A1", "DEMO_RESET"]
    assert closed[-1].prev_hash == old_head
    assert first.payload["previous_head"] == closed[-1].hash
    assert first.payload["previous_entries"] == 3
    assert [e.action for e in DecisionLedger(path)] == ["LEDGER:CHUOI_MOI"]


def test_rotate_closes_an_in_memory_chain_in_the_archive(tmp_path):
    archive = tmp_path / "ledger-mem.jsonl"
    ledger = DecisionLedger()
    _fill(ledger, 1)
    first = ledger.rotate(
        archive,
        closing=_closing(),
        actor_kind=ActorKind.SYSTEM,
        actor_id="nhat-ky",
        action="LEDGER:CHUOI_MOI",
    )
    assert [e.action for e in DecisionLedger(archive)] == ["A0", "DEMO_RESET"]
    assert list(ledger) == [first]


def test_a_rotation_that_cannot_move_the_file_writes_nothing(tmp_path, monkeypatch):
    """Windows: tệp nhật ký đang bị chương trình khác mở thì không chuyển được. Chuỗi đang dùng không có dòng khép
    chuỗi nào (không ghi một lần làm mới chưa xảy ra), không có tệp lưu trữ."""
    import pathlib

    path, archive = tmp_path / "ledger.jsonl", tmp_path / "ledger-archive" / "ledger-1.jsonl"
    ledger = DecisionLedger(path)
    _fill(ledger, 2)
    before = path.read_text(encoding="utf-8")

    def locked(self, target):  # type: ignore[no-untyped-def]
        raise PermissionError(32, "The process cannot access the file", str(self))

    monkeypatch.setattr(pathlib.Path, "replace", locked)
    with pytest.raises(PermissionError):
        ledger.rotate(
            archive,
            closing=_closing(),
            actor_kind=ActorKind.SYSTEM,
            actor_id="nhat-ky",
            action="LEDGER:CHUOI_MOI",
        )
    assert [e.action for e in ledger] == ["A0", "A1"]
    assert path.read_text(encoding="utf-8") == before
    assert not archive.exists()
    assert ledger.verify()


@pytest.mark.parametrize("fails_at", [1, 2], ids=["dong-dau-chuoi-moi", "dong-khep-chuoi-cu"])
def test_a_rotation_that_runs_out_of_space_puts_the_file_back(tmp_path, monkeypatch, fails_at):
    """Hết chỗ sau khi tệp đã chuyển đi: tệp về chỗ cũ, không còn dòng ghi dở ở đâu, và vẫn ghi tiếp được."""
    import errno

    import cuunan.ledger.ledger as ledger_module

    path, archive = tmp_path / "ledger.jsonl", tmp_path / "ledger-archive" / "ledger-1.jsonl"
    ledger = DecisionLedger(path)
    _fill(ledger, 2)
    before, calls, write = path.read_text(encoding="utf-8"), [], ledger_module._write_lines

    def full(target, entries, mode):
        calls.append(target)
        if len(calls) == fails_at:
            with target.open(mode, encoding="utf-8") as fh:
                fh.write('{"seq": 2, "at": "20')  # ghi được một nửa rồi hết chỗ
            raise OSError(errno.ENOSPC, "No space left on device", str(target))
        write(target, entries, mode)

    with monkeypatch.context() as full_disk:
        full_disk.setattr(ledger_module, "_write_lines", full)
        with pytest.raises(OSError, match="No space left"):
            ledger.rotate(
                archive,
                closing=_closing(),
                actor_kind=ActorKind.SYSTEM,
                actor_id="nhat-ky",
                action="LEDGER:CHUOI_MOI",
            )
    assert path.read_text(encoding="utf-8") == before
    assert not archive.exists()
    _fill(ledger, 1)
    assert len(DecisionLedger(path)) == 3


# ------------------------------------------------------------------ F02 T003: băm cố định và trình kiểm tra quyết định của người
GOLDEN_HASH = "ad470781c49f687d4070c822bcb1aad3668888b85540d32568ff3c50f19867a4"


def _golden_entry(monkeypatch):
    """Bản ghi mẫu của contracts/ledger-canonical-form.md mục 5 (dữ liệu tổng hợp)."""
    import cuunan.ledger.ledger as ledger_module

    monkeypatch.setattr(ledger_module, "RULESET_VERSION", "demo")
    return DecisionLedger().append(
        actor_kind=ActorKind.SYSTEM,
        actor_id="cong-tiep-nhan",
        action="MSG:RECEIVED",
        payload={"msg_id": "msg_demo_0001", "channel": "zalo", "source_ref": "S1#1", "pii_masked": 1},
        at=datetime(2025, 11, 19, 1, 0, tzinfo=UTC),
    )


def test_golden_hash_unchanged_when_new_fields_empty(monkeypatch):
    """AC-F02-07 (D2): thêm trường mới không đổi băm của bản ghi không dùng chúng; bên thứ ba tính lại được."""
    entry = _golden_entry(monkeypatch)
    assert entry.hash == GOLDEN_HASH
    stored = json.loads(entry.model_dump_json(exclude_none=False))
    assert "approver_id" not in stored or stored["approver_id"] is None
    body = {k: v for k, v in stored.items() if k != "hash"}
    for optional in ("approver_id", "inputs_hash", "idempotency_key", "release_id", "locale_pack"):
        if body.get(optional, "") is None:
            del body[optional]  # mục 2 bước 3 của hợp đồng: bỏ khóa mới khi giá trị null
    canonical = json.dumps(body, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    assert hashlib.sha256(canonical).hexdigest() == GOLDEN_HASH


def _human_entry(action: str, **extra):
    return DecisionLogEntry(
        seq=0,
        at=datetime(2025, 11, 19, 1, 0, tzinfo=UTC),
        actor_kind=ActorKind.HUMAN,
        actor_id="chi-huy-a",
        action=action,
        ruleset_version="demo",
        prev_hash=GENESIS,
        hash="0" * 64,
        **extra,
    )


@pytest.mark.parametrize(
    "action", ["PLAN:DA_DUYET", "PLAN:TU_CHOI", "PRIORITY_OVERRIDE", "EXPORT", "STATE:PROPOSED->ASSIGNED"]
)
def test_entry_requires_approver_for_human_decisions(action):
    """D5: quyết định của người ở tập I1, I3, AG3, AG4 phải mang approver_id bằng actor_id."""
    inputs = {"inputs_hash": "a" * 64} if action.startswith("PLAN:") or action == "PRIORITY_OVERRIDE" else {}
    with pytest.raises(ValidationError, match="approver_id"):
        _human_entry(action, **inputs)
    with pytest.raises(ValidationError, match="approver_id"):
        _human_entry(action, approver_id="nguoi-khac", **inputs)
    assert _human_entry(action, approver_id="chi-huy-a", **inputs).approver_id == "chi-huy-a"


def test_rejection_transition_requires_approver():
    with pytest.raises(ValidationError, match="approver_id"):
        _human_entry("STATE:REVIEW->REJECTED")
    assert _human_entry("STATE:REVIEW->REJECTED", approver_id="chi-huy-a")


@pytest.mark.parametrize("action", ["PLAN:DE_XUAT", "PLAN:DA_DUYET", "PRIORITY_OVERRIDE"])
def test_decision_entries_require_inputs_hash(action):
    """D4: bản ghi kế hoạch và đổi mức phải mang băm đầu vào 64 ký tự hex."""
    with pytest.raises(ValidationError, match="inputs_hash"):
        _human_entry(action, approver_id="chi-huy-a")
    with pytest.raises(ValidationError, match="inputs_hash"):
        _human_entry(action, approver_id="chi-huy-a", inputs_hash="khong-phai-hex")
    assert _human_entry(action, approver_id="chi-huy-a", inputs_hash="b" * 64)


def test_other_human_actions_do_not_need_an_approver():
    assert _human_entry("CALLBACK").approver_id is None
    assert _human_entry("STATE:TRIAGED->PROPOSED").approver_id is None


# ------------------------------------------------------------------ F02 T009: kiểm chứng chỉ đúng số thứ tự đứt, đọc lại tệp
def _lines(path):
    return path.read_text(encoding="utf-8").splitlines(keepends=True)


def test_verify_pinpoints_tampered_seq_50(tmp_path, ledger_with):
    """AC-F02-01: sửa một trường của bản ghi 50 trong tệp lưu thì phép kiểm chứng chỉ đúng 50."""
    path = tmp_path / "ledger.jsonl"
    ledger = ledger_with(100, path)
    lines = _lines(path)
    lines[50] = lines[50].replace('"k":50', '"k":5000')
    path.write_text("".join(lines), encoding="utf-8")
    with pytest.raises(LedgerIntegrityError) as err:
        ledger.verify()
    assert (err.value.seq, err.value.reason) == (50, "hash_mismatch")
    assert "số thứ tự 50" in str(err.value)
    assert ledger.check() == {
        "valid": False,
        "entries": 100,
        "head": ledger.head,
        "broken_seq": 50,
        "reason": "hash_mismatch",
        "error": str(err.value),
    }


def test_verify_pinpoints_deleted_seq_50(tmp_path, ledger_with):
    """AC-F02-05: xóa bản ghi 50 thì số thứ tự đứt đầu tiên là 50."""
    path = tmp_path / "ledger.jsonl"
    ledger = ledger_with(100, path)
    lines = _lines(path)
    del lines[50]
    path.write_text("".join(lines), encoding="utf-8")
    with pytest.raises(LedgerIntegrityError) as err:
        ledger.verify()
    assert (err.value.seq, err.value.reason) == (50, "seq_gap")


def test_verify_detects_inserted_entry(tmp_path, ledger_with):
    """AC-F02-05: chèn một bản ghi giả có băm tự khớp vào giữa chuỗi, không tính lại các bản ghi sau, vẫn bị bắt."""
    path = tmp_path / "ledger.jsonl"
    ledger = ledger_with(100, path)
    entries = list(ledger)
    fake = DecisionLedger()
    for e in entries[:50]:
        fake._entries.append(e)
    forged = fake.append(
        actor_kind=ActorKind.SYSTEM, actor_id="ke-gian", action="TEST:GIA", payload={"k": -1}
    )
    lines = _lines(path)
    lines.insert(50, forged.model_dump_json() + "\n")
    path.write_text("".join(lines), encoding="utf-8")
    with pytest.raises(LedgerIntegrityError) as err:
        ledger.verify()
    assert err.value.seq == 51  # bản ghi giả tự khớp; bản ghi kế tiếp (số cũ 50) không còn nối đúng vị trí
    assert err.value.reason in {"seq_gap", "prev_mismatch"}


def test_verify_rereads_persisted_file(tmp_path, ledger_with):
    """T015: phép kiểm chứng đọc lại kho lưu, nên can thiệp vào tệp bị bắt mà không cần khởi động lại."""
    path = tmp_path / "ledger.jsonl"
    ledger = ledger_with(3, path)
    assert ledger.verify()
    path.write_text(path.read_text(encoding="utf-8").replace('"k":1', '"k":7'), encoding="utf-8")
    with pytest.raises(LedgerIntegrityError) as err:
        ledger.verify()
    assert err.value.seq == 1
    assert ledger.check()["valid"] is False


def test_verify_reports_unreadable_line(tmp_path, ledger_with):
    path = tmp_path / "ledger.jsonl"
    ledger = ledger_with(3, path)
    lines = _lines(path)
    lines[2] = "{không phải JSON\n"
    path.write_text("".join(lines), encoding="utf-8")
    with pytest.raises(LedgerIntegrityError) as err:
        ledger.verify()
    assert (err.value.seq, err.value.reason) == (2, "parse_error")


def test_check_on_a_valid_chain_keeps_the_old_shape(ledger_with):
    ledger = ledger_with(5)
    assert ledger.check() == {"valid": True, "entries": 5, "head": ledger.head}
