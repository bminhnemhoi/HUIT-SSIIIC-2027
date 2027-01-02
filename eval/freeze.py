"""Sổ đóng băng bộ ca và giao thức đánh giá (F24 T021, AC-F24-12, AC-F24-14).

Tính SHA-256 của tệp ca giữ riêng, tệp nhãn và ``eval/PROTOCOL.md``, ghi vào ``eval/FROZEN.md`` và kiểm
trước mọi lần chạy ở chế độ ``ket-qua``. Đọc thêm sổ đóng băng kịch bản ``data/scenarios/frozen.json`` của F04 nếu có.

Cách dùng (từ gốc repo):
  python eval/freeze.py --add eval/PROTOCOL.md --approvers "Vai A" --note "giao thức GĐ1"
  python eval/freeze.py --check
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from dataclasses import dataclass
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_FROZEN_MD = ROOT / "eval" / "FROZEN.md"
DEFAULT_SCENARIO_FROZEN = ROOT / "data" / "scenarios" / "frozen.json"

_TABLE_ROW = re.compile(
    r"^\|\s*([^|]+?)\s*\|\s*([0-9a-fA-F]{64})\s*\|\s*([^|]*?)\s*\|\s*([^|]*?)\s*\|\s*([^|]*?)\s*\|$"
)
_CHANGELOG_ROW = re.compile(r"^\|\s*([^|]+?)\s*\|\s*([^|]+?)\s*\|\s*([^|]+?)\s*\|\s*([^|]+?)\s*\|$")


class FreezeError(ValueError):
    """Băm không khớp hoặc tệp chưa đóng băng khi yêu cầu chế độ ``ket-qua``."""


@dataclass(frozen=True)
class FreezeCheckResult:
    path: str
    requested_mode: str
    effective_mode: str
    allowed: bool
    matched: bool
    actual_sha256: str
    expected_sha256: str | None
    reason: str


def sha256_file(path: Path) -> str:
    """Tính SHA-256 trên byte của tệp (F24 research R8)."""
    return hashlib.sha256(path.read_bytes()).hexdigest()


def sha256_lf(path: Path) -> str:
    """SHA-256 sau khi đổi CRLF thành LF: cùng một tệp cho cùng một băm trên Windows và Linux."""
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def _rel_key(path: Path, root: Path) -> str:
    try:
        return path.resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        return path.name


def load_frozen(
    frozen_path: Path = DEFAULT_FROZEN_MD,
    *,
    scenario_frozen: Path | None = DEFAULT_SCENARIO_FROZEN,
) -> dict[str, str]:
    """Đọc bảng ánh xạ ``đường_dẫn_tương_đối -> sha256`` từ ``eval/FROZEN.md`` và sổ F04 nếu tồn tại."""
    entries: dict[str, str] = {}
    if frozen_path.exists():
        for line in frozen_path.read_text(encoding="utf-8").splitlines():
            m = _TABLE_ROW.match(line.strip())
            if m:
                entries[m.group(1).strip()] = m.group(2).lower()
    if scenario_frozen is not None and scenario_frozen.exists():
        try:
            data = json.loads(scenario_frozen.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            data = None
        if isinstance(data, dict):
            files = data.get("files", data)
            if isinstance(files, dict):
                for rel, digest in files.items():
                    if isinstance(digest, str) and re.fullmatch(r"[0-9a-fA-F]{64}", digest):
                        entries.setdefault(str(rel), digest.lower())
    return entries


def protocol_exploratory_metrics(protocol_path: Path) -> set[str]:
    """Đọc mục 'Nhật ký thay đổi' trong ``eval/PROTOCOL.md``: mọi chỉ số sửa sau lần chạy đầu → ``kham-pha``."""
    if not protocol_path.exists():
        return set()
    lines = protocol_path.read_text(encoding="utf-8").splitlines()
    in_log = False
    marked: set[str] = set()
    for line in lines:
        stripped = line.strip()
        if stripped.startswith("##"):
            in_log = "nhật ký thay đổi" in stripped.lower()
            continue
        if not in_log or not stripped.startswith("|") or stripped.startswith("|---"):
            continue
        m = _CHANGELOG_ROW.match(stripped)
        if not m:
            continue
        col_date, col_metric, _, col_after = (g.strip() for g in m.groups())
        if col_date.lower() == "ngày":
            continue
        if col_after.lower() in {"có", "co", "yes", "true"}:
            for item in re.split(r"[,;]+", col_metric):
                name = item.strip().strip("`")
                if name and name != "—":
                    marked.add(name)
    return marked


def record_freeze(
    paths: list[Path],
    frozen_path: Path = DEFAULT_FROZEN_MD,
    *,
    approvers: str = "chờ Vai A duyệt",
    note: str = "",
    root: Path = ROOT,
) -> dict[str, str]:
    """Tính SHA-256 cho danh sách tệp và ghi/cập nhật bảng trong ``eval/FROZEN.md``."""
    existing_rows: dict[str, tuple[str, str, str, str]] = {}
    if frozen_path.exists():
        for line in frozen_path.read_text(encoding="utf-8").splitlines():
            m = _TABLE_ROW.match(line.strip())
            if m:
                existing_rows[m.group(1).strip()] = (
                    m.group(2).lower(),
                    m.group(3).strip(),
                    m.group(4).strip(),
                    m.group(5).strip(),
                )
    today = date.today().strftime("%d/%m/%Y")
    updated: dict[str, str] = {}
    for p in paths:
        key = _rel_key(p, root)
        digest = sha256_lf(p)
        existing_rows[key] = (digest, today, approvers, note)
        updated[key] = digest

    header = [
        "# Sổ đóng băng đánh giá (F24)",
        "",
        "Mọi tập giữ riêng, tệp nhãn và giao thức phải nằm trong bảng này trước lần chạy chế độ `ket-qua`.",
        "",
        "| Tệp | sha256 | Ngày | Vai duyệt | Ghi chú |",
        "|---|---|---|---|---|",
    ]
    body = [
        f"| {k} | {digest} | {d} | {appr} | {nt} |"
        for k, (digest, d, appr, nt) in sorted(existing_rows.items())
    ]
    frozen_path.parent.mkdir(parents=True, exist_ok=True)
    frozen_path.write_text("\n".join(header + body) + "\n", encoding="utf-8", newline="\n")
    return updated


def verify(
    path: Path,
    mode: str = "ket-qua",
    *,
    frozen_path: Path = DEFAULT_FROZEN_MD,
    root: Path = ROOT,
    metric: str | None = None,
    protocol_path: Path | None = None,
) -> FreezeCheckResult:
    """Kiểm tra băm SHA-256 của ``path`` theo sổ đóng băng và trạng thái giao thức.

    - ``mode == "ket-qua"``: ném ``FreezeError`` nếu tệp chưa có trong sổ hoặc băm lệch.
    - ``mode == "kham-pha"``: luôn cho phép nhưng trả ``matched=False`` kèm lý do rõ ràng.
    - Nếu ``metric`` nằm trong mục Nhật ký thay đổi sau lần chạy đầu của giao thức → chuyển về ``kham-pha``.
    """
    if mode not in {"ket-qua", "kham-pha"}:
        raise ValueError(f"mode không hợp lệ: {mode}")
    key = _rel_key(path, root)
    actual = sha256_file(path)
    lf_actual = sha256_lf(path)
    entries = load_frozen(frozen_path, scenario_frozen=DEFAULT_SCENARIO_FROZEN if root == ROOT else None)
    expected = entries.get(key)

    if expected is None:
        reason = f"tệp '{key}' chưa đăng ký trong sổ đóng băng"
        if mode == "ket-qua":
            raise FreezeError(reason)
        return FreezeCheckResult(key, mode, "kham-pha", True, False, actual, None, reason)

    matched = actual == expected or lf_actual == expected
    if not matched:
        reason = f"lệch băm SHA-256 của '{key}' (sổ={expected[:12]}, thực tế={actual[:12]})"
        if mode == "ket-qua":
            raise FreezeError(reason)
        return FreezeCheckResult(key, mode, "kham-pha", True, False, actual, expected, reason)

    proto = protocol_path if protocol_path is not None else (path if path.name == "PROTOCOL.md" else None)
    if metric and proto is not None:
        changed = protocol_exploratory_metrics(proto)
        if metric in changed:
            return FreezeCheckResult(
                key,
                mode,
                "kham-pha",
                True,
                True,
                actual,
                expected,
                f"chỉ số '{metric}' đã đổi trong nhật ký giao thức sau lần chạy đầu → kham-pha",
            )

    return FreezeCheckResult(key, mode, mode, True, True, actual, expected, "băm khớp sổ đóng băng")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Quản lý sổ đóng băng đánh giá eval/FROZEN.md (F24)")
    parser.add_argument("--frozen", type=Path, default=DEFAULT_FROZEN_MD, help="Đường dẫn sổ FROZEN.md")
    parser.add_argument("--add", type=Path, nargs="+", help="Tính SHA-256 và ghi tệp vào sổ đóng băng")
    parser.add_argument("--approvers", default="chờ Vai A duyệt", help="Vai duyệt ghi vào cột Vai duyệt")
    parser.add_argument("--note", default="", help="Ghi chú kèm dòng đóng băng")
    parser.add_argument("--check", action="store_true", help="Kiểm tra mọi tệp đã ghi trong sổ")
    args = parser.parse_args(argv)

    if args.add:
        added = record_freeze(args.add, args.frozen, approvers=args.approvers, note=args.note)
        for k, d in added.items():
            print(f"ĐÃ GHI: {k} ({d[:12]}…)")
        return 0

    if args.check:
        entries = load_frozen(args.frozen)
        if not entries:
            print("LỖI: sổ đóng băng trống", file=sys.stderr)
            return 2
        bad = 0
        for rel in sorted(entries):
            target = ROOT / rel
            if not target.exists():
                print(f"THIẾU TỆP: {rel}", file=sys.stderr)
                bad += 1
                continue
            try:
                verify(target, mode="ket-qua", frozen_path=args.frozen)
            except FreezeError as exc:
                print(f"LỖI: {exc}", file=sys.stderr)
                bad += 1
        if bad:
            return 2
        print(f"ĐẠT: {len(entries)} tệp khớp sổ đóng băng.")
        return 0

    parser.print_help()
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
