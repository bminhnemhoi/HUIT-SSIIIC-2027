"""Run F27 T061 against the disposable PostgreSQL database from CI."""

import os
import subprocess
from pathlib import Path

import pytest

SCHEMA = Path(__file__).resolve().parents[2] / "infra" / "db" / "schema.sql"


@pytest.fixture
def run_schema_sql():
    url = os.environ.get("CUUNAN_TEST_DB_URL")
    if not url:
        pytest.skip("CUUNAN_TEST_DB_URL chưa được cấu hình")
    schema = SCHEMA.read_text(encoding="utf-8")

    def run(sql):
        # Roll back fixture rows, the schema and any roles created by this test.
        result = subprocess.run(
            ["psql", "-X", "-qAt", "-v", "ON_ERROR_STOP=1", "--dbname", url],
            input=f"BEGIN;\n{schema}\n{sql}\nROLLBACK;\n",
            capture_output=True,
            encoding="utf-8",
            env={**os.environ, "PGCLIENTENCODING": "UTF8", "PGCONNECT_TIMEOUT": "10"},
            timeout=60,
            check=False,
        )
        assert result.returncode == 0, result.stderr
        return result.stdout.strip()

    return run


def test_schema_applies_on_real_db(run_schema_sql):
    assert run_schema_sql("SELECT to_regclass('cuunan.audit_log') IS NOT NULL;") == "t"


@pytest.mark.parametrize(
    ("operation", "statement"),
    [
        ("UPDATE", "UPDATE audit_log SET action = 'changed' WHERE seq = 0"),
        ("DELETE", "DELETE FROM audit_log WHERE seq = 0"),
        ("TRUNCATE", "TRUNCATE audit_log"),
    ],
)
def test_audit_log_rejects_update_on_real_db(run_schema_sql, operation, statement):
    run_schema_sql(
        f"""
        INSERT INTO audit_log (seq, at, actor_kind, actor_id, action, ruleset_version, prev_hash, hash, entry_json)
          VALUES (0, now(), 'system', 'fixture', 'fixture', 'test', repeat('0', 64), repeat('a', 64), '{{}}');
        DO $$
        BEGIN
          {statement};
          RAISE EXCEPTION 'audit_log allowed {operation}';
        EXCEPTION WHEN raise_exception THEN
          IF SQLERRM NOT LIKE '%(bất biến I7): không được {operation}%' THEN
            RAISE;
          END IF;
        END $$;
        """
    )


def test_assignment_requires_approval_on_real_db(run_schema_sql):
    run_schema_sql(
        """
        INSERT INTO team (team_id, name, mode, capacity, position)
          VALUES ('team-fixture', 'fixture', 'di_bo', 4, ST_SetSRID(ST_MakePoint(108, 12), 4326));
        INSERT INTO incident (incident_id, state, location, first_reported_at, last_update_at)
          VALUES ('inc-fixture', 'PROPOSED', '{}', now(), now());
        DO $$
        BEGIN
          UPDATE incident SET state = 'ASSIGNED', assigned_team_id = 'team-fixture'
            WHERE incident_id = 'inc-fixture';
          RAISE EXCEPTION 'ASSIGNED without approval';
        EXCEPTION WHEN raise_exception THEN
          IF SQLERRM NOT LIKE 'I1:%' THEN
            RAISE;
          END IF;
        END $$;
        """
    )
