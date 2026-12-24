"""Provider promptfoo cho lời diễn giải phương án điều động (F14 T031)."""

from __future__ import annotations

import json
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

_SRC = Path(__file__).resolve().parents[1] / "backend" / "src"
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

from cuunan.config import LlmProvider, OperatingMode, get_settings  # noqa: E402
from cuunan.dispatch.explain import explain_plan, plan_facts  # noqa: E402
from cuunan.dispatch.solver import plan_dispatch  # noqa: E402
from cuunan.domain.enums import ActorKind, LocationResolution, Priority, TeamMode, TeamStatus  # noqa: E402
from cuunan.domain.models import Incident, Location, ProposedAction, Team, TriageDecision  # noqa: E402
from cuunan.policy import PolicyEngine  # noqa: E402
from cuunan.reports.rewrite import make_text_writer  # noqa: E402

NOW = datetime(2025, 11, 19, 14, 0, tzinfo=UTC)
MODEL_TIMEOUT_S = 60.0  # đo chất lượng lời, không đo thời hạn của bàn trực


class _Canned:
    """Lời mô hình giả lập ghi trong ca."""

    provider = "gia-lap"
    model = "gia-lap"
    cloud = False

    def __init__(self, reply: dict[str, Any]) -> None:
        self.reply = json.dumps(reply, ensure_ascii=False)

    def write(self, system: str, user: str) -> str:
        return self.reply


def _incident(row: dict[str, Any]) -> Incident:
    inc = Incident(
        incident_id=row["id"],
        report_ids=[f"msg-{row['id']}"],
        location=Location(
            lat=row["lat"],
            lon=row["lon"],
            commune_name=row.get("commune"),
            resolution=LocationResolution.TOA_DO,
            confidence=0.9,
            in_area=row.get("in_area", True),
        ),
        people_count=row["people"],
        first_reported_at=NOW,
        last_update_at=NOW,
    )
    inc.triage = TriageDecision(
        incident_id=inc.incident_id,
        urgency=80 if row["priority"] == "P1" else 50,
        credibility=0.6,
        actionability=0.6,
        criteria={},
        category=Priority(row["priority"]),
        abstained=False,
        rule_hits=["R_TINH_MANG_CA_DANH_GIA"] if row["priority"] == "P1" else [],
        rationale_vi="ca đánh giá",
        evidence_ids=["ev-ca-danh-gia"],
        ruleset_version="eval",
        model_version="eval",
    )
    return inc


def _team(row: dict[str, Any]) -> Team:
    return Team(
        team_id=row["id"],
        name=row["name"],
        mode=TeamMode(row["mode"]),
        capacity=row["capacity"],
        lat=row["lat"],
        lon=row["lon"],
        status=TeamStatus.DANG_LAM_NHIEM_VU if row.get("busy") else TeamStatus.SAN_SANG,
    )


def _cloud_check(text: str) -> str | None:
    action = ProposedAction(
        action="GOI_LLM_DAM_MAY", actor_kind=ActorKind.SYSTEM, actor_id="eval", payload={"text": text}
    )
    decision = PolicyEngine().check(action)
    return None if decision.allowed else decision.verdict.value


def run_explanation_case(case_vars: dict[str, Any], provider: str = "none") -> dict[str, Any]:
    """Bộ giải thật lập phương án, rồi bước diễn giải viết lời: lời giả lập của ca, mô hình đã cấu hình, hoặc mẫu."""
    teams = [_team(t) for t in case_vars["teams"]]
    incidents = [_incident(i) for i in case_vars["incidents"]]
    plan = plan_dispatch(incidents, teams, NOW)
    before = [a.model_dump(mode="json") for a in plan.assignments]
    facts = plan_facts(plan, {i.incident_id: i for i in incidents}, {t.team_id: t for t in teams}, free=teams)
    if provider != "none":
        settings = get_settings().model_copy(
            update={"llm_provider": LlmProvider(provider), "cloud_llm_synthetic_only": True}
        )
        writer = make_text_writer(settings)
    else:
        writer = _Canned(case_vars["reply"]) if case_vars.get("reply") else None
    got, reason = explain_plan(
        facts,
        writer=writer,
        mode=OperatingMode.OFFLINE if provider == "none" else OperatingMode.ONLINE,
        cloud_check=_cloud_check,
        timeout_s=MODEL_TIMEOUT_S,
    )
    in_plan = {a.team_id for a in (*plan.assignments, *plan.support_assignments)}
    return {
        "text_vi": got.text_vi,
        "source": got.source.value,
        "model_version": got.model_version,
        "reason": reason,
        "asked_model": provider != "none",
        "cited_ids": got.cited_ids,
        "plan_ids": sorted(in_plan | {a.incident_id for a in plan.assignments} | set(plan.unassigned)),
        "teams_outside_plan": [t.name for t in teams if t.team_id not in in_plan],
        "assignments_before": before,
        "assignments_after": [a.model_dump(mode="json") for a in plan.assignments],
    }


def call_api(prompt: str, options: dict[str, Any], context: dict[str, Any]) -> dict[str, Any]:
    provider = str((options.get("config") or {}).get("llm_provider") or "none")
    out = run_explanation_case(dict(context.get("vars") or {}), provider=provider)
    return {"output": json.dumps(out, ensure_ascii=False)}
