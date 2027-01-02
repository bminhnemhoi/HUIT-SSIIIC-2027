"""``uv run cuunan-replay`` — chạy kịch bản qua toàn bộ pipeline và in chỉ số đánh giá.

Ví dụ:
    uv run cuunan-replay --scenario S1-dong-dak-lak-2025-11
    uv run cuunan-replay --provider ollama --warm-cache     # gọi Ollama, ghi bộ đệm cho demo offline
    uv run cuunan-replay --rows luot-s1.json                # ghi thêm từng tin (mã, mức) cho eval/metrics.py
    uv run cuunan-replay --provider none --report bao-cao.md  # diễn tập với thao tác do kịch bản máy bấm (F35)
"""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import shutil
import subprocess
import sys
import time
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from cuunan import RULESET_VERSION
from cuunan.config import EPHEMERAL_STATE, LlmProvider, get_settings
from cuunan.drills.scripted_operator import write_scripted_report
from cuunan.obs import pricing
from cuunan.obs.usage import counting
from cuunan.policy.engine import POLICY_VERSION
from cuunan.replay.evaluate import evaluate, message_rows
from cuunan.replay.frozen import FrozenMismatchError, is_held_out, require_frozen
from cuunan.replay.image_report import image_block, temporary_media
from cuunan.replay.runner import LATE_S, ReplayRunner
from cuunan.replay.scenario import list_scenarios, load_scenario, settings_for
from cuunan.service.center import CommandCenter

SCENARIO_FILES = ("scenario.json", "messages.jsonl", "labels.jsonl")


