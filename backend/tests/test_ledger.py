import pytest

from cuunan.domain.enums import ActorKind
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
    with pytest.raises(LedgerIntegrityError, match="dòng 1"):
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
