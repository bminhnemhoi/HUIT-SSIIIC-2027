"""Bộ nối bot long polling với con trỏ bền (F05 T030; contracts/channel-adapter.md "Vòng lặp của bộ nối").

Nền tảng theo research.md Q1 (mặc định khi chưa có trả lời): Telegram, lấy cập nhật bằng ``getUpdates``. Cách gọi theo
tài liệu chính thức https://core.telegram.org/bots/api (tra 11/12/2026): ``offset`` = mã cập nhật lớn nhất đã nhận + 1 thì
các cập nhật trước được coi là đã xác nhận; ``getFile`` rồi tải ``/file/bot<token>/<file_path>``, tối đa 20 MB.

Con trỏ chỉ được ghi SAU khi cổng đã lưu tin. Dừng giữa hai bước thì lần sau nhận lại cập nhật đó và cổng bỏ qua bản lặp
theo idempotency (channel, update_id): không thiếu, không trùng (AC-F05-13).
"""

from __future__ import annotations

import json
import logging
import os
import tempfile
import threading
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any, Protocol

from pydantic import SecretStr

from cuunan.config import OperatingMode
from cuunan.domain.enums import ActorKind, Channel
from cuunan.domain.models import CitizenMessage, ReportedLocation
from cuunan.intake.channels.attachments import MAX_ATTACHMENT_BYTES, AttachmentKind
from cuunan.intake.channels.base import (
    UNREADABLE_LABEL,
    AttachmentIn,
    ChannelAdapter,
    ChannelGateway,
    ChannelUpdate,
    SendResult,
    rejected_label,
)
from cuunan.intake.channels.download import DOWNLOAD_DEADLINE_S, stream_capped

log = logging.getLogger(__name__)
# Đường dẫn Bot API chứa token (/bot<token>/...); httpx và httpcore ghi đường dẫn đầy đủ ở mức INFO/DEBUG.
# Giữ hai logger này ở WARNING để tiến trình bật INFO cũng không làm lộ token ra nhật ký.
logging.getLogger("httpx").setLevel(logging.WARNING)
logging.getLogger("httpcore").setLevel(logging.WARNING)

BACKOFF_S = (1, 2, 4, 8, 16, 32, 60)
CHANNEL_ERROR_AFTER = 3  # lỗi liên tiếp thì ghi sổ cái để bàn trực thấy
TELEGRAM_DOWNLOAD_MAX = 20 * 1024 * 1024  # giới hạn getFile của Bot API


class CursorStore(Protocol):
    def load(self, channel: Channel) -> str | None: ...

    def save(self, channel: Channel, update_id: str) -> None: ...


class MemoryCursorStore:
    def __init__(self) -> None:
        self._cursors: dict[Channel, str] = {}

    def load(self, channel: Channel) -> str | None:
        return self._cursors.get(channel)

    def save(self, channel: Channel, update_id: str) -> None:
        self._cursors[channel] = update_id


class JsonCursorStore:
    """Con trỏ trong một tệp JSON, ghi nguyên tử (tệp tạm rồi đổi tên). Bảng ``channel_cursor`` thay thế khi có Postgres."""

    def __init__(self, path: Path) -> None:
        self._path = path
        self._lock = threading.Lock()

    def _read(self) -> dict[str, str]:
        try:
            return json.loads(self._path.read_text(encoding="utf-8"))
        except FileNotFoundError:
            return {}

    def load(self, channel: Channel) -> str | None:
        with self._lock:
            return self._read().get(channel.value)

    def save(self, channel: Channel, update_id: str) -> None:
        with self._lock:
            data = self._read() | {channel.value: update_id}
            self._path.parent.mkdir(parents=True, exist_ok=True)
            fd, tmp = tempfile.mkstemp(dir=self._path.parent, prefix=".cursor-")
            try:
                with os.fdopen(fd, "w", encoding="utf-8") as handle:
                    json.dump(data, handle)
                os.replace(tmp, self._path)
            except BaseException:
                Path(tmp).unlink(missing_ok=True)
                raise


def _order(update_id: str) -> tuple[int, int | str]:
    return (0, int(update_id)) if update_id.lstrip("-").isdigit() else (1, update_id)


