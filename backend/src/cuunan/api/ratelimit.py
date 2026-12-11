"""Giới hạn dò mã phiếu theo cửa sổ trượt (F16 T053, FR-014, AC-F16-24).

Khóa là băm của địa chỉ người gọi, không lưu địa chỉ thô. Chỉ đếm số mã KHÁC NHAU trong cửa sổ, nên người
dân bấm tra cứu lại cùng một mã không bị chặn. Vượt ngưỡng thì khóa cả cửa sổ: mọi lần gọi trong thời gian
khóa bị từ chối, kể cả với mã thật, để kẻ dò không biết mã nào đúng.
"""

from __future__ import annotations

import hashlib
import threading
import time
from collections.abc import Callable

LIMIT_MESSAGE_VI = "Bạn tra cứu quá nhiều lần, thử lại sau ít phút. Khẩn cấp gọi 112."
MAX_KEYS = 10_000  # chặn bộ nhớ phình khi bị quét từ nhiều địa chỉ


class SlidingWindowLimiter:
    def __init__(
        self,
        max_distinct: int = 10,
        window_s: float = 60.0,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self.max_distinct = max_distinct
        self.window_s = window_s
        self._clock = clock
        self._events: dict[
            str, dict[str, float]
        ] = {}  # băm địa chỉ -> {mã: lần cuối thấy}; tối đa max_distinct mục
        self._locked_until: dict[str, float] = {}
        self._lock = threading.Lock()

    @staticmethod
    def _key(address: str) -> str:
        return hashlib.sha256(address.encode()).hexdigest()[:24]

    def allow(self, address: str, code: str) -> bool:
        """True nếu được tra; False nếu đang bị khóa hoặc mã này là mã khác nhau thứ max_distinct + 1."""
        key = self._key(address)
        now = self._clock()
        with self._lock:
            if self._locked_until.get(key, 0.0) > now:
                return False
            seen = self._events.setdefault(key, {})
            for c in [c for c, t in seen.items() if t <= now - self.window_s]:
                del seen[c]
            if code not in seen and len(seen) >= self.max_distinct:
                self._locked_until[key] = now + self.window_s
                return False
            seen[code] = now
            if len(self._events) > MAX_KEYS:
                self._evict(now)
            return True

    def forgive(self, address: str, code: str) -> None:
        """Mã tồn tại không phải là dò: bỏ khỏi cửa sổ để nhiều hộ dùng chung một địa chỉ (NAT, máy trạm xã) không tự khóa nhau."""
        with self._lock:
            self._events.get(self._key(address), {}).pop(code, None)

    def _evict(self, now: float) -> None:
        for k in [k for k, ev in self._events.items() if not ev or max(ev.values()) <= now - self.window_s]:
            self._events.pop(k, None)
            self._locked_until.pop(k, None)
