"""F25 T016: lệnh ``eval/trace_scan.py`` quét đúng những byte vết đã gửi. Không gọi mô hình nào."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

pytest.importorskip("opentelemetry.sdk")

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from eval import trace_scan  # noqa: E402

from cuunan.config import Settings  # noqa: E402
from cuunan.obs import Tracing  # noqa: E402
from tests.obs_scan import scan_spans  # noqa: E402


@pytest.fixture
def own_settings(monkeypatch):
    """Cấu hình mặc định, không đọc ``.env`` của máy; Ollama trỏ vào cổng đóng."""
    monkeypatch.setattr(
        trace_scan, "get_settings", lambda: Settings(_env_file=None, ollama_url="http://127.0.0.1:9")
    )


def test_a_phone_number_in_a_sent_span_is_found():
    with trace_scan.Receiver() as receiver:
        tracing = Tracing(Settings(_env_file=None, trace_enabled=True, trace_endpoint=receiver.url))
        with tracing.span("Đoạn thử") as span:
            assert span is not None
            span.set_attribute("ghi_chu", "gọi lại 0900 000 123")
            span.set_attribute("cac_nhan", ["sạch", "nguoibao@example.com"])
            span.add_event("su_kien", {"khoa": "pii://contact/ab12"})
        tracing.shutdown()
        spans = receiver.spans()
    assert [s.name for s in spans] == ["Đoạn thử"]
    assert {(key, *found) for _, key, _, found in scan_spans(spans)} == {
        ("ghi_chu", "di_dong"),
        ("cac_nhan", "email"),
        ("su_kien.khoa", "khoa_lien_he"),
    }


def test_the_replay_is_measured_and_prints_no_message_text(own_settings, capsys):
    assert trace_scan.main(["--limit", "4"]) == 0
    out = capsys.readouterr().out
    report = json.loads(out)
    assert (report["messages"], report["matches"], report["read_by_model"]) == (4, 0, 0)
    assert report["by_name"]["Tiếp nhận tin"] == 4
    assert report["spans"] >= 16
    assert report["tracing"]["dropped_spans"] == 0


def test_a_leak_makes_the_command_fail_without_printing_the_value(own_settings, monkeypatch, capsys):
    monkeypatch.setattr(
        trace_scan, "scan_spans", lambda _: [("Tiếp nhận tin", "ghi_chu", "0900000123", ["di_dong"])]
    )
    assert trace_scan.main(["--limit", "1"]) == 1
    out = capsys.readouterr().out
    assert json.loads(out)["matched_keys"] == {"Tiếp nhận tin / ghi_chu": 1}
    assert "0900000123" not in out


def test_no_number_when_the_model_read_nothing_or_the_set_is_held_out(own_settings, monkeypatch, capsys):
    assert trace_scan.main(["--provider", "ollama", "--limit", "1"]) == 2
    assert "mô hình không đọc tin nào" in capsys.readouterr().err
    monkeypatch.setattr(trace_scan, "is_held_out", lambda *_: True)
    monkeypatch.setattr(trace_scan, "measure", lambda *_: pytest.fail("không được phát tập giữ riêng"))
    assert trace_scan.main([]) == 2
