"""POL-004 — Giao nhiệm vụ cho đội chỉ khi kế hoạch đã được NGƯỜI CHỈ HUY duyệt (bất biến I1).

Căn cứ: Luật AI 134/2025 (con người quyết định); quy chế Ban Chỉ huy PTDS cấp xã.
"""

from cuunan.domain.enums import ActorKind, Role, Verdict
from cuunan.domain.models import PolicyVerdict, ProposedAction

RULE_ID = "POL-004"


def evaluate(action: ProposedAction) -> PolicyVerdict | None:
    if action.action != "GIAO_NHIEM_VU" or action.payload.get("stage") == "de_xuat":
        return None  # bước đề xuất của bộ giải thuộc POL-010; POL-004 xét lệnh giao sau khi chỉ huy duyệt
    if action.actor_kind != ActorKind.HUMAN or action.actor_role != Role.CHI_HUY:
        return PolicyVerdict(
            rule_id=RULE_ID,
            verdict=Verdict.CHAN,
            reason_vi="Chỉ người chỉ huy mới được giao nhiệm vụ",
            reason_code="DISPATCH_NOT_COMMANDER",
        )
    if action.payload.get("plan_status") != "DA_DUYET" or not action.payload.get("approver_id"):
        return PolicyVerdict(
            rule_id=RULE_ID,
            verdict=Verdict.CHAN,
            reason_vi="Kế hoạch điều động chưa được duyệt",
            reason_code="DISPATCH_PLAN_UNAPPROVED",
        )
    return PolicyVerdict(
        rule_id=RULE_ID,
        verdict=Verdict.CHO_PHEP,
        reason_vi="Kế hoạch đã được chỉ huy duyệt",
        reason_code="DISPATCH_PLAN_APPROVED",
    )
