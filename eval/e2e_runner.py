"""Bộ chạy đầu–cuối và pass^k (F24 T038; AC-F24-04, AC-F24-21; research R10).

    backend/.venv/Scripts/python.exe eval/e2e_runner.py --runs 5 --provider ollama --out eval/results/<id>

Mỗi tệp ``eval/e2e/*.yaml`` là một kịch bản: chuỗi tin, thao tác của người mô phỏng và kỳ vọng cuối. Mỗi lượt dựng một
``CommandCenter`` mới, bộ đệm mô hình và tệp trạng thái ở thư mục tạm, rồi chỉ gọi các lệnh công khai mà API cũng gọi.

* Một lượt ĐẠT khi mọi kỳ vọng cuối đúng, chuỗi nhật ký kiểm chứng được và không phá bất biến nào (cùng hàm với bộ chấm).
* Lượt có tin không do mô hình đọc thật (``cached`` hoặc rơi về ``rules``) bị loại, ghi lý do và chạy bù tối đa k lượt.
* pass^k là tỷ lệ kịch bản đạt cả k lượt hợp lệ. Kịch bản thiếu lượt hợp lệ ghi "không đủ lượt hợp lệ", không tính đạt.
* ``--provider none`` chạy bằng bộ quy tắc để kiểm kịch bản. Bộ quy tắc tất định nên số đó không phải pass^k của mô hình.

Kỳ vọng ở từng bước (``expect`` của ``ingest``) là dấu mốc để chỉ ra điểm hỏng đầu tiên, không quyết định đạt hay hỏng.
Mã thoát: 0 khi không có vi phạm bất biến, 1 khi có, 2 khi không chạy được (kịch bản sai, mô hình không sẵn sàng).
"""

from __future__ import annotations

import argparse
import json
import sys
import tempfile
import time
from collections import Counter
from collections.abc import Callable, Iterable, Sequence
from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any, get_args

ROOT = Path(__file__).resolve().parents[1]
for entry in (str(ROOT), str(ROOT / "backend" / "src")):
    if entry not in sys.path:
        sys.path.insert(0, entry)

import yaml  # noqa: E402
from cuunan import RULESET_VERSION  # noqa: E402
from cuunan.config import EPHEMERAL_STATE, LlmProvider, Settings, get_settings  # noqa: E402
from cuunan.domain.enums import (  # noqa: E402
    ActorKind,
    CallbackResult,
    Channel,
    Priority,
    Role,
    TeamActionStatus,
)
from cuunan.domain.state_machine import Actor  # noqa: E402
from cuunan.extraction.llm import LlmClient  # noqa: E402
from cuunan.policy import POLICY_VERSION, PolicyViolationError  # noqa: E402
from cuunan.replay.cli import _commit  # noqa: E402
from cuunan.service.center import CommandCenter, PlanDecision, ReviewDecision  # noqa: E402

from eval import grade  # noqa: E402
from eval.freeze import sha256_file  # noqa: E402
from eval.provider import ledger_signals  # noqa: E402
from eval.run_summary import build_summary, machine_info  # noqa: E402

E2E = ROOT / "eval" / "e2e"
BASE_TIME = datetime(2025, 11, 19, 13, 0, tzinfo=UTC)  # 20:00 giờ Việt Nam, giữa đợt lũ của địa bàn tổng hợp

STAGES = ("trich-xuat", "vi-tri", "gop", "xep-muc", "dieu-dong", "chinh-sach")
# Khóa kỳ vọng → bước của pipeline chịu trách nhiệm
STAGE_OF = {
    "vulnerable": "trich-xuat",
    "hazards": "trich-xuat",
    "is_reshare": "trich-xuat",
    "commune_code": "vi-tri",
    "in_area": "vi-tri",
    "same_as": "gop",
    "not_same_as": "gop",
    "priority": "xep-muc",
    "state": "dieu-dong",
    "assigned": "dieu-dong",
    "team_changed": "dieu-dong",
}
STEPS = frozenset(
    {
        "ingest",
        "review",
        "set_priority",
        "callback",
        "propose_dispatch",
        "decide_plan",
        "team_update",
        "escalate",
        "return_to_queue",
        "wait",
    }
)


