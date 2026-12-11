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
    "DA_GIAO_DOI": "Mã {ticket}: đội cứu hộ đã được phân công, dự kiến tới trong khoảng {eta} phút. Ở nơi cao, giữ pin điện thoại.",
    "DOI_DANG_DEN": "Mã {ticket}: đội cứu hộ đang trên đường tới. Nếu tình hình thay đổi, nhắn lại ngay.",
    "XAC_NHAN_AN_TOAN": "Mã {ticket}: đã ghi nhận bạn an toàn. Cảm ơn bạn đã báo lại.",
    "CON_NGUY_HIEM": "Mã {ticket}: hệ thống chưa nhận cập nhật mới. Nếu vẫn còn nguy hiểm, trả lời CON để được ưu tiên lại.",
}

# Mẫu mới do F05 viết, CHỜ Vai A và F16 duyệt câu chữ (rà soát vòng 7, phát hiện 7). Không nằm trong
# APPROVED_TEMPLATES nên ``render`` và POL-002 đều từ chối: cổng kênh ghi MSG:REPLY_SKIPPED thay vì gửi. Duyệt xong thì
# chuyển dòng sang APPROVED_TEMPLATES (và bản SMS sang SMS_TEMPLATES).
PENDING_TEMPLATES: dict[str, str] = {
    # F05 T032 (AC-F05-15): tin thoại khi kênh thoại chưa được duyệt.
    "XIN_NHAN_CHU": "Mã {ticket}: hệ thống chưa nghe được tin thoại, vui lòng nhắn chữ: thôn/xóm, tên xã và số người cần giúp.",
    # F05 Q1: Zalo Bot không giao nội dung tin của tài khoản được bảo vệ (message.unsupported.received)
    "KHONG_DOC_DUOC": "Mã {ticket}: hệ thống chưa đọc được nội dung tin. Nếu nguy hiểm, gọi ngay 112 hoặc nhờ người bên cạnh nhắn chữ: thôn/xóm, tên xã và số người cần giúp.",
}

# Bản SMS viết sẵn, không dấu, có mã phiếu và "112", tối đa 160 ký tự (F16 research R-06, AC-F16-18). Không sinh tự động
# bằng cách bỏ dấu hay cắt câu: thiếu bản SMS thì không gửi SMS mẫu đó. Chuyển vào MessageTemplate khi F16 GĐ1 có.
SMS_TEMPLATES: dict[str, str] = {
    "TIEP_NHAN": (
        "Da ghi nhan, chua phai xac nhan cuu ho. Ma theo doi: {ticket}. Can bo xa co the goi lai. "
        "Tin tu dong. Khan cap goi 112."
    ),
}

# Bản SMS của mẫu chờ duyệt (xem PENDING_TEMPLATES).
PENDING_SMS_TEMPLATES: dict[str, str] = {
    "XIN_NHAN_CHU": (
        "Ma {ticket}: chua nghe duoc tin thoai, vui long nhan chu: thon/xom, ten xa, so nguoi can giup. "
        "Tin tu dong. Khan cap goi 112."
    ),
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


def render_sms(template_id: str, *, ticket: str, **slots: object) -> str:
    """Bản SMS của một mẫu đã duyệt; không có bản SMS thì ném ``TemplateError`` (không tự bỏ dấu hay cắt câu)."""
    if template_id not in APPROVED_TEMPLATES or template_id not in SMS_TEMPLATES:
        raise TemplateError(f"mẫu {template_id} chưa có bản SMS đã duyệt")
    tpl = SMS_TEMPLATES[template_id]
    needed = {f for _, f, _, _ in string.Formatter().parse(tpl) if f}
    if needed != {"ticket", *slots}:
        raise TemplateError(f"khe không khớp bản SMS {template_id}")
    return tpl.format(ticket=ticket, **slots)
