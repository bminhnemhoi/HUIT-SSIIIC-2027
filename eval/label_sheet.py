"""Phiếu gán nhãn mù cho hai người rà một kịch bản, rồi tính độ đồng thuận (F24 US4, AC-F24-13).

Phiếu chỉ có tin, giờ, kênh và người gửi. Không có nhãn đang dùng, không có kết quả của hệ thống, nên người rà không bị
kéo theo. Hướng dẫn cho người rà: ``eval/HUONG-DAN-GAN-NHAN.md``.

Chạy ở gốc repo, bằng venv của backend:
  python eval/label_sheet.py phieu --scenario <mã> --out <thư mục>          # một phiếu trống, gửi cho cả hai người
  python eval/label_sheet.py so --scenario <mã> --a nguoi-1.csv --b nguoi-2.csv --out <thư mục>

Tệp ca giữ riêng (F24 T020) dùng ``--cases`` thay cho ``--scenario``. Nhãn người thứ nhất nằm sẵn trong tệp ca nên ``so``
chỉ cần phiếu của người thứ hai:
  python eval/label_sheet.py phieu --cases <tệp ca>… --out <tệp .csv>
  python eval/label_sheet.py so --cases <tệp ca>… --b nguoi-2.csv --out <thư mục>

Lệnh ``so`` ghi ``dong-thuan.json`` (kappa, cỡ mẫu) và ``bat-dong.csv`` cho người thứ ba quyết. Mã thoát: 0 khi cả hai
kappa đạt ngưỡng 0,6 ``[Mục tiêu]``; 1 khi có kappa thấp hơn; 2 khi phiếu còn ô trống hoặc ô sai.
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import sys
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import timedelta
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
for _p in (str(ROOT), str(ROOT / "backend" / "src")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import yaml  # noqa: E402
from cuunan.config import get_settings  # noqa: E402
from cuunan.replay.scenario import Scenario, load_scenario  # noqa: E402

from eval.stats import cohen_kappa  # noqa: E402

LEVELS = ("P1", "P2", "P3")
KAPPA_TARGET = 0.6  # [Mục tiêu], spec F24 AC-F24-13
COLUMNS = ("msg_id", "gio", "kenh", "nguoi_gui", "tin", "muc", "trung_voi", "tin_sai_hoac_cu", "ghi_chu")
CASE_COLUMNS = ("msg_id", *COLUMNS[4:])  # tệp ca không có giờ, kênh, người gửi
CHANNEL_VI = {"hotline": "tổng đài"}
SENDER_VI = {"nan_nhan": "người gặp nạn", "nguoi_than": "người thân", "tinh_nguyen": "tình nguyện viên"}
YES = {"x", "1", "có", "co", "đúng", "dung"}


class SheetError(ValueError):
    """Phiếu chưa dùng được; thông điệp liệt kê từng ô cần sửa."""


@dataclass(frozen=True, slots=True)
class Answer:
    level: str
    duplicate_of: str | None
    false_or_stale: bool
    note: str = ""


@dataclass(frozen=True, slots=True)
class CaseMessage:
    msg_id: str
    text: str


@dataclass(frozen=True, slots=True)
class CaseSet:
    """Các tin của một hay nhiều tệp ca, đọc như một kịch bản. ``first`` là nhãn của người viết ca."""

    scenario_id: str
    messages: list[CaseMessage]
    first: dict[str, Answer]
    labels: dict[str, dict[str, Any]]


def load_case_set(paths: Sequence[Path]) -> CaseSet:
    """Mỗi tin một mã: ``GR1-01`` cho ca một tin, ``GR2-20.1``, ``GR2-20.2`` cho ca nhiều tin."""
    messages: list[CaseMessage] = []
    first: dict[str, Answer] = {}
    for path in paths:
        for case in yaml.safe_load(path.read_text(encoding="utf-8")):
            cid, vars, meta = str(case["description"]).split()[0], case["vars"], case.get("metadata") or {}
            texts = vars["texts"] if "texts" in vars else [vars["text"]]
            ids = [f"{cid}.{i}" for i in range(1, len(texts) + 1)] if "texts" in vars else [cid]
            single = {"muc": vars["expect_priority"], "tin_sai_hoac_cu": meta.get("tin_sai_hoac_cu")}
            marks = meta["nhan_tung_tin"] if "texts" in vars else [single]
            for mid, text, mark in zip(ids, texts, marks, strict=True):
                other = mark.get("trung_voi")
                messages.append(CaseMessage(mid, str(text)))
                first[mid] = Answer(
                    mark["muc"], ids[other - 1] if other else None, bool(mark.get("tin_sai_hoac_cu"))
                )
    if len(first) != len(messages):
        raise SheetError("mã ca bị lặp giữa các tệp ca")
    return CaseSet(" + ".join(p.stem for p in paths), messages, first, {})


def blank_case_sheet(cases: CaseSet) -> list[dict[str, str]]:
    return [
        {"msg_id": m.msg_id, "tin": m.text, **dict.fromkeys(CASE_COLUMNS[2:], "")} for m in cases.messages
    ]


def blank_sheet(scenario: Scenario) -> list[dict[str, str]]:
    return [
        {
            "msg_id": m.msg_id,
            "gio": (scenario.base_time + timedelta(seconds=m.t_offset_s)).strftime("%d/%m %H:%M"),
            "kenh": CHANNEL_VI.get(m.origin_channel.value, m.origin_channel.value),
            "nguoi_gui": SENDER_VI.get(m.sender_kind.value, "không rõ"),
            "tin": m.text,
            **dict.fromkeys(COLUMNS[5:], ""),
        }
        for m in scenario.messages
    ]


def write_csv(rows: Sequence[Mapping[str, Any]], columns: Sequence[str], path: Path) -> None:
    """CSV có BOM để Excel đọc đúng tiếng Việt."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=columns)
        w.writeheader()
        w.writerows(rows)


