"""So bộ giải theo giờ tới nơi với bộ giải trước đó, trên cùng tuyến tránh ngập (F14, research.md quyết định 6).

    cd backend
    uv run python ../eval/arrival_compare.py --scenarios ../eval/routing/kich-ban-duong-ngap.yaml
    uv run python ../eval/arrival_compare.py --timing 5

Cách đo và số chính chốt trước khi có số, ở ``specs/014-dispatch-proposal/research.md``. Bộ giải cũ được lấy thẳng từ git ở
``--old`` (mặc định b6561bab), chạy trong cùng tiến trình với bộ giải mới. Mọi phương án được đo bằng
``routing_compare.measure``. Dữ liệu tổng hợp.
"""

from __future__ import annotations

import argparse
import io
import statistics
import subprocess
import sys
import time
import types
from collections import Counter
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field, replace
from datetime import datetime
from pathlib import Path
from typing import Any

from cuunan.dispatch import plan_dispatch
from cuunan.dispatch.flood import FloodRouting, prefetch_routes
from cuunan.dispatch.skills import SkillTable, load_skill_table
from cuunan.replay import routing_compare as rc
from cuunan.replay.cli import _commit
from cuunan.replay.road_graph import RoadGraphRouter

ROOT = Path(__file__).resolve().parents[1]
OLD = "b6561bab"
SOLVES = 5  # số lần giải lại; bộ giải cũ có thể đổi phương án giữa các lần
SLOWER_MIN = 0.5
Planner = Callable[..., Any]
WAYS = ("cu", "moi", "gan")
WAY_VI = {"cu": "Bộ giải cũ", "moi": "Bộ giải mới", "gan": "Đội gần nhất"}


@dataclass
class SceneTimes:
    """Phút có trần của từng sự vụ theo từng cách; bộ giải cũ là trung bình của ``SOLVES`` lần giải."""

    code: str
    level: dict[str, str]
    minutes: dict[str, dict[str, float]]
    status: dict[str, Counter[str]]  # "P1 toi_noi" → số sự vụ (bộ giải cũ: lần giải thứ nhất)
    told: dict[str, dict[str, str]]
    worst: dict[str, float]  # phút lâu nhất qua mọi lần giải của bộ giải cũ và mới
    changed: dict[str, bool] = field(default_factory=dict)  # giải lại mà đổi phương án
    seconds: dict[str, list[float]] = field(default_factory=dict)


def old_planner(rev: str) -> Planner:
    source = subprocess.run(
        ["git", "show", f"{rev}:backend/src/cuunan/dispatch/solver.py"],
        cwd=ROOT,
        capture_output=True,
        check=True,
    ).stdout.decode("utf-8")
    module = types.ModuleType("bo_giai_cu")
    sys.modules[module.__name__] = module
    exec(compile(source, f"solver@{rev}", "exec"), module.__dict__)
    return module.plan_dispatch


def _orders(plan: Any) -> rc.Orders:
    orders: rc.Orders = {}
    for a in sorted(plan.assignments, key=lambda a: a.eta_minutes):
        orders.setdefault(a.team_id, []).append(a.incident_id)
    return orders


def _capped(o: rc.Outcome) -> float:
    return min(o.minutes, rc.CAP_MIN) if o.status == "toi_noi" and o.minutes is not None else rc.CAP_MIN


