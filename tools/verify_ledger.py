#!/usr/bin/env python3
"""Kiểm chứng độc lập một tệp nhật ký quyết định của [Tên dự án] (F02 T036, AC-F02-13).

Viết lại chỉ từ đặc tả công khai ``specs/002-decision-ledger/contracts/ledger-canonical-form.md`` (phiên bản 1). Chỉ
dùng thư viện chuẩn của Python 3.10 trở lên: không import mã của sản phẩm, không cần mạng, không cần ``backend/.venv``.

Cách dùng::

    python tools/verify_ledger.py nhat-ky.jsonl [--anchor SEQ:HASH]

Mã thoát: 0 khi hợp lệ (và khớp neo nếu có), 1 khi chuỗi đứt hoặc không khớp neo, 2 khi không đọc được tệp.
"""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import sys
from pathlib import Path

GENESIS = "0" * 64
# Mục 2 bước 3: các khóa tùy chọn bị bỏ khỏi dạng chuẩn hóa khi giá trị là null. Không bỏ khóa nào khác.
OPTIONAL_KEYS = ("approver_id", "inputs_hash", "idempotency_key", "release_id", "locale_pack")
SUPPORTED_VERSIONS = {"1"}


class ChainBroken(Exception):
    def __init__(self, seq: int, reason: str) -> None:
        super().__init__(f"chuỗi đứt tại seq {seq} ({reason})")
        self.seq = seq
        self.reason = reason


def canonical_hash(entry: dict) -> str:
    """Mục 2: bỏ ``hash`` và các khóa tùy chọn null, tuần tự hóa với khóa đã sắp, không khoảng trắng, UTF-8."""
    body = {k: v for k, v in entry.items() if k != "hash" and not (k in OPTIONAL_KEYS and v is None)}
    text = json.dumps(body, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def split_summary(lines: list[str]) -> tuple[dict | None, list[str]]:
    """Mục 1: dòng đầu có khóa ``kind`` là tóm tắt (tệp xuất); không có thì là bản ghi (tệp lưu nội bộ)."""
    if lines:
        try:
            first = json.loads(lines[0])
        except json.JSONDecodeError:
            return None, lines
        if isinstance(first, dict) and "kind" in first:
            return first, lines[1:]
    return None, lines


def verify_chain(lines: list[str]) -> list[str]:
    """Mục 3: kiểm theo vị trí tăng dần, báo lỗi đầu tiên. Trả danh sách băm của các bản ghi."""
    hashes: list[str] = []
    prev = GENESIS
    for i, line in enumerate(lines):
        try:
            entry = json.loads(line)
        except json.JSONDecodeError:
            raise ChainBroken(i, "parse_error") from None
        if not isinstance(entry, dict) or not all(k in entry for k in ("seq", "prev_hash", "hash")):
            raise ChainBroken(i, "parse_error")
        if entry["seq"] != i:
            raise ChainBroken(i, "seq_gap")
        if entry["prev_hash"] != prev:
            raise ChainBroken(i, "prev_mismatch")
        if canonical_hash(entry) != entry["hash"]:
            raise ChainBroken(i, "hash_mismatch")
        prev = entry["hash"]
        hashes.append(prev)
    return hashes


def summary_problem(summary: dict, hashes: list[str]) -> str | None:
    """Mục 3, đoạn cuối: tóm tắt phải khớp chuỗi đã đọc."""
    version = str(summary.get("canonical_version", "1"))
    if version not in SUPPORTED_VERSIONS:
        return f"tóm tắt dùng dạng chuẩn hóa phiên bản {version}, công cụ này đọc phiên bản 1"
    expected = {
        "entries": len(hashes),
        "head": hashes[-1] if hashes else GENESIS,
        "to_seq": len(hashes) - 1 if hashes else None,
    }
    for key, value in expected.items():
        if key in summary and summary[key] != value:
            return f"tóm tắt không khớp chuỗi: {key} ghi {summary[key]!r}, chuỗi có {value!r}"
    return None


def check_anchor(hashes: list[str], seq: int, digest: str) -> str:
    """Mục 4: ``ok``, ``missing`` (chuỗi ngắn hơn seq + 1) hoặc ``mismatch``."""
    if seq >= len(hashes):
        return "missing"
    return "ok" if hashes[seq] == digest.lower() else "mismatch"


def _anchor(value: str) -> tuple[int, str]:
    seq, sep, digest = value.partition(":")
    if not sep or not seq.isdigit() or len(digest) != 64:
        raise argparse.ArgumentTypeError("neo có dạng SEQ:HASH, ví dụ 120:<64 ký tự hex>")
    return int(seq), digest


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Kiểm chứng độc lập tệp nhật ký quyết định (dạng chuẩn hóa v1)."
    )
    parser.add_argument("file", type=Path, help="tệp xuất (.jsonl, có dòng tóm tắt) hoặc tệp lưu nội bộ")
    parser.add_argument("--anchor", type=_anchor, help="neo đã công bố, dạng SEQ:HASH")
    args = parser.parse_args(argv)
    for stream in (sys.stdout, sys.stderr):  # Windows: in chữ có dấu dù bảng mã của cửa sổ lệnh là gì
        if isinstance(stream, io.TextIOWrapper):
            stream.reconfigure(encoding="utf-8")
    try:
        text = args.file.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        print(f"không đọc được tệp {args.file}: {exc}", file=sys.stderr)
        return 2
    summary, lines = split_summary([line for line in text.splitlines() if line.strip()])
    try:
        hashes = verify_chain(lines)
    except ChainBroken as exc:
        print(exc)
        return 1
    if summary is not None and (problem := summary_problem(summary, hashes)):
        print(problem)
        return 1
    if args.anchor is not None:
        seq, digest = args.anchor
        status = check_anchor(hashes, seq, digest)
        if status != "ok":
            print(f"nhật ký không khớp neo #{seq} ({status})")
            return 1
    head = hashes[-1] if hashes else GENESIS
    print(f"hợp lệ · {len(hashes)} bản ghi · đầu chuỗi {head}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
