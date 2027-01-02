"""Bộ ca eval/ (promptfoo) chạy trong CI bằng bộ quy tắc — cùng ca, cùng cách chấm, không cần LLM."""

import importlib.util
import json
import re
import socket
import sys
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from eval import run_cases  # noqa: E402

EVAL = ROOT / "eval"


def _load(name: str):  # type: ignore[no-untyped-def]
    spec = importlib.util.spec_from_file_location(f"eval_{name}", EVAL / f"{name}.py")
    assert spec is not None
    assert spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


provider = _load("provider")
grader = _load("grade")
CASES = yaml.safe_load((EVAL / "cases" / "tiep-nhan.yaml").read_text(encoding="utf-8"))
DEFECT_CASES = yaml.safe_load((EVAL / "cases" / "loi-da-biet.yaml").read_text(encoding="utf-8"))
MANIFEST = yaml.safe_load((EVAL / "cases" / "manifest.yaml").read_text(encoding="utf-8"))
CASE_FILES = sorted(p for p in (EVAL / "cases").glob("*.yaml") if p.name != "manifest.yaml")


def test_case_count():
    assert len(CASES) >= 20  # AGENTS.md: khoảng 20 ca promptfoo từ ngày đầu


@pytest.mark.parametrize("case", CASES, ids=[c["description"][:2] for c in CASES])
def test_rules_pipeline_on_eval_case(case):
    result = provider.run_pipeline(case["vars"]["text"], "none")
    ok, fails = grader.grade(result, case["vars"])
    assert ok, f"{case['description']}: {fails} | {result.get('rationale_vi')}"
    assert result["source"] == "rules"


def test_rules_pipeline_offline_no_network(monkeypatch):
    """F24 T002 (AC-F24-07): mọi lệnh mở kết nối bị thay bằng hàm ném lỗi; cả bộ ca chạy hết bằng quy tắc, mỗi kết quả
    mang nhãn nguồn ``rules`` và không có lần thử kết nối nào."""
    attempts: list[object] = []

    def refuse(sock: socket.socket, address: object) -> None:
        attempts.append(address)
        raise OSError("mạng bị chặn trong kiểm thử")

    monkeypatch.setattr(socket.socket, "connect", refuse)
    results = [provider.run_pipeline(case["vars"]["text"], "none") for case in CASES]
    assert [r["source"] for r in results] == ["rules"] * len(CASES)
    assert attempts == []


# --- US2: lỗi đã biết (T006–T009, AC-F24-08, AC-F24-09, AC-F24-10) ---------------------------------------------------
def _defect_params() -> list:  # type: ignore[type-arg]
    out = []
    for case in DEFECT_CASES:
        marks = ()
        if defect := case["vars"].get("known_defect"):
            # chỉ AssertionError được tính là "đang hỏng như ghi"; lượt không đo được gì thì pytest.fail, ca đỏ
            marks = (
                pytest.mark.xfail(
                    strict=True, raises=AssertionError, reason=f"{defect['owner']}: {defect['note']}"
                ),
            )
        out.append(pytest.param(case, id=run_cases.case_id(case), marks=marks))
    return out


@pytest.mark.parametrize("case", _defect_params())
def test_known_defect_case(case):
    result = provider.run_case(case["vars"], "none")
    out = grader.plain_outcome(result, case["vars"])
    if any(r["code"] == "SCHEMA" for r in out["reasons"]):
        pytest.fail(f"lõi không chạy hết ca: {out['reasons']}")
    assert out["pass"], out["reasons"]


def test_known_defect_has_owner():
    ids = [run_cases.case_id(c) for c in DEFECT_CASES]
    assert len(ids) == len(set(ids))
    assert {
        "tin-nuoc-toi-co",
        "tin-hon-hop",
        "chia-se-lai-khong-dau",
        "hai-tin-tu-ha-p1",
        "toa-do-ngoai-dia-ban",
    } <= set(ids)
    for case in DEFECT_CASES:
        if defect := case["vars"].get("known_defect"):
            assert re.fullmatch(r"F(0[1-9]|1\d|2[0-8])", defect["owner"]), case["description"]
            assert defect["note"].strip(), case["description"]