def compare(
    scene: rc.Scene, router: RoadGraphRouter, skills: SkillTable | None, old: Planner, solves: int = SOLVES
) -> SceneTimes:
    wet = prefetch_routes(router, scene.layer, scene.teams, scene.incidents)
    if wet is None or wet.fallback_pairs:
        raise RuntimeError(f"{scene.code}: bộ định tuyến không trả lời đủ, không đo được")
    level = {i.incident_id: i.triage.category.value for i in scene.incidents if i.triage}
    lost = {
        i.incident_id
        for i in scene.incidents
        if all(rc._arrival(t, i, skills, wet) is None for t in scene.teams)
    }
    seen = {iid: v for iid, v in level.items() if iid not in lost}
    runs: dict[str, list[dict[str, rc.Outcome]]] = {
        "gan": [rc.measure(scene, rc.nearest_team(scene, skills, wet), wet)],
        "cu": [],
        "moi": [],
    }
    plans: dict[str, list[rc.Orders]] = {"cu": [], "moi": []}
    seconds: dict[str, list[float]] = {"cu": [], "moi": []}
    for _ in range(solves):
        for way, planner in (("cu", old), ("moi", plan_dispatch)):
            orders, took = _solve(planner, scene, skills, wet)
            plans[way].append(orders)
            seconds[way].append(took)
            runs[way].append(rc.measure(scene, orders, wet))
    return SceneTimes(
        code=scene.code,
        level=seen,
        minutes={
            way: {iid: statistics.fmean(_capped(r[iid]) for r in results) for iid in seen}
            for way, results in runs.items()
        },
        status={
            way: Counter(f"{level[iid]} {o.status}" for iid, o in results[0].items())
            for way, results in runs.items()
        },
        told={way: {iid: rc._told(o) for iid, o in results[0].items()} for way, results in runs.items()},
        worst={iid: max(_capped(r[iid]) for way in plans for r in runs[way]) for iid in seen},
        changed={way: any(o != got[0] for o in got) for way, got in plans.items()},
        seconds=seconds,
    )


def compare_all(
    suite: rc.Suite, router: RoadGraphRouter, skills: SkillTable | None, old: Planner
) -> list[SceneTimes]:
    compare(suite.scenes[0], router, skills, old, solves=1)  # lần gọi đầu gánh việc nạp thư viện: không tính
    return [compare(s, router, skills, old) for s in suite.scenes]


def _solve(planner: Planner, scene: rc.Scene, skills: SkillTable | None, wet: FloodRouting):
    begin = time.perf_counter()
    plan = planner(scene.incidents, scene.teams, rc.NOW, skills=skills, flood=wet)
    return _orders(plan), time.perf_counter() - begin


def _values(rows: Sequence[SceneTimes], way: str, level: str) -> list[float]:
    return [m for r in rows for iid, m in r.minutes[way].items() if level in ("", r.level[iid])]


def difference(rows: Sequence[SceneTimes], stat, first: str, second: str, level: str) -> tuple[float, ...]:
    """``second`` trừ ``first``, và khoảng tin cậy 95% lấy mẫu lại theo kịch bản (như ``routing_compare.difference``)."""
    import random

    rng = random.Random(rc.SEED)

    def gap(sample: Sequence[SceneTimes]) -> float:
        return stat(_values(sample, second, level)) - stat(_values(sample, first, level))

    draws = []
    while len(draws) < rc.RESAMPLES:
        sample = [rows[int(rng.random() * len(rows))] for _ in rows]
        if _values(sample, first, level):
            draws.append(gap(sample))
    return gap(rows), rc.quantile(draws, 0.025), rc.quantile(draws, 0.975)


def _reached_twice(r: SceneTimes) -> SceneTimes:
    """Chỉ giữ sự vụ tới tận nơi ở mọi lần giải của cả hai bộ giải."""
    kept = {
        way: {
            iid: m
            for iid, m in by_id.items()
            if max(r.minutes["cu"][iid], r.minutes["moi"][iid], r.worst[iid]) < rc.CAP_MIN
        }
        for way, by_id in r.minutes.items()
    }
    return replace(r, minutes=kept)


def _p95(xs: Sequence[float]) -> float:
    return rc.quantile(xs, 0.95)


def _moved(rows: Sequence[SceneTimes], first: str, second: str) -> list[tuple[float, str, str, SceneTimes]]:
    """Sự vụ tới lệch quá nửa phút: (số phút chậm hơn, mã, mức, kịch bản), chậm nhất trước."""
    out = [
        (r.minutes[second][iid] - m, iid, r.level[iid], r)
        for r in rows
        for iid, m in r.minutes[first].items()
        if abs(r.minutes[second][iid] - m) > SLOWER_MIN
    ]
    return sorted(out, key=lambda x: (-x[0], x[1]))


