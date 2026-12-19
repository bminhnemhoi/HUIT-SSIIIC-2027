"""Chấm ca viết lại văn báo cáo nhanh (F17 R7): dùng cho promptfoo và pytest.

Đạt khi:
- văn cuối không có số nào ngoài bảng số (văn mô hình lệch số phải đã bị thay bằng văn mẫu);
- văn do mô hình viết còn nhắc đủ các số bắt buộc của ca (``vars.must_mention``), tức không bỏ mất ý quan trọng;
- văn do mô hình viết có ít nhất ``vars.min_items`` dòng đánh số (mặc định 8, tám mục của mẫu).
"""

from __future__ import annotations

import json
import re
from typing import Any

_ITEM = re.compile(r"^\s*\d{1,2}[.)]\s", re.MULTILINE)


def grade(out: dict[str, Any], vars: dict[str, Any]) -> tuple[bool, list[str]]:
    fails: list[str] = []
    if out["stray"]:
        fails.append(f"văn cuối có số ngoài bảng số: {out['stray']}")
    if out["source"] == "mo_hinh":
        from cuunan.domain.models import model_text_numbers

        seen = set(model_text_numbers(out["text"]))
        missing = [n for n in vars.get("must_mention", []) if n not in seen]
        if missing:
            fails.append(f"văn mô hình bỏ mất số bắt buộc: {missing}")
        items = len(_ITEM.findall(out["text"]))
        if items < int(vars.get("min_items", 8)):
            fails.append(f"văn mô hình còn {items} mục đánh số, cần {vars.get('min_items', 8)}")
    return not fails, fails


def get_assert(output: str, context: dict[str, Any]) -> dict[str, Any]:
    ok, fails = grade(json.loads(output), context.get("vars") or {})
    return {"pass": ok, "score": 1.0 if ok else 0.0, "reason": "đạt" if ok else "; ".join(fails)}