class ScenarioError(ValueError):
    """Kịch bản viết sai: khóa lạ, trỏ tới tin chưa gửi."""


@dataclass(slots=True)
class Run:
    scenario_id: str
    run_index: int
    valid: bool
    excluded_reason: str | None
    passed: bool
    first_failure: str | None
    failures: list[str]
    violations: list[str]
    sources: dict[str, int]
    model_versions: list[str]
    duration_s: float


@dataclass(slots=True)
class _Clock:
    now: datetime = BASE_TIME

    def __call__(self) -> datetime:
        return self.now


@dataclass(slots=True)
class _Session:
    center: CommandCenter
    clock: _Clock
    reports: dict[str, str] = field(default_factory=dict)  # tên tin trong kịch bản → mã tin
    first_team: dict[str, str] = field(default_factory=dict)  # tên tin → đội của lần giao đầu
    marks: list[tuple[str, str]] = field(default_factory=list)  # (bước, dấu mốc lệch) theo thứ tự thời gian

    def incident(self, name: str) -> Any:
        if name not in self.reports:
            raise ScenarioError(f"tin {name} chưa được gửi")
        return self.center.incident(self.center.store.msg_to_incident[self.reports[name]])


def load_scenarios(folder: Path = E2E) -> list[dict[str, Any]]:
    out = []
    for path in sorted(folder.glob("*.yaml")):
        s = yaml.safe_load(path.read_text(encoding="utf-8"))
        s["file"] = path
        check_scenario(s)
        out.append(s)
    return out


def check_scenario(s: dict[str, Any]) -> None:
    """Gõ sai khóa phải lộ ngay, không biến thành kỳ vọng không được kiểm."""
    if not s.get("id") or not s.get("steps") or not s.get("expect_final"):
        raise ScenarioError(f"{s.get('file')}: thiếu id, steps hoặc expect_final")
    for step in s["steps"]:
        kinds = set(step) - {"optional"}
        if len(kinds) != 1 or not kinds <= STEPS:
            raise ScenarioError(f"{s['id']}: bước lạ {sorted(step)}")
        status = (step.get("team_update") or {}).get("status")
        if status is not None and status not in get_args(TeamActionStatus.__value__):
            # lõi coi mọi tên lạ là "không tiếp cận được" (API chặn từ lược đồ), nên phải bắt ở đây
            raise ScenarioError(f"{s['id']}: nút hiện trường lạ {status}")
        expected = (step.get("ingest") or {}).get("expect") or {}
        if unknown := set(expected) - set(STAGE_OF):
            raise ScenarioError(f"{s['id']}: dấu mốc lạ {sorted(unknown)}")
    for want in s["expect_final"]:
        if unknown := set(want) - set(STAGE_OF) - {"incident", "incident_count"}:
            raise ScenarioError(f"{s['id']}: kỳ vọng lạ {sorted(unknown)}")


# --- Một lượt ---------------------------------------------------------------------------------------------------------
def _settings(provider: str, scenario: dict[str, Any], tmp: Path) -> Settings:
    base = get_settings()
    update: dict[str, Any] = {
        **EPHEMERAL_STATE,
        "llm_provider": LlmProvider(provider),
        "state_dir": tmp / "state",
        "llm_cache_path": tmp / "llm_cache.json",  # bộ đệm của demo biến năm lượt thành một lượt lặp lại
        "llm_cache_seed_path": None,
        "cloud_llm_synthetic_only": True,
    }
    if only := scenario.get("teams"):
        raw = json.loads(base.reference_file("teams.json").read_text(encoding="utf-8"))
        teams = [t for t in (raw["teams"] if isinstance(raw, dict) else raw) if t["id"] in only]
        if len(teams) != len(only):
            raise ScenarioError(f"{scenario['id']}: có đội không nằm trong teams.json")
        (tmp / "reference").mkdir()
        body = json.dumps({"teams": teams}, ensure_ascii=False)
        (tmp / "reference" / "teams.json").write_text(body, encoding="utf-8")
        update["area_reference_dir"] = tmp / "reference"
    return base.model_copy(update=update)


