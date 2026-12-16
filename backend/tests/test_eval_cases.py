"""Bộ ca eval/ (promptfoo) chạy trong CI bằng bộ quy tắc — cùng ca, cùng cách chấm, không cần LLM."""

import importlib.util
import socket
from pathlib import Path

import pytest
import yaml

EVAL = Path(__file__).resolve().parents[2] / "eval"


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
