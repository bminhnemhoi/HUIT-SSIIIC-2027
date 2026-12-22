"""POL-013 — Quyền đổi chế độ vận hành theo hướng đổi (F19, ``specs/019-operating-modes/data-model.md`` mục 4).

Hạ chế độ (ONLINE → DEGRADED → OFFLINE) là hướng an toàn: cán bộ trực, chỉ huy, quản trị và bộ theo dõi kết nối đều làm
được. Nâng chế độ mở thêm đường ra ngoài máy nên chỉ chỉ huy hoặc quản trị. Giữ nguyên chế độ thì ai có vai trong bàn
trực cũng được (không đổi gì). Đội trưởng, người không có vai, mô hình và hệ thống khác không đổi được chế độ. Lý do
ngắn hơn 3 ký tự sau khi bỏ khoảng trắng và ký tự vô hình (như POL-001) bị chặn với mọi tác nhân. Dòng ``drill-script`` là GĐ2+ (cần ``run_mode`` của F35)
nên chưa có ở đây: tới lúc đó ``drill-script`` vẫn bị chặn như hệ thống khác.
"""

from cuunan.config import OperatingMode
from cuunan.domain.enums import ActorKind, Role, Verdict
from cuunan.domain.models import PolicyVerdict, ProposedAction
from cuunan.nlp.normalize import strip_invisible

RULE_ID = "POL-013"
MIN_REASON_CHARS = 3
MONITOR_ID = "mode-monitor"
LOWER_ROLES = frozenset({Role.TRUC_XA, Role.CHI_HUY, Role.QUAN_TRI})
RAISE_ROLES = frozenset({Role.CHI_HUY, Role.QUAN_TRI})
_STAY_ROLES = LOWER_ROLES
# Hạng của chế độ; cùng thứ hạng với ``cuunan.modes.direction_of`` (luật không nhập từ ``cuunan.modes`` vì gói đó nhập
# lại chính sách). Một kiểm thử so hai nơi trên mọi cặp chế độ.
_RANK = {OperatingMode.OFFLINE: 0, OperatingMode.DEGRADED: 1, OperatingMode.ONLINE: 2}


def _block(reason_vi: str, *, reason_code: str) -> PolicyVerdict:
    return PolicyVerdict(rule_id=RULE_ID, verdict=Verdict.CHAN, reason_vi=reason_vi, reason_code=reason_code)


def _actual_direction(payload: dict[str, object]) -> str | None:
    """Hướng thật tính từ ``from_mode`` và ``to_mode``; ``None`` khi thiếu hoặc không phải chế độ vận hành."""
    try:
        a, b = OperatingMode(payload.get("from_mode")), OperatingMode(payload.get("to_mode"))
    except (ValueError, TypeError):
        return None
    return "giu" if _RANK[a] == _RANK[b] else ("ha" if _RANK[b] < _RANK[a] else "nang")


def evaluate(action: ProposedAction) -> PolicyVerdict | None:
    if action.action != "DOI_CHE_DO":
        return None
    if len(strip_invisible(str(action.payload.get("reason", ""))).strip()) < MIN_REASON_CHARS:
        return _block(
            "Đổi chế độ vận hành phải ghi lý do (ít nhất 3 ký tự)", reason_code="MODE_REASON_MISSING"
        )
    direction = action.payload.get("direction")
    if direction not in {"ha", "nang", "giu"}:
        return _block("Hướng đổi chế độ không hợp lệ", reason_code="MODE_DIRECTION_INVALID")
    # Quyền theo hướng nên hướng không được tin từ người gọi: tính lại từ hai chế độ, lệch hoặc thiếu thì chặn.
    actual = _actual_direction(action.payload)
    if actual is None:
        return _block(
            "Thiếu chế độ đi hoặc chế độ đến, hoặc không phải chế độ vận hành",
            reason_code="MODE_ENDPOINTS_INVALID",
        )
    if actual != direction:
        return _block(
            "Hướng đổi không khớp với chế độ đi và chế độ đến", reason_code="MODE_DIRECTION_MISMATCH"
        )
    if action.actor_kind == ActorKind.HUMAN:
        roles = {"ha": LOWER_ROLES, "nang": RAISE_ROLES, "giu": _STAY_ROLES}[direction]
        if action.actor_role in roles:
            return PolicyVerdict(
                rule_id=RULE_ID,
                verdict=Verdict.CHO_PHEP,
                reason_vi="Người có thẩm quyền đổi chế độ",
                reason_code="MODE_CHANGE_BY_AUTHORITY",
            )
        if direction == "nang":
            return _block(
                "Chỉ chỉ huy hoặc quản trị được nâng chế độ vận hành", reason_code="MODE_RAISE_ROLE_DENIED"
            )
        return _block(
            "Chỉ cán bộ trực, chỉ huy hoặc quản trị được đổi chế độ vận hành",
            reason_code="MODE_CHANGE_ROLE_DENIED",
        )
    if action.actor_kind == ActorKind.SYSTEM and action.actor_id == MONITOR_ID:
        if direction == "nang":
            return _block(
                "Chỉ chỉ huy hoặc quản trị được nâng chế độ vận hành; bộ theo dõi chỉ được hạ",
                reason_code="MODE_RAISE_BY_MONITOR_DENIED",
            )
        return PolicyVerdict(
            rule_id=RULE_ID,
            verdict=Verdict.CHO_PHEP,
            reason_vi="Bộ theo dõi kết nối hạ chế độ",
            reason_code="MODE_LOWER_BY_MONITOR",
        )
    return _block(
        "Chỉ người có thẩm quyền hoặc bộ theo dõi kết nối được đổi chế độ vận hành",
        reason_code="MODE_CHANGE_ACTOR_DENIED",
    )
