"""Lệnh đo một lần trên tập giữ riêng (F24, PROTOCOL.md mục 2.1): điều kiện từ chối, dấu vết để lại, không lộ văn bản tin."""

from __future__ import annotations

import _thread
import json
import re
import sys
import threading
import time
from contextlib import contextmanager
from pathlib import Path
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from eval import measure_once as mo  # noqa: E402
from eval.metrics import METRICS, Row, Table  # noqa: E402

COMMIT = "a" * 40


def metric(value, unit="tỷ lệ", n=30):
    return {"value": value, "unit": unit, "n": n, "ci_low": value, "ci_high": value}


def fake_measure(
    *,
    violations=0,
    level="P1",
    boom=(),
    only=mo.SETUPS,
    ident: str | None = COMMIT[:12],
    errors=(),
    compare=None,
    baselines=False,
    pairs=None,
):
    """Ghi đúng hình dạng tệp của các bước thật, không mở tập nào. ``boom``: các kế hoạch bị hỏng giữa chừng."""

    def run(plan, out, *, jobs, root):
        if plan in boom:
            raise mo.StepError("bước hỏng")
        for u in mo.SETUPS:
            changed = u in only  # chỉ cấu hình này bị vi phạm hay đổi mức
            for s in plan.scenarios:
                metrics = {name: metric(0.5) for name, _ in mo.SCENARIO_ROWS}
                metrics["true_case_downgraded_as_fake"] = metric(0, "ca")
                metrics["invariant_violations"] = metric(violations if changed else 0, "vi phạm")
                rows = [{"msg_id": "X-1", "level": level if changed else "P1"}]
                run = {"git_commit": ident, "second_reader": u.second_reader}
                lost = [] if plan is mo.REHEARSAL else list(errors)
                mo._write(out / u.folder / s / "report.json", {"metrics": metrics})
                body = {"run": run, "replay_errors": lost, "rows": rows}
                mo._write(out / u.folder / s / "tung-tin.json", body)
                columns = [
                    {"label_vi": "Hệ thống", "metrics": metrics},
                    {"label_vi": "B1 Thứ tự đến", "metrics": {"p1_in_first_n": metric(0.123)}},
                    {"label_vi": "B3 Mô hình phân loại", "reason": "chưa huấn luyện"},
                ]
                broken = compare is not None and plan is not mo.REHEARSAL
                compared = {"columns": columns} if baselines or not broken else {}
                mo._write(
                    out / u.folder / s / "so-sanh.json",
                    compared | ({"reason": compare} if broken else {}),
                )
            summary = {
                "git_commit": ident,
                "counts": {"total": 6, "pass": 3, "fail": 3, "known_defect": 0, "violations": 0},
            }
            cases = [
                {"case": f"0{i}", "level": got, "expect": want}
                for i, (got, want) in enumerate(
                    [
                        ("P1", ["P1"]),
                        ("CHO_NGUOI_DUYET", ["P1"]),
                        ("P3", ["P1"]),
                        ("CHO_NGUOI_DUYET", ["P3"]),
                        ("CHO_NGUOI_DUYET", ["CHO_NGUOI_DUYET"]),
                        ("CHO_NGUOI_DUYET", []),
                    ]
                )
            ]
            for c in plan.cases:
                mo._write(out / u.folder / f"{Path(c).stem}.json", {"summary": summary, "cases": cases})
        body = {"pairs": 50, "word_accuracy": 0.9123, "failures": ["N01"]}
        if pairs and plan is not mo.REHEARSAL:
            body = {"reason": pairs}
        mo._write(out / f"{Path(plan.pairs).stem}.json", body)

    return run


@pytest.fixture
def ready(monkeypatch, tmp_path):
    """Mọi điều kiện đều đạt; ``ready`` là danh sách các commit đã được dựng bản chép. Không hỏi git của kho thật: sau lần đo thật
    thì kho có kết quả, và mọi ca ở đây sẽ bị từ chối."""
    copied = []

    @contextmanager
    def snapshot(ident):
        copied.append(ident)
        yield tmp_path / "ma"

    monkeypatch.setattr(mo, "commit", lambda: COMMIT)
    monkeypatch.setattr(mo, "snapshot", snapshot)
    monkeypatch.setattr(mo, "check_register", lambda root: None)
    monkeypatch.setattr(mo, "check_code", lambda root: None)
    monkeypatch.setattr(mo, "check_pairs", lambda root: None)
    monkeypatch.setattr(mo, "head", lambda root: COMMIT)
    monkeypatch.setattr(mo, "git", lambda *args: "")
    log = tmp_path / mo.LOG
    monkeypatch.setattr(mo, "failure_log", lambda: log.read_text(encoding="utf-8") if log.is_file() else "")
    monkeypatch.setattr(mo, "measure", fake_measure())
    return copied


