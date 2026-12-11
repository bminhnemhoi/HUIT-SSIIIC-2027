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
from cuunan.obs import pricing
from cuunan.obs.usage import counting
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
    try:
        prices = pricing.configure(s.llm_pricing_path)
    except (OSError, pricing.PriceTableError) as exc:
        print(f"Bảng giá {s.llm_pricing_path} không dùng được: {exc}", file=sys.stderr)
        return 2
    settings = s.model_copy(update={"llm_provider": LlmProvider(args.provider)})
    center = CommandCenter(settings)
    try:
        scenario = load_scenario(s.data_dir, args.scenario)
        with counting() as usage:  # F25 T024: đếm trong tiến trình, có cả khi truy vết tắt
            status = ReplayRunner(center).run_sync(scenario, args.limit)
    finally:
        center.tracing.shutdown()
    report = evaluate(center, scenario)
    report["replay_errors"] = status.errors
    report["llm_provider"] = center.llm_provider
    report["llm_cache_entries"] = len(center.cache)
    report["llm_usage"] = usage.table(prices.version if prices else None)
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