class BotPoller:
    """Vòng lặp lấy cập nhật của một bộ nối. Lỗi mạng: chờ lùi dần 1, 2, 4 … tối đa 60 giây."""

    def __init__(
        self,
        adapter: ChannelAdapter,
        gateway: ChannelGateway,
        cursors: CursorStore,
        *,
        sleep: Callable[[float], None] = time.sleep,
        timeout_s: int = 30,
        mode: Callable[[], OperatingMode] | None = None,
    ) -> None:
        self._adapter = adapter
        self._gateway = gateway
        self._cursors = cursors
        self._sleep = sleep
        self._timeout_s = timeout_s
        self._mode = mode or (lambda: gateway.center.settings.mode)

    def poll_once(self) -> int:
        """Một lượt: việc treo, lấy, đưa vào cổng (cổng ghi sổ bền trước), ghi con trỏ, xác nhận. Trả số cập nhật đã lấy."""
        channel = self._adapter.channel
        self._gateway.pump(
            self._adapter
        )  # việc treo: nhận lại sau khởi động lại, thử lại trả lời, chuyển tiếp
        updates = self._adapter.poll(self._cursors.load(channel), self._timeout_s)
        for update in sorted(updates, key=lambda u: _order(u.update_id)):
            self._gateway.accept(update, self._adapter)
            self._cursors.save(channel, update.update_id)  # SAU khi cổng đã lưu tin
            self._adapter.acknowledge(update.update_id)
        return len(updates)

    def _record_error(self, exc: Exception, failures: int) -> None:
        center = self._gateway.center
        center.ledger.append(
            actor_kind=ActorKind.SYSTEM,
            actor_id="cong-tiep-nhan",
            action="MSG:CHANNEL_ERROR",
            payload={
                "channel": self._adapter.channel.value,
                "error_type": type(exc).__name__,
                "consecutive_failures": failures,
                "simulated": self._adapter.simulated,
            },
            at=center.now(),
        )

    def run(
        self,
        stop: threading.Event | None = None,
        *,
        max_rounds: int | None = None,
        stop_when_idle: bool = False,
    ) -> int:
        """Lặp tới khi ``stop`` được đặt. Chế độ OFFLINE với kênh cần Internet: dừng poll, giữ con trỏ, trả về ngay."""
        total = failures = rounds = 0
        while (stop is None or not stop.is_set()) and (max_rounds is None or rounds < max_rounds):
            rounds += 1
            if self._adapter.needs_internet and self._mode() == OperatingMode.OFFLINE:
                log.info(
                    "chế độ OFFLINE: dừng lấy cập nhật kênh %s, giữ con trỏ", self._adapter.channel.value
                )
                return total
            try:
                count = self.poll_once()
            except Exception as exc:  # luồng poll không được chết im lặng; con trỏ đứng yên ở tin cuối đã lưu
                delay = BACKOFF_S[min(failures, len(BACKOFF_S) - 1)]
                failures += 1
                network = isinstance(exc, ConnectionError | TimeoutError)
                log.warning(
                    "kênh %s %s (%s), thử lại sau %s giây",
                    self._adapter.channel.value,
                    "mất kết nối" if network else "lỗi khi nhận cập nhật",
                    type(exc).__name__,  # chỉ loại lỗi: thông điệp có thể mang nội dung tin
                    delay,
                )
                if failures == CHANNEL_ERROR_AFTER:
                    self._record_error(exc, failures)
                self._sleep(delay)
                continue
            failures = 0
            total += count
            if count == 0 and stop_when_idle:
                break
        return total


class TelegramClient(Protocol):
    """Các lời gọi Bot API mà bộ nối dùng. Lỗi mạng ném ``ConnectionError``."""

    def get_updates(self, offset: int | None, timeout_s: int) -> list[dict[str, Any]]: ...

    def get_file(self, file_id: str) -> bytes: ...

    def send_message(self, chat_id: str, message: CitizenMessage) -> None: ...


class TelegramHttpClient:
    """Máy khách Bot API thật qua HTTPS. Token chỉ nằm trong bộ nhớ; lỗi chỉ mang tên loại lỗi, không mang đường dẫn."""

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

    def _request(self, method: str, url: str, timeout_s: float, **kwargs: Any) -> Any:
        import httpx

        with httpx.Client(transport=self._transport, timeout=timeout_s) as client:
            return client.request(method, url, **kwargs)

    def _call(self, method: str, params: dict[str, Any], timeout_s: float) -> Any:
        import httpx

        url = f"{self._base}/bot{self._token.get_secret_value()}/{method}"
        try:
            body = self._request("POST", url, timeout_s, json=params).json()
        except (httpx.TransportError, ValueError) as exc:
            raise ConnectionError(f"Bot API {method}: {type(exc).__name__}") from None
        if not body.get("ok"):
            raise ConnectionError(f"Bot API {method}: error_code {body.get('error_code')}")
        return body["result"]

    def get_updates(self, offset: int | None, timeout_s: int) -> list[dict[str, Any]]:
        params: dict[str, Any] = {"timeout": timeout_s, "allowed_updates": ["message"]}
        if offset is not None:
            params["offset"] = offset
        return self._call("getUpdates", params, timeout_s + 10)

    def get_file(self, file_id: str) -> bytes:
        import httpx

        info = self._call("getFile", {"file_id": file_id}, 30)
        if not isinstance(info, dict) or not info.get("file_path"):
            raise ConnectionError("tải tệp: Bot API không trả file_path")
        url = f"{self._base}/file/bot{self._token.get_secret_value()}/{info['file_path']}"
        with httpx.Client(transport=self._transport, timeout=DOWNLOAD_DEADLINE_S) as client:
            return stream_capped(client, url)  # không giải nén, chặn cỡ trước khi nối, hạn tổng

    def send_message(self, chat_id: str, message: CitizenMessage) -> None:
        self._call("sendMessage", {"chat_id": chat_id, "text": message.body_vi}, 30)


