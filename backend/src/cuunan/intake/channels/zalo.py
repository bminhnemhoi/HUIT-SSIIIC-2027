"""Bộ nối Zalo Bot của nhóm (F05 Q1, Zalo Bot Platform).

Theo tài liệu chính thức tra 11/12/2026 (https://bot.zapps.me/docs, research.md mục "Q1: Zalo Bot của nhóm"):

- Gọi ``POST https://bot-api.zaloplatforms.com/bot<token>/<hàm>``, thân JSON. Token nằm trong đường dẫn: không ghi URL
  vào nhật ký (logger httpx, httpcore ở WARNING), lỗi chỉ mang tên hàm và mã lỗi.
- ``getUpdates`` long polling, chỉ có tham số ``timeout``, mỗi lần trả MỘT sự kiện, không có ``offset``; 408 là hết giờ
  chờ, không phải lỗi. Khóa idempotency lấy từ ``message.message_id``.
- Ảnh là ``photo_url``, thoại là ``voice_url``, tệp là ``file_url``: tải ngay (URL không bảo đảm còn hạn) vào kho đính kèm.
- Không có sự kiện hay trường vị trí: Zalo Bot không cho ghim vị trí.
- ``sendMessage`` với ``chat_id``, ``text`` 1–2000 ký tự; 422 (không được gửi tới chat này), 429 (hết hạn mức tháng).

Tài liệu không nói sự kiện có bị xóa sau khi lấy không. Đã lấy được sự kiện thì bộ nối không ném lỗi nữa (tải tệp hỏng
vẫn trả cập nhật với nhãn), để tin không mất vì lỗi sau bước lấy.
"""

from __future__ import annotations

import logging
from datetime import UTC, datetime
from typing import TYPE_CHECKING, Any, Protocol
from urllib.parse import urlsplit

from pydantic import SecretStr

from cuunan.comms.send_rate import RateLimitedError
from cuunan.domain.enums import Channel
from cuunan.intake.channels.attachments import AttachmentKind
from cuunan.intake.channels.base import AttachmentIn, ChannelUpdate, label
from cuunan.intake.channels.download import DOWNLOAD_DEADLINE_S, stream_capped
from cuunan.intake.channels.quiet import quiet_http

if TYPE_CHECKING:
    from cuunan.comms.outbound import OutboundItem, SendOutcome

log = logging.getLogger(__name__)

ZALO_API_BASE = "https://bot-api.zaloplatforms.com"
ZALO_TEXT_MAX = 2000
ZALO_TIMEOUT_CODE = 408
# Gửi lại cũng không tới: tin sai dạng, khóa sai, không được gửi tới chat này.
_PERMANENT = frozenset({400, 401, 403, 404, 422})
ZALO_QUOTA_CODE = 429  # hết hạn mức: tin nằm chờ, không tính là một lần gửi hỏng


class ZaloSendError(Exception):
    """``sendMessage`` bị từ chối; ``code`` là mã lỗi của Zalo (422, 429…)."""

    def __init__(self, code: int) -> None:
        super().__init__(f"sendMessage: error_code {code}")
        self.code = code


class ZaloClient(Protocol):
    def get_update(self, timeout_s: int) -> dict[str, Any] | None:
        """Một sự kiện, hoặc ``None`` khi hết giờ chờ (408). Lỗi mạng hay lỗi khác: ``ConnectionError``."""
        ...

    def download(self, url: str) -> bytes: ...

    def send_message(self, chat_id: str, text: str) -> None: ...


class ZaloHttpClient:
    """Máy khách Zalo Bot API qua HTTPS bằng httpx. ``transport`` để kiểm thử và bản giả lập, không mở mạng."""

    def __init__(
        self,
        token: SecretStr,
        *,
        base_url: str = ZALO_API_BASE,
        transport: Any = None,  # httpx.BaseTransport
    ) -> None:
        self._token = token
        self._base = base_url.rstrip("/")
        self._transport = transport

    def _client(self, timeout_s: float) -> Any:
        import httpx

        return httpx.Client(transport=self._transport, timeout=timeout_s)

    def _call(self, method: str, params: dict[str, Any], timeout_s: float) -> tuple[int | None, Any]:
        """(mã lỗi hoặc ``None``, ``result``). Lỗi kết nối và phản hồi không phải JSON: ``ConnectionError``."""
        import httpx

        url = f"{self._base}/bot{self._token.get_secret_value()}/{method}"
        try:
            with quiet_http(), self._client(timeout_s) as client:
                response = client.post(url, json=params)
            body = response.json()
        except (httpx.TransportError, ValueError) as exc:
            raise ConnectionError(f"Zalo Bot API {method}: {type(exc).__name__}") from None
        if not isinstance(body, dict):
            raise ConnectionError(f"Zalo Bot API {method}: phản hồi không đúng dạng")
        if body.get("ok") is True:
            return None, body.get("result")
        code = body.get("error_code")
        # Tài liệu không nói mã lỗi nằm ở mã HTTP hay ở error_code: nhận cả hai.
        return (code if isinstance(code, int) else response.status_code), None

    def get_update(self, timeout_s: int) -> dict[str, Any] | None:
        code, result = self._call("getUpdates", {"timeout": str(timeout_s)}, timeout_s + 10)
        if code == ZALO_TIMEOUT_CODE:
            return None
        if code is not None:
            raise ConnectionError(f"Zalo Bot API getUpdates: error_code {code}")
        return result if isinstance(result, dict) else None

    def download(self, url: str) -> bytes:
        """Tải tệp có giới hạn (``download.stream_capped``); chỉ nhận đường dẫn https."""
        if urlsplit(url).scheme != "https":
            raise ConnectionError("tải tệp: chỉ nhận đường dẫn https")
        with quiet_http(), self._client(DOWNLOAD_DEADLINE_S) as client:
            return stream_capped(client, url)

    def send_message(self, chat_id: str, text: str) -> None:
        code, _ = self._call("sendMessage", {"chat_id": chat_id, "text": text}, 30)
        if code is not None:
            raise ZaloSendError(code)


