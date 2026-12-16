"""Kiểm thử thống kê đồng thuận Cohen's kappa (F24 T014, AC-F24-13)."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from eval.stats import cohen_kappa  # noqa: E402


def test_cohen_kappa_known_values():
    # Đồng thuận hoàn toàn trên nhiều nhãn → 1.0
    assert cohen_kappa(["P1", "P2", "P3", "P1"], ["P1", "P2", "P3", "P1"]) == pytest.approx(1.0)

    # Ví dụ 2x2 tính tay: a=20, b=5, c=10, d=15 (N=50)
    # po = 35/50 = 0.70; p_yes = (25/50)*(30/50) = 0.30; p_no = (25/50)*(20/50) = 0.20; pe = 0.50
    # kappa = (0.70 - 0.50) / (1 - 0.50) = 0.40
    a = ["P1"] * 20 + ["P1"] * 5 + ["P2"] * 10 + ["P2"] * 15
    b = ["P1"] * 20 + ["P2"] * 5 + ["P1"] * 10 + ["P2"] * 15
    assert cohen_kappa(a, b) == pytest.approx(0.4, abs=1e-9)

    # Một nhãn duy nhất trùng hết (pe = 1.0): không chia cho 0, trả 1.0 theo F24 research R9
    assert cohen_kappa(["P1", "P1", "P1"], ["P1", "P1", "P1"]) == pytest.approx(1.0)

    # Hai danh sách khác độ dài hoặc rỗng → ValueError
    with pytest.raises(ValueError):
        cohen_kappa(["P1"], ["P1", "P2"])
    with pytest.raises(ValueError):
        cohen_kappa([], [])


# --- phiếu gán nhãn mù ------------------------------------------------------------------------------------------------
def _labelled_scenario():
    from datetime import UTC, datetime

    from cuunan.domain.enums import Channel, SenderKind
    from cuunan.replay.scenario import Scenario, ScenarioMessage

    messages = [
        ScenarioMessage(f"T-{i}", i * 60, Channel.ZALO, SenderKind.NAN_NHAN, text)
        for i, text in enumerate(["cứu; với, nước lên", "hết gạo", "vẫn nhà đó", "lại nhà đó"])
    ]
    labels = {
        "T-0": {"urgency": "P1", "is_duplicate_of": None},
        "T-1": {"urgency": "P3", "is_duplicate_of": None, "notes": "ghi chú kín của người ra đề"},
        "T-2": {"urgency": "P1", "is_duplicate_of": "T-0"},
        "T-3": {"urgency": "P1", "is_duplicate_of": "T-0"},
    }
    return Scenario("T", datetime(2025, 1, 1, tzinfo=UTC), messages, labels)


def _fill(path, scenario, answers):
    from eval.label_sheet import COLUMNS, blank_sheet, write_csv

    rows = blank_sheet(scenario)
    for row, (level, dup) in zip(rows, answers, strict=True):
        row |= {"muc": level, "trung_voi": dup}
    write_csv(rows, COLUMNS, path)
    return path


def test_blank_sheet_is_blind():
    from eval.label_sheet import blank_sheet

    rows = blank_sheet(_labelled_scenario())
    assert [r["msg_id"] for r in rows] == ["T-0", "T-1", "T-2", "T-3"]
    for r in rows:
        assert not any(r[k] for k in ("muc", "trung_voi", "tin_sai_hoac_cu", "ghi_chu"))
        assert "kín" not in "".join(r.values())


def test_two_sheets_give_kappa_and_disagreements(tmp_path):
    from eval.label_sheet import agreement, read_sheet

    s = _labelled_scenario()
    a = _fill(tmp_path / "a.csv", s, [("P1", ""), ("P3", ""), ("P1", "T-0"), ("p1", "T-2")])
    b = _fill(tmp_path / "b.csv", s, [("P1", ""), ("P2", ""), ("P1", "T-0"), ("P1", "T-0")])
    b.write_text(b.read_text(encoding="utf-8-sig").replace('"cứu; với, nước lên"', "cứu"), encoding="utf-8")
    got = agreement(read_sheet(a, s), read_sheet(b, s), s)
    # mức: 3/4 trùng, pe = (3/4)(3/4) = 0,5625 → (0,75 − 0,5625)/(1 − 0,5625); trùng: T-3 trỏ qua T-2 vẫn là nhà T-0
    assert got["kappa_muc"] == pytest.approx(0.4286, abs=1e-4)
    assert got["kappa_trung"] == 1
    assert got["passed"] is False
    assert [(d["msg_id"], d["ly_do"]) for d in got["disagreements"]] == [("T-1", "KHAC_MUC")]


def test_sheet_saved_by_excel_with_semicolons(tmp_path):
    from eval.label_sheet import read_sheet

    s = _labelled_scenario()
    lines = ["msg_id;gio;muc;trung_voi"] + [f"T-{i};x;P2;" for i in range(4)]
    path = tmp_path / "c.csv"
    path.write_text("\n".join(lines), encoding="utf-8-sig")
    assert {a.level for a in read_sheet(path, s).values()} == {"P2"}


def test_incomplete_sheet_lists_every_problem(tmp_path):
    from eval.label_sheet import SheetError, read_sheet

    s = _labelled_scenario()
    path = _fill(tmp_path / "d.csv", s, [("", ""), ("P3", "T-2"), ("P5", "X-9"), ("P1", "T-0")])
    with pytest.raises(SheetError) as err:
        read_sheet(path, s)
    text = str(err.value)
    assert all(k in text for k in ("T-0: cột muc", "T-1: cột trung_voi", "T-2: cột muc"))
    assert "T-3" not in text
