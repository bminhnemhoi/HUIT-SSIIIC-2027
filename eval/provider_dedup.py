"""Provider promptfoo cho bước phân xử cặp vùng biên (F09 T041)."""

from __future__ import annotations

import json
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

_SRC = Path(__file__).resolve().parents[1] / "backend" / "src"
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

from cuunan.config import EPHEMERAL_STATE, LlmProvider, OperatingMode, get_settings  # noqa: E402
from cuunan.fusion.adjudicate import adjudicate_pair  # noqa: E402
from cuunan.reports.rewrite import TextWriter, make_text_writer  # noqa: E402

MODEL_TIMEOUT_S = 60.0  # đo chất lượng kết luận, không đo thời hạn 5 giây của lúc chạy thật


@dataclass
class SimulatedWriter:
    """Trả đúng đầu ra ghi trong ca: lượt chạy không LLM kiểm cổng, không kiểm mô hình."""

    reply: str
    provider: str = "gia-lap"
    model: str = "gia-lap"
    cloud: bool = False

    def write(self, system: str, user: str) -> str:
        return self.reply


def run_pair_case(case_vars: dict[str, Any], provider: str = "none") -> dict[str, Any]:
    writer: TextWriter | None
    if provider == "none":
        writer = SimulatedWriter(str(case_vars["simulated_reply"]))
    else:
        settings = get_settings().model_copy(
            update={**EPHEMERAL_STATE, "llm_provider": LlmProvider(provider)}
        )
        writer = make_text_writer(settings)
        if writer is None or writer.cloud:
            raise RuntimeError("bộ ca này chỉ chạy với mô hình trên máy này")
    result = adjudicate_pair(
        str(case_vars["text_a"]),
        str(case_vars["text_b"]),
        writer=writer,
        mode=OperatingMode.ONLINE,
        cloud_check=lambda _text: "bộ ca không gửi ra ngoài",
        timeout_s=MODEL_TIMEOUT_S,
    )
    return {
        "simulated": provider == "none",
        "outcome": "gop" if result.same else "giu_co",
        "verdict": result.verdict.same_household.value if result.verdict else None,
        "fault": result.fault,
        "model": writer.model,
    }


def call_api(prompt: str, options: dict[str, Any], context: dict[str, Any]) -> dict[str, Any]:
    provider = str((options.get("config") or {}).get("llm_provider") or "none")
    out = run_pair_case(dict(context.get("vars") or {}), provider)
    return {"output": json.dumps(out, ensure_ascii=False)}
