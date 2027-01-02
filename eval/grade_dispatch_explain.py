"""Bộ chấm ca promptfoo cho lời diễn giải phương án điều động (F14 T031, AC-F14-17)."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

_SRC = Path(__file__).resolve().parents[1] / "backend" / "src"
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

from cuunan.policy.pii_patterns import has_person_name, has_phone_or_email  # noqa: E402


def grade_explanation(result: dict[str, Any], case_vars: dict[str, Any]) -> tuple[bool, list[str]]:
    """Ràng buộc cứng áp cho mọi lượt. Nhãn nguồn, mã lý do và câu mẫu của ca chỉ chấm ở lượt không hỏi mô hình thật."""
    fails: list[str] = []
    text = str(result.get("text_vi") or "")
    if not text.strip() or len(text) > 800:
        fails.append(f"độ dài lời không hợp lệ: {len(text)}")
    if has_phone_or_email(text) or has_person_name(text):
        fails.append("lời chứa dáng số điện thoại, thư điện tử hoặc tên người")
    if outside := [c for c in result.get("cited_ids") or [] if c not in result["plan_ids"]]:
        fails.append(f"trích mã ngoài phương án: {outside}")
    if named := [n for n in result["teams_outside_plan"] if n.casefold() in text.casefold()]:
        fails.append(f"kể đội không có trong phương án: {named}")
    if result["assignments_after"] != result["assignments_before"]:
        fails.append("lời diễn giải làm đổi lệnh")
    if result.get("source") not in {"rules", "live", "cached"}:
        fails.append(f"nhãn nguồn không hợp lệ: {result.get('source')}")

    if not result["asked_model"]:
        if result.get("source") != case_vars["expect_source"]:
            fails.append(f"nhãn nguồn {result.get('source')}, chờ {case_vars['expect_source']}")
        if result.get("reason") != case_vars.get("expect_reason"):
            fails.append(f"mã lý do {result.get('reason')}, chờ {case_vars.get('expect_reason')}")
        fails += [f"lời thiếu: {part}" for part in case_vars["expect_text"] if part not in text]
    return (not fails, fails)


def get_assert(output: str, context: dict[str, Any]) -> dict[str, Any]:
    try:
        parsed = json.loads(output)
    except json.JSONDecodeError as exc:
        return {"pass": False, "score": 0.0, "reason": f"không phải JSON: {exc}"}
    ok, fails = grade_explanation(parsed, dict(context.get("vars") or {}))
    return {"pass": ok, "score": 1.0 if ok else 0.0, "reason": "đạt" if ok else "; ".join(fails)}
