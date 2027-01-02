"""So sánh phương án của hệ thống với luật "đội gần nhất" trên kịch bản đường ngập tổng hợp (F23 T035, AC-F23-04, AC-F23-15).

    uv run cuunan-routing-compare --scenarios ../eval/routing/kich-ban-duong-ngap.yaml --out ../eval/routing/BAO-CAO.md

Thiết kế chốt trước khi có số ở ``specs/023-flood-aware-routing/research.md`` mục R13. Bốn cách chọn đội cho cùng đội, cùng
sự vụ, cùng giới hạn: A luật gần nhất theo đường thẳng (đối chứng), B luật gần nhất trên tuyến tránh ngập, C bộ giải trên
tuyến bỏ qua vùng ngập, D bộ giải trên tuyến tránh ngập (cách hệ thống chạy khi có bộ định tuyến).

Mọi cách được đo lại bằng một thước: xe theo tuyến tránh ngập của đúng đội được chọn, ca nô theo đường thẳng như bộ giải.
Không dùng thời gian mà phương án tự ước lượng, vì ước lượng đường thẳng của A không biết đường đã ngập.
"""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import random
import sys
from collections import Counter
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from datetime import UTC, datetime
from functools import cached_property
from pathlib import Path
from typing import Any, Literal

import yaml

from cuunan.config import get_settings
from cuunan.dispatch import plan_dispatch
from cuunan.dispatch.flood import NOT_APPLIED, FloodRouting, Leg, prefetch_routes
from cuunan.dispatch.skills import SkillTable, load_skill_table
from cuunan.dispatch.solver import (
    DEFAULT_MAX_KM,
    DETOUR,
    MAX_TASKS,
    ROUTED_MODES,
    SERVICE_S,
    SPEED_KMH,
    _priority,
    _routed_times,
    _screen,
    _tier,
    _travel,
    _travel_s,
)
from cuunan.domain.enums import LocationResolution, Priority, TeamMode
from cuunan.domain.models import ClosureLayer, Incident, Location, Team, TriageDecision
from cuunan.geo.closures import layer_from_flood_geojson
from cuunan.geo.routing import RouteNotFoundError
from cuunan.replay.road_graph import RoadGraphRouter

NOW = datetime(2026, 12, 24, tzinfo=UTC)  # giờ của kịch bản; không ảnh hưởng tới số đo
CAP_MIN = 240.0  # [Mục tiêu] trần cho sự vụ chưa tới tận nơi (research.md R9)
SLOWER_MIN = 0.5
RESAMPLES = 2000
REPEATS = 10  # số lần giải lại cùng một đầu vào để tìm phương án không ổn định
SEED = 20261224
RANDOM_GROUP, HAND_GROUP = "rut-ngau-nhien", "dung-tay"

Policy = Literal["A", "B", "C", "D"]
POLICIES: tuple[Policy, ...] = ("A", "B", "C", "D")
POLICY_VI: dict[Policy, str] = {
    "A": "A. Đội gần nhất, đường thẳng",
    "B": "B. Đội gần nhất, tuyến tránh ngập",
    "C": "C. Bộ giải, tuyến bỏ qua vùng ngập",
    "D": "D. Bộ giải, tuyến tránh ngập",
}
Status = Literal["toi_noi", "toi_mep", "khong_toi_duoc", "chua_giao"]
STATUS_VI: dict[Status, str] = {
    "toi_noi": "Tới tận nơi",
    "toi_mep": "Xe chỉ tới mép nước",
    "khong_toi_duoc": "Giao cho đội không tới được",
    "chua_giao": "Chưa giao đội nào",
}
Orders = dict[str, list[str]]  # đội → các sự vụ theo thứ tự tới


@dataclass(frozen=True)
class Scene:
    code: str
    group: str
    title: str
    teams: list[Team]
    incidents: list[Incident]
    layer: ClosureLayer


@dataclass(frozen=True)
class Suite:
    version: str
    scenes: list[Scene]
    network_path: Path
    digests: dict[str, str]  # tên tệp → 12 ký tự đầu của sha256


@dataclass(frozen=True)
class Outcome:
    status: Status
    team_id: str | None = None
    minutes: float | None = None  # chỉ có nghĩa với ``toi_noi`` và ``toi_mep``


