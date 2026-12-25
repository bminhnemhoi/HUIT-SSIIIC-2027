"""Khi nào câu hướng dẫn trong lúc chờ ("lên chỗ cao nhất an toàn", mẫu ``HUONG_DAN_CHO``) hợp với sự vụ (F16 US6).

Vai A chốt ngày 24/12/2026: chỉ gửi khi có luật ngập hay mắc kẹt. Sạt lở thì lời khuyên này đưa người ta lên sườn đang
trượt, cấp cứu thì không giúp gì. Có ngập mà kèm bất kỳ dấu hiệu sạt lở nào cũng không gửi. Ngập kèm cấp cứu vẫn gửi: nước
là mối nguy đang tới. Tin chỉ nói thẳng có người nguy hiểm tính mạng (``R_TINH_MANG_NOI_THANG``) thì chưa biết là nước, đất
hay bệnh, nên một mình luật đó cũng không gửi.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from cuunan.domain.enums import Hazard

if TYPE_CHECKING:
    from cuunan.domain.models import Incident

# Kê tên từng luật: luật tính mạng thêm sau này không tự kéo theo lời khuyên lên cao.
HIGH_GROUND_RULES = frozenset(
    {
        "R_TINH_MANG_MAC_KET_NUOC_LEN",
        "R_TINH_MANG_TRE_SO_SINH_NUOC",
        "R_TINH_MANG_KHONG_TU_DI_CHUYEN",
        "R_TINH_MANG_NGUOI_GIA_NUOC_LEN",
        "R_TINH_MANG_MAT_LIEN_LAC_VUNG_NGAP",
    }
)


def advise_high_ground(inc: Incident) -> bool:
    if inc.triage is None or HIGH_GROUND_RULES.isdisjoint(inc.triage.rule_hits):
        return False
    return Hazard.SAT_LO not in inc.hazards and not any(r.landslide_signs for r in inc.requests)
