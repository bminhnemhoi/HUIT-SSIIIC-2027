"""POL-003 — Không gửi SĐT/email/tên người chưa che, và không gửi ảnh, tới LLM đám mây (bất biến 6).

Ảnh người dân gửi (F21, FR-013) chỉ được mô tả bằng mô hình trên chính máy này: đề nghị gọi mô hình đặt ở nước ngoài mà
mang ảnh (danh sách ``images``, mã ảnh ``image_ids``, hay ảnh nhúng ``data:image/`` trong văn bản) luôn bị chặn, kể cả
khi chữ đã che. Ảnh có thể lộ mặt người, biển số nhà, số điện thoại viết trên tường mà bộ che chữ không thấy.

Số điện thoại gồm cả số nước ngoài viết với "+" hay "00" (F43 AC-F43-17), xem ``foreign_phones``.

Tên người (F18 T038, AC-F18-16): "bà Lan", "bà lan", "Nguyễn Văn An" chưa che thì chặn, cùng bộ nhận tên với POL-007; thêm
các tên nhận ra nhờ khung câu ("em tên Tuấn", "c.Hoa", "cậu Minh", "bác sĩ Ngân", "Trần Quốc Tuấn"), tên sau chức danh ("trưởng thôn Nguyễn
Tấn Đạt") và tên không có dấu hiệu nào quanh nó ("Nguyễn Lan", "cứu nguyễn lan với", tin viết hoa cả câu; F07 T051), xem
``framed_name_spans``.
Bên gọi che bằng ``mask_for_external`` trước khi hỏi luật; luật là lớp chặn khi bên gọi quên che hoặc che sót.

Căn cứ: Luật Bảo vệ dữ liệu cá nhân 91/2025/QH15; NĐ 356/2025 (chuyển dữ liệu ra nước ngoài).
"""

import re

from cuunan.domain.enums import Verdict
from cuunan.domain.models import PolicyVerdict, ProposedAction
from cuunan.nlp.normalize import strip_invisible
from cuunan.policy.pii_patterns import framed_name_spans, has_person_name, has_phone_or_email

RULE_ID = "POL-003"
_INLINE_IMAGE = re.compile(r"data:image/", re.IGNORECASE)
_IMAGE_KEYS = ("images", "image_ids")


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
            reason_code="CLOUD_IMAGE_DENIED",
        )
    if has_phone_or_email(text):
        return PolicyVerdict(
            rule_id=RULE_ID,
            verdict=Verdict.CHAN,
            reason_vi="Nội dung gửi LLM đám mây còn SĐT/email chưa che",
            reason_code="CLOUD_PII_UNMASKED",
        )
    if has_person_name(text) or framed_name_spans(text):
        return PolicyVerdict(
            rule_id=RULE_ID,
            verdict=Verdict.CHAN,
            reason_vi="Nội dung gửi LLM đám mây còn dáng tên người chưa che",
            reason_code="CLOUD_PERSON_NAME",
        )
    return PolicyVerdict(
        rule_id=RULE_ID,
        verdict=Verdict.CHO_PHEP,
        reason_vi="Đã che PII trước khi gọi LLM đám mây",
        reason_code="CLOUD_PII_MASKED",
    )