@dataclass(frozen=True)
class SceneResult:
    scene: Scene
    outcomes: dict[Policy, dict[str, Outcome]]
    hopeless: frozenset[str]  # sự vụ không đội nào trong kịch bản tới tận nơi được
    solvers: frozenset[str] = field(default_factory=frozenset)
    # Sự vụ mà một đội không có lệnh nào sẽ tới tận nơi sớm hơn đội được giao.
    idle_sooner: dict[Policy, list[str]] = field(default_factory=dict)
    # Giải lại cùng đầu vào mà D giao khác đi: bộ giải gặp hai phương án cùng tổng chi phí.
    unstable: bool = False

    @cached_property
    def reached(self) -> dict[Policy, list[float]]:
        """Số phút của các sự vụ tới tận nơi, theo cách chọn đội."""
        return {
            p: [o.minutes for o in by_id.values() if o.status == "toi_noi" and o.minutes is not None]
            for p, by_id in self.outcomes.items()
        }

    @cached_property
    def capped(self) -> dict[Policy, list[float]]:
        """Số phút của mọi sự vụ còn có đội tới được; chưa tới tận nơi thì tính ``CAP_MIN``."""
        return {
            p: [
                min(o.minutes, CAP_MIN) if o.status == "toi_noi" and o.minutes is not None else CAP_MIN
                for iid, o in by_id.items()
                if iid not in self.hopeless
            ]
            for p, by_id in self.outcomes.items()
        }


# ------------------------------------------------------------------ đọc kịch bản


def _digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()[:12]


def _incident(scene: str, row: dict[str, Any]) -> Incident:
    level = Priority(row["muc"])
    inc = Incident(
        incident_id=f"{scene}/{row['ma']}",
        report_ids=[f"{scene}/{row['ma']}/tin"],
        location=Location(
            lat=row["lat"],
            lon=row["lon"],
            resolution=LocationResolution.TOA_DO,
            confidence=1.0,
            in_area=True,
        ),
        first_reported_at=NOW,
        last_update_at=NOW,
        people_count=row["so_nguoi"],
        hazards=row["nguy_hiem"],
    )
    inc.triage = TriageDecision(
        incident_id=inc.incident_id,
        urgency=row["u"],
        credibility=1.0,
        actionability=1.0,
        criteria={},
        category=level,
        abstained=False,
        rule_hits=["R_TINH_MANG_KICH_BAN"] if level == Priority.P1 else [],
        rationale_vi="Mức ghi sẵn trong kịch bản tổng hợp",
        evidence_ids=["kich-ban"],
        ruleset_version="kich-ban",
        model_version="kich-ban",
    )
    return inc


def load_suite(path: Path) -> Suite:
    """Đọc tệp kịch bản, mạng đường và vùng chặn (đường dẫn trong tệp tính từ thư mục chứa tệp)."""
    raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    network, closures = path.parent / raw["mang_duong"], path.parent / raw["vung_chan"]
    zones = json.loads(closures.read_text(encoding="utf-8"))
    by_id = {f["properties"]["zone_id"]: f for f in zones["features"]}
    scenes = []
    for s in raw["kich_ban"]:
        code = s["ma"]
        missing = [z for z in s["vung_chan"] if z not in by_id]
        if missing or not s["vung_chan"]:
            raise ValueError(
                f"{code}: vùng chặn không có trong {closures.name}: {missing or 'danh sách rỗng'}"
            )
        teams = [
            Team(
                team_id=t["ma"],
                name=t["ma"],
                mode=TeamMode(t["phuong_tien"]),
                capacity=t["suc_cho"],
                skills=t["ky_nang"],
                lat=t["lat"],
                lon=t["lon"],
            )
            for t in s["doi"]
        ]
        incidents = [_incident(code, r) for r in s["su_vu"]]
        if any(t.mode == TeamMode.DI_BO for t in teams):
            raise ValueError(f"{code}: đội đi bộ chưa có tuyến tránh ngập nên không đo được")
        if max(i.people_count or 1 for i in incidents) > min(t.capacity for t in teams):
            raise ValueError(
                f"{code}: sự vụ đông hơn sức chở của một đội; phép so này không so việc tách sự vụ"
            )
        layer = layer_from_flood_geojson(
            {"name": zones["name"], "features": [by_id[z] for z in s["vung_chan"]]},
            f"lop-chan-{code}",
            created_at=NOW,
        )
        scenes.append(Scene(code, s["nhom"], s["ten"], teams, incidents, layer))
    return Suite(
        version=raw["phien_ban"],
        scenes=scenes,
        network_path=network,
        digests={p.name: _digest(p) for p in (path, network, closures)},
    )


# ------------------------------------------------------------------ bốn cách chọn đội


