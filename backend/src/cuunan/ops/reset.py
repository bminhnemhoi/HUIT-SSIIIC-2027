"""Đặt lại phiên demo (F27 T032, AC-F27-11): chuyển NGUYÊN VẸN mọi tệp phiên vào ``archive/<thời điểm>/``.

Hợp đồng: ``specs/027-deploy-ci/contracts/cli-offline-bundle.md``; bố cục kho lưu trữ: ``data-model.md`` mục 3.

- Giữ ``cache/`` (bộ đệm mô hình) và ``archive/`` (các lượt trước). Mọi thứ khác trong thư mục trạng thái là tệp phiên.
- Không xóa gì: nhật ký là bằng chứng, kể cả khi chuỗi băm đứt. Lượt sau mở nhật ký rỗng, ``verify()`` đúng.
- Ngoại lệ duy nhất là dữ liệu cá nhân: ``vault.sqlite`` (số điện thoại thật), ``audio/`` (tin thoại, nghe là nhận ra
  người) và ``asr_cache.json`` (lời người gọi chưa che số). Xóa hẳn, không đưa vào kho lưu trữ (bất biến 6; F03 data-model
  mục 3; F20). Kho sự vụ được cất chỉ còn khóa ``pii://…``.
- Không ``--yes`` thì chỉ in danh sách sẽ chuyển và thoát 2.

Chạy: ``python -m cuunan.ops.reset [--state-dir <dir>] [--yes]`` (trong vùng chứa api: ``infra/offline/reset.sh``).
"""

from __future__ import annotations

import argparse
import hashlib
import shutil
import sqlite3
import sys
import tempfile
from collections.abc import Sequence
from contextlib import closing
from datetime import datetime
from pathlib import Path

from pydantic import ValidationError

from cuunan.domain.models import DecisionLogEntry
from cuunan.ledger import DecisionLedger
from cuunan.ledger.ledger import LedgerIntegrityError
from cuunan.stdio import vietnamese_output
from cuunan.store import VAULT_FILE

KEEP = frozenset({"cache", "archive"})
LEDGER = "ledger.jsonl"  # nhật ký tệp của GĐ0 (và tệp cũ được nhập vào kho lúc khởi động, F02 D3)
# Xóa, không lưu trữ
PERSONAL = frozenset(
    {VAULT_FILE, f"{VAULT_FILE}-wal", f"{VAULT_FILE}-shm", "audio", "asr_cache.json", "asr_cache.part"}
)
SQLITE_LEDGER = "ledger.sqlite3"  # kho nhật ký hiện hành (F02 T043): kiểm trên bản sao, không mở tệp gốc


class ArchiveError(OSError):
    """Chuyển một tệp phiên thất bại. Những tệp đã chuyển vẫn nằm trong kho lưu trữ, kèm SHA256SUMS và LUU-TRU.txt."""

    def __init__(self, item: Path, archive: Path, cause: OSError) -> None:
        super().__init__(f"Không chuyển được {item}: {cause}")
        self.item, self.archive = item, archive


def session_items(state_dir: Path) -> list[Path]:
    """Tệp, thư mục phiên: mọi thứ ở cấp đầu của thư mục trạng thái trừ ``cache/`` và ``archive/``."""
    if not state_dir.is_dir():
        return []
    return sorted(p for p in state_dir.iterdir() if p.name not in KEEP and p.name not in PERSONAL)


def personal_items(state_dir: Path) -> list[Path]:
    """Tệp, thư mục dữ liệu cá nhân: bị xóa khi đặt lại."""
    return sorted(p for name in PERSONAL if (p := state_dir / name).exists())


def ledger_path(state_dir: Path) -> Path:
    """Nhật ký của phiên: kho SQLite nếu có, không thì tệp JSONL."""
    sqlite_path = state_dir / SQLITE_LEDGER
    return sqlite_path if sqlite_path.is_file() else state_dir / LEDGER


def ledger_check(path: Path) -> tuple[int, str]:
    """(số bản ghi, kết quả kiểm chuỗi): ``hop_le``, ``dut_tai_dong_<n>``, ``dong_hong_<n>`` hoặc ``khong_co``.

    ``n`` đếm từ 1 (dòng của tệp JSONL, bản ghi của kho SQLite). Không bao giờ ném lỗi và không sửa tệp: tệp hỏng vẫn
    được lưu trữ nguyên.
    """
    if not path.is_file():
        return 0, "khong_co"
    if path.suffix == ".sqlite3":
        return _sqlite_check(path)
    rows = [line for line in path.read_text(encoding="utf-8", errors="replace").splitlines() if line.strip()]
    for i, line in enumerate(rows, start=1):
        try:
            DecisionLogEntry.model_validate_json(line)
        except ValidationError:
            return len(rows), f"dong_hong_{i}"
    try:
        DecisionLedger(path)  # hàm khởi tạo tự gọi verify()
    except LedgerIntegrityError as exc:
        return len(rows), f"dut_tai_dong_{exc.seq + 1}"
    return len(rows), "hop_le"


