"""Bộ ca eval/cases/viet-lai-bao-cao.yaml (F17 T026) chạy trong CI với bộ viết giả: cùng ca, cùng cách chấm như promptfoo.

Với mỗi ca: không mô hình thì văn mẫu đạt; mô hình chỉ đổi câu chữ thì văn mô hình đạt; mô hình thêm số thì bị thay bằng
văn mẫu và vẫn đạt; mô hình bỏ mất mục thì bộ chấm bắt được (đó là lỗi chất lượng của mô hình, không phải lỗi số).
"""

import importlib.util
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


provider = _load("provider_sitrep")
grader = _load("grade_sitrep")
CASES = yaml.safe_load((EVAL / "cases" / "viet-lai-bao-cao.yaml").read_text(encoding="utf-8"))


class Writer:
    provider = "fake"
    model = "fake-writer-1"
    cloud = False

    def __init__(self, edit):
        self.edit = edit

    def write(self, system: str, user: str) -> str:
        return self.edit(user.split("BẢN MẪU ĐÃ ĐIỀN:", 1)[1].strip())


def _ids(cases):
    return [c["description"][:2] for c in cases]


def test_case_count():
    assert len(CASES) >= 5


@pytest.mark.parametrize("case", CASES, ids=_ids(CASES))
def test_template_passes(case):
    out = provider.run_rewrite(case["vars"]["numbers"], None)
    assert out["source"] == "mau"
    assert grader.grade(out, case["vars"]) == (True, [])


@pytest.mark.parametrize("case", CASES, ids=_ids(CASES))
def test_faithful_rewrite_passes(case):
    out = provider.run_rewrite(
        case["vars"]["numbers"], Writer(lambda b: b.replace("Tiếp nhận:", "Đã tiếp nhận"))
    )
    assert out["source"] == "mo_hinh", out["reason"]
    assert grader.grade(out, case["vars"]) == (True, [])


@pytest.mark.parametrize("case", CASES, ids=_ids(CASES))
def test_invented_number_falls_back(case):
    out = provider.run_rewrite(case["vars"]["numbers"], Writer(lambda b: b + "\nƯớc tính thêm 9.999 người."))
    assert out["source"] == "mau"
    assert "9999" in out["reason"]
    assert grader.grade(out, case["vars"])[0]


def test_grader_catches_dropped_items():
    case = CASES[0]
    out = provider.run_rewrite(case["vars"]["numbers"], Writer(lambda b: "\n".join(b.splitlines()[:2])))
    assert out["source"] == "mo_hinh"  # bỏ mục không làm sai số, nên bộ kiểm số không bắt
    ok, fails = grader.grade(out, case["vars"])
    assert not ok
    assert any("bỏ mất" in f or "mục đánh số" in f for f in fails)
