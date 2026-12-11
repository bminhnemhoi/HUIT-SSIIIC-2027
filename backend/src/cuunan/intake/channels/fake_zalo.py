"""Máy chủ Zalo Bot giả lập (F05 Q1), phục vụ qua ``httpx.MockTransport``: không mở cổng, không ra mạng.

Hình dạng JSON theo tài liệu chính thức tra 11/12/2026 (https://bot.zapps.me/docs): sự kiện
``{"event_name": ..., "message": {"message_id", "date" (ms), "message_type", "from", "chat", ...}}``; ``getUpdates`` trả
``{"ok": true, "result": <một sự kiện>}`` hoặc mã 408 khi không có gì; ``sendMessage`` trả ``{"ok": true, "result":
{"message_id", "date"}}``. Lỗi trả ``{"ok": false, "error_code", "description"}`` với mã HTTP cùng giá trị (tài liệu
không ghi rõ chỗ đặt mã lỗi; máy khách nhận cả hai). Mọi dữ liệu là tổng hợp.
"""

from __future__ import annotations

import gzip
import json
import threading
from collections import deque
from collections.abc import Callable, Iterator
from datetime import UTC, datetime
from typing import Any

import httpx
from pydantic import SecretStr

from cuunan.intake.channels.zalo_bot import ZALO_TEXT_MAX, ZaloBotAdapter, ZaloHttpClient

FILE_HOST = "zalo-files.fake.local"
_FIRST_ID = 0x2D758CB5E222177A4E35  # dạng mã tin trong ví dụ của tài liệu (20 ký tự hex)


class _Chunks(httpx.SyncByteStream):
    """Thân phản hồi dạng luồng theo khúc 64 KB, như tải qua mạng (``iter_raw`` đọc được)."""

    def __init__(self, data: bytes) -> None:
        self._data = data

    def __iter__(self) -> Iterator[bytes]:
        for start in range(0, len(self._data), 65536):
            yield self._data[start : start + 65536]


