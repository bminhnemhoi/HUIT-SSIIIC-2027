"""Lược đồ CSDL thí điểm (infra/db/schema.sql) phải khớp enum của miền — chống lệch hợp đồng dữ liệu."""

import re
import typing
from enum import Enum
from pathlib import Path

import pytest

from cuunan.domain import enums
from cuunan.domain.models import DispatchPlan

SCHEMA = Path(__file__).resolve().parents[2] / "infra" / "db" / "schema.sql"
_ENUM = re.compile(r"CREATE TYPE (\w+) AS ENUM \(([^;]*?)\);", re.S)

PAIRS: dict[str, type[Enum]] = {
    "channel": enums.Channel,
    "sender_kind": enums.SenderKind,
    "hazard": enums.Hazard,
    "vulnerable": enums.Vulnerable,
    "water_trend": enums.WaterTrend,
    "location_resolution": enums.LocationResolution,
    "priority": enums.Priority,
    "incident_state": enums.IncidentState,
    "evidence_type": enums.EvidenceType,
    "callback_result": enums.CallbackResult,
    "team_mode": enums.TeamMode,
    "team_status": enums.TeamStatus,
    "actor_kind": enums.ActorKind,
    "app_role": enums.Role,
    "result_source": enums.ResultSource,
    "verdict": enums.Verdict,
}


def _sql_enums() -> dict[str, list[str]]:
    text = SCHEMA.read_text(encoding="utf-8")
    return {name: re.findall(r"'([^']+)'", body) for name, body in _ENUM.findall(text)}


@pytest.mark.parametrize(("sql_name", "enum"), PAIRS.items())
def test_sql_enum_matches_domain(sql_name, enum):
    assert _sql_enums()[sql_name] == [m.value for m in enum]


def test_plan_status_matches_model_literal():
    literal = typing.get_args(DispatchPlan.model_fields["status"].annotation)
    assert _sql_enums()["plan_status"] == list(literal)


def test_every_sql_enum_is_checked():
    assert set(_sql_enums()) == set(PAIRS) | {"plan_status"}


def test_ledger_is_append_only_in_sql():
    text = SCHEMA.read_text(encoding="utf-8")
    assert "BEFORE UPDATE OR DELETE ON audit_log" in text
    assert "BEFORE TRUNCATE ON audit_log" in text


def test_voice_audio_table_and_transcript_column():
    """F20 T044: âm thanh nằm ở pii.audio (tách khỏi bảng tin); bản phiên âm là cột report.transcript."""
    sql = SCHEMA.read_text(encoding="utf-8")
    table = re.search(r"CREATE TABLE pii\.audio \((.*?)\n\);", sql, re.S)
    assert table, "thiếu bảng pii.audio"
    for col in ("audio_ref", "sha256", "mime", "duration_s", "audio_enc", "purge_after", "purged_at"):
        assert col in table.group(1), col
    assert re.search(r"CREATE TABLE report \(.*?\btranscript\s+jsonb", sql, re.S)
    assert "pii.audio TO cuunan_pii" in sql


def test_report_transcript_column_is_redacted_only():
    """Bản phiên âm lưu ở bảng tin phải là bản đã che số; bản thô không có cột nào để nằm (AC-F20-19)."""
    sql = SCHEMA.read_text(encoding="utf-8")
    line = next(ln for ln in sql.splitlines() if re.match(r"\s+transcript\s+jsonb", ln))
    assert "đã che số" in line
    assert not re.search(r"transcript_raw|raw_transcript", sql)
