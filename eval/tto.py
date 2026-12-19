"""Tính thời gian đến người chịu trách nhiệm (TTO) từ nhật ký quyết định (F24 T035, AC-F24-20).

TTO của một sự vụ = thời điểm bản ghi ĐẦU TIÊN có ``actor_kind == "human"`` thuộc nhóm nhận trách nhiệm
(duyệt sự vụ ở bàn trực của F13, duyệt/giao lệnh điều động, đổi mức, hoặc đội cứu hộ nhận/lên đường của F15)
trừ thời điểm bản ghi ``MSG:RECEIVED`` đầu tiên của sự vụ đó. Sự vụ chưa có ai nhận được đếm riêng, không gán số giả.

Cách dùng:
  python eval/tto.py --ledger <tệp_nhật_ký.jsonl> [--out <tệp.json>]
"""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Iterable, Mapping, Sequence
from datetime import datetime
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from eval.metrics import percentile  # noqa: E402

PRIORITIES = ("P1", "P2", "P3")
OWNERSHIP_PREFIXES = (
    "REVIEW",
    "INCIDENT:REVIEW",
    "PRIORITY_OVERRIDE",
    "DISPATCH:APPROVE",
    "PLAN:APPROVE",
    "TEAM:ACCEPT",
    "TEAM:EN_ROUTE",
    "TEAM:UPDATE",
    "TEAM:ON_SITE",
)


def _parse_time(value: Any) -> datetime:
    if isinstance(value, datetime):
        return value
    return datetime.fromisoformat(str(value))


def _is_human_ownership(entry: Mapping[str, Any]) -> bool:
    if str(entry.get("actor_kind", "")).lower() != "human":
        return False
    action = str(entry.get("action", "")).upper()
    return any(action == prefix or action.startswith(prefix + ":") for prefix in OWNERSHIP_PREFIXES)


def load_ledger_jsonl(path: Path) -> list[dict[str, Any]]:
    """Đọc tệp nhật ký JSONL (không cần khởi tạo CommandCenter)."""
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def compute_tto(entries: Iterable[Mapping[str, Any]]) -> dict[str, Any]:
    """Tính TTO tổng thể và theo từng mức ``P1``, ``P2``, ``P3``, kèm danh sách sự vụ chưa có người nhận."""
    msg_received_at: dict[str, datetime] = {}
    first_seen: dict[str, datetime] = {}
    priority_of: dict[str, str] = {}
    owner_at: dict[str, datetime] = {}

    for entry in entries:
        action = str(entry.get("action", "")).upper()
        at = _parse_time(entry["at"])
        iid = entry.get("incident_id")
        payload = entry.get("payload") if isinstance(entry.get("payload"), Mapping) else {}

        if action == "MSG:RECEIVED":
            msg_id = str(payload.get("msg_id") or "")
            if msg_id:
                msg_received_at.setdefault(msg_id, at)
            if iid:
                key = str(iid)
                if key not in first_seen or at < first_seen[key]:
                    first_seen[key] = at

        if iid:
            key = str(iid)
            # Nếu bản ghi sau (FUSE/EXTRACT/TRIAGE) gắn msg_id vào sự vụ, kéo mốc nhận tin gốc về đúng giờ nhận
            msg_id = str(payload.get("msg_id") or "")
            if msg_id and msg_id in msg_received_at:
                rec_at = msg_received_at[msg_id]
                if key not in first_seen or rec_at < first_seen[key]:
                    first_seen[key] = rec_at
            elif key not in first_seen:
                first_seen[key] = at

            if action == "TRIAGE":
                cat = str(payload.get("category") or payload.get("priority") or "").upper()
                if cat in PRIORITIES:
                    priority_of[key] = cat
            elif action == "PRIORITY_OVERRIDE":
                cat = str(payload.get("new_priority") or payload.get("to") or "").upper()
                if cat in PRIORITIES:
                    priority_of[key] = cat

            if _is_human_ownership(entry) and key not in owner_at:
                owner_at[key] = at

    all_tto: list[float] = []
    by_prio_vals: dict[str, list[float]] = {p: [] for p in PRIORITIES}
    by_prio_unowned: dict[str, int] = {p: 0 for p in PRIORITIES}
    unowned: list[str] = []

    for iid in sorted(first_seen):
        prio = priority_of.get(iid)
        if iid in owner_at:
            delta = max(0.0, round((owner_at[iid] - first_seen[iid]).total_seconds(), 3))
            all_tto.append(delta)
            if prio in by_prio_vals:
                by_prio_vals[prio].append(delta)
        else:
            unowned.append(iid)
            if prio in by_prio_unowned:
                by_prio_unowned[prio] += 1

    by_priority: dict[str, dict[str, Any]] = {}
    for p in PRIORITIES:
        vals = sorted(by_prio_vals[p])
        by_priority[p] = {
            "n": len(vals),
            "median_s": round(percentile(vals, 0.5), 3) if vals else None,
            "p90_s": round(percentile(vals, 0.9), 3) if vals else None,
            "unowned": by_prio_unowned[p],
        }

    sorted_all = sorted(all_tto)
    return {
        "owned_count": len(sorted_all),
        "unowned_count": len(unowned),
        "unowned_incidents": unowned,
        "median_s": round(percentile(sorted_all, 0.5), 3) if sorted_all else None,
        "p90_s": round(percentile(sorted_all, 0.9), 3) if sorted_all else None,
        "by_priority": by_priority,
    }


def main(argv: Sequence[str] | None = None) -> int:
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
