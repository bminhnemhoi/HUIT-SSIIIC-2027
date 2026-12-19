"""Cổng lý do xếp ưu tiên (F11 US3 — T021, T022, data-model mục 8.1, AG2).

Mô hình ngôn ngữ chỉ được diễn giải quyết định đã chấm sẵn, bắt buộc trích ít nhất một mã bằng chứng hợp lệ
của chính sự vụ, không quá 800 ký tự và không chứa dáng số điện thoại/email. Bất kỳ sai lệch nào đều rơi về
lý do theo mẫu (``source = rules``, ``model_version = "template"``) và không bao giờ thay đổi ``category``,
``urgency``, ``rule_hits`` hay ``abstained``.

Ở chế độ ``OFFLINE`` và ``DEGRADED``, bước viết lý do bằng mô hình không bao giờ được gọi (DEGRADED hy sinh
bước diễn giải trước tiên để bảo toàn năng lực trích xuất).
"""

from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Callable, Collection, Mapping
from concurrent.futures import ThreadPoolExecutor
from concurrent.futures import TimeoutError as FuturesTimeout
from typing import Any

from pydantic import Field, ValidationError, model_validator

from cuunan.config import OperatingMode
from cuunan.domain.enums import ResultSource
from cuunan.domain.models import Incident, Strict, TriageDecision
from cuunan.policy.pii_patterns import has_phone_or_email
from cuunan.reports.rewrite import TextWriter

RATIONALE_PROMPT_VERSION = "triage-rationale-2026.12.19.1"
RATIONALE_TIMEOUT_S = 5.0
MAX_RATIONALE_CHARS = 800

RATIONALE_SYSTEM_PROMPT = (
    "Bạn viết lý do ngắn gọn bằng tiếng Việt có dấu giải thích quyết định xếp mức cứu nạn đã được tính sẵn.\n"
    "- KHÔNG đổi mức ưu tiên, điểm U hay mã luật.\n"
    "- KHÔNG ghi số điện thoại, email hay họ tên người dân.\n"
    "- Phải trích ít nhất một mã bằng chứng hợp lệ từ danh sách `evidence` trong đầu vào.\n"
    '- Trả về DUY NHẤT một đối tượng JSON: {"text_vi": "...", "cited_evidence_ids": ["ev-..."]}.'
)

_JSON_FENCE = re.compile(r"```(?:json)?\s*(\{.*?\})\s*```", re.DOTALL)


class TriageRationale(Strict):
    """Hợp đồng lý do xếp mức (F11 data-model mục 8.1)."""

    incident_id: str = Field(min_length=1)
    text_vi: str = Field(min_length=1, max_length=MAX_RATIONALE_CHARS)
    cited_evidence_ids: list[str] = Field(min_length=1)
    source: ResultSource
    model_version: str = Field(min_length=1)

    @model_validator(mode="after")
    def _semantic(self) -> TriageRationale:
        if not self.text_vi.strip():
            raise ValueError("lý do không được rỗng")
        if has_phone_or_email(self.text_vi):
            raise ValueError("lý do không được chứa dáng số điện thoại hoặc email")
        if any(not str(eid).strip() for eid in self.cited_evidence_ids):
            raise ValueError("mã bằng chứng trích dẫn không được rỗng")
        return self


def template_rationale(decision: TriageDecision) -> TriageRationale:
    """Lý do theo mẫu từ chính ``TriageDecision`` (``source = rules``, ``model_version = template``)."""
    text = (decision.rationale_vi or decision.category.value).strip()[:MAX_RATIONALE_CHARS]
    return TriageRationale(
        incident_id=decision.incident_id,
        text_vi=text,
        cited_evidence_ids=list(decision.evidence_ids),
        source=ResultSource.RULES,
        model_version="template",
    )


def gate_rationale(
    decision: TriageDecision,
    evidence_ids: Collection[str],
    proposal: TriageRationale | Mapping[str, Any] | None,
) -> tuple[TriageRationale, str | None]:
    """Kiểm đề xuất lý do; sai thì trả lý do mẫu và mã lỗi ngắn gọn (không chứa văn bản mô hình).

    Hàm thuần: không bao giờ sửa ``decision``.
    """
    fallback = template_rationale(decision)
    if proposal is None:
        return fallback, "schema"

    valid_ids = {str(e) for e in evidence_ids if str(e).strip()}
    if not valid_ids:
        valid_ids = set(decision.evidence_ids)

    if isinstance(proposal, Mapping):
        raw_text = proposal.get("text_vi")
        raw_cited = proposal.get("cited_evidence_ids")
        if isinstance(raw_text, str) and has_phone_or_email(raw_text):
            return fallback, "pii_detected"
        if not isinstance(raw_cited, list) or not raw_cited:
            return fallback, "evidence_ids_invalid"
        if any(not isinstance(eid, str) or eid not in valid_ids for eid in raw_cited):
            return fallback, "evidence_ids_invalid"
        try:
            rationale = TriageRationale.model_validate(dict(proposal))
        except ValidationError:
            return fallback, "schema"
    elif isinstance(proposal, TriageRationale):
        rationale = proposal
        if has_phone_or_email(rationale.text_vi):
            return fallback, "pii_detected"
        if not rationale.cited_evidence_ids or any(
            eid not in valid_ids for eid in rationale.cited_evidence_ids
        ):
            return fallback, "evidence_ids_invalid"
    else:
        return fallback, "schema"

    if rationale.incident_id != decision.incident_id:
        return fallback, "incident_mismatch"
    if len(rationale.text_vi) > MAX_RATIONALE_CHARS:
        return fallback, "schema"
    return rationale, None


