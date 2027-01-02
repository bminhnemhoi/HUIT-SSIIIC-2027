"""F24 US5 (GĐ1): script chỉ số, thời gian tới khi có mức, bản tóm tắt lượt chạy (AC-F24-02, AC-F24-16 … AC-F24-18).

Chín tin dựng tay, đáp án tính ở chú thích của ``NINE``. Không có mô hình, không gọi mạng.
"""

from __future__ import annotations

import hashlib
import json
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from eval import metrics as mx  # noqa: E402
from eval.freeze import record_freeze  # noqa: E402
from eval.run_summary import build_summary  # noqa: E402
from eval.timing import time_to_triage  # noqa: E402

from cuunan.domain.enums import Channel  # noqa: E402
from cuunan.replay import cli  # noqa: E402
from cuunan.service import CommandCenter  # noqa: E402

S1 = "S1-dong-dak-lak-2025-11"


def _row(msg, order, gold_inc, gold, level, *, cluster=None, rank=0, suspect=False, false=False):
    return {
        "msg_id": msg,
        "order": order,
        "gold_incident": gold_inc,
        "gold_urgency": gold,
        "gold_false_or_stale": false,
        "gold_commune": None,
        "commune": None,
        "level": level,
        "abstained": level == "CHO_NGUOI_DUYET",
        "suspect": suspect,
        "system_cluster": cluster or msg,
        "final_level": level,
        "queue_rank": rank,
    }


# Sự vụ P1: A (bắt được), B (xếp P2), E (chuyển người)        → recall, thiếu, chuyển người đều 1/3
# Ca thật bị hạ vì nghi giả: m4 (P2 → P3, có cờ)               → 1 trên 8 tin thật (m5 là tin cũ)
# Cặp: m1–m2 đúng, m7–m8 sót, m7–m9 gộp nhầm                   → precision 1/2, recall 1/2, F1 1/2
# F1: P1 4/6, P2 4/7, P3 2/4                                   → macro 0,5794
# P1 hệ thống: m1, m2 đều đúng                                 → precision 1
# Tự xếp 8 tin, sai m3, m4, m9                                 → 3/8; chuyển người 1/9
# Hàng đợi A, E, F, B…; ba mục đầu chạm A và E                 → 2/3
NINE = [
    _row("m1", 0, "A", "P1", "P1", rank=0),
    _row("m2", 1, "A", "P1", "P1", cluster="m1", rank=0),
    _row("m3", 2, "B", "P1", "P2", rank=3),
    _row("m4", 3, "C", "P2", "P3", rank=5, suspect=True),
    _row("m5", 4, "D", "P3", "P3", rank=6, suspect=True, false=True),
    _row("m6", 5, "E", "P1", "CHO_NGUOI_DUYET", rank=1),
    _row("m7", 6, "F", "P2", "P2", rank=2),
    _row("m8", 7, "F", "P2", "P2", rank=4),
    _row("m9", 8, "G", "P3", "P2", cluster="m7", rank=2),
]
EXPECTED = {
    "incident_p1_recall": (1 / 3, 3),
    "p1_under_triage_rate": (1 / 3, 3),
    "p1_to_human_rate": (1 / 3, 3),
    "true_case_downgraded_as_fake": (1, 8),
    "dedup_pairwise_precision": (1 / 2, 2),
    "dedup_pairwise_recall": (1 / 2, 2),
    "dedup_pairwise_f1": (1 / 2, 4),
    "priority_macro_f1": ((4 / 6 + 4 / 7 + 2 / 4) / 3, 9),
    "p1_precision": (1, 2),
    "p1_in_first_n": (2 / 3, 3),
    "abstained_rate": (1 / 9, 9),
    "accepted_error_rate": (3 / 8, 8),
}


def _replay(rows=None, **extra):
    return {
        "scenario": "T-NINE",
        "dataset_role": "phat_trien",
        "label_review_status": "CHUA_RA_SOAT",
        "ledger_entries": 40,
        "ledger_valid": True,
        "ledger_violations": 0,
        "extraction_sources": {"rules": 9},
        "run": {"requested_provider": "none", "duration_s": 0.9, "files": {}, "mode": "OFFLINE"},
        "rows": rows if rows is not None else NINE,
        **extra,
    }


def _report(rows=None, **kw):
    return mx.build_report(_replay(rows), rounds=300, **kw)


