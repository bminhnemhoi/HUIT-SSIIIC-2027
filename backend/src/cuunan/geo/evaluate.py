"""Đo bước định vị trên danh sách địa chỉ tên cũ giữ riêng (F08 T023, AC-F08-02, AC-F08-21).

Mỗi dòng của ``eval/geo/old_admin_names.csv`` là một câu có tên đơn vị cũ, kèm mã xã mới đúng theo Điều 1 Nghị quyết
1660/NQ-UBTVQH15 (cột ``source_note`` ghi số khoản). Xã cũ bị chia thì cột mã ghi mọi xã đã nhận ("22303|22015"): chỉ tính
là đúng khi câu báo người trực nêu đủ các xã đó.

    cd backend && uv run python -m cuunan.geo.evaluate [--json]

Không gọi mạng. Con số luôn đi kèm cỡ danh sách, mã băm, phiên bản thư viện địa chỉ, commit và ngày đo.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import sys
from collections import Counter
from datetime import date
from importlib.metadata import version
from pathlib import Path
from typing import Any

from cuunan.config import REPO_ROOT, get_settings
from cuunan.domain.models import Location
from cuunan.geo.admin import AdminResolver
from cuunan.geo.locate import locate
from cuunan.replay.cli import _commit

OLD_NAMES = REPO_ROOT / "eval" / "geo" / "old_admin_names.csv"
FORMS = ("co_dau", "khong_dau", "viet_tat", "ten_tron")


def read_names(path: Path = OLD_NAMES) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


def judge(loc: Location, codes: list[str], names: list[str]) -> str:
    """``dung``; ``sai``: gắn xã khác, hay chọn một phần của xã bị chia mà không báo; ``hoi_lai``: chưa gắn xã."""
    if loc.commune_code is None:
        return "hoi_lai"
    told = len(names) == 1 or all(name in (loc.doubt_vi or "") for name in names)
    return "dung" if loc.commune_code in codes and told else "sai"


def evaluate(path: Path, resolver: AdminResolver) -> dict[str, Any]:
    rows = read_names(path)
    by_form: dict[str, Counter[str]] = {form: Counter() for form in FORMS}
    failures = []
    for row in rows:
        loc = locate(row["text"], resolver)
        result = judge(loc, row["expected_commune_code"].split("|"), row["expected_commune_name"].split("|"))
        by_form[row["form"]][result] += 1
        if result != "dung":
            failures.append(
                {
                    "id": row["id"],
                    "text": row["text"],
                    "result": result,
                    "got": loc.commune_name,
                    "expected": row["expected_commune_name"],
                }
            )
    total = sum(by_form.values(), Counter())
    return {
        "accuracy": round(total["dung"] / len(rows), 4),
        "outcomes": dict(total),
        "by_form": {form: dict(c) for form, c in by_form.items()},
        "failures": failures,
        "rows": len(rows),
        "list_sha256": hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest(),
        "library": f"vietnamadminunits {version('vietnamadminunits')}",
        "git_commit": _commit(REPO_ROOT),
        "measured_at": date.today().isoformat(),
        "label": "đã đo",
        "second_reviewer": all(row["reviewer_2"] for row in rows),
    }


def main(argv: list[str] | None = None) -> int:
    if isinstance(sys.stdout, io.TextIOWrapper):  # Windows: bảng mã mặc định không in được tiếng Việt
        sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="Đo ánh xạ tên đơn vị cũ sang xã mới (F08)")
    parser.add_argument(
        "--list", type=Path, default=OLD_NAMES, help="tệp CSV theo data-model.md mục 7 của F08"
    )
    parser.add_argument("--json", action="store_true", dest="as_json", help="in báo cáo dạng JSON")
    args = parser.parse_args(argv)
    report = evaluate(args.list, AdminResolver.for_area(get_settings()))
    if args.as_json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return 0
    print(f"đúng xã: {report['accuracy']:.1%} trên {report['rows']} câu ({report['outcomes']})")
    for form, counts in report["by_form"].items():
        print(f"  {form}: {counts}")
    for f in report["failures"]:
        print(f"  {f['id']} {f['result']}: {f['text']!r} ra {f['got']}, đúng là {f['expected']}")
    review = (
        "đã có người thứ hai rà mã đúng" if report["second_reviewer"] else "chưa có người thứ hai rà mã đúng"
    )
    print(
        f"{report['label']} {report['measured_at']}, mã {report['git_commit']}, {report['library']}; {review}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