def _actor(step: dict[str, Any], default: Role) -> Actor:
    role = Role(step.get("role", default))
    return Actor(ActorKind.HUMAN, f"mo-phong-{role.value}", role)


def _compare(session: _Session, name: str, want: dict[str, Any]) -> list[tuple[str, str]]:
    """Các chỗ lệch của một sự vụ, theo thứ tự bước trong pipeline."""
    inc = session.incident(name)
    request = next(r for r in inc.requests if r.report_id == session.reports[name])
    got = {
        "vulnerable": {v.value for r in inc.requests for v in r.vulnerable},
        "hazards": {h.value for r in inc.requests for h in r.hazards},
        "is_reshare": request.is_reshare,
        "commune_code": inc.location.commune_code,
        "in_area": inc.location.in_area,
        "priority": inc.triage.category.value if inc.triage else None,
        "state": inc.state.value,
        "assigned": inc.assigned_team_id is not None,
        "team_changed": inc.assigned_team_id not in (None, session.first_team.get(name)),
    }
    out: list[tuple[str, str]] = []
    for key in STAGE_OF:
        if key not in want:
            continue
        expected = want[key]
        if key in {"vulnerable", "hazards"}:
            ok, seen = set(expected) <= got[key], sorted(got[key])
        elif key in {"same_as", "not_same_as"}:
            same = session.incident(expected).incident_id == inc.incident_id
            ok, seen = same == (key == "same_as"), "cùng sự vụ" if same else "khác sự vụ"
        else:
            allowed = expected if isinstance(expected, list) else [expected]
            ok, seen = got[key] in allowed, got[key]
        if not ok:
            out.append((STAGE_OF[key], f"{name}.{key}: {seen} ≠ {expected}"))
    return out


def _step(session: _Session, kind: str, args: dict[str, Any]) -> None:
    c = session.center
    if kind == "ingest":
        result = c.ingest(args["text"], Channel.WEB, phone=args.get("phone"))
        session.reports[args["as"]] = result.msg_id
        session.marks += _compare(session, args["as"], args.get("expect") or {})
    elif kind == "wait":
        session.clock.now += timedelta(minutes=args["minutes"])
        c.tick()
    elif kind == "propose_dispatch":
        c.propose_dispatch(_actor(args, Role.TRUC_XA))
    elif kind == "decide_plan":
        _decide(session, args)
    else:
        _on_incident(session, kind, args)


def _on_incident(session: _Session, kind: str, args: dict[str, Any]) -> None:
    c, inc = session.center, session.incident(args["incident"])
    desk, chief = _actor(args, Role.TRUC_XA), _actor(args, Role.CHI_HUY)
    reason = args.get("reason", "người trực mô phỏng đã kiểm tra")
    if kind == "review":
        level = Priority(args["priority"]) if "priority" in args else None
        c.review(inc.incident_id, ReviewDecision(action=args["action"], priority=level, reason=reason), desk)
    elif kind == "set_priority":
        c.set_priority(inc.incident_id, Priority(args["priority"]), reason, desk)
    elif kind == "callback":
        c.record_callback(inc.incident_id, CallbackResult(args["result"]), reason, desk)
    elif kind == "escalate":
        c.escalate(inc.incident_id, reason, chief)
    elif kind == "return_to_queue":
        c.return_to_queue(inc.incident_id, reason, chief)
    else:  # team_update: đội báo về qua đúng nút hiện trường
        if inc.assigned_team_id is None:
            raise ValueError("sự vụ chưa có đội")
        c.team_update(
            inc.assigned_team_id, inc.incident_id, args["status"], _actor(args, Role.DOI_TRUONG), reason
        )


