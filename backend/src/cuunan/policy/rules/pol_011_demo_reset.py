"""POL-011 — Làm mới dữ liệu demo: chỉ người chỉ huy hoặc quản trị, và không bao giờ khi vận hành thật.

Làm mới xóa cả bức tranh tình huống trên bàn trực: sự vụ, tin, kế hoạch, hộp thư đi. Với dữ liệu tổng hợp của
buổi diễn tập, đó là dọn dẹp; khi vận hành thật, đó là mất dấu người đang chờ cứu. Vì vậy ``data_status`` phải là
trạng thái diễn tập của CAP (``Exercise`` hoặc ``Test``, lấy từ ``CUUNAN_CAP_STATUS``); không rõ thì coi là thật.
Nhật ký quyết định không bị xóa: chuỗi cũ được cất nguyên vẹn, chuỗi mới ghi băm cuối của nó.
"""

from cuunan.domain.enums import ActorKind, Role, Verdict
from cuunan.domain.models import PolicyVerdict, ProposedAction

RULE_ID = "POL-011"
EXERCISE_STATUSES = frozenset({"Exercise", "Test"})
RESET_ROLES = frozenset({Role.CHI_HUY, Role.QUAN_TRI})


def evaluate(action: ProposedAction) -> PolicyVerdict | None:
    if action.action != "LAM_MOI_DU_LIEU_DEMO":
        return None
    if action.payload.get("data_status") not in EXERCISE_STATUSES:
        return PolicyVerdict(
            rule_id=RULE_ID,
            verdict=Verdict.CHAN,
            reason_vi="Đang vận hành với dữ liệu thật: không được xóa dữ liệu",
            reason_code="DEMO_RESET_LIVE_DATA",
        )
    if action.actor_kind != ActorKind.HUMAN:
        return PolicyVerdict(
            rule_id=RULE_ID,
            verdict=Verdict.CHAN,
            reason_vi="Chỉ con người được làm mới dữ liệu demo",
            reason_code="DEMO_RESET_NOT_HUMAN",
        )
    if action.actor_role not in RESET_ROLES:
        return PolicyVerdict(
            rule_id=RULE_ID,
            verdict=Verdict.HOI_NGUOI,
            reason_vi="Làm mới dữ liệu demo cần người chỉ huy hoặc quản trị",
            reason_code="DEMO_RESET_ROLE_DENIED",
        )
    return PolicyVerdict(
        rule_id=RULE_ID,
        verdict=Verdict.CHO_PHEP,
        reason_vi="Diễn tập với dữ liệu tổng hợp, người có thẩm quyền",
        reason_code="DEMO_RESET_ALLOWED",
    )