def render(suite: rc.Suite, rows: Sequence[SceneTimes], *, stamp: str, command: str, old: str) -> str:
    label = f"[Đã đo: {stamp}, dữ liệu tổng hợp, kịch bản {suite.version}]"
    num = rc._num
    drawn = [r for r in rows if not r.code.startswith("T")]
    lines = [
        "# Bộ giải theo giờ tới nơi so với bộ giải trước đó",
        "",
        "> **Dữ liệu tổng hợp.** Mạng đường, vùng ngập, đội và sự vụ đều do máy sinh. Không có đường thật, đội thật hay"
        " người thật. Hiệu quả ngoài thực địa vẫn là [Mục tiêu].",
        "",
        "Tệp do lệnh sinh ra, không sửa tay. Mục tiêu và cách đo chốt trước khi có số:"
        " `specs/014-dispatch-proposal/research.md` quyết định 6.",
        "",
        "```bash",
        command,
        "```",
        "",
        f"Bộ giải cũ: commit {old}. Kịch bản: {len(drawn)} kịch bản rút ngẫu nhiên, `{next(iter(suite.digests))}`, sha256"
        f" {next(iter(suite.digests.values()))}. Mỗi bộ giải chạy {SOLVES} lần trên mỗi kịch bản; bộ giải cũ lấy trung bình"
        " các lần. Sự vụ chưa tới tận nơi tính 240 phút. Khoảng tin cậy 95%: lấy mẫu lại 2.000 lần theo kịch bản.",
        "",
        "## Số đo",
        "",
        label,
        "",
    ]
    table = []
    for level, name in (("P1", "P1"), ("P2", "P2"), ("", "Mọi sự vụ")):
        n = len(_values(drawn, "cu", level))
        for stat, what in ((statistics.fmean, "trung bình"), (_p95, "p95")):
            means = [num(stat(_values(drawn, way, level))) for way in WAYS]
            point, low, high = difference(drawn, stat, "cu", "moi", level)
            near, near_low, near_high = difference(drawn, stat, "gan", "moi", level)
            table.append(
                [
                    f"{name}, {what} ({n} sự vụ, phút)",
                    *means,
                    f"{num(point, sign=True)} ({num(low, sign=True)} tới {num(high, sign=True)})",
                    f"{num(near, sign=True)} ({num(near_low, sign=True)} tới {num(near_high, sign=True)})",
                ]
            )
    lines += rc._table(["Chỉ số", *WAY_VI.values(), "Mới trừ cũ", "Mới trừ gần nhất"], table)
    lines += ["Dòng đầu là số chính. Số âm là nhanh hơn.", ""]
    both = [_reached_twice(r) for r in drawn]
    n = len(_values(both, "cu", "P1"))
    if n:
        point, low, high = difference(both, statistics.fmean, "cu", "moi", "P1")
        lines += [
            f"Trần 240 phút làm một sự vụ chuyển từ chưa tới sang tới nơi nặng hơn nhiều phút đi nhanh hơn. Chỉ tính {n} P1"
            f" tới tận nơi ở cả hai bộ giải: mới trừ cũ {num(point, sign=True)} phút ({num(low, sign=True)} tới"
            f" {num(high, sign=True)}).",
            "",
        ]
    counts = [
        [f"{level}: {text}", *(sum(r.status[way][f"{level} {status}"] for r in drawn) for way in WAYS)]
        for level in ("P1", "P2")
        for status, text in rc.STATUS_VI.items()
    ]
    lines += ["## Số sự vụ", "", label, "", *rc._table(["Kết quả", *WAY_VI.values()], counts)]
    lines += ["Bộ giải cũ và mới: tính theo lần giải thứ nhất.", ""]
    moved = _moved(drawn, "cu", "moi")
    slow, fast = [x for x in moved if x[0] > 0], [x for x in moved if x[0] < 0]
    told = [
        f"{len(xs)} sự vụ {what}, trong đó {sum(x[2] == 'P1' for x in xs)} P1"
        for xs, what in ((slow, "tới chậm hơn"), (fast, "tới sớm hơn"))
    ]
    changed = {way: [r.code for r in rows if r.changed[way]] for way in ("cu", "moi")}
    times = {way: [s for r in drawn for s in r.seconds[way]] for way in ("cu", "moi")}
    lines += [
        "## Ca chậm hơn so với bộ giải cũ",
        "",
        f"Lệch quá {num(SLOWER_MIN)} phút so với bộ giải cũ: {told[0]}; {told[1]}. {label}",
        "",
        *(
            rc._table(
                ["Sự vụ", "Mức", "Bộ giải cũ", "Bộ giải mới", "Chậm hơn (phút)"],
                [
                    [iid, level, r.told["cu"][iid], r.told["moi"][iid], num(gap)]
                    for gap, iid, level, r in slow
                ],
            )
            if slow
            else ["Không có ca nào.", ""]
        ),
        "## Giải lại và thời gian giải",
        "",
        label,
        "",
        *(
            f"- {WAY_VI[way]}: đổi phương án giữa {SOLVES} lần giải ở {len(codes)} trên {len(rows)} kịch bản"
            f"{' (' + ', '.join(codes) + ')' if codes else ''}; mỗi lần giải trung vị"
            f" {statistics.median(times[way]) * 1000:.0f} mili giây, lâu nhất {max(times[way]) * 1000:.0f} mili giây."
            for way, codes in changed.items()
        ),
        "",
    ]
    return "\n".join(lines)


