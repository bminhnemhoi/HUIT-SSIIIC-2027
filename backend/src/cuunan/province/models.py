"""Hợp đồng của bản tổng quan theo xã (F33 ``specs/033-province-command/data-model.md`` mục 2.7 và 2.11, bản rút gọn).

Chỉ có số đếm, mã và tên xã. ``Strict`` cấm trường lạ, nên mã sự vụ, mã phiếu, tọa độ hay chữ của tin không lọt vào được.
"""

from __future__ import annotations

from datetime import datetime
from typing import Self

from pydantic import Field, model_validator

from cuunan.domain.enums import Priority
from cuunan.domain.models import Strict


class OverloadRule(Strict):
    """Ngưỡng đang dùng, để màn hình ghi được dấu "quá tải" dựa trên gì."""

    min_p1_unassigned: int
    min_ratio: float
    text_vi: str


class OverloadStatus(Strict):
    """Dấu quá tải kèm hai con số làm ra nó."""

    overloaded: bool
    p1_unassigned: int = Field(ge=0)
    p1_open: int = Field(ge=0)
    ratio: float = Field(ge=0, le=1)  # 0 khi không có P1 đang mở
    text_vi: str


class CommuneCounts(Strict):
    commune_code: str | None  # ``None``: hàng chưa rõ xã và hàng tổng
    commune_name: str
    open: int = Field(ge=0)
    by_priority: dict[Priority, int]  # đủ bốn mức, kể cả mức có 0 ca
    not_rated: int = Field(ge=0)  # đang mở, hệ thống chưa xếp mức
    level_hidden: int = Field(ge=0)  # đánh giá độc lập (F13): ca người xem chưa chốt mức, chỉ đếm ở ``open``
    p1_unassigned: int = Field(ge=0)  # gồm cả ca đã đề nghị cấp trên hỗ trợ
    p1_escalated: int = Field(ge=0)
    overload: OverloadStatus | None = None  # chỉ có ở hàng của một xã

    def numbers(self) -> list[int]:
        levels = [self.by_priority[p] for p in Priority]
        return [
            self.open,
            *levels,
            self.not_rated,
            self.level_hidden,
            self.p1_unassigned,
            self.p1_escalated,
        ]


class ProvinceOverview(Strict):
    at: datetime  # mọi con số đếm trên cùng một trạng thái kho, lúc này
    area_vi: str
    source_vi: str  # đây là số của một bàn trực, không phải số các xã gửi về
    simulated: bool
    simulated_vi: str | None
    overload_rule: OverloadRule
    communes: list[CommuneCounts]
    unknown: CommuneCounts
    totals: CommuneCounts

    @model_validator(mode="after")
    def _totals_add_up(self) -> Self:
        rows = [r.numbers() for r in (*self.communes, self.unknown)]
        if [sum(column) for column in zip(*rows, strict=True)] != self.totals.numbers():
            raise ValueError("tổng các hàng khác hàng tổng")
        return self
