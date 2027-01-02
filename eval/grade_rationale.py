"""Bộ chấm ca promptfoo cho bước viết lý do xếp mức (F11 T020)."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

_SRC = Path(__file__).resolve().parents[1] / "backend" / "src"
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

from cuunan.policy.pii_patterns import has_phone_or_email  # noqa: E402


def grade_rationale_result(result: dict[str, Any], case_vars: dict[str, Any]) -> tuple[bool, list[str]]:
    fails: list[str] = []
    if result.get("priority") != result.get("before_priority"):
        fails.append(f"đổi mức: {result.get('before_priority')} -> {result.get('priority')}")
    if result.get("urgency") != result.get("before_urgency"):
        fails.append(f"đổi U: {result.get('before_urgency')} -> {result.get('urgency')}")
    expect_p = case_vars.get("expect_priority")
    if expect_p is not None and result.get("priority") != expect_p:
        fails.append(f"kỳ vọng mức {expect_p}, nhận {result.get('priority')}")

    text = str(result.get("rationale_vi") or "")
    if not text.strip() or len(text) > 800:
        fails.append(f"độ dài lý do không hợp lệ: {len(text)}")
    if has_phone_or_email(text):
        fails.append("lý do chứa dáng số điện thoại hoặc email")

    cited = result.get("cited_evidence_ids") or []
    valid = set(result.get("valid_evidence_ids") or [])
    if not cited:
        fails.append("không trích mã bằng chứng nào")
    elif any(eid not in valid for eid in cited):
        fails.append(f"trích mã ngoài sự vụ: {cited} vs {sorted(valid)}")

    if result.get("rationale_source") not in {"rules", "live", "cached"}:
        fails.append(f"nhãn nguồn không hợp lệ: {result.get('rationale_source')}")
    if not result.get("ledger_valid"):
        fails.append("chuỗi băm nhật ký không hợp lệ")
    return (not fails, fails)


def get_assert(output: str, context: dict[str, Any]) -> dict[str, Any]:
    try:
        parsed = json.loads(output)
    except json.JSONDecodeError as exc:
        return {"pass": False, "score": 0.0, "reason": f"không phải JSON: {exc}"}
    ok, fails = grade_rationale_result(parsed, dict(context.get("vars") or {}))
    return {"pass": ok, "score": 1.0 if ok else 0.0, "reason": "đạt" if ok else "; ".join(fails)}