def _at(inc: Incident) -> tuple[float, float]:
    lat, lon = inc.location.lat, inc.location.lon
    assert lat is not None and lon is not None  # noqa: PT018  (kịch bản luôn có tọa độ)
    return lat, lon


def dry_routes(router: RoadGraphRouter, scene: Scene) -> FloodRouting:
    """Tuyến trên cùng mạng đường nhưng bỏ qua vùng ngập (cách C). Không bao giờ dùng trong sản phẩm."""
    legs: dict[tuple[str, str], Leg] = {}
    unreachable: set[tuple[str, str]] = set()
    for t in scene.teams:
        if t.mode not in ROUTED_MODES:
            continue
        for inc in scene.incidents:
            pair = (t.team_id, inc.incident_id)
            try:
                r = router.route((t.lat, t.lon), _at(inc), exclude=())
            except RouteNotFoundError:
                unreachable.add(pair)
                continue
            legs[pair] = Leg(
                seconds=round(r.seconds), source="uoc_luong", coords=tuple(r.coords), meters=r.meters
            )
    return FloodRouting(
        layer=scene.layer,
        snapshot=NOT_APPLIED + "tuyến bỏ qua vùng ngập, chỉ để so sánh",
        router_source=router.name,
        legs=legs,
        unreachable=frozenset(unreachable),
    )


@dataclass
class _Run:
    """Việc đã giao cho một đội khi chạy luật đội gần nhất."""

    team: Team
    at: tuple[float, float]
    free_s: int = 0
    load: int = 0
    stops: list[str] = field(default_factory=list)

    def fits(self, people: int) -> bool:
        limit = 1 if self.team.mode in ROUTED_MODES else MAX_TASKS  # như bộ giải khi có tuyến
        return len(self.stops) < limit and self.load + people <= self.team.capacity


def nearest_team(scene: Scene, skills: SkillTable | None, flood: FloodRouting | None = None) -> Orders:
    """Luật "đội gần nhất còn chỗ": P1 trước P2, U cao trước; mỗi lần chọn đội tới sớm nhất, tính cả lúc đội còn bận.

    ``flood`` là ``None``: xét theo đường thẳng, không biết vùng ngập (A). Có ``flood``: xét theo tuyến tránh ngập và bỏ
    cặp không tới được (B). Kỹ năng, sức chở và số điểm mỗi đội giống bộ giải."""
    blocked = flood.unreachable if flood is not None else frozenset()
    s = _screen(scene.incidents, scene.teams, scene.teams, DEFAULT_MAX_KM, skills, blocked)
    travel = _routed_times(flood, scene.teams, s.jobs) if flood is not None else _travel()
    runs = [_Run(t, (t.lat, t.lon)) for t in scene.teams]
    for inc in sorted(s.jobs, key=lambda i: (_tier(i), -_priority(i))):
        iid, people, dest = inc.incident_id, inc.people_count or 1, _at(inc)
        free = [r for r in runs if r.fits(people)]
        options = [r for r in free if r.team.team_id in s.reach[iid]] or [
            r for r in free if r.team.team_id in s.qualified.get(iid, set())
        ]
        if not options:
            continue
        arrival = {r.team.team_id: r.free_s + travel.seconds(r.at, dest, r.team.mode) for r in options}
        best = min(options, key=lambda r: (arrival[r.team.team_id], r.team.team_id))
        best.free_s = arrival[best.team.team_id] + SERVICE_S
        best.at, best.load = dest, best.load + people
        best.stops.append(iid)
    return {r.team.team_id: r.stops for r in runs if r.stops}


def solver_orders(scene: Scene, skills: SkillTable | None, flood: FloodRouting) -> tuple[Orders, str]:
    plan = plan_dispatch(scene.incidents, scene.teams, NOW, skills=skills, flood=flood)
    orders: Orders = {}
    for a in sorted(plan.assignments, key=lambda a: a.eta_minutes):
        orders.setdefault(a.team_id, []).append(a.incident_id)
    return orders, f"{plan.solver} {plan.solver_version}"


# ------------------------------------------------------------------ một thước đo chung