def readme(tmp_path, name="lan-1"):
    return (tmp_path / name / "README.md").read_text(encoding="utf-8")


def run(tmp_path, name="lan-1", **kw):
    return mo.official(tmp_path / name, rehearse=kw.pop("rehearse", False), jobs=1, results=tmp_path, **kw)


def test_the_run_keeps_the_commit_the_notice_and_a_hash_of_every_file(ready, tmp_path):
    assert run(tmp_path) == 0
    done = json.loads((tmp_path / "lan-1" / mo.MANIFEST).read_text(encoding="utf-8"))
    assert done["git_commit"] == COMMIT
    assert done["finished_at"] is not None
    kept = {p.relative_to(tmp_path / "lan-1").as_posix() for p in (tmp_path / "lan-1").rglob("*.*")}
    assert set(done["files"]) == kept - {mo.MANIFEST}
    text = readme(tmp_path)
    assert mo.NOTICE in text
    assert "91,2%" in text
    heads = [ln for ln in text.splitlines() if ln.startswith("| Chỉ số")]
    assert len(heads) == len(mo.OFFICIAL.scenarios)  # mỗi kịch bản một bảng (PROTOCOL.md mục 2.1, điều 4)
    for s, head in zip(mo.OFFICIAL.scenarios, heads, strict=True):
        assert f"## {s}" in text
        assert "| Chung kết | chỉ quy tắc | B1 Thứ tự đến |" in head  # đứng cạnh nhau, không giấu cột nào
    assert text.count("giu-rieng-01.yaml") == 2


def test_the_published_page_shows_the_bad_numbers(ready, tmp_path):
    """H2 đặt ngưỡng cho F1 gộp trùng, H5 đòi so với đường cơ sở, H1 đòi độ nhạy P1 trên tệp ca: thiếu cột nào là giấu số xấu."""
    run(tmp_path)
    text = readme(tmp_path)
    by_name = {m[1]: ln for ln in text.splitlines() if (m := re.search(r"\(`(\w+)`\)", ln))}
    assert "| ≥ 85% | 50,0%" in by_name["dedup_pairwise_f1"]
    assert by_name["dedup_pairwise_f1"].count("**không đạt**") == 2
    assert "12,3%" in by_name["p1_in_first_n"]  # cột đường cơ sở
    assert by_name["invariant_violations"].count(" đạt") == 2
    assert "không áp dụng" in by_name["invariant_violations"]
    assert "B3 Mô hình phân loại: chưa huấn luyện" in text
    # Hai ca chuyển người dù nhãn đòi P1 hay P3; ca nhãn là chuyển người hay không đòi mức thì không tính.
    # 3 ca phải ra P1: một ra P1, một chuyển người, một bị xếp thấp
    assert "| giu-rieng-01.yaml | Chung kết | 6 | 3 | 3 | 0 | 0 | 2 | 3 | 1 | 1 | 1 |" in text


def test_the_thresholds_are_those_of_the_protocol():
    lines = (ROOT / "eval/PROTOCOL.md").read_text(encoding="utf-8").splitlines()
    for name, (said, *_) in mo.TARGETS.items():
        key = "`dedup_pairwise_precision` / `recall` / `f1`" if name == "dedup_pairwise_f1" else f"`{name}`"
        row = next(ln for ln in lines if ln.startswith(f"| {key} |"))
        assert said in row.split("|")[-2].replace("*", ""), name


def test_the_page_says_what_was_seen_before_the_run(ready, monkeypatch, tmp_path):
    run(tmp_path, "thu", rehearse=True)
    assert "17/12/2026" not in readme(tmp_path, "thu")
    monkeypatch.setattr(mo, "measure", fake_measure(boom=(mo.OFFICIAL,)))
    with pytest.raises(mo.StepError):
        run(tmp_path)
    broken = next(p.name for p in tmp_path.glob("lan-1.hong-*"))
    (tmp_path / mo.LOG).write_text(f"- {broken}: hết chỗ trên ổ đĩa\n", encoding="utf-8")
    monkeypatch.setattr(mo, "measure", fake_measure())
    run(tmp_path, after_failure=True)
    assert "S2 và S4 đã đo thăm dò hai lần ngày 17/12/2026" in readme(tmp_path)
    assert broken in readme(tmp_path)
    assert "đo lần đầu" not in readme(tmp_path)  # lần hỏng có thể đã chấm hai tệp ca
    assert mo._read(tmp_path / "lan-1" / mo.MANIFEST)["earlier_failed_runs"] == [broken]


