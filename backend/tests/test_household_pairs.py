"""Các cặp tin "hai hộ hay một hộ" (eval/cases/cap-ho.yaml, F09 AC-F09-02): tập đo có đủ hai phía và không mang dữ liệu thật."""

import re
import sys
from collections import Counter
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

CASES = yaml.safe_load((ROOT / "eval" / "cases" / "cap-ho.yaml").read_text(encoding="utf-8"))


def test_the_pairs_cover_both_sides_and_carry_no_phone_number():
    labels = Counter(c["vars"]["same_household"] for c in CASES)
    assert set(labels) == {"KHONG", "CO"}
    assert min(labels.values()) >= 40
    said = " ".join(c["vars"][k] for c in CASES for k in ("text_a", "text_b"))
    assert not re.search(r"\d{6,}", said)
