"""Chấm khả năng nhận ra ca cấp cứu kể bằng lời thường ngày (F07 T037, T038).

    cd backend
    uv run python ../eval/emergency_reading.py                       # tập phát triển eval/cases/doc-cap-cuu.yaml
    uv run python ../eval/emergency_reading.py --second-reader       # thêm người đọc thứ hai
    uv run python ../eval/emergency_reading.py --cases ../eval/cases/doc-cap-cuu-kiem.yaml --list

Mỗi tin được trích xuất và xếp mức một mình, chỉ bằng quy tắc, chế độ OFFLINE. Ba loại tin: P1 (đang có người nguy hiểm tính
mạng), không phải P1, và mơ hồ. In số đếm, không gộp thành một điểm: bỏ sót một ca cấp cứu và báo thừa một tin vô hại là hai
chuyện khác nhau. Từ chối tập giữ riêng."""

import argparse
import json
import sys
import tempfile
from collections import Counter
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "backend" / "src")]

from eval.robustness import HeldOutError, reader, refuse_held_out_cases  # noqa: E402

CASES = ROOT / "eval" / "cases" / "doc-cap-cuu.yaml"
KINDS_VI = {"P1": "Cấp cứu", "KHONG_P1": "Vô hại", "CHUA_CHAC": "Mơ hồ"}


def kind(expected: dict[str, object]) -> str:
    if expected.get("expect_priority") == "P1":
        return "P1"
    return "KHONG_P1" if "expect_not_priority" in expected else "CHUA_CHAC"


def score(
    path: Path, *, second_reader: bool = False
) -> tuple[dict[str, Counter[str]], list[tuple[str, str]]]:
    """(số tin theo loại và mức đã xếp, các tin sai: ca cấp cứu xuống P2 hay P3, tin vô hại lên P1)."""
    refuse_held_out_cases(path)
    table: dict[str, Counter[str]] = {k: Counter() for k in KINDS_VI}
    wrong: list[tuple[str, str]] = []
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        level = reader(Path(tmp), second_reader=second_reader)
        for case in yaml.safe_load(path.read_text(encoding="utf-8")):
            k, got = kind(case["vars"]), level(case["vars"]["text"])
            table[k][got] += 1
            if (k == "P1" and got in {"P2", "P3"}) or (k == "KHONG_P1" and got == "P1"):
                wrong.append((case["description"], got))
    return table, wrong


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--cases", type=Path, default=CASES)
    ap.add_argument("--second-reader", action="store_true")
    ap.add_argument("--list", action="store_true", help="in mã các tin sai (không in nội dung tin)")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    try:
        table, wrong = score(args.cases, second_reader=args.second_reader)
    except HeldOutError as exc:
        print(exc, file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps({"table": table, "wrong": wrong}, ensure_ascii=False, indent=2))
        return 0
    levels = ("P1", "CHO_NGUOI_DUYET", "P2", "P3")
    print(f"{args.cases.name}, người đọc thứ hai {'BẬT' if args.second_reader else 'tắt'}")
    print("| Loại tin | Số tin | P1 | Cần người xem | P2 | P3 |\n|---|---|---|---|---|---|")
    for k, counts in table.items():
        print(
            f"| {KINDS_VI[k]} | {sum(counts.values())} | " + " | ".join(str(counts[v]) for v in levels) + " |"
        )
    if args.list:
        for name, got in wrong:
            print(f"{got}  {name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