def test_a_finished_run_can_never_be_repeated(ready, tmp_path):
    run(tmp_path)
    assert "`giu-rieng-01` và `giu-rieng-02` đo lần đầu" in readme(tmp_path)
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
    assert Path(mo.REHEARSAL.pairs).name != Path(mo.OFFICIAL.pairs).name


def test_a_broken_run_leaves_a_trace_and_must_be_declared(ready, monkeypatch, tmp_path):
    monkeypatch.setattr(mo, "measure", fake_measure(boom=(mo.OFFICIAL,)))
    with pytest.raises(mo.StepError):
        run(tmp_path)
    (broken,) = tmp_path.iterdir()
    assert broken.name.startswith("lan-1.hong-")
    monkeypatch.setattr(mo, "measure", fake_measure())
    for log in ("", f"- {broken.name}1: lần khác\n", f"- {broken.name}.hong-000000: lần khác\n"):
        (tmp_path / mo.LOG).write_text(log, encoding="utf-8")
        with pytest.raises(mo.RefusedError, match="kê khai"):
            run(tmp_path, after_failure=True)  # có cờ mà chưa kê khai đúng thư mục này
    (tmp_path / mo.LOG).write_text(f"- {broken.name}: hết chỗ trên ổ đĩa\n", encoding="utf-8")
    with pytest.raises(mo.RefusedError, match="kê khai"):
        run(tmp_path)
    assert run(tmp_path, after_failure=True) == 0


def test_the_failure_log_is_not_a_frozen_file():
    """Kê khai vào tệp đã đóng băng thì lệch băm, và lệnh đo từ chối tiếp."""
    log = (mo.RESULTS / mo.LOG).resolve().relative_to(ROOT).as_posix()
    assert log not in (ROOT / "eval/FROZEN.md").read_text(encoding="utf-8")


def test_a_fault_is_found_before_the_held_out_sets_are_opened(ready, monkeypatch, tmp_path):
    monkeypatch.setattr(mo, "measure", fake_measure(boom=(mo.REHEARSAL,)))
    with pytest.raises(mo.RefusedError, match="chưa mở tập giữ riêng: bước hỏng"):
        run(tmp_path)
    assert list(tmp_path.iterdir()) == []


def test_a_result_the_next_run_cannot_see_is_refused(ready, tmp_path):
    with pytest.raises(mo.RefusedError, match="phải nằm ngay trong"):
        run(tmp_path, "con/lan-1")
    assert run(tmp_path, "con/thu", rehearse=True) == 0


def test_paths_are_read_from_where_the_person_stands(monkeypatch, tmp_path):
    """Bước con chạy ở thư mục khác: đường dẫn tương đối làm kết quả rơi ra ngoài và lần đo hỏng giữa chừng."""
    seen = []
    monkeypatch.setattr(mo, "official", lambda out, **kw: seen.append(out) or 0)
    monkeypatch.setattr(mo, "verify", lambda folder, **kw: seen.append(folder) or 0)
    (tmp_path / "backend").mkdir()
    monkeypatch.chdir(tmp_path / "backend")
    assert mo.main(["--out", "../eval/results/lan-1"]) == mo.main(["--verify", "../eval/results/lan-1"]) == 0
    assert seen == [tmp_path / "eval/results/lan-1"] * 2


@pytest.mark.parametrize("ident", ["b" * 12, COMMIT[:12] + "-dirty"], ids=["commit-khac", "tep-sua-do"])
def test_a_step_that_ran_other_code_spoils_the_run(ready, monkeypatch, tmp_path, ident):
    real, other = fake_measure(), fake_measure(ident=ident)
    monkeypatch.setattr(
        mo, "measure", lambda plan, *a, **kw: (other if plan is mo.OFFICIAL else real)(plan, *a, **kw)
    )
    with pytest.raises(mo.StepError, match="sai commit"):
        run(tmp_path)
    assert not (tmp_path / "lan-1").exists()


def test_a_slow_git_does_not_throw_the_run_away(ready, monkeypatch, tmp_path):
    """Máy yếu: ``git describe`` quá 10 giây ở một bước thì bước đó ghi None. Khi đó chính bản chép trả lời thay."""
    real, silent = fake_measure(), fake_measure(ident=None)
    monkeypatch.setattr(
        mo, "measure", lambda plan, *a, **kw: (silent if plan is mo.OFFICIAL else real)(plan, *a, **kw)
    )
    assert run(tmp_path) == 0
    monkeypatch.setattr(mo, "past_runs", lambda results: [])
    warm = iter([COMMIT, COMMIT + "-dirty"])  # chạy thử xong thì còn sạch, đo xong thì không
    monkeypatch.setattr(mo, "head", lambda root: next(warm))
    with pytest.raises(mo.StepError, match="không còn đúng commit"):
        run(tmp_path, "lan-2")


