"""Công cụ lấy mẫu và tổng hợp baseline nhóm người (F24 T033, AC-F24-03, AC-F24-19).

Chạy bằng thư viện chuẩn + PyYAML, không gọi mạng:
  python eval/human_baseline.py sample --input data/scenarios/S2-yagi-bac-bo-2024-09/messages.jsonl --k 100 --seed 2026 --out eval/human-baseline/mau-phieu.csv
  python eval/human_baseline.py aggregate --sheets eval/human-baseline/phieu/ --gold <labels.jsonl> [--system <system.json>]
"""

from __future__ import annotations

import argparse
import csv
import json
import random
import sys
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from eval.metrics import percentile  # noqa: E402

VALID_PRIORITIES = frozenset({"P1", "P2", "P3"})
OPERATING_LABEL = "NHAN_VAN_HANH_CHUA_RA"  # cùng giá trị với cuunan.replay.labels.LABEL_STATUS
SHEET_COLUMNS = ("item_id", "text", "priority", "is_duplicate", "seconds", "note")


@dataclass(frozen=True)
class ParticipantRow:
    item_id: str
    priority: str
    seconds: float | None
    is_duplicate: str = ""
    note: str = ""


@dataclass(frozen=True)
class ParticipantSheet:
    participant_id: str
    rows: tuple[ParticipantRow, ...]

    @property
    def n_completed(self) -> int:
        return len(self.rows)


def sample_requests(
    items: Sequence[Mapping[str, Any]], k: int = 100, *, seed: int = 2026
) -> list[dict[str, str]]:
    """Trộn danh sách yêu cầu theo hạt giống cố định và chỉ giữ ``item_id`` + ``text``.

    Tuyệt đối loại bỏ nhãn vàng và đề xuất AI trước khi xuất cho người tham gia.
    """
    normalised: list[dict[str, str]] = []
    for idx, item in enumerate(items, start=1):
        vars_block = item.get("vars") if isinstance(item.get("vars"), Mapping) else {}
        item_id = str(item.get("item_id") or item.get("msg_id") or item.get("id") or f"ITEM-{idx:03d}")
        text = str(item.get("text") or vars_block.get("text") or "").strip()
        normalised.append({"item_id": item_id, "text": text})
    rng = random.Random(seed)
    chosen = list(normalised)
    rng.shuffle(chosen)
    return chosen[: min(k, len(chosen))]


