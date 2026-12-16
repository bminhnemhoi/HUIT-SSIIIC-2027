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