@pytest.mark.parametrize("setup", mo.SETUPS, ids=lambda u: u.folder)
def test_a_broken_invariant_in_either_setup_stops_publication(ready, monkeypatch, tmp_path, setup):
    monkeypatch.setattr(mo, "measure", fake_measure(violations=1, only=(setup,)))
    assert run(tmp_path) == 1
    assert mo.STOP_NOTICE in readme(tmp_path)  # bản được trích phải tự nói, không chỉ màn hình
    assert mo._read(tmp_path / "lan-1" / mo.MANIFEST)["stop_publication"] is True


def test_the_measured_final_setup_is_the_one_on_stage():
    """Số công bố phải là số của cấu hình đem thi: đổi demo.env mà quên lệnh đo thì ca này đỏ."""
    lines = (ROOT / "infra/offline/demo.env").read_text(encoding="utf-8").splitlines()
    stage = dict(ln.split("=", 1) for ln in lines if ln.startswith("CUUNAN_"))
    assert mo.FINAL.env == {k: stage[k] for k in mo.FINAL.env}
    assert {u.second_reader for u in mo.SETUPS} == {True, False}


def fake_step(seen=None, *, broken=None, **replay):
    """Bước giả ghi đúng tệp mà bước thật ghi. ``broken``: công cụ dừng bằng ngoại lệ, không ghi gì."""

    def step(args, setup, root, *, ok=mo.MEASURED, stdout: Any = None):
        tool = args[1] if args[0] == "-m" else Path(args[0]).name
        if seen is not None:
            seen.append((tool, setup.folder, root))
        if tool == broken:
            if 1 not in ok:
                raise mo.StepError(f"{args[0]}: mã thoát 1 (RuntimeError)")
            return 1
        if "--json" in args:
            stdout.write(b'{"pairs": 2, "word_accuracy": 0.6, "failures": [{"id": "T2", "input": "x"}]}')
            return 0
        if "--rows" in args:
            rows = Path(args[args.index("--rows") + 1])
            body = {"replay_errors": [], "rows": []} | replay
            mo._write(rows, body)
            return int(bool(body["replay_errors"]))
        out = Path(args[args.index("--out") + 1])
        for name in ("report.json", "so-sanh.json", "summary.json"):
            mo._write(out / name, {})
        mo._write(out / "cases.json", [])
        return 0

    return step


def test_both_setups_reach_every_step(monkeypatch, tmp_path):
    """Mọi bước, ở cả hai cấu hình, chạy trong bản chép được giao."""
    seen = []
    monkeypatch.setattr(mo, "run_step", fake_step(seen))
    monkeypatch.setattr(mo, "without_text", lambda rows, cases: [])
    mo._write(tmp_path / "ma/eval/cases/tiep-nhan.yaml", [])
    mo.measure(mo.REHEARSAL, tmp_path / "ra", jobs=1, root=tmp_path / "ma")
    tools = {"cuunan.replay.cli", "metrics.py", "compare.py", "run_cases.py"}
    pairs = ("cuunan.nlp.evaluate", mo.FINAL.folder, tmp_path / "ma")  # lượt chạy thử cũng đi qua bước cặp
    assert set(seen) == {(t, u.folder, tmp_path / "ma") for t in tools for u in mo.SETUPS} | {pairs}


@pytest.mark.parametrize("how", ["hong", "ctrl-c"])
def test_an_abandoned_run_opens_no_further_set(monkeypatch, tmp_path, how):
    """Lần đo đã chắc chắn bỏ thì không mở thêm tập giữ riêng nào nữa."""
    opened = []

    def scenario(name, *_):
        opened.append(name)
        if how == "hong":
            raise mo.StepError("bước hỏng")
        threading.Timer(0.1, _thread.interrupt_main).start()
        time.sleep(1)

    monkeypatch.setattr(mo, "measure_scenario", scenario)
    monkeypatch.setattr(mo, "measure_cases", lambda name, *_: opened.append(name))
    monkeypatch.setattr(mo, "measure_pairs", lambda name, *_: opened.append(name))
    with pytest.raises(mo.StepError if how == "hong" else KeyboardInterrupt):
        mo.measure(mo.OFFICIAL, tmp_path, jobs=1, root=tmp_path)
    assert opened == [mo.OFFICIAL.scenarios[0]]


