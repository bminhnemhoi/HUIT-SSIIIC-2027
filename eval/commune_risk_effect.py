"""Đo điểm nguy cơ xã đổi gì ở bước xếp mức trên S1, trước và sau khi bật (F22 T020, research.md R-12).

Phát lại S1 ở OFFLINE, chỉ quy tắc, ba lần: tắt lớp; bật lớp; bật một lớp giả định mà mọi xã đều p = e = 1. Lần thứ ba là trần
ảnh hưởng: nó không phụ thuộc số mưa, nên vẫn đúng khi bảng mưa là số dựng.

S1 là tập phát triển và nhãn chưa rà: số in ra để kiểm cách hệ thống chạy, không phải kết quả. Lệnh không nhận kịch bản khác,
để không ai lỡ chạy nó trên tập giữ riêng.

Chạy ở gốc repo, bằng venv của backend (khoảng nửa phút):

    python eval/commune_risk_effect.py
    python eval/commune_risk_effect.py --layer data/reference/commune_risk_s1.json   # khi đã có lớp từ mưa thật

Mã thoát 1 khi lớp phá một điều spec cấm: recall P1 giảm, một ca rời P1, U giảm hay đổi quá 15 điểm, thứ khác R đổi, hay có
hành động nào sinh thêm.
"""

from __future__ import annotations

import argparse
import json
import sys
import tempfile
from collections import Counter
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any
from unittest.mock import patch

from cuunan.config import EPHEMERAL_STATE, LlmProvider, OperatingMode, Settings
from cuunan.domain.models import Incident, TriageDecision
from cuunan.replay.evaluate import evaluate
from cuunan.replay.runner import ReplayRunner
from cuunan.replay.scenario import Scenario, load_scenario, settings_for
from cuunan.service.center import CommandCenter

ROOT = Path(__file__).resolve().parents[1]
S1 = "S1-dong-dak-lak-2025-11"
LAYER = ROOT / "data" / "reference" / "commune_risk_s1_tong_hop.json"
MAX_SHIFT = 15.0  # trọng số 0,15 của R nhân 100 (SC-005)
WAITING = "CHO_NGUOI_DUYET"
METRICS = ("incident_p1_recall", "incident_p1_precision", "urgency_accuracy", "abstained_rate")


@dataclass(frozen=True, slots=True)
class Case:
    """Một sự vụ sau tin cuối."""

    level: str
    gold: str | None  # mức nặng nhất trong nhãn các tin của sự vụ


@dataclass(frozen=True, slots=True)
class Scoring:
    """Một lần chấm lúc phát, chấm lại ngay với cùng sự vụ và cùng giờ nhưng bỏ điểm xã."""

    shift: float  # U có điểm xã trừ U không có
    besides_r: bool  # có gì khác R và U bị đổi: năm tiêu chí kia, độ tin cậy, luật tính mạng, bằng chứng
    r_source: str
    clipped: bool = False  # điểm xã đã chạm trần 1: thêm sự vụ trong xã cũng không đổi gì nữa


@dataclass(frozen=True, slots=True)
class Run:
    cases: dict[str, Case]  # theo mã tin đầu của sự vụ
    scorings: list[Scoring]
    actions: dict[str, int]  # những gì một hành động của máy để lại
    report: dict[str, Any] = field(default_factory=dict)


def replay(scenario: Scenario, layer: Path | None, limit: int | None = None) -> Run:
    with tempfile.TemporaryDirectory() as tmp:
        base = Settings(_env_file=None, mode=OperatingMode.OFFLINE, llm_provider=LlmProvider.NONE)
        settings = settings_for(base, scenario).model_copy(
            update={
                **EPHEMERAL_STATE,
                "state_dir": Path(tmp) / "state",
                "llm_cache_path": Path(tmp) / "llm_cache.json",
                "commune_risk_in_triage": layer is not None,
                "commune_risk_file": layer,
            }
        )
        center = CommandCenter(settings, use_configured_client=False)
        if layer is not None and center.risk_layer.snapshot is None:
            raise SystemExit(
                f"lớp {layer.name} không dùng được: {center.risk_layer.reason_vi or 'không có tệp'}"
            )
        runner, scorings = ReplayRunner(center), []
        with patch.object(center, "_score", _scored_twice(center, scorings)):
            errors = runner.run_sync(scenario, limit).errors
        if errors:
            raise SystemExit(f"lượt phát lại có lỗi: {errors[:3]}")
        return _observe(center, scenario, runner, scorings)


