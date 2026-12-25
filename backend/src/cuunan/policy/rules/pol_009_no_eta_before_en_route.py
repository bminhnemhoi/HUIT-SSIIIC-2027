"""POL-009 — Không hứa giờ đến trước khi đội lên đường (F18 T023, AC-F18-09; F16 AC-F16-02).

Câu luật: khi tin gửi người dân có khe giờ đến (``eta``) mà sự vụ chưa ở ``EN_ROUTE`` thì ``CHAN``; ở ``EN_ROUTE`` thì
``CHO_PHEP`` (giờ đến là ước lượng). Tin không có giờ đến thì luật không áp dụng.

Căn cứ: hứa giờ đến khi đội còn chưa nhận nhiệm vụ làm người dân bỏ chỗ trú hoặc mất niềm tin. Trạng thái không rõ
được coi là chưa lên đường.
"""

from cuunan.domain.enums import Verdict
from cuunan.domain.models import PolicyVerdict, ProposedAction

RULE_ID = "POL-009"


def evaluate(action: ProposedAction) -> PolicyVerdict | None:
    if action.action != "GUI_TIN_DAN" or "eta" not in (action.payload.get("slots") or ()):
        return None
    if action.payload.get("incident_state") == "EN_ROUTE":
        return PolicyVerdict(
            rule_id=RULE_ID,
            verdict=Verdict.CHO_PHEP,
            reason_vi="Đội đã lên đường, giờ đến là ước lượng",
            reason_code="ETA_EN_ROUTE",
        )
    return PolicyVerdict(
        rule_id=RULE_ID,
        verdict=Verdict.CHAN,
        reason_vi="Không hứa giờ đến khi đội chưa lên đường",
        reason_code="ETA_BEFORE_EN_ROUTE",
    )
