"""POL-010 — Chỉ đưa vào phương án điều động sự vụ đã qua bước kiểm chứng (F18 T035, AC-F18-12).

Câu luật: ở bước đề xuất (``GIAO_NHIEM_VU`` với ``stage == "de_xuat"``), sự vụ có ``verified`` đúng bằng ``True`` (đã có
điểm tin cậy và sổ bằng chứng, kể cả kết quả "chưa xác minh") thì ``CHO_PHEP``; còn lại ``CHAN``. Sự vụ bị chặn vẫn ở
hàng đợi: cổng không xếp mức, không loại sự vụ (AG2).

Căn cứ: bộ giải chỉ nên nhận sự vụ đã được gộp trùng và đối chiếu bằng chứng; sự vụ nạp lại từ kho mà thiếu sổ bằng
chứng có thể là bản trùng hoặc tin chưa kiểm, đưa vào sẽ chiếm đội của ca thật.
"""

from cuunan.domain.enums import Verdict
from cuunan.domain.models import PolicyVerdict, ProposedAction

RULE_ID = "POL-010"


def evaluate(action: ProposedAction) -> PolicyVerdict | None:
    if action.action != "GIAO_NHIEM_VU" or action.payload.get("stage") != "de_xuat":
        return None
    if action.payload.get("verified") is True:
        return PolicyVerdict(
            rule_id=RULE_ID,
            verdict=Verdict.CHO_PHEP,
            reason_vi="Sự vụ đã qua bước kiểm chứng",
            reason_code="DISPATCH_INCIDENT_VERIFIED",
        )
    return PolicyVerdict(
        rule_id=RULE_ID,
        verdict=Verdict.CHAN,
        reason_vi="Sự vụ chưa qua bước kiểm chứng, chưa đưa vào phương án điều động",
        reason_code="DISPATCH_INCIDENT_UNVERIFIED",
    )
