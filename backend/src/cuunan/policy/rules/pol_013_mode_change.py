"""POL-013 — Quyền đổi chế độ vận hành theo hướng đổi (F19, ``specs/019-operating-modes/data-model.md`` mục 4).

Hạ chế độ (ONLINE → DEGRADED → OFFLINE) là hướng an toàn: cán bộ trực, chỉ huy, quản trị và bộ theo dõi kết nối đều làm
được. Nâng chế độ mở thêm đường ra ngoài máy nên chỉ chỉ huy hoặc quản trị. Giữ nguyên chế độ thì ai có vai trong bàn
trực cũng được (không đổi gì). Đội trưởng, người không có vai, mô hình và hệ thống khác không đổi được chế độ. Lý do
ngắn hơn 3 ký tự sau khi bỏ khoảng trắng và ký tự vô hình (như POL-001) bị chặn với mọi tác nhân. Dòng ``drill-script`` là GĐ2+ (cần ``run_mode`` của F35)
nên chưa có ở đây: tới lúc đó ``drill-script`` vẫn bị chặn như hệ thống khác.
"""

from cuunan.domain.enums import ActorKind, Role, Verdict
from cuunan.domain.models import PolicyVerdict, ProposedAction
from cuunan.nlp.normalize import strip_invisible

RULE_ID = "POL-013"
MIN_REASON_CHARS = 3
MONITOR_ID = "mode-monitor"
LOWER_ROLES = frozenset({Role.TRUC_XA, Role.CHI_HUY, Role.QUAN_TRI})
RAISE_ROLES = frozenset({Role.CHI_HUY, Role.QUAN_TRI})
_STAY_ROLES = LOWER_ROLES


def _block(reason_vi: str) -> PolicyVerdict:
    return PolicyVerdict(rule_id=RULE_ID, verdict=Verdict.CHAN, reason_vi=reason_vi)


def evaluate(action: ProposedAction) -> PolicyVerdict | None:
    if action.action != "DOI_CHE_DO":
        return None
    if len(strip_invisible(str(action.payload.get("reason", ""))).strip()) < MIN_REASON_CHARS:
        return _block("Đổi chế độ vận hành phải ghi lý do (ít nhất 3 ký tự)")
    direction = action.payload.get("direction")
    if direction not in {"ha", "nang", "giu"}:
        return _block("Hướng đổi chế độ không hợp lệ")
    if action.actor_kind == ActorKind.HUMAN:
        roles = {"ha": LOWER_ROLES, "nang": RAISE_ROLES, "giu": _STAY_ROLES}[direction]
        if action.actor_role in roles:
            return PolicyVerdict(
                rule_id=RULE_ID, verdict=Verdict.CHO_PHEP, reason_vi="Người có thẩm quyền đổi chế độ"
            )
        if direction == "nang":
            return _block("Chỉ chỉ huy hoặc quản trị được nâng chế độ vận hành")
        return _block("Chỉ cán bộ trực, chỉ huy hoặc quản trị được đổi chế độ vận hành")
    if action.actor_kind == ActorKind.SYSTEM and action.actor_id == MONITOR_ID:
        if direction == "nang":
            return _block("Chỉ chỉ huy hoặc quản trị được nâng chế độ vận hành; bộ theo dõi chỉ được hạ")
        return PolicyVerdict(
            rule_id=RULE_ID, verdict=Verdict.CHO_PHEP, reason_vi="Bộ theo dõi kết nối hạ chế độ"
        )
    return _block("Chỉ người có thẩm quyền hoặc bộ theo dõi kết nối được đổi chế độ vận hành")
