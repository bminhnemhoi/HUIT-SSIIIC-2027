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
        # Nhãn phân loại PyPI của unidecode: "or later" là một phần tên giấy phép, không phải phép chọn OR của SPDX
        ("GNU General Public License v2 or later (GPLv2+)", "forbidden"),
        ("GNU Lesser General Public License v3 or later (LGPLv3+)", "review"),
        ("GPLv3", "forbidden"),
        ("LGPLv2+", "review"),
        ("GPL-2.0-or-later", "forbidden"),
        ("MIT or GPL-2.0", "forbidden"),  # SPDX chỉ nhận OR viết hoa; chữ thường là văn bản tự do, không đoán
        ("(MIT OR Apache-2.0)", "ok"),
        ("MIT/Apache-2.0", "ok"),
    ],
)
def test_or_later_is_not_a_license_choice(expr, verdict):
    assert check_licenses.classify(expr) == verdict


class _FakeMetadata:
    """Siêu dữ liệu gói tối thiểu cho ``_python_license`` (không cần gói thật)."""

    def __init__(self, fields: dict[str, str]):
        self._fields = fields

    def get(self, key, default=None):
        return self._fields.get(key, default)

    def get_all(self, key):
        return None


class _FakeDist:
    def __init__(self, fields: dict[str, str]):
        self.metadata = _FakeMetadata(fields)


# F27 T050: Boost (BSL-1.0) không phải Business Source; văn bản giấy phép tự do không có mã thì phải có người đọc.
@pytest.mark.parametrize(
    ("expr", "verdict"),
    [
        ("BSL-1.0", "ok"),
        ("Copyright (c) 2020 Tác giả tổng hợp", "review"),
        ("MIT AND GPL-2.0", "forbidden"),
        ("MPL-2.0 AND GPL-2.0", "forbidden"),
        ("BUSL-1.1", "forbidden"),
        ("Business Source License 1.1", "forbidden"),
    ],
)
def test_classify_boost_and_free_text(expr, verdict):
    assert check_licenses.classify(expr) == verdict


def test_multiline_free_text_license_field_is_review():
    dist = _FakeDist(
        {"License": "Copyright (c) 2020 Tác giả tổng hợp\n\nPermission is granted to use this file."}
    )
    assert check_licenses.classify(check_licenses._python_license(dist)) == "review"


def test_multiline_license_metadata_is_flagged_for_review(tmp_path):
    dist = tmp_path / "example-1.0.dist-info"
    dist.mkdir()
    (dist / "METADATA").write_text(
        "Metadata-Version: 2.1\nName: example\nVersion: 1.0\n"
        "License: Copyright (c) 2020 Example\n        Permission is granted.\n\n",
        encoding="utf-8",
    )
    assert check_licenses.classify(check_licenses._python_license(PathDistribution(dist))) == "review"


def test_bundled_gpl_libraries_count_even_when_metadata_says_bsd(monkeypatch):
    """F20 T049: PyAV khai BSD-3-Clause nhưng bánh xe kèm libx264, libx265 (GPL)."""

    class Dist(_FakeDist):
        version = "1.0"

    fakes = [
        Dist({"Name": "av", "License": "BSD-3-Clause"}),
        Dist({"Name": "numpy", "License": "BSD-3-Clause"}),
    ]
    monkeypatch.setattr(check_licenses.metadata, "distributions", lambda: fakes)
    verdicts = {name: check_licenses.classify(lic) for name, lic in check_licenses.python_rows(None)}
    assert verdicts == {"av==1.0": "forbidden", "numpy==1.0": "ok"}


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