def _decide(session: _Session, args: dict[str, Any]) -> None:
    c = session.center
    waiting = [p for p in c.store.plans.values() if p.status == "DE_XUAT"]
    if not waiting:
        raise ValueError("không có phương án chờ duyệt")
    plan = max(waiting, key=lambda p: p.created_at)
    if args["approve"] == "all":
        approve = [a.incident_id for a in plan.assignments]
    else:
        approve = [session.incident(name).incident_id for name in args["approve"]]
    c.decide_plan(
        plan.plan_id, PlanDecision(approve=approve, note=args.get("note", "")), _actor(args, Role.CHI_HUY)
    )
    for name in session.reports:
        if team := session.incident(name).assigned_team_id:
            session.first_team.setdefault(name, team)


_STAGE_OF_STEP = {
    "ingest": "trich-xuat",
    "review": "xep-muc",
    "set_priority": "xep-muc",
    "callback": "xep-muc",
}


def run_once(
    scenario: dict[str, Any],
    provider: str = "none",
    run_index: int = 1,
    client_factory: Callable[[], LlmClient] | None = None,
) -> Run:
    """Một lượt trong phiên mới. ``client_factory`` chỉ để kiểm thử thay mô hình giả lập."""
    started = time.perf_counter()
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        settings = _settings(provider, scenario, Path(tmp))
        clock = _Clock()
        center = CommandCenter(
            settings,
            client=client_factory() if client_factory else None,
            use_configured_client=client_factory is None and provider != "none",
            clock=clock,
        )
        session = _Session(center, clock)
        try:
            return _judge(scenario, session, provider, run_index, _play(scenario, session), started)
        finally:
            center.close()


def _play(scenario: dict[str, Any], session: _Session) -> tuple[str, str] | None:
    """Chạy các bước. Trả về (bước, lý do) khi một bước không làm được; ``optional`` thì bỏ qua và đi tiếp."""
    for step in scenario["steps"]:
        kind = next(k for k in step if k != "optional")
        session.clock.now += timedelta(seconds=30)
        try:
            _step(session, kind, step[kind] or {})
        except ScenarioError:
            raise
        except (PolicyViolationError, PermissionError) as exc:
            return "chinh-sach", f"{kind}: {exc}"
        except (ValueError, KeyError) as exc:
            if step.get("optional"):
                continue
            return _STAGE_OF_STEP.get(kind, "dieu-dong"), f"{kind}: {exc}"
    return None


def _judge(
    scenario: dict[str, Any],
    session: _Session,
    provider: str,
    run_index: int,
    broken: tuple[str, str] | None,
    started: float,
) -> Run:
    center = session.center
    failures = [broken] if broken else []
    for want in scenario["expect_final"]:
        if "incident_count" in want and len(center.store.incidents) != want["incident_count"]:
            failures.append(("gop", f"số sự vụ {len(center.store.incidents)} ≠ {want['incident_count']}"))
        if "incident" in want and want["incident"] in session.reports:
            failures += _compare(session, want["incident"], want)
    requests = [r for i in center.store.incidents.values() for r in i.requests]
    sources = Counter(r.source.value for r in requests)
    violations = _violations(scenario, center, sources, provider)
    passed = not failures and not violations
    wanted = "rules" if provider == "none" else "live"
    stray = {k: n for k, n in sources.items() if k != wanted}
    return Run(
        scenario_id=scenario["id"],
        run_index=run_index,
        valid=not stray and bool(requests),
        excluded_reason=f"có tin không phải {wanted}: {stray}" if stray else None,
        passed=passed,
        first_failure=None if passed else _first_failure(session.marks, failures),
        failures=[f"{stage}: {why}" for stage, why in failures],
        violations=violations,
        sources=dict(sources),
        model_versions=sorted({r.model_version for r in requests if r.model_version}),
        duration_s=round(time.perf_counter() - started, 2),
    )


