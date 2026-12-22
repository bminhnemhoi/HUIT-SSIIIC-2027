"""Kênh phản ánh của người có dữ liệu bị xử lý (F28 T073): nhận diện tin, hạn xử lý, biên nhận.

Hợp đồng: ``specs/028-transparency-pack/contracts/kenh-phan-anh.md``. Căn cứ: Luật 91/2025/QH15 Điều 19 khoản 2 điểm d;
thời hạn theo NĐ 356/2025/NĐ-CP Điều 5 khoản 2–4 (nguồn thứ cấp, chưa đối chiếu bản Công báo). Phần điều phối (lưu, nhật
ký, quyền) nằm ở ``CommandCenter``; mô-đun này chỉ có luật thuần, không đọc kho.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import datetime, timedelta

from cuunan.comms.feedback_templates import TICKET_CODE
from cuunan.domain.enums import Channel, DataRequestKind, DataRequestOutcome
from cuunan.nlp.normalize import fold

# Cụm mở đầu, so sau khi bỏ dấu và chữ hoa: "PHẢN ÁNH", "Phan anh:", "phan anh ABC234". Sau cụm là hết tin hoặc một ký
# tự không phải chữ, để "phan anhxyz" không lọt vào.
_KEYWORD = re.compile(r"phan\s+anh(?![a-z0-9])")
# Từ ngữ kêu cứu (so sau khi bỏ dấu): tin phản ánh có một trong các từ này luôn đi luồng cứu nạn. Người dân hay dùng chữ
# "phản ánh" để báo chậm cứu hộ, mà bộ quy tắc chỉ gán mối nguy "khác" cho nhiều tin như vậy ("chưa ai đến cứu nhà tôi").
_RESCUE_WORDS = re.compile(
    r"\b(?:cuu|ket|ngap|lu|nuoc|sap|sat lo|chua ai|chua toi|mat lien lac|nguy hiem|giup|khan cap|cap cuu|"
    r"bi thuong|chet|so tan|tro giup|doi chua|khong lien lac)\b"
)
CHANNELS = frozenset({Channel.WEB, Channel.ZALO, Channel.SMS, Channel.TELEGRAM})
ACK_TEMPLATE = "PHAN_ANH_DA_NHAN"
FALLBACK_ACK_TEMPLATE = (
    "TIEP_NHAN"  # mẫu đã duyệt, đúng cho mọi tin: "Đã ghi nhận, chưa phải xác nhận cứu hộ"
)
REPLY_WORKING_DAYS = 2  # NĐ 356 Điều 5: "phản hồi trong thời hạn 02 ngày làm việc"
# Hạn làm xong theo ngày lịch, tính từ giờ nhận (mục 4 của hợp đồng). ``phan_anh`` là đề xuất của Claude, Vai A chưa duyệt.
DONE_DAYS: dict[DataRequestKind, int] = {
    DataRequestKind.XEM: 10,
    DataRequestKind.SUA: 10,
    DataRequestKind.CUNG_CAP: 10,
    DataRequestKind.HAN_CHE: 15,
    DataRequestKind.PHAN_DOI: 15,
    DataRequestKind.XOA: 20,
    DataRequestKind.PHAN_ANH: 10,
}
# Luật 91/2025/QH15 Điều 10 khoản 1, Điều 14 khoản 2: không áp dụng khi xử lý theo Điều 19
ARTICLE_19_KINDS = frozenset({DataRequestKind.HAN_CHE, DataRequestKind.PHAN_DOI, DataRequestKind.XOA})
NOTE_MIN = 10  # ghi chú bắt buộc khi không làm theo yêu cầu (Điều 13 khoản 3, Điều 14 khoản 5)


def is_data_request(text: str) -> bool:
    """Tin bắt đầu bằng "phan anh" (bỏ dấu, không phân biệt hoa thường, bỏ khoảng trắng đầu tin)."""
    return _KEYWORD.match(" ".join(fold(text).split())) is not None


def sounds_like_rescue(text: str) -> bool:
    """Tin có từ ngữ kêu cứu: giữ ở luồng cứu nạn dù bắt đầu bằng "phan anh" (contracts/kenh-phan-anh.md mục 1)."""
    return _RESCUE_WORDS.search(" ".join(fold(text).split())) is not None


def add_working_days(at: datetime, days: int) -> datetime:
    """Cộng ``days`` ngày làm việc, bỏ thứ Bảy và Chủ nhật, giữ giờ trong ngày. Chưa trừ ngày lễ: hạn chỉ sớm hơn hạn luật."""
    out, left = at, days
    while left:
        out += timedelta(days=1)
        if out.weekday() < 5:
            left -= 1
    return out


def done_due(received_at: datetime, kind: DataRequestKind) -> datetime:
    return received_at + timedelta(days=DONE_DAYS[kind])


def mentioned_tickets(text: str) -> list[str]:
    """Các từ trong tin có dáng mã phiếu, theo thứ tự xuất hiện (bên gọi giữ lại mã kho có thật)."""
    return [w for w in re.findall(r"[A-Za-z0-9]{6}", text.upper()) if TICKET_CODE.fullmatch(w)]


def close_problem(kind: DataRequestKind, outcome: DataRequestOutcome, note: str | None) -> str | None:
    """Lý do không cho đóng với kết quả này, hoặc ``None`` (mục 3 của hợp đồng)."""
    if outcome == DataRequestOutcome.KHONG_AP_DUNG_DIEU_19 and kind not in ARTICLE_19_KINDS:
        return (
            "Chỉ yêu cầu hạn chế, phản đối hay xóa mới không áp dụng khi xử lý theo Điều 19 "
            "(Luật 91/2025/QH15 Điều 10 khoản 1, Điều 14 khoản 2)"
        )
    if outcome != DataRequestOutcome.DA_THUC_HIEN and len((note or "").strip()) < NOTE_MIN:
        return (
            f"Ghi đã báo người yêu cầu thế nào, ít nhất {NOTE_MIN} ký tự (Luật 91/2025/QH15 Điều 14 khoản 5)"
        )
    return None


@dataclass(frozen=True, slots=True)
class DataRequestReceipt:
    """Biên nhận của một tin phản ánh: bộ nối kênh gửi ``ack_vi`` (hay ``ack_sms`` trên SMS) nếu có."""

    request_id: str
    ticket_code: str
    ack_template: str | None
    ack_vi: str | None
    ack_sms: str | None
