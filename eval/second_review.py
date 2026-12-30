"""Phiếu cho người thứ hai rà nhãn: cặp tin một hộ hay hai hộ (F09 T055) và mã xã đúng của tên cũ (F08 T022).

Phiếu không có nhãn đang dùng. Người rà không đọc quy tắc, không mở tệp ca. Chạy ở gốc repo, bằng venv của backend:

  python eval/second_review.py phieu cap-tin --out <phiếu .csv>
  python eval/second_review.py so cap-tin --sheet <phiếu đã điền> --out <thư mục> [--new-pairs eval/cases/cap-ho-kiem-3.yaml]
  python eval/second_review.py phieu ten-cu --out <phiếu .csv>
  python eval/second_review.py so ten-cu --sheet <phiếu đã điền> --reviewer vai-a --out <thư mục>

Cách điền. ``cap-tin``: cột ``cung_ho`` ghi ``co`` hoặc ``khong``; các dòng ``MOI-`` ở cuối để trống hai tin cho người rà tự
viết thêm cặp. ``ten-cu``: mở Điều 1 Nghị quyết 1660/NQ-UBTVQH15 trên cổng văn bản của Chính phủ, tìm đơn vị cũ, ghi tên xã,
phường mới vào ``xa_moi``; đơn vị cũ bị chia thì ghi đủ các xã, cách nhau bằng dấu chấm phẩy.

``so`` in số bất đồng và ghi ``bat-dong.csv``. Với ``ten-cu``, người rà được ghi vào ``eval/geo/old_admin_names.csv``: cột
``reviewer_2`` ở mọi dòng, dòng lệch thêm "bất đồng" vào ``note`` để hai người chốt. Mã thoát: 0 khi xong, 2 khi phiếu còn ô
trống hay ô sai.
"""

from __future__ import annotations