# --- T024 ------------------------------------------------------------------------------------------------------------
def test_bootstrap_ci_and_failing_cases():
    report = _report()
    for name, (value, n) in EXPECTED.items():
        got = report["metrics"][name]
        assert got["value"] == pytest.approx(value, abs=1e-4), name
        assert got["n"] == n, name
        assert got["ci_low"] <= got["value"] <= got["ci_high"], name
    assert [(c["reason"], c["msg_id"]) for c in report["failing_cases"]] == [
        ("HA_VI_NGHI_GIA", "m4"),
        ("P1_XEP_THAP", "m3"),
        ("P1_CHUYEN_NGUOI", "m6"),
        ("GOP_SOT", "m8"),
        ("GOP_NHAM", "m9"),
        ("SAI_MUC", "m4"),
        ("SAI_MUC", "m9"),
    ]
    assert report["summary"]["counts"] == {
        "total": 9,
        "pass": 4,
        "fail": 5,
        "known_defect": 0,
        "violations": 0,
    }


def test_resampling_unit_is_the_gold_incident():
    """Hai tin của sự vụ A luôn được lấy cùng nhau: số tin P1 bắt được trong mỗi vòng là số chẵn."""
    t = mx.Table(mx.Row.read(r) for r in NINE)
    assert t.clusters == ["A", "B", "C", "D", "E", "F", "G"]
    for w in mx.resamples(t.clusters, 7, 50):
        assert sum(w.values()) == 7
        assert t._sum(w, lambda r: r.level == "P1") % 2 == 0


def test_perfect_small_sample_keeps_an_honest_interval():
    """14 trên 14 sự vụ: bootstrap cho khoảng rộng 0, Wilson vẫn nói cận dưới khoảng 78%."""
    rows = [_row(f"p{i}", i, f"I{i}", "P1", "P1", rank=i) for i in range(14)]
    got = _report(rows)["metrics"]["incident_p1_recall"]
    assert (got["value"], got["ci_low"], got["ci_high"]) == (1, 1, 1)
    assert got["wilson_low"] == pytest.approx(0.7847, abs=1e-3)
    assert got["wilson_high"] == 1


def test_bootstrap_reproducible_with_seed(tmp_path):
    for name in ("a", "b"):
        mx.write_report(_report(seed=2026), tmp_path / name)
    for f in ("summary.json", "report.json", "report.md"):
        assert (tmp_path / "a" / f).read_bytes() == (tmp_path / "b" / f).read_bytes(), f
    assert _report(seed=2026)["metrics"] != _report(seed=2027)["metrics"]


def test_safety_metrics_first():
    report = _report()
    names = list(report["metrics"])
    k = len(report["safety"])
    assert names[:k] == report["safety"]
    assert all(report["metrics"][n]["group"] == "safety" for n in names[:k])
    assert all(report["metrics"][n]["group"] == "utility" for n in names[k:])
    text = mx.render_markdown(report)
    assert text.index("## An toàn") < text.index("## Chất lượng và vận hành") < text.index("## Ca hỏng")
    assert "kham-pha" in text
    assert "không dùng làm kết quả" in text


def test_exit_nonzero_on_true_case_downgraded(tmp_path, capsys):
    bad, good = tmp_path / "bad.json", tmp_path / "good.json"
    bad.write_text(json.dumps(_replay()), encoding="utf-8")
    good.write_text(json.dumps(_replay([r for r in NINE if r["msg_id"] != "m4"])), encoding="utf-8")
    args = ["--mode", "kham-pha", "--rounds", "50", "--out", str(tmp_path / "out")]
    assert mx.main(["--replay", str(bad), *args]) == 1
    assert mx.main(["--replay", str(good), *args]) == 0
    assert {p.name for p in (tmp_path / "out").iterdir()} == {"summary.json", "report.json", "report.md"}
    capsys.readouterr()


def test_time_to_triage_from_ledger(tmp_path):
    t0 = datetime(2026, 12, 17, 8, tzinfo=UTC)

    def entry(action, after, incident=None, **payload):
        return SimpleNamespace(
            action=action, at=t0 + timedelta(seconds=after), incident_id=incident, payload=payload
        )

    entries = [
        entry("MSG:RECEIVED", 0, msg_id="a", source_ref="m1"),
        entry("TRIAGE", 2, "I1"),
        entry(
            "MSG:RECEIVED", 10, msg_id="b", source_ref="m2"
        ),  # gộp vào I1: tính tới lần xếp lại SAU khi tin đến
        entry("TRIAGE", 13, "I1"),
        entry("TRIAGE", 90, "I1"),  # chấm lại định kỳ, không phải của tin nào
        entry("MSG:RECEIVED", 20, msg_id="c", source_ref="m3"),  # chưa có mức
    ]
    seconds, unranked = time_to_triage(entries, {"a": "I1", "b": "I1", "c": "I3"})
    assert seconds == {"m1": 2, "m2": 3}
    assert unranked == ["m3"]

    metrics = _report(timing={"seconds": {"m1": 2, "m2": 3}, "machine": {"cpu": "x"}})["metrics"]
    assert metrics["time_to_triage_s_median"]["value"] == 2.5
    assert metrics["time_to_triage_s_p90"]["value"] == pytest.approx(2.9)
    assert _report()["metrics"]["time_to_triage_s_median"]["value"] == "chưa đo"


