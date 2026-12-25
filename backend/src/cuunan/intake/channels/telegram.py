"""Bộ nối Telegram, lấy cập nhật bằng long polling (F05 T030).

Theo tài liệu chính thức https://core.telegram.org/bots/api (tra 11/12/2026): ``getUpdates`` với ``offset`` = mã lớn nhất
đã nhận + 1 thì các cập nhật trước được coi là đã xác nhận; ``getFile`` rồi tải ``/file/bot<token>/<file_path>``, tối đa
20 MB; lỗi trả ``ok = false`` kèm ``error_code`` (403: người dùng chặn bot, 429: quá hạn mức, có
``parameters.retry_after`` là số giây phải chờ).
"""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING, Any, Protocol

from pydantic import SecretStr

from cuunan.comms.send_rate import RateLimitedError
from cuunan.domain.enums import Channel
from cuunan.domain.models import ReportedLocation
from cuunan.intake.channels.attachments import MAX_ATTACHMENT_BYTES, AttachmentKind
from cuunan.intake.channels.base import AttachmentIn, ChannelUpdate, label
from cuunan.intake.channels.download import DOWNLOAD_DEADLINE_S, stream_capped
from cuunan.intake.channels.quiet import quiet_http

if TYPE_CHECKING:
    from cuunan.comms.outbound import OutboundItem, SendOutcome

log = logging.getLogger(__name__)

# Gửi lại cũng không tới: tin sai dạng, người dùng chặn bot, cuộc trò chuyện không còn.
_PERMANENT = frozenset({400, 403, 404})
TOO_MANY_REQUESTS = 429


class TelegramError(Exception):
    """Bot API từ chối; chỉ mang tên hàm, mã lỗi và số giây Telegram bảo chờ (mã 429)."""

    def __init__(self, method: str, code: int, retry_after_s: float | None = None) -> None:
        super().__init__(f"Bot API {method}: error_code {code}")
        self.code = code
        self.retry_after_s = retry_after_s


class TelegramClient(Protocol):
    """Các lời gọi Bot API mà bộ nối dùng. Lỗi mạng ném ``ConnectionError``, bị từ chối ném ``TelegramError``."""

    def get_updates(self, offset: int | None, timeout_s: int) -> list[dict[str, Any]]: ...

    def get_file(self, file_id: str) -> bytes: ...

    def send_message(self, chat_id: str, text: str) -> None: ...


class TelegramHttpClient:
    """Máy khách Bot API thật qua HTTPS. Khóa chỉ nằm trong bộ nhớ; lỗi không mang đường dẫn."""

    allowed_updates: tuple[str, ...] = ("message", "edited_message")

    def __init__(
        self,
        token: SecretStr,
        *,
        base_url: str = "https://api.telegram.org",
        transport: Any = None,  # httpx.BaseTransport; kiểm thử truyền MockTransport, không mở mạng
    ) -> None:
        self._token = token
        self._base = base_url.rstrip("/")
        self._transport = transport

    def _call(self, method: str, params: dict[str, Any], timeout_s: float) -> Any:
        import httpx

        url = f"{self._base}/bot{self._token.get_secret_value()}/{method}"
        try:
            with quiet_http(), httpx.Client(transport=self._transport, timeout=timeout_s) as client:
                body = client.post(url, json=params).json()
        except (httpx.TransportError, ValueError) as exc:
            raise ConnectionError(f"Bot API {method}: {type(exc).__name__}") from None
        if not isinstance(body, dict) or not body.get("ok"):
            code = body.get("error_code") if isinstance(body, dict) else None
            more = body.get("parameters") if isinstance(body, dict) else None
            wait = more.get("retry_after") if isinstance(more, dict) else None
            raise TelegramError(
                method, code if isinstance(code, int) else 0, wait if isinstance(wait, int | float) else None
            )
        return body["result"]

    def get_updates(self, offset: int | None, timeout_s: int) -> list[dict[str, Any]]:
        params: dict[str, Any] = {"timeout": timeout_s, "allowed_updates": list(self.allowed_updates)}
        if offset is not None:
            params["offset"] = offset
        return self._call("getUpdates", params, timeout_s + 10)

    def get_file(self, file_id: str) -> bytes:
        import httpx

        info = self._call("getFile", {"file_id": file_id}, 30)
        if not isinstance(info, dict) or not info.get("file_path"):
            raise ConnectionError("tải tệp: Bot API không trả file_path")
        url = f"{self._base}/file/bot{self._token.get_secret_value()}/{info['file_path']}"
        with quiet_http(), httpx.Client(transport=self._transport, timeout=DOWNLOAD_DEADLINE_S) as client:
            return stream_capped(client, url)

    def send_message(self, chat_id: str, text: str) -> None:
        self._call("sendMessage", {"chat_id": chat_id, "text": text}, 30)


