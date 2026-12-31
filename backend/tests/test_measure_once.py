"""Lệnh đo một lần trên tập giữ riêng (F24, PROTOCOL.md mục 2.1): điều kiện từ chối, dấu vết để lại, không lộ văn bản tin."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from eval import measure_once as mo  # noqa: E402

COMMIT = "a" * 40


def metric(value, unit="tỷ lệ", n=30):
    return {"value": value, "unit": unit, "n": n, "ci_low": value, "ci_high": value}


def fake_measure(*, violations=0, level="P1", boom=False, only=mo.SETUPS):
    """Ghi đúng hình dạng tệp của các bước thật, không mở tập nào."""

    def run(plan, out, *, jobs):
        if boom:
            raise mo.StepError("bước hỏng")
        for u in mo.SETUPS:
            changed = u in only  # chỉ cấu hình này bị vi phạm hay đổi mức
            for s in plan.scenarios:
                metrics = {name: metric(0.5) for name, _ in mo.SCENARIO_ROWS}
                metrics["true_case_downgraded_as_fake"] = metric(0, "ca")
                metrics["invariant_violations"] = metric(violations if changed else 0, "vi phạm")
                rows = [{"msg_id": "X-1", "level": level if changed else "P1"}]
                mo._write(out / u.folder / s / "report.json", {"metrics": metrics})
                mo._write(out / u.folder / s / "tung-tin.json", {"rows": rows})
            counts = {"total": 2, "pass": 1, "fail": 1, "known_defect": 0, "violations": 0}
            for c in plan.cases:
                mo._write(
                    out / u.folder / f"{Path(c).stem}.json", {"summary": {"counts": counts}, "cases": []}
                )
        if plan.pairs:
            body = {"pairs": 50, "word_accuracy": 0.9123, "failures": ["N01"]}
            mo._write(out / f"{Path(plan.pairs).stem}.json", body)

    return run


@pytest.fixture
def ready(monkeypatch):
    monkeypatch.setattr(mo, "commit", lambda: COMMIT)
    monkeypatch.setattr(mo, "check_register", lambda: None)
    monkeypatch.setattr(mo, "measure", fake_measure())


def run(tmp_path, name="lan-1", **kw):
    return mo.official(tmp_path / name, rehearse=kw.pop("rehearse", False), jobs=1, results=tmp_path, **kw)


def test_the_run_keeps_the_commit_the_notice_and_a_hash_of_every_file(ready, tmp_path):
    assert run(tmp_path) == 0
    done = json.loads((tmp_path / "lan-1" / mo.MANIFEST).read_text(encoding="utf-8"))
    assert done["git_commit"] == COMMIT
    assert done["finished_at"] is not None
    kept = {p.relative_to(tmp_path / "lan-1").as_posix() for p in (tmp_path / "lan-1").rglob("*.*")}
    assert set(done["files"]) == kept - {mo.MANIFEST}
    text = (tmp_path / "lan-1" / "README.md").read_text(encoding="utf-8")
    assert mo.NOTICE in text
    assert "91,2%" in text
    head = next(ln for ln in text.splitlines() if ln.startswith("| Chỉ số"))
    for s in mo.OFFICIAL.scenarios:  # hai cấu hình đứng cạnh nhau, không giấu cột nào
        assert f"| {s}, Chung kết | {s}, chỉ quy tắc |" in head
    assert text.count("giu-rieng-01.yaml") == 2


def test_a_finished_run_can_never_be_repeated(ready, tmp_path):
    run(tmp_path)
    for flag in (False, True):
        with pytest.raises(mo.RefusedError, match="chỉ đo một lần"):
            run(tmp_path, "lan-2", after_failure=flag)


def test_a_rehearsal_does_not_use_up_the_run(ready, tmp_path):
    run(tmp_path, "thu", rehearse=True)
    assert mo.REHEARSAL_NOTICE in (tmp_path / "thu" / "README.md").read_text(encoding="utf-8")
    assert run(tmp_path) == 0


def test_rehearsal_opens_no_held_out_file():
    held_out = {*mo.OFFICIAL.scenarios, *mo.OFFICIAL.cases}
    assert not held_out & {*mo.REHEARSAL.scenarios, *mo.REHEARSAL.cases}
    assert mo.REHEARSAL.pairs is None


def test_a_broken_run_leaves_a_trace_and_must_be_declared(ready, monkeypatch, tmp_path):
    monkeypatch.setattr(mo, "measure", fake_measure(boom=True))
    with pytest.raises(mo.StepError):
        run(tmp_path)
    assert [p.name.startswith("lan-1.hong-") for p in tmp_path.iterdir()] == [True]
    monkeypatch.setattr(mo, "measure", fake_measure())
    with pytest.raises(mo.RefusedError, match="kê khai"):
        run(tmp_path)
    assert run(tmp_path, after_failure=True) == 0


@pytest.mark.parametrize("setup", mo.SETUPS, ids=lambda u: u.folder)
def test_a_broken_invariant_in_either_setup_stops_publication(ready, monkeypatch, tmp_path, setup):
    monkeypatch.setattr(mo, "measure", fake_measure(violations=1, only=(setup,)))
    assert run(tmp_path) == 1


def test_the_measured_final_setup_is_the_one_on_stage():
    """Số công bố phải là số của cấu hình đem thi: đổi demo.env mà quên lệnh đo thì ca này đỏ."""
    lines = (ROOT / "infra/offline/demo.env").read_text(encoding="utf-8").splitlines()
    stage = dict(ln.split("=", 1) for ln in lines if ln.startswith("CUUNAN_"))
    assert mo.FINAL.env == {k: stage[k] for k in mo.FINAL.env}
    assert {u.second_reader for u in mo.SETUPS} == {True, False}


def test_both_setups_reach_every_step(monkeypatch, tmp_path):
    seen = []

    def step(args, setup=mo.FINAL):
        seen.append((Path(args[0]).name if args[0] != "-m" else args[1], setup.folder))
        if "--out" in args:
            out = Path(args[args.index("--out") + 1])
            for name in ("report.json", "so-sanh.json", "summary.json"):
                mo._write(out / name, {})
            mo._write(out / "cases.json", [])
        return 0

    monkeypatch.setattr(mo, "run_step", step)
    mo.measure(mo.REHEARSAL, tmp_path, jobs=1)
    tools = {"cuunan.replay.cli", "metrics.py", "compare.py", "run_cases.py"}
    assert set(seen) == {(t, u.folder) for t in tools for u in mo.SETUPS}


@pytest.mark.parametrize("why", ["commit", "check_register"])
def test_nothing_is_opened_when_refused(ready, monkeypatch, tmp_path, why):
    def refuse():
        raise mo.RefusedError(why)

    monkeypatch.setattr(mo, why, refuse)
    with pytest.raises(mo.RefusedError):
        run(tmp_path)
    assert list(tmp_path.iterdir()) == []


def test_verify_compares_row_by_row_at_the_same_commit(ready, monkeypatch, tmp_path):
    run(tmp_path)
    assert mo.verify(tmp_path / "lan-1", jobs=1) == 0
    for setup in mo.SETUPS:
        monkeypatch.setattr(mo, "measure", fake_measure(level="P2", only=(setup,)))
        assert mo.verify(tmp_path / "lan-1", jobs=1) == 1
    monkeypatch.setattr(mo, "commit", lambda: "b" * 40)
    with pytest.raises(mo.RefusedError, match="commit khác"):
        mo.verify(tmp_path / "lan-1", jobs=1)


def test_case_results_drop_every_sentence():
    rows = [
        {
            "case": "01",
            "level": "P2",
            "pass": False,
            "violation": False,
            "reasons": [{"code": "EXPECT", "message_vi": "nước tới cổ mà ra P2"}],
            "text": "nước tới cổ",
        }
    ]
    assert mo.without_text(rows) == [
        {"case": "01", "level": "P2", "pass": False, "violation": False, "codes": ["EXPECT"]}
    ]


@pytest.mark.parametrize("setup", mo.SETUPS, ids=lambda u: u.folder)
def test_a_step_ignores_the_settings_of_the_machine(monkeypatch, setup):
    """Biến CUUNAN_* đang đặt trên máy (chế độ, mô hình) không được lọt vào lượt đo; lỗi chỉ hiện loại lỗi."""
    monkeypatch.setenv("CUUNAN_MODE", "ONLINE")
    monkeypatch.setenv("CUUNAN_LLM_PROVIDER", "ollama")
    monkeypatch.setenv("CUUNAN_DEDUP_RADIUS_M", "5")
    monkeypatch.setenv("CUUNAN_SECOND_READER", str(not setup.second_reader).lower())
    want = {**mo.BASE_ENV, "CUUNAN_SECOND_READER": str(setup.second_reader).lower()}
    probe = (
        "import os, sys; own = {k: v for k, v in os.environ.items() if k.startswith('CUUNAN_')};"
        f"sys.exit(0 if own == {want!r} else 7)"
    )
    assert mo.run_step(["-c", probe], setup) == 0
    with pytest.raises(mo.StepError) as caught:
        mo.run_step(["-c", "raise SystemExit('ValueError: cứu tôi với') if False else exit(5)"])
    assert "mã thoát 5" in str(caught.value)


def test_the_settings_file_of_the_machine_stops_the_run(monkeypatch, tmp_path):
    monkeypatch.setattr(mo, "ROOT", tmp_path)
    (tmp_path / ".env").touch()
    with pytest.raises(mo.RefusedError, match=r"\.env"):
        mo.check_register()


def test_a_tool_that_crashes_is_not_taken_for_a_measured_failure(monkeypatch, tmp_path):
    """Ngoại lệ của Python cũng thoát với mã 1, như "có ca hỏng": phải nhìn vào tệp kết quả."""
    monkeypatch.setattr(mo, "run_step", lambda args, setup: 1)
    with pytest.raises(mo.StepError, match=r"report\.json"):
        mo.measure_scenario("S1-dong-dak-lak-2025-11", tmp_path, mo.FINAL)
