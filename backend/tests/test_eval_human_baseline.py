"""Kiểm thử bộ tổng hợp baseline người và TTO từ nhật ký (F24 T031, AC-F24-03, AC-F24-19, AC-F24-20)."""

from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

import pytest

from cuunan.domain.enums import Channel, Priority
from cuunan.service import PlanDecision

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
from eval.tto import main as tto_main  # noqa: E402

from tests.test_center_flow import MSG_A  # noqa: E402
from tests.test_human_review import PHU_HIEP  # noqa: E402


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


def test_tto_from_ledger(center, clock, operator, commander, team_lead, tmp_path):
    """TTO từ nhật ký do LỆNH THẬT ghi ra và xuất đúng như ``GET /api/ledger/export`` (dòng đầu là tóm tắt).

    Bản trước dựng tay các hành động ``REVIEW`` và ``TEAM:UPDATE`` mà sản phẩm không bao giờ ghi, nên duyệt phương án và
    đội bấm Nhận không được tính mà kiểm thử vẫn xanh.
    """
    reviewed = center.ingest(PHU_HIEP, Channel.ZALO).incident_id
    planned = center.ingest(MSG_A, Channel.ZALO).incident_id
    waiting = center.ingest(
        "nhà ở xã Hòa Phong huyện Tây Hòa Phú Yên, nước ngoài sân, cần nước uống", Channel.ZALO
    ).incident_id
    assert len({reviewed, planned, waiting}) == 3
    clock.advance(seconds=120)
    center.set_priority(reviewed, Priority.P1, "gọi lại: đúng như máy xếp", operator)
    clock.advance(seconds=60)
    plan = center.propose_dispatch(commander)
    clock.advance(seconds=60)
    assert planned in [a["incident_id"] for a in plan["assignments"]]
    center.decide_plan(plan["plan_id"], PlanDecision(approve=[planned]), commander)
    clock.advance(seconds=30)
    center.team_update(center.incident(planned).assigned_team_id, planned, "nhan", team_lead)

    summary, entries = center.export_ledger(commander)
    ledger_path = tmp_path / "nhat-ky.jsonl"
    ledger_path.write_text(
        json.dumps(summary, ensure_ascii=False) + "\n" + "".join(e.model_dump_json() + "\n" for e in entries),
        encoding="utf-8",
    )

    report = compute_tto(load_ledger_jsonl(ledger_path))
    assert report["owned_count"] == 2
    assert report["unowned_count"] == 1
    assert report["unowned_incidents"] == [waiting]
    assert report["first_owner_by"] == {"duyet": 1, "duyet_phuong_an": 1, "doi_nhan": 0}
    # 120 giây (duyệt) và 240 giây (duyệt phương án): trung vị 180, p90 = 120 + 0,9 × 120 = 228
    assert report["by_priority"]["P1"]["n"] == 2
    assert report["by_priority"]["P1"]["median_s"] == pytest.approx(180.0)
    assert report["by_priority"]["P1"]["p90_s"] == pytest.approx(228.0)
    level = center.incident(waiting).triage.category.value
    assert (report["by_priority"][level]["n"], report["by_priority"][level]["unowned"]) == (0, 1)
    assert report["messages_without_incident"] == 0
    assert report == compute_tto(
        center.ledger.verified_snapshot()[: len(entries)]
    )  # tệp và nhật ký đang chạy

    out = tmp_path / "tto.json"
    assert tto_main(["--ledger", str(ledger_path), "--out", str(out)]) == 0
    assert json.loads(out.read_text(encoding="utf-8")) == json.loads(json.dumps(report))
