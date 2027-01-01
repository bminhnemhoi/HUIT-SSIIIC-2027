"""Hiệu chuẩn conformal trên S3 để báo cáo, không để bật (F11 T027, research.md R-09).

    backend/.venv/Scripts/python.exe eval/conformal_report.py --out eval/results/<ngày>-conformal-s3.json

Phát lại kịch bản ở OFFLINE, chỉ quy tắc. Lấy các sự vụ mà mức do điểm U quyết (qua hết luật tính mạng, sàn và luật chờ
người), tách làm hai nửa theo sự vụ: một nửa tính ngưỡng, nửa kia đo tỷ lệ chuyển cho người và tỷ lệ sai trong phần tự
chấp nhận, đặt cạnh cách đang chạy (chỉ θ2). Nhãn của sự vụ là mức cao nhất trong các tin của nó.

Điểm U và mức lấy đúng bản ghi lúc hệ thống xếp mức (``Incident.triage``). Chấm lại ở giờ cuối kịch bản thì phần thời gian
chờ đã kịch trần, U cao hơn bản ghi khoảng 15 điểm và tỷ lệ chuyển người không còn là của hệ thống đang chạy. Một lần tách
mười sự vụ cũng chưa nói được gì, nên báo cáo kèm khoảng dao động qua nhiều hạt giống.

Vai A quyết ngày 31/12/2026: không bật ở Chung kết. Lõi điều phối tự nạp ``data/reference/conformal_thresholds.json`` nếu
tệp có mặt, nên lệnh này không ghi vào ``data/``.

Mã thoát: 0 khi đo xong, 2 khi kịch bản thuộc tập giữ riêng, nơi ghi nằm trong ``data/``, hoặc không đủ sự vụ để tách.
"""

from __future__ import annotations

import argparse
import json
import math
import statistics
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
for entry in (str(ROOT), str(ROOT / "backend" / "src")):
    if entry not in sys.path:
        sys.path.insert(0, entry)

from cuunan import RULESET_VERSION  # noqa: E402
from cuunan.domain.enums import Priority  # noqa: E402
from cuunan.replay.cli import _commit  # noqa: E402
from cuunan.replay.frozen import is_held_out  # noqa: E402
from cuunan.triage.conformal import (  # noqa: E402
    calibrate_split_conformal,
    evaluate_conformal,
    split_by_incident,
)
from cuunan.triage.scoring import triage  # noqa: E402

from eval.weight_sensitivity import play  # noqa: E402

SEED = 2026
SPLITS = 500
ORDER = ("P1", "P2", "P3")


def scored_incidents(scenario_id: str, limit: int | None = None) -> tuple[list[dict[str, Any]], int]:
    """(sự vụ mà mức do điểm U quyết, tổng số sự vụ có nhãn)."""
    scenario, settings, center = play(scenario_id, limit)
    now = max(map(scenario.at, scenario.messages))
    source = {m.msg_id: m.source_ref for m in center.store.messages.values()}
    rows, labelled = [], 0
    for inc in center.store.incidents.values():
        refs = [source.get(r.report_id) for r in inc.requests]
        golds = [scenario.labels[ref]["urgency"] for ref in refs if ref in scenario.labels]
        if not golds or inc.triage is None:
            continue
        labelled += 1
        # θ2 thấp nhất cho P2, cao nhất cho P3: mức đổi theo θ2 nghĩa là không luật hay sàn nào đã quyết trước
        level = {
            theta2: triage(
                inc,
                now,
                abstain_below_confidence=settings.abstain_below_extraction_confidence,
                theta1=settings.triage_theta1,
                theta2=theta2,
            )
            for theta2 in (0.0, 64.999)
        }
        if (level[0.0].category, level[64.999].category) != (Priority.P2, Priority.P3):
            continue
        rows.append(
            {
                "incident_id": min(ref for ref in refs if ref),
                "u": inc.triage.urgency,
                "gold": min(golds, key=ORDER.index),
                "level": inc.triage.category.value,
            }
        )
    return sorted(rows, key=lambda r: r["incident_id"]), labelled


def over_splits(rows: list[dict[str, Any]], splits: int = SPLITS) -> dict[str, Any]:
    """Tỷ lệ chuyển người và tỷ lệ sai trong phần tự nhận dao động thế nào khi chỉ đổi cách chia đôi."""
    handoff, wrong = [], []
    for seed in range(splits):
        cal, test = split_by_incident(rows, seed=seed)
        got = evaluate_conformal(test, calibrate_split_conformal(cal))
        handoff.append(got["handoff_rate"])
        if got["accepted_count"]:
            wrong.append(got["accepted_error_rate"])

    def spread(values: list[float]) -> dict[str, float]:
        return {"mean": round(statistics.mean(values), 3), "min": min(values), "max": max(values)}

    return {"splits": splits, "handoff_rate": spread(handoff), "accepted_error_rate": spread(wrong)}


def report(scenario_id: str, limit: int | None = None) -> dict[str, Any]:
    rows, labelled = scored_incidents(scenario_id, limit)
    if len({r["incident_id"] for r in rows if r["gold"] != "P1"}) < 4:
        raise ValueError(f"chỉ có {len(rows)} sự vụ do điểm U quyết, không đủ để tách")
    cal, test = split_by_incident(rows, seed=SEED)
    thresholds = calibrate_split_conformal(cal, calibration_set=f"{scenario_id}, một nửa, hạt giống {SEED}")
    judged = [r for r in test if r["gold"] != "P1"]
    return {
        "scenario": scenario_id,
        "ruleset_version": RULESET_VERSION,
        "commit": _commit(ROOT),
        "enabled": False,
        "incidents_labelled": labelled,
        "incidents_scored": len(rows),
        "gold_p1_among_scored": [r["incident_id"] for r in rows if r["gold"] == "P1"],
        "calibration_n": sum(r["gold"] != "P1" for r in cal),
        # ít hơn số này thì phân vị (n + 1)(1 - alpha) vượt quá n: ngưỡng chỉ là điểm lớn nhất, không bảo đảm mức sai alpha
        "calibration_n_needed": math.ceil(1 / thresholds.alpha) - 1,
        "thresholds": thresholds.model_dump(),
        "conformal": evaluate_conformal(test, thresholds),
        "over_splits": over_splits(rows),
        "theta_only": {"n": len(judged), "errors": sum(r["level"] != r["gold"] for r in judged)},
    }


def main(argv: list[str] | None = None) -> int:
    sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[union-attr]
    ap = argparse.ArgumentParser(description="Hiệu chuẩn conformal để báo cáo, không bật")
    ap.add_argument("--scenario", default="S3-lu-mien-trung-2025-10")
    ap.add_argument("--out", type=Path)
    args = ap.parse_args(argv)
    if is_held_out(ROOT / "data", args.scenario):
        print(f"{args.scenario} thuộc tập giữ riêng, không hiệu chuẩn ở đây.", file=sys.stderr)
        return 2
    if args.out and args.out.resolve().is_relative_to(ROOT / "data"):
        print("Không ghi vào data/: lõi điều phối có thể tự nạp ngưỡng.", file=sys.stderr)
        return 2
    try:
        text = json.dumps(report(args.scenario), ensure_ascii=False, indent=2)
    except ValueError as exc:
        print(exc, file=sys.stderr)
        return 2
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(text + "\n", encoding="utf-8", newline="\n")
    print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
