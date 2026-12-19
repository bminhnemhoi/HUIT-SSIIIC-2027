"""Kiểm thử bộ tổng hợp baseline người và TTO từ nhật ký (F24 T031, AC-F24-03, AC-F24-19, AC-F24-20)."""

from __future__ import annotations

import csv
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from eval.human_baseline import (  # noqa: E402
    aggregate_sheets,
    export_participant_sheet,
    load_participant_sheet,
    sample_requests,
)
from eval.tto import compute_tto, load_ledger_jsonl  # noqa: E402

VN_TZ = timezone(timedelta(hours=7))


def test_shuffle_seed_reproducible(tmp_path):
    items = [
        {
            "id": f"M-{i:03d}",
            "text": f"Tin kêu cứu tổng hợp số {i}",
            "urgency": "P1" if i % 3 == 0 else "P2",
            "ai_priority": "P1",
        }
        for i in range(1, 31)
    ]
    a = sample_requests(items, k=10, seed=2026)
    b = sample_requests(items, k=10, seed=2026)
    c = sample_requests(items, k=10, seed=2027)
    assert [r["item_id"] for r in a] == [r["item_id"] for r in b]
    assert [r["item_id"] for r in a] != [r["item_id"] for r in c]
    assert len(a) == 10

    # Xuất phiếu cho người tham gia: KHÔNG được lộ nhãn vàng hay đề xuất AI
    sheet = tmp_path / "NG-01.csv"
    export_participant_sheet(a, sheet)
    with sheet.open(encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        cols = set(reader.fieldnames or [])
        rows = list(reader)
    assert "urgency" not in cols
    assert "ai_priority" not in cols
    assert {"item_id", "text", "priority", "seconds"} <= cols
    assert len(rows) == 10


def test_aggregate_median_p90(tmp_path):
    gold = {"M1": "P1", "M2": "P2", "M3": "P1", "M4": "P3", "M5": "P2"}
    p1_sheet = tmp_path / "NG-01.csv"
    p2_sheet = tmp_path / "NG-02.csv"
    for path, rows in (
        (
            p1_sheet,
            [
                ("M1", "P1", "10"),
                ("M2", "P2", "20"),
                ("M3", "P1", "30"),
                ("M4", "P3", "40"),
                ("M5", "P2", "50"),
            ],
        ),
        (
            p2_sheet,
            [
                ("M1", "P1", "12"),
                ("M2", "P1", "22"),
                ("M3", "P1", "32"),
                ("M4", "P3", "42"),
                ("M5", "P2", "100"),
            ],
        ),
    ):
        with path.open("w", encoding="utf-8", newline="") as f:
            w = csv.writer(f)
            w.writerow(["item_id", "text", "priority", "seconds"])
            for iid, prio, sec in rows:
                w.writerow([iid, "tin mẫu", prio, sec])

    sheets = [load_participant_sheet(p1_sheet), load_participant_sheet(p2_sheet)]
    summary = aggregate_sheets(
        sheets, gold=gold, system={"M1": "P1", "M2": "P2", "M3": "P1", "M4": "P3", "M5": "P2"}
    )
    assert summary["participants"] == 2
    assert summary["total_completed"] == 10
    assert summary["seconds_median"] == pytest.approx(31.0)
    assert summary["seconds_p90"] >= 50.0
    # 9/10 nhãn khớp nhãn vàng (NG-01: 5/5, NG-02: 4/5)
    assert summary["gold_agreement"] == pytest.approx(0.9)
    assert summary["p1_recall"] == pytest.approx(1.0)
    assert summary["system_comparison"]["gold_agreement"] == pytest.approx(1.0)


def test_partial_sheet_counts_real_n(tmp_path):
    """Phiếu làm dở (chỉ điền 3/5 dòng) phải báo đúng n = 3, không tính dòng trống."""
    sheet = tmp_path / "NG-03.csv"
    with sheet.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["item_id", "text", "priority", "seconds"])
        w.writerow(["M1", "t1", "P1", "15"])
        w.writerow(["M2", "t2", "P2", "25"])
        w.writerow(["M3", "t3", "P3", "35"])
        w.writerow(["M4", "t4", "", ""])
        w.writerow(["M5", "t5", "", ""])

    loaded = load_participant_sheet(sheet)
    assert loaded.participant_id == "NG-03"
    assert loaded.n_completed == 3
    summary = aggregate_sheets([loaded], gold={"M1": "P1", "M2": "P2", "M3": "P3", "M4": "P1", "M5": "P2"})
    assert summary["total_completed"] == 3
    assert summary["per_participant"][0]["n"] == 3
    assert summary["seconds_median"] == pytest.approx(25.0)


