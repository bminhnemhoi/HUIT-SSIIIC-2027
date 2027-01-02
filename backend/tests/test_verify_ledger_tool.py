"""F02 T031: công cụ kiểm chứng độc lập ``tools/verify_ledger.py`` (AC-F02-13, contracts/ledger-canonical-form.md).

Công cụ chạy bằng ``python -I -S``: không đọc biến môi trường Python, không có site-packages, nên không thể import
``cuunan`` hay bất kỳ gói nào của ``backend/.venv``. Đúng như giám khảo chạy trên máy không cài mã của sản phẩm.
"""

import json
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path

import pytest

from cuunan.domain.enums import ActorKind
from cuunan.ledger import DecisionLedger
from tests.test_ledger import GOLDEN_HASH

TOOL = Path(__file__).resolve().parents[2] / "tools" / "verify_ledger.py"


def _run(*args: str | Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-I", "-S", str(TOOL), *map(str, args)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=60,
        check=False,
    )


def _chain(path: Path, n: int = 200) -> DecisionLedger:
    """Chuỗi mẫu có số thực nhỏ (1e-05) và chữ có dấu: hai chỗ dễ lệch giữa hai cách tính dạng chuẩn hóa."""
    ledger = DecisionLedger(path)
    for k in range(n):
        ledger.append(
            actor_kind=ActorKind.SYSTEM,
            actor_id="kiem-thu",
            action=f"TEST:{k}",
            payload={"k": k, "vi": "Hòa Thịnh", "nho": 1e-05, "lon": 1e16, "ti_le": 0.95, "rong": None},
        )
    return ledger


def _export(ledger: DecisionLedger, path: Path) -> None:
    """Dạng tệp xuất (contracts/ledger-api.md mục 3): dòng tóm tắt rồi các bản ghi."""
    entries = list(ledger)
    summary = {
        "kind": "summary",
        "entries": len(entries),
        "head": ledger.head,
        "to_seq": entries[-1].seq,
        "exported_at": "2026-12-20T09:00:00Z",
        "canonical_version": "1",
        "audience": "noi_bo",
        "approver_id": "chi-huy-a",
    }
    lines = [json.dumps(summary, ensure_ascii=False)] + [e.model_dump_json() for e in entries]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def test_tool_matches_ledger_verify(tmp_path):
    stored = tmp_path / "ledger.jsonl"
    ledger = _chain(stored)
    assert '"nho":0.00001' in stored.read_text(
        encoding="utf-8"
    )  # tệp lưu in số khác json.dumps (mục 2 bước 4)
    exported = tmp_path / "nhat-ky.jsonl"
    _export(ledger, exported)
    for path in (stored, exported):  # chấp nhận cả tệp lưu nội bộ (không tóm tắt) lẫn tệp xuất
        result = _run(path)
        assert result.returncode == 0, result.stdout + result.stderr
        assert result.stdout.strip() == f"hợp lệ · 200 bản ghi · đầu chuỗi {ledger.head}"


def test_tool_pinpoints_seq_120(tmp_path):
    ledger = _chain(tmp_path / "ledger.jsonl")
    exported = tmp_path / "nhat-ky.jsonl"
    _export(ledger, exported)
    lines = exported.read_text(encoding="utf-8").splitlines(keepends=True)
    lines[121] = lines[121].replace("Hòa Thịnh", "Hòa Thinh", 1)  # dòng 0 là tóm tắt: bản ghi 120 ở dòng 121
    exported.write_text("".join(lines), encoding="utf-8")
    result = _run(exported)
    assert result.returncode == 1
    assert result.stdout.strip() == "chuỗi đứt tại seq 120 (hash_mismatch)"


@pytest.mark.parametrize(
    ("edit", "reason"),
    [
        (lambda ls: ls[:51] + ls[52:], "seq_gap"),  # xóa bản ghi 50
        (lambda ls: [*ls[:51], "{không phải json\n", *ls[52:]], "parse_error"),
    ],
)
def test_tool_reports_each_break_reason(tmp_path, edit, reason):
    ledger = _chain(tmp_path / "ledger.jsonl", 100)
    exported = tmp_path / "nhat-ky.jsonl"
    _export(ledger, exported)
    lines = exported.read_text(encoding="utf-8").splitlines(keepends=True)
    exported.write_text("".join(edit(lines)), encoding="utf-8")
    result = _run(exported)
    assert (result.returncode, result.stdout.strip()) == (1, f"chuỗi đứt tại seq 50 ({reason})")


def test_tool_checks_the_summary_against_the_chain(tmp_path):
    """Mục 3 của hợp đồng: cắt đuôi tệp xuất mà giữ tóm tắt cũ thì bị phát hiện."""
    ledger = _chain(tmp_path / "ledger.jsonl", 30)
    exported = tmp_path / "nhat-ky.jsonl"
    _export(ledger, exported)
    lines = exported.read_text(encoding="utf-8").splitlines(keepends=True)
    exported.write_text("".join(lines[:-3]), encoding="utf-8")
    result = _run(exported)
    assert result.returncode == 1
    assert "tóm tắt" in result.stdout


def test_tool_checks_an_anchor(tmp_path):
    ledger = _chain(tmp_path / "ledger.jsonl", 60)
    exported = tmp_path / "nhat-ky.jsonl"
    _export(ledger, exported)
    at_50 = list(ledger)[50].hash
    assert _run(exported, "--anchor", f"50:{at_50}").returncode == 0
    wrong = _run(exported, "--anchor", f"50:{'0' * 64}")
    assert (wrong.returncode, wrong.stdout.strip()) == (1, "nhật ký không khớp neo #50 (mismatch)")
    beyond = _run(exported, "--anchor", f"75:{at_50}")
    assert (beyond.returncode, beyond.stdout.strip()) == (1, "nhật ký không khớp neo #75 (missing)")


def test_tool_reproduces_the_golden_hash(tmp_path):
    """Hai cách tính không thể lệch: công cụ cho đúng băm cố định của T003 (mục 5 của hợp đồng)."""
    sample = {
        "seq": 0,
        "at": datetime(2025, 11, 19, 1, 0, tzinfo=UTC).isoformat().replace("+00:00", "Z"),
        "actor_kind": "system",
        "actor_id": "cong-tiep-nhan",
        "action": "MSG:RECEIVED",
        "incident_id": None,
        "payload": {"msg_id": "msg_demo_0001", "channel": "zalo", "source_ref": "S1#1", "pii_masked": 1},
        "ruleset_version": "demo",
        "model_version": None,
        "approver_id": None,
        "inputs_hash": None,
        "prev_hash": "0" * 64,
        "hash": GOLDEN_HASH,
    }
    path = tmp_path / "mau.jsonl"
    path.write_text(json.dumps(sample, ensure_ascii=False) + "\n", encoding="utf-8")
    result = _run(path)
    assert result.returncode == 0, result.stdout + result.stderr
    assert result.stdout.strip() == f"hợp lệ · 1 bản ghi · đầu chuỗi {GOLDEN_HASH}"


def test_tool_uses_only_the_standard_library():
    source = TOOL.read_text(encoding="utf-8")
    imported = {
        line.split()[1].split(".")[0]
        for line in source.splitlines()
        if line.startswith(("import ", "from ")) and not line.startswith("from __future__")
    }
    assert imported <= set(sys.stdlib_module_names), imported - set(sys.stdlib_module_names)


def test_tool_reports_a_missing_file(tmp_path):
    result = _run(tmp_path / "khong-co.jsonl")
    assert result.returncode == 2
    assert "không đọc được tệp" in result.stderr
