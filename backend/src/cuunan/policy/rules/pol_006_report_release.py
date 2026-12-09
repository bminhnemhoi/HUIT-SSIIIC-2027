"""POL-006 — Báo cáo/cảnh báo CAP gửi ra ngoài phải có chỉ huy ký duyệt; bản nháp nội bộ thì được.

Căn cứ: số liệu báo cáo lên cấp trên mang trách nhiệm pháp lý của Ban Chỉ huy.
"""

from cuunan.domain.enums import ActorKind, Role, Verdict
from cuunan.domain.models import PolicyVerdict, ProposedAction

RULE_ID = "POL-006"


def evaluate(action: ProposedAction) -> PolicyVerdict | None:
    if action.action != "XUAT_BAO_CAO":
        return None
    if action.payload.get("audience", "noi_bo") == "noi_bo":
        return PolicyVerdict(rule_id=RULE_ID, verdict=Verdict.CHO_PHEP, reason_vi="Bản nháp nội bộ")
    if action.actor_kind == ActorKind.HUMAN and action.actor_role == Role.CHI_HUY:
        return PolicyVerdict(
            rule_id=RULE_ID, verdict=Verdict.CHO_PHEP, reason_vi="Chỉ huy ký duyệt gửi ra ngoài"
        )
    return PolicyVerdict(
        rule_id=RULE_ID, verdict=Verdict.HOI_NGUOI, reason_vi="Gửi báo cáo ra ngoài cần chỉ huy ký duyệt"
    )