def timing(scenes: range, size: tuple[int, int], old: Planner, skills: SkillTable | None) -> str:
    """Bộ giải cũ và mới lần lượt trên cùng cảnh của ``tests/test_dispatch_perf.py``."""
    sys.path.insert(0, str(ROOT / "backend"))
    from tests.conftest import T0
    from tests.test_dispatch_perf import _scene

    took: dict[str, list[float]] = {"cu": [], "moi": []}
    old(*_scene(0, 4, 2), T0, skills=skills)  # nạp thư viện trước, để cảnh đầu không gánh việc đó
    for seed in scenes:
        incidents, teams = _scene(seed, *size)
        for way, planner in (("cu", old), ("moi", plan_dispatch)):
            begin = time.perf_counter()
            plan = planner(incidents, teams, T0, skills=skills)
            took[way].append(time.perf_counter() - begin)
            print(f"  cảnh {seed}, {way}: {took[way][-1]:.2f} s, {len(plan.assignments)} lệnh", flush=True)
    return "\n".join(
        f"{WAY_VI[way]}, {size[0]} sự vụ, {size[1]} đội, {len(scenes)} cảnh: trung vị {statistics.median(xs):.2f} s, lâu nhất"
        f" {max(xs):.2f} s"
        for way, xs in took.items()
    )


def main(argv: list[str] | None = None) -> int:
    if isinstance(sys.stdout, io.TextIOWrapper):  # Windows: bảng mã mặc định không in được tiếng Việt
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description="So bộ giải theo giờ tới nơi với bộ giải trước đó")
    ap.add_argument("--scenarios", type=Path, help="tệp kịch bản đường ngập")
    ap.add_argument("--old", default=OLD, help="commit của bộ giải cũ")
    ap.add_argument("--out", type=Path, help="tệp Markdown; không có thì in ra màn hình")
    ap.add_argument("--timing", type=int, default=0, help="số cảnh lớn để đo thời gian giải")
    ap.add_argument("--first", type=int, default=0, help="cảnh lớn đầu tiên, để chia thành nhiều lượt ngắn")
    ap.add_argument("--size", default="200x50", help="cỡ của cảnh lớn: số sự vụ x số đội")
    args = ap.parse_args(argv)
    skills = load_skill_table(ROOT / "data" / "reference" / "dispatch_skills.json")
    old = old_planner(args.old)
    if args.timing:
        incidents, teams = (int(x) for x in args.size.split("x"))
        print(timing(range(args.first, args.first + args.timing), (incidents, teams), old, skills))
    if args.scenarios is None:
        return 0
    suite = rc.load_suite(args.scenarios)
    router = RoadGraphRouter.load(suite.network_path)
    rows = compare_all(suite, router, skills, old)
    text = render(
        suite,
        rows,
        stamp=f"{datetime.now():%d/%m/%Y}, commit {_commit(ROOT) or 'không rõ'}",
        command=f"uv run python ../eval/arrival_compare.py --scenarios ../eval/routing/{args.scenarios.name}",
        old=args.old,
    )
    if args.out is None:
        print(text)
    else:
        args.out.write_text(text, encoding="utf-8", newline="\n")
        print(f"Đã ghi {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
