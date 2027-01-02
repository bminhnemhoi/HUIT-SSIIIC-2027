"""Cùng một tin gõ có dấu, không dấu, teencode: lệnh ``eval/robustness.py`` và điều nó canh (F07 T036, AC-F07-17)."""

from __future__ import annotations

import shutil
import sys
from dataclasses import replace
from datetime import datetime
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from eval import robustness  # noqa: E402
from eval.robustness import AS_WRITTEN, SPELLINGS_VI, Move, Spelling  # noqa: E402

from cuunan.domain.enums import Channel, SenderKind  # noqa: E402
from cuunan.replay import load_scenario  # noqa: E402
from cuunan.replay.scenario import Scenario, ScenarioMessage  # noqa: E402

TEXTS = (
    ("T-1", "P1", "Nước lên tới mái rồi, cả nhà 4 người đang ở trên nóc, thôn Phú Thứ, xã Hòa Đồng"),
    ("T-2", "P3", "Không ngập, mọi người khỏe, ở xã Hòa Thịnh"),
    ("T-3", "P3", "alo"),
)


def _toy() -> Scenario:
    messages = [
        ScenarioMessage(mid, i * 60, Channel.ZALO, SenderKind.KHONG_RO, text)
        for i, (mid, _, text) in enumerate(TEXTS)
    ]
    labels = {mid: {"msg_id": mid, "urgency": level, "people_count": None} for mid, level, _ in TEXTS}
    return Scenario("T-GO", datetime.fromisoformat("2025-11-19T18:00:00+07:00"), messages, labels)


@pytest.fixture(scope="module")
def level(tmp_path_factory):
    return robustness.reader(tmp_path_factory.mktemp("doc-rieng"))


@pytest.mark.parametrize("spelling", SPELLINGS_VI)
def test_a_spelling_changes_only_the_text(spelling):
    before, after = _toy(), robustness.respell(_toy(), spelling)
    assert [(m.msg_id, before.at(m), m.origin_channel, m.sender_kind) for m in before.messages] == [
        (m.msg_id, after.at(m), m.origin_channel, m.sender_kind) for m in after.messages
    ]
    assert after.labels == before.labels
    same = [a.text == b.text for a, b in zip(before.messages, after.messages, strict=True)]
    assert all(same) is (spelling in {AS_WRITTEN, "old_admin"})  # tin mẫu không ghi "xã ..., tỉnh Đắk Lắk"


def test_the_same_text_twice_gives_the_same_result(level):
    rows = robustness.measure(_toy(), level, spellings=(AS_WRITTEN,))
    assert [(r.changed, r.total, r.moves) for r in rows] == [(0, 3, [])]
    assert not any(f["changed_ids"] for f in rows[0].fields.values())
    levels, requests = robustness.replay(_toy())
    again, requests_again = robustness.replay(_toy())
    assert levels == again
    assert {k: r.hazards for k, r in requests.items()} == {k: r.hazards for k, r in requests_again.items()}


def test_a_spelling_that_changes_too_few_messages_is_not_measurable(level, monkeypatch):
    rows = robustness.measure(_toy(), level, spellings=("no_diacritics",))
    assert (rows[1].changed, rows[1].measurable, rows[1].p1_recall) == (2, False, None)
    table = robustness.render("T-GO", rows)
    assert "| Bỏ dấu | 2/3 | không đo được | không đo được | không đo được |" in table

    monkeypatch.setattr(robustness, "MIN_CHANGED", 2)
    rows = robustness.measure(_toy(), level, spellings=("no_diacritics",))
    assert (rows[1].measurable, rows[1].p1_recall, rows[1].p1_undertriage) == (True, 1.0, 0)


def test_only_a_labelled_p1_that_drops_to_p2_or_p3_counts_as_lost():
    gold = {"a": "P1", "b": "P1", "c": "P2", "d": "P1"}
    before = {"a": "P1", "b": "P1", "c": "P1", "d": "P2"}
    after = {"a": "P3", "b": "CHO_NGUOI_DUYET", "c": "P2", "d": "P3"}
    moves = robustness.p1_moves("đọc riêng", gold, before, after)
    assert [(m.msg_id, m.lost) for m in moves] == [("a", True), ("b", False), ("c", False)]
    text = robustness.render(
        "T-GO", [Spelling(AS_WRITTEN, 0, 40), Spelling("no_diacritics", 40, 40, 1.0, 1, {}, moves)]
    )
    assert "P1 mất vì cách gõ: a (đọc riêng: P3)" in text
    assert "P1 chuyển chờ người duyệt: b" in text