def _sqlite_check(path: Path) -> tuple[int, str]:
    """Kiểm kho SQLite trên một bản sao tạm (kèm -wal nếu có), để kho gốc giữ nguyên từng byte khi chuyển."""
    with tempfile.TemporaryDirectory() as tmp:
        copy = Path(tmp) / path.name
        for suffix in ("", "-wal"):
            src = path.with_name(path.name + suffix)
            if src.is_file():
                shutil.copy2(src, copy.with_name(copy.name + suffix))
        try:
            with closing(sqlite3.connect(copy)) as db:  # "with" của sqlite3 chỉ commit, không đóng tệp
                rows = int(db.execute("SELECT count(*) FROM decision_log").fetchone()[0])
        except sqlite3.Error:
            return 0, "dong_hong_1"
        ledger: DecisionLedger | None = None
        try:
            ledger = DecisionLedger(copy)  # hàm khởi tạo tự gọi verify()
        except LedgerIntegrityError as exc:
            kind = "dong_hong" if exc.reason == "parse_error" else "dut_tai_dong"
            return rows, f"{kind}_{exc.seq + 1}"
        except (ValidationError, ValueError, sqlite3.Error):
            return rows, "dong_hong"
        finally:
            if ledger is not None:
                ledger.close()
        return rows, "hop_le"


def _new_archive(state_dir: Path, now: datetime) -> Path:
    base = state_dir / "archive" / now.strftime("%Y%m%dT%H%M%S")
    dest, n = base, 1
    while dest.exists():  # hai lần đặt lại trong cùng một giây
        dest, n = base.with_name(f"{base.name}-{n}"), n + 1
    dest.mkdir(parents=True)
    return dest


def _write_manifests(dest: Path, now: datetime, entries: int, chain: str) -> None:
    files = sorted(p for p in dest.rglob("*") if p.is_file() and p.name not in {"SHA256SUMS", "LUU-TRU.txt"})
    rel = [p.relative_to(dest).as_posix() for p in files]
    sums = [f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {r}" for p, r in zip(files, rel, strict=True)]
    (dest / "SHA256SUMS").write_text("".join(f"{line}\n" for line in sums), encoding="utf-8", newline="\n")
    info = [
        "# Lưu trữ phiên demo (F27). Kiểm lại: sha256sum -c SHA256SUMS",
        f"thoi_diem={now.isoformat()}",
        f"so_ban_ghi_nhat_ky={entries}",
        f"kiem_chuoi={chain}",
        *(f"tep={r}" for r in rel),
    ]
    (dest / "LUU-TRU.txt").write_text("\n".join(info) + "\n", encoding="utf-8", newline="\n")


def archive_session(state_dir: Path, *, now: datetime) -> Path:
    """Chuyển mọi tệp phiên vào ``archive/<YYYYMMDDTHHMMSS>/`` và trả đường dẫn đó.

    Kiểm chuỗi trước khi chuyển (đọc, không sửa). Lỗi giữa chừng → ``ArchiveError``; kho lưu trữ vẫn có bảng băm của
    những tệp đã chuyển.
    """
    items = session_items(state_dir)
    entries, chain = ledger_check(ledger_path(state_dir))
    dest = _new_archive(state_dir, now)
    try:
        for item in items:
            try:
                shutil.move(str(item), str(dest / item.name))
            except OSError as exc:
                raise ArchiveError(item, dest, exc) from exc
        for item in personal_items(state_dir):
            try:
                shutil.rmtree(item) if item.is_dir() else item.unlink()
            except OSError as exc:
                raise ArchiveError(item, dest, exc) from exc
    finally:
        _write_manifests(dest, now, entries, chain)
    return dest


def main(argv: Sequence[str] | None = None) -> int:
    vietnamese_output()
    parser = argparse.ArgumentParser(
        prog="python -m cuunan.ops.reset", description="Đặt lại phiên demo (F27)."
    )
    parser.add_argument("--state-dir", type=Path, default=None, help="mặc định: CUUNAN_STATE_DIR")
    parser.add_argument("--yes", action="store_true", help="xác nhận chuyển tệp phiên vào kho lưu trữ")
    args = parser.parse_args(argv)
    if args.state_dir is None:
        from cuunan.config import get_settings

        args.state_dir = get_settings().state_dir
    state_dir: Path = args.state_dir
    items = session_items(state_dir)
    personal = personal_items(state_dir)
    if not args.yes:
        listed = ", ".join(p.name for p in items) or "(không có tệp phiên)"
        print(f"Sẽ lưu trữ: {listed}")
        if personal:
            print(f"Sẽ xóa hẳn, không lưu trữ (dữ liệu cá nhân): {', '.join(p.name for p in personal)}")
        print("Chưa đổi gì. Chạy lại với --yes để xác nhận.")
        return 2
    if not items and not personal:
        print("Không có gì để lưu trữ")
        return 0
    try:
        dest = archive_session(state_dir, now=datetime.now().astimezone())
    except ArchiveError as exc:
        print(f"{exc}. Những tệp đã chuyển nằm ở {exc.archive}", file=sys.stderr)
        return 1
    entries, chain = ledger_check(ledger_path(dest))
    print(f"Đã lưu trữ phiên vào {dest} ({entries} bản ghi nhật ký, kiểm chuỗi: {chain})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