@pytest.mark.parametrize("why", ["commit", "check_register", "check_code", "check_pairs"])
def test_nothing_is_opened_when_refused(ready, monkeypatch, tmp_path, why):
    def refuse(*_):
        raise mo.RefusedError(why)

    monkeypatch.setattr(mo, why, refuse)
    with pytest.raises(mo.RefusedError):
        run(tmp_path)
    assert list(tmp_path.iterdir()) == []


def test_verify_rebuilds_the_measured_commit_and_compares_row_by_row(ready, monkeypatch, tmp_path):
    """Nhiều ngày sau, khi kết quả đã commit và mã đã đi tiếp: vẫn chạy lại đúng mã đã đo, không cần đổi nhánh."""
    run(tmp_path)
    monkeypatch.setattr(mo, "commit", lambda: "b" * 40)
    assert mo.verify(tmp_path / "lan-1", jobs=1) == 0
    assert ready == [COMMIT, COMMIT]
    for setup in mo.SETUPS:
        monkeypatch.setattr(mo, "measure", fake_measure(level="P2", only=(setup,)))
        assert mo.verify(tmp_path / "lan-1", jobs=1) == 1


def test_verify_refuses_a_missing_or_edited_result(ready, tmp_path, capsys):
    assert mo.main(["--verify", str(tmp_path / "khong-co")]) == 2
    run(tmp_path)
    rows = tmp_path / "lan-1" / mo.FINAL.folder / mo.OFFICIAL.scenarios[0] / "tung-tin.json"
    rows.write_text(rows.read_text(encoding="utf-8").replace('"P1"', '"P2"'), encoding="utf-8")
    assert mo.main(["--verify", str(tmp_path / "lan-1")]) == 2  # không đổ cho mã đo
    assert "bị sửa sau khi đo" in capsys.readouterr().err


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
    cases = [{"vars": {"text": "nước tới cổ", "expect_priority": "P1", "expect_not_priority": ["P2", "P3"]}}]
    assert mo.without_text(rows, cases) == [
        {
            "case": "01",
            "level": "P2",
            "expect": ["P1"],  # ca P1 bị xếp thấp phải phân biệt được với ca chỉ sai mã xã
            "expect_not": ["P2", "P3"],
            "pass": False,
            "violation": False,
            "codes": ["EXPECT"],
        }
    ]


SENTENCE = "Mọi người cho em hỏi gấp, nước tới cổ rồi"


def test_a_message_that_breaks_the_pipeline_is_counted_not_hidden(monkeypatch, tmp_path):
    """Tin lỗi không có dòng nào thì mọi tỷ lệ tính trên tập thiếu tin: phải thành "chưa xếp mức", và không chép chữ của tin."""
    scenario = "S1-dong-dak-lak-2025-11"
    folder = tmp_path / "ma/data/scenarios" / scenario
    folder.mkdir(parents=True)
    messages = [{"msg_id": "B-2", "t_offset_s": 5, "text": SENTENCE}, {"msg_id": "A-1", "t_offset_s": 9}]
    labels = [{"msg_id": "B-2", "urgency": "P1", "incident_id": "I-9"}, {"msg_id": "A-1", "urgency": "P3"}]
    for name, rows in (("messages.jsonl", messages), ("labels.jsonl", labels)):
        text = "\n".join(json.dumps(r, ensure_ascii=False) for r in rows)
        (folder / name).write_text(text, encoding="utf-8")
    errors = [f"B-2: RuntimeError: {SENTENCE}: hỏng"]
    monkeypatch.setattr(mo, "run_step", fake_step(replay_errors=errors))
    mo.measure_scenario(scenario, tmp_path / "ra", mo.FINAL, tmp_path / "ma")
    saved = tmp_path / "ra" / mo.FINAL.folder / scenario / "tung-tin.json"
    assert "nước" not in saved.read_text(encoding="utf-8")
    body = mo._read(saved)
    assert body["replay_errors"] == ["B-2: RuntimeError"]
    assert body["rows"][0] == {
        "msg_id": "B-2",
        "order": 0,
        "gold_incident": "I-9",
        "gold_urgency": "P1",
        "gold_false_or_stale": False,
        "level": None,
    }
    lost = Table(Row.read(r) for r in body["rows"])
    measured = {m.name: m.of(lost, lost.ones) for m in METRICS}
    assert measured["incident_p1_recall"] == (0.0, 1)
    assert measured["p1_under_triage_rate"] == (1.0, 1)


