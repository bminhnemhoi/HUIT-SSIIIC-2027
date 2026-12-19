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


def _table_definition(sql: str, table: str) -> str:
    match = re.search(rf"^CREATE TABLE {table}\s*\((.*?)^\);", sql, flags=re.M | re.S)
    assert match is not None, f"thiếu bảng {table}"
    body = re.sub(r"--[^\n]*", "", match[1])
    return " ".join(body.split())


@pytest.mark.parametrize(
    ("table", "columns", "constraints"),
    [
        (
            "intake_inbox",
            ("msg_id", "received_at", "process_rank", "claimed_at", "processed_at", "attempts", "last_error"),
            (
                "msg_id text PRIMARY KEY REFERENCES report (report_id)",
                "CHECK (process_rank IN (0, 1))",
                "CHECK (attempts >= 0)",
            ),
        ),
        (
            "intake_receipt",
            ("ticket_code", "msg_id", "issued_at", "incident_id", "is_primary"),
            (
                "ticket_code text PRIMARY KEY",
                "msg_id text NOT NULL UNIQUE REFERENCES report (report_id)",
                "incident_id text REFERENCES incident (incident_id)",
                "CHECK (NOT is_primary OR incident_id IS NOT NULL)",
            ),
        ),
        (
            "intake_idempotency",
            ("channel", "idem_key", "msg_id", "created_at", "first_seen_at"),
            (
                "PRIMARY KEY (channel, idem_key)",
                "msg_id text NOT NULL REFERENCES report (report_id)",
                "created_at timestamptz NOT NULL DEFAULT now()",
                "first_seen_at timestamptz GENERATED ALWAYS AS (created_at) STORED",
            ),
        ),
        (
            "channel_cursor",
            ("channel", "last_update_id", "updated_at"),
            ("channel channel PRIMARY KEY", "last_update_id text NOT NULL"),
        ),
    ],
)
def test_f05_intake_sql_tables(table, columns, constraints):
    body = _table_definition(SCHEMA.read_text(encoding="utf-8"), table)
    assert all(re.search(rf"(?:^|, ){column}\s+\w+", body) for column in columns)
    for constraint in constraints:
        assert constraint in body, f"{table}: thiếu {constraint}"


def test_f05_intake_sql_indexes():
    text = SCHEMA.read_text(encoding="utf-8")
    sql = " ".join(re.sub(r"--[^\n]*", "", text).split())
    assert re.search(
        r"CREATE INDEX \w+ ON intake_inbox \(process_rank, received_at, seq\) WHERE processed_at IS NULL;",
        sql,
    ), "cần chỉ mục theo thứ tự lấy tin chưa xử lý"
    assert re.search(r"CREATE UNIQUE INDEX \w+ ON intake_receipt \(incident_id\) WHERE is_primary;", sql), (
        "mỗi sự vụ chỉ có một biên nhận chính"
    )
    assert re.search(r"CREATE INDEX \w+ ON intake_idempotency \(created_at\);", sql), (
        "cần chỉ mục để dọn khóa cũ"
    )
    assert "GRANT DELETE ON intake_idempotency TO cuunan_app;" in sql


def test_f05_inbox_keeps_reported_location_before_extraction():
    body = _table_definition(SCHEMA.read_text(encoding="utf-8"), "intake_inbox")
    assert "reported_location jsonb" in body
    assert "reported_location IS NULL OR" in body
    for field in ("lat", "lon", "accuracy_m", "source"):
        assert f"'{field}'" in body
    assert "IN ('pin', 'device')" in body


def test_f05_idempotency_keeps_sha256_request_fingerprint():
    body = _table_definition(SCHEMA.read_text(encoding="utf-8"), "intake_idempotency")
    assert "request_fingerprint text NOT NULL" in body
    assert "request_fingerprint ~ '^[0-9a-f]{64}$'" in body


def test_f05_inbox_has_unique_generated_arrival_sequence():
    body = _table_definition(SCHEMA.read_text(encoding="utf-8"), "intake_inbox")
    assert "seq bigint GENERATED ALWAYS AS IDENTITY UNIQUE" in body
