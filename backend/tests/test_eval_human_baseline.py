"""Kiểm thử bộ tổng hợp baseline người và TTO từ nhật ký (F24 T031, AC-F24-03, AC-F24-19, AC-F24-20)."""

from __future__ import annotations

import csv
import json
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

from cuunan.config import get_settings
from cuunan.domain.enums import Channel, Priority
from cuunan.replay import ReplayRunner, evaluate, load_scenario
from cuunan.replay.evaluate import message_rows
from cuunan.service import CommandCenter, PlanDecision

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from eval.human_baseline import (  # noqa: E402
    UNKNOWN_COMMUNE,
    aggregate_sheets,
    build_page,
    export_participant_sheet,
    guide_html,
    load_participant_sheet,
    one_sheet_each,
    sample_requests,
    session_report,
    system_of,
    truth_of,
)
from eval.human_baseline import main as baseline_main  # noqa: E402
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
    assert sheet.read_bytes().startswith(b"\xef\xbb\xbf")  # thiếu BOM thì Excel trên Windows hiện chữ lạ
    with sheet.open(encoding="utf-8-sig", newline="") as f:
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


S1 = "S1-dong-dak-lak-2025-11"


def _page_data(page: str) -> dict:
    return json.loads(page.split('id="du-lieu">')[1].split("</script>")[0])


def test_page_shows_messages_in_arrival_order_and_no_answers():
    page = build_page(S1, k=40, seed=7)
    data = _page_data(page)
    assert page == build_page(S1, k=40, seed=7)
    assert set(data["items"][0]) == {"id", "gio", "kenh", "nguoi_gui", "tin"}
    ids = [i["id"] for i in data["items"]]
    assert len(ids) == 40
    assert ids == sorted(ids)  # mã tin của S1 tăng theo giờ đến
    assert ids != [i["id"] for i in _page_data(build_page(S1, k=40, seed=8))["items"]]
    folder = ROOT / "data" / "scenarios" / S1
    labels = [json.loads(line) for line in (folder / "labels.jsonl").read_text(encoding="utf-8").splitlines()]
    assert not [g["incident_id"] for g in labels if g["incident_id"] in page]
    # danh sách xã gồm cả tỉnh, không chỉ những xã có trong kịch bản: danh sách ngắn là mách đáp án
    codes = {c[0] for c in data["communes"]}
    assert {str(g["ward_code"]) for g in labels if g["ward_code"]} < codes
    assert len(codes) == 102
    assert "Hỏi:" in data["guide_html"]
    assert "ghi_chu" not in data["guide_html"]  # tên cột của phiếu gán nhãn, người đo không thấy cột nào


def test_page_survives_markup_inside_a_message(monkeypatch):
    from eval import human_baseline

    monkeypatch.setattr(human_baseline, "guide_html", lambda _: "</script><b>x</b>")
    assert _page_data(build_page(S1, k=1, practice=1))["guide_html"] == "</script><b>x</b>"


def test_guide_is_the_text_the_label_makers_read():
    text = "# T\n\n## Chọn mức\n\nHỏi: **một** giờ?\n\n- **P1**\n  - nhà < sập\n- P2\n\n## Khác\n\nbỏ\n\n## Trùng hay không\n\n- `a`\n"
    assert guide_html(text).replace("\n", "") == (
        "<h2>Chọn mức</h2><p>Hỏi: <b>một</b> giờ?</p><ul><li><b>P1</b></li><ul><li>nhà &lt; sập</li></ul>"
        "<li>P2</li></ul><h2>Trùng hay không</h2><ul><li><code>a</code></li></ul>"
    )
    with pytest.raises(ValueError, match="Chọn mức"):
        guide_html("## Khác\n")


GOLD = [  # hai vụ: A (hai tin) và B; tin D là vụ riêng; tin E người đo chưa làm tới
    {"msg_id": "A1", "urgency": "P1", "ward_code": "22276", "incident_id": "A"},
    {"msg_id": "B1", "urgency": "P2", "ward_code": "00004", "incident_id": "B"},
    {"msg_id": "A2", "urgency": "P1", "ward_code": "22276", "incident_id": "A"},
    {"msg_id": "D1", "urgency": "P3", "ward_code": None, "incident_id": "D"},
    {"msg_id": "E1", "urgency": "P1", "ward_code": "22276", "incident_id": "A"},
]


