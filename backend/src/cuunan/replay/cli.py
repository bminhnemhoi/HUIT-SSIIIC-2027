"""``uv run cuunan-replay`` — chạy kịch bản qua toàn bộ pipeline và in chỉ số đánh giá.

Ví dụ:
    uv run cuunan-replay --scenario S1-dong-dak-lak-2025-11
    uv run cuunan-replay --provider ollama --warm-cache     # gọi Ollama, ghi bộ đệm cho demo offline
"""

from __future__ import annotations

import argparse
import io
import json
import sys

from cuunan.config import LlmProvider, get_settings
from cuunan.replay.evaluate import evaluate
from cuunan.replay.runner import ReplayRunner
from cuunan.replay.scenario import list_scenarios, load_scenario
from cuunan.service.center import CommandCenter


def main(argv: list[str] | None = None) -> int:
    if isinstance(sys.stdout, io.TextIOWrapper):  # Windows: bảng mã mặc định không in được tiếng Việt
        sys.stdout.reconfigure(encoding="utf-8")
    s = get_settings()
    ap = argparse.ArgumentParser(prog="cuunan-replay", description="Phát lại kịch bản thảm họa và đo chỉ số")
    ap.add_argument("--scenario", default=s.scenario)
    ap.add_argument("--limit", type=int, default=None)
    ap.add_argument("--provider", choices=[p.value for p in LlmProvider], default=s.llm_provider.value)
    ap.add_argument("--warm-cache", action="store_true", help="gọi LLM thật và lưu bộ đệm cho demo offline")
    ap.add_argument("--queue", action="store_true", help="in hàng đợi sau khi chạy")
    ap.add_argument("--json", action="store_true", help="in kết quả dạng JSON")
    args = ap.parse_args(argv)

    if args.scenario not in list_scenarios(s.data_dir):
        print(f"Không thấy kịch bản '{args.scenario}'. Có: {list_scenarios(s.data_dir)}", file=sys.stderr)
        return 2
    # Kịch bản phát lại là dữ liệu tổng hợp: được gọi mô hình nước ngoài nếu chọn (F07 AC-F07-15)
    settings = s.model_copy(
        update={"llm_provider": LlmProvider(args.provider), "cloud_llm_synthetic_only": True}
    )
    center = CommandCenter(settings)
    scenario = load_scenario(s.data_dir, args.scenario)
    runner = ReplayRunner(center)
    status = runner.run_sync(scenario, args.limit)
    report = evaluate(center, scenario, arrivals=runner.arrivals)  # mức chấm lúc tin đến (F04 T025)
    report["replay_errors"] = status.errors
    report["llm_provider"] = center.llm_provider
    report["llm_cache_entries"] = len(center.cache)
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(f"Kịch bản {scenario.scenario_id}: {status.sent} tin, LLM={center.llm_provider}")
        for k, v in report.items():
            print(f"  {k:28} {v}")
    if args.queue:
        for row in center.queue():
            loc = row["location"]
            print(
                f"{row['priority'] or '-':16} {row['state']:11} U={row['urgency'] or 0:5.1f} "
                f"{(loc['commune'] or '?'):22} {row['reports']} tin  {row['ticket_code']}"
            )
    return 1 if status.errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
