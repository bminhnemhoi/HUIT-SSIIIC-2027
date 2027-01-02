"""F04 T033 (AC-F04-18): bộ chấm của trình phát lại từ chối chấm tập giữ riêng khi tệp lệch sổ đóng băng.

Chạy trên một kịch bản dựng tay. Không kiểm thử nào ở đây chấm S2 hay S4: tập giữ riêng chỉ được đo một lần
(``eval/PROTOCOL.md`` mục 2.1).
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

from cuunan.replay import ReplayRunner, evaluate, load_scenario
from cuunan.replay.evaluate import message_rows
from cuunan.replay.frozen import FrozenMismatchError, frozen_files, register_path, require_frozen
from cuunan.service import CommandCenter

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from eval.freeze import load_frozen, record_freeze  # noqa: E402

SID = "T-GIU"


def _held_out(settings, *, register: bool = True) -> Path:
    folder = settings.data_dir / "scenarios" / SID
    (folder / "reference").mkdir(parents=True)
    message = {
        "msg_id": "T-1",
        "t_offset_s": 0,
        "channel": "zalo",
        "sender_kind": "nan_nhan",
        "text": "nha em o xa Hoa Thinh nuoc len toi mai, 3 nguoi",
    }
    label = {"msg_id": "T-1", "incident_id": "I1", "urgency": "P1", "is_false_or_stale": False}
    meta = {"base_time": "2025-11-19T18:00:00+07:00", "dataset_role": "giu_rieng"}
    (folder / "messages.jsonl").write_text(json.dumps(message) + "\n", encoding="utf-8")
    (folder / "labels.jsonl").write_text(json.dumps(label) + "\n", encoding="utf-8")
    (folder / "scenario.json").write_text(json.dumps(meta), encoding="utf-8")
    (folder / "reference" / "teams.json").write_text('{"teams": []}', encoding="utf-8")
    (folder / "datasheet.md").write_text("# bảng dữ liệu\n", encoding="utf-8")
    if register:
        files = [f for f in folder.rglob("*") if f.is_file() and f.suffix != ".md"]
        record_freeze(
            files, register_path(settings.data_dir), approvers="kiểm thử", root=settings.data_dir.parent
        )
    return folder


def _replayed(settings) -> CommandCenter:
    center = CommandCenter(settings, use_configured_client=False)
    assert not ReplayRunner(center).run_sync(load_scenario(settings.data_dir, SID)).errors
    return center


def test_scorer_refuses_when_a_held_out_file_differs_from_the_register(settings):
    folder = _held_out(settings)
    center = _replayed(settings)
    report = evaluate(center, load_scenario(settings.data_dir, SID))
    assert (report["dataset_role"], report["frozen_hash_ok"]) == ("giu_rieng", True)

    # Bảng dữ liệu không nằm trong sổ: ghi thêm kết quả rà nhãn vào đó không khóa bộ chấm
    (folder / "datasheet.md").write_text("# bảng dữ liệu, ghi thêm\n", encoding="utf-8")
    assert require_frozen(settings.data_dir, load_scenario(settings.data_dir, SID)) is True

    for name in ("labels.jsonl", "messages.jsonl", "reference/teams.json"):
        path = folder / name
        before = path.read_bytes()
        path.write_bytes(before + b" ")
        scenario = load_scenario(settings.data_dir, SID)
        with pytest.raises(FrozenMismatchError, match=name):
            evaluate(center, scenario)
        with pytest.raises(FrozenMismatchError, match=name):
            message_rows(center, scenario)
        path.write_bytes(before)

    (folder / "them.json").write_text("{}", encoding="utf-8")
    with pytest.raises(FrozenMismatchError, match=r"them\.json"):
        evaluate(center, load_scenario(settings.data_dir, SID))


def test_command_stops_before_replaying_a_changed_held_out_set(settings, monkeypatch, capsys):
    """Dừng trước khi phát: người chạy không thấy con số nào của một tập đã bị sửa."""
    from cuunan.replay import cli

    folder = _held_out(settings)
    labels = folder / "labels.jsonl"
    labels.write_text(labels.read_text("utf-8").replace("P1", "P2"), encoding="utf-8")
    monkeypatch.setattr(cli, "get_settings", lambda: settings)
    monkeypatch.setattr(ReplayRunner, "run_sync", lambda *a, **k: pytest.fail("không được phát"))
    assert cli.main(["--scenario", SID, "--provider", "none", "--json"]) == 2
    out = capsys.readouterr()
    assert out.out == ""
    assert "labels.jsonl" in out.err
    assert "eval/FROZEN.md" in out.err


def test_unregistered_held_out_set_is_refused(settings):
    _held_out(settings, register=False)
    with pytest.raises(FrozenMismatchError, match="chưa có trong sổ"):
        evaluate(_replayed(settings), load_scenario(settings.data_dir, SID))


def test_changing_the_declared_role_does_not_open_a_registered_set(settings):
    """Sửa ``dataset_role`` thành tập phát triển không qua được: kịch bản có tên trong sổ thì luôn bị kiểm."""
    folder = _held_out(settings)
    meta = folder / "scenario.json"
    meta.write_text(meta.read_text("utf-8").replace("giu_rieng", "phat_trien"), encoding="utf-8")
    with pytest.raises(FrozenMismatchError, match=r"scenario\.json"):
        require_frozen(settings.data_dir, load_scenario(settings.data_dir, SID))


def test_register_is_read_the_same_way_as_the_freeze_tool():
    """Hai nơi đọc cùng một sổ (``eval/freeze.py`` và trình phát lại) phải thấy cùng các dòng."""
    register = ROOT / "eval" / "FROZEN.md"
    assert frozen_files(register) == load_frozen(register, scenario_frozen=None) != {}
