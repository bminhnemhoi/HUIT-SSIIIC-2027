"""Provider promptfoo: chạy TOÀN BỘ pipeline tiếp nhận (trích xuất → vị trí → gộp → xếp mức) cho một tin.

promptfoo gọi ``call_api(prompt, options, context)``; pytest gọi ``run_pipeline`` trực tiếp
(backend/tests/test_eval_cases.py) để CI kiểm cùng bộ ca với đường quy tắc, không cần LLM.
Chọn LLM bằng ``config.llm_provider`` trong promptfooconfig.yaml hoặc biến CUUNAN_LLM_PROVIDER.
Mỗi ca chạy trong một trung tâm MỚI để các ca không gộp trùng vào nhau.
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

from cuunan.config import LlmProvider, get_settings
from cuunan.domain.enums import Channel
from cuunan.service import CommandCenter


def run_pipeline(text: str, provider: str = "none") -> dict[str, Any]:
    settings = get_settings().model_copy(update={"llm_provider": LlmProvider(provider)})
    center = CommandCenter(settings, use_configured_client=provider != "none")
    r = center.ingest(text, Channel.WEB)
    inc = center.incident(r.incident_id)
    req = inc.requests[-1]
    stored = center.store.messages[req.report_id].text
    return {
        "priority": inc.triage.category.value if inc.triage else None,
        "state": inc.state.value,
        "abstained": bool(inc.triage and inc.triage.abstained),
        "rule_hits": inc.triage.rule_hits if inc.triage else [],
        "rationale_vi": inc.triage.rationale_vi if inc.triage else "",
        "vulnerable": [v.value for v in req.vulnerable],
        "hazards": [h.value for h in req.hazards],
        "water_trend": req.water_trend.value,
        "people_count": req.people_count,
        "says_already_safe": req.says_already_safe,
        "contact_lost": req.contact_lost,
        "is_reshare": req.is_reshare,
        "commune_code": req.location.commune_code,
        "commune_name": req.location.commune_name,
        "location_resolution": req.location.resolution.value,
        "source": req.source.value,  # live | cached | rules — bất biến 7
        "model_version": req.model_version,
        "stored_text": stored,
    }


def call_api(prompt: str, options: dict[str, Any], context: dict[str, Any]) -> dict[str, Any]:
    provider = (options.get("config") or {}).get("llm_provider") or os.environ.get(
        "CUUNAN_LLM_PROVIDER", "none"
    )
    try:
        return {"output": json.dumps(run_pipeline(prompt, provider), ensure_ascii=False)}
    except Exception as exc:  # promptfoo hiển thị lỗi theo ca thay vì dừng cả lượt
        return {"error": f"{type(exc).__name__}: {exc}"}