def measure(scene: Scene, orders: Orders, wet: FloodRouting) -> dict[str, Outcome]:
    """Chuyện gì xảy ra khi các đội đi theo ``orders`` trên đường ngập thật của kịch bản (``wet``)."""
    where = {i.incident_id: _at(i) for i in scene.incidents}
    out = {iid: Outcome("chua_giao") for iid in where}
    for team in scene.teams:
        stops = orders.get(team.team_id, [])
        if team.mode in ROUTED_MODES:
            if len(stops) > 1:
                raise ValueError(
                    f"{scene.code}: đội xe {team.team_id} nhận {len(stops)} điểm, chỉ đo được một"
                )
            for iid in stops:
                leg = wet.legs.get((team.team_id, iid))
                if leg is None or leg.source != "tranh_ngap":
                    out[iid] = Outcome("khong_toi_duoc", team.team_id)
                else:
                    status: Status = "toi_mep" if leg.access_point_only else "toi_noi"
                    out[iid] = Outcome(status, team.team_id, leg.seconds / 60)
            continue
        clock, at = 0, (team.lat, team.lon)
        for iid in stops:
            clock += _travel_s(at, where[iid], team.mode)
            out[iid] = Outcome("toi_noi", team.team_id, clock / 60)
            clock, at = clock + SERVICE_S, where[iid]
    return out


def _arrival(team: Team, inc: Incident, skills: SkillTable | None, wet: FloodRouting) -> float | None:
    """Số phút để đội đi thẳng từ căn cứ tới tận nơi; ``None`` khi không đủ kỹ năng hoặc không tới tận nơi được."""
    if skills is not None and not skills.qualified(team, inc):
        return None
    if team.mode not in ROUTED_MODES:
        return _travel_s((team.lat, team.lon), _at(inc), team.mode) / 60
    leg = wet.legs.get((team.team_id, inc.incident_id))
    if leg is None or leg.source != "tranh_ngap" or leg.access_point_only:
        return None
    return leg.seconds / 60


def _idle_sooner(
    scene: Scene, outcomes: dict[str, Outcome], skills: SkillTable | None, wet: FloodRouting
) -> list[str]:
    busy = {o.team_id for o in outcomes.values()}
    idle = [t for t in scene.teams if t.team_id not in busy]
    out = []
    for inc in scene.incidents:
        o = outcomes[inc.incident_id]
        now = o.minutes if o.status == "toi_noi" and o.minutes is not None else CAP_MIN
        times = [m for t in idle if (m := _arrival(t, inc, skills, wet)) is not None]
        if times and min(times) < now - SLOWER_MIN:
            out.append(inc.incident_id)
    return out


def compare(scene: Scene, router: RoadGraphRouter, skills: SkillTable | None) -> SceneResult:
    wet = prefetch_routes(router, scene.layer, scene.teams, scene.incidents)
    if wet is None or wet.fallback_pairs:
        raise RuntimeError(f"{scene.code}: bộ định tuyến không trả lời đủ, không đo được")
    with_c, solver_c = solver_orders(scene, skills, dry_routes(router, scene))
    with_d, solver_d = solver_orders(scene, skills, wet)
    orders: dict[Policy, Orders] = {
        "A": nearest_team(scene, skills),
        "B": nearest_team(scene, skills, wet),
        "C": with_c,
        "D": with_d,
    }
    outcomes: dict[Policy, dict[str, Outcome]] = {p: measure(scene, o, wet) for p, o in orders.items()}
    return SceneResult(
        scene=scene,
        outcomes=outcomes,
        hopeless=frozenset(
            i.incident_id
            for i in scene.incidents
            if all(_arrival(t, i, skills, wet) is None for t in scene.teams)
        ),
        solvers=frozenset({solver_c, solver_d}),
        idle_sooner={p: _idle_sooner(scene, o, skills, wet) for p, o in outcomes.items()},
        unstable=any(solver_orders(scene, skills, wet)[0] != orders["D"] for _ in range(REPEATS - 1)),
    )


# ------------------------------------------------------------------ thống kê


def quantile(values: Sequence[float], q: float) -> float:
    """Phân vị nội suy tuyến tính. Danh sách rỗng là lỗi của bên gọi."""
    xs = sorted(values)
    k = (len(xs) - 1) * q
    lo = int(k)
    hi = min(lo + 1, len(xs) - 1)
    return xs[lo] + (xs[hi] - xs[lo]) * (k - lo)


def reached(results: Sequence[SceneResult], policy: Policy) -> list[float]:
    return [x for r in results for x in r.reached[policy]]


def capped(results: Sequence[SceneResult], policy: Policy) -> list[float]:
    return [x for r in results for x in r.capped[policy]]


Statistic = Callable[[Sequence[SceneResult], Policy], float]
STATISTICS: dict[str, Statistic] = {
    "p95 có trần (phút)": lambda rs, p: quantile(capped(rs, p), 0.95),
    "Trung bình có trần (phút)": lambda rs, p: sum(capped(rs, p)) / len(capped(rs, p)),
    "Tỷ lệ tới tận nơi (điểm %)": lambda rs, p: 100 * len(reached(rs, p)) / len(capped(rs, p)),
}