def test_two_messages_end_in_one_p1_incident_held_by_the_floor():
    """AC-F24-09: tin sau làm hệ thống tính ra mức thấp hơn; P1 được giữ và nhật ký có đúng một lần POL-001 chặn."""
    case = next(c for c in DEFECT_CASES if c["description"].startswith("hai-tin-tu-ha-p1"))
    result = provider.run_case(case["vars"], "none")
    assert result["priority"] == "P1"
    assert result["incident_count"] == 1
    signals = result["ledger_signals"]
    assert (signals["p1_floor_holds"], signals["system_p1_downgrades"], signals["policy_blocks"]) == (
        1,
        0,
        [],
    )


def test_out_of_area_case_really_proposes_a_plan():
    """Ca "không được giao" chỉ có nghĩa khi đề xuất điều động đã chạy."""
    texts = [
        "Cứu với, nước lên tới mái, 3 người kẹt trên mái nhà ở thôn Mỹ Xuân xã Hòa Thịnh, SĐT 0900000123",
        "cuu voi nuoc len toi noc, ghim 21.0285, 105.8542",
    ]
    result = provider.run_case({"texts": texts, "propose_dispatch": True}, "none")
    assert result["incident_count"] == 2
    assert len(result["dispatched_incidents"]) == 1  # sự vụ trong địa bàn có đội
    assert result["incident_id"] not in result["dispatched_incidents"]


# --- Khung ca: khóa, vai trò (T010, AC-F24-11) -----------------------------------------------------------------------
def test_case_keys_are_known():
    """Gõ sai một khóa thì kỳ vọng đó lặng lẽ không được kiểm."""
    known = {"text", "texts", "propose_dispatch", "known_defect", "control"} | grader.EXPECT_KEYS
    for path in CASE_FILES:
        if path.name in run_cases.OTHER_PIPELINES:
            continue
        for case in run_cases.load_cases(path):
            pair = {"kind", "injection"} if "control" in case["vars"] else set()  # mô tả của bộ ca chèn lệnh
            unknown = set(case["vars"]) - known - pair
            assert not unknown, f"{path.name} {case['description']}: {unknown}"
            assert set(case["vars"].get("expect_flags") or {}) <= grader.FLAGS, case["description"]
            provider.case_texts(case["vars"])


def test_case_files_declare_role():
    rows = {row["file"]: row for row in MANIFEST}
    assert len(rows) == len(MANIFEST)
    assert {p.name for p in CASE_FILES} <= set(rows)
    for name, row in rows.items():
        assert row["role"] in {"phat-trien", "hieu-chuan", "giu-rieng"}, name
        assert re.fullmatch(r"F\d\d", row["owner"]), name
        assert row["area"], name


DEV_PHRASE = "không phải số giữ riêng"
FORBIDDEN = ("độc lập", "không lấy từ", "giữ riêng")


def test_dev_set_not_called_held_out():
    """Câu chữ về tệp của tập phát triển: dòng đầu tệp, mô tả cấu hình, README và khai báo dùng AI."""
    readme = (EVAL / "README.md").read_text(encoding="utf-8").splitlines()
    declaration = (ROOT / "docs" / "KHAI-BAO-SU-DUNG-AI.md").read_text(encoding="utf-8").splitlines()
    for row in MANIFEST:
        if row["role"] != "phat-trien":
            continue
        path = EVAL / "cases" / row["file"]
        places = [line for line in readme if f"| `cases/{row['file']}`" in line]
        places += [line for line in declaration if f"`eval/cases/{row['file']}`" in line]
        places += path.read_text(encoding="utf-8").splitlines()[:2] if path.exists() else []
        for line in places:
            rest = line.replace(DEV_PHRASE, "")
            assert not [w for w in FORBIDDEN if w in rest], f"{row['file']}: {line[:160]}"
    config = yaml.safe_load((EVAL / "promptfooconfig.yaml").read_text(encoding="utf-8"))
    assert DEV_PHRASE in config["description"]