class TelegramBotAdapter:
    """Bộ nối Telegram; với ``FakeBotServer`` làm máy khách thì là bản giả lập (nhãn "mô phỏng")."""

    channel = Channel.TELEGRAM
    needs_internet = True

    def __init__(self, client: TelegramClient, *, simulated: bool = False) -> None:
        self._client = client
        self.simulated = simulated
        self._skipped_to: int | None = None  # cập nhật không có nội dung nhận được (sticker…) vẫn phải qua

    def poll(self, after: str | None, timeout_s: int) -> list[ChannelUpdate]:
        floor = max(int(after) if after else -1, self._skipped_to if self._skipped_to is not None else -1)
        raw = self._client.get_updates(floor + 1 if floor >= 0 else None, timeout_s)
        updates: list[ChannelUpdate] = []
        for item in sorted(raw, key=lambda item: int(item["update_id"])):
            update = self._parse(item)
            if update is not None:
                updates.append(update)
            elif not updates:
                # Offset xác nhận mọi cập nhật trước nó, kể cả tin mà cổng chưa lưu.
                self._skipped_to = int(item["update_id"])
        return updates

    def acknowledge(self, update_id: str) -> None:
        """Long polling: lần poll sau với offset = update_id + 1 là xác nhận; không cần lời gọi riêng."""

    def send(
        self, message: CitizenMessage, recipient: str, *, idempotency_key: str | None = None
    ) -> SendResult:
        del idempotency_key  # Bot API không nhận khóa idempotency
        try:
            self._client.send_message(recipient, message)
        except ConnectionError as exc:
            return SendResult(ok=False, error=type(exc).__name__)
        return SendResult(ok=True)

    def _parse(self, item: dict[str, Any]) -> ChannelUpdate | None:
        message = item.get("message") or item.get("edited_message")
        if not isinstance(message, dict):
            return None
        text = message.get("text") or message.get("caption") or ""
        location = None
        if isinstance(loc := message.get("location"), dict):
            accuracy = loc.get("horizontal_accuracy")
            location = ReportedLocation(
                lat=loc["latitude"], lon=loc["longitude"], accuracy_m=accuracy or None, source="pin"
            )
        attachments: list[AttachmentIn] = []
        rejected: list[str] = []
        labels: list[str] = []
        files: list[tuple[dict[str, Any], AttachmentKind, str | None]] = []
        if isinstance(photos := message.get("photo"), list) and photos and isinstance(photos[-1], dict):
            files.append((photos[-1], "image", None))  # cỡ lớn nhất ở cuối danh sách
        if isinstance(voice := message.get("voice"), dict):
            files.append((voice, "voice", voice.get("mime_type")))
        for meta, kind, declared in files:
            # Rà soát vòng 7, phát hiện 2 và 3: một tệp hỏng hay quá lớn không làm mất tin hay tắc cả lô.
            size = meta.get("file_size") or 0
            if size > MAX_ATTACHMENT_BYTES:  # biết cỡ trước: không tải (Bot API cũng không cho tải quá 20 MB)
                rejected.append("tệp lớn hơn 20 MB" if size > TELEGRAM_DOWNLOAD_MAX else "tệp lớn hơn 10 MB")
                labels.append(rejected_label(kind, too_large=True))
                continue
            try:
                data = self._client.get_file(str(meta["file_id"]))
            except Exception as exc:  # lỗi tải một tệp: tin vẫn nhận với nhãn
                log.warning("kênh telegram: không tải được tệp %s (%s)", kind, type(exc).__name__)
                labels.append(UNREADABLE_LABEL[kind])
                continue
            attachments.append(AttachmentIn(data=data, declared_type=declared, kind_hint=kind))
        if not text.strip() and not attachments:
            text = " ".join(labels)
        if not text.strip() and location is None and not attachments and not rejected:
            return None
        chat = message.get("chat") or {}
        return ChannelUpdate(
            channel=self.channel,
            update_id=str(item["update_id"]),
            text=text,
            pinned_location=location,
            attachments=tuple(attachments),
            sender_contact=str(chat["id"]) if "id" in chat else None,
            rejected=tuple(rejected),
        )
