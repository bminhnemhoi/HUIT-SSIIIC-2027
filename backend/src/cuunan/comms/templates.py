"""Kho mẫu tin ĐÃ DUYỆT gửi người dân (POL-002). LLM không soạn tin tự do cho người dân.

Mỗi mẫu có khe ``{...}`` cố định; ``render`` từ chối khe lạ hoặc thiếu. Mọi tin đều kết thúc
bằng dòng ghi rõ là tin tự động (Luật AI 134/2025: minh bạch nội dung do máy tạo).
"""

from __future__ import annotations

import string

from cuunan.domain.enums import Channel
from cuunan.domain.models import CitizenMessage

FOOTER = "(Tin tự động từ hệ thống hỗ trợ cứu nạn [Tên dự án]. Khẩn cấp gọi 112.)"

APPROVED_TEMPLATES: dict[str, str] = {
    # F05 T009 (AC-F05-01): người dân không được đọc tin này như lời hứa cứu hộ.
    "TIEP_NHAN": "Đã ghi nhận, chưa phải xác nhận cứu hộ. Mã theo dõi: {ticket}. Giữ máy, cán bộ xã có thể gọi lại.",
    "HOI_VI_TRI": "Mã {ticket}: chưa xác định được vị trí. Vui lòng nhắn thôn/xóm, tên xã và một mốc gần nhà, hoặc gửi ghim vị trí.",
    # Không hứa giờ đến lúc mới giao đội (F16 Clarifications, F18 POL-009): giờ đến chỉ có sau khi đội lên đường.
    "DA_GIAO_DOI": "Mã {ticket}: đã phân công đội cứu hộ. Hệ thống sẽ nhắn khi đội lên đường. Ở nơi cao, giữ pin điện thoại.",
    "DOI_DANG_DEN": "Mã {ticket}: đội cứu hộ đang trên đường tới. Nếu tình hình thay đổi, nhắn lại ngay.",
    "XAC_NHAN_AN_TOAN": "Mã {ticket}: đã ghi nhận bạn an toàn. Cảm ơn bạn đã báo lại.",
    "CON_NGUY_HIEM": "Mã {ticket}: hệ thống chưa nhận cập nhật mới. Nếu vẫn còn nguy hiểm, trả lời CON để được ưu tiên lại.",
}


# F16 (data-model.md mục 4): câu trả về trên trang tra cứu sau khi người báo bấm "Tôi đã an toàn" hoặc "Tôi vẫn còn nguy
# hiểm". Hiện ngay trên trang, không gửi qua kênh, nên không có dòng tin tự động; cùng quy trình duyệt với mẫu ở trên.
REPLY_ACK: dict[str, str] = {
    "DA_GHI_AN_TOAN": "Đã ghi nhận bạn an toàn. Cảm ơn bạn đã báo lại.",
    "DA_DUA_LAI_HANG_DOI": (
        "Đã ghi nhận bạn vẫn còn nguy hiểm. Yêu cầu đã được đưa lại vào hàng chờ cứu hộ. Khẩn cấp gọi 112."
    ),
    "SE_GOI_LAI": "Cảm ơn, cán bộ xã sẽ gọi lại để xác nhận.",
    "DANG_XU_LY": "Đã ghi nhận. Cán bộ xã đang xử lý yêu cầu của bạn. Khẩn cấp gọi 112.",
    "DA_AN_TOAN_TRUOC": "Đã ghi nhận bạn an toàn trước đó.",
}


class TemplateError(ValueError):
    pass


def render(
    template_id: str, *, ticket: str, channel: Channel, contact_ref: str | None, **slots: object
) -> CitizenMessage:
    if template_id not in APPROVED_TEMPLATES:
        raise TemplateError(f"mẫu {template_id} chưa được duyệt")
    tpl = APPROVED_TEMPLATES[template_id]
    needed = {f for _, f, _, _ in string.Formatter().parse(tpl) if f}
    given = {"ticket", *slots}
    if needed != given:
        raise TemplateError(f"khe không khớp mẫu {template_id}: cần {sorted(needed)}, có {sorted(given)}")
    body = tpl.format(ticket=ticket, **slots) + "\n" + FOOTER
    return CitizenMessage(
        ticket_code=ticket, contact_ref=contact_ref, channel=channel, template_id=template_id, body_vi=body
    )