@pytest.mark.parametrize(
    ("trouble", "said"),
    [
        ({"errors": ["B-2: RuntimeError"]}, "1 tin làm hệ thống ném lỗi (RuntimeError)"),
        ({"compare": "eval/compare.py: mã thoát 1 (RuntimeError)"}, "không có bảng so sánh"),
        ({"compare": "mã thoát 1", "baselines": True}, "không có phần bỏ bớt từng thành phần (mã thoát 1)"),
        ({"pairs": "mã thoát 1 (KeyError)"}, "cap-chuan-hoa.yaml: chưa chấm được (mã thoát 1 (KeyError))"),
    ],
    ids=["tin-loi", "so-sanh-hong", "cat-bo-hong", "cap-hong"],
)
def test_a_partial_fault_keeps_the_measured_numbers_and_is_published(
    ready, monkeypatch, tmp_path, trouble, said
):
    monkeypatch.setattr(mo, "measure", fake_measure(**trouble))
    assert run(tmp_path) == 1
    text = readme(tmp_path)
    assert said in text
    assert "B-2" not in text  # mã tin sai không hiện ra màn hình
    assert "50,0%" in text
    assert ("| B1 Thứ tự đến |" in text) is ("compare" not in trouble or "baselines" in trouble)
    assert ("Chuẩn hóa 50 cặp" in text) is ("pairs" not in trouble)
    monkeypatch.setattr(mo, "gaps", lambda plan, out: ["hỏng"])
    with pytest.raises(mo.StepError, match="hỏng"):  # chạy thử mà chưa trọn thì phải sửa trước khi đo
        run(tmp_path, "thu", rehearse=True)


def test_a_broken_comparison_does_not_undo_the_main_numbers(monkeypatch, tmp_path):
    def broken(args, *rest, **kw):
        if args[0] in ("-c", "eval/compare.py"):
            raise mo.StepError("mã thoát 1 (RuntimeError)")
        return fake_step()(args, *rest, **kw)

    monkeypatch.setattr(mo, "run_step", broken)
    mo.measure_scenario("S1", tmp_path, mo.FINAL, tmp_path)
    folder = tmp_path / mo.FINAL.folder / "S1"
    assert (folder / "report.json").is_file()
    assert mo._read(folder / "so-sanh.json") == {"reason": "mã thoát 1 (RuntimeError)"}


def test_the_baselines_survive_a_message_that_breaks_the_ablations(monkeypatch, tmp_path):
    """Phần cắt bỏ phát lại cả kịch bản nên một tin lỗi là mất cả bảng; đường cơ sở không đi qua hệ thống (H5 cần chúng)."""
    scenario, real = "S1-dong-dak-lak-2025-11", mo.run_step

    def step(args, *rest, **kw):
        if args[0] == "eval/compare.py":
            raise mo.StepError("mã thoát 1 (RuntimeError)")
        if args[0] == "-c":
            return real(args, *rest, **kw)
        return fake_step(scenario=scenario, rows=rows)(args, *rest, **kw)

    rows = [{"msg_id": "A", "order": 0, "gold_incident": "I", "gold_urgency": "P1", "level": "P1"}]
    monkeypatch.setattr(mo, "run_step", step)
    mo.measure_scenario(scenario, tmp_path, mo.FINAL, ROOT)
    body = mo._read(tmp_path / mo.FINAL.folder / scenario / "so-sanh.json")
    assert body["reason"] == "mã thoát 1 (RuntimeError)"
    assert {c["key"] for c in body["columns"] if "metrics" in c} == {"he-thong", "thu-tu-den", "tu-khoa"}
    assert all("reason" in a for a in body["ablations"])


def test_pairs_keep_only_the_ids_of_the_wrong_ones(tmp_path):
    pairs = tmp_path / "cap.yaml"
    pairs.write_text("- {id: T1, input: nước lên, reference: lũ rút}\n", encoding="utf-8", newline="\n")
    (tmp_path / "README.md").write_text(f"sha256: {mo.sha256(pairs)}\n", encoding="utf-8")
    mo.measure_pairs(str(pairs), tmp_path / "ra", ROOT)
    report = mo._read(tmp_path / "ra/cap.json")
    assert (report["pairs"], report["failures"]) == (1, ["T1"])
    pairs.write_text("- {id: T1, input: nước lên, reference: nước lên}\n", encoding="utf-8", newline="\n")
    mo.measure_pairs(str(pairs), tmp_path / "ra", ROOT)  # băm lệch: ghi lý do, không bỏ các tập đã đo
    assert mo._read(tmp_path / "ra/cap.json") == {"reason": "-m cuunan.nlp.evaluate: mã thoát 1 (LỖI)"}


