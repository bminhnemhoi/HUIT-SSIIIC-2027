"""Hai lượt chép chuẩn độc lập cho tập ghi âm (F20 T051, T052).

Công cụ chỉ phát phiếu trống, so hai phiếu và ghi bản đã thống nhất. Nó không điền chữ thay người chép và không đưa lời của kịch
bản vào phiếu: người chép phải nghe, vì người đọc có thể đọc khác một chữ. Phiếu nằm ngoài kho mã cho tới khi thống nhất xong,
để người chép lượt hai không thấy lượt một.

Cách dùng (trong backend/):
  uv run python ../eval/asr/transcripts.py sheet --by C1 --out <ngoài kho>/luot-1.csv
  uv run python ../eval/asr/transcripts.py sheet --by C2 --out <ngoài kho>/luot-2.csv
  uv run python ../eval/asr/transcripts.py compare --first luot-1.csv --second luot-2.csv --out thong-nhat.csv
  uv run python ../eval/asr/transcripts.py settle --agreed thong-nhat.csv
"""

from __future__ import annotations

import argparse
import csv
import re
import sys
from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from eval.asr.check_set import MANIFEST, clip_problems  # noqa: E402
from eval.asr.wer import EvalError, load_clips, word_errors, words  # noqa: E402

SHEET = ("clip_id", "nguoi_chep", "ban_chep")
AGREED = ("clip_id", "luot_1", "luot_2", "so_tu_khac", "thong_nhat")
_CODE = re.compile(r"C\d{1,2}")


class SheetError(ValueError):
    """Phiếu chép sai luật: dừng, không ghi gì."""


def _consented(manifest: Path) -> list[dict[str, Any]]:
    clips = [c for c in load_clips(manifest) if c.get("consent_ref")]
    if not clips:
        raise SheetError("chưa có đoạn ghi âm nào có đồng ý để chép")
    return clips


def _write(path: Path, header: Sequence[str], rows: Sequence[Sequence[object]]) -> None:
    if path.resolve().is_relative_to(ROOT):
        raise SheetError("phiếu chép phải nằm ngoài kho mã")
    with path.open("x", encoding="utf-8-sig", newline="") as f:  # "x": không ghi đè phiếu đã chép
        csv.writer(f).writerows([header, *rows])


def _read(path: Path, header: Sequence[str]) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        if tuple(reader.fieldnames or ()) != tuple(header):
            raise SheetError(f"{path.name}: cần đúng các cột {', '.join(header)}")
        rows = [{k: (v or "").strip() for k, v in r.items()} for r in reader]
    twice = [c for c, n in Counter(r["clip_id"] for r in rows).items() if n > 1]
    if twice:
        raise SheetError(f"{path.name}: đoạn lặp: {', '.join(sorted(twice))}")
    return rows


def blank_sheet(manifest: Path, by: str, out: Path) -> int:
    if not _CODE.fullmatch(by):
        raise SheetError("mã người chép là mã ẩn danh như C1, C2, không phải tên")
    rows = [(c["clip_id"], by, "") for c in _consented(manifest)]
    _write(out, SHEET, rows)
    return len(rows)


@dataclass(frozen=True, slots=True)
class Pair:
    clip_id: str
    first: str
    second: str

    @property
    def diff(self) -> int:
        """Số từ khác nhau sau cùng một bước chuẩn hóa với bộ tính WER; dấu câu và cách viết số không tính."""
        return word_errors(words(self.first), words(self.second))


def _pass(path: Path, wanted: set[str]) -> tuple[str, dict[str, str]]:
    rows = _read(path, SHEET)
    if {r["clip_id"] for r in rows} != wanted:
        raise SheetError(f"{path.name}: danh sách đoạn khác bảng khai")
    if empty := [r["clip_id"] for r in rows if not words(r["ban_chep"])]:
        raise SheetError(f"{path.name}: chưa chép {', '.join(empty)}")
    who = {r["nguoi_chep"] for r in rows}
    if len(who) != 1 or not _CODE.fullmatch(next(iter(who))):
        raise SheetError(f"{path.name}: cả phiếu phải do một người chép, ghi mã như C1")
    return who.pop(), {r["clip_id"]: r["ban_chep"] for r in rows}


