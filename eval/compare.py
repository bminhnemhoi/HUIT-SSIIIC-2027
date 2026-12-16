"""Bảng so hệ thống với các đường cơ sở và các biến thể cắt bỏ (F24 T041, T044; AC-F24-22, AC-F24-23).

Mọi cột dùng cùng định nghĩa chỉ số, cùng các vòng lấy mẫu lại và cùng hạt giống của ``eval/metrics.py``. Chênh lệch
được lấy mẫu lại THEO CẶP trên cùng sự vụ, nên khoảng tin cậy là của chênh lệch, không phải của hai số rời.

Chạy ở gốc repo, bằng venv của backend:
  python eval/compare.py --mode kham-pha --replay luot-s1.json --out eval/results/<mã lượt>
  thêm --llm để chạy đường cơ sở B4 (Ollama trên máy này); thêm --model-replay <tệp> để so "có mô hình" với "chỉ quy tắc"

Tập nào chưa đủ điều kiện ``ket-qua`` thì bảng mang nhãn ``kham-pha``; điều kiện giống hệt script chỉ số.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Callable, Iterable, Mapping
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
for _p in (str(ROOT), str(ROOT / "backend" / "src")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from cuunan.config import get_settings  # noqa: E402
from cuunan.replay.scenario import Scenario, load_scenario  # noqa: E402

from eval.ablations import VARIANTS, Outcome, run_variant  # noqa: E402
from eval.baselines import BASELINES, Baseline, BaselineUnavailableError  # noqa: E402
from eval.metrics import (  # noqa: E402
    METRICS,
    NOT_MEASURED,
    ROUNDS,
    MetricsRefusedError,
    Row,
    Table,
    _interval,
    _num,
    _r,
    check_inputs,
    compare,
    compute,
    percentile,
    resamples,
)
from eval.run_summary import build_summary  # noqa: E402

NOT_APPLICABLE = "không áp dụng"
LEVEL_METRICS = frozenset(
    {
        "incident_p1_recall",
        "p1_under_triage_rate",
        "p1_to_human_rate",
        "priority_macro_f1",
        "p1_precision",
        "abstained_rate",
        "accepted_error_rate",
    }
)
MERGE_METRICS = frozenset({"dedup_pairwise_precision", "dedup_pairwise_recall", "dedup_pairwise_f1"})
# Đường cơ sở không có cờ nghi ngờ và không đo thời gian: ghi "không áp dụng" thay vì 0, kẻo 0 đọc thành điểm mạnh
SYSTEM_ONLY = frozenset({"true_case_downgraded_as_fake", "time_to_triage_s_median", "time_to_triage_s_p90"})
WITHIN_MIN = 60


def baseline_column(
    b: Baseline, scenario: Scenario, *, seed: int, rounds: int, use_model: bool
) -> dict[str, Any]:
    """Một cột của bảng: số đo, hoặc lý do không chạy được."""
    column: dict[str, Any] = {"key": b.key, "label_vi": b.label_vi}
    if b.needs_model and not use_model:
        return {**column, "reason": "không chạy ở lượt này (cần --llm và Ollama trên máy)"}
    try:
        rows = b.run(scenario)
    except BaselineUnavailableError as exc:
        return {**column, "reason": str(exc)}
    metrics = compute(Table(Row.read(r) for r in rows), seed=seed, rounds=rounds)
    skipped = (
        SYSTEM_ONLY
        | (frozenset() if b.ranks else LEVEL_METRICS)
        | (frozenset() if b.merges else MERGE_METRICS)
    )
    for name in skipped:
        metrics[name] = {**metrics[name], "value": NOT_APPLICABLE, "ci_low": None, "ci_high": None}
    return {
        **column,
        "metrics": metrics,
        "unranked": sum(1 for r in rows if r["level"] is None) if b.ranks else None,
    }


Plan = Mapping[str, Mapping[str, Any]]


def _p1(plan: Plan) -> list[tuple[str, float | None]]:
    return [(k, v["eta_minutes"]) for k, v in plan.items() if v["level"] == "P1"]


def _served(etas: list[float | None]) -> float | None:
    return sum(1 for e in etas if e is not None) / len(etas) if etas else None


def _within(etas: list[float | None]) -> float | None:
    return sum(1 for e in etas if e is not None and e <= WITHIN_MIN) / len(etas) if etas else None


def _median(etas: list[float | None]) -> float | None:
    got = sorted(e for e in etas if e is not None)
    return percentile(got, 0.5) if got else None


DISPATCH: tuple[tuple[str, str, str, Callable[[list[float | None]], float | None]], ...] = (
    ("p1_served_rate", "Sự vụ P1 được giao đội", "tỷ lệ", _served),
    ("p1_within_60_min", f"Sự vụ P1 có đội tới trong {WITHIN_MIN} phút theo phương án", "tỷ lệ", _within),
    ("p1_eta_median_min", "Phút tới nơi, trung vị, trong số P1 được giao", "phút", _median),
)


def dispatch_delta(full: Plan, other: Plan, *, seed: int, rounds: int) -> dict[str, dict[str, Any]]:
    """Chênh lệch của phương án điều động, theo cặp trên cùng các sự vụ P1 đang chờ đội."""
    a, b = dict(_p1(full)), dict(_p1(other))
    keys = sorted(a)
    if keys != sorted(b) or not keys:
        raise ValueError("hai phương án không cùng tập sự vụ P1 chờ đội")
    draws = [[k for k, n in w.items() for _ in range(n)] for w in resamples(keys, seed, rounds)]
    out: dict[str, dict[str, Any]] = {}
    for name, label, unit, of in DISPATCH:
        x, y = of([a[k] for k in keys]), of([b[k] for k in keys])
        if x is None or y is None:
            continue
        diffs = [
            q - p
            for d in draws
            if (p := of([a[k] for k in d])) is not None and (q := of([b[k] for k in d])) is not None
        ]
        low, high = _interval(y - x, diffs)
        out[name] = {
            "label_vi": label,
            "unit": unit,
            "n": len(keys),
            "full": _r(x),
            "other": _r(y),
            "delta": _r(y - x),
            "ci_low": _r(low),
            "ci_high": _r(high),
        }
    return out


def level_delta(full: Table, other: Table, *, seed: int, rounds: int) -> dict[str, dict[str, Any]]:
    delta = compare(full, other, seed=seed, rounds=rounds)
    out: dict[str, dict[str, Any]] = {}
    for m in METRICS:
        if m.name in delta:
            x, n = m.of(full, full.ones)
            y, _ = m.of(other, other.ones)
            out[m.name] = {"label_vi": m.label_vi, "n": n, "full": _r(x), "other": _r(y), **delta[m.name]}
    return out


def _table(rows: Iterable[Mapping[str, Any]]) -> Table:
    return Table(Row.read(r) for r in rows)


def build_comparison(
    replay: Mapping[str, Any],
    scenario: Scenario,
    *,
    mode: str = "kham-pha",
    seed: int = 2026,
    rounds: int = ROUNDS,
    use_model: bool = False,
    model_replay: Mapping[str, Any] | None = None,
    variants: bool = True,
) -> dict[str, Any]:
    files = check_inputs(replay, mode)
    system = _table(replay["rows"])
    columns: list[dict[str, Any]] = [
        {"key": "he-thong", "label_vi": "Hệ thống", "metrics": compute(system, seed=seed, rounds=rounds)}
    ]
    columns += [
        baseline_column(b, scenario, seed=seed, rounds=rounds, use_model=use_model) for b in BASELINES
    ]
    ablations: list[dict[str, Any]] = []
    if model_replay is None:
        ablations.append(
            {
                "key": "co-mo-hinh",
                "label_vi": "Có mô hình cục bộ so với chỉ quy tắc",
                "reason": "không có lượt phát lại bằng mô hình (--model-replay)",
            }
        )
    else:
        if model_replay.get("scenario") != replay.get("scenario"):
            raise ValueError("lượt có mô hình chạy trên kịch bản khác")
        ablations.append(
            {
                "key": "co-mo-hinh",
                "label_vi": "Có mô hình cục bộ so với chỉ quy tắc",
                "by_source": model_replay.get("extraction_sources"),
                "delta": level_delta(system, _table(model_replay["rows"]), seed=seed, rounds=rounds),
            }
        )
    full: Outcome | None = run_variant(scenario) if variants else None
    for v in VARIANTS:
        entry: dict[str, Any] = {"key": v.key, "label_vi": v.label_vi}
        if v.reason is not None or full is None:
            ablations.append({**entry, "reason": v.reason or "không chạy ở lượt này"})
            continue
        other = run_variant(scenario, v.change)
        if v.compares == "dieu-dong":
            entry["delta"] = dispatch_delta(full.dispatch, other.dispatch, seed=seed, rounds=rounds)
        else:
            entry["delta"] = level_delta(_table(full.rows), _table(other.rows), seed=seed, rounds=rounds)
        ablations.append(entry)
    return {
        "mode": mode,
        "scenario": replay.get("scenario"),
        "summary": build_summary(
            dataset_role=replay.get("dataset_role"),
            run={**dict(replay.get("run") or {}), "files": files},
            counts={"total": len(system.rows)},
            by_source=replay.get("extraction_sources"),
            label_review_status=replay.get("label_review_status"),
            seed=seed,
        ),
        "bootstrap": {"rounds": rounds, "seed": seed},
        "columns": columns,
        "ablations": ablations,
    }


def _cell(e: Mapping[str, Any]) -> str:
    if e["value"] in (NOT_APPLICABLE, NOT_MEASURED):
        return str(e["value"])
    return (
        f"{_num(e['value'], e['unit'])} ({_num(e['ci_low'], e['unit'])} đến {_num(e['ci_high'], e['unit'])})"
    )


def _signed(x: float, unit: str) -> str:
    text = _num(abs(x), unit).replace("%", " điểm %")
    return f"{'−' if x < 0 else '+'}{text}" if x else text


def render_markdown(c: Mapping[str, Any]) -> str:
    s = c["summary"]
    lines = [f"# So sánh: {c['scenario']}", ""]
    if c["mode"] != "ket-qua":
        lines += ["**Chế độ `kham-pha`: số để gỡ lỗi, không phải kết quả.**", ""]
    if s["warning_vi"]:
        lines += [f"**{s['warning_vi']}.**", ""]
    ran = [x for x in c["columns"] if "metrics" in x]
    lines += [
        f"{s['counts']['total']} tin, mã `{s['git_commit']}`. Trong ngoặc là khoảng tin cậy bootstrap 95% theo sự vụ.",
        "",
        "## Hệ thống và các đường cơ sở",
        "",
        "| Chỉ số | " + " | ".join(x["label_vi"] for x in ran) + " |",
        "|---" * (len(ran) + 1) + "|",
    ]
    for m in METRICS:
        cells = [x["metrics"][m.name] for x in ran]
        if all(e["value"] in (NOT_APPLICABLE, NOT_MEASURED) for e in cells):
            continue
        lines.append(f"| {m.label_vi} (`{m.name}`) | " + " | ".join(_cell(e) for e in cells) + " |")
    lines += [
        f"\nMô hình trả lời hỏng ở {x['unranked']} tin của {x['label_vi']}." for x in ran if x.get("unranked")
    ]
    missing = [x for x in c["columns"] if "reason" in x]
    if missing:
        lines += ["", "Chưa chạy được:", ""] + [f"- {x['label_vi']}: {x['reason']}." for x in missing]
    lines += ["", "## Cắt bỏ", ""]
    for a in c["ablations"]:
        lines += [f"### {a['label_vi']}", ""]
        if "reason" in a:
            lines += [f"Không có số: {a['reason']}.", ""]
            continue
        lines += [
            "| Chỉ số | n | Đầy đủ | Biến thể | Chênh lệch | Khoảng tin cậy 95% của chênh lệch |",
            "|---|---|---|---|---|---|",
        ]
        for name, d in a["delta"].items():
            lines.append(
                f"| {d['label_vi']} (`{name}`) | {d['n']} | {_num(d['full'], d['unit'])} | {_num(d['other'], d['unit'])} "
                f"| {_signed(d['delta'], d['unit'])} | {_signed(d['ci_low'], d['unit'])} đến "
                f"{_signed(d['ci_high'], d['unit'])} |"
            )
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[union-attr]
        sys.stderr.reconfigure(encoding="utf-8")  # type: ignore[union-attr]
    ap = argparse.ArgumentParser(description="So hệ thống với đường cơ sở và biến thể cắt bỏ (F24)")
    ap.add_argument("--mode", choices=["ket-qua", "kham-pha"], required=True)
    ap.add_argument(
        "--replay", type=Path, required=True, help="tệp do cuunan-replay --rows ghi (chỉ quy tắc)"
    )
    ap.add_argument("--model-replay", type=Path, default=None, help="tệp --rows của lượt có mô hình")
    ap.add_argument("--llm", action="store_true", help="chạy đường cơ sở B4 bằng Ollama trên máy này")
    ap.add_argument("--seed", type=int, default=2026)
    ap.add_argument("--rounds", type=int, default=ROUNDS)
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args(argv)
    replay = json.loads(args.replay.read_text(encoding="utf-8"))
    other = json.loads(args.model_replay.read_text(encoding="utf-8")) if args.model_replay else None
    scenario = load_scenario(get_settings().data_dir, replay["scenario"])
    try:
        result = build_comparison(
            replay,
            scenario,
            mode=args.mode,
            seed=args.seed,
            rounds=args.rounds,
            use_model=args.llm,
            model_replay=other,
        )
    except MetricsRefusedError as exc:
        print(f"TỪ CHỐI: {exc}", file=sys.stderr)
        return 2
    args.out.mkdir(parents=True, exist_ok=True)
    body = json.dumps(result, ensure_ascii=False, indent=2) + "\n"
    (args.out / "so-sanh.json").write_text(body, encoding="utf-8", newline="\n")
    text = render_markdown(result)
    (args.out / "so-sanh.md").write_text(text, encoding="utf-8", newline="\n")
    print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
