"""Ảnh người dân tải lên trước khi bấm gửi (F05 T038, contracts/intake-http.md mục 2).

Chỉ ở bộ nhớ: byte gốc còn EXIF (vị trí, máy chụp) nên không được ghi ra đĩa trước khi ``MediaStore`` xóa EXIF. Ảnh không
đi kèm tin nào tự hết hạn; phiên mới tạo kho mới. Mất ảnh giữ tạm không bao giờ làm mất tin: cổng tiếp nhận vẫn nhận phần chữ
và báo số ảnh đã nhận.
"""

from __future__ import annotations

import hashlib
import threading
import time
from collections.abc import Callable
from typing import NamedTuple

STAGED_TTL_S = 30 * 60.0  # [Mục tiêu]
STAGED_MAX_BYTES = 64 * 1024 * 1024  # trần bộ nhớ khi bị gửi dồn [Mục tiêu]


class Staged(NamedTuple):
    mime: str
    data: bytes
    at: float


class StagedImages:
    def __init__(
        self,
        *,
        ttl_s: float = STAGED_TTL_S,
        max_bytes: int = STAGED_MAX_BYTES,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self._ttl_s = ttl_s
        self._max_bytes = max_bytes
        self._clock = clock
        self._items: dict[str, Staged] = {}  # theo thứ tự tải lên: đầu là ảnh cũ nhất
        self._lock = threading.Lock()

    def put(self, data: bytes, mime: str) -> str:
        """Giữ một ảnh, trả mã là băm nội dung: tải lại cùng ảnh thì cùng mã và tính lại hạn."""
        key = hashlib.sha256(data).hexdigest()
        with self._lock:
            now = self._drop_expired()
            self._items.pop(key, None)
            self._items[key] = Staged(mime, data, now)
            while self._size() > self._max_bytes and len(self._items) > 1:
                del self._items[next(iter(self._items))]
        return key

    def get(self, key: str) -> Staged | None:
        """Không lấy ra khỏi kho: lần gửi lặp cùng khóa phải thấy đúng những ảnh của lần đầu."""
        with self._lock:
            self._drop_expired()
            return self._items.get(key)

    def drop_expired(self) -> None:
        """Gọi định kỳ: ảnh gốc còn vị trí nên phải bỏ đúng hạn cả khi không ai tải thêm ảnh nào."""
        with self._lock:
            self._drop_expired()

    def _size(self) -> int:
        return sum(len(s.data) for s in self._items.values())

    def _drop_expired(self) -> float:
        now = self._clock()
        for key in [k for k, s in self._items.items() if now - s.at >= self._ttl_s]:
            del self._items[key]
        return now
