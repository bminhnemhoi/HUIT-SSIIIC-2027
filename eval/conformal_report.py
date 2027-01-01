"""Hiệu chuẩn conformal trên S3 để báo cáo, không để bật (F11 T027, research.md R-09), và áp ngưỡng đã lưu lên kết quả
của lần đo một lần (F11 T029).

    backend/.venv/Scripts/python.exe eval/conformal_report.py --out eval/results/<ngày>-conformal-s3.json
    backend/.venv/Scripts/python.exe eval/conformal_report.py --thresholds eval/results/2027-01-02-conformal-s3.json \
      --rows eval/results/<ngày>-do-mot-lan/chung-ket/S2-yagi-bac-bo-2024-09/tung-tin.json <tệp S4> --out eval/results/<ngày>-conformal-giu-rieng.json

Lệnh đầu phát lại kịch bản ở OFFLINE, chỉ quy tắc. Lấy các sự vụ mà mức do điểm U quyết (qua hết luật tính mạng, sàn và
luật chờ người), tách làm hai nửa theo sự vụ: một nửa tính ngưỡng, nửa kia đo tỷ lệ chuyển cho người và tỷ lệ sai trong
phần tự chấp nhận, đặt cạnh cách đang chạy (chỉ θ2). Nhãn của sự vụ là mức cao nhất trong các tin của nó.

Lệnh sau chỉ đọc tệp ``--rows`` mà trình phát lại đã ghi: không phát lại, không mở kịch bản. Tỷ lệ sai của chính hệ thống
đang chạy trong phần tự xếp mức nằm ở ``eval/metrics.py`` (``accepted_error_rate``).

Điểm U và mức lấy đúng bản ghi lúc hệ thống xếp mức (``Incident.triage``). Chấm lại ở giờ cuối kịch bản thì phần thời gian
chờ đã kịch trần, U cao hơn bản ghi khoảng 15 điểm và tỷ lệ chuyển người không còn là của hệ thống đang chạy. Một lần tách
mười sự vụ cũng chưa nói được gì, nên báo cáo kèm khoảng dao động qua nhiều hạt giống.

Vai A quyết ngày 31/12/2026: không bật ở Chung kết. Lõi điều phối tự nạp ``data/reference/conformal_thresholds.json`` nếu
tệp có mặt, nên lệnh này không ghi vào ``data/``.

Mã thoát: 0 khi đo xong, 2 khi kịch bản thuộc tập giữ riêng, nơi ghi nằm trong ``data/``, không đủ sự vụ để tách, hoặc tệp
``--rows`` do bản cũ ghi nên không có điểm U.
"""

from __future__ import annotations

import argparse
import json
import math
import statistics
import sys
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
for entry in (str(ROOT), str(ROOT / "backend" / "src")):
    if entry not in sys.path:
        sys.path.insert(0, entry)

from cuunan import RULESET_VERSION  # noqa: E402
from cuunan.replay.cli import _commit  # noqa: E402
from cuunan.replay.evaluate import message_rows  # noqa: E402
from cuunan.replay.frozen import is_held_out  # noqa: E402
from cuunan.triage.conformal import (  # noqa: E402
    ConformalThresholds,
    calibrate_split_conformal,
    evaluate_conformal,
    split_by_incident,
)

from eval.weight_sensitivity import play  # noqa: E402

SEED = 2026
SPLITS = 500
ORDER = ("P1", "P2", "P3")


