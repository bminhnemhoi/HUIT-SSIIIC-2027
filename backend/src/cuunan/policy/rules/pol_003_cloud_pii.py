"""POL-003 — Không gửi SĐT/email chưa che tới LLM đám mây (bất biến 6).

Căn cứ: Luật Bảo vệ dữ liệu cá nhân 91/2025/QH15; NĐ 356/2025 (chuyển dữ liệu ra nước ngoài).
"""

from cuunan.domain.enums import Verdict
from cuunan.domain.models import PolicyVerdict, ProposedAction
from cuunan.policy.pii_patterns import has_phone_or_email

RULE_ID = "POL-003"


def evaluate(action: ProposedAction) -> PolicyVerdict | None:
    if action.action != "GOI_LLM_DAM_MAY":
        return None
    text = str(action.payload.get("text", ""))
    if has_phone_or_email(text):
        return PolicyVerdict(
            rule_id=RULE_ID, verdict=Verdict.CHAN, reason_vi="Nội dung gửi LLM đám mây còn SĐT/email chưa che"
        )
    return PolicyVerdict(
        rule_id=RULE_ID, verdict=Verdict.CHO_PHEP, reason_vi="Đã che PII trước khi gọi LLM đám mây"
    )
