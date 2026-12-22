"""Kho mẫu tin ĐÃ DUYỆT gửi người dân (POL-002). LLM không soạn tin tự do cho người dân.

Mỗi mẫu có khe ``{...}`` cố định; ``render`` từ chối khe lạ hoặc thiếu. Mọi tin đều kết thúc
bằng dòng ghi rõ là tin tự động (Luật AI 134/2025: minh bạch nội dung do máy tạo).
"""

from __future__ import annotations

import string
from dataclasses import dataclass
from typing import TYPE_CHECKING

from cuunan.domain.enums import Channel
from cuunan.domain.models import CitizenMessage
from cuunan.geo.ascii_fold import ascii_fold

if TYPE_CHECKING:
    from cuunan.checkin.models import CheckInMessage

FOOTER = "(Tin tự động từ hệ thống hỗ trợ cứu nạn Kairos. Khẩn cấp gọi 112.)"  # tên Vai A chốt 22/12/2026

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


# ------------------------------------------------------------------ F16 US5: bản SMS (AC-F16-18, data-model.md mục 2.4)
SMS_MAX = 160
# Dòng tin tự động ngắn cho SMS; cùng câu với dòng của tin điểm danh mà Vai A đã duyệt ngày 19/12/2026.
SMS_FOOTER = "Tin tu dong. Khan cap goi 112."


def sms_text(msg: CitizenMessage) -> str:
    """Bản SMS của một tin đã điền khe: đúng câu đã duyệt, bỏ dấu, một dòng, thay dòng tin tự động bằng ``SMS_FOOTER``.

    Bộ nối SMS gửi bản này, không gửi câu có dấu. Bản quá ``SMS_MAX`` ký tự hay còn ký tự ngoài ASCII in được thì
    ``TemplateError`` (``tests/test_templates.py`` giữ mọi mẫu trong giới hạn với khe dài nhất).
    """
    body = msg.body_vi.removesuffix(FOOTER).strip()
    text = " ".join(f"{ascii_fold(body)} {SMS_FOOTER}".split())
    if len(text) > SMS_MAX or not text.isascii() or not text.isprintable():
        raise TemplateError(f"bản SMS của mẫu {msg.template_id} quá {SMS_MAX} ký tự hoặc còn ký tự lạ")
    return text


# ------------------------------------------------------------------ F32: tin điểm danh an toàn (data-model.md mục 5)
# Loại sự kiện đã duyệt cho khe ``su_kien`` (AC-F32-10): mã → chữ trong tin. Bản SMS bỏ dấu.
CHECKIN_EVENTS: dict[str, str] = {
    "mua_lu": "mưa lũ",
    "bao": "bão",
    "sat_lo": "sạt lở",
    "trieu_cuong": "triều cường",
    "ngap": "ngập",
}
CHECKIN_SMS_FOOTER = SMS_FOOTER


@dataclass(frozen=True, slots=True)
class CheckInTemplate:
    """Mẫu tin điểm danh hai dạng. ``approved_by`` rỗng thì POL-002 trả "hỏi người": đợt không gửi được (AC-F32-10)."""

    template_id: str
    version: str
    body_vi: str
    sms: str
    approved_by: str | None = None
    approved_at: str | None = None


# Câu chữ ở data-model.md mục 5. Vai A duyệt nguyên văn ngày 19/12/2026 cùng ngưỡng và từ khóa trả lời (research.md Q2,
# Q3). Đổi câu chữ thì nâng ``version`` và để trống người duyệt cho tới khi Vai A duyệt lại: POL-002 so cả phiên bản.
CHECKIN_TEMPLATES: dict[str, CheckInTemplate] = {
    "DIEM_DANH": CheckInTemplate(
        template_id="DIEM_DANH",
        version="2026.12.18.1",
        body_vi=(
            "{xa} đang điểm danh an toàn vì {su_kien}. Trả lời 1 nếu Ổn, 2 nếu Cần giúp, 3 nếu Đã sơ tán. "
            "Hạn trả lời: trong {han} phút."
        ),
        sms=(
            "{xa} diem danh an toan vi {su_kien}. Tra loi 1=On, 2=Can giup, 3=Da so tan. Han {han} phut. "
            + CHECKIN_SMS_FOOTER
        ),
        approved_by="vai_a",
        approved_at="2026-12-19",
    ),
}


def render_checkin(
    tpl: CheckInTemplate,
    *,
    round_id: str,
    contact_ref: str,
    channel: Channel,
    commune_name: str,
    event_kind: str,
    deadline_minutes: int,
) -> CheckInMessage:
    """Điền khe của mẫu điểm danh: tên xã, loại sự kiện đã duyệt, thời hạn. Loại sự kiện lạ thì ``TemplateError``."""
    from cuunan.checkin.models import CheckInMessage

    if event_kind not in CHECKIN_EVENTS:
        raise TemplateError(f"loại sự kiện {event_kind} không thuộc danh sách đã duyệt")
    event = CHECKIN_EVENTS[event_kind]
    body = tpl.body_vi.format(xa=commune_name, su_kien=event, han=deadline_minutes) + "\n" + FOOTER
    sms = tpl.sms.format(xa=ascii_fold(commune_name), su_kien=ascii_fold(event), han=deadline_minutes)
    return CheckInMessage(
        round_code=round_id,
        contact_ref=contact_ref,
        channel=channel,
        template_id=tpl.template_id,
        template_version=tpl.version,
        body_vi=body,
        sms=sms,
    )
