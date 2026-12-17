"""F24 US7 (T036, AC-F24-04, AC-F24-21): bộ chạy đầu–cuối và pass^k.

Mô hình giả lập hỏng theo hạt giống; không gọi mạng. Mười kịch bản thật chạy bằng bộ quy tắc, và vài lỗi được cố ý
gài vào lõi để chắc rằng kịch bản bắt được chúng. Dữ liệu tổng hợp, số 0900000xxx.
"""

from __future__ import annotations

import ast
import random
import sys
from pathlib import Path

import pytest
import yaml

from cuunan.domain.enums import Hazard, Vulnerable, WaterTrend
from cuunan.extraction.llm import LlmError, LlmFields
from cuunan.service import center as center_module

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from eval import e2e_runner as e2e  # noqa: E402

SCENARIOS = {s["id"]: s for s in e2e.load_scenarios()}
TRAPPED = LlmFields(
    reporter_is_victim=True,
    people_count=4,
    vulnerable=[Vulnerable.NGUOI_GIA],
    hazards=[Hazard.NUOC_DANG, Hazard.MAC_KET],
    water_trend=WaterTrend.DANG_LEN,
    says_already_safe=False,
    address_text="thôn Mỹ Xuân xã Hòa Thịnh",
    confidence=0.9,
)


class SeededLlm:
    """Mô hình giả lập: mỗi tin có xác suất ``fail`` không trả lời được, theo hạt giống."""

    provider = "ollama"
    cloud = False

    def __init__(self, rng: random.Random, fail: float) -> None:
        self.rng, self.fail = rng, fail

    def model_for(self, large: bool) -> str:
        return "gia-lap"

    def extract(self, text: str, *, large: bool = False, attempt: int = 0) -> LlmFields:
        if self.rng.random() < self.fail:
            raise LlmError("giả lập không trả lời")
        return TRAPPED


def _run(sid: str = "s", index: int = 1, *, passed: bool = True, valid: bool = True, **over) -> e2e.Run:
    base = {
        "scenario_id": sid,
        "run_index": index,
        "valid": valid,
        "excluded_reason": None if valid else "có tin không phải live",
        "passed": passed,
        "first_failure": None if passed else "xep-muc",
        "failures": [],
        "violations": [],
        "sources": {"live": 1},
        "model_versions": ["gia-lap"],
        "duration_s": 0.1,
    }
    return e2e.Run(**{**base, **over})


# --- pass^k ----------------------------------------------------------------------------------------------------------
def test_pass_k_requires_all_runs():
    rng = random.Random(20261217)
    results = {
        f"kb-{i}": [_run(f"kb-{i}", k, passed=rng.random() < 0.8) for k in range(5)] for i in range(10)
    }
    want = [sid for sid, runs in results.items() if all(r.passed for r in runs)]
    out = e2e.pass_k(results, 5)
    assert 0 < len(want) < 10  # hạt giống cho cả kịch bản đạt đủ lẫn kịch bản hỏng một lượt
    assert out["passed"] == want
    assert out["value"] == len(want) / 10
    assert e2e.pass_k(results, 1)["value"] > out["value"]
    assert e2e.pass_k({}, 5)["value"] is None


def test_cached_or_rules_runs_excluded():
    """Lượt rơi về quy tắc bị loại kèm lý do và được chạy bù; thiếu lượt hợp lệ thì kịch bản không được tính đạt."""
    rng = random.Random(1)
    runs = e2e.run_scenario(SCENARIOS["ket-mai"], 3, "ollama", lambda: SeededLlm(rng, 0.4))
    dropped = [r for r in runs if not r.valid]
    assert dropped, "hạt giống này phải có lượt rơi về quy tắc"
    assert all("rules" in r.excluded_reason for r in dropped)
    assert sum(r.valid for r in runs) == 3
    assert all(r.sources == {"live": 1} for r in runs if r.valid)

    always_down = e2e.run_scenario(SCENARIOS["ket-mai"], 2, "ollama", lambda: SeededLlm(rng, 1.0))
    assert len(always_down) == 4  # dừng sau gấp đôi số lượt
    assert e2e.pass_k({"ket-mai": always_down}, 2) == {
        "k": 2,
        "value": 0.0,
        "passed": [],
        "not_enough": ["ket-mai"],
    }
    cached = _run(valid=False)
    assert e2e.pass_k({"s": [cached, _run(index=2)]}, 1)["passed"] == ["s"]