def by_incident(rows: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
    """Gom ``message_rows`` theo sự vụ hệ thống: mức cuối, nhãn cao nhất, và điểm U (``None`` khi luật đã quyết mức)."""
    out: dict[str, dict[str, Any]] = {}
    for r in rows:
        if (first := r.get("system_cluster")) is None or r["gold_urgency"] not in ORDER:
            continue
        inc = out.setdefault(
            first, {"incident_id": first, "u": r["score_u"], "gold": "P3", "level": r["final_level"]}
        )
        inc["gold"] = min(inc["gold"], r["gold_urgency"], key=ORDER.index)
    return sorted(out.values(), key=lambda i: i["incident_id"])


def replayed(scenario_id: str, limit: int | None = None) -> list[dict[str, Any]]:
    scenario, _, center = play(scenario_id, limit)
    return by_incident(message_rows(center, scenario))


def scored(incidents: Sequence[dict[str, Any]]) -> list[dict[str, Any]]:
    return [i for i in incidents if i["u"] is not None]


def theta_only(rows: Sequence[Mapping[str, Any]]) -> dict[str, int]:
    judged = [r for r in rows if r["gold"] != "P1"]
    return {"n": len(judged), "errors": sum(r["level"] != r["gold"] for r in judged)}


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
    incidents = replayed(scenario_id, limit)
    rows = scored(incidents)
    if len({r["incident_id"] for r in rows if r["gold"] != "P1"}) < 4:
        raise ValueError(f"chỉ có {len(rows)} sự vụ do điểm U quyết, không đủ để tách")
    cal, test = split_by_incident(rows, seed=SEED)
    thresholds = calibrate_split_conformal(cal, calibration_set=f"{scenario_id}, một nửa, hạt giống {SEED}")
    return {
        "scenario": scenario_id,
        "ruleset_version": RULESET_VERSION,
        "commit": _commit(ROOT),
        "enabled": False,
        "incidents_labelled": len(incidents),
        "incidents_scored": len(rows),
        "gold_p1_among_scored": [r["incident_id"] for r in rows if r["gold"] == "P1"],
        "calibration_n": sum(r["gold"] != "P1" for r in cal),
        # ít hơn số này thì phân vị (n + 1)(1 - alpha) vượt quá n: ngưỡng chỉ là điểm lớn nhất, không bảo đảm mức sai alpha
        "calibration_n_needed": math.ceil(1 / thresholds.alpha) - 1,
        "thresholds": thresholds.model_dump(),
        "conformal": evaluate_conformal(test, thresholds),
        "over_splits": over_splits(rows),
        "theta_only": theta_only(test),
    }


def applied(row_files: Sequence[Path], thresholds_file: Path) -> dict[str, Any]:
    """Ngưỡng đã lưu áp lên các tệp ``--rows``: từng kịch bản, rồi gộp lại."""
    saved = json.loads(thresholds_file.read_text(encoding="utf-8"))
    thresholds = ConformalThresholds.model_validate(saved.get("thresholds", saved))
    sets: dict[str, list[dict[str, Any]]] = {}
    runs = []
    for path in row_files:
        body = json.loads(path.read_text(encoding="utf-8"))
        # Tin làm hệ thống ném lỗi được bộ đo thêm lại mà không có sự vụ; chúng nằm ngoài phần này và được đếm riêng
        sets[body["scenario"]] = by_incident(body["rows"])
        runs.append(
            {
                "scenario": body["scenario"],
                **{
                    k: body["run"][k]
                    for k in ("git_commit", "ruleset_version", "started_at", "second_reader")
                },
                "messages_lost": sum(r.get("system_cluster") is None for r in body["rows"]),
            }
        )
    sets["gop"] = [i for incidents in sets.values() for i in incidents]
    return {
        "enabled": False,
        "thresholds": thresholds.model_dump(),
        "runs": runs,
        "sets": {
            name: {
                "incidents_labelled": len(incidents),
                "conformal": evaluate_conformal(scored(incidents), thresholds),
                "theta_only": theta_only(scored(incidents)),
                "gold_p1_among_scored": sum(i["gold"] == "P1" for i in scored(incidents)),
            }
            for name, incidents in sets.items()
        },
    }


def main(argv: list[str] | None = None) -> int:
    sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[union-attr]
    ap = argparse.ArgumentParser(description="Hiệu chuẩn conformal để báo cáo, không bật")
    ap.add_argument("--scenario", default="S3-lu-mien-trung-2025-10")
    ap.add_argument(
        "--rows", type=Path, nargs="+", help="kết quả đã lưu của trình phát lại; cần --thresholds"
    )
    ap.add_argument("--thresholds", type=Path, help="tệp kết quả của lệnh hiệu chuẩn")
    ap.add_argument("--out", type=Path)
    args = ap.parse_args(argv)
    if (args.rows is None) != (args.thresholds is None):
        ap.error("--rows đi cùng --thresholds")
    if args.rows is None and is_held_out(ROOT / "data", args.scenario):
        print(f"{args.scenario} thuộc tập giữ riêng, không hiệu chuẩn ở đây.", file=sys.stderr)
        return 2
    if args.out and args.out.resolve().is_relative_to(ROOT / "data"):
        print("Không ghi vào data/: lõi điều phối có thể tự nạp ngưỡng.", file=sys.stderr)
        return 2
    try:
        body = applied(args.rows, args.thresholds) if args.rows else report(args.scenario)
    except KeyError as exc:
        print(f"Tệp --rows thiếu trường {exc}: phát lại bằng bản mã hiện tại.", file=sys.stderr)
        return 2
    except ValueError as exc:
        print(exc, file=sys.stderr)
        return 2
    text = json.dumps(body, ensure_ascii=False, indent=2)
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(text + "\n", encoding="utf-8", newline="\n")
    print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
