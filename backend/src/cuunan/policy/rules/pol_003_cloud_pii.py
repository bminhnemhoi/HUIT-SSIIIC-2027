"""POL-003 — Không gửi SĐT/email chưa che, và không gửi ảnh, tới LLM đám mây (bất biến 6).

Ảnh người dân gửi (F21, FR-013) chỉ được mô tả bằng mô hình trên chính máy này: đề nghị gọi mô hình đặt ở nước ngoài mà
mang ảnh (danh sách ``images``, mã ảnh ``image_ids``, hay ảnh nhúng ``data:image/`` trong văn bản) luôn bị chặn, kể cả
khi chữ đã che. Ảnh có thể lộ mặt người, biển số nhà, số điện thoại viết trên tường mà bộ che chữ không thấy.

Căn cứ: Luật Bảo vệ dữ liệu cá nhân 91/2025/QH15; NĐ 356/2025 (chuyển dữ liệu ra nước ngoài).
"""

import re

from cuunan.domain.enums import Verdict
from cuunan.domain.models import PolicyVerdict, ProposedAction
from cuunan.nlp.normalize import LANDLINE, PHONE, strip_invisible

RULE_ID = "POL-003"
_EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")
# Lưới cuối, rộng hơn mẫu của cổng tiếp nhận: chuỗi mở đầu như một SĐT ("0", "84", "+84", "0084", có thể trong ngoặc)
# còn ít nhất 9 chữ số khi bỏ các dấu ngăn ngắn giữa chúng ("0900/000/127", "(0257) 3823 456"). Ngày giờ kiểu
# "05/11/2025 09:30" cũng bị chặn: chặn nhầm chỉ làm tin đó đi bằng bộ quy tắc, còn lọt thì SĐT ra nước ngoài.
# Tọa độ ("12.8896, 109.2570") không mở đầu bằng 0 hay 84 nên không bị chặn.
_DIGIT_RUN = re.compile(r"(?<![\w.])\(?(?:\+|00)?(?:84|0)(?:[^\w\n]{0,3}\d){8}")
_INLINE_IMAGE = re.compile(r"data:image/", re.IGNORECASE)
_IMAGE_KEYS = ("images", "image_ids")


def _has_contact(text: str) -> bool:
    return any(rx.search(text) for rx in (PHONE, LANDLINE, _DIGIT_RUN, _EMAIL))


def evaluate(action: ProposedAction) -> PolicyVerdict | None:
    if action.action != "GOI_LLM_DAM_MAY":
        return None
    # "0900\u200b000123", "0900\ufe0f000123", "0900\u2800000123" vẫn là SĐT
    text = strip_invisible(str(action.payload.get("text", "")))
    if any(action.payload.get(k) for k in _IMAGE_KEYS) or _INLINE_IMAGE.search(text):
        return PolicyVerdict(
            rule_id=RULE_ID,
            verdict=Verdict.CHAN,
            reason_vi="Đề nghị gửi ảnh tới LLM đám mây: ảnh chỉ được mô tả bằng mô hình trên máy này",
        )
    if _has_contact(text):
        return PolicyVerdict(
            rule_id=RULE_ID, verdict=Verdict.CHAN, reason_vi="Nội dung gửi LLM đám mây còn SĐT/email chưa che"
        )
    return PolicyVerdict(
        rule_id=RULE_ID, verdict=Verdict.CHO_PHEP, reason_vi="Đã che PII trước khi gọi LLM đám mây"
    )