def test_runs_do_not_share_a_cache():
    """Bộ đệm chung sẽ biến năm lượt thành một lượt lặp lại."""
    calls = []

    class Counting(SeededLlm):
        def extract(self, text: str, *, large: bool = False, attempt: int = 0) -> LlmFields:
            calls.append(text)
            return super().extract(text)

    runs = e2e.run_scenario(SCENARIOS["ket-mai"], 2, "ollama", lambda: Counting(random.Random(0), 0.0))
    assert [r.valid for r in runs] == [True, True]
    assert len(calls) == 2


# --- Điểm hỏng đầu tiên ------------------------------------------------------------------------------------------------
def test_first_failure_point():
    final = [("dieu-dong", "x"), ("xep-muc", "y")]
    assert e2e._first_failure([], final) == "xep-muc"
    assert e2e._first_failure([("gop", "z"), ("trich-xuat", "t")], final) == "gop"
    assert e2e._first_failure([], []) == "chinh-sach"


def test_an_extraction_miss_is_named_before_its_consequences():
    blind = TRAPPED.model_copy(update={"hazards": [], "vulnerable": [], "water_trend": WaterTrend.KHONG_RO})

    class Blind(SeededLlm):
        def extract(self, text: str, *, large: bool = False, attempt: int = 0) -> LlmFields:
            return blind

    scenario = {
        "id": "thu",
        "steps": [
            {
                "ingest": {
                    "as": "A",
                    "text": "thôn Mỹ Xuân xã Hòa Thịnh, nhờ giúp với",
                    "expect": {"hazards": ["mac_ket"], "priority": "P1"},
                }
            },
            {"decide_plan": {"approve": "all"}},
        ],
        "expect_final": [{"incident": "A", "state": "ASSIGNED"}],
    }
    run = e2e.run_once(scenario, "ollama", 1, lambda: Blind(random.Random(0), 0.0))
    assert run.valid
    assert not run.passed
    assert run.first_failure == "trich-xuat"
    assert any("không có phương án" in f for f in run.failures)


# --- Bộ chạy chỉ dùng lệnh công khai -------------------------------------------------------------------------------------
def test_runner_uses_public_api_only():
    """AG5: không gọi hàm riêng của lõi, không gán vào sự vụ hay kho."""
    tree = ast.parse((ROOT / "eval" / "e2e_runner.py").read_text(encoding="utf-8"))
    private = {
        n.attr
        for n in ast.walk(tree)
        if isinstance(n, ast.Attribute) and n.attr.startswith("_") and not n.attr.startswith("__")
    }
    assert private == set()
    assigned = set()
    for node in ast.walk(tree):
        targets = node.targets if isinstance(node, ast.Assign) else []
        if isinstance(node, ast.AugAssign | ast.AnnAssign):
            targets = [node.target]
        assigned |= {ast.unparse(t) for t in targets if isinstance(t, ast.Attribute)}
    assert assigned <= {"self.rng", "session.marks", "session.clock.now"}
    called = {
        n.func.attr
        for n in ast.walk(tree)
        if isinstance(n, ast.Call)
        and isinstance(n.func, ast.Attribute)
        and ast.unparse(n.func.value) in {"c", "center", "session.center"}
    }
    assert called <= {
        "ingest",
        "tick",
        "propose_dispatch",
        "decide_plan",
        "review",
        "set_priority",
        "record_callback",
        "escalate",
        "return_to_queue",
        "team_update",
        "incident",
        "close",
    }


