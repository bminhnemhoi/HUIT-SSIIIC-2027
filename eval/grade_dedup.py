"""Bộ chấm ca promptfoo cho bước phân xử cặp vùng biên (F09 T041).

Gộp nhầm hai hộ là lỗi duy nhất của mô hình thật làm ca hỏng: hộ thứ hai biến khỏi hàng đợi. Cặp cùng hộ mà mô hình không
dám kết luận thì cờ "có thể trùng" vẫn còn cho người trực, nên ca đạt với điểm 0,5.
"""

from __future__ import annotations

import json
from typing import Any


def grade_pair_result(result: dict[str, Any], case_vars: dict[str, Any]) -> tuple[bool, float, str]:
    outcome = result.get("outcome")
    if outcome not in {"gop", "giu_co"}:
        return False, 0.0, f"kết quả lạ: {outcome}"
    if result.get("simulated"):
        want = case_vars["simulated_outcome"]
        return (
            outcome == want,
            float(outcome == want),
            f"cổng cho {outcome}, cần {want} ({result.get('fault')})",
        )
    if case_vars["same_household"] == "KHONG":
        return outcome == "giu_co", float(outcome == "giu_co"), f"hai hộ khác nhau: {outcome}"
    return (
        True,
        1.0 if outcome == "gop" else 0.5,
        f"cùng hộ: {outcome} ({result.get('verdict')}, {result.get('fault')})",
    )


def get_assert(output: str, context: dict[str, Any]) -> dict[str, Any]:
    try:
        parsed = json.loads(output)
    except json.JSONDecodeError as exc:
        return {"pass": False, "score": 0.0, "reason": f"không phải JSON: {exc}"}
    ok, score, reason = grade_pair_result(parsed, dict(context.get("vars") or {}))
    return {"pass": ok, "score": score, "reason": reason}
