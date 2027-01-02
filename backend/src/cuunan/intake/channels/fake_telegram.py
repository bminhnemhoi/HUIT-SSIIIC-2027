"""Máy chủ Telegram giả lập (F05 T030; contracts/channel-adapter.md "Bản giả lập").

Trả cập nhật cùng hình dạng JSON với Bot API thật, nên ``TelegramAdapter`` chạy y hệt trên bản thật và bản giả lập.
Giữ mọi cập nhật trong bộ nhớ, trả theo ``offset``, giả lập mất mạng trong một khoảng và giao lại cùng cập nhật khi chưa
được xác nhận. Không mở cổng mạng. Dùng trong kiểm thử và khi diễn tập (bàn trực hiện nhãn "mô phỏng").
"""

from __future__ import annotations

import threading
from collections.abc import Callable
from datetime import UTC, datetime
from typing import Any

from cuunan.intake.channels.telegram import TelegramAdapter, TelegramError


class FakeTelegramServer:
    def __init__(self, *, clock: Callable[[], datetime] | None = None, first_update_id: int = 100) -> None:
        self._clock = clock or (lambda: datetime.now(UTC))
        self._lock = threading.Lock()
        self._updates: list[dict[str, Any]] = []
        self._files: dict[str, bytes] = {}
        self._next_id = first_update_id
        self._outage_until: datetime | None = None
        self.sent: list[tuple[str, str]] = []  # (mã cuộc trò chuyện, chữ)
        self.blocked: set[str] = set()  # người dùng đã chặn bot
        self.polls = 0
        self.downloads = 0
        self.fail_downloads = False  # getFile lỗi (tệp hết hạn, thiếu file_path…)

    # --- dựng dữ liệu tổng hợp
    def _push(self, chat_id: str, **content: Any) -> int:
        with self._lock:
            update_id = self._next_id
            self._next_id += 1
            message = {
                "message_id": update_id,
                "date": int(self._clock().timestamp()),
                "chat": {"id": chat_id},
            }
            self._updates.append({"update_id": update_id, "message": message | content})
            return update_id

    def _file(self, data: bytes) -> str:
        file_id = f"file-{len(self._files) + 1}"
        self._files[file_id] = data
        return file_id

    def push_text(self, chat_id: str, text: str) -> int:
        return self._push(chat_id, text=text)

    def push_sticker(self, chat_id: str) -> int:
        return self._push(chat_id, sticker={})

    def push_photo(
        self, chat_id: str, data: bytes, *, caption: str = "", file_size: int | None = None
    ) -> int:
        size = len(data) if file_size is None else file_size  # Bot API báo cỡ trước khi tải
        photo = [
            {
                "file_id": self._file(data),
                "file_unique_id": "u",
                "width": 1280,
                "height": 960,
                "file_size": size,
            }
        ]
        return self._push(chat_id, photo=photo, **({"caption": caption} if caption else {}))

    def push_pin(self, chat_id: str, lat: float, lon: float, *, accuracy_m: float | None = None) -> int:
        location: dict[str, Any] = {"latitude": lat, "longitude": lon}
        if accuracy_m is not None:
            location["horizontal_accuracy"] = accuracy_m
        return self._push(chat_id, location=location)

    def push_voice(self, chat_id: str, data: bytes) -> int:
        voice = {"file_id": self._file(data), "file_unique_id": "v", "duration": 7, "mime_type": "audio/ogg"}
        return self._push(chat_id, voice=voice)

    def outage(self, *, until: datetime) -> None:
        """Mọi lời gọi ném ``ConnectionError`` tới khi đồng hồ qua ``until``."""
        self._outage_until = until

    def _check_network(self) -> None:
        if self._outage_until is not None and self._clock() < self._outage_until:
            raise ConnectionError("máy chủ bot giả lập: mất mạng")

    # --- giao diện TelegramClient
    def get_updates(self, offset: int | None, timeout_s: int) -> list[dict[str, Any]]:
        del timeout_s
        with self._lock:
            self.polls += 1
        self._check_network()
        with self._lock:
            return [u for u in self._updates if offset is None or u["update_id"] >= offset]

    def get_file(self, file_id: str) -> bytes:
        self._check_network()
        self.downloads += 1
        if self.fail_downloads:
            raise ConnectionError("máy chủ bot giả lập: getFile lỗi")
        return self._files[file_id]

    def send_message(self, chat_id: str, text: str) -> None:
        self._check_network()
        if chat_id in self.blocked:
            raise TelegramError("sendMessage", 403)
        with self._lock:
            self.sent.append((chat_id, text))


def fake_telegram_adapter(server: FakeTelegramServer) -> TelegramAdapter:
    """Bộ nối Telegram chạy trên máy chủ giả lập; ``simulated=True``."""
    return TelegramAdapter(server, simulated=True)
