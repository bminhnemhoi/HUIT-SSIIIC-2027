"""F02 T032: neo đầu chuỗi trên báo cáo nhanh (AC-F02-15, data-model.md mục 6, contracts/ledger-canonical-form.md mục 4).

Báo cáo nhanh lúc 10:00 in số thứ tự cuối N và băm của bản ghi đó. Neo đã rời hệ thống (in, gửi đi), nên sau đó cắt
đuôi kho hay viết lại cả chuỗi rồi tính lại băm đều không khớp neo được nữa.
"""

from datetime import UTC, datetime
from pathlib import Path

from fastapi.testclient import TestClient

from cuunan.api import main as api
from cuunan.domain.enums import ActorKind
from cuunan.ledger import DecisionLedger
from cuunan.reports import anchor_message_vi, check_anchor, ledger_anchor, sitrep_numbers, sitrep_text
from tests.test_api import CHI_HUY


def _append(ledger: DecisionLedger, n: int, tag: str) -> None:
    for k in range(n):
        ledger.append(
            actor_kind=ActorKind.SYSTEM, actor_id="kiem-thu", action=f"TEST:{tag}{k}", payload={"k": k}
        )


def test_sitrep_prints_the_anchor(center):
    _append(center.ledger, 20, "a")
    anchor = ledger_anchor(center.ledger)
    entries = list(center.ledger)
    assert anchor == {"seq": entries[-1].seq, "hash": entries[-1].hash}
    nums = sitrep_numbers([], [], center.now())
    text = sitrep_text(nums, area="Đắk Lắk", anchor=anchor)
    assert f"Neo nhật ký: #{anchor['seq']} · {anchor['hash'][:12]}…" in text
    assert check_anchor(center.ledger, anchor) == "ok"


def test_sitrep_anchor_detects_tail_truncation(tmp_path: Path):
    """Cắt từ một số thứ tự không lớn hơn N: chuỗi còn lại hợp lệ nhưng ngắn hơn, hoặc được ghi tiếp bằng bản ghi khác."""
    path = tmp_path / "ledger.jsonl"
    ledger = DecisionLedger(path)
    _append(ledger, 20, "a")
    anchor = ledger_anchor(ledger)  # #19, in trên báo cáo lúc 10:00
    lines = path.read_text(encoding="utf-8").splitlines(keepends=True)
    path.write_text("".join(lines[:15]), encoding="utf-8")
    cut = DecisionLedger(path)
    assert cut.verify()  # tự nó vẫn là một chuỗi hợp lệ
    assert check_anchor(cut, anchor) == "missing"
    assert anchor_message_vi(anchor, "missing") == "nhật ký không khớp neo #19 (thiếu bản ghi #19)"
    _append(cut, 10, "b")  # ghi tiếp cho đủ dài: bản ghi #19 bây giờ là bản ghi khác
    assert check_anchor(cut, anchor) == "mismatch"


def test_anchor_detects_full_rewrite():
    """Viết lại toàn bộ rồi tính lại băm: chuỗi mới hợp lệ, đủ dài, nhưng băm ở #N khác neo."""
    original = DecisionLedger()
    _append(original, 20, "a")
    anchor = ledger_anchor(original)
    forged = DecisionLedger()
    _append(forged, 25, "z")
    assert forged.verify()
    assert check_anchor(forged, anchor) == "mismatch"
    assert anchor_message_vi(anchor, "mismatch") == "nhật ký không khớp neo #19 (băm khác)"


def test_empty_ledger_has_no_anchor():
    assert ledger_anchor(DecisionLedger()) is None
    assert "Neo nhật ký" not in sitrep_text(sitrep_numbers([], [], datetime.now(UTC)), anchor=None)


def test_sitrep_api_returns_the_anchor_and_checks_one(settings, monkeypatch):
    monkeypatch.setattr(api, "get_settings", lambda: settings)
    with TestClient(api.app) as c:
        _append(api.app.state.center.ledger, 5, "a")
        body = c.get("/api/reports/sitrep").json()
        anchor = body["anchor"]
        assert anchor == ledger_anchor(api.app.state.center.ledger)
        assert f"#{anchor['seq']} · {anchor['hash'][:12]}…" in body["text_vi"]
        ok = c.get("/api/ledger/anchor", params=anchor, headers=CHI_HUY).json()
        assert ok == {
            "status": "ok",
            "seq": anchor["seq"],
            "hash": anchor["hash"],
            "message_vi": "nhật ký khớp neo",
        }
        bad = c.get(
            "/api/ledger/anchor", params={"seq": anchor["seq"], "hash": "0" * 64}, headers=CHI_HUY
        ).json()
        assert (bad["status"], bad["message_vi"]) == (
            "mismatch",
            f"nhật ký không khớp neo #{anchor['seq']} (băm khác)",
        )