def difference(
    results: Sequence[SceneResult], stat: Statistic, first: Policy, second: Policy
) -> tuple[float, float, float]:
    """``second`` trừ ``first`` và khoảng tin cậy 95%, lấy mẫu lại theo kịch bản."""
    rng = random.Random(SEED)  # noqa: S311  (lấy mẫu thống kê, không phải mật mã)
    n = len(results)
    draws = []
    for _ in range(RESAMPLES):
        sample = [results[int(rng.random() * n)] for _ in range(n)]
        draws.append(stat(sample, second) - stat(sample, first))
    point = stat(results, second) - stat(results, first)
    return point, quantile(draws, 0.025), quantile(draws, 0.975)


# ------------------------------------------------------------------ báo cáo


def _num(x: float, sign: bool = False) -> str:
    return (f"{x:+.1f}" if sign else f"{x:.1f}").replace(".", ",")


def _repeat_note(results: Sequence[SceneResult]) -> str:
    codes = [r.scene.code for r in results if r.unstable]
    head = f"- Giải lại {REPEATS} lần trên cùng đầu vào, "
    if not codes:
        return (
            head
            + "phương án của hệ thống không đổi ở kịch bản nào. Số lần này chưa đủ để nói là luôn như vậy."
        )
    return (
        head
        + f"phương án của hệ thống đổi đội ở {len(codes)} kịch bản ({', '.join(codes)}): có hai phương án cùng tổng"
        " thời gian và bộ giải trả về một trong hai. Chạy lại lệnh có thể ra danh sách ca chậm hơn và trung vị hơi khác."
        " Số lần này có thể còn bỏ sót kịch bản khác."
    )


def _whole(x: float) -> str:
    return f"{x:,.0f}".replace(",", ".")


def _told(o: Outcome) -> str:
    if o.status == "chua_giao":
        return "chưa giao đội nào"
    if o.status == "khong_toi_duoc":
        return f"{o.team_id} không tới được"
    edge = ", chỉ tới mép nước" if o.status == "toi_mep" else ""
    return f"{o.team_id}, {_num(o.minutes or 0.0)} phút{edge}"


def _row(cells: Sequence[object]) -> str:
    return "| " + " | ".join(str(c) for c in cells) + " |"


def _table(head: Sequence[str], rows: Sequence[Sequence[object]]) -> list[str]:
    return [_row(head), _row(["---"] * len(head)), *(_row(r) for r in rows), ""]


def slower_cases(results: Sequence[SceneResult]) -> list[tuple[SceneResult, str, Outcome, Outcome]]:
    """Sự vụ mà D tới chậm hơn A, hoặc A tới tận nơi còn D thì không."""
    out = []
    for r in results:
        for iid, a in r.outcomes["A"].items():
            d = r.outcomes["D"][iid]
            if a.status != "toi_noi" or a.minutes is None:
                continue
            if d.status != "toi_noi" or d.minutes is None or d.minutes > a.minutes + SLOWER_MIN:
                out.append((r, iid, a, d))
    return out


def _summary_table(results: Sequence[SceneResult]) -> list[str]:
    counts = {p: Counter(o.status for r in results for o in r.outcomes[p].values()) for p in POLICIES}
    rows: list[list[object]] = [
        [label, *(counts[p][status] for p in POLICIES)] for status, label in STATUS_VI.items()
    ]

    def line(label: str, values: Callable[..., list[float]], stat: Callable[[list[float]], float]) -> None:
        cells = []
        for p in POLICIES:
            xs = values(results, p)
            cells.append(_num(stat(xs)) if xs else "không có")
        rows.append([label, *cells])

    line("p95 có trần 240 phút", capped, lambda xs: quantile(xs, 0.95))
    line("Trung bình có trần 240 phút", capped, lambda xs: sum(xs) / len(xs))
    line("p95 của sự vụ tới tận nơi (phút)", reached, lambda xs: quantile(xs, 0.95))
    line("Trung vị của sự vụ tới tận nơi (phút)", reached, lambda xs: quantile(xs, 0.5))
    return _table(["Chỉ số", *POLICY_VI.values()], rows)


def _level(r: SceneResult, iid: str) -> str:
    return next(i.triage.category.value for i in r.scene.incidents if i.incident_id == iid and i.triage)


