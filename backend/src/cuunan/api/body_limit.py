"""Trần độ dài thân yêu cầu, tính trên số byte thật nhận được (F21 contracts/image-api.md: quá 40 MB thì 413).

Thân gửi từng khúc không có ``Content-Length``, và FastAPI đọc hết thân vào bộ nhớ trước khi chạy ``Depends``: chỉ hỏi
tiêu đề thì một người lạ làm đầy bộ nhớ của máy chủ được. Bộ đếm này dừng đọc ngay khi quá trần."""

from __future__ import annotations

from starlette.datastructures import Headers
from starlette.exceptions import HTTPException
from starlette.types import ASGIApp, Message, Receive, Scope, Send

MAX_MESSAGE_BODY = 40 * 1024 * 1024  # chống lạm dụng [Mục tiêu]; form web chặn ảnh quá cỡ trước
# Form web nhận 413 thì gửi lại phần chữ không kèm ảnh.
TOO_LARGE_VI = {
    "/api/messages": "Ảnh quá lớn: hãy gửi lại tin không kèm ảnh",
    "/api/attachments": "Ảnh quá lớn (tối đa 10 MB). Tin vẫn gửi được khi không có ảnh",
}
OWN_LIMIT = frozenset({"/api/messages/audio"})  # tự đọc theo khúc; tệp quá lớn vẫn được ghi nhận (AC-F20-10)


class BodyLimit:
    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http" or scope["path"] in OWN_LIMIT:
            await self.app(scope, receive, send)
            return
        declared = Headers(scope=scope).get("content-length", "")
        size = 0
        too_large = declared.isdecimal() and int(declared) > MAX_MESSAGE_BODY

        async def counted() -> Message:
            nonlocal size, too_large
            if not too_large:
                message = await receive()
                size += len(message.get("body", b""))
                too_large = size > MAX_MESSAGE_BODY
                if not too_large:
                    return message
            raise HTTPException(413, TOO_LARGE_VI.get(scope["path"], "Nội dung gửi lên quá lớn"))

        await self.app(scope, counted, send)
