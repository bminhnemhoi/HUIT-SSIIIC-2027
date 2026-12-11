"""Bộ kiểm giấy phép (tools/check_licenses.py) phân loại đúng theo ADR-0007."""

import importlib.util
from importlib.metadata import PathDistribution
from pathlib import Path

import pytest

_PATH = Path(__file__).resolve().parents[2] / "tools" / "check_licenses.py"
_spec = importlib.util.spec_from_file_location("check_licenses", _PATH)
assert _spec is not None
assert _spec.loader is not None
check_licenses = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(check_licenses)


@pytest.mark.parametrize(
    ("expr", "verdict"),
    [
        ("MIT", "ok"),
        ("BSD-2-Clause", "ok"),
        ("Apache-2.0", "ok"),
        ("GPL-3.0-only", "forbidden"),
        ("AGPL-3.0", "forbidden"),
        ("GNU General Public License v3 (GPLv3)", "forbidden"),
        ("CC-BY-NC-SA-4.0", "forbidden"),
        ("Elastic License 2.0", "forbidden"),
        ("LGPL-2.1", "review"),
        ("MPL-2.0", "review"),
        ("MIT OR GPL-2.0", "ok"),  # biểu thức kép: chọn nhánh MIT
        ("", "unknown"),
    ],
)
def test_classify(expr, verdict):
    assert check_licenses.classify(expr) == verdict


@pytest.mark.parametrize(
    ("expr", "verdict"),
    [
        ("BSL-1.0", "ok"),
        ("Copyright (c) 2020 Tác giả tổng hợp", "review"),
        ("MIT AND GPL-2.0", "forbidden"),
        ("MPL-2.0 AND GPL-2.0", "forbidden"),
        ("BUSL-1.1", "forbidden"),
    ],
)
def test_classify_boost_and_free_text(expr, verdict):
    assert check_licenses.classify(expr) == verdict


def test_multiline_license_metadata_is_flagged_for_review(tmp_path):
    dist = tmp_path / "example-1.0.dist-info"
    dist.mkdir()
    (dist / "METADATA").write_text(
        "Metadata-Version: 2.1\nName: example\nVersion: 1.0\n"
        "License: Copyright (c) 2020 Example\n        Permission is granted.\n\n",
        encoding="utf-8",
    )
    assert check_licenses.classify(check_licenses._python_license(PathDistribution(dist))) == "review"


# F27 T020: mã thoát của bộ kiểm (khóa hành vi đang có). Gói cấm cho mã 1, chỉ cần xem hay hợp lệ cho mã 0.
def _run_main(monkeypatch, capsys, argv, *, python_rows=None, stdin=""):
    import io
    import sys

    monkeypatch.setattr(sys, "argv", ["check_licenses.py", *argv])
    monkeypatch.setattr(sys, "stdin", io.StringIO(stdin))
    if python_rows is not None:
        monkeypatch.setattr(check_licenses, "python_rows", lambda only: python_rows)
    code = check_licenses.main()
    return code, capsys.readouterr().out


def test_main_exit_code_python_forbidden(monkeypatch, capsys):
    rows = [("goi-tot==1.0", "MIT"), ("goi-cam==2.0", "AGPL-3.0-only")]
    code, out = _run_main(monkeypatch, capsys, ["python"], python_rows=rows)
    assert code == 1
    assert "CẤM" in out
    assert "goi-cam==2.0" in out
    assert "2 gói python: 1 bị cấm" in out


def test_main_exit_code_node_forbidden(monkeypatch, capsys):
    data = {
        "MIT": [{"name": "goi-tot", "versions": ["1.0.0"]}],
        "SSPL-1.0": [{"name": "goi-cam", "versions": ["2.0.0"]}],
    }
    code, out = _run_main(monkeypatch, capsys, ["node"], stdin=__import__("json").dumps(data))
    assert code == 1
    assert "goi-cam@2.0.0" in out


def test_main_ok_and_review(monkeypatch, capsys):
    rows = [("goi-tot==1.0", "Apache-2.0"), ("goi-mo==1.0", "")]
    code, out = _run_main(monkeypatch, capsys, ["python"], python_rows=rows)
    assert code == 0
    assert "CẦN XEM" in out
    assert "0 bị cấm, 1 cần xem" in out