def rationale_model_input(inc: Incident, decision: TriageDecision) -> str:
    """Đầu vào sạch gửi mô hình: chỉ trường đã trích, mã luật, 6 tiêu chí và mã/loại bằng chứng (không văn tin thô)."""
    payload = {
        "incident_id": inc.incident_id,
        "category": decision.category.value,
        "abstained": decision.abstained,
        "urgency": decision.urgency,
        "credibility": decision.credibility,
        "actionability": decision.actionability,
        "rule_hits": list(decision.rule_hits),
        "criteria": dict(decision.criteria),
        "hazards": [h.value for h in inc.hazards],
        "vulnerable": [v.value for v in inc.vulnerable],
        "people_count": inc.people_count,
        "water_trend": inc.water_trend.value,
        "location_resolution": inc.location.resolution.value,
        "commune_name": inc.location.commune_name,
        "evidence": [{"id": e.evidence_id, "type": e.type.value} for e in inc.evidence]
        or [{"id": eid, "type": "khac"} for eid in decision.evidence_ids],
    }
    return json.dumps(payload, ensure_ascii=False, sort_keys=True)


def _cache_key(user_prompt: str, model: str) -> str:
    raw = f"{RATIONALE_PROMPT_VERSION}|{model}|{user_prompt}".encode()
    return hashlib.sha256(raw).hexdigest()


def _parse_reply(reply: str, incident_id: str, model: str) -> dict[str, Any] | None:
    text = reply.strip()
    m = _JSON_FENCE.search(text)
    if m:
        text = m.group(1)
    try:
        obj = json.loads(text)
    except json.JSONDecodeError:
        return None
    if not isinstance(obj, dict):
        return None
    return {
        "incident_id": incident_id,
        "text_vi": obj.get("text_vi"),
        "cited_evidence_ids": obj.get("cited_evidence_ids"),
        "source": ResultSource.LIVE,
        "model_version": model,
    }


def _call_with_timeout(
    writer: TextWriter, system: str, user: str, timeout_s: float
) -> tuple[str | None, str | None]:
    pool = ThreadPoolExecutor(max_workers=1)
    fut = pool.submit(writer.write, system, user)
    try:
        return fut.result(timeout=timeout_s), None
    except FuturesTimeout:
        return None, "timeout"
    except Exception:
        return None, "model_error"
    finally:
        pool.shutdown(wait=False, cancel_futures=True)


def generate_rationale(
    inc: Incident,
    decision: TriageDecision,
    *,
    writer: TextWriter | None,
    mode: OperatingMode,
    cloud_check: Callable[[str], str | None],
    cache: dict[str, TriageRationale] | None = None,
    timeout_s: float = RATIONALE_TIMEOUT_S,
) -> tuple[TriageRationale, str | None]:
    """Sinh lý do bằng mô hình chỉ ở ``ONLINE``. Trả ``(rationale, fallback_reason)``.

    Ở ``OFFLINE`` và ``DEGRADED`` (hoặc khi ``writer`` là ``None``): 0 lời gọi mô hình, trả lý do mẫu
    với ``fallback_reason = None``.
    """
    fallback = template_rationale(decision)
    if mode != OperatingMode.ONLINE or writer is None:
        return fallback, None

    user_prompt = rationale_model_input(inc, decision)
    key = _cache_key(user_prompt, writer.model)
    valid_ids = {e.evidence_id for e in inc.evidence} or set(decision.evidence_ids)

    if cache is not None and key in cache:
        cached = cache[key].model_copy(
            update={"incident_id": decision.incident_id, "source": ResultSource.CACHED}
        )
        gated, reason = gate_rationale(decision, valid_ids, cached)
        if reason is None:
            return gated, None

    if writer.cloud:
        blocked = cloud_check(user_prompt)
        if blocked is not None:
            return fallback, "policy_blocked"

    reply, err = _call_with_timeout(writer, RATIONALE_SYSTEM_PROMPT, user_prompt, timeout_s)
    if err is not None or reply is None:
        return fallback, err or "model_error"

    parsed = _parse_reply(reply, decision.incident_id, writer.model)
    if parsed is None:
        return fallback, "schema"

    gated, reason = gate_rationale(decision, valid_ids, parsed)
    if reason is not None:
        return fallback, reason
    if cache is not None:
        cache[key] = gated
    return gated, None
