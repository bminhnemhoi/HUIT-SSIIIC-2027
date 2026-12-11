"""POL-TBD-RESUME — Bật lại tự động hóa chỉ do người chỉ huy, kèm lý do (F13 US6, AC-F13-23).

Mã luật TẠM: F18 chưa cấp số POL cho luật này (``docs/POLICY.md``, sổ đăng ký). Khi F18 cấp mã thì đổi ``RULE_ID``,
tên tệp và dòng trong sổ cùng lúc. Bên gọi đặt lý do vào ``payload["reason"]``.
Dừng tự động hóa là hướng an toàn nên KHÔNG qua luật này: vai được dừng nằm ở ``auth.permissions`` (``automation.stop``).
"""

from cuunan.domain.enums import ActorKind, Role, Verdict
from cuunan.domain.models import PolicyVerdict, ProposedAction
from cuunan.nlp.normalize import strip_invisible

RULE_ID = "POL-TBD-RESUME"
NOT_ALLOWED_VI = "Chỉ người chỉ huy được bật lại tự động hóa"


def evaluate(action: ProposedAction) -> PolicyVerdict | None:
    if action.action != "BAT_LAI_TU_DONG_HOA":
        return None
    if action.actor_kind != ActorKind.HUMAN or action.actor_role != Role.CHI_HUY:
        return PolicyVerdict(rule_id=RULE_ID, verdict=Verdict.CHAN, reason_vi=NOT_ALLOWED_VI)
    if not strip_invisible(str(action.payload.get("reason") or "")).strip():
        return PolicyVerdict(
            rule_id=RULE_ID, verdict=Verdict.CHAN, reason_vi="Bật lại tự động hóa phải ghi lý do"
        )
    return PolicyVerdict(
        rule_id=RULE_ID,
        verdict=Verdict.CHO_PHEP,
        reason_vi="Người chỉ huy bật lại tự động hóa, có ghi nhật ký",
    )