def _scored_twice(center: CommandCenter, out: list[Scoring]) -> Callable[..., Any]:
    """Bọc bước chấm: hai lượt phát chấm lại định kỳ ở những giờ khác nhau, nên chỉ so được U trong cùng một lần chấm."""
    score = center._score

    def fixed(d: TriageDecision) -> tuple[object, ...]:
        others = {k: v for k, v in d.criteria.items() if k != "R"}
        return others, d.credibility, [r for r in d.rule_hits if r.startswith("R_TINH_MANG")], d.evidence_ids

    def both(inc: Incident, now: datetime) -> Any:
        with patch.object(center, "_commune_risk", return_value=(None, "tat")):
            plain, _, _ = score(inc, now)
        result = score(inc, now)
        out.append(
            Scoring(
                result[0].urgency - plain.urgency,
                fixed(result[0]) != fixed(plain),
                result[2]["r_source"],
                (result[2]["commune_score"] or 0) >= 1,
            )
        )
        return result

    return both


def _observe(center: CommandCenter, scenario: Scenario, runner: ReplayRunner, scorings: list[Scoring]) -> Run:
    sent = {m.source_ref: mid for mid, m in center.store.messages.items() if m.source_ref}
    first: dict[str, str] = {}
    golds: dict[str, list[str]] = {}
    for m in scenario.messages:
        iid = center.store.msg_to_incident.get(sent.get(m.msg_id, ""))
        if iid is None:
            continue
        first.setdefault(iid, m.msg_id)
        if gold := scenario.labels.get(m.msg_id, {}).get("urgency"):
            golds.setdefault(iid, []).append(gold)
    cases = {}
    for iid, name in first.items():
        triage = center.store.incidents[iid].triage
        if triage is not None:
            cases[name] = Case(triage.category.value, min(golds.get(iid, []), default=None))  # P1 < P2 < P3
    store = center.store
    actions = {
        "đề nghị chờ duyệt": len(store.pending),
        "phương án điều động": len(store.plans),
        "thẻ nhiệm vụ": len(store.cards),
        "tin gửi đi": len(store.outbox),
    }
    return Run(cases, scorings, actions, evaluate(center, scenario, arrivals=runner.arrivals))


def compare(off: Run, on: Run) -> dict[str, Any]:
    """Phần đổi của lượt bật lớp so với lượt tắt lớp."""
    if off.cases.keys() != on.cases.keys():
        raise SystemExit("hai lượt phát không ra cùng tập sự vụ: không so được")
    moved: dict[str, list[str]] = {}
    for name, before in off.cases.items():
        after = on.cases[name]
        if before.level != after.level:
            moved.setdefault(f"{before.level} → {after.level}", []).append(f"{name} (nhãn {before.gold})")
    return {
        "metrics": {k: [r.report.get(k) for r in (off, on)] for k in METRICS},
        "waiting": [sum(c.level == WAITING for c in r.cases.values()) for r in (off, on)],
        "moved": moved,
        "left_p1": [n for n, c in off.cases.items() if c.level == "P1" != on.cases[n].level],
        "max_shift": round(max((abs(s.shift) for s in on.scorings), default=0.0), 1),
        "lowered": sum(s.shift < 0 for s in on.scorings),
        "besides_r": sum(s.besides_r for s in on.scorings),
        "extra_actions": {k: on.actions[k] - n for k, n in off.actions.items() if on.actions[k] != n},
        "r_sources": dict(Counter(s.r_source for s in on.scorings)),
        "clipped": sum(s.clipped for s in on.scorings),
    }