class TelegramAdapter:
    channel = Channel.TELEGRAM
    needs_internet = True

    def __init__(self, client: TelegramClient, *, simulated: bool = False) -> None:
        self._client = client
        self.simulated = simulated
        self._skipped_to = -1  # cập nhật không có nội dung nhận được (nhãn dán…) vẫn phải qua

    def poll(self, after: str | None, timeout_s: int) -> list[ChannelUpdate]:
        floor = max(int(after) if after else -1, self._skipped_to)
        raw = self._client.get_updates(floor + 1 if floor >= 0 else None, timeout_s)
        updates: list[ChannelUpdate] = []
        for item in sorted(raw, key=lambda item: int(item["update_id"])):
            update = self._parse(item)
            if update is not None:
                updates.append(update)
            elif not updates:
                # Offset xác nhận mọi cập nhật trước nó: chỉ bước qua khi phía trước không có tin chưa lưu.
                self._skipped_to = int(item["update_id"])
        return updates

    def send(self, item: OutboundItem, recipient: str) -> SendOutcome:
        try:
            self._client.send_message(recipient, item.message.body_vi)
        except TelegramError as exc:
            if exc.code == TOO_MANY_REQUESTS:
                raise RateLimitedError(exc.retry_after_s) from None
            return "loi_han" if exc.code in _PERMANENT else "loi_tam"
        except ConnectionError:
            return "loi_tam"
        return "da_gui"

    def _parse(self, item: dict[str, Any]) -> ChannelUpdate | None:
        message = item.get("message") or item.get("edited_message")
        if not isinstance(message, dict):
            return None
        text = message.get("text") or message.get("caption") or ""
        location = None
        if isinstance(loc := message.get("location"), dict):
            location = ReportedLocation(
                lat=loc["latitude"],
                lon=loc["longitude"],
                accuracy_m=loc.get("horizontal_accuracy") or None,
                source="pin",
            )
        files: list[tuple[dict[str, Any], AttachmentKind]] = []
        if isinstance(photos := message.get("photo"), list) and photos and isinstance(photos[-1], dict):
            files.append((photos[-1], "image"))  # cỡ lớn nhất ở cuối danh sách
        if isinstance(voice := message.get("voice"), dict):
            files.append((voice, "voice"))
        attachments: list[AttachmentIn] = []
        missing: list[str] = []
        for meta, kind in files:
            if (meta.get("file_size") or 0) > MAX_ATTACHMENT_BYTES:  # Bot API báo cỡ trước: không tải
                missing.append(label(kind, "quá lớn, không nhận được"))
                continue
            try:
                attachments.append(
                    AttachmentIn(data=self._client.get_file(str(meta["file_id"])), kind_hint=kind)
                )
            except Exception as exc:  # một tệp hỏng không làm mất tin hay tắc cả lô
                log.warning("kênh telegram: không tải được tệp %s (%s)", kind, type(exc).__name__)
                missing.append(label(kind, "không tải được"))
        if not (text.strip() or location or attachments or missing):
            return None
        chat = message.get("chat") or {}
        return ChannelUpdate(
            channel=self.channel,
            update_id=str(item["update_id"]),
            text=text,
            pinned_location=location,
            attachments=tuple(attachments),
            sender_contact=str(chat["id"]) if "id" in chat else None,
            missing=tuple(missing),
        )