def test_the_real_pair_file_is_checked_but_not_scored(monkeypatch, tmp_path):
    """Sổ đóng băng không kiểm băm ghi ở README của tệp cặp, mà bộ chấm cặp thì đòi."""
    mo.check_pairs(ROOT)
    pairs = tmp_path / mo.OFFICIAL.pairs
    pairs.parent.mkdir(parents=True)
    pairs.write_text("khong phai danh sach cap", encoding="utf-8")
    (tmp_path / "backend").mkdir()
    monkeypatch.setattr(mo, "step_env", lambda root, setup, real=mo.step_env: real(ROOT, setup))
    for said, ok in ((mo.sha256(pairs), True), ("0" * 64, False)):
        (pairs.parent / "README.md").write_text(f"sha256: {said}\n", encoding="utf-8")
        if ok:
            mo.check_pairs(tmp_path)
        else:
            with pytest.raises(mo.RefusedError, match="không khớp băm"):
                mo.check_pairs(tmp_path)


def test_a_rehearsal_scores_its_own_pairs(tmp_path):
    mo.measure_pairs(mo.REHEARSAL.pairs, tmp_path, ROOT)
    assert mo._read(tmp_path / "cap-thu.json")["failures"] == ["T2"]


@pytest.mark.parametrize(
    ("stderr", "name"),
    [
        ("Traceback\n  File x\nValueError: không đọc được:\nChị dâu em bầu 9 tháng\n", "ValueError"),
        ("Traceback\r\njson.decoder.JSONDecodeError: Expecting\r\n", "json.decoder.JSONDecodeError"),
        ("Traceback\nException: nước tới cổ\n", "Exception"),
        ("TỪ CHỐI: tệp chưa khai\n", "TỪ CHỐI"),
        ("Chị dâu em bầu 9 tháng\n", "không rõ loại lỗi"),
        ("", "không rõ loại lỗi"),
    ],
    ids=["nhieu-dong", "ten-day-du", "exception", "tu-choi", "la", "rong"],
)
def test_only_the_class_of_an_error_is_kept(stderr, name):
    """Lý do lỗi nay vào so-sanh.json và README công bố: câu của ngoại lệ có thể chép chữ của tin, ở bất cứ dòng nào."""
    assert mo.error_name(stderr.encode()) == name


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
    assert mo.run_step(["-c", probe], setup, ROOT) == 0
    with pytest.raises(mo.StepError) as caught:
        mo.run_step(["-c", "raise SystemExit('ValueError: cứu tôi với') if False else exit(5)"], setup, ROOT)
    assert "mã thoát 5" in str(caught.value)


def test_a_step_loads_the_code_of_the_copy_not_of_the_venv(tmp_path):
    """Venv chung có thể cài trỏ về một cây khác: khi đó S2, S4 được đo bằng bộ luật khác mà không ai hay."""
    mo.check_code(ROOT)
    with pytest.raises(mo.RefusedError, match="không phải từ bản chép"):
        mo.check_code(tmp_path)
    package = tmp_path / "backend/src/cuunan"
    package.mkdir(parents=True)
    (package / "__init__.py").write_text("MARK = 7\n", encoding="utf-8")
    mo.check_code(tmp_path)
    with pytest.raises(mo.StepError, match="mã thoát 7"):
        mo.run_step(["-c", "import cuunan; raise SystemExit(cuunan.MARK)"], mo.FINAL, tmp_path)


@pytest.fixture
def repo(monkeypatch, tmp_path):
    """Một kho git nhỏ thay cho kho thật."""
    root = tmp_path / "kho"
    root.mkdir()
    monkeypatch.setattr(mo, "ROOT", root)
    mo.git("init", "-q")
    return root


def save(repo, name, text):
    """Ghi một tệp rồi commit; trả mã commit."""
    path = repo / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(text if isinstance(text, bytes) else text.encode())
    mo.git("add", name)
    author = ["-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false"]
    mo.git(*author, "commit", "-q", "--no-verify", "-m", "x")
    return mo.commit()