class ZaloAdapter:
    """Bộ nối Zalo Bot; với máy chủ giả lập làm transport thì là bản giả lập (nhãn "mô phỏng")."""

    channel = Channel.ZALO
    needs_internet = True

    def __init__(self, client: ZaloClient, *, simulated: bool = False) -> None:
        self._client = client
        self.simulated = simulated

    def poll(self, after: str | None, timeout_s: int) -> list[ChannelUpdate]:
        """Zalo không có ``offset``: ``after`` không dùng; mỗi lượt nhiều nhất một cập nhật."""
        del after
        event = self._client.get_update(timeout_s)
        if event is None:
            return []
        update = self._parse(event)
        return [update] if update is not None else []

    def send(self, item: OutboundItem, recipient: str) -> SendOutcome:
        try:
            self._client.send_message(
                recipient, item.message.body_vi
            )  # mẫu tin ≤ 500 ký tự, giới hạn Zalo là 2000
        except ZaloSendError as exc:
            if exc.code == ZALO_QUOTA_CODE:
                raise RateLimitedError from None
            return "loi_han" if exc.code in _PERMANENT else "loi_tam"
        except ConnectionError:
            return "loi_tam"
        return "da_gui"

    def _fetch(self, url: Any, kind: AttachmentKind) -> tuple[AttachmentIn | None, str | None]:
        """(tệp, nhãn khi không tải được). Không ném lỗi: sự kiện đã lấy thì tin phải tới cổng."""
        if not isinstance(url, str) or not url:
            return None, label(kind, "không tải được")
        try:
            return AttachmentIn(data=self._client.download(url), kind_hint=kind), None
        except Exception as exc:  # sự kiện đã lấy: lỗi tải không được làm mất tin
            log.warning("kênh zalo: không tải được tệp %s (%s)", kind, type(exc).__name__)
            return None, label(kind, "không tải được")

    def _parse(self, event: dict[str, Any]) -> ChannelUpdate | None:
        name = event.get("event_name")
        message = event.get("message")
        if not isinstance(message, dict) or not message.get("message_id"):
            log.warning("kênh zalo: sự kiện %s không có message_id, bỏ qua", name)
            return None
        text = ""
        unsupported = False
        files: list[tuple[Any, AttachmentKind]] = []
        match name:
            case "message.text.received":
                text = str(message.get("text") or "")
            case "message.image.received":
                text = str(message.get("caption") or "")
                files.append((message.get("photo_url"), "image"))
            case "message.voice.received":
                files.append((message.get("voice_url"), "voice"))
            case "message.file.received":
                files.append((message.get("file_url"), "file"))  # không lấy tên tệp: có thể mang tên người
            case "message.link.received":
                parts = (message.get("caption"), message.get("link_url"))
                text = " ".join(str(p) for p in parts if p)
            case "message.unsupported.received":
                unsupported = True
            case "message.sticker.received":
                return None  # không có nội dung để nhận
            case _:
                log.warning("kênh zalo: loại sự kiện chưa hỗ trợ %s, bỏ qua", name)
                return None
        attachments: list[AttachmentIn] = []
        missing: list[str] = []
        for url, kind in files:
            item, problem = self._fetch(url, kind)
            if item is not None:
                attachments.append(item)
            elif problem is not None:
                missing.append(problem)
        if not (text.strip() or attachments or missing or unsupported):
            return None
        chat = message.get("chat") if isinstance(message.get("chat"), dict) else {}
        sender = (chat or {}).get("id")
        return ChannelUpdate(
            channel=self.channel,
            update_id=str(message["message_id"]),
            text=text,
            attachments=tuple(attachments),
            sender_contact=str(sender) if sender else None,
            provider_time=_provider_time(message.get("date")),
            unsupported=unsupported,
            missing=tuple(missing),
        )


def _provider_time(value: Any) -> datetime | None:
    """``date`` của Zalo tính bằng mili giây từ mốc Unix."""
    if isinstance(value, int) and not isinstance(value, bool) and value > 0:
        return datetime.fromtimestamp(value / 1000, tz=UTC)
    return None