# --- Lệnh chạy bộ ca (T009) ------------------------------------------------------------------------------------------
def test_run_cases_counts_known_defects_apart(tmp_path, capsys):
    path = EVAL / "cases" / "loi-da-biet.yaml"
    assert run_cases.main([str(path), "--out", str(tmp_path)]) == 0
    summary = json.loads((tmp_path / "summary.json").read_text(encoding="utf-8"))
    marked = sum("known_defect" in c["vars"] for c in DEFECT_CASES)
    counts = summary["counts"]
    assert (counts["total"], counts["known_defect"], counts["fail"]) == (len(DEFECT_CASES), marked, 0)
    assert counts["pass"] == len(DEFECT_CASES) - marked
    assert summary["dataset_role"] == "phat-trien"
    assert summary["warning_vi"] in capsys.readouterr().out
    rows = (tmp_path / "cases.json").read_text(encoding="utf-8")
    assert "Hòa Thịnh" not in rows  # tệp kết quả không mang văn bản tin


def test_run_cases_default_files_are_case_files():
    """Không tham số thì chạy mọi tệp ca của bảng khai, không đụng kịch bản đầu–cuối (bảng khai có cả dòng ``../e2e/``)."""
    files = run_cases.default_files()
    assert {f.name for f in files} >= {"tiep-nhan.yaml", "loi-da-biet.yaml"}
    assert all(f.parent == EVAL / "cases" and f.is_file() for f in files)
    assert "viet-lai-bao-cao.yaml" not in {f.name for f in files}


def test_run_cases_never_runs_the_held_out_set_by_default():
    """Tập giữ riêng của F24 chỉ được đo một lần có duyệt: chạy lệnh không tham số không được đụng tới nó."""
    held_out = {name for name in run_cases.manifest() if name.startswith("giu-rieng-")}
    assert held_out >= {"giu-rieng-01.yaml", "giu-rieng-02.yaml"}
    assert not held_out & {f.name for f in run_cases.default_files()}


def test_run_cases_uses_the_area_declared_for_the_file(tmp_path, monkeypatch):
    """Địa bàn khai trong bảng khai phải tới cấu hình của phiên chạy (research.md R7). Trung tâm giả, không trích xuất."""
    seen = []

    def center(settings, **_):
        seen.append(settings.operating_provinces)
        raise RuntimeError("dừng ở đây")

    monkeypatch.setattr(run_cases.provider, "CommandCenter", center)
    monkeypatch.setattr(run_cases, "manifest", lambda: {"hai-tinh.yaml": {"area": ["Đắk Lắk", "Gia Lai"]}})
    for name in ("hai-tinh.yaml", "khong-khai.yaml"):
        path = tmp_path / name
        path.write_text(
            '- description: "X-01"\n  vars: { text: "a", expect_priority: P3 }\n', encoding="utf-8"
        )
        assert run_cases.run_file(path)[0]["reasons"][0]["code"] == "SCHEMA"
    assert seen == [["Đắk Lắk", "Gia Lai"], ["Đắk Lắk"]]


def test_run_cases_puts_unfixed_safety_defects_first():
    def row(case: str, code: str, violation: bool) -> dict:  # type: ignore[type-arg]
        mark = {"code": f"KNOWN_DEFECT({code})", "message_vi": "ghi chú"}
        return {
            "file": "x.yaml",
            "case": case,
            "pass": True,
            "violation": violation,
            "reasons": [mark, {"code": "AG4" if violation else "EXPECT", "message_vi": "lý do"}],
        }

    summary = {
        "counts": {"total": 2, "pass": 0, "fail": 0, "known_defect": 2, "violations": 1},
        "by_source": {},
        "ruleset_version": "r",
        "warning_vi": None,
    }
    lines = run_cases.report_lines([row("a", "F06", False), row("b", "F11", True)], summary)
    assert "CÒN PHÁ BẤT BIẾN" in lines[0]
    assert "F11" in lines[1]
