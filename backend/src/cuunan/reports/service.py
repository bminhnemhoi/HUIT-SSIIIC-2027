"""Vòng đời một bản báo cáo nhanh (F17 T012, data-model mục 2–3, contracts/report-api.md).

Bản nháp là ảnh chụp lúc tạo: bảng số, văn điền từ mẫu, neo nhật ký và bản CAP, gói trong ``SitRep`` có dấu vết nội
dung. Người chỉ huy duyệt đúng bản mình đang thấy bằng dấu vết đó; xuất ra ngoài trả đúng ảnh chụp đã duyệt, không đếm
lại kho. Số liệu đổi thì lập nháp mới và duyệt lại. Điều phối (khóa kho, nhật ký, cổng chính sách) nằm ở
``CommandCenter``; mô-đun này giữ phần không phụ thuộc trạng thái: thông báo, mã, tên tệp.
"""

from __future__ import annotations

import secrets
from datetime import datetime
from typing import Literal

from cuunan.domain.models import SitRep
from cuunan.reports.sitrep import Anchor, AnchorStatus

ReportFormat = Literal["sitrep", "cap"]
# Mã mẫu văn của báo cáo nhanh: tám mục của ``sitrep_text`` (research R6). Mẫu thật thay ở T022–T024.
TEMPLATE_ID = "mau-doi-8-muc"
POLICY_FORMAT: dict[str, str] = {"sitrep": "sitrep", "cap": "CAP-1.2"}  # giá trị ``format`` gửi cổng POL-006
INTERNAL = "noi_bo"

FINGERPRINT_CHANGED_VI = "Nội dung đã khác bản bạn đang xem. Tải lại rồi duyệt."


class ReportConflictError(ValueError):
    """Duyệt không được vì xung đột trạng thái (API 409): lệch dấu vết, hoặc bản đã được duyệt."""


def new_report_id() -> str:
    return f"rp-{secrets.token_hex(8)}"


def new_approval_id() -> str:
    return f"ap-{secrets.token_hex(8)}"


def already_approved_vi(report: SitRep) -> str:
    approval = report.approval
    assert approval is not None
    return f"Bản này đã được duyệt lúc {approval.approved_at:%H:%M} bởi {approval.approver_id}."


def cap_anchor_note(anchor: Anchor | None, taken_at: datetime) -> str | None:
    """Phần tử ``note`` của CAP (F17 T028): neo nhật ký đầy đủ để bên nhận đối chiếu với bản xuất nhật ký."""
    if anchor is None:
        return None
    return f"Neo nhật ký quyết định #{anchor['seq']} {anchor['hash']} lúc {taken_at.isoformat(timespec='seconds')}"


def anchor_check_vi(anchor: Anchor | None, status: AnchorStatus, first_bad_seq: int | None) -> str:
    """Thông báo đối chiếu neo (contracts mục 5), ví dụ "Nhật ký không khớp neo #318; bản ghi đầu tiên bị sửa: #205."."""
    if anchor is None:
        return "Báo cáo lập khi nhật ký còn trống nên không có neo để đối chiếu."
    seq = anchor["seq"]
    if status == "ok":
        return f"Nhật ký khớp neo #{seq}."
    if status == "missing":
        return f"Nhật ký thiếu bản ghi #{seq} được neo trong báo cáo."
    if first_bad_seq is not None:
        return f"Nhật ký không khớp neo #{seq}; bản ghi đầu tiên bị sửa: #{first_bad_seq}."
    return f"Nhật ký không khớp neo #{seq}: bản ghi được neo có băm khác (chuỗi đã bị viết lại)."


def export_filename(report: SitRep, fmt: ReportFormat, audience: str) -> str:
    """Tên tệp tải về: bản nội bộ chưa duyệt ghi rõ "nhap-noi-bo" để không bị nhầm với bản đã ký."""
    if audience == INTERNAL:
        label = "noi-bo" if report.status == "da_duyet" else "nhap-noi-bo"
    else:
        label = "da-duyet"
    if fmt == "cap":
        return f"cap-{report.cap.identifier}-{label}.xml"
    return f"bao-cao-nhanh-{report.report_id}-{label}.txt"


def media_type(fmt: ReportFormat) -> str:
    return "application/xml" if fmt == "cap" else "text/plain; charset=utf-8"


def body(report: SitRep, fmt: ReportFormat) -> str:
    return report.cap.xml if fmt == "cap" else report.text_vi
