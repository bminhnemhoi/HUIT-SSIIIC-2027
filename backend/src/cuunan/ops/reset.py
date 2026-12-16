"""Đặt lại phiên demo (F27 T032, AC-F27-11): chuyển NGUYÊN VẸN mọi tệp phiên vào ``archive/<thời điểm>/``.

Hợp đồng: ``specs/027-deploy-ci/contracts/cli-offline-bundle.md``; bố cục kho lưu trữ: ``data-model.md`` mục 3.

- Giữ ``cache/`` (bộ đệm mô hình) và ``archive/`` (các lượt trước). Mọi thứ khác trong thư mục trạng thái là tệp phiên.
- Không xóa gì: nhật ký là bằng chứng, kể cả khi chuỗi băm đứt. Lượt sau mở nhật ký rỗng, ``verify()`` đúng.
- Không ``--yes`` thì chỉ in danh sách sẽ chuyển và thoát 2.

Chạy: ``python -m cuunan.ops.reset [--state-dir <dir>] [--yes]`` (trong vùng chứa api: ``infra/offline/reset.sh``).
"""

from __future__ import annotations

import argparse
import hashlib
import re
import shutil
import sys
from collections.abc import Sequence
from datetime import datetime
from pathlib import Path

from pydantic import ValidationError

from cuunan.domain.models import DecisionLogEntry
from cuunan.ledger import DecisionLedger
from cuunan.ledger.ledger import LedgerIntegrityError

KEEP = frozenset({"cache", "archive"})
LEDGER = "ledger.jsonl"


class ArchiveError(OSError):
    """Chuyển một tệp phiên thất bại. Những tệp đã chuyển vẫn nằm trong kho lưu trữ, kèm SHA256SUMS và LUU-TRU.txt."""

    def __init__(self, item: Path, archive: Path, cause: OSError) -> None:
        super().__init__(f"Không chuyển được {item}: {cause}")
        self.item, self.archive = item, archive


def session_items(state_dir: Path) -> list[Path]:
    """Tệp, thư mục phiên: mọi thứ ở cấp đầu của thư mục trạng thái trừ ``cache/`` và ``archive/``."""
    if not state_dir.is_dir():
        return []
    return sorted(p for p in state_dir.iterdir() if p.name not in KEEP)


def ledger_check(path: Path) -> tuple[int, str]:
    """(số bản ghi, kết quả kiểm chuỗi): ``hop_le``, ``dut_tai_dong_<n>``, ``dong_hong_<n>`` hoặc ``khong_co``.

    ``n`` đếm dòng từ 1 trong tệp. Không bao giờ ném lỗi: tệp hỏng vẫn được lưu trữ nguyên.
    """
    if not path.is_file():
        return 0, "khong_co"
    rows = [line for line in path.read_text(encoding="utf-8", errors="replace").splitlines() if line.strip()]
    for i, line in enumerate(rows, start=1):
        try:
            DecisionLogEntry.model_validate_json(line)
        except ValidationError:
            return len(rows), f"dong_hong_{i}"
    try:
        DecisionLedger(path)  # hàm khởi tạo tự gọi verify()
    except LedgerIntegrityError as exc:
        m = re.search(r"dòng (\d+)", str(exc))
        return len(rows), f"dut_tai_dong_{int(m.group(1)) + 1}" if m else "dut"
    return len(rows), "hop_le"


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
    entries, chain = ledger_check(state_dir / LEDGER)
    dest = _new_archive(state_dir, now)
    try:
        for item in items:
            try:
                shutil.move(str(item), str(dest / item.name))
            except OSError as exc:
                raise ArchiveError(item, dest, exc) from exc
    finally:
        _write_manifests(dest, now, entries, chain)
    return dest


def main(argv: Sequence[str] | None = None) -> int:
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
    if not args.yes:
        listed = ", ".join(p.name for p in items) or "(không có tệp phiên)"
        print(f"Sẽ lưu trữ: {listed}")
        print("Chưa đổi gì. Chạy lại với --yes để xác nhận.")
        return 2
    if not items:
        print("Không có gì để lưu trữ")
        return 0
    try:
        dest = archive_session(state_dir, now=datetime.now().astimezone())
    except ArchiveError as exc:
        print(f"{exc}. Những tệp đã chuyển nằm ở {exc.archive}", file=sys.stderr)
        return 1
    entries, chain = ledger_check(dest / LEDGER)
    print(f"Đã lưu trữ phiên vào {dest} ({entries} bản ghi nhật ký, kiểm chuỗi: {chain})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
