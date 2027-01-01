"""Phiếu rà nhãn cho người thứ hai (F08 T022, F09 T055): không lộ nhãn đang dùng, đếm đúng chỗ lệch, không đoán ô trống."""

from __future__ import annotations

import csv
import re
import shutil
import sys
from pathlib import Path

import pytest
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from eval import second_review as sr

PAIRS = """
- description: "T-001 KHONG so_nha co_dau"
  vars: {text_a: "Nhà số 8 thôn A", text_b: "Nhà số 9 thôn A", same_household: KHONG}
- description: "T-002 CO cung_nha co_dau"
  vars: {text_a: "Nhà bà H.", text_b: "Nhà bà H.", address_b: "thôn B", pin_b: [12.9, 109.2], same_household: CO}
"""


def _fill(path: Path, answers: dict[str, dict[str, str]], delimiter: str = ",") -> None:
    rows = list(csv.DictReader(path.read_text(encoding="utf-8-sig").splitlines()))
    for r in rows:
        r.update(answers.get(r["ma"], {}))
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), delimiter=delimiter)
        w.writeheader()
        w.writerows(rows)


def test_pair_sheet_hides_the_labels_and_counts_disagreements(tmp_path, monkeypatch, capsys):
    cases = tmp_path / "cap.yaml"
    cases.write_text(PAIRS, encoding="utf-8")
    monkeypatch.setattr(sr, "PAIR_FILES", (cases,))
    sheet, new = tmp_path / "phieu.csv", tmp_path / "moi.yaml"
    assert sr.main(["phieu", "cap-tin", "--out", str(sheet)]) == 0
    text = sheet.read_text(encoding="utf-8-sig")
    assert not [word for word in ("KHONG", "so_nha", "cung_nha", "T-001") if word in text]
    assert "[ô địa chỉ: thôn B] [ghim 12.9, 109.2]" in text
    # Không ghi đè phiếu có thể đã điền; phiếu còn ô trống thì không ra số
    assert sr.main(["phieu", "cap-tin", "--out", str(sheet)]) == 2
    compare = ["so", "cap-tin", "--sheet", str(sheet), "--out", str(tmp_path), "--new-pairs", str(new)]
    assert sr.main(compare) == 2
    assert "C-001" in capsys.readouterr().err

    extra = {"tin_a": "Nhà chị L.", "tin_b": "nha chi L. o thon C", "cung_ho": "có"}
    _fill(sheet, {"C-001": {"cung_ho": "co"}, "C-002": {"cung_ho": "Có"}, "MOI-01": extra}, delimiter=";")
    assert sr.main(compare) == 0
    assert '"bat_dong": 1' in capsys.readouterr().out
    off = list(csv.DictReader((tmp_path / "bat-dong.csv").read_text(encoding="utf-8-sig").splitlines()))
    assert [(r["ma_ca"], r["dang_dung"], r["nguoi_ra"]) for r in off] == [("T-001", "KHONG", "CO")]
    written = yaml.safe_load(new.read_text(encoding="utf-8"))
    assert [c["vars"]["same_household"] for c in written] == ["CO"]
    assert written[0]["description"].split()[2] == "nguoi_ra"  # household_pairs.py đọc kiểu cặp ở chữ thứ ba
    assert sr.main(compare) == 2  # lần sau không ghi đè tệp cặp mới


def test_old_name_sheet_records_the_reviewer_and_marks_disagreements(tmp_path, monkeypatch, capsys):
    names = tmp_path / "ten.csv"
    shutil.copy(sr.OLD_NAMES, names)
    monkeypatch.setattr(sr, "OLD_NAMES", names)
    sheet = tmp_path / "phieu.csv"
    assert sr.main(["phieu", "ten-cu", "--out", str(sheet)]) == 0
    text = sheet.read_text(encoding="utf-8-sig")
    assert not re.search(r"khoản \d", text)
    assert "expected" not in text
    rows = sr.old_names()
    answers = {r["id"]: {"xa_moi": r["expected_commune_name"].replace("|", "; ").lower()} for r in rows}
    split = next(r for r in rows if "|" in r["expected_commune_name"])
    answers[split["id"]] = {
        "xa_moi": split["expected_commune_name"].split("|")[0]
    }  # thiếu một xã của đơn vị bị chia
    _fill(sheet, answers)
    compare = ["so", "ten-cu", "--sheet", str(sheet), "--out", str(tmp_path), "--reviewer"]
    assert sr.main([*compare, "claude"]) == 2  # trùng người soạn
    assert {r["reviewer_2"] for r in sr.old_names()} == {""}
    capsys.readouterr()
    assert sr.main([*compare, "vai-a"]) == 0
    assert '"bat_dong": 1' in capsys.readouterr().out
    after = {r["id"]: r for r in sr.old_names()}
    assert {r["reviewer_2"] for r in after.values()} == {"vai-a"}
    assert [k for k, r in after.items() if "bất đồng" in r["note"]] == [split["id"]]
    assert [r["expected_commune_code"] for r in after.values()] == [r["expected_commune_code"] for r in rows]


def test_the_real_pair_files_can_be_reviewed():
    """Phiếu đủ cặp của ba tệp, và nhãn không dồn về một đầu phiếu."""
    marks = [p["dang_dung"] for p in sr.pairs(sr.PAIR_FILES).values()]
    assert len(marks) == 103 + 44 + 30
    assert {"CO", "KHONG"} <= set(marks[:20])
    assert {"CO", "KHONG"} <= set(marks[-20:])


@pytest.mark.parametrize("text", ["Xã Ea Ly; xã Ea Bá", "ea ly|Ea Ba", "x. Ea Bá, x. Ea Ly"])
def test_commune_names_compare_without_prefix_or_accents(text):
    assert sr._names(text) == sr._names("Xã Ea Ly|Xã Ea Bá")
