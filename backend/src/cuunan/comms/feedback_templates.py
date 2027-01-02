"""Tin trạng thái F16 GĐ1 có khe ngoài mã phiếu. Câu chữ nằm trong bộ mẫu; bên gọi phải qua cổng chính sách."""

from __future__ import annotations

import re
from typing import TYPE_CHECKING

from cuunan.comms.templates import MAX_CHOICE_CODES, TemplateError, render
from cuunan.domain.enums import IncidentState

if TYPE_CHECKING:
    from cuunan.domain.enums import Channel
    from cuunan.domain.models import CitizenMessage

TICKET_CODE = re.compile(r"[ABCDEFGHJKLMNPQRSTUVWXYZ23456789]{6}")

_TICKET_ONLY = frozenset({"DA_GIAO_DOI", "DA_XAC_MINH", "PHAN_CONG_LAI"})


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
        return render(template_id, ticket=ticket, channel=channel, contact_ref=contact_ref, eta=eta_minutes)
    if template_id == "CHON_MA":
        if len(set(ticket_codes)) < 2 or ticket not in ticket_codes:
            raise TemplateError("cần ít nhất hai mã phiếu khác nhau")
        if len(ticket_codes) > MAX_CHOICE_CODES:
            raise TemplateError(f"tin hỏi chọn mã liệt kê tối đa {MAX_CHOICE_CODES} mã phiếu")
        if any(not TICKET_CODE.fullmatch(code) for code in ticket_codes):
            raise TemplateError("mã phiếu không hợp lệ")
        codes = ", ".join(ticket_codes)
        return render(template_id, ticket=ticket, channel=channel, contact_ref=contact_ref, codes=codes)
    if template_id in _TICKET_ONLY:
        return render(template_id, ticket=ticket, channel=channel, contact_ref=contact_ref)
    raise TemplateError(f"mẫu phản hồi {template_id} không tồn tại")


__all__ = ["MAX_CHOICE_CODES", "TICKET_CODE", "render_feedback"]