def export_participant_sheet(rows: Sequence[Mapping[str, str]], out_path: Path) -> None:
    """Xuất bảng tính CSV sạch cho người tham gia (chỉ gồm mã, văn bản và ô trống để điền)."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(SHEET_COLUMNS))
        writer.writeheader()
        for row in rows:
            writer.writerow(
                {
                    "item_id": row["item_id"],
                    "text": row["text"],
                    "priority": "",
                    "is_duplicate": "",
                    "seconds": "",
                    "note": "",
                }
            )


def _parse_seconds(raw: Any) -> float | None:
    text = str(raw or "").strip().replace(",", ".")
    if not text:
        return None
    val = float(text)
    if val < 0:
        raise ValueError(f"thời gian âm không hợp lệ: {val}")
    return val


def load_participant_sheet(path: Path) -> ParticipantSheet:
    """Đọc phiếu của một người tham gia (chỉ mang mã bí danh theo tên tệp), bỏ các dòng chưa điền."""
    participant_id = path.stem
    completed: list[ParticipantRow] = []
    with path.open(encoding="utf-8", newline="") as f:
        for raw in csv.DictReader(f):
            item_id = str(raw.get("item_id") or "").strip()
            prio = str(raw.get("priority") or "").strip().upper()
            if not item_id or not prio:
                continue
            completed.append(
                ParticipantRow(
                    item_id=item_id,
                    priority=prio,
                    seconds=_parse_seconds(raw.get("seconds")),
                    is_duplicate=str(raw.get("is_duplicate") or "").strip(),
                    note=str(raw.get("note") or "").strip(),
                )
            )
    return ParticipantSheet(participant_id=participant_id, rows=tuple(completed))


def _agreement_and_p1(
    preds: Sequence[tuple[str, str]], gold: Mapping[str, str]
) -> tuple[float | None, float | None, int]:
    scored = [(iid, p, gold[iid].upper()) for iid, p in preds if gold.get(iid)]
    if not scored:
        return None, None, 0
    hits = sum(1 for _, p, g in scored if p == g)
    p1_total = sum(1 for _, _, g in scored if g == "P1")
    p1_hits = sum(1 for _, p, g in scored if g == "P1" and p == "P1")
    agreement = round(hits / len(scored), 4)
    p1_recall = round(p1_hits / p1_total, 4) if p1_total else None
    return agreement, p1_recall, len(scored)


def aggregate_sheets(
    sheets: Sequence[ParticipantSheet],
    *,
    gold: Mapping[str, str] | None = None,
    system: Mapping[str, str] | None = None,
) -> dict[str, Any]:
    """Tổng hợp nhiều phiếu người tham gia: cỡ mẫu thực ``n``, trung vị, p90 và so sánh với hệ thống."""
    all_seconds: list[float] = []
    all_preds: list[tuple[str, str]] = []
    per_participant: list[dict[str, Any]] = []

    for sheet in sheets:
        secs = sorted(r.seconds for r in sheet.rows if r.seconds is not None)
        preds = [(r.item_id, r.priority) for r in sheet.rows]
        all_seconds.extend(secs)
        all_preds.extend(preds)
        agree, p1_rec, scored_n = _agreement_and_p1(preds, gold) if gold else (None, None, 0)
        per_participant.append(
            {
                "participant_id": sheet.participant_id,
                "n": sheet.n_completed,
                "n_scored": scored_n,
                "seconds_median": round(percentile(secs, 0.5), 3) if secs else None,
                "seconds_p90": round(percentile(secs, 0.9), 3) if secs else None,
                "gold_agreement": agree,
                "p1_recall": p1_rec,
            }
        )

    total_agree, total_p1, total_scored = _agreement_and_p1(all_preds, gold) if gold else (None, None, 0)
    sorted_all = sorted(all_seconds)
    result: dict[str, Any] = {
        "participants": len(sheets),
        "total_completed": sum(s.n_completed for s in sheets),
        "total_scored": total_scored,
        "seconds_median": round(percentile(sorted_all, 0.5), 3) if sorted_all else None,
        "seconds_p90": round(percentile(sorted_all, 0.9), 3) if sorted_all else None,
        "gold_agreement": total_agree,
        "p1_recall": total_p1,
        "per_participant": per_participant,
    }
    if system is not None and gold is not None:
        item_ids = sorted({iid for iid, _ in all_preds if iid in system})
        sys_preds = [(iid, str(system[iid]).upper()) for iid in item_ids]
        sys_agree, sys_p1, sys_n = _agreement_and_p1(sys_preds, gold)
        result["system_comparison"] = {
            "n": sys_n,
            "gold_agreement": sys_agree,
            "p1_recall": sys_p1,
        }
    return result


def _load_items(path: Path) -> list[dict[str, Any]]:
    text = path.read_text(encoding="utf-8")
    if path.suffix.lower() == ".jsonl":
        return [json.loads(line) for line in text.splitlines() if line.strip()]
    if path.suffix.lower() == ".json":
        data = json.loads(text)
        return list(data) if isinstance(data, list) else list(data.get("messages", []))
    loaded = yaml.safe_load(text)
    return list(loaded) if isinstance(loaded, list) else []


def _load_label_map(path: Path) -> dict[str, str]:
    items = _load_items(path)
    if any(row.get("status") == OPERATING_LABEL for row in items):
        raise ValueError(f"{path.name}: nhãn vận hành chưa rà, không dùng làm nhãn vàng")
    out: dict[str, str] = {}
    for row in items:
        key = str(row.get("item_id") or row.get("msg_id") or row.get("id") or "")
        val = str(
            row.get("urgency") or row.get("priority") or row.get("gold") or row.get("level") or ""
        ).strip()
        if key and val:
            out[key] = val.upper()
    return out


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Công cụ buổi đo baseline người (F24 T033)")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_sample = sub.add_parser("sample", help="Lấy mẫu trộn theo hạt giống và xuất bảng tính sạch")
    p_sample.add_argument("--input", type=Path, required=True, help="Tệp JSONL/JSON/YAML tập giữ riêng")
    p_sample.add_argument("--k", type=int, default=100, help="Số yêu cầu cần lấy (mặc định 100)")
    p_sample.add_argument("--seed", type=int, default=2026, help="Hạt giống trộn tái lập")
    p_sample.add_argument("--out", type=Path, required=True, help="Đường dẫn tệp CSV đầu ra")

    p_agg = sub.add_parser("aggregate", help="Tổng hợp phiếu người tham gia (mã bí danh)")
    p_agg.add_argument("--sheets", type=Path, required=True, help="Thư mục chứa các phiếu CSV")
    p_agg.add_argument("--gold", type=Path, default=None, help="Tệp nhãn vàng JSONL/JSON/YAML")
    p_agg.add_argument("--system", type=Path, default=None, help="Tệp dự đoán hệ thống để đặt cạnh")
    p_agg.add_argument("--out", type=Path, default=None, help="Ghi kết quả JSON ra tệp (tùy chọn)")

    args = parser.parse_args(argv)
    if args.cmd == "sample":
        sampled = sample_requests(_load_items(args.input), k=args.k, seed=args.seed)
        export_participant_sheet(sampled, args.out)
        print(f"Đã xuất {len(sampled)} yêu cầu (seed={args.seed}) ra {args.out}")
        return 0

    sheet_files = sorted(args.sheets.glob("*.csv")) if args.sheets.is_dir() else [args.sheets]
    sheets = [load_participant_sheet(p) for p in sheet_files]
    gold = _load_label_map(args.gold) if args.gold else None
    system = _load_label_map(args.system) if args.system else None
    report = aggregate_sheets(sheets, gold=gold, system=system)
    rendered = json.dumps(report, ensure_ascii=False, indent=2)
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(rendered + "\n", encoding="utf-8")
    else:
        print(rendered)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
