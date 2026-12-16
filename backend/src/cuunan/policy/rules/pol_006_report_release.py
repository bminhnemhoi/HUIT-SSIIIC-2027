"""POL-006 — Báo cáo/cảnh báo CAP gửi ra ngoài phải có chỉ huy ký duyệt; bản nháp nội bộ thì được.

Căn cứ: số liệu báo cáo lên cấp trên mang trách nhiệm pháp lý của Ban Chỉ huy. Mô hình ngôn ngữ đề nghị gửi ra ngoài thì
``CHAN`` chứ không hỏi người (F18 T014, AC-F18-10): vai tự xưng của mô hình không có giá trị, và một bản tin ra ngoài
phải do người khởi xướng.
"""

from cuunan.domain.enums import ActorKind, Role, Verdict
from cuunan.domain.models import PolicyVerdict, ProposedAction

RULE_ID = "POL-006"


def evaluate(action: ProposedAction) -> PolicyVerdict | None:
    if action.action != "XUAT_BAO_CAO":
        return None
    if action.payload.get("audience", "noi_bo") == "noi_bo":
        return PolicyVerdict(rule_id=RULE_ID, verdict=Verdict.CHO_PHEP, reason_vi="Bản nháp nội bộ")
    if action.actor_kind == ActorKind.MODEL:
        return PolicyVerdict(
            rule_id=RULE_ID,
            verdict=Verdict.CHAN,
            reason_vi="Mô hình ngôn ngữ không được đề nghị gửi báo cáo ra ngoài",
        )
    if action.actor_kind == ActorKind.HUMAN and action.actor_role == Role.CHI_HUY:
        return PolicyVerdict(
            rule_id=RULE_ID, verdict=Verdict.CHO_PHEP, reason_vi="Chỉ huy ký duyệt gửi ra ngoài"
        )
    return PolicyVerdict(
        rule_id=RULE_ID, verdict=Verdict.HOI_NGUOI, reason_vi="Gửi báo cáo ra ngoài cần chỉ huy ký duyệt"
    )
