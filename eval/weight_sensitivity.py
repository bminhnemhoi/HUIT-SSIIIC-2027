"""Đổi từng trọng số xếp mức thì bao nhiêu sự vụ đổi mức (F11 T031, AC-F11-14, research.md R-10).

    backend/.venv/Scripts/python.exe eval/weight_sensitivity.py --scenario S3-lu-mien-trung-2025-10

Phát lại hết kịch bản ở OFFLINE, chỉ quy tắc, rồi chấm lại mọi sự vụ tại giờ của tin cuối với từng bộ trọng số
(``cuunan.triage.sensitivity``). Từ chối tập giữ riêng: xem độ nhạy trên tập đó là dùng nó để chọn ngưỡng.

Mã thoát: 0 khi không sự vụ nào mất P1, 1 khi có, 2 khi kịch bản thuộc tập giữ riêng hoặc lượt phát lại có lỗi.
"""

from __future__ import annotations

import argparse
import sys
import tempfile
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for entry in (str(ROOT), str(ROOT / "backend" / "src")):
    if entry not in sys.path:
        sys.path.insert(0, entry)

from cuunan import RULESET_VERSION  # noqa: E402
from cuunan.config import EPHEMERAL_STATE, LlmProvider, OperatingMode, Settings  # noqa: E402
from cuunan.replay.cli import _commit  # noqa: E402
from cuunan.replay.frozen import is_held_out  # noqa: E402
from cuunan.replay.runner import ReplayRunner  # noqa: E402
from cuunan.replay.scenario import Scenario, load_scenario, settings_for  # noqa: E402
from cuunan.service.center import CommandCenter  # noqa: E402
from cuunan.triage.sensitivity import (  # noqa: E402
    SensitivityReport,
    format_sensitivity_table,
    run_sensitivity,
)


def play(scenario_id: str, limit: int | None = None) -> tuple[Scenario, Settings, CommandCenter]:
    """Phát hết một kịch bản phát triển ở OFFLINE, chỉ quy tắc, trạng thái tạm."""
    scenario = load_scenario(ROOT / "data", scenario_id)
    with tempfile.TemporaryDirectory(prefix="do-nhay-") as tmp:
        base = Settings(_env_file=None, mode=OperatingMode.OFFLINE, llm_provider=LlmProvider.NONE)
        settings = settings_for(base, scenario).model_copy(
            update={**EPHEMERAL_STATE, "state_dir": Path(tmp), "llm_cache_path": Path(tmp) / "llm-cache.json"}
        )
        center = CommandCenter(settings, use_configured_client=False)
        if errors := ReplayRunner(center).run_sync(scenario, limit).errors:
            raise RuntimeError(f"lượt phát lại có lỗi: {errors[:3]}")
    return scenario, settings, center


def measure(scenario_id: str, limit: int | None = None) -> SensitivityReport:
    scenario, settings, center = play(scenario_id, limit)
    return run_sensitivity(
        [i for i in center.store.incidents.values() if i.triage],
        now=max(map(scenario.at, scenario.messages)),
        abstain_below_confidence=settings.abstain_below_extraction_confidence,
        theta1=settings.triage_theta1,
        theta2=settings.triage_theta2,
    )


def main(argv: list[str] | None = None) -> int:
    sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[union-attr]
    ap = argparse.ArgumentParser(description="Độ nhạy của mức ưu tiên theo trọng số")
    ap.add_argument("--scenario", default="S3-lu-mien-trung-2025-10")
    args = ap.parse_args(argv)
    if is_held_out(ROOT / "data", args.scenario):
        print(f"{args.scenario} thuộc tập giữ riêng, không chạy độ nhạy ở đây.", file=sys.stderr)
        return 2
    report = measure(args.scenario)
    levels = sorted(Counter(p.value for p in report.baseline_priorities).items())
    print(
        f"{args.scenario}, {RULESET_VERSION}, mã {_commit(ROOT)}: {report.total_incidents} sự vụ, {dict(levels)}\n"
    )
    print(format_sensitivity_table(report))
    return int(any(r.p1_lost for r in report.rows))


if __name__ == "__main__":
    raise SystemExit(main())
