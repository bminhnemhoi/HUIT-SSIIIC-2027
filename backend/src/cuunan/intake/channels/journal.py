"""Sổ ghi bền của cổng kênh (F05; rà soát vòng 7, phát hiện 1 và 4).

Kho tin của ``CommandCenter`` còn nằm trong RAM tới khi có hàng đợi bền T021. Để con trỏ kênh không đi trước dữ liệu,
cổng ghi mỗi cập nhật vào sổ này TRƯỚC khi bộ nối ghi con trỏ hay xác nhận với kênh. Mỗi mục giữ: nội dung tin cần để
nhận lại, mã phiếu đã cấp, trạng thái từng tin trả lời và từng lần chuyển tiếp. Khi tin đã xử lý xong và không còn việc
treo, mục chỉ còn khóa (chống trùng qua khởi động lại) và nội dung bị xóa khỏi tệp.

Tệp nằm trong ``state_dir`` (không commit), ghi nguyên tử (tệp tạm rồi đổi tên). Trong lúc tin chưa xong, tệp có văn
bản gốc và mã người gửi của kênh: cần để nhận lại đúng tin và gửi lại biên nhận. Bảng ``channel_inbox`` của T021 thay
thế khi có Postgres.
"""

from __future__ import annotations

import json
import os
import tempfile
import threading
import time
from collections.abc import Callable, Iterator
from pathlib import Path
from typing import Any

KEEP_DONE = 5000  # số khóa đã xong giữ lại để chống trùng; cũ hơn thì bỏ
DONE_TTL_S = (
    72 * 3600
)  # bản niêm phong của mục đã xong giữ để dựng lại bàn trực sau khởi động lại; quá hạn thì xóa


class ChannelJournal:
    def __init__(
        self,
        path: Path | None = None,
        *,
        keep_done: int = KEEP_DONE,
        done_ttl_s: float = DONE_TTL_S,
        clock: Callable[[], float] = time.time,
    ) -> None:
        self._path = path
        self._keep_done = keep_done
        self._done_ttl_s = done_ttl_s
        self._clock = clock
        self._lock = threading.RLock()
        self._entries: dict[str, dict[str, Any]] = self._load()

    def _load(self) -> dict[str, dict[str, Any]]:
        if self._path is None:
            return {}
        try:
            data = json.loads(self._path.read_text(encoding="utf-8"))
        except FileNotFoundError:
            return {}
        return data if isinstance(data, dict) else {}

    def _save(self) -> None:
        if self._path is None:
            return
        self._path.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp = tempfile.mkstemp(dir=self._path.parent, prefix=".journal-")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as handle:
                json.dump(self._entries, handle, ensure_ascii=False)
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(tmp, self._path)
        except BaseException:
            Path(tmp).unlink(missing_ok=True)
            raise

    def get(self, key: str) -> dict[str, Any] | None:
        with self._lock:
            entry = self._entries.get(key)
            return dict(entry) if entry is not None else None

    def put(self, key: str, entry: dict[str, Any]) -> None:
        """Ghi một mục và đẩy xuống đĩa trước khi trả về."""
        with self._lock:
            entry = dict(entry)
            if entry.get("status") == "done":
                entry.setdefault("done_at", self._clock())
            self._entries[key] = entry
            self._prune()
            self._save()

    def _prune(self) -> None:
        now = self._clock()
        for e in self._entries.values():
            if e.get("status") == "done" and "sealed" in e and now - e.get("done_at", now) > self._done_ttl_s:
                del e["sealed"]  # quá hạn: chỉ còn khóa chống trùng
        done = [k for k, e in self._entries.items() if e.get("status") == "done"]
        for old in done[: max(0, len(done) - self._keep_done)]:
            del self._entries[old]

    def entries(self, channel: str) -> Iterator[tuple[str, dict[str, Any]]]:
        """Mọi mục của một kênh, theo thứ tự ghi."""
        with self._lock:
            items = [(k, dict(e)) for k, e in self._entries.items() if e.get("channel") == channel]
        return iter(items)
