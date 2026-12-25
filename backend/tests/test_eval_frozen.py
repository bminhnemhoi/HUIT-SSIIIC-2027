"""Kiểm thử sổ đóng băng bộ ca và giao thức đánh giá (F24 T013, AC-F24-12, AC-F24-14)."""

from __future__ import annotations

import hashlib
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from eval.freeze import FreezeError, load_frozen, record_freeze, sha256_lf, verify  # noqa: E402


def test_hash_match_allows_result_mode(tmp_path):
    case_file = tmp_path / "giu-rieng-01.yaml"
    case_file.write_text("- id: H01\n  text: nuoc len\n", encoding="utf-8")
    ledger = tmp_path / "FROZEN.md"
    record_freeze([case_file], ledger, approvers="Vai A, Vai C", note="test", root=tmp_path)

    res = verify(case_file, mode="ket-qua", frozen_path=ledger, root=tmp_path)
    assert res.allowed is True
    assert res.effective_mode == "ket-qua"
    assert res.matched is True


def test_hash_mismatch_refuses_result_mode(tmp_path):
    case_file = tmp_path / "giu-rieng-01.yaml"
    case_file.write_text("- id: H01\n  text: nuoc len\n", encoding="utf-8")
    ledger = tmp_path / "FROZEN.md"
    record_freeze([case_file], ledger, approvers="Vai A, Vai C", note="test", root=tmp_path)

    # Sửa đúng 1 ký tự sau khi đóng băng
    case_file.write_text("- id: H01\n  text: nuoc len!\n", encoding="utf-8")

    with pytest.raises(FreezeError, match="băm"):
        verify(case_file, mode="ket-qua", frozen_path=ledger, root=tmp_path)

    # Chế độ kham-pha vẫn chạy được nhưng ghi rõ lý do lệch băm
    exp = verify(case_file, mode="kham-pha", frozen_path=ledger, root=tmp_path)
    assert exp.allowed is True
    assert exp.effective_mode == "kham-pha"
    assert exp.matched is False
    assert "lệch" in exp.reason.lower() or "băm" in exp.reason.lower()


def test_unregistered_file_is_exploratory(tmp_path):
    case_file = tmp_path / "chua-dang-ky.yaml"
    case_file.write_text("- id: X01\n", encoding="utf-8")
    ledger = tmp_path / "FROZEN.md"
    ledger.write_text(
        "| Tệp | sha256 | Ngày | Vai duyệt | Ghi chú |\n|---|---|---|---|---|\n", encoding="utf-8"
    )

    with pytest.raises(FreezeError):
        verify(case_file, mode="ket-qua", frozen_path=ledger, root=tmp_path)

    exp = verify(case_file, mode="kham-pha", frozen_path=ledger, root=tmp_path)
    assert exp.allowed is True
    assert exp.effective_mode == "kham-pha"
    assert exp.matched is False


def test_protocol_change_marks_exploratory(tmp_path):
    protocol = tmp_path / "PROTOCOL.md"
    protocol.write_text(
        "# Giao thức đánh giá\n\n"
        "## Nhật ký thay đổi\n\n"
        "| Ngày | Chỉ số ảnh hưởng | Lý do | Sau lần chạy đầu |\n"
        "|---|---|---|---|\n"
        "| 2026-12-20 | macro_f1 | đổi cách tính trọng số lớp | Có |\n",
        encoding="utf-8",
    )
    ledger = tmp_path / "FROZEN.md"
    record_freeze([protocol], ledger, approvers="Vai A", note="giao thức", root=tmp_path)

    res = verify(protocol, mode="ket-qua", frozen_path=ledger, root=tmp_path, metric="macro_f1")
    assert res.effective_mode == "kham-pha"
    assert "kham-pha" in res.effective_mode
    assert "macro_f1" in res.reason

    # Chỉ số không bị sửa trong nhật ký thay đổi vẫn là ket-qua
    clean = verify(protocol, mode="ket-qua", frozen_path=ledger, root=tmp_path, metric="p1_recall")
    assert clean.effective_mode == "ket-qua"


def test_freezing_on_windows_still_matches_on_linux(tmp_path):
    """Git đổi xuống dòng theo máy: băm ghi trên bản CRLF phải khớp bản LF của cùng tệp, và ngược lại."""
    case_file = tmp_path / "giu-rieng-01.yaml"
    ledger = tmp_path / "FROZEN.md"
    for written, read in ((b"a: 1\r\nb: 2\r\n", b"a: 1\nb: 2\n"), (b"a: 1\nb: 2\n", b"a: 1\r\nb: 2\r\n")):
        case_file.write_bytes(written)
        record_freeze([case_file], ledger, approvers="Vai A", note="", root=tmp_path)
        case_file.write_bytes(read)
        assert verify(case_file, mode="ket-qua", frozen_path=ledger, root=tmp_path).matched


def test_register_matches_the_repo_and_covers_held_out_scenarios():
    """Sửa một tệp giữ riêng hay giao thức mà không ghi lại sổ thì CI đỏ, không đợi tới ngày đo mới biết."""
    frozen = load_frozen()
    stale = [rel for rel, digest in frozen.items() if sha256_lf(ROOT / rel) != digest]
    assert stale == []
    scenarios = ROOT / "data" / "scenarios"
    held_out = [d for d in scenarios.iterdir() if '"giu_rieng"' in (d / "scenario.json").read_text("utf-8")]
    assert len(held_out) == 2
    needed = {"eval/PROTOCOL.md"} | {
        f.relative_to(ROOT).as_posix()
        for d in held_out
        for f in d.rglob("*")
        if f.is_file() and f.suffix != ".md"
    }
    assert needed - set(frozen) == set()


def test_held_out_case_files_match_the_ledger():
    """Tập giữ riêng của F24 (T017, T018) đã đóng băng: sửa một ký tự là hỏng. Băm ghi theo nội dung xuống dòng LF."""
    for name in ("giu-rieng-01.yaml", "giu-rieng-02.yaml"):
        path = ROOT / "eval" / "cases" / name
        assert verify(path, mode="ket-qua").matched, name
        lf = hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()
        assert load_frozen()[f"eval/cases/{name}"] == lf, name
