"""Xuất độ chính xác nền cho bàn trực từ lần đo một lần trên tập giữ riêng (F13 T029, AC-F13-20).

Độ chính xác nền là phần mức hệ thống tự xếp trùng với nhãn, trên S2 và S4 gộp lại: 1 trừ ``accepted_error_rate``. Tin chuyển
cho người không tính, vì ở đó hệ thống không đề xuất mức nào. Lần đo có hai cấu hình nên tệp có hai dòng; bàn trực chọn dòng
trùng cấu hình đang chạy.

Lệnh chỉ đọc kết quả đã lưu (mã tin và mức), không chạy lại và không mở văn bản tin. Nó từ chối khi: thư mục là lượt chạy thử
trên tập phát triển, lần đo chưa xong, tệp đã bị sửa hay thêm bớt sau khi đo, có bước chạy bằng commit khác, có tin làm hệ thống
ném lỗi, hoặc lần đo gặp điều kiện dừng công bố.

Chạy ở gốc repo, bằng venv của backend, sau ``eval/measure_once.py``:

    python eval/base_accuracy.py eval/results/<ngày>-do-mot-lan

Mã thoát: 0 khi đã ghi, 2 khi từ chối.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Sequence
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
for _p in (str(ROOT), str(ROOT / "backend" / "src")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from cuunan.replay.frozen import HELD_OUT  # noqa: E402

from eval import measure_once as mo  # noqa: E402
from eval.metrics import LEVELS, Row  # noqa: E402

OUT = ROOT / "eval" / "results" / "base_accuracy.json"
VIETNAM = timezone(timedelta(hours=7))


def _agreement(rows: Sequence[dict[str, Any]]) -> tuple[int, int]:
    """(số tin đúng mức, số tin hệ thống tự xếp mức); cùng cách đếm với ``accepted_error_rate``."""
    own = [r for r in map(Row.read, rows) if r.level in LEVELS]
    return sum(r.level == r.gold for r in own), len(own)


def export(folder: Path) -> list[dict[str, Any]]:
    """Mỗi cấu hình đã đo một dòng, cấu hình Chung kết trước."""
    manifest = json.loads((folder / mo.MANIFEST).read_text(encoding="utf-8"))
    if manifest["rehearsal"]:
        raise mo.RefusedError("đây là lượt chạy thử trên tập phát triển, không phải số đo")
    if manifest["finished_at"] is None:
        raise mo.RefusedError("lần đo chưa chạy xong")
    if changed := mo.changed_files(folder, manifest):
        raise mo.RefusedError(f"tệp kết quả đã bị sửa sau khi đo: {', '.join(changed)}")
    if mo.unsafe(mo.OFFICIAL, folder):
        raise mo.RefusedError(
            "lần đo có vi phạm bất biến hoặc ca thật bị hạ mức: dừng công bố (PROTOCOL.md mục 6)"
        )
    return [_row(folder, manifest, setup) for setup in mo.SETUPS]


def _row(folder: Path, manifest: dict[str, Any], setup: mo.Setup) -> dict[str, Any]:
    runs, counts = [], {}
    for scenario in mo.OFFICIAL.scenarios:
        replay = json.loads((folder / setup.folder / scenario / "tung-tin.json").read_text(encoding="utf-8"))
        if replay["dataset_role"] != HELD_OUT:
            raise mo.RefusedError(f"{scenario} không phải tập giữ riêng")
        run = replay["run"]
        if run["second_reader"] is not setup.second_reader:
            raise mo.RefusedError(f"{scenario} không chạy đúng cấu hình {setup.label}")
        # None là git trả lời quá chậm ở bước đó; lệnh đo đã hỏi lại commit của bản chép trước khi ghi sổ
        if run["git_commit"] not in (None, manifest["git_commit"][:12]):
            raise mo.RefusedError(f"{scenario}, {setup.label}: đo bằng commit khác ({run['git_commit']})")
        if replay["replay_errors"]:
            raise mo.RefusedError(
                f"{scenario}, {setup.label}: {len(replay['replay_errors'])} tin làm hệ thống ném lỗi"
            )
        runs.append((run["ruleset_version"], run["requested_provider"]))
        counts[scenario] = _agreement(replay["rows"])
    if len(set(runs)) != 1:
        raise mo.RefusedError("các kịch bản không được đo bằng cùng một cấu hình")
    right, n = (sum(c[i] for c in counts.values()) for i in (0, 1))
    if n == 0:
        raise mo.RefusedError("hệ thống không tự xếp mức tin nào")
    ruleset, provider = runs[0]
    finished = datetime.fromisoformat(manifest["finished_at"]).astimezone(VIETNAM)
    return {
        "accuracy": round(right / n, 4),
        "n": n,
        "measured_on": finished.date().isoformat(),
        "role": HELD_OUT,
        "notice_vi": manifest["notice_vi"],
        "ruleset_version": ruleset,
        "provider": provider,
        "second_reader": setup.second_reader,
        "setup_vi": setup.label,
        "git_commit": manifest["git_commit"],
        "source": folder.name,
        "by_scenario": {s: {"right": r, "n": k} for s, (r, k) in counts.items()},
    }


def main(argv: Sequence[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[union-attr]
        sys.stderr.reconfigure(encoding="utf-8")  # type: ignore[union-attr]
    ap = argparse.ArgumentParser(description="Xuất độ chính xác nền từ lần đo trên tập giữ riêng (F13 T029)")
    ap.add_argument("folder", type=Path, help="thư mục kết quả của eval/measure_once.py")
    ap.add_argument("--out", type=Path, default=OUT)
    args = ap.parse_args(argv)
    try:
        body = export(args.folder)
    except (mo.RefusedError, FileNotFoundError) as exc:
        print(f"TỪ CHỐI: {exc}", file=sys.stderr)
        return 2
    mo._write(args.out, body)
    for row in body:
        share = f"{100 * row['accuracy']:.1f}%".replace(".", ",")
        print(f"{row['setup_vi']}: {share} (n = {row['n']}, đo ngày {row['measured_on']})")
    print(f"Đã ghi {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