class FakeZaloBotServer:
    def __init__(
        self,
        *,
        token: str = "0000000000000000000:fake-token",  # noqa: S107 - khóa giả lập, không phải khóa thật
        clock: Callable[[], datetime] | None = None,
    ) -> None:
        self.token = token
        self._clock = clock or (lambda: datetime.now(UTC))
        self._lock = threading.Lock()
        self._queue: deque[dict[str, Any]] = deque()
        self._events: dict[str, dict[str, Any]] = {}
        self._files: dict[str, bytes] = {}
        self._next = _FIRST_ID
        self._outage_until: datetime | None = None
        self._blocked: set[str] = set()
        self.quota_exhausted = False
        self.gzip_files = False  # máy chủ tệp trả nội dung nén dù đã xin identity
        self.message_ids: list[str] = []
        self.sent: list[tuple[str, str]] = []  # (chat_id, text)
        self.paths: list[str] = []
        self.polls = 0

    # --- dựng dữ liệu tổng hợp
    def _ms(self) -> int:
        return int(self._clock().timestamp() * 1000)

    def _push(self, chat_id: str, event_name: str, message_type: str | None, **fields: Any) -> str:
        with self._lock:
            message_id = f"{self._next:020x}"
            self._next += 1
            message: dict[str, Any] = {"message_id": message_id, "date": self._ms()}
            if message_type is not None:
                message["message_type"] = message_type
            message["from"] = {"id": chat_id, "display_name": "Người dùng tổng hợp", "is_bot": False}
            message["chat"] = {"id": chat_id, "chat_type": "PRIVATE"}
            event = {"event_name": event_name, "message": message | fields}
            self._events[message_id] = event
            self._queue.append(event)
            self.message_ids.append(message_id)
            return message_id

    def _file(self, data: bytes, ext: str) -> str:
        file_id = f"f{len(self._files) + 1}"
        self._files[file_id] = data
        return f"https://{FILE_HOST}/files/{file_id}.{ext}"

    def push_text(self, chat_id: str, text: str) -> str:
        return self._push(chat_id, "message.text.received", "CHAT_TEXT", text=text)

    def push_image(self, chat_id: str, data: bytes, *, caption: str = "") -> str:
        extra = {"caption": caption} if caption else {}
        return self._push(
            chat_id, "message.image.received", "CHAT_PHOTO", photo_url=self._file(data, "jpg"), **extra
        )

    def push_voice(self, chat_id: str, data: bytes) -> str:
        return self._push(chat_id, "message.voice.received", "CHAT_VOICE", voice_url=self._file(data, "aac"))

    def push_sticker(self, chat_id: str) -> str:
        url = f"https://{FILE_HOST}/stickers/s1.png"
        return self._push(chat_id, "message.sticker.received", "CHAT_STICKER", sticker="s1", sticker_url=url)

    def push_link(self, chat_id: str, link_url: str, *, caption: str = "") -> str:
        return self._push(
            chat_id,
            "message.link.received",
            "CHAT_LINK",
            link_url=link_url,
            title="",
            description="",
            thumbnail_url="",
            caption=caption,
        )

    def push_unsupported(self, chat_id: str) -> str:
        """Tài khoản được bảo vệ: Zalo giao sự kiện nhưng không giao nội dung."""
        return self._push(chat_id, "message.unsupported.received", None)

    def redeliver(self, message_id: str) -> None:
        """Giao lại một sự kiện đã giao (tài liệu không bảo đảm giao đúng một lần)."""
        with self._lock:
            self._queue.append(self._events[message_id])

    def outage(self, *, until: datetime) -> None:
        """Mọi yêu cầu lỗi kết nối tới khi đồng hồ qua ``until``."""
        self._outage_until = until

    def block_chat(self, chat_id: str) -> None:
        self._blocked.add(chat_id)

    # --- HTTP
    def transport(self) -> Any:
        import httpx

        return httpx.MockTransport(self._handle)

    @staticmethod
    def _error(code: int, description: str) -> Any:
        import httpx

        body = {"ok": False, "error_code": code, "description": description}
        return httpx.Response(code, content=json.dumps(body), headers={"content-type": "application/json"})

    @staticmethod
    def _ok(result: dict[str, Any]) -> Any:
        import httpx

        body = json.dumps({"ok": True, "result": result}, ensure_ascii=False)
        return httpx.Response(200, content=body.encode("utf-8"), headers={"content-type": "application/json"})

    def _handle(self, request: Any) -> Any:
        import httpx

        if self._outage_until is not None and self._clock() < self._outage_until:
            raise httpx.ConnectError("máy chủ Zalo Bot giả lập: mất mạng", request=request)
        path = request.url.path
        if request.url.host == FILE_HOST:
            data = self._files.get(path.rsplit("/", 1)[-1].split(".", 1)[0])
            if data is None:
                return httpx.Response(404)
            if self.gzip_files:
                return httpx.Response(
                    200, stream=_Chunks(gzip.compress(data)), headers={"content-encoding": "gzip"}
                )
            return httpx.Response(200, stream=_Chunks(data))
        self.paths.append(path)
        _, _, rest = path.partition("/bot")
        token, _, method = rest.rpartition("/")
        if token != self.token:
            return self._error(401, "Unauthorized")
        if request.method != "POST":
            return self._error(400, "Bad request")
        params = json.loads(request.content or b"{}")
        if method == "getUpdates":
            with self._lock:
                self.polls += 1
                event = self._queue.popleft() if self._queue else None
            return self._ok(event) if event is not None else self._error(408, "Request timeout")
        if method == "sendMessage":
            chat_id, text = params.get("chat_id"), params.get("text")
            if (
                not isinstance(chat_id, str)
                or not isinstance(text, str)
                or not 1 <= len(text) <= ZALO_TEXT_MAX
            ):
                return self._error(400, "Bad request")
            if chat_id in self._blocked:
                return self._error(422, "Bot is not allowed to send to this chat")
            if self.quota_exhausted:
                return self._error(429, "Quota exceeded")
            with self._lock:
                self.sent.append((chat_id, text))
                message_id = f"{self._next:020x}"
                self._next += 1
            return self._ok({"message_id": message_id, "date": self._ms()})
        return self._error(404, "Not found")


def FakeZaloAdapter(server: FakeZaloBotServer) -> ZaloBotAdapter:  # noqa: N802 - dùng như tên lớp
    """Bộ nối Zalo Bot thật (cùng đường HTTP) chạy trên máy chủ giả lập; ``simulated=True``."""
    client = ZaloHttpClient(SecretStr(server.token), transport=server.transport())
    return ZaloBotAdapter(client, simulated=True)
