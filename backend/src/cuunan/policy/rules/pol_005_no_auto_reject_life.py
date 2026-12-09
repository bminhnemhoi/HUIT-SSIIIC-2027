"""POL-005 — Không bao giờ tự động loại một sự vụ có dấu hiệu nguy hiểm tính mạng (I3, I6).

Độ tin cậy thấp KHÔNG phải lý do để bỏ một ca nguy hiểm tính mạng: chỉ con người được bác bỏ.
"""

from cuunan.domain.enums import ActorKind, Verdict
from cuunan.domain.models import PolicyVerdict, ProposedAction

RULE_ID = "POL-005"


def evaluate(action: ProposedAction) -> PolicyVerdict | None:
    if action.action != "DAT_TRANG_THAI" or action.payload.get("to") != "REJECTED":
        return None
    if action.actor_kind == ActorKind.HUMAN:
        return PolicyVerdict(
            rule_id=RULE_ID, verdict=Verdict.CHO_PHEP, reason_vi="Con người bác bỏ, có ghi nhật ký"
        )
    life = any(str(r).startswith("R_TINH_MANG") for r in action.payload.get("rule_hits", []))
    reason = "Hệ thống không được tự loại sự vụ" + (" có dấu hiệu nguy hiểm tính mạng" if life else "")
    return PolicyVerdict(rule_id=RULE_ID, verdict=Verdict.CHAN, reason_vi=reason)