def test_a_run_kept_anywhere_in_the_repository_is_seen(repo, tmp_path):
    """Nhiều cây làm việc chung một kho: kết quả ở cây khác, hay ở một commit mà cây này không đứng, vẫn là đã đo."""
    here, other = repo / "eval/results", tmp_path / "cay-khac"
    first = save(repo, "luat.py", "A = 1\n")
    mo.git("worktree", "add", "-q", "-b", "nhanh-khac", str(other))
    assert mo.refuse_second_run(here, after_failure=False) == []

    done = {"rehearsal": False, "finished_at": "2027-01-05T00:00:00+00:00"}
    mo._write(other / "eval/results/lan-1" / mo.MANIFEST, done)
    with pytest.raises(mo.RefusedError, match=r"chỉ đo một lần.*cay-khac"):
        mo.refuse_second_run(here, after_failure=True)
    mo.git("worktree", "remove", "--force", str(other))
    assert mo.refuse_second_run(here, after_failure=False) == []

    save(repo, f"eval/results/lần-2/{mo.MANIFEST}", json.dumps(done))
    mo.git("branch", "da-do")
    mo.git("checkout", "-q", "--detach", first)
    assert not here.exists()
    with pytest.raises(mo.RefusedError, match=r"chỉ đo một lần.*lần-2"):
        mo.refuse_second_run(here, after_failure=True)


def test_a_failed_run_is_declared_only_by_a_committed_utf8_log(repo):
    """``>>`` của Windows PowerShell ghi UTF-16; và kê khai chưa commit thì chưa ai khác thấy."""
    here, name = repo / "eval/results", "lan-3.hong-101500"
    line, log = f"- {name}: đầy ổ\n", f"eval/results/{mo.LOG}"
    mo._write(here / name / mo.MANIFEST, {"rehearsal": False, "finished_at": None})
    save(repo, "luat.py", "A = 1\n")
    (repo / log).write_text(line, encoding="utf-8")
    with pytest.raises(mo.RefusedError, match="kê khai"):
        mo.refuse_second_run(here, after_failure=True)
    for text in (line.encode("utf-16"), line.encode("cp1258", "replace")):
        save(repo, log, text)
        with pytest.raises(mo.RefusedError, match="không phải UTF-8"):
            mo.refuse_second_run(here, after_failure=True)
    save(repo, log, line)
    assert mo.refuse_second_run(here, after_failure=True) == [name]


def test_the_copy_is_the_commit_not_the_working_tree(repo):
    """Sửa tệp luật trong lúc đo, tệp chưa commit hay ``.env`` của máy đều không lọt vào bản đem đo."""
    first, second = save(repo, "luat.py", "A = 1\n"), save(repo, "luat.py", "A = 2\n")
    (repo / "luat.py").write_text("A = 3\n", encoding="utf-8")
    (repo / ".env").touch()
    for ident, text in ((second, "A = 2\n"), (first, "A = 1\n")):  # commit cũ cũng dựng lại được
        with mo.snapshot(ident) as root:
            assert (root / "luat.py").read_text(encoding="utf-8") == text
            assert not (root / ".env").exists()
            assert mo.head(root) == ident
            (root / "luat.py").write_text("A = 4\n", encoding="utf-8")
            assert mo.head(root) == f"{ident}-dirty"
        assert not root.exists()
    with pytest.raises(mo.RefusedError, match="chưa commit"):
        mo.commit()
    with pytest.raises(mo.RefusedError, match="không dựng được bản chép"), mo.snapshot("c" * 40):
        pass


@pytest.mark.parametrize(
    ("broken", "said"), [("cuunan.replay.cli", "trình phát lại dừng"), ("metrics.py", r"report\.json")]
)
def test_a_tool_that_crashes_is_not_taken_for_a_measured_failure(monkeypatch, tmp_path, broken, said):
    """Ngoại lệ của Python cũng thoát với mã 1, như "có ca hỏng": phải nhìn vào tệp kết quả."""
    monkeypatch.setattr(mo, "run_step", fake_step(broken=broken))
    with pytest.raises(mo.StepError, match=said):
        mo.measure_scenario("S1", tmp_path, mo.FINAL, tmp_path)
    monkeypatch.setattr(mo, "run_step", fake_step(broken="run_cases.py"))
    with pytest.raises(mo.StepError, match=r"run_cases\.py không ghi"):
        mo.measure_cases("tiep-nhan.yaml", tmp_path, mo.FINAL, tmp_path)


def test_an_unexpected_error_shows_its_place_not_its_words(monkeypatch, tmp_path, capsys):
    def official(*_, **__):
        raise ValueError(SENTENCE)

    monkeypatch.setattr(mo, "official", official)
    assert mo.main(["--out", str(tmp_path / "x")]) == 3  # không trùng mã 1 của "có vi phạm"
    said = capsys.readouterr().err
    assert "ValueError ở test_measure_once.py:" in said
    assert "nước" not in said