import argparse
import csv
import json
import random
import re
import sys
from collections.abc import Sequence
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for _p in (str(ROOT), str(ROOT / "backend" / "src")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import yaml  # noqa: E402
from cuunan.nlp.normalize import fold  # noqa: E402

from eval.label_sheet import SheetError, write_csv  # noqa: E402
from eval.stats import cohen_kappa  # noqa: E402

PAIR_FILES = tuple(
    ROOT / "eval" / "cases" / n for n in ("cap-ho.yaml", "cap-ho-kiem.yaml", "cap-ho-kiem-2.yaml")
)
OLD_NAMES = ROOT / "eval" / "geo" / "old_admin_names.csv"
PAIR_COLUMNS = ("ma", "tin_a", "tin_b", "cung_ho", "ghi_chu")
NAME_COLUMNS = ("ma", "don_vi_cu", "tin", "xa_moi", "ghi_chu")
NEW_PAIRS = 20
YES_NO = {"co": "CO", "khong": "KHONG"}


def _side(case: dict, side: str) -> str:
    """Điều người trực đọc được ở một tin: chữ, ô địa chỉ, và ghim nếu có."""
    parts = [case[f"text_{side}"]]
    if address := case.get(f"address_{side}"):
        parts.append(f"[ô địa chỉ: {address}]")
    if pin := case.get(f"pin_{side}"):
        parts.append(f"[ghim {pin[0]}, {pin[1]}]")
    return " ".join(parts)


def pairs(files: Sequence[Path]) -> dict[str, dict[str, str]]:
    """Mã trên phiếu → mã ca, hai tin, nhãn đang dùng. Trong tệp ca các cặp cùng nhãn đứng liền nhau, nên trộn rồi đánh
    số lại: thứ tự và mã không lộ nhãn. Trộn theo hạt giống nên ``so`` dựng lại đúng mã đó."""
    out = []
    for path in files:
        for case in yaml.safe_load(path.read_text(encoding="utf-8")):
            v = case["vars"]
            out.append(
                {"ma_ca": case["description"].split()[0], "tin_a": _side(v, "a"), "tin_b": _side(v, "b")}
                | {"dang_dung": v["same_household"]}
            )
    random.Random(2026).shuffle(out)
    return {f"C-{i:03d}": pair for i, pair in enumerate(out, 1)}


def pair_sheet(files: Sequence[Path]) -> list[dict[str, str]]:
    rows = [{"ma": k, "tin_a": p["tin_a"], "tin_b": p["tin_b"]} for k, p in pairs(files).items()]
    rows += [{"ma": f"MOI-{i:02d}"} for i in range(1, NEW_PAIRS + 1)]
    return [dict.fromkeys(PAIR_COLUMNS, "") | r for r in rows]


def old_names() -> list[dict[str, str]]:
    with OLD_NAMES.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def name_sheet() -> list[dict[str, str]]:
    # Cột nguồn nêu "Điều 1 khoản N: đơn vị cũ": chỉ đưa đơn vị cũ, người rà tự tìm khoản
    return [
        {"ma": r["id"], "don_vi_cu": r["source_note"].partition(": ")[2], "tin": r["text"]}
        | dict.fromkeys(NAME_COLUMNS[3:], "")
        for r in old_names()
    ]


def read(path: Path) -> dict[str, dict[str, str]]:
    text = path.read_text(encoding="utf-8-sig")
    head = text.partition("\n")[0]
    delimiter = max(",;\t", key=head.count)  # Excel có thể lưu lại bằng dấu chấm phẩy
    return {
        r["ma"].strip(): {k: (v or "").strip() for k, v in r.items() if k}
        for r in csv.DictReader(text.splitlines(keepends=True), delimiter=delimiter)
        if (r.get("ma") or "").strip()
    }


def _refuse(path: Path, problems: list[str]) -> None:
    if problems:
        raise SheetError(f"{path.name} còn {len(problems)} chỗ phải sửa:\n  " + "\n  ".join(problems))


def compare_pairs(sheet: Path, files: Sequence[Path], new_pairs: Path | None) -> tuple[dict, list[dict]]:
    gold, got = pairs(files), read(sheet)
    fresh = {k: r for k, r in got.items() if k.startswith("MOI-") and (r["tin_a"] or r["tin_b"])}
    answers = {k: YES_NO.get(fold(r["cung_ho"])) for k, r in got.items()}
    problems = [f"{k}: cung_ho phải là co hoặc khong" for k in (*gold, *fresh) if answers.get(k) is None]
    problems += [f"{k}: thiếu một trong hai tin" for k, r in fresh.items() if not (r["tin_a"] and r["tin_b"])]
    if new_pairs and new_pairs.exists():
        problems.append(f"{new_pairs} đã có, không ghi đè")
    _refuse(sheet, problems)
    off = [
        pair | {"nguoi_ra": answers[k], "ghi_chu": got[k]["ghi_chu"]}
        for k, pair in gold.items()
        if answers[k] != pair["dang_dung"]
    ]
    if new_pairs and fresh:
        cases = [
            {
                "description": f"CR-{i:03d} {answers[k]} nguoi_ra tu_do",
                "vars": {"text_a": r["tin_a"], "text_b": r["tin_b"], "same_household": answers[k]},
            }
            for i, (k, r) in enumerate(fresh.items(), 1)
        ]
        head = (
            f"# {len(cases)} cặp tin TỔNG HỢP do người rà nhãn thứ hai viết, không đọc luật gộp (F09 T055).\n"
        )
        body = yaml.safe_dump(cases, allow_unicode=True, sort_keys=False, width=1000)
        new_pairs.write_text(head + body, encoding="utf-8", newline="\n")
    kappa = cohen_kappa([p["dang_dung"] for p in gold.values()], [answers[k] for k in gold])
    return {"n": len(gold), "bat_dong": len(off), "kappa": round(kappa, 4), "cap_moi": len(fresh)}, off


def _names(text: str) -> frozenset[str]:
    parts = (
        re.sub(r"^(xa|phuong|thi tran|x|p)\b\.?\s*", "", fold(p).strip()) for p in re.split(r"[;|,]", text)
    )
    return frozenset(p for p in parts if p)


def compare_names(sheet: Path, reviewer: str) -> tuple[dict, list[dict]]:
    rows, got = old_names(), read(sheet)
    problems = [f"{r['id']}: xa_moi còn trống" for r in rows if not got.get(r["id"], {}).get("xa_moi")]
    if not reviewer.strip() or reviewer in {r["reviewer_1"] for r in rows}:
        problems.append("người rà thứ hai phải khác người soạn")
    _refuse(sheet, problems)
    off = []
    for r in rows:
        said = got[r["id"]]
        r["reviewer_2"] = reviewer
        if _names(said["xa_moi"]) == _names(r["expected_commune_name"]):
            continue
        off.append(
            {"ma": r["id"], "tin": r["text"], "dang_dung": r["expected_commune_name"]}
            | {"nguoi_ra": said["xa_moi"], "ghi_chu": said["ghi_chu"]}
        )
        r["note"] = "; ".join(filter(None, (r["note"], f"bất đồng: người rà ghi {said['xa_moi']}, chờ chốt")))
    with OLD_NAMES.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    return {"n": len(rows), "bat_dong": len(off)}, off


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8")  # type: ignore[union-attr]
    ap = argparse.ArgumentParser(description="Phiếu rà nhãn cho người thứ hai (F08 T022, F09 T055)")
    ap.add_argument("command", choices=("phieu", "so"))
    ap.add_argument("what", choices=("cap-tin", "ten-cu"))
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--sheet", type=Path)
    ap.add_argument("--reviewer", default="", help="vai của người rà, không ghi tên thật")
    ap.add_argument("--new-pairs", type=Path, help="ghi các cặp người rà viết thêm ra tệp ca mới")
    args = ap.parse_args(argv)
    if args.command == "phieu":
        if args.out.exists():
            print(f"TỪ CHỐI: {args.out} đã có, không ghi đè phiếu có thể đã điền", file=sys.stderr)
            return 2
        rows, columns = (
            (pair_sheet(PAIR_FILES), PAIR_COLUMNS) if args.what == "cap-tin" else (name_sheet(), NAME_COLUMNS)
        )
        write_csv(rows, columns, args.out)
        print(f"Đã tạo {args.out} ({len(rows)} dòng).")
        return 0
    if args.sheet is None:
        ap.error("so cần --sheet")
    try:
        result, off = (
            compare_pairs(args.sheet, PAIR_FILES, args.new_pairs)
            if args.what == "cap-tin"
            else compare_names(args.sheet, args.reviewer)
        )
    except SheetError as exc:
        print(f"PHIẾU CHƯA DÙNG ĐƯỢC: {exc}", file=sys.stderr)
        return 2
    if off:
        write_csv(off, tuple(off[0]), args.out / "bat-dong.csv")
    print(json.dumps(result, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
