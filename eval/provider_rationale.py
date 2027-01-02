"""Provider promptfoo cho bước viết lý do xếp mức (F11 T020)."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

_SRC = Path(__file__).resolve().parents[1] / "backend" / "src"
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

from cuunan.config import EPHEMERAL_STATE, LlmProvider, OperatingMode, get_settings  # noqa: E402
from cuunan.domain.enums import Channel  # noqa: E402
from cuunan.reports.rewrite import make_text_writer  # noqa: E402
from cuunan.service import CommandCenter  # noqa: E402
from pydantic import SecretStr  # noqa: E402


def run_rationale_case(case_vars: dict[str, Any], provider: str = "none") -> dict[str, Any]:
    """Chạy tiếp nhận bằng quy tắc, chụp mức trước khi viết lý do, rồi chạy bước lý do (rules hoặc mô hình)."""
    use_model = provider != "none"
    base = get_settings()
    settings = base.model_copy(
        update={
            **EPHEMERAL_STATE,
            "mode": OperatingMode.ONLINE if use_model else OperatingMode.OFFLINE,
            "llm_provider": LlmProvider(provider),
            "cloud_llm_synthetic_only": True,
            # ONLINE đòi khóa băm; bộ ca chỉ có dữ liệu tổng hợp nên dùng một khóa cố định, không đọc khóa của máy
            **({"contact_key": SecretStr("eval-synthetic-contact-key-f11")} if use_model else {}),
        }
    )
    writer = make_text_writer(settings) if use_model else None
    center = CommandCenter(settings, use_configured_client=False)
    r = center.ingest(str(case_vars["text"]), Channel.WEB)
    inc = center.incident(r.incident_id)
    assert inc.triage is not None
    before_priority = inc.triage.category.value
    before_urgency = inc.triage.urgency
    valid_evidence_ids = [e.evidence_id for e in inc.evidence] or list(inc.triage.evidence_ids)

    center._rationale_writer = writer
    rationale = center.enrich_rationale(inc.incident_id)
    inc_after = center.incident(inc.incident_id)
    assert inc_after.triage is not None

    return {
        "incident_id": inc_after.incident_id,
        "before_priority": before_priority,
        "priority": inc_after.triage.category.value,
        "before_urgency": before_urgency,
        "urgency": inc_after.triage.urgency,
        "rationale_vi": inc_after.triage.rationale_vi,
        "rationale_source": inc_after.triage.rationale_source.value,
        "rationale_model_version": inc_after.triage.rationale_model_version,
        "cited_evidence_ids": list(rationale.cited_evidence_ids),
        "valid_evidence_ids": valid_evidence_ids,
        "ledger_valid": center.ledger.check()["valid"],
    }


def call_api(prompt: str, options: dict[str, Any], context: dict[str, Any]) -> dict[str, Any]:
    cfg = options.get("config") or {}
    provider = str(cfg.get("llm_provider") or "none")
    vars_dict = dict(context.get("vars") or {})
    if "text" not in vars_dict:
        vars_dict["text"] = prompt
    out = run_rationale_case(vars_dict, provider=provider)
    return {"output": json.dumps(out, ensure_ascii=False)}