def compare(manifest: Path, first: Path, second: Path) -> list[Pair]:
    order = [c["clip_id"] for c in _consented(manifest)]
    (one, a), (two, b) = (_pass(p, set(order)) for p in (first, second))
    if one == two:
        raise SheetError("hai lượt phải do hai người khác nhau chép")
    if a == b:
        # Hai người nghe riêng hiếm khi trùng từng dấu câu trên cả tập
        raise SheetError("hai phiếu giống nhau từng ký tự: có vẻ là bản sao, không phải hai lượt độc lập")
    return [Pair(c, a[c], b[c]) for c in order]


def difference_rate(pairs: Sequence[Pair]) -> float:
    return sum(p.diff for p in pairs) / sum(len(words(p.first)) for p in pairs)


def write_agreed(pairs: Sequence[Pair], out: Path) -> None:
    """Đoạn hai lượt giống nhau thì điền sẵn; đoạn khác để trống cho hai người nghe lại và thống nhất."""
    _write(out, AGREED, [(p.clip_id, p.first, p.second, p.diff, "" if p.diff else p.first) for p in pairs])


def settle(manifest: Path, agreed: Path) -> int:
    """Ghi ``reference``, ``ref_passes`` và ``ref_diff`` vào phần ``clips`` của bảng khai; phần trên giữ nguyên từng byte."""
    rows = {r["clip_id"]: r for r in _read(agreed, AGREED)}
    clips = {c["clip_id"]: c for c in _consented(manifest)}
    if set(rows) != set(clips):
        raise SheetError("danh sách đoạn khác bảng khai")
    if open_rows := [c for c, r in rows.items() if not words(r["thong_nhat"])]:
        raise SheetError(f"chưa thống nhất: {', '.join(open_rows)}")
    text = manifest.read_text(encoding="utf-8")
    head, found, tail = text.partition("\nclips:")
    data = yaml.safe_load(text)
    if not found or list(data)[-1] != "clips" or re.search(r"^#", tail, re.M):
        raise SheetError("clips phải là phần cuối của bảng khai và không có chú thích xen giữa")
    scripts = {s["script_id"] for s in data["scripts"]}
    bad: list[str] = []
    for row in data["clips"]:
        if (r := rows.get(row["clip_id"])) is None:
            continue
        # Tính lại từ hai lượt trong phiếu: cột so_tu_khac có thể đã bị sửa tay
        diff = Pair(row["clip_id"], r["luot_1"], r["luot_2"]).diff
        row |= {"reference": r["thong_nhat"], "ref_passes": 2, "ref_diff": diff}
        merged = {**clips[row["clip_id"]], **row}
        bad += [f"{row['clip_id']}: {why}" for why in clip_problems(merged, scripts)]
    if bad:
        raise SheetError("bảng khai chưa hợp lệ, chưa ghi gì: " + "; ".join(bad))
    body = yaml.safe_dump({"clips": data["clips"]}, allow_unicode=True, sort_keys=False, width=1000)
    manifest.write_text(f"{head}\n{body}", encoding="utf-8", newline="\n")
    return len(rows)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Hai lượt chép chuẩn độc lập (F20 T051, T052)")
    parser.add_argument("--manifest", type=Path, default=MANIFEST)
    todo = parser.add_subparsers(dest="todo", required=True)
    p = todo.add_parser("sheet", help="phát phiếu trống cho một người chép")
    p.add_argument("--by", required=True, help="mã ẩn danh của người chép: C1, C2")
    p.add_argument("--out", type=Path, required=True)
    p = todo.add_parser("compare", help="so hai phiếu, ra phiếu thống nhất")
    p.add_argument("--first", type=Path, required=True)
    p.add_argument("--second", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    p = todo.add_parser("settle", help="ghi bản đã thống nhất vào bảng khai")
    p.add_argument("--agreed", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        if args.todo == "sheet":
            print(f"Đã phát phiếu trống {blank_sheet(args.manifest, args.by, args.out)} đoạn.")
        elif args.todo == "compare":
            pairs = compare(args.manifest, args.first, args.second)
            write_agreed(pairs, args.out)
            print(f"Hai lượt khác nhau {difference_rate(pairs):.1%} số từ.")
            print("Cần nghe lại:", ", ".join(p.clip_id for p in pairs if p.diff) or "không đoạn nào")
        else:
            print(f"Đã ghi bản chép thống nhất của {settle(args.manifest, args.agreed)} đoạn.")
    except (SheetError, EvalError, OSError) as exc:
        print(f"DỪNG: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