def _extra_table(results: Sequence[SceneResult]) -> list[str]:
    """Hai phép xem thêm sau khi có số lần đầu (R13, nhật ký thay đổi): tách theo mức, và đội không có lệnh."""
    rows: list[list[object]] = []
    for level in ("P1", "P2"):
        minutes = {
            p: [
                x
                for r in results
                for iid, x in zip((i for i in r.outcomes[p] if i not in r.hopeless), r.capped[p], strict=True)
                if _level(r, iid) == level
            ]
            for p in POLICIES
        }
        n = len(minutes["A"])
        if n:
            name = f"{level}: trung bình có trần ({n} sự vụ)"
            rows.append([name, *(_num(sum(xs) / n) for xs in minutes.values())])
            rows.append([f"{level}: p95 có trần", *(_num(quantile(xs, 0.95)) for xs in minutes.values())])
    idle = [sum(len(r.idle_sooner[p]) for r in results) for p in POLICIES]
    rows.append(["Sự vụ mà một đội không có lệnh nào tới được sớm hơn", *idle])
    return _table(["Chỉ số", *POLICY_VI.values()], rows)


def _verdict(low: float, high: float) -> str:
    return "chưa kết luận được" if low <= 0 <= high else "khác 0"


def _difference_table(results: Sequence[SceneResult]) -> list[str]:
    steps: tuple[tuple[str, Policy, Policy], ...] = (
        ("Tổng cộng: D so với A", "A", "D"),
        ("Phần do tránh ngập: D so với C", "C", "D"),
        ("Phần do bộ giải: D so với B", "B", "D"),
    )
    rows = []
    for name, stat in STATISTICS.items():
        for label, first, second in steps:
            point, low, high = difference(results, stat, first, second)
            interval = f"{_num(low, sign=True)} tới {_num(high, sign=True)}"
            rows.append([name, label, _num(point, sign=True), interval, _verdict(low, high)])
    return _table(["Chỉ số", "So sánh", "Chênh lệch", "Khoảng tin cậy 95%", "Đọc là"], rows)


def _brief(results: Sequence[SceneResult], label: str) -> list[str]:
    point, low, high = difference(results, STATISTICS["p95 có trần (phút)"], "A", "D")
    total = len(capped(results, "A"))
    told = {
        p: f"{len(reached(results, p))} trên {total} sự vụ, trung bình có trần {_num(sum(capped(results, p)) / total)} phút"
        for p in POLICIES
    }
    worst = {p: _num(quantile(capped(results, p), 0.95)) for p in POLICIES}
    if low <= 0 <= high:
        said = "khoảng này chứa 0 nên số chính chưa cho phép kết luận bên nào hơn"
    else:
        said = f"phương án của hệ thống {'nhanh' if point < 0 else 'chậm'} hơn"
    return [
        "## Đọc nhanh",
        "",
        f"Trên {len(results)} kịch bản rút ngẫu nhiên. {label}",
        "",
        f"- Số chính, p95 thời gian tới tận nơi có trần {CAP_MIN:.0f} phút: đội gần nhất {worst['A']} phút, phương án của hệ"
        f" thống {worst['D']} phút. Chênh lệch {_num(point, sign=True)} phút, khoảng tin cậy 95% từ"
        f" {_num(low, sign=True)} tới {_num(high, sign=True)}: {said}.",
        f"- Tới tận nơi: đội gần nhất {told['A']}; phương án của hệ thống {told['D']}.",
        f"- Phương án của hệ thống chậm hơn đội gần nhất ở {len(slower_cases(results))} sự vụ, danh sách ở cuối tệp.",
        "",
    ]


