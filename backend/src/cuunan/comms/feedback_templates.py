"""Mẫu ứng viên F16 GĐ1. Bên gọi phải qua cổng chính sách trước khi xếp tin."""

from __future__ import annotations

import re
from typing import TYPE_CHECKING

from cuunan.comms.templates import FOOTER, TemplateError

if TYPE_CHECKING:
    from cuunan.domain.enums import Channel
from cuunan.domain.enums import IncidentState
from cuunan.domain.models import CitizenMessage

TICKET_CODE = re.compile(r"[ABCDEFGHJKLMNPQRSTUVWXYZ23456789]{6}")
# Tin hỏi chọn mã liệt kê tối đa từng này mã, để bản SMS vừa 160 ký tự (AC-F16-18). Người báo vẫn trả lời được mọi mã
# đang mở của số mình; bộ định tuyến nhận cả mã không có trong danh sách.
MAX_CHOICE_CODES = 5

_STATUS_COPY = {
    "DA_GIAO_DOI": "Mã {ticket}: đã phân công đội cứu hộ. Hệ thống sẽ nhắn khi đội lên đường. Ở nơi cao, giữ pin điện thoại.",
    "DA_XAC_MINH": "Mã {ticket}: cán bộ xã đã xác minh yêu cầu.",
    "PHAN_CONG_LAI": "Mã {ticket}: đang phân công lại đội cứu hộ. Hệ thống sẽ nhắn khi có cập nhật.",
}


def render_feedback(
    template_id: str,
    *,
    ticket: str,
    channel: Channel,
    contact_ref: str | None,
    state: IncidentState | None = None,
    eta_minutes: int | None = None,
    ticket_codes: tuple[str, ...] = (),
) -> CitizenMessage:
    if not TICKET_CODE.fullmatch(ticket):
        raise TemplateError("mã phiếu không hợp lệ")
    if template_id != "DOI_DANG_DEN_ETA" and eta_minutes is not None:
        raise TemplateError("mẫu không có khe giờ đến")
    if template_id != "CHON_MA" and ticket_codes:
        raise TemplateError("mẫu không có khe danh sách mã phiếu")
    if template_id == "DOI_DANG_DEN_ETA":
        if state != IncidentState.EN_ROUTE or type(eta_minutes) is not int or eta_minutes < 1:
            raise TemplateError("giờ đến ước lượng chỉ dùng khi đội đã lên đường")
        body = f"Mã {ticket}: đội cứu hộ đang trên đường tới, ước lượng còn {eta_minutes} phút."
    elif template_id == "CHON_MA":
        if len(set(ticket_codes)) < 2 or ticket not in ticket_codes:
            raise TemplateError("cần ít nhất hai mã phiếu khác nhau")
        if len(ticket_codes) > MAX_CHOICE_CODES:
            raise TemplateError(f"tin hỏi chọn mã liệt kê tối đa {MAX_CHOICE_CODES} mã phiếu")
        if any(not TICKET_CODE.fullmatch(code) for code in ticket_codes):
            raise TemplateError("mã phiếu không hợp lệ")
        body = f"Bạn muốn trả lời cho yêu cầu nào? Nhắn lại một mã: {', '.join(ticket_codes)}."
    elif template_id in _STATUS_COPY:
        body = _STATUS_COPY[template_id].format(ticket=ticket)
    else:
        raise TemplateError(f"mẫu phản hồi {template_id} không tồn tại")
    return CitizenMessage(
        ticket_code=ticket,
        contact_ref=contact_ref,
        channel=channel,
        template_id=template_id,
        body_vi=f"{body}\n{FOOTER}",
    )