def _filled(path: Path) -> Path:
    """Phiếu như trang xuất ra, rồi bị Excel lưu lại: dấu chấm phẩy, mất số 0 ở đầu mã xã."""
    head = "bi_danh;item_id;opened_at;closed_at;seconds;priority;commune_code;same_as;false_or_stale;note"
    rows = (
        "A1;;;30;P1;22276;;;",
        "B1;;;60;P1;4;;;",
        "A2;;;90,0;P1;khong_ro;A1;;",
        "D1;;;60;P3;22276;B1;x;phân vân",
    )
    path.write_text("\ufeff" + "\r\n".join([head, *(f"NG-01;{r}" for r in rows)]), encoding="utf-8")
    return path


def test_session_report_scores_person_and_machine_on_the_same_messages(tmp_path):
    sheet = load_participant_sheet(_filled(tmp_path / "NG-01.csv"))
    assert [r.commune for r in sheet.rows] == ["22276", "00004", UNKNOWN_COMMUNE, "22276"]
    assert [r.false_or_stale for r in sheet.rows] == [False, False, False, True]
    machine = system_of(
        [
            {"msg_id": "A1", "level": "P1", "commune": "22276", "system_cluster": "A1"},
            {"msg_id": "B1", "level": "CHO_NGUOI_DUYET", "commune": None, "system_cluster": "B1"},
            {"msg_id": "A2", "level": "P1", "commune": "22276", "system_cluster": "A2"},
            {"msg_id": "E1", "level": "P1", "commune": "22276", "system_cluster": "A1"},
        ]
    )
    one = session_report([sheet], truth_of(GOLD), machine)["people"][0]

    def ratios(e: dict) -> dict:
        return {k: (v["hits"], v["n"]) for k, v in e.items() if isinstance(v, dict)}

    assert ratios(one["person"]) == {
        "level_agreement": (3, 4),
        "p1_recall": (2, 2),
        "p1_precision": (2, 3),
        "commune_accuracy": (
            2,
            3,
        ),  # tin D không có xã trong nhãn nên không chấm; "không rõ" là một lần không đúng
        "duplicate_precision": (1, 2),
        "duplicate_recall": (1, 1),
    }
    assert (one["person"]["commune_unknown"], one["person"]["cases_found"], one["person"]["cases_true"]) == (
        1,
        2,
        3,
    )
    assert ratios(one["system"]) == {
        "level_agreement": (2, 3),
        "p1_recall": (2, 2),
        "p1_precision": (2, 2),
        "commune_accuracy": (2, 3),
        "duplicate_precision": (0, 0),
        "duplicate_recall": (0, 1),
    }
    assert one["system"]["level_kappa"] is None  # máy chuyển người thì không có mức để tính kappa
    # P1 ở tin 1 và tin 3: đọc xong sau 30 giây và 180 giây; cả phiếu 240 giây
    assert one["p1_wait"] == {"n": 2, "median_min": 1.8, "last_min": 3.0, "all_min": 4.0}


def test_replay_rows_carry_the_commune_the_machine_read():
    """Tập giữ riêng chỉ chạy một lần: thiếu cột này thì sau đó không so được người với máy về vị trí."""
    settings = get_settings()
    scenario = load_scenario(settings.data_dir, S1)
    scenario.messages = scenario.messages[:12]
    center = CommandCenter(settings, use_configured_client=False)
    runner = ReplayRunner(center)
    assert not runner.run_sync(scenario).errors
    placed = [r for r in message_rows(center, scenario, runner.arrivals) if r["gold_commune"]]
    report = evaluate(center, scenario, runner.arrivals)
    hit = sum(r["commune"] == r["gold_commune"] for r in placed)
    assert len(placed) >= 8
    assert round(hit / len(placed), 3) == report["location_commune_accuracy"]


def test_aggregate_command_prints_person_next_to_machine(tmp_path, capsys):
    _filled(tmp_path / "NG-01.csv")
    (tmp_path / "x").mkdir()
    gold, rows = tmp_path / "x" / "labels.jsonl", tmp_path / "x" / "tung-tin.json"
    gold.write_text("\n".join(json.dumps(g) for g in GOLD), encoding="utf-8")
    rows.write_text(
        json.dumps(
            {
                "rows": [
                    {
                        "msg_id": g["msg_id"],
                        "level": "P1",
                        "commune": g["ward_code"],
                        "system_cluster": g["msg_id"],
                    }
                    for g in GOLD
                ]
            }
        ),
        encoding="utf-8",
    )
    out = tmp_path / "x" / "so.json"
    args = [
        "aggregate",
        "--sheets",
        str(tmp_path),
        "--gold",
        str(gold),
        "--system",
        str(rows),
        "--out",
        str(out),
    ]
    assert baseline_main(args) == 0
    table = capsys.readouterr().out
    assert "| NG-01 | 4 | 60.0; 81.0 | 75% (3/4) |" in table
    assert "| Máy, cùng những tin đó | 4 | — | 50% (2/4) |" in table
    assert json.loads(out.read_text(encoding="utf-8"))["session"]["participants"] == 1


