"""F22 T020: lệnh đo ảnh hưởng của điểm nguy cơ xã trên S1, và ba tiêu chí SC-003, SC-004, SC-005 mà nó canh.

Kiểm thử không khóa số ca đổi mức: số đó đi theo quy tắc xếp mức, xem bảng R-12 của specs/022-commune-risk-layer/research.md.
"""

from __future__ import annotations

import sys
from dataclasses import replace
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from eval import commune_risk_effect as effect  # noqa: E402

from cuunan.replay import load_scenario  # noqa: E402


def test_layer_on_s1_only_raises_and_starts_nothing():
    """Cả S1, tắt rồi bật lớp từ mưa dựng: recall P1 không giảm, không ca nào rời P1, U chỉ tăng và tăng không quá 15."""
    scenario = load_scenario(ROOT / "data", effect.S1)
    off, on = effect.replay(scenario, None), effect.replay(scenario, effect.LAYER)
    got = effect.compare(off, on)
    assert effect.broken_rules(got) == []
    assert got["max_shift"] > 0  # lớp thật sự được dùng, không phải hai lượt giống nhau
    assert got["r_sources"]["diem_xa"] > 0
    assert 0 < got["clipped"] <= sum(got["r_sources"].values())
    assert effect.compare(off, off)["r_sources"].keys() == {"tat"}


def _run(
    level: str = "P2", *, shift: float = 0.0, besides_r: bool = False, sent: int = 4, recall: float = 1.0
):
    return effect.Run(
        cases={"S1-1": effect.Case("P1", "P1"), "S1-2": effect.Case(level, "P3")},
        scorings=[effect.Scoring(shift, besides_r, "diem_xa")],
        actions={"tin gửi đi": sent},
        report={"incident_p1_recall": recall},
    )


@pytest.mark.parametrize(
    ("on", "why"),
    [
        (_run(recall=0.9), "recall P1 giảm"),
        (replace(_run(), cases={"S1-1": effect.Case("P2", "P1"), "S1-2": effect.Case("P2", "P3")}), "rời P1"),
        (_run(shift=15.1), "quá 15"),
        (_run(shift=-0.5), "kéo U xuống"),
        (_run(besides_r=True), "khác R"),
        (_run(sent=5), "sinh thêm"),
    ],
    ids=["recall", "roi-p1", "qua-15", "ha-u", "khac-r", "hanh-dong"],
)
def test_forbidden_effect_is_named(on, why):
    [found] = effect.broken_rules(effect.compare(_run(), on))
    assert why in found


def test_raised_cases_are_listed_with_their_label():
    got = effect.compare(_run("P3"), _run("P2", shift=9.0))
    assert got["moved"] == {"P3 → P2": ["S1-2 (nhãn P3)"]}
    assert effect.broken_rules(got) == []  # lên P2 là hệ quả đã biết của công thức (AC-F22-24)


def test_runs_with_different_incidents_are_not_compared():
    with pytest.raises(SystemExit, match="không so được"):
        effect.compare(_run(), replace(_run(), cases={}))
