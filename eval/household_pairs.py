"""Bộ gộp xử lý thế nào khi hai số khác nhau báo hai hộ gần nhau, hoặc báo cùng một hộ (F09, AC-F09-02).

    uv run --project backend python eval/household_pairs.py [--same-phone] [--reverse] [--list]

Mỗi cặp ở ``cases/cap-ho.yaml`` chạy trên một bàn trực trống, bằng quy tắc, không gọi mô hình: tin A, 25 phút sau là tin B. Ba kết
quả: ``gop`` (một sự vụ), ``co`` (hai sự vụ, có cờ "có thể trùng"), ``rieng`` (hai sự vụ, không cờ). Gộp nhầm hai hộ là lỗi nặng
nhất: một hộ biến khỏi hàng đợi. ``--same-phone`` cho hai tin cùng một số (tình nguyện viên báo hộ, luật R3), ``--reverse`` cho
tin B đến trước. Tập phát triển, nhãn đề xuất do AI, chưa rà: số in ra chỉ để so trước và sau khi sửa luật.
"""

from __future__ import annotations

import argparse
import io
import sys
from collections import Counter
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import yaml

_SRC = Path(__file__).resolve().parents[1] / "backend" / "src"
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

from cuunan import RULESET_VERSION  # noqa: E402
from cuunan.config import EPHEMERAL_STATE, LlmProvider, OperatingMode, get_settings  # noqa: E402
from cuunan.domain.enums import Channel  # noqa: E402
from cuunan.domain.models import ReportedLocation  # noqa: E402
from cuunan.service import CommandCenter  # noqa: E402

CASES = Path(__file__).resolve().parent / "cases" / "cap-ho.yaml"
OUTCOMES = ("gop", "co", "rieng")
PHONES = ("0900000401", "0900000402")
T0 = datetime(2025, 11, 19, 13, 0, tzinfo=UTC)


def make_center() -> CommandCenter:
    settings = get_settings().model_copy(
        update={**EPHEMERAL_STATE, "llm_provider": LlmProvider.NONE, "mode": OperatingMode.OFFLINE}
    )
    return CommandCenter(settings, use_configured_client=False)


def outcome(
    center: CommandCenter, case: dict[str, Any], *, same_phone: bool = False, reverse: bool = False
) -> tuple[str, list[str]]:
    """Kết quả của một cặp và các câu lý do (của lần gộp hoặc của cờ)."""
    center.store.incidents.clear()  # cặp trước không còn trên bàn; dựng lại cả trung tâm mỗi cặp thì chậm hơn nhiều
    found = []
    for i, side in enumerate("ba" if reverse else "ab"):
        pin = case.get(f"pin_{side}")
        found.append(
            center.ingest(
                case[f"text_{side}"],
                Channel.WEB,
                T0 + timedelta(minutes=25 * i),
                phone=PHONES[0 if same_phone else i],
                address=case.get(f"address_{side}"),
                reported_location=ReportedLocation(lat=pin[0], lon=pin[1], accuracy_m=12, source="pin")
                if pin
                else None,
            )
        )
    first, second = (r.incident_id for r in found)
    if first == second:
        return "gop", list(center._merge_reasons.get(found[1].msg_id, ()))
    flags = [f for f in center.incident(second).possible_duplicates if f.incident_id == first]
    return ("co", list(flags[0].reasons)) if flags else ("rieng", [])


def main(argv: list[str] | None = None) -> int:
    if isinstance(sys.stdout, io.TextIOWrapper):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description="Gộp đúng, gộp nhầm và cờ trên các cặp tin (F09)")
    ap.add_argument("--same-phone", action="store_true", help="hai tin gửi từ cùng một số")
    ap.add_argument("--reverse", action="store_true", help="tin B đến trước tin A")
    ap.add_argument("--list", action="store_true", help="in từng cặp cùng lý do")
    ap.add_argument("--cases", type=Path, default=CASES)
    args = ap.parse_args(argv)

    cases = yaml.safe_load(args.cases.read_text(encoding="utf-8"))
    table: Counter[tuple[str, str]] = Counter()
    kinds: Counter[tuple[str, str, str]] = Counter()
    lines = []
    center = make_center()
    for case in cases:
        gold, kind = case["vars"]["same_household"], case["description"].split()[2]
        got, why = outcome(center, case["vars"], same_phone=args.same_phone, reverse=args.reverse)
        table[gold, got] += 1
        kinds[gold, kind, got] += 1
        lines.append(f"{case['description']} -> {got}: {'; '.join(why)}")
    print(f"{RULESET_VERSION} · {'cùng một số' if args.same_phone else 'hai số'} · {len(cases)} cặp")
    print(f"{'nhãn':28}" + "".join(f"{name:>7}" for name in OUTCOMES))
    for gold, name in (("KHONG", "hai hộ khác nhau"), ("CO", "một hộ báo hai lần")):
        print(f"{name:28}" + "".join(f"{table[gold, got]:>7}" for got in OUTCOMES))
        for kind in dict.fromkeys(k for g, k, _ in kinds if g == gold):
            print(f"  {kind:26}" + "".join(f"{kinds[gold, kind, got]:>7}" for got in OUTCOMES))
    print(f"Gộp nhầm hai hộ: {table['KHONG', 'gop']}. Tập phát triển, nhãn đề xuất do AI, chưa rà.")
    if args.list:
        print("\n".join(lines))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