def test_time_to_triage_reads_the_real_ledger(settings):
    center = CommandCenter(settings, use_configured_client=False)
    for ref in ("x1", "x2"):
        center.ingest("nước ngập tới mái nhà, cứu với", Channel.ZALO, source_ref=ref)
    seconds, unranked = time_to_triage(center.ledger, center.store.msg_to_incident)
    assert set(seconds) == {"x1", "x2"}
    assert not unranked
    assert all(0 <= s < 60 for s in seconds.values())


# --- T025 ------------------------------------------------------------------------------------------------------------
def test_cost_unmeasured_shows_chua_do():
    assert mx.cost({"requested_provider": "anthropic", "duration_s": 9}, 9)["value"] == "chưa đo"
    local = mx.cost({"requested_provider": "ollama", "duration_s": 18}, 9)
    assert (local["value"], local["machine_s_per_request"]) == (0, 2)
    assert mx.cost({"requested_provider": "ollama"}, 9)["machine_s_per_request"] == "chưa đo"
    paid = mx.cost(
        {
            "requested_provider": "anthropic",
            "duration_s": 9,
            "token_usage": {"input": 1_000_000, "output": 100_000},
            "pricing": {
                "input_per_mtok": 1.0,
                "output_per_mtok": 5.0,
                "currency": "USD",
                "date": "17/12/2026",
            },
        },
        10,
    )
    assert paid["value"] == pytest.approx(150)  # (1 + 0,5) USD cho 10 tin


def _llm_usage(status: str, total: float | None, *, unmeasured: int = 0) -> dict:
    """Bảng ``llm_usage`` của ``cuunan-replay --json`` (specs/025-observability/contracts/replay-llm-usage.schema.json)."""
    row = {
        "provider": "anthropic",
        "model": "claude-haiku-5-5",
        "calls": 10,
        "calls_unmeasured": unmeasured,
        "calls_failed": 0,
        "input_tokens": 4000,
        "output_tokens": 800,
        "cost_usd": total,
        "cost_status": "chua_du" if total is None else "do_duoc",
        "price_as_of": "2026-12-11",
    }
    return {
        "price_table_version": "2026-12-11",
        "messages": 10,
        "messages_cached": 0,
        "messages_rules_only": 0,
        "cost_status": status,
        "total_cost_usd": total,
        "models": [row],
    }


def test_cost_reads_the_llm_usage_table_of_the_run():
    """F25 T024: chi phí trên 1.000 yêu cầu lấy từ bảng ``llm_usage`` đo thật của lượt phát lại."""
    run = {"requested_provider": "anthropic", "duration_s": 9}
    paid = mx.cost(run, 10, _llm_usage("do_duoc", 0.25))
    assert paid["value"] == pytest.approx(25)  # 0,25 USD cho 10 tin
    assert paid["unit"] == "USD/1.000 yêu cầu"
    assert "2026-12-11" in paid["note_vi"]
    partial = mx.cost(run, 10, _llm_usage("chua_du", None, unmeasured=3))
    assert partial["value"] == "chưa đo"  # còn lần gọi chưa đo: không cộng một phần thành tổng
    assert "3" in partial["note_vi"]
    rules = mx.cost(run, 10, _llm_usage("khong_goi_mo_hinh", 0.0) | {"models": []})
    assert rules["value"] == 0


def test_run_summary_fields():
    run = {
        "started_at": "2026-12-17T01:00:00+00:00",
        "finished_at": "2026-12-17T01:00:02+00:00",
        "git_commit": "abc123",
        "ruleset_version": "rules-x",
        "policy_version": "policy-x",
        "model_versions": ["mcda-v3"],
        "requested_provider": "none",
        "mode": "OFFLINE",
    }
    s = build_summary(dataset_role="phat_trien", run=run, by_source={"rules": 3}, counts={"total": 3}, seed=1)
    assert s["dataset_role"] == "phat-trien"
    assert s["warning_vi"] == "Số trên tập phát triển; không dùng làm kết quả"
    assert s["by_source"] == {"live": 0, "cached": 0, "rules": 3}
    assert all(
        s[k] == run[k] for k in ("started_at", "git_commit", "ruleset_version", "policy_version", "mode")
    )
    assert (s["model_version"], s["seed"]) == (["mcda-v3"], 1)
    assert s["run_id"]
    held = build_summary(dataset_role="giu_rieng", label_review_status="DA_RA_SOAT")
    assert held["warning_vi"] is None
    assert build_summary(dataset_role="la-gi-day")["dataset_role"] == "phat-trien"


