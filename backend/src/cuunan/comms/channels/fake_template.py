"""Bộ nối mẫu tin của nhà cung cấp nhắn tin, bản giả lập (F16 T041, contracts/outbound-queue.md).

Nhà cung cấp (ví dụ tin mẫu của Zalo) chỉ cho gửi tin chủ động theo mẫu họ đã duyệt. Bản giả lập không gửi đi đâu: mẫu
nằm trong ``approved`` thì coi như kênh đã nhận, mẫu khác trả "lỗi hẳn" để tin rơi về SMS (AC-F16-19). Bàn trực hiện
nhãn "mô phỏng". Bản thật thuộc F30.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING

from cuunan.domain.enums import Channel

if TYPE_CHECKING:
    from collections.abc import Mapping

    from cuunan.comms.outbound import OutboundItem, SendOutcome


@dataclass
class FakeTemplateAdapter:
    approved: frozenset[str] = frozenset()
    channel: Channel = Channel.ZALO
    simulated: bool = True
    label_vi: str = "mô phỏng"
    delivered: list[tuple[str, str]] = field(
        default_factory=list
    )  # (mã mẫu, mã phiếu); không giữ khóa liên lạc

    def send_template(
        self, template_ref: str, slots: Mapping[str, str], contact_ref: str | None
    ) -> SendOutcome:
        """Giao diện của bộ nối mẫu tin: mã mẫu đã đăng ký với nhà cung cấp, giá trị các khe, khóa liên lạc."""
        if contact_ref is None or template_ref not in self.approved:
            return "loi_han"
        self.delivered.append((template_ref, slots["ticket"]))
        return "da_gui"

    def send(self, item: OutboundItem) -> SendOutcome:
        msg = item.message
        return self.send_template(msg.template_id, {"ticket": msg.ticket_code}, msg.contact_ref)
