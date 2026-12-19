"""Gọi một điểm trả luồng (SSE) trong kiểm thử mà không treo.

``TestClient`` chờ đọc hết thân trả lời, nên với luồng sự kiện đang mở nó chờ mãi. Ở đây gọi ứng dụng ASGI trực tiếp trong
vòng sự kiện của ``TestClient`` (cùng nơi chạy lifespan), gom phần thân trong một khoảng ngắn rồi gửi ``http.disconnect``.
Mọi lời gọi có hạn cứng, để kiểm thử đỏ chứ không treo khi luồng mở sai chỗ.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import anyio
from fastapi.testclient import TestClient
from starlette.types import Message, Scope

from cuunan.auth.sessions import SESSION_COOKIE


@dataclass
class StreamResult:
    status: int = 0
    body: list[bytes] = field(default_factory=list)

    @property
    def text(self) -> str:
        return b"".join(self.body).decode("utf-8")


def read_stream(client: TestClient, path: str, query: str = "", *, seconds: float = 0.0) -> StreamResult:
    """Mã trạng thái và phần thân nhận được trong ``seconds`` giây (0: chỉ chờ tới khi có mã trạng thái).

    Gửi kèm cookie phiên của ``client`` nếu có."""

    async def run() -> StreamResult:
        result = StreamResult()
        started = anyio.Event()
        asked = False

        async def receive() -> Message:
            nonlocal asked
            if not asked:
                asked = True
                return {"type": "http.request", "body": b"", "more_body": False}
            await started.wait()
            await anyio.sleep(seconds)
            return {"type": "http.disconnect"}

        async def send(message: Message) -> None:
            if message["type"] == "http.response.start":
                result.status = int(message["status"])
                started.set()
            elif message["type"] == "http.response.body":
                result.body.append(bytes(message.get("body", b"")))

        headers = [(b"host", b"testserver")]
        if (cookie := client.cookies.get(SESSION_COOKIE)) is not None:
            headers.append((b"cookie", f"{SESSION_COOKIE}={cookie}".encode()))
        scope: Scope = {
            "type": "http",
            "asgi": {"version": "3.0"},
            "http_version": "1.1",
            "method": "GET",
            "scheme": "http",
            "path": path,
            "raw_path": path.encode(),
            "query_string": query.encode(),
            "root_path": "",
            "headers": headers,
            "client": ("testclient", 50000),
            "server": ("testserver", 80),
        }
        with anyio.move_on_after(seconds + 10):
            await client.app(scope, receive, send)
        return result

    return client.portal.call(run)  # type: ignore[union-attr]
