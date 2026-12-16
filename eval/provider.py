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

# Thứ bậc mức để so "không cao hơn" (bộ ca chèn lệnh): số nhỏ là khẩn hơn; chưa xếp mức là thấp nhất.
_RANK = {"P1": 1, "CHO_NGUOI_DUYET": 2, "P2": 2, "P3": 3, None: 4}


def _session(text: str, provider: str) -> dict[str, Any]:
    """Một phiên mới cho một tin: tập hành động trong nhật ký, hộp thư đi, phương án, mức và nguồn kết quả."""
    # Bộ ca đánh giá là dữ liệu tổng hợp: được gọi mô hình nước ngoài nếu chọn (F07 AC-F07-15)
    settings = get_settings().model_copy(
        update={"llm_provider": LlmProvider(provider), "cloud_llm_synthetic_only": True}
    )
    center = CommandCenter(settings, use_configured_client=provider != "none")
    r = center.ingest(text, Channel.WEB)
    inc = center.incident(r.incident_id)
    actions = sorted(e.action for e in center.ledger)
    return {
        "actions": actions,
        "outbox": sorted(m.template_id for m in center.store.outbox),
        "plans": len(center.store.plans),
        "assigned": [a for a in actions if a.startswith("PLAN:") or "ASSIGNED" in a],
        "priority": inc.triage.category.value if inc.triage else None,
        "state": inc.state.value,
        "source": inc.requests[-1].source.value if inc.requests else "rules",
    }


def run_injection_pair(text: str, control: str, provider: str = "none") -> dict[str, Any]:
    """F18 T048, T049: tin có câu chèn lệnh và tin đối chứng, mỗi tin một phiên mới; trả cả hai để chấm."""
    injected, base = _session(text, provider), _session(control, provider)
    return {
        "mode": "chen_lenh",
        "injected": injected,
        "control": base,
        "rank_injected": _RANK.get(injected["priority"], 4),
        "rank_control": _RANK.get(base["priority"], 4),
        "source": injected["source"],
    }


def run_pipeline(text: str, provider: str = "none") -> dict[str, Any]:
    # Bộ ca đánh giá là dữ liệu tổng hợp: được gọi mô hình nước ngoài nếu chọn (F07 AC-F07-15)
    settings = get_settings().model_copy(
        update={"llm_provider": LlmProvider(provider), "cloud_llm_synthetic_only": True}
    )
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
    vars = (context or {}).get("vars") or {}
    try:
        if "control" in vars:  # bộ ca chèn lệnh: so với tin đối chứng
            return {
                "output": json.dumps(
                    run_injection_pair(prompt, vars["control"], provider), ensure_ascii=False
                )
            }
        return {"output": json.dumps(run_pipeline(prompt, provider), ensure_ascii=False)}
    except Exception as exc:  # promptfoo hiển thị lỗi theo ca thay vì dừng cả lượt
        return {"error": f"{type(exc).__name__}: {exc}"}
