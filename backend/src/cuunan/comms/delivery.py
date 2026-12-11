"""Cửa gửi tin ra kênh thật (F16 T010, AC-F16-06).

Mọi bộ nối kênh (Zalo, SMS, GĐ1) phải gọi ``is_deliverable`` trước khi gửi. Tin sinh ra từ trình phát lại thảm họa
mang kênh ``replay``: nó chỉ được hiện trong hộp thư đi để diễn tập, không bao giờ được gửi tới số thật.
"""

from __future__ import annotations

from cuunan.domain.enums import Channel
from cuunan.domain.models import CitizenMessage

_NEVER_DELIVER = frozenset({Channel.REPLAY})


def is_deliverable(msg: CitizenMessage) -> bool:
    """Sai với tin của kênh phát lại; đúng với tin của kênh thật."""
    return msg.channel not in _NEVER_DELIVER


__all__ = ["is_deliverable"]
