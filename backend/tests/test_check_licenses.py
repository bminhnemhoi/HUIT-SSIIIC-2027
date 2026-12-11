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
