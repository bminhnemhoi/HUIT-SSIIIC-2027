"""Thống kê đánh giá bằng thư viện chuẩn: Cohen's kappa (F24 T019, AC-F24-13).

Không thêm phụ thuộc ngoài môi trường sản phẩm (research.md R9).

Cách dùng:
  python eval/stats.py --a nhan_nguoi_1.yaml --b nhan_nguoi_2.yaml --field priority
"""

from __future__ import annotations

import argparse
import csv
import json
from collections import Counter
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import yaml


def cohen_kappa(labels_a: Sequence[Any], labels_b: Sequence[Any]) -> float:
    """Tính Cohen's kappa cho hai chuỗi nhãn cùng độ dài.

    Trả về ``1.0`` khi hai người đồng thuận hoàn toàn kể cả trường hợp chỉ có một nhãn duy nhất (``pe == 1.0``).
    """
    if len(labels_a) != len(labels_b):
        raise ValueError(f"hai danh sách nhãn khác độ dài: {len(labels_a)} vs {len(labels_b)}")
    n = len(labels_a)
    if n == 0:
        raise ValueError("danh sách nhãn rỗng")

    po = sum(1 for a, b in zip(labels_a, labels_b, strict=True) if a == b) / n
    counts_a = Counter(labels_a)
    counts_b = Counter(labels_b)
    categories = set(counts_a) | set(counts_b)
    pe = sum((counts_a[c] / n) * (counts_b[c] / n) for c in categories)

    if pe == 1.0:
        return 1.0 if po == 1.0 else 0.0
    return (po - pe) / (1.0 - pe)


def _load_records(path: Path) -> dict[str, dict[str, Any]]:
    suffix = path.suffix.lower()
    if suffix == ".json":
        raw = json.loads(path.read_text(encoding="utf-8"))
    elif suffix in {".yaml", ".yml"}:
        raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    elif suffix == ".csv":
        with path.open(encoding="utf-8", newline="") as f:
            raw = list(csv.DictReader(f))
    else:
        raise ValueError(f"định dạng tệp nhãn không hỗ trợ: {path.suffix}")
    if not isinstance(raw, list):
        raise ValueError("tệp nhãn phải chứa danh sách bản ghi")
    out: dict[str, dict[str, Any]] = {}
    for row in raw:
        key = str(row.get("id") or row.get("case_id") or row.get("msg_id") or "")
        if not key:
            raise ValueError(f"thiếu khóa id/case_id trong {path}")
        out[key] = dict(row)
    return out


def compute_file_kappa(path_a: Path, path_b: Path, field: str) -> tuple[float, int]:
    """Tính kappa trên trường ``field`` cho các mã ca chung giữa hai tệp nhãn."""
    rec_a = _load_records(path_a)
    rec_b = _load_records(path_b)
    common = sorted(set(rec_a) & set(rec_b))
    if not common:
        raise ValueError("hai tệp nhãn không có mã ca chung nào")
    vals_a = [rec_a[k][field] for k in common]
    vals_b = [rec_b[k][field] for k in common]
    return cohen_kappa(vals_a, vals_b), len(common)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Tính Cohen's kappa giữa hai người gán nhãn (F24)")
    parser.add_argument("--a", type=Path, required=True, help="Tệp nhãn của người gán thứ nhất")
    parser.add_argument("--b", type=Path, required=True, help="Tệp nhãn của người gán thứ hai")
    parser.add_argument(
        "--field",
        action="append",
        default=None,
        help="Tên trường cần tính kappa (mặc định: priority và is_duplicate nếu có)",
    )
    args = parser.parse_args(argv)
    fields = args.field or ["priority", "is_duplicate"]
    for fld in fields:
        kappa, n = compute_file_kappa(args.a, args.b, fld)
        print(f"{fld}: kappa = {kappa:.4f} (n = {n})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