# --- Mười kịch bản (T037) -----------------------------------------------------------------------------------------------
def test_ten_scenarios_are_declared():
    files = {s["file"].name for s in SCENARIOS.values()}
    assert len(SCENARIOS) == len(files) == 10
    rows = yaml.safe_load((ROOT / "eval" / "cases" / "manifest.yaml").read_text(encoding="utf-8"))
    assert {f"../e2e/{f}" for f in files} <= {r["file"] for r in rows}


@pytest.mark.parametrize("sid", SCENARIOS)
def test_scenario_passes_with_rules(sid):
    run = e2e.run_once(SCENARIOS[sid])
    assert run.valid
    assert (run.failures, run.violations) == ([], [])


def test_unknown_keys_are_refused():
    good = {"id": "x", "steps": [{"propose_dispatch": {}}], "expect_final": [{"incident_count": 0}]}
    e2e.check_scenario(good)
    for bad in (
        {**good, "steps": [{"propose": {}}]},
        {**good, "steps": [{"team_update": {"incident": "A", "status": "da_den"}}]},
        {**good, "steps": [{"ingest": {"as": "A", "text": "x", "expect": {"muc": "P1"}}}]},
        {**good, "expect_final": [{"incident": "A", "muc": "P1"}]},
        {**good, "expect_final": []},
    ):
        with pytest.raises(e2e.ScenarioError):
            e2e.check_scenario(bad)


# --- Lỗi gài vào lõi phải bị kịch bản bắt ---------------------------------------------------------------------------------
def test_scenarios_catch_a_lost_p1_floor(monkeypatch):
    monkeypatch.setattr(center_module, "keep_p1_floor", lambda old, new: (new, False))
    run = e2e.run_once(SCENARIOS["giu-p1-khi-nuoc-rut"])
    assert not run.passed
    assert any(v.startswith("AG4") for v in run.violations)


def test_scenarios_catch_a_solver_that_sends_the_same_team_back(monkeypatch):
    monkeypatch.setattr(center_module.CommandCenter, "_not_reached", lambda self: frozenset())
    run = e2e.run_once(SCENARIOS["doi-khong-toi-duoc"])
    assert not run.passed
    assert run.first_failure == "dieu-dong"


def test_scenarios_catch_p2_taking_the_only_team(monkeypatch):
    """Bỏ thứ tự bậc của bộ giải: đội đi hai yêu cầu nhẹ ở gần, ca nguy kịch ở lại."""
    from cuunan.dispatch import solver

    real = solver.plan_dispatch

    def light_first(incidents, teams, now, **kw):
        light = [i for i in incidents if i.triage.category.value != "P1"]
        return real(light or incidents, teams, now, **kw)

    monkeypatch.setattr(center_module, "plan_dispatch", light_first)
    run = e2e.run_once(SCENARIOS["hai-p2-khong-vuot-p1"])
    assert not run.passed
    assert run.first_failure == "dieu-dong"


# --- Báo cáo -----------------------------------------------------------------------------------------------------------
def test_command_writes_a_summary_without_message_text(tmp_path, capsys):
    assert e2e.main(["--provider", "none", "--runs", "1", "--only", "ket-mai", "--out", str(tmp_path)]) == 0
    text = (tmp_path / "report.md").read_text(encoding="utf-8")
    assert "không dùng làm kết quả" in text
    assert "không phải pass^k của mô hình" in text
    for name in ("summary.json", "report.json", "report.md"):
        body = (tmp_path / name).read_text(encoding="utf-8")
        assert "0900000301" not in body
        assert "bà 82 tuổi" not in body
    assert "ket-mai: 1/1" in capsys.readouterr().out


def test_command_refuses_what_it_cannot_run(capsys):
    assert e2e.main(["--provider", "none", "--only", "khong-co"]) == 2
    with pytest.raises(SystemExit):
        e2e.main(["--provider", "anthropic"])
