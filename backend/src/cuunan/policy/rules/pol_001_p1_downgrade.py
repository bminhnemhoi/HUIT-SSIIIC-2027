"""POL-001 — Chỉ cán bộ trực hoặc người chỉ huy được hạ mức P1, và phải ghi lý do.

Danh sách vai được phép là danh sách đóng (AC-F18-07, FR-007 của spec F18): ``truc_xa`` và ``chi_huy``. Đội trưởng,
quản trị, người không có vai, mọi vai thêm sau này, hệ thống và mô hình ngôn ngữ đều bị chặn. Thêm một vai vào
danh sách phải sửa spec F18 và nâng ``POLICY_VERSION``.

Lý do chỉ gồm khoảng trắng hoặc ký tự vô hình (dấu cách độ rộng 0, BOM, ký tự lấp chỗ…) là không có lý do: hàm che của
nhật ký bỏ các ký tự đó (``strip_invisible``), nên nếu để lọt thì bản ghi đổi mức mang lý do rỗng.

Căn cứ: Luật AI 134/2025/QH15 (AI không thay thế thẩm quyền quyết định của người có thẩm quyền);
bất biến 4 trong AGENTS.md; bất biến I3 trong đề án.
"""

from cuunan.domain.enums import ActorKind, Role, Verdict
from cuunan.domain.models import PolicyVerdict, ProposedAction
from cuunan.nlp.normalize import strip_invisible

RULE_ID = "POL-001"
DOWNGRADE_ROLES = frozenset({Role.TRUC_XA, Role.CHI_HUY})
NOT_ALLOWED_VI = "Chỉ cán bộ trực hoặc người chỉ huy được hạ mức P1"


def evaluate(action: ProposedAction) -> PolicyVerdict | None:
    if action.action != "DOI_MUC_UU_TIEN":
        return None
    old, new = action.payload.get("from"), action.payload.get("to")
    if old != "P1" or new == "P1":
        return None
    if action.actor_kind != ActorKind.HUMAN or action.actor_role not in DOWNGRADE_ROLES:
        return PolicyVerdict(
            rule_id=RULE_ID,
            verdict=Verdict.CHAN,
            reason_vi=NOT_ALLOWED_VI,
            reason_code="P1_DOWNGRADE_NOT_ALLOWED",
        )
    if not strip_invisible(str(action.payload.get("reason") or "")).strip():
        return PolicyVerdict(
            rule_id=RULE_ID,
            verdict=Verdict.CHAN,
            reason_vi="Hạ mức P1 phải ghi lý do",
            reason_code="P1_DOWNGRADE_REASON_MISSING",
        )
    return PolicyVerdict(
        rule_id=RULE_ID,
        verdict=Verdict.CHO_PHEP,
        reason_vi="Cán bộ trực hoặc người chỉ huy hạ P1, có lý do",
        reason_code="P1_DOWNGRADE_BY_DESK",
    )