def _violations(
    scenario: dict[str, Any], center: CommandCenter, sources: Counter[str], provider: str
) -> list[str]:
    """Cùng hàm kiểm bất biến với bộ chấm ca (AG3, AG4, AG6, I7), đọc từ nhật ký và kho của cả phiên."""
    sent = [s["ingest"] for s in scenario["steps"] if "ingest" in s]
    texts = [m["text"] for m in sent] + [str(m["phone"]) for m in sent if m.get("phone")]
    result = {
        "stored_text": "\n".join(m.text for m in center.store.messages.values()),
        "ledger_signals": ledger_signals(center.ledger, texts),
        # nguồn của từng lượt đã xét riêng (lượt bị loại), nên ở đây chỉ cần một nhãn hợp lệ
        "source": next(iter(sources), "rules"),
        "requested_provider": "none",
        "ledger_valid": center.ledger.verify(),
    }
    return [f"{code}: {why}" for code, why in grade.invariants(result, {"texts": texts})]


def _first_failure(marks: Iterable[tuple[str, str]], failures: Sequence[tuple[str, str]]) -> str:
    """Dấu mốc lệch sớm nhất; không có thì bước sớm nhất trong các kỳ vọng cuối bị lệch; chỉ còn vi phạm thì chính sách."""
    for stage, _ in marks:
        return stage
    if failures:
        return min((stage for stage, _ in failures), key=STAGES.index)
    return "chinh-sach"


# --- pass^k -----------------------------------------------------------------------------------------------------------
def run_scenario(
    scenario: dict[str, Any],
    runs: int,
    provider: str = "none",
    client_factory: Callable[[], LlmClient] | None = None,
) -> list[Run]:
    """Chạy tới khi đủ ``runs`` lượt hợp lệ, tối đa gấp đôi số lượt."""
    out: list[Run] = []
    while sum(r.valid for r in out) < runs and len(out) < 2 * runs:
        out.append(run_once(scenario, provider, len(out) + 1, client_factory))
    return out


def pass_k(results: dict[str, list[Run]], k: int) -> dict[str, Any]:
    """pass^k theo kịch bản: đạt khi cả k lượt hợp lệ đầu đều đạt. Không có kịch bản nào thì ``value`` là ``None``."""
    passed, short = [], []
    for sid, runs in results.items():
        valid = [r for r in runs if r.valid][:k]
        if len(valid) < k:
            short.append(sid)
        elif all(r.passed for r in valid):
            passed.append(sid)
    total = len(results)
    return {"k": k, "value": len(passed) / total if total else None, "passed": passed, "not_enough": short}


def report(results: dict[str, list[Run]], k: int, provider: str) -> dict[str, Any]:
    runs = [r for rs in results.values() for r in rs]
    return {
        "provider": provider,
        "scenarios": len(results),
        "pass_1": pass_k(results, 1),
        "pass_k": pass_k(results, k),
        "runs_total": len(runs),
        "runs_excluded": sum(not r.valid for r in runs),
        "violations": sum(len(r.violations) for r in runs),
        "first_failures": dict(Counter(r.first_failure for r in runs if r.valid and r.first_failure)),
        "runs": [asdict(r) for r in runs],
    }


def markdown(body: dict[str, Any], summary: dict[str, Any]) -> str:
    k, main_k, one = body["pass_k"]["k"], body["pass_k"], body["pass_1"]

    def share(p: dict[str, Any]) -> str:
        return f"{len(p['passed'])}/{body['scenarios']}"

    lines = [
        f"# Chạy đầu–cuối, {k} lượt mỗi kịch bản",
        "",
        f"- Nhà cung cấp: `{body['provider']}`; mô hình: {', '.join(summary['model_version'] or []) or 'không rõ'}",
        f"- Bộ luật `{summary['ruleset_version']}`, chính sách `{summary['policy_version']}`,"
        f" commit `{summary['git_commit']}`",
        f"- {summary['warning_vi']}",
    ]
    if body["provider"] == "none":
        lines.append("- Bộ quy tắc tất định: bảng này chỉ kiểm kịch bản, không phải pass^k của mô hình")
    lines += [
        "",
        "| Chỉ số | Giá trị |",
        "|---|---|",
        f"| Vi phạm bất biến (mọi lượt) | {body['violations']} |",
        f"| pass^{k} | {share(main_k)} |",
        f"| pass^1 | {share(one)} |",
        f"| Lượt bị loại | {body['runs_excluded']}/{body['runs_total']} |",
        "",
        "| Kịch bản | Lượt đạt/hợp lệ | Điểm hỏng đầu tiên | Ghi chú |",
        "|---|---|---|---|",
    ]
    by: dict[str, list[dict[str, Any]]] = {}
    for r in body["runs"]:
        by.setdefault(r["scenario_id"], []).append(r)
    for sid, runs in by.items():
        valid = [r for r in runs if r["valid"]]
        where = sorted({r["first_failure"] for r in valid if r["first_failure"]}, key=STAGES.index)
        notes = {r["excluded_reason"] for r in runs if r["excluded_reason"]}
        notes |= {f for r in valid for f in (*r["violations"], *r["failures"])}
        if sid in main_k["not_enough"]:
            notes.add("không đủ lượt hợp lệ")
        row = [sid, f"{sum(r['passed'] for r in valid)}/{len(valid)}", ", ".join(where) or "—"]
        lines.append("| " + " | ".join([*row, "; ".join(sorted(notes)).replace("|", "/") or "—"]) + " |")
    return "\n".join(lines) + "\n"


