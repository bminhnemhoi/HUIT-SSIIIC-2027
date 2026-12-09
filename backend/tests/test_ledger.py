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
