"""POL-002 — Tin gửi người dân phải dùng mẫu đã duyệt; ngoài mẫu thì phải hỏi người.

Căn cứ: tránh tin sai lệch gây hoảng loạn; Luật AI 134/2025 về minh bạch nội dung do AI tạo.
"""

from cuunan.comms.templates import APPROVED_TEMPLATES, FOOTER
from cuunan.domain.enums import Verdict
from cuunan.domain.models import PolicyVerdict, ProposedAction

RULE_ID = "POL-002"


def evaluate(action: ProposedAction) -> PolicyVerdict | None:
    if action.action != "GUI_TIN_DAN":
        return None
    tpl = action.payload.get("template_id")
    body = str(action.payload.get("body_vi", ""))
    if tpl not in APPROVED_TEMPLATES:
        return PolicyVerdict(
            rule_id=RULE_ID,
            verdict=Verdict.HOI_NGUOI,
            reason_vi="Tin ngoài mẫu đã duyệt: cần người duyệt trước khi gửi",
        )
    if FOOTER not in body:
        return PolicyVerdict(
            rule_id=RULE_ID, verdict=Verdict.CHAN, reason_vi="Thiếu dòng ghi rõ đây là tin tự động"
        )
    return PolicyVerdict(rule_id=RULE_ID, verdict=Verdict.CHO_PHEP, reason_vi=f"Mẫu {tpl} đã duyệt")