def render(
    suite: Suite,
    results: Sequence[SceneResult],
    router: RoadGraphRouter,
    skills: SkillTable | None,
    *,
    stamp: str,
    command: str,
) -> str:
    """Báo cáo Markdown. ``stamp`` là ngày và commit của lượt đo."""
    label = (
        f"[Đã đo: {stamp}, kịch bản tổng hợp {suite.version}]. Không phải tập giữ riêng: hiệu quả ngoài thực địa vẫn là"
        " [Mục tiêu]."
    )
    drawn = [r for r in results if r.scene.group == RANDOM_GROUP]
    hand = [r for r in results if r.scene.group == HAND_GROUP]
    names = list(suite.digests.items())
    total = sum(len(r.scene.incidents) for r in results)
    lines = [
        '# So sánh phương án của hệ thống với luật "đội gần nhất" khi đường ngập',
        "",
        "> **Dữ liệu tổng hợp.** Mạng đường, vùng ngập, đội và sự vụ đều do máy sinh. Không có đường thật, đội thật hay"
        " người thật.",
        f"> Mọi con số trong tệp này: {label}",
        "",
        "Tệp do lệnh sinh ra, không sửa tay. Thiết kế phép so chốt trước khi có số:"
        " `specs/023-flood-aware-routing/research.md` mục R13.",
        "",
        "```bash",
        command,
        "```",
        "",
        *(_brief(drawn, label) if drawn else []),
        "## Nguồn và phiên bản",
        "",
        *_table(
            ["Thành phần", "Nguồn", "Phiên bản"],
            [
                ["Mạng đường", f"`{names[1][0]}`, dữ liệu tổng hợp", f"{router.name}, sha256 {names[1][1]}"],
                ["Vùng ngập và đoạn đứt", f"`{names[2][0]}`, dữ liệu tổng hợp", f"sha256 {names[2][1]}"],
                [
                    "Kịch bản",
                    f"`{names[0][0]}`, {len(results)} kịch bản, {total} sự vụ",
                    f"{suite.version}, sha256 {names[0][1]}",
                ],
                ["Bảng kỹ năng", "`dispatch_skills.json`", skills.version if skills else "không dùng"],
                [
                    "Bộ giải",
                    "`plan_dispatch`",
                    ", ".join(sorted({v for r in results for v in r.solvers})) or "không chạy",
                ],
            ],
        ),
        f"Tham số [Mục tiêu]: xe {_num(SPEED_KMH[TeamMode.DUONG_BO])} km/h, ca nô {_num(SPEED_KMH[TeamMode.CA_NO])} km/h trên"
        f" đường thẳng × {_num(DETOUR)}, {SERVICE_S // 60} phút ở mỗi điểm, nhà cách đường còn đi được tối đa"
        f" {_whole(router.snap_m)} m, trần {CAP_MIN:.0f} phút cho sự vụ chưa tới tận nơi.",
        "",
    ]
    if drawn:
        hopeless = sum(len(r.hopeless) for r in drawn)
        count = sum(len(r.scene.incidents) for r in drawn)
        means = [sum(r.capped["D"]) - sum(r.capped["A"]) for r in drawn if r.capped["A"]]
        better, worse = sum(m < -SLOWER_MIN for m in means), sum(m > SLOWER_MIN for m in means)
        lines += [
            f"## Kết quả chính: {len(drawn)} kịch bản rút ngẫu nhiên",
            "",
            f"{label}",
            "",
            f"{count} sự vụ. {hopeless} sự vụ không đội nào trong kịch bản tới tận nơi được dù chọn cách nào; các dòng có"
            f" trần 240 phút tính trên {count - hopeless} sự vụ còn lại.",
            "",
            *_summary_table(drawn),
            f"Theo từng kịch bản (tổng số phút có trần): D ít hơn A ở {better} kịch bản, nhiều hơn A ở {worse}, bằng nhau ở"
            f" {len(means) - better - worse}.",
            "",
            "### Phần hơn hoặc kém đến từ đâu",
            "",
            "Số âm ở hai chỉ số phút là nhanh hơn. Khoảng tin cậy lấy mẫu lại"
            f" {_whole(RESAMPLES)} lần theo kịch bản. {label}",
            "",
            *_difference_table(drawn),
            "### Xem thêm, không nằm trong thiết kế ban đầu",
            "",
            "Hai phép này thêm vào sau khi thấy số lần đầu, nên chỉ để gợi ý chỗ cần cải tiến, không để kết luận."
            f" {label}",
            "",
            *_extra_table(drawn),
        ]
    if hand:
        lines += [
            f"## Từng tình huống: {len(hand)} kịch bản dựng tay",
            "",
            f"Nhóm này để xem hệ thống làm gì, không tính vào số chính. {label}",
            "",
            *_table(
                ["Kịch bản", "Tình huống", "Sự vụ", "A. Đội gần nhất", "D. Phương án của hệ thống"],
                [
                    [
                        r.scene.code,
                        r.scene.title,
                        f"{i.incident_id.split('/')[1]} ({i.triage.category.value if i.triage else ''})",
                        _told(r.outcomes["A"][i.incident_id]),
                        _told(r.outcomes["D"][i.incident_id]),
                    ]
                    for r in hand
                    for i in r.scene.incidents
                ],
            ),
        ]
    slow = slower_cases(results)
    lines += [
        "## Ca mà phương án của hệ thống chậm hơn đội gần nhất",
        "",
        f"{len(slow)} trên {total} sự vụ: chậm hơn quá {_num(SLOWER_MIN)} phút, hoặc đội gần nhất tới tận nơi còn phương án"
        f" của hệ thống thì không. {label}",
        "",
    ]
    lines += (
        _table(
            ["Sự vụ", "Mức", "A. Đội gần nhất", "D. Phương án của hệ thống", "Chậm hơn (phút)"],
            [
                [
                    iid,
                    _level(r, iid),
                    _told(a),
                    _told(d),
                    _num(d.minutes - (a.minutes or 0.0))
                    if d.status == "toi_noi" and d.minutes is not None
                    else "không tới tận nơi",
                ]
                for r, iid, a, d in slow
            ],
        )
        if slow
        else ["Không có ca nào.", ""]
    )
    lost = [(r, iid) for r in results for iid in sorted(r.hopeless)]
    lines += [
        "## Sự vụ không đội nào tới tận nơi được",
        "",
        f"{len(lost)} sự vụ, giống nhau với mọi cách chọn đội. {label}",
        "",
        *(
            _table(
                ["Sự vụ", "A. Đội gần nhất", "D. Phương án của hệ thống"],
                [[iid, _told(r.outcomes["A"][iid]), _told(r.outcomes["D"][iid])] for r, iid in lost],
            )
            if lost
            else ["Không có sự vụ nào.", ""]
        ),
        "## Giới hạn",
        "",
        "- Đường là lưới giả, xe đi mọi đoạn cùng một tốc độ. Đường thật có đường lớn, đường nhỏ và cầu hẹp.",
        "- Ca nô được coi là đi thẳng tới mọi nơi, kể cả chỗ khô, vì bộ giải đang tính như vậy. Điều này làm mọi cách chọn"
        " đội trông tốt hơn thực tế ở sự vụ giao cho ca nô.",
        "- Xe tới mép nước chưa phải là tới người bị nạn, nên không tính là tới nơi. Bộ giải ưu tiên đội tới tận nơi; luật"
        " đội gần nhất trên tuyến tránh ngập (B) vẫn coi thời gian tới mép như thời gian tới nơi khi chọn đội.",
        "- Bộ giải theo giờ tới nơi (24/12/2026) được làm trên chính bộ kịch bản `kich-ban-duong-ngap.yaml`, nên số của C và D"
        " trên bộ này không phải bằng chứng độc lập. Số trên bộ kịch bản chưa xem ở `eval/routing/BAO-CAO-GIO-TOI.md`.",
        _repeat_note(results),
        "- Phép so chỉ xét một lần lập phương án. Ngoài đời, đội không tới được sẽ báo lại và người trực đề xuất lại.",
        "",
    ]
    return "\n".join(lines)


