"""POL-008 — Xác nhận chỉ khi gọi lại thành công (F18 T015, AC-F18-05).

Câu luật: khi có đề nghị đặt sự vụ sang ``CONFIRMED`` mà chưa có bằng chứng gọi lại xác nhận thành công thì ``CHAN``, kể
cả khi điểm tin cậy đã cao; có bằng chứng thì ``CHO_PHEP``.

Căn cứ: bất biến I2 của hiến pháp. "Đã xác minh" là lời khẳng định của con người sau khi nói chuyện với người dân; điểm
tin cậy do máy tính chỉ là ước lượng. Máy trạng thái cũng kiểm I2; luật này đưa cùng điều kiện lên cổng để lần đề nghị
sai có mã luật riêng và một bản ghi ``POLICY:CHAN``.
"""

from cuunan.domain.enums import Verdict
from cuunan.domain.models import PolicyVerdict, ProposedAction

RULE_ID = "POL-008"


def evaluate(action: ProposedAction) -> PolicyVerdict | None:
    if action.action != "DAT_TRANG_THAI" or action.payload.get("to") != "CONFIRMED":
        return None
    if action.payload.get("has_successful_callback") is True:  # chỉ đúng True, không nhận "true" hay 1
        return PolicyVerdict(
            rule_id=RULE_ID,
            verdict=Verdict.CHO_PHEP,
            reason_vi="Đã có gọi lại xác nhận",
            reason_code="CALLBACK_CONFIRMED",
        )
    return PolicyVerdict(
        rule_id=RULE_ID,
        verdict=Verdict.CHAN,
        reason_vi="Chỉ gọi lại xác nhận thành công mới được đặt đã xác minh",
        reason_code="CALLBACK_REQUIRED",
    )
