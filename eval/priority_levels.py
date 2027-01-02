"""Bảng nhầm lẫn giữa các mức trên bộ tin ngắn ``cases/phan-biet-muc.yaml`` (F11), đường quy tắc.

    uv run --project backend python eval/priority_levels.py [--no-pin] [--list]

Mỗi tin chạy trong một trung tâm mới và kèm một ghim trong địa bàn, như người dân gửi vị trí trên biểu mẫu web: tin không
có nơi dùng được luôn chờ người trực, và luật đó sẽ che mức cần đo. ``--no-pin`` chạy đúng chữ của tin, không có ghim.
``--list`` in các tin lệch mức. Tập phát triển, nhãn do AI gán: số in ra chỉ để so trước và sau khi sửa luật.
"""

from __future__ import annotations

import argparse
import io
import sys
from collections import Counter
from pathlib import Path

import yaml

_SRC = Path(__file__).resolve().parents[1] / "backend" / "src"
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

from cuunan import RULESET_VERSION  # noqa: E402
from cuunan.config import EPHEMERAL_STATE, LlmProvider, get_settings  # noqa: E402
from cuunan.domain.enums import Channel  # noqa: E402
from cuunan.domain.models import ReportedLocation  # noqa: E402
from cuunan.service import CommandCenter  # noqa: E402
from cuunan.triage.scoring import TRIAGE_MODEL_VERSION  # noqa: E402

CASES = Path(__file__).resolve().parent / "cases" / "phan-biet-muc.yaml"
LEVELS = ("P1", "P2", "P3", "CHO_NGUOI_DUYET")
PIN = ReportedLocation(lat=12.9126, lon=109.1230, accuracy_m=15, source="pin")  # thuộc địa bàn trực mặc định


def level(text: str, *, pin: bool = True) -> str:
    settings = get_settings().model_copy(update={**EPHEMERAL_STATE, "llm_provider": LlmProvider.NONE})
    center = CommandCenter(settings, use_configured_client=False)
    result = center.ingest(text, Channel.WEB, reported_location=PIN if pin else None)
    decision = center.incident(result.incident_id).triage
    return decision.category.value if decision else "-"


def main(argv: list[str] | None = None) -> int:
    if isinstance(sys.stdout, io.TextIOWrapper):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description="Bảng nhầm lẫn giữa các mức trên 120 tin ngắn (F11)")
    ap.add_argument("--no-pin", action="store_true", help="chạy đúng chữ của tin, không kèm ghim")
    ap.add_argument("--list", action="store_true", help="in các tin lệch mức")
    args = ap.parse_args(argv)

    cases = yaml.safe_load(CASES.read_text(encoding="utf-8"))
    table: Counter[tuple[str, str]] = Counter()
    wrong = []
    for case in cases:
        gold, got = case["vars"]["expect_priority"], level(case["vars"]["text"], pin=not args.no_pin)
        table[gold, got] += 1
        if gold != got:
            wrong.append(f"{case['description']} -> {got}: {case['vars']['text']}")
    print(f"{RULESET_VERSION} · {TRIAGE_MODEL_VERSION} · {'không ghim' if args.no_pin else 'có ghim'}")
    print("nhãn \\ máy  " + "  ".join(f"{name:>4}" for name in ("P1", "P2", "P3", "chờ")))
    for gold in LEVELS[:3]:
        print(f"{gold:10}  " + "  ".join(f"{table[gold, got]:>4}" for got in LEVELS))
    right = sum(table[name, name] for name in LEVELS[:3])
    print(f"Đúng mức: {right}/{len(cases)}. Tập phát triển, nhãn do AI gán, chưa rà.")
    if args.list:
        print("\n".join(wrong))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
