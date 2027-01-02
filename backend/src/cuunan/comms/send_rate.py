"""Nhịp gửi theo kênh: hạn mức mỗi phút, và tạm dừng khi kênh bảo gửi chậm lại (F30 T062, contracts/send-routing.md mục 2).

``SendGate`` sống cùng tiến trình gửi, qua mọi lượt gửi. Nó đếm bằng đồng hồ chạy đều của máy, không bằng giờ của bàn trực:
giờ kịch bản khi phát lại chạy nhanh, và đồng hồ máy chỉnh lùi không được làm vượt hạn mức hay treo kênh.
"""

from __future__ import annotations

import threading
import time
from collections import deque
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Callable, Mapping

    from cuunan.domain.enums import Channel

WINDOW_S = 60.0
# Kênh không nói phải chờ bao lâu thì dừng theo dãy này, theo số lần từ chối liền nhau (contracts/send-routing.md mục 2)
PAUSE_S: tuple[float, ...] = (5, 15, 30, 60)
MAX_PAUSE_S = 300.0  # [Mục tiêu]; kênh đòi chờ lâu hơn (có khi chỉ vì một cuộc trò chuyện) thì vẫn thử lại sau chừng này


class RateLimitedError(Exception):
    """Kênh bảo gửi chậm lại (mã 429). Tin chưa hỏng. ``retry_after_s``: số giây kênh yêu cầu chờ, nếu có."""

    def __init__(self, retry_after_s: float | None = None) -> None:
        super().__init__("kênh giới hạn tốc độ gửi")
        self.retry_after_s = retry_after_s


class SendGate:
    """``per_min``: số lời gọi tối đa trong mọi khoảng 60 giây, theo kênh; kênh không có hạn mức thì không giới hạn."""

    def __init__(
        self, per_min: Mapping[Channel, int] | None = None, *, clock: Callable[[], float] = time.monotonic
    ) -> None:
        self.per_min = dict(per_min or {})
        if any(n < 1 for n in self.per_min.values()):
            raise ValueError("hạn mức mỗi phút phải ≥ 1")
        self._clock = clock
        self._lock = threading.Lock()  # bàn trực đọc số liệu trong lúc luồng gửi đang chạy
        self._calls: dict[Channel, deque[float]] = {}
        self._resume_at: dict[Channel, float] = {}
        self._refusals: dict[Channel, int] = {}

    def _open(self, channel: Channel, now: float) -> bool:
        calls = self._calls.setdefault(channel, deque())
        while calls and now - calls[0] >= WINDOW_S:
            calls.popleft()
        limit = self.per_min.get(channel)
        return now >= self._resume_at.get(channel, now) and (limit is None or len(calls) < limit)

    def is_open(self, channel: Channel) -> bool:
        with self._lock:
            return self._open(channel, self._clock())

    def take(self, channel: Channel) -> bool:
        """Xin một lời gọi. ``False``: kênh đang dừng hoặc đã hết hạn mức của phút này."""
        with self._lock:
            now = self._clock()
            if not self._open(channel, now):
                return False
            if channel in self.per_min:
                self._calls[channel].append(now)
            return True

    def refused(self, channel: Channel, retry_after_s: float | None = None) -> bool:
        """Kênh vừa bảo gửi chậm lại: dừng cả kênh. ``True`` khi đây là lần từ chối liền nhau làm kênh thành "chậm"."""
        with self._lock:
            count = self._refusals[channel] = self._refusals.get(channel, 0) + 1
            wait = PAUSE_S[min(count, len(PAUSE_S)) - 1] if retry_after_s is None else max(retry_after_s, 1.0)
            self._resume_at[channel] = self._clock() + min(wait, MAX_PAUSE_S)
            return count == len(PAUSE_S)

    def accepted(self, channel: Channel) -> bool:
        """Kênh vừa nhận một tin. ``True`` khi trước đó kênh đang "chậm"."""
        with self._lock:
            return self._refusals.pop(channel, 0) >= len(PAUSE_S)

    def paused_for(self, channel: Channel) -> float:
        """Số giây kênh còn dừng vì bị từ chối."""
        with self._lock:
            now = self._clock()
            return max(0.0, self._resume_at.get(channel, now) - now)

    def wait_minutes(self, channel: Channel, ahead: int) -> float | None:
        """Thời gian chờ ước tính (phút) của tin có ``ahead`` tin đứng trước trong cùng kênh; không có hạn mức thì không
        ước được."""
        limit = self.per_min.get(channel)
        return None if limit is None else ahead / limit


__all__ = ["MAX_PAUSE_S", "PAUSE_S", "WINDOW_S", "RateLimitedError", "SendGate"]