def read_sheet(path: Path, scenario: Scenario | CaseSet) -> dict[str, Answer]:
    """Đọc phiếu đã điền. Thiếu hay sai ô nào thì báo hết một lượt, không đoán và không bỏ qua dòng."""
    text = path.read_text(encoding="utf-8-sig")
    head = text.partition("\n")[0]
    delimiter = max(",;\t", key=head.count)  # Excel có thể lưu lại bằng dấu chấm phẩy
    rows = {r.get("msg_id", "").strip(): r for r in csv.DictReader(io.StringIO(text), delimiter=delimiter)}
    order = {m.msg_id: i for i, m in enumerate(scenario.messages)}
    problems: list[str] = []
    out: dict[str, Answer] = {}
    for mid, i in order.items():
        row = rows.get(mid)
        if row is None:
            problems.append(f"{mid}: thiếu dòng")
            continue
        level = (row.get("muc") or "").strip().upper()
        other = (row.get("trung_voi") or "").strip() or None
        if level not in LEVELS:
            problems.append(f"{mid}: cột muc là '{level}', phải là P1, P2 hoặc P3")
        if other is not None and order.get(other, i) >= i:
            problems.append(f"{mid}: cột trung_voi là '{other}', phải là mã của một tin đến trước")
        out[mid] = Answer(
            level,
            other,
            (row.get("tin_sai_hoac_cu") or "").strip().lower() in YES,
            (row.get("ghi_chu") or "").strip(),
        )
    problems += [f"{mid}: mã tin không có trong kịch bản" for mid in rows if mid and mid not in order]
    if problems:
        raise SheetError(f"{path.name} còn {len(problems)} chỗ phải sửa:\n  " + "\n  ".join(problems))
    return out


def roots(answers: Mapping[str, Answer]) -> dict[str, str]:
    """Tin đầu tiên của nhóm trùng chứa mỗi tin; ghi trùng với tin giữa chuỗi cũng về cùng một tin đầu."""
    out: dict[str, str] = {}
    for mid, a in answers.items():  # theo thứ tự đến, nên tin được trỏ tới đã có gốc
        out[mid] = out[a.duplicate_of] if a.duplicate_of else mid
    return out