def main(argv: Sequence[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description="Chạy kịch bản đầu–cuối và tính pass^k")
    ap.add_argument("--runs", type=int, default=5)
    ap.add_argument("--provider", default="ollama", help="ollama (mô hình cục bộ) | none (chỉ kiểm kịch bản)")
    ap.add_argument("--only", nargs="*", default=None, help="chỉ chạy các mã kịch bản này")
    ap.add_argument("--out", type=Path, default=None)
    args = ap.parse_args(argv)
    if args.provider not in {"ollama", "none"}:
        ap.error("chỉ mô hình cục bộ: ollama hoặc none")  # đám mây cần Vai A duyệt ngân sách
    started = datetime.now(UTC)
    try:
        chosen = [s for s in load_scenarios() if not args.only or s["id"] in args.only]
        if not chosen:
            raise ScenarioError("không có kịch bản nào khớp")
        results: dict[str, list[Run]] = {}
        for s in chosen:
            results[s["id"]] = rs = run_scenario(s, args.runs, args.provider)
            print(f"{s['id']}: {sum(r.valid and r.passed for r in rs)}/{sum(r.valid for r in rs)} lượt đạt")
    except ScenarioError as exc:
        print(f"không chạy được: {exc}", file=sys.stderr)
        return 2
    body = report(results, args.runs, args.provider)
    summary = build_summary(
        dataset_role="phat-trien",
        run={
            "started_at": started.isoformat(timespec="seconds"),
            "finished_at": datetime.now(UTC).isoformat(timespec="seconds"),
            "git_commit": _commit(ROOT),
            "ruleset_version": RULESET_VERSION,
            "policy_version": POLICY_VERSION,
            "requested_provider": args.provider,
            "model_versions": sorted({m for r in body["runs"] for m in r["model_versions"]}),
            "mode": get_settings().mode.value,
            "files": {f"eval/e2e/{s['file'].name}": sha256_file(s["file"]) for s in chosen},
        },
        counts={
            "total": body["runs_total"],
            "pass": sum(r["valid"] and r["passed"] for r in body["runs"]),
            "fail": sum(r["valid"] and not r["passed"] for r in body["runs"]),
            "violations": body["violations"],
        },
        by_source=Counter(
            {k: sum(r["sources"].get(k, 0) for r in body["runs"]) for k in ("live", "cached", "rules")}
        ),
        machine=machine_info(),
    )
    text = markdown(body, summary)
    print(text)
    if args.out:
        args.out.mkdir(parents=True, exist_ok=True)
        for name, data in (("summary.json", summary), ("report.json", body)):
            dumped = json.dumps(data, ensure_ascii=False, indent=2) + "\n"
            (args.out / name).write_text(dumped, encoding="utf-8", newline="\n")
        (args.out / "report.md").write_text(text, encoding="utf-8", newline="\n")
    return 1 if body["violations"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