def run(path: Path, skills_path: Path, *, snap_m: float = 1000.0, stamp: str, command: str) -> str:
    suite = load_suite(path)
    router = RoadGraphRouter.load(suite.network_path, snap_m=snap_m)
    skills = load_skill_table(skills_path)
    results = [compare(s, router, skills) for s in suite.scenes]
    return render(suite, results, router, skills, stamp=stamp, command=command)


def main(argv: list[str] | None = None) -> int:
    from cuunan.replay.cli import _commit

    if isinstance(sys.stdout, io.TextIOWrapper):  # Windows: bảng mã mặc định không in được tiếng Việt
        sys.stdout.reconfigure(encoding="utf-8")
    data = get_settings().data_dir
    ap = argparse.ArgumentParser(
        prog="cuunan-routing-compare",
        description='So sánh phương án có tuyến tránh ngập với luật "đội gần nhất"',
    )
    ap.add_argument(
        "--scenarios", type=Path, default=data.parent / "eval" / "routing" / "kich-ban-duong-ngap.yaml"
    )
    ap.add_argument("--skills", type=Path, default=data / "reference" / "dispatch_skills.json")
    ap.add_argument("--snap-m", type=float, default=1000.0, help="nhà cách đường còn đi được tối đa (mét)")
    ap.add_argument("--out", type=Path, default=None, help="tệp Markdown; không có thì in ra màn hình")
    args = ap.parse_args(argv)
    stamp = f"{datetime.now():%d/%m/%Y}, commit {_commit(args.scenarios.resolve().parent) or 'không rõ'}"
    command = "uv run cuunan-routing-compare" + (
        f" --snap-m {args.snap_m:.0f}" if args.snap_m != 1000 else ""
    )
    text = run(args.scenarios, args.skills, snap_m=args.snap_m, stamp=stamp, command=command)
    if args.out is None:
        print(text)
    else:
        args.out.write_text(text, encoding="utf-8", newline="\n")
        print(f"Đã ghi {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