def test_a_sheet_downloaded_twice_counts_one_person_once(tmp_path):
    """Tải phiếu lúc làm dở rồi tải lại khi xong: trình duyệt để hai tệp cạnh nhau, tên tệp không còn đúng mã."""
    full = _filled(tmp_path / "NG-01 (1).csv")
    done = load_participant_sheet(full).n_completed
    lines = [ln for ln in full.read_text(encoding="utf-8-sig").splitlines() if ln]
    (tmp_path / "NG-01.csv").write_text("\n".join(lines[:3]), encoding="utf-8")
    sheets = one_sheet_each(load_participant_sheet(p) for p in sorted(tmp_path.glob("*.csv")))
    assert [(s.participant_id, s.n_completed) for s in sheets] == [("NG-01", done)]
    assert done > 2

    changed = lines[1].replace(";P1;", ";P3;")
    assert changed != lines[1]
    (tmp_path / "NG-01.csv").write_text("\n".join([lines[0], changed]), encoding="utf-8")
    with pytest.raises(ValueError, match="hai phiếu của NG-01 trả lời khác nhau"):
        one_sheet_each(load_participant_sheet(p) for p in sorted(tmp_path.glob("*.csv")))


def test_a_file_renamed_to_a_real_name_never_puts_that_name_in_the_results(tmp_path):
    renamed = _filled(tmp_path / "Nguoi Tham Gia A.csv")
    assert load_participant_sheet(renamed).participant_id == "NG-01"  # lấy từ cột bi_danh
    plain = tmp_path / "Nguoi Tham Gia B.csv"
    plain.write_text("item_id,priority\nA1,P1\n", encoding="utf-8")
    with pytest.raises(ValueError, match="mã bí danh dạng NG-01"):
        load_participant_sheet(plain)


def test_the_excel_sheet_leaves_duplicates_unmeasured_and_keeps_arrival_order(tmp_path):
    source, out = tmp_path / "tin.jsonl", tmp_path / "NG-04.csv"
    ids = [f"M{i:02d}" for i in range(20)]
    source.write_text("\n".join(json.dumps({"msg_id": i, "text": f"tin {i}"}) for i in ids), encoding="utf-8")
    assert baseline_main(["sample", "--input", str(source), "--k", "12", "--out", str(out)]) == 0
    with out.open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    picked = [r["item_id"] for r in rows]
    assert len(picked) == 12
    assert picked == sorted(picked)  # theo giờ đến như trang, để phút chờ của tin P1 so được với nhau

    with out.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows({**r, "priority": "P2", "seconds": "10"} for r in rows)
    truth = truth_of([{"msg_id": i, "urgency": "P2", "incident_id": "CUNG-MOT-VU"} for i in ids])
    person = session_report([load_participant_sheet(out)], truth)["people"][0]["person"]
    assert person["level_agreement"]["value"] == 1.0
    assert person["duplicate_recall"]["value"] is None  # phiếu không hỏi: "không đo", không phải 0%
    assert person["cases_found"] is None


def test_every_practice_message_has_its_commune_in_the_list():
    """Buổi đo dùng kịch bản ngoài Đắk Lắk: tin làm thử vẫn là của S1, nên danh sách phải có cả xã của S1."""
    page = build_page("S3-lu-mien-trung-2025-10", k=3)
    data = json.loads(re.search(r'id="du-lieu">(.*?)</script>', page, re.S)[1])
    listed = {code for code, *_ in data["communes"]}
    scenario = load_scenario(get_settings().data_dir, "S1-dong-dak-lak-2025-11")
    wanted = {scenario.labels[t["id"]].get("ward_code") for t in data["practice"]} - {None, ""}
    assert wanted
    assert wanted <= listed


def test_help_survives_a_redirected_windows_console():
    done = subprocess.run(
        [sys.executable, str(ROOT / "eval/human_baseline.py"), "--help"],
        capture_output=True,
        env={**os.environ, "PYTHONIOENCODING": "cp1252", "PYTHONUTF8": "0"},
        timeout=120,
        check=False,
    )
    assert done.returncode == 0, done.stderr.decode("utf-8", "replace")
    assert "buổi đo" in done.stdout.decode("utf-8")


def test_wrong_level_in_a_sheet_is_reported_not_counted(tmp_path):
    sheet = tmp_path / "NG-02.csv"
    sheet.write_text("item_id,priority,seconds\nA1,gấp,10\n", encoding="utf-8")
    with pytest.raises(ValueError, match=r"NG-02\.csv: tin A1"):
        load_participant_sheet(sheet)
