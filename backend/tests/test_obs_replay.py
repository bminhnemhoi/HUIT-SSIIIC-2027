"""F25 T018: tracing must preserve the decisions and ledger from an S1 replay."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

import pytest

from cuunan.config import REPO_ROOT, LlmProvider, OperatingMode, Settings
from cuunan.domain.enums import ActorKind
from cuunan.replay import cli
from cuunan.replay.scenario import Scenario
from cuunan.service import CommandCenter

S1 = "S1-dong-dak-lak-2025-11"
TRACE_ENDPOINT = "http://127.0.0.1:4318/v1/traces"


@dataclass(frozen=True)
class ReplaySnapshot:
    outcomes: dict[str, tuple[datetime, str, str | None]]
    ledger_count: int
    actions: tuple[str, ...]


def _replay(
    monkeypatch: pytest.MonkeyPatch,
    state_dir: Path,
    *,
    trace_enabled: bool = False,
    after_replay: Callable[[CommandCenter], None] | None = None,
) -> ReplaySnapshot:
    settings = Settings(
        _env_file=None,
        data_dir=REPO_ROOT / "data",
        state_dir=state_dir,
        persist_ledger=False,
        llm_cache_path=state_dir / "llm-cache.json",
        llm_provider=LlmProvider.NONE,
        mode=OperatingMode.OFFLINE,
    )
    if "trace_enabled" in Settings.model_fields:
        settings = settings.model_copy(
            update={"trace_enabled": trace_enabled, "trace_endpoint": TRACE_ENDPOINT}
        )

    snapshots: list[ReplaySnapshot] = []

    def capture(
        center: CommandCenter, scenario: Scenario, **_: object
    ) -> dict[str, int]:  # arrivals= của F04
        if after_replay is not None:
            after_replay(center)
        outcomes = {}
        for message in center.store.messages.values():
            assert message.source_ref is not None
            incident = center.store.incidents[center.store.msg_to_incident[message.msg_id]]
            priority = incident.triage.category.value if incident.triage else None
            outcomes[message.source_ref] = (message.received_at, incident.state.value, priority)
        assert len(scenario.messages) == 77
        assert {source: outcome[0] for source, outcome in outcomes.items()} == {
            message.msg_id: scenario.at(message) for message in scenario.messages
        }
        assert center.ledger.verify()
        snapshots.append(
            ReplaySnapshot(outcomes, len(center.ledger), tuple(entry.action for entry in center.ledger))
        )
        return {"messages": len(outcomes)}

    with monkeypatch.context() as patch:
        patch.setattr(cli, "get_settings", lambda: settings)
        patch.setattr(cli, "evaluate", capture)
        assert cli.main(["--scenario", S1, "--provider", "none", "--json"]) == 0
    (snapshot,) = snapshots
    return snapshot


def _assert_same_outcome(disabled: ReplaySnapshot, enabled: ReplaySnapshot) -> None:
    assert enabled.outcomes == disabled.outcomes
    assert enabled.ledger_count == disabled.ledger_count, "Số bản ghi nhật ký thay đổi"
    assert enabled.actions == disabled.actions


@pytest.mark.xfail(
    "trace_enabled" not in Settings.model_fields,
    raises=AssertionError,
    strict=True,
    reason="F25 T005 chưa có cấu hình bật/tắt truy vết",
)
def test_s1_same_outcome_with_and_without_tracing(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    assert "trace_enabled" in Settings.model_fields
    from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
    from opentelemetry.sdk.trace.export import SpanExportResult

    span_names: list[str] = []

    def export(_exporter, spans):
        span_names.extend(span.name for span in spans)
        return SpanExportResult.SUCCESS

    monkeypatch.setattr(OTLPSpanExporter, "export", export)
    disabled = _replay(monkeypatch, tmp_path / "disabled")
    assert not span_names
    enabled = _replay(monkeypatch, tmp_path / "enabled", trace_enabled=True)
    assert "Tiếp nhận tin" in span_names
    _assert_same_outcome(disabled, enabled)


def test_replay_comparison_rejects_one_extra_trace_ledger_entry(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    def write_unexpected_trace_entry(center: CommandCenter) -> None:
        center.ledger.append(
            actor_kind=ActorKind.SYSTEM, actor_id="fixture", action="TRACE:FIXTURE", at=center.now()
        )

    baseline = _replay(monkeypatch, tmp_path / "baseline")
    with_extra_entry = _replay(monkeypatch, tmp_path / "mutation", after_replay=write_unexpected_trace_entry)
    assert with_extra_entry.ledger_count == baseline.ledger_count + 1
    with pytest.raises(AssertionError, match="Số bản ghi nhật ký thay đổi"):
        _assert_same_outcome(baseline, with_extra_entry)