def _commit(root: Path) -> str | None:
    """Mã commit đang chạy, thêm ``-dirty`` khi có tệp theo dõi đã sửa; ``None`` khi không có git (bản đóng gói)."""
    git = shutil.which("git")
    if git is None:
        return None
    try:
        r = subprocess.run(  # noqa: S603  (tham số cố định, không có đầu vào của người dùng)
            [git, "describe", "--always", "--dirty", "--abbrev=12", "--exclude=*"],
            cwd=root,
            capture_output=True,
            text=True,
            timeout=10,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    return r.stdout.strip() or None if r.returncode == 0 else None


def _digests(data_dir: Path, scenario_id: str) -> dict[str, str]:
    """SHA-256 của các tệp kịch bản theo xuống dòng LF, để cùng một commit cho cùng băm trên Windows và Linux."""
    folder = data_dir / "scenarios" / scenario_id
    return {
        f"data/scenarios/{scenario_id}/{name}": hashlib.sha256(
            (folder / name).read_bytes().replace(b"\r\n", b"\n")
        ).hexdigest()
        for name in SCENARIO_FILES
        if (folder / name).exists()
    }


def _positive(text: str) -> float:
    value = float(text)
    if not value > 0:
        raise argparse.ArgumentTypeError("tốc độ phải lớn hơn 0")
    return value


def main(argv: list[str] | None = None) -> int:
    if isinstance(sys.stdout, io.TextIOWrapper):  # Windows: bảng mã mặc định không in được tiếng Việt
        sys.stdout.reconfigure(encoding="utf-8")
    s = get_settings()
    ap = argparse.ArgumentParser(prog="cuunan-replay", description="Phát lại kịch bản thảm họa và đo chỉ số")
    ap.add_argument("--scenario", default=s.scenario)
    ap.add_argument("--limit", type=int, default=None)
    ap.add_argument("--provider", choices=[p.value for p in LlmProvider], default=s.llm_provider.value)
    ap.add_argument(
        "--warm-cache",
        action="store_true",
        help="làm nóng bộ đệm cho demo offline: bắt buộc có --provider, mã thoát 1 nếu còn tin chưa có kết quả",
    )
    ap.add_argument(
        "--speed",
        type=_positive,
        default=None,
        help="phát theo nhịp kịch bản ở tốc độ này (ví dụ 600) và ghi độ trễ so với lịch vào bảng chỉ số (AC-F04-25);"
        " bỏ trống thì phát hết ngay, không đo độ trễ",
    )
    ap.add_argument("--queue", action="store_true", help="in hàng đợi sau khi chạy")
    ap.add_argument("--json", action="store_true", help="in kết quả dạng JSON")
    ap.add_argument(
        "--rows", type=Path, default=None, help="ghi kết quả kèm từng tin (mã, mức) cho eval/metrics.py"
    )
    ap.add_argument(
        "--report",
        type=Path,
        default=None,
        help="diễn tập với người thao tác do kịch bản máy bấm (mặc định phát ở 60 lần) rồi chỉ ghi báo cáo sau diễn"
        " tập ra tệp .md hoặc .json; thời gian trong đó là đầu vào của kịch bản, không phải số đo trên người",
    )
    args = ap.parse_args(argv)
    if args.report is not None and (args.rows or args.json or args.queue or args.warm_cache):
        ap.error("--report không đi cùng --rows, --json, --queue hay --warm-cache")

    if args.scenario not in list_scenarios(s.data_dir):
        print(f"Không thấy kịch bản '{args.scenario}'. Có: {list_scenarios(s.data_dir)}", file=sys.stderr)
        return 2
    if args.report is not None and is_held_out(s.data_dir, args.scenario):  # xét trước khi đọc tin
        print(f"Kịch bản {args.scenario} thuộc tập giữ riêng: không lập báo cáo diễn tập.", file=sys.stderr)
        return 2
    if args.warm_cache and args.provider == LlmProvider.NONE.value:
        print(
            "--warm-cache cần mô hình để có gì mà lưu: thêm --provider, ví dụ --provider ollama.",
            file=sys.stderr,
        )
        return 2
    try:
        prices = pricing.configure(s.llm_pricing_path)  # F25 T012: bảng giá có ngày
    except (OSError, pricing.PriceTableError) as exc:
        print(f"Bảng giá {s.llm_pricing_path} không dùng được: {exc}", file=sys.stderr)
        return 2
    # Kịch bản phát lại là dữ liệu tổng hợp: được gọi mô hình nước ngoài nếu chọn (F07 AC-F07-15)
    scenario = load_scenario(s.data_dir, args.scenario)
    try:
        require_frozen(s.data_dir, scenario)  # F04 T033: dừng trước khi phát, không để lộ con số nào
    except FrozenMismatchError as exc:
        print(exc, file=sys.stderr)
        return 2
    settings = settings_for(s, scenario).model_copy(
        update={
            "llm_provider": LlmProvider(args.provider),
            "cloud_llm_synthetic_only": True,
            **(EPHEMERAL_STATE if s.store_backend == "sqlite" else {}),
        }
    )
    settings = temporary_media(settings, scenario)
    center = CommandCenter(settings)
    if args.report is not None:
        return write_scripted_report(
            center, scenario, args.report, speed=args.speed or 60.0, limit=args.limit
        )
    runner = ReplayRunner(center)
    started, t0 = datetime.now(UTC), time.perf_counter()
    try:
        with counting() as usage:  # F25 T024: đếm trong tiến trình, có cả khi truy vết tắt
            if args.speed is None:
                status = runner.run_sync(scenario, args.limit)
            else:
                runner.start(scenario, speed=args.speed, limit=args.limit)
                runner.wait()
                status = runner.status
    finally:
        center.tracing.shutdown()
    duration_s = time.perf_counter() - t0
    report = evaluate(center, scenario, arrivals=runner.arrivals)  # mức chấm lúc tin đến (F04 T025)
    report["replay_errors"] = status.errors
    report.update(image_block(center, scenario, runner.arrivals, limit=args.limit))  # F21 AC-F21-18
    # Chỉ lượt phát theo nhịp mới có lịch để so; lượt phát ngay không ghi số 0 như thể đã đo.
    if args.speed is not None:
        report["replay_lag"] = {
            "speed": args.speed,
            "max_lag_s": status.max_lag_s,
            "late_count": status.late_count,
            "late_threshold_s": LATE_S,  # [Mục tiêu] của AC-F04-25
        }
    report["llm_provider"] = center.llm_provider
    report["llm_cache_entries"] = len(center.cache)
    report["llm_usage"] = usage.table(prices.version if prices else None)
    if args.rows is not None:
        run: dict[str, Any] = {
            "started_at": started.isoformat(timespec="seconds"),
            "finished_at": datetime.now(UTC).isoformat(timespec="seconds"),
            "duration_s": round(duration_s, 3),
            "git_commit": _commit(s.data_dir),
            "ruleset_version": RULESET_VERSION,
            "policy_version": POLICY_VERSION,
            "model_versions": sorted({e.model_version for e in center.ledger if e.model_version}),
            "requested_provider": args.provider,
            "second_reader": settings.second_reader,
            "mode": settings.mode.value,
            "limit": args.limit,
            "files": _digests(s.data_dir, args.scenario),
        }
        payload = {**report, "run": run, "rows": message_rows(center, scenario, runner.arrivals)}
        args.rows.parent.mkdir(parents=True, exist_ok=True)
        args.rows.write_text(json.dumps(payload, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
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
    if args.warm_cache:
        missing = report.get("extraction_sources", {}).get("rules", 0)
        if missing:
            print(
                f"Bộ đệm chưa đủ: {missing}/{report['messages']} tin không có kết quả của mô hình"
                f" (demo offline sẽ dùng bộ quy tắc cho các tin này). Tệp: {settings.llm_cache_path}",
                file=sys.stderr,
            )
            return 1
    return 1 if status.errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