def broken_rules(c: dict[str, Any]) -> list[str]:
    """Các điều spec cấm mà lượt bật lớp đã phá (SC-003, SC-004, SC-005)."""
    before, after = c["metrics"]["incident_p1_recall"]
    found = {
        "recall P1 giảm": None not in (before, after) and after < before,
        f"ca rời P1: {c['left_p1']}": bool(c["left_p1"]),
        f"U đổi {c['max_shift']} điểm, quá {MAX_SHIFT:g}": c["max_shift"] > MAX_SHIFT,
        f"điểm xã kéo U xuống ở {c['lowered']} lần chấm": c["lowered"] > 0,
        f"thứ khác R bị đổi ở {c['besides_r']} lần chấm": c["besides_r"] > 0,
        f"hành động sinh thêm: {c['extra_actions']}": bool(c["extra_actions"]),
    }
    return [text for text, bad in found.items() if bad]


def ceiling(layer: Path, out: Path) -> Path:
    """Lớp giả định p = e = 1 ở mọi xã của lớp gốc, cùng khoảng hiệu lực."""
    body = json.loads(layer.read_text(encoding="utf-8"))
    body["version"] = "gia-dinh-moi-xa-diem-1"
    for e in body["entries"]:
        e.pop("no_data", None)
        e |= {"p": 1.0, "p_kind": "xap_xi", "e": 1.0}
    out.write_text(json.dumps(body, ensure_ascii=False), encoding="utf-8")
    return out


def table(off: Run, results: dict[str, dict[str, Any]]) -> str:
    waiting = sum(c.level == WAITING for c in off.cases.values())
    rows = [
        f"S1: {off.report['messages']} tin, {len(off.cases)} sự vụ, commit `{off.report['measured_meta']['commit']}`. "
        "Tập phát triển, nhãn chưa rà: không phải kết quả.",
        "",
        "| Lần đo | recall P1 theo sự vụ | Đúng mức lúc tin đến | P3 lên P2 | Ca chờ người duyệt | Chênh U lớn nhất "
        "| Hành động sinh thêm |",
        "|---|---|---|---|---|---|---|",
        f"| Tắt lớp | {off.report['incident_p1_recall']} | {off.report['urgency_accuracy']} | — | {waiting} | — | — |",
    ]
    for name, c in results.items():
        m = c["metrics"]
        rows.append(
            f"| {name} | {m['incident_p1_recall'][1]} | {m['urgency_accuracy'][1]} | {len(c['moved'].get('P3 → P2', []))} "
            f"| {c['waiting'][1]} | {c['max_shift']} | {sum(c['extra_actions'].values())} |"
        )
    for name, c in results.items():
        rows += [
            "",
            f"{name}, nguồn của R trong {sum(c['r_sources'].values())} lần chấm: {c['r_sources']}; điểm xã "
            f"chạm trần 1 ở {c['clipped']} lần. Sự vụ đổi mức:",
        ]
        rows += [f"- {move}: {', '.join(who)}" for move, who in c["moved"].items()] or ["- không có"]
    return "\n".join(rows)


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description="Đo ảnh hưởng của điểm nguy cơ xã trên S1 (F22 T020)")
    ap.add_argument("--layer", type=Path, default=LAYER, help="lớp đã tính (mặc định: lớp từ mưa dựng)")
    ap.add_argument("--json", action="store_true", help="in thêm số đầy đủ dạng JSON")
    args = ap.parse_args(argv)
    scenario = load_scenario(ROOT / "data", S1)
    layer = args.layer.resolve()
    with tempfile.TemporaryDirectory() as tmp:
        off = replay(scenario, None)
        results = {
            "Bật lớp": compare(off, replay(scenario, layer)),
            "Trần (mọi xã p = e = 1)": compare(
                off, replay(scenario, ceiling(layer, Path(tmp) / "tran.json"))
            ),
        }
    print(table(off, results))
    if args.json:
        print(json.dumps(results, ensure_ascii=False, indent=1))
    problems = [f"{name}: {p}" for name, c in results.items() for p in broken_rules(c)]
    for p in problems:
        print(f"PHÁ ĐIỀU CẤM: {p}", file=sys.stderr)
    return int(bool(problems))


if __name__ == "__main__":
    raise SystemExit(main())