def agreement(
    a: Mapping[str, Answer], b: Mapping[str, Answer], scenario: Scenario | CaseSet
) -> dict[str, Any]:
    ids = [m.msg_id for m in scenario.messages]
    ra, rb = roots(a), roots(b)
    level = cohen_kappa([a[i].level for i in ids], [b[i].level for i in ids])
    dup = cohen_kappa([ra[i] != i for i in ids], [rb[i] != i for i in ids])
    disagreements: list[dict[str, Any]] = []
    for m in scenario.messages:
        i, gold = m.msg_id, scenario.labels.get(m.msg_id, {})
        gold_root = gold.get("is_duplicate_of") or i
        why = []
        if a[i].level != b[i].level:
            why.append("KHAC_MUC")
        elif gold and a[i].level != gold.get("urgency"):
            why.append("HAI_NGUOI_KHAC_NHAN_DANG_DUNG")
        if ra[i] != rb[i]:
            why.append("KHAC_TRUNG")
        elif gold and ra[i] != gold_root:
            why.append("TRUNG_KHAC_NHAN_DANG_DUNG")
        if a[i].false_or_stale != b[i].false_or_stale:
            why.append("KHAC_TIN_SAI_HOAC_CU")
        if why:
            disagreements.append(
                {
                    "msg_id": i,
                    "ly_do": " ".join(why),
                    "tin": m.text,
                    "muc_1": a[i].level,
                    "muc_2": b[i].level,
                    "muc_dang_dung": gold.get("urgency") or "",
                    "trung_1": "" if ra[i] == i else ra[i],
                    "trung_2": "" if rb[i] == i else rb[i],
                    "trung_dang_dung": gold.get("is_duplicate_of") or "",
                    "ghi_chu_1": a[i].note,
                    "ghi_chu_2": b[i].note,
                    "muc_chot": "",
                    "trung_chot": "",
                }
            )
    return {
        "scenario": scenario.scenario_id,
        "n": len(ids),
        "kappa_muc": round(level, 4),
        "kappa_trung": round(dup, 4),
        "target": KAPPA_TARGET,
        "passed": level >= KAPPA_TARGET and dup >= KAPPA_TARGET,
        "disagreements": disagreements,
    }


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[union-attr]
        sys.stderr.reconfigure(encoding="utf-8")  # type: ignore[union-attr]
    ap = argparse.ArgumentParser(description="Phiếu gán nhãn mù và độ đồng thuận (F24)")
    sub = ap.add_subparsers(dest="command", required=True)
    make = sub.add_parser("phieu", help="tạo phiếu trống")
    check = sub.add_parser("so", help="so hai phiếu đã điền")
    for p in (make, check):
        source = p.add_mutually_exclusive_group(required=True)
        source.add_argument("--scenario")
        source.add_argument("--cases", type=Path, nargs="+", help="tệp ca giữ riêng")
        p.add_argument("--out", type=Path, required=True)
    check.add_argument("--a", type=Path, help="phiếu người thứ nhất; bỏ trống khi dùng --cases")
    check.add_argument("--b", type=Path, required=True)
    args = ap.parse_args(argv)
    if args.command == "so" and args.scenario and args.a is None:
        ap.error("so --scenario cần --a")
    scenario = (
        load_case_set(args.cases) if args.cases else load_scenario(get_settings().data_dir, args.scenario)
    )

    if args.command == "phieu":
        path = args.out if args.cases else args.out / f"phieu-{args.scenario}.csv"
        if path.exists():
            print(f"TỪ CHỐI: {path} đã có, không ghi đè phiếu có thể đã điền", file=sys.stderr)
            return 2
        if isinstance(scenario, CaseSet):
            write_csv(blank_case_sheet(scenario), CASE_COLUMNS, path)
        else:
            write_csv(blank_sheet(scenario), COLUMNS, path)
        print(
            f"Đã tạo {path} ({len(scenario.messages)} tin). Gửi mỗi người một bản, kèm eval/HUONG-DAN-GAN-NHAN.md"
        )
        return 0

    try:
        if isinstance(scenario, CaseSet) and args.a is None:
            first: Mapping[str, Answer] = scenario.first
        else:
            first = read_sheet(args.a, scenario)
        result = agreement(first, read_sheet(args.b, scenario), scenario)
    except SheetError as exc:
        print(f"PHIẾU CHƯA DÙNG ĐƯỢC: {exc}", file=sys.stderr)
        return 2
    rows = result.pop("disagreements")
    result["disagreement_count"] = len(rows)
    args.out.mkdir(parents=True, exist_ok=True)
    body = json.dumps(result, ensure_ascii=False, indent=2) + "\n"
    (args.out / "dong-thuan.json").write_text(body, encoding="utf-8", newline="\n")
    if rows:
        write_csv(rows, tuple(rows[0]), args.out / "bat-dong.csv")
    print(body)
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
