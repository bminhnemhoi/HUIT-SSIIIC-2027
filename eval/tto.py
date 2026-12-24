"""Tính thời gian đến người chịu trách nhiệm (TTO) từ nhật ký quyết định (F24 T035, AC-F24-20).

Định nghĩa "nhận trách nhiệm", mốc bắt đầu và lúc nào thì không tính được nằm ở ``cuunan.drills.ownership``, dùng chung
với báo cáo sau diễn tập (F35). Tệp này chỉ đọc tệp và in kết quả.

Đầu vào là tệp tải từ ``GET /api/ledger/export`` (dòng đầu là tóm tắt, không phải bản ghi) hoặc tệp nhật ký JSONL. Giây là
giây theo đồng hồ của nhật ký: với nhật ký một buổi phát lại, đó là giờ kịch bản, nhanh hơn giờ thật ``playback_speed`` lần.
Số của một buổi diễn tập không phải hiệu quả ứng cứu thật.

Cách dùng (từ backend/):
  uv run python ../eval/tto.py --ledger <tệp_nhật_ký.jsonl> [--out <tệp.json>]
"""

from __future__ import annotations

import argparse
import io
import json
import sys
from collections.abc import Iterable, Sequence
from pathlib import Path
from typing import Any

from cuunan.drills.ownership import read_cases, read_rows, time_to_ownership


def load_ledger_jsonl(path: Path) -> list[dict[str, Any]]:
    """Đọc tệp nhật ký JSONL (không cần khởi tạo CommandCenter)."""
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def compute_tto(entries: Iterable[Any]) -> dict[str, Any]:
    """TTO chung và theo mức ``P1``, ``P2``, ``P3`` ở cuối nhật ký; sự vụ chưa có người nhận đếm riêng."""
    rows = read_rows(entries)
    ledger = read_cases(rows)
    report = time_to_ownership(ledger.cases.values())
    speeds = [r.payload.get("speed") for r in rows if r.action == "REPLAY:BAT_DAU"]
    return {
        "owned_count": sum(1 for c in ledger.cases.values() if c.owner is not None),
        "unowned_count": report["unowned"],
        **report,
        "unit": "giây theo đồng hồ của nhật ký",
        "playback_speed": speeds[-1] if speeds else None,
        "messages_without_incident": len(ledger.unlinked),
    }


def main(argv: Sequence[str] | None = None) -> int:
    if isinstance(sys.stdout, io.TextIOWrapper):  # Windows: bảng mã mặc định không in được tiếng Việt
        sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="Tính TTO từ nhật ký quyết định (F24 T035)")
    parser.add_argument("--ledger", type=Path, required=True, help="Đường dẫn tệp nhật ký JSONL")
    parser.add_argument("--out", type=Path, default=None, help="Đường dẫn tệp JSON đầu ra (tùy chọn)")
    args = parser.parse_args(argv)
    report = compute_tto(load_ledger_jsonl(args.ledger))
    rendered = json.dumps(report, ensure_ascii=False, indent=2)
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(rendered + "\n", encoding="utf-8")
    else:
        print(rendered)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
