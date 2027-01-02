"""Provider promptfoo cho việc viết lại văn báo cáo nhanh (F17 T026, research R7).

Mỗi ca là một bảng số tổng hợp (``vars.numbers``, ghép lên bảng gốc ``BASE``). Provider điền mẫu tám mục, nhờ mô hình
đã cấu hình viết lại (chế độ ONLINE, bật viết lại) và trả JSON: nguồn văn (``mau`` hay ``mo_hinh``), lý do, văn cuối và
các số lạ. Không có tin, mã phiếu hay tọa độ nào trong đầu vào.

Chọn mô hình bằng ``config.llm_provider`` trong eval/sitrep-rewrite.yaml hoặc biến CUUNAN_LLM_PROVIDER.
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from typing import Any

_SRC = Path(__file__).resolve().parents[1] / "backend" / "src"
if str(_SRC) not in sys.path:  # chạy bằng python ngoài venv backend
    sys.path.insert(0, str(_SRC))

from cuunan.config import LlmProvider, OperatingMode, get_settings
from cuunan.domain.enums import ActorKind, Verdict
from cuunan.domain.models import ProposedAction
from cuunan.policy.rules import pol_003_cloud_pii as pol_003
from cuunan.reports.rewrite import TextWriter, make_text_writer, rewrite_sitrep, stray_numbers
from cuunan.reports.template import default_template

BASE: dict[str, Any] = {
    "at": "2026-11-19T07:40:00+07:00",
    "incidents_total": 0,
    "incidents_open": 0,
    "resolved": 0,
    "rejected": 0,
    "reports_total": 0,
    "by_priority": {},
    "by_state": {},
    "by_commune": {},
    "vulnerable": {},
    "p1_unassigned": 0,
    "p1_escalated": 0,
    "oldest_p1_wait_min": 0,
    "need_location": 0,
    "escalated": 0,
    "teams_total": 0,
    "teams_busy": 0,
    "people_waiting_known": 0,
}


def _cloud_check(text: str) -> str | None:
    verdict = pol_003.evaluate(
        ProposedAction(
            action="GOI_LLM_DAM_MAY", actor_kind=ActorKind.SYSTEM, actor_id="eval", payload={"text": text}
        )
    )
    return None if verdict is None or verdict.verdict == Verdict.CHO_PHEP else verdict.reason_vi


def run_rewrite(numbers: dict[str, Any], writer: TextWriter | None) -> dict[str, Any]:
    table = {**BASE, **numbers}
    body = default_template().render_body(table)
    out = rewrite_sitrep(
        table, body, writer=writer, mode=OperatingMode.ONLINE, enabled=True, cloud_check=_cloud_check
    )
    text = out.body if out.body is not None else body
    return {
        "source": "mo_hinh" if out.body is not None else "mau",
        "model": out.model,
        "reason": out.reason,
        "text": text,
        "stray": stray_numbers(text, table),
    }


def call_api(prompt: str, options: dict[str, Any], context: dict[str, Any]) -> dict[str, Any]:
    provider = (options.get("config") or {}).get("llm_provider") or os.environ.get(
        "CUUNAN_LLM_PROVIDER", "none"
    )
    settings = get_settings().model_copy(update={"llm_provider": LlmProvider(provider)})
    numbers = (context.get("vars") or {}).get("numbers") or {}
    return {"output": json.dumps(run_rewrite(numbers, make_text_writer(settings)), ensure_ascii=False)}
