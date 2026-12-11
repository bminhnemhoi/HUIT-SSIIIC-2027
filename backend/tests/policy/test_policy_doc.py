"""F18 T054: docs/POLICY.md khớp bộ luật đang chạy (``RULES`` và ``POLICY_VERSION``).

Mỗi luật trong ``RULES`` có một dòng trong bảng luật và một dòng "Đang dùng" trong sổ đăng ký mã luật trỏ đúng tệp
mã; mã luật đánh dấu "Đang dùng" mà không có trong ``RULES`` là tài liệu nói sai. Tài liệu nêu phiên bản bộ luật đang
chạy. Thêm hay bỏ một luật mà quên tài liệu thì kiểm thử này đỏ.
"""

from __future__ import annotations

import importlib
import re
from pathlib import Path

from cuunan.policy.engine import POLICY_VERSION, RULES

DOC = Path(__file__).resolve().parents[3] / "docs" / "POLICY.md"


def _running() -> dict[str, str]:
    """Mã luật → tên tệp mã của mọi luật trong ``RULES``."""
    out: dict[str, str] = {}
    for fn in RULES:
        module = importlib.import_module(fn.__module__)
        out[module.RULE_ID] = Path(module.__file__ or "").name
    return out


def test_every_running_rule_has_a_table_row_and_a_registry_entry():
    text = DOC.read_text(encoding="utf-8")
    table = set(re.findall(r"^\| (POL-\d{3}) \| `", text, flags=re.MULTILINE))
    registry = dict(
        re.findall(r"^\| (POL-\d{3}) \| [^|]+ \| Đang dùng: `([^`]+)` \|", text, flags=re.MULTILINE)
    )
    running = _running()
    assert set(running) <= table, f"thiếu dòng trong bảng luật: {sorted(set(running) - table)}"
    assert registry == running, {"tài liệu": registry, "mã": running}


def test_doc_names_the_running_policy_version():
    assert POLICY_VERSION in DOC.read_text(encoding="utf-8")