def test_tto_from_ledger(tmp_path):
    """TTO từ tin đầu của sự vụ tới bản ghi người nhận trách nhiệm đầu tiên; sự vụ chưa ai nhận đếm riêng."""
    t0 = datetime(2026, 12, 19, 10, 0, 0, tzinfo=VN_TZ)
    entries = [
        # Sự vụ INC-1 (P1): người trực duyệt sau 120 giây
        {
            "seq": 0,
            "at": t0.isoformat(),
            "actor_kind": "system",
            "actor_id": "cong",
            "action": "MSG:RECEIVED",
            "incident_id": "INC-1",
            "payload": {"msg_id": "M1"},
        },
        {
            "seq": 1,
            "at": (t0 + timedelta(seconds=5)).isoformat(),
            "actor_kind": "system",
            "actor_id": "triage",
            "action": "TRIAGE",
            "incident_id": "INC-1",
            "payload": {"category": "P1"},
        },
        {
            "seq": 2,
            "at": (t0 + timedelta(seconds=120)).isoformat(),
            "actor_kind": "human",
            "actor_id": "truc-xa-1",
            "action": "REVIEW",
            "incident_id": "INC-1",
            "payload": {"decision": "DUYET"},
        },
        # Sự vụ INC-2 (P1): đội nhận nhiệm vụ sau 240 giây
        {
            "seq": 3,
            "at": t0.isoformat(),
            "actor_kind": "system",
            "actor_id": "cong",
            "action": "MSG:RECEIVED",
            "incident_id": "INC-2",
            "payload": {"msg_id": "M2"},
        },
        {
            "seq": 4,
            "at": (t0 + timedelta(seconds=4)).isoformat(),
            "actor_kind": "system",
            "actor_id": "triage",
            "action": "TRIAGE",
            "incident_id": "INC-2",
            "payload": {"category": "P1"},
        },
        {
            "seq": 5,
            "at": (t0 + timedelta(seconds=240)).isoformat(),
            "actor_kind": "human",
            "actor_id": "doi-1",
            "action": "TEAM:UPDATE",
            "incident_id": "INC-2",
            "payload": {"status": "DANG_DI"},
        },
        # Sự vụ INC-3 (P2): chưa có người nhận trách nhiệm nào
        {
            "seq": 6,
            "at": t0.isoformat(),
            "actor_kind": "system",
            "actor_id": "cong",
            "action": "MSG:RECEIVED",
            "incident_id": "INC-3",
            "payload": {"msg_id": "M3"},
        },
        {
            "seq": 7,
            "at": (t0 + timedelta(seconds=6)).isoformat(),
            "actor_kind": "system",
            "actor_id": "triage",
            "action": "TRIAGE",
            "incident_id": "INC-3",
            "payload": {"category": "P2"},
        },
    ]
    ledger_path = tmp_path / "drill.jsonl"
    ledger_path.write_text(
        "\n".join(json.dumps(e, ensure_ascii=False) for e in entries) + "\n", encoding="utf-8"
    )

    loaded = load_ledger_jsonl(ledger_path)
    report = compute_tto(loaded)
    assert report["owned_count"] == 2
    assert report["unowned_count"] == 1
    assert report["unowned_incidents"] == ["INC-3"]
    assert report["by_priority"]["P1"]["n"] == 2
    assert report["by_priority"]["P1"]["median_s"] == pytest.approx(180.0)
    assert report["by_priority"]["P1"]["p90_s"] >= 180.0
    assert report["by_priority"]["P2"]["n"] == 0
    assert report["by_priority"]["P2"]["unowned"] == 1
