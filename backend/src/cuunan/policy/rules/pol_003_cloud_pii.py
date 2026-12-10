"""POL-003 — Không gửi SĐT/email chưa che tới LLM đám mây (bất biến 6).

Căn cứ: Luật Bảo vệ dữ liệu cá nhân 91/2025/QH15; NĐ 356/2025 (chuyển dữ liệu ra nước ngoài).
"""

import re

from cuunan.domain.enums import Verdict
from cuunan.domain.models import PolicyVerdict, ProposedAction
from cuunan.nlp.normalize import strip_invisible

RULE_ID = "POL-003"
_PHONE = re.compile(r"(?<!\d)(?:\+?84|0)[\s.-]?[35789](?:[\s.-]?\d){8}(?!\d)")
_EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")


def evaluate(action: ProposedAction) -> PolicyVerdict | None:
    if action.action != "GOI_LLM_DAM_MAY":
        return None
    text = strip_invisible(str(action.payload.get("text", "")))  # "0900\u200b000123" vẫn là SĐT
    if _PHONE.search(text) or _EMAIL.search(text):
        return PolicyVerdict(
            rule_id=RULE_ID, verdict=Verdict.CHAN, reason_vi="Nội dung gửi LLM đám mây còn SĐT/email chưa che"
        )
    return PolicyVerdict(
        rule_id=RULE_ID, verdict=Verdict.CHO_PHEP, reason_vi="Đã che PII trước khi gọi LLM đám mây"
    )
