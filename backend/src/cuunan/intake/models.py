"""Internal receipt for a stored incoming message."""

from typing import Self

from pydantic import AwareDatetime, ConfigDict, Field, model_validator

from cuunan.domain.models import Strict

# Kênh báo có tin nhưng không giao nội dung (Zalo với tài khoản được bảo vệ): bàn trực vẫn thấy có người nhắn.
UNREADABLE_TEXT = "[Tin không đọc được nội dung]"
TICKET_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"


class IntakeReceipt(Strict):
    model_config = ConfigDict(frozen=True)

    ticket_code: str = Field(pattern=f"^[{TICKET_ALPHABET}]{{6}}$")
    msg_id: str = Field(min_length=1)
    issued_at: AwareDatetime
    received_at: AwareDatetime = Field(exclude=True)
    incident_id: str | None = None
    is_primary: bool = False

    @model_validator(mode="after")
    def validate_receipt(self) -> Self:
        if self.issued_at < self.received_at:
            raise ValueError("Biên nhận được cấp trước lúc nhận tin")
        if self.is_primary and not self.incident_id:
            raise ValueError("Biên nhận chính phải có sự vụ")
        return self
