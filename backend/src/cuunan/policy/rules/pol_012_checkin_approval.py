"""POL-012 — Tin điểm danh an toàn chỉ gửi khi người chỉ huy đã duyệt đợt (F32 R-01, AC-F32-01, AC-F32-05).

Căn cứ: điểm danh là tin gửi hàng loạt tới người dân; hệ thống không bao giờ tự mở hay tự gửi một đợt (spec F32 mục
Clarifications). Lớp chặn này đứng cả khi có mã gọi thẳng hàm xếp tin. Bộ nạp ngữ cảnh đặt ``round_state``,
``approver_id`` và ``approver_role`` từ đợt trong kho, không tin giá trị bên gọi gửi.
"""

from cuunan.domain.enums import Role, Verdict
from cuunan.domain.models import PolicyVerdict, ProposedAction

RULE_ID = "POL-012"


def evaluate(action: ProposedAction) -> PolicyVerdict | None:
    if action.action != "GUI_TIN_DAN" or action.payload.get("kind") != "diem_danh":
        return None
    p = action.payload
    if p.get("approver_role") != Role.CHI_HUY.value or not p.get("approver_id"):
        return PolicyVerdict(
            rule_id=RULE_ID,
            verdict=Verdict.CHAN,
            reason_vi="Tin điểm danh chỉ gửi khi người chỉ huy đã duyệt đợt",
            reason_code="CHECKIN_APPROVER_MISSING",
        )
    if p.get("round_state") != "da_duyet":
        return PolicyVerdict(
            rule_id=RULE_ID,
            verdict=Verdict.CHAN,
            reason_vi="Đợt điểm danh không ở trạng thái đã duyệt",
            reason_code="CHECKIN_ROUND_NOT_APPROVED",
        )
    return PolicyVerdict(
        rule_id=RULE_ID,
        verdict=Verdict.CHO_PHEP,
        reason_vi=f"Đợt {p.get('round_id')} do người chỉ huy duyệt",
        reason_code="CHECKIN_ROUND_APPROVED",
    )