# --- T027: điều kiện của chế độ ket-qua --------------------------------------------------------------------------------
@pytest.fixture
def held_out(tmp_path):
    """Một tập giữ riêng đã rà nhãn và đã đóng băng, trong gốc repo giả."""
    rel = "data/scenarios/T-NINE/labels.jsonl"
    labels, protocol = tmp_path / rel, tmp_path / "eval" / "PROTOCOL.md"
    for p in (labels, protocol):
        p.parent.mkdir(parents=True)
    labels.write_text("{}\n", encoding="utf-8", newline="\n")
    protocol.write_text("# giao thức\n", encoding="utf-8", newline="\n")
    frozen = tmp_path / "eval" / "FROZEN.md"
    record_freeze([labels, protocol], frozen, approvers="Vai A", root=tmp_path)
    replay = _replay(dataset_role="giu_rieng", label_review_status="DA_RA_SOAT")
    replay["run"]["files"] = {rel: hashlib.sha256(labels.read_bytes()).hexdigest()}
    return SimpleNamespace(
        replay=replay, labels=labels, kw={"root": tmp_path, "frozen": frozen, "protocol": protocol}
    )


def test_result_mode_accepts_frozen_reviewed_held_out_set(held_out):
    report = mx.build_report(held_out.replay, mode="ket-qua", rounds=50, **held_out.kw)
    assert report["mode"] == "ket-qua"
    assert set(report["summary"]["files"]) == {"data/scenarios/T-NINE/labels.jsonl", "eval/PROTOCOL.md"}
    assert report["summary"]["warning_vi"] is None
    assert not any(m["exploratory"] for m in report["metrics"].values())


@pytest.mark.parametrize(
    ("change", "why"),
    [
        (lambda h: h.replay.update(dataset_role="phat_trien"), "giữ riêng"),
        (lambda h: h.replay.update(dataset_role="hieu_chuan"), "giữ riêng"),
        (lambda h: h.replay.update(label_review_status="CHUA_RA_SOAT"), "chưa được người rà"),
        (lambda h: h.replay["run"].update(limit=5), "không phát đủ"),
        (lambda h: h.replay["run"].update(files={}), "không ghi băm"),
        (lambda h: h.labels.write_text('{"sua": 1}\n', encoding="utf-8"), "đã đổi sau lượt chạy"),
        (lambda h: h.kw["protocol"].write_text("# khác\n", encoding="utf-8"), "băm"),
    ],
)
def test_result_mode_refused(held_out, change, why):
    change(held_out)
    with pytest.raises(mx.MetricsRefusedError, match=why):
        mx.build_report(held_out.replay, mode="ket-qua", rounds=10, **held_out.kw)
    assert mx.build_report(held_out.replay, mode="kham-pha", rounds=10, **held_out.kw)["mode"] == "kham-pha"


# --- đầu vào: cuunan-replay --rows ---------------------------------------------------------------------------------------
def test_replay_rows_carry_codes_not_text(tmp_path, capsys):
    out = tmp_path / "luot.json"
    assert cli.main(["--scenario", S1, "--limit", "6", "--provider", "none", "--rows", str(out)]) == 0
    capsys.readouterr()
    replay = json.loads(out.read_text(encoding="utf-8"))
    assert [r["msg_id"] for r in replay["rows"]] == [f"S1-{i:04d}" for i in range(1, 7)]
    # `score_u` chỉ để áp ngưỡng conformal lên kết quả (eval/conformal_report.py), bộ chỉ số không đọc.
    assert set(replay["rows"][0]) == set(NINE[0]) | {"score_u"}
    communes = {r[k] for r in replay["rows"] for k in ("gold_commune", "commune")} - {None}
    assert communes  # mã đơn vị hành chính, không phải tên xã chép từ tin
    assert all(c.isdigit() for c in communes)
    assert len(replay["run"]["files"]) == 3
    assert replay["run"]["limit"] == 6
    raw = out.read_text(encoding="utf-8")
    folder = ROOT / "data" / "scenarios" / S1
    for line in (folder / "messages.jsonl").read_text(encoding="utf-8").splitlines()[:6]:
        assert json.loads(line)["text"] not in raw
    assert mx.build_report(replay, rounds=20)["summary"]["counts"]["total"] == 6