def test_a_lost_p1_fails_the_command_and_a_waiting_one_does_not(monkeypatch, capsys):
    def table(after: str):
        row = Spelling("no_diacritics", 40, 40, 1.0, 0, {}, [Move("S1-0001", "đọc riêng", "P1", after)])
        return lambda *_: [Spelling(AS_WRITTEN, 0, 40, 1.0, 0), row]

    argv = ["--scenario", "S1-dong-dak-lak-2025-11"]
    monkeypatch.setattr(robustness, "measure", table("P2"))
    assert robustness.main(argv) == 1
    monkeypatch.setattr(robustness, "measure", table("CHO_NGUOI_DUYET"))
    assert robustness.main(argv) == 0
    out = capsys.readouterr().out
    assert not any(m.text in out for m in load_scenario(ROOT / "data", argv[1]).messages)


@pytest.mark.parametrize("name", ["S2-yagi-bac-bo-2024-09", "S4-ngap-ha-noi-2025-09"])
def test_held_out_scenarios_are_refused_before_anything_runs(name, monkeypatch, capsys):
    monkeypatch.setattr(robustness, "load_scenario", lambda *_: pytest.fail("đã mở tập giữ riêng"))
    assert robustness.main(["--scenario", "S1-dong-dak-lak-2025-11", "--scenario", name]) == 2
    assert "giữ riêng" in capsys.readouterr().err


def test_held_out_case_files_are_refused_even_under_another_name(tmp_path, monkeypatch, capsys):
    held = ROOT / "eval" / "cases" / "giu-rieng-01.yaml"
    copy = tmp_path / "ca-cua-toi.yaml"
    shutil.copyfile(held, copy)
    monkeypatch.setattr(robustness, "measure_cases", lambda *_: pytest.fail("đã mở tập giữ riêng"))
    for path in (held, copy, ROOT / "eval" / "cases" / "chen-lenh.yaml"):
        assert robustness.main(["--cases", str(path)]) == 2
    captured = capsys.readouterr()
    assert captured.err.count("giữ riêng") == 3


@pytest.mark.parametrize("name", robustness.SCENARIOS)
def test_no_p1_message_is_lost_by_dropping_accents_or_teencode(name, level):
    """Từng tin một mình: nhãn P1, có dấu ra P1, thì không dấu hay teencode không được rơi xuống P2, P3."""
    scenario = load_scenario(ROOT / "data", name)
    gold = {mid: row["urgency"] for mid, row in scenario.labels.items()}
    p1 = replace(scenario, messages=[m for m in scenario.messages if gold.get(m.msg_id) == "P1"])
    assert p1.messages
    before = {m.msg_id: level(m.text) for m in p1.messages}
    lost = [
        (m.msg_id, spelling)
        for spelling in ("no_diacritics", "teencode", "combined")
        for m in robustness.p1_moves(
            "đọc riêng",
            gold,
            before,
            {x.msg_id: level(x.text) for x in robustness.respell(p1, spelling).messages},
        )
        if m.lost
    ]
    assert lost == []


# ------------------------------------------------------------------ thói quen nhắn tin


def test_habits_count_both_directions_against_the_message_itself():
    """Mức giả: tin có gạch ngang thì P3, tin có biểu tượng thì P1, còn lại theo chữ "cứu"."""

    def level(text: str) -> str:
        if " - " in text:
            return "P3"
        return "P1" if "🆘" in text or "cứu" in text else "P2"

    got = robustness.measure_habits(["cứu với, nước lên", "xin gạo, xin nước", "xin gạo, xin nước"], level)
    dash, icons = got["Gạch ngang thay dấu câu"], got["Thêm biểu tượng"]
    assert dash["roi"] == [("cứu với, nước lên", "P3")]
    assert dash["len_p1"] == []
    assert icons["len_p1"] == [("xin gạo, xin nước", "P2")]
    assert (icons["p1"], icons["khac"]) == (1, 1)
    assert "| Gạch ngang thay dấu câu | 1/1 | 0/1 | 0/1 |" in robustness.render_habits(got)


def test_habits_never_open_a_held_out_or_once_only_file():
    names = [p.name for p in robustness.development_cases()]
    assert "tiep-nhan.yaml" in names
    assert not [n for n in names if n.startswith("giu-rieng") or "-kiem" in n]


def test_habits_exit_code_reports_a_lost_p1(tmp_path, monkeypatch, capsys):
    cases = tmp_path / "ca.yaml"
    cases.write_text("- description: A-1\n  vars: {text: 'cứu với, nước lên'}\n", encoding="utf-8")
    monkeypatch.setattr(robustness, "reader", lambda *_a, **_k: lambda t: "P3" if " - " in t else "P1")
    assert robustness.main(["--habits", "--cases", str(cases)]) == 1
    monkeypatch.setattr(robustness, "reader", lambda *_a, **_k: lambda t: "P1")
    assert robustness.main(["--habits", "--cases", str(cases)]) == 0
    assert "1 tệp ca phát triển, 1 tin khác nhau" in capsys.readouterr().out
