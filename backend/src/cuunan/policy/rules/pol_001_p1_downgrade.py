"""POL-001 — Chỉ con người (đã đăng nhập, có vai trò) được hạ mức P1, và phải ghi lý do.

Căn cứ: Luật AI 134/2025/QH15 (AI không thay thế thẩm quyền quyết định của người có thẩm quyền);
bất biến 4 trong AGENTS.md; bất biến I3 trong đề án.
"""

from cuunan.domain.enums import ActorKind, Verdict
from cuunan.domain.models import PolicyVerdict, ProposedAction

RULE_ID = "POL-001"


def evaluate(action: ProposedAction) -> PolicyVerdict | None:
    if action.action != "DOI_MUC_UU_TIEN":
        return None
    old, new = action.payload.get("from"), action.payload.get("to")
    if old != "P1" or new == "P1":
        return None
    if action.actor_kind != ActorKind.HUMAN or action.actor_role is None:
        return PolicyVerdict(
            rule_id=RULE_ID, verdict=Verdict.CHAN, reason_vi="Chỉ con người có vai trò mới được hạ mức P1"
        )
    if not str(action.payload.get("reason", "")).strip():
        return PolicyVerdict(rule_id=RULE_ID, verdict=Verdict.CHAN, reason_vi="Hạ mức P1 phải ghi lý do")
    return PolicyVerdict(
        rule_id=RULE_ID, verdict=Verdict.CHO_PHEP, reason_vi="Người có thẩm quyền hạ P1, có lý do"
    )
