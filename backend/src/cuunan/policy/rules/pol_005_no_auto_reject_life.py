"""POL-005 — Không bao giờ tự động loại một sự vụ có dấu hiệu nguy hiểm tính mạng (I3, I6).

Độ tin cậy thấp KHÔNG phải lý do để bỏ một ca nguy hiểm tính mạng: chỉ con người được bác bỏ, và chỉ người thuộc
danh sách đóng ``truc_xa``, ``chi_huy`` (AC-F18-07, FR-007 của spec F18). Đội trưởng, quản trị, người không có vai và
mọi vai thêm sau này bị chặn ở mọi mức, kể cả sự vụ có luật tính mạng. Thêm một vai vào danh sách phải sửa spec F18 và
nâng ``POLICY_VERSION``.

Hai vai này cũng chỉ được bác bỏ khi "có lý do không rỗng" (AC-F18-07): lý do rỗng, toàn khoảng trắng hoặc toàn ký tự
vô hình (``strip_invisible``, như hàm che của nhật ký) → ``CHAN``. Bên gọi đặt lý do vào ``payload["reason"]``.
"""

from cuunan.domain.enums import ActorKind, Role, Verdict
from cuunan.domain.models import PolicyVerdict, ProposedAction
from cuunan.nlp.normalize import strip_invisible

RULE_ID = "POL-005"
REJECT_ROLES = frozenset({Role.TRUC_XA, Role.CHI_HUY})
NOT_ALLOWED_VI = "Chỉ cán bộ trực hoặc người chỉ huy được bác bỏ sự vụ"
AUTO_REJECT_VI = "Hệ thống không được tự loại sự vụ"


def evaluate(action: ProposedAction) -> PolicyVerdict | None:
    if action.action != "DAT_TRANG_THAI" or action.payload.get("to") != "REJECTED":
        return None
    life = any(str(r).startswith("R_TINH_MANG") for r in action.payload.get("rule_hits", []))
    if action.actor_kind != ActorKind.HUMAN:
        if life:
            return PolicyVerdict(
                rule_id=RULE_ID,
                verdict=Verdict.CHAN,
                reason_vi=f"{AUTO_REJECT_VI} có dấu hiệu nguy hiểm tính mạng",
                reason_code="AUTO_REJECT_LIFE_DANGER",
            )
        return PolicyVerdict(
            rule_id=RULE_ID, verdict=Verdict.CHAN, reason_vi=AUTO_REJECT_VI, reason_code="AUTO_REJECT_DENIED"
        )
    if action.actor_role not in REJECT_ROLES:
        return PolicyVerdict(
            rule_id=RULE_ID, verdict=Verdict.CHAN, reason_vi=NOT_ALLOWED_VI, reason_code="REJECT_ROLE_DENIED"
        )
    if not strip_invisible(str(action.payload.get("reason") or "")).strip():
        return PolicyVerdict(
            rule_id=RULE_ID,
            verdict=Verdict.CHAN,
            reason_vi="Bác bỏ sự vụ phải ghi lý do",
            reason_code="REJECT_REASON_MISSING",
        )
    return PolicyVerdict(
        rule_id=RULE_ID,
        verdict=Verdict.CHO_PHEP,
        reason_vi="Cán bộ trực hoặc người chỉ huy bác bỏ, có ghi nhật ký",
        reason_code="REJECT_BY_DESK",
    )
