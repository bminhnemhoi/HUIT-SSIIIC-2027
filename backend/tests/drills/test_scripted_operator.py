"""Người thao tác do kịch bản máy bấm: thời gian đúng bằng đầu vào đã đặt, và luôn được ghi là đầu vào của kịch bản."""

from __future__ import annotations

import json

import pytest

from cuunan.domain.enums import Channel, Priority
from cuunan.drills.live import live_report
from cuunan.drills.report import MIXED_VI, SCRIPTED_VI, to_markdown
from cuunan.drills.scripted_operator import Pace, ScriptedOperator
from cuunan.replay import cli
from cuunan.replay.scenario import load_scenario
from tests.test_center_flow import FLAG_B, MSG_A, RESHARE
from tests.test_human_review import PHU_HIEP
from tests.test_replay_frozen import _held_out

PACE = Pace(review_s=40, propose_s=20, decide_s=30, accept_s=10, finish_s=300)


def _drill(data_dir, texts, *, every_s=600):
    folder = data_dir / "scenarios" / "T-SCRIPT"
    folder.mkdir(parents=True)
    rows = [{"msg_id": f"C-{i}", "t_offset_s": i * every_s, "text": t} for i, t in enumerate(texts)]
    labels = [
        {"msg_id": f"C-{i}", "incident_id": f"G-{i}", "household_id": f"H-{i}", "urgency": "P1"}
        for i in range(len(texts))
    ]
    (folder / "messages.jsonl").write_text("\n".join(map(json.dumps, rows)), encoding="utf-8")
    (folder / "labels.jsonl").write_text("\n".join(map(json.dumps, labels)), encoding="utf-8")
    return load_scenario(data_dir, "T-SCRIPT")


def test_scripted_times_equal_the_input_and_are_labelled(center, data_dir):
    """Phát ở 60 lần: tin cách nhau 600 giây kịch bản là 10 giây thật. Tin 1 ở giây thật 0 được duyệt ở giây 40, tức sau
    tin cuối 20 giây; phần sau tin cuối đồng hồ chạy 1 lần. Tính tay: 20 × 60 + 20 = 1.220 giây kịch bản, 40 giây thật.
    Tin 3 tới đúng giờ tin cuối, duyệt sau đó 40 giây ở cả hai đơn vị."""
    sc = _drill(data_dir, [MSG_A, PHU_HIEP, "Nhà ở thôn Phước Mỹ xã Hòa Thịnh ngập tới mái, đang mắc kẹt"])
    op = ScriptedOperator(center, PACE)
    op.play(sc, speed=60)
    assert op.refused == []
    report = live_report(center, op.runner, sc)
    assert [(c["messages"], c["tto_scenario_s"], c["tto_operator_s"]) for c in report["cases"]] == [
        (["C-0"], 1220.0, 40.0),
        (["C-1"], 630.0, 40.0),
        (["C-2"], 40.0, 40.0),
    ]
    assert report["operator"] == "kich_ban"
    assert SCRIPTED_VI in report["notices_vi"]
    text = to_markdown(report)
    assert text.index(SCRIPTED_VI) < text.index("## Thời gian tới khi có người nhận")
    entries = list(center.ledger)
    ats = [e.at for e in entries[[e.action for e in entries].index("REPLAY:BAT_DAU") :]]
    assert ats == sorted(ats)  # nhật ký không lùi giờ
    accepted = [e for e in center.ledger if e.action == "STATE:ASSIGNED->EN_ROUTE"]
    assert accepted
    first = next(e for e in center.ledger if e.action == "PRIORITY_OVERRIDE")
    assert (accepted[0].at - first.at).total_seconds() == 20 + 30 + 10


def test_the_script_sends_uncertain_cases_up_and_never_lowers_p1(center, data_dir):
    sc = _drill(data_dir, [MSG_A, RESHARE])
    op = ScriptedOperator(center, PACE)
    op.play(sc, speed=600)
    changes = [e.payload for e in center.ledger if e.action == "PRIORITY_OVERRIDE"]
    assert {(p["from"], p["to"]) for p in changes} == {("P1", "P1"), ("CHO_NGUOI_DUYET", "P1")}


def test_a_drill_with_both_a_person_and_a_script_is_not_a_measurement_either(center, data_dir, operator):
    sc = _drill(data_dir, [MSG_A, PHU_HIEP])
    op = ScriptedOperator(center, PACE)
    op.play(sc, speed=60)
    later = center.ingest(FLAG_B, Channel.ZALO)
    center.set_priority(later.incident_id, Priority.P1, "gọi lại: nước lên nhanh", operator)
    report = live_report(center, op.runner, sc)
    assert report["operator"] == "lan_lon"
    assert MIXED_VI in report["notices_vi"]


def test_command_line_writes_the_report_and_refuses_held_out(
    settings, data_dir, tmp_path, monkeypatch, capsys
):
    monkeypatch.setattr(cli, "get_settings", lambda: settings)
    _drill(data_dir, [MSG_A, PHU_HIEP])
    out = tmp_path / "bao-cao.json"
    args = ["--scenario", "T-SCRIPT", "--provider", "none", "--report", str(out)]
    assert cli.main(args) == 0
    report = json.loads(out.read_text(encoding="utf-8"))
    assert (report["operator"], report["complete"], len(report["cases"])) == ("kich_ban", True, 2)
    assert SCRIPTED_VI in capsys.readouterr().out
    with pytest.raises(SystemExit):
        cli.main([*args, "--json"])

    held = _held_out(settings)
    monkeypatch.setattr(cli, "load_scenario", lambda *a: pytest.fail("đã đọc tập giữ riêng"))
    out.unlink()
    assert cli.main(["--scenario", held.name, "--provider", "none", "--report", str(out)]) == 2
    assert not out.exists()
    assert "tập giữ riêng" in capsys.readouterr().err
