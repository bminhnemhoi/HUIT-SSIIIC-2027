"""Bộ nối kênh thật của đội: một bot Telegram riêng gửi thẻ và nhận nút bấm (F15 T025; contracts/task-card-api.md mục 5).

Tắt mặc định. Chỉ chạy khi ``CUUNAN_TEAM_CHANNEL=telegram``, có khóa bot riêng, bật đăng nhập và chế độ là ONLINE; chế độ
khác thì không có lời gọi nào ra ngoài và thẻ mang cờ "đội chưa nhận qua kênh nhắn tin". Bot này tách khỏi bot nhận tin
của người dân (F05): Telegram giao mỗi cập nhật cho đúng một nơi lấy, dùng chung thì mất tin kêu cứu.

Dùng lại của F05: máy khách Bot API (khóa không lọt vào nhật ký hay lỗi), vòng lặp lấy cập nhật và con trỏ bền. Người bấm
được nhận ra theo ``telegram_id`` của tài khoản đội trưởng (F26). Nút đi qua ``CommandCenter.team_channel_reply``, cùng
luật với trang hiện trường; bộ nối không tự đổi trạng thái nào.
"""

from __future__ import annotations

import logging
import threading
from collections import OrderedDict
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass
from typing import Any

from cuunan.auth.accounts import Account, AccountBook
from cuunan.cards.builder import TaskCard
from cuunan.cards.channel import ACTIONS, DeliveryResult, TeamLink, card_message
from cuunan.config import OperatingMode
from cuunan.domain.enums import Channel, Role, TeamActionStatus
from cuunan.domain.models import DRILL_LINE_VI
from cuunan.intake.channels.poller import ChannelPoller, CursorStore, JsonCursorStore, MemoryCursorStore
from cuunan.intake.channels.telegram import TelegramError, TelegramHttpClient
from cuunan.service.center import CommandCenter, TeamActionError

log = logging.getLogger(__name__)

SEND_TIMEOUT_S = 10.0
SEND_EVERY_S = 1.0
NOTE_MAX = 300  # như ``TeamUpdateIn.note``
_TOAST_MAX = 200  # Bot API: chữ của answerCallbackQuery
_KEY_LEN = 40  # Bot API: callback_data tối đa 64 byte, mã thẻ dài 69
_ASKED_MAX = 200
DRILL_VI = DRILL_LINE_VI  # FR-014
ACTION_VI: dict[TeamActionStatus, str] = {
    "nhan": "Nhận",
    "da_toi": "Đã tới",
    "da_an_toan": "Đã đưa ra an toàn",
    "khong_tiep_can": "Không tiếp cận được",
}
_ACTION_OF: dict[str, TeamActionStatus] = {a: a for a in ACTIONS}
BUTTON_GONE_VI = "Nút này không còn dùng được. Xem thẻ mới nhất hoặc gọi bàn trực."
NOT_RECORDED_VI = "Chưa ghi được. Bấm lại hoặc gọi bàn trực."
NOT_READ_VI = "Bàn trực không đọc tin gửi ở đây. Hãy bấm nút trên thẻ hoặc gọi bàn trực."


class TeamBotClient(TelegramHttpClient):
    """Bot API cho thẻ của đội: tin có nút, câu hỏi lý do, trả lời lần bấm nút."""

    allowed_updates = ("message", "callback_query")

    def send_card(self, chat_id: str, text: str, buttons: Iterable[tuple[str, str]] = ()) -> None:
        params: dict[str, Any] = {"chat_id": chat_id, "text": text}
        if rows := [[{"text": label, "callback_data": data}] for label, data in buttons]:
            params["reply_markup"] = {"inline_keyboard": rows}
        self._call("sendMessage", params, SEND_TIMEOUT_S)

    def ask(self, chat_id: str, text: str) -> int:
        """Gửi câu hỏi mở sẵn ô trả lời; trả mã tin, để biết câu trả lời thuộc thẻ nào."""
        params = {"chat_id": chat_id, "text": text, "reply_markup": {"force_reply": True}}
        return int(self._call("sendMessage", params, SEND_TIMEOUT_S)["message_id"])

    def answer(self, callback_id: str, text: str, *, alert: bool) -> None:
        params = {"callback_query_id": callback_id, "text": text[:_TOAST_MAX], "show_alert": alert}
        self._call("answerCallbackQuery", params, SEND_TIMEOUT_S)


@dataclass(frozen=True, slots=True)
class TeamUpdate:
    """Một cập nhật của bot đội. Chỉ sống trong bộ nhớ, không vào nhật ký."""

    update_id: str
    sender: str = ""
    callback_id: str | None = None  # có giá trị khi là lần bấm nút
    data: str = ""
    text: str = ""
    reply_to: int | None = None


def _parse(item: Mapping[str, Any]) -> TeamUpdate:
    """Cập nhật không dùng được cho bản ghi rỗng, để con trỏ vẫn đi qua."""
    update_id = str(item["update_id"])
    if isinstance(press := item.get("callback_query"), dict):
        return TeamUpdate(
            update_id, str(press["from"]["id"]), callback_id=str(press["id"]), data=str(press.get("data", ""))
        )
    message = item.get("message")
    if not isinstance(message, dict) or (message.get("chat") or {}).get("type") != "private":
        return TeamUpdate(update_id)
    replied = message.get("reply_to_message")
    return TeamUpdate(
        update_id,
        str((message.get("from") or {}).get("id", "")),
        text=str(message.get("text") or ""),
        reply_to=int(replied["message_id"]) if isinstance(replied, dict) else None,
    )


def team_links(accounts: Iterable[Account], *, actual_operation: bool) -> dict[str, TeamLink]:
    """Mã Telegram → đội trưởng, theo tài khoản F26 còn dùng được. Hai tài khoản chung một mã thì từ chối: không biết
    người bấm nút đang nói cho đội nào."""
    links: dict[str, TeamLink] = {}
    for account in accounts:
        usable = not account.disabled and not (account.is_demo and actual_operation)
        if account.telegram_id is None or account.team_id is None or Role.DOI_TRUONG not in account.roles:
            continue
        if not usable:
            continue
        if (other := links.get(account.telegram_id)) is not None:
            raise ValueError(
                f"tài khoản {other.user_id} và {account.user_id} có chung một mã Telegram; mỗi mã chỉ gắn một đội trưởng"
            )
        links[account.telegram_id] = TeamLink(account.user_id, account.team_id)
    return links


class TelegramTeamChannel:
    """Cổng ``TeamChannel`` qua bot Telegram. ``is_open`` sai thì không gọi ra ngoài."""

    simulated = False
    channel = Channel.TELEGRAM
    needs_internet = True

    def __init__(
        self,
        client: TeamBotClient,
        links: Mapping[str, TeamLink],
        *,
        is_open: Callable[[], bool],
        is_drill: Callable[[], bool],
    ) -> None:
        self.client = client
        self.is_open = is_open
        self._links = dict(links)
        self._is_drill = is_drill

    def send_card(self, card: TaskCard) -> DeliveryResult:
        key = card.card_id.removeprefix("card-")[:_KEY_LEN]
        return self._send(card, [(ACTION_VI[a], f"{a}:{key}") for a in ACTIONS])

    def revoke_card(self, card: TaskCard) -> DeliveryResult:
        return self._send(card, [])

    def link(self, sender_ref: str) -> TeamLink | None:
        return self._links.get(sender_ref)

    def _send(self, card: TaskCard, buttons: list[tuple[str, str]]) -> DeliveryResult:
        """Gửi cho mọi đội trưởng của đội; một người nhận được là đội đã nhận."""
        if not self.is_open():
            return DeliveryResult(delivered=False, simulated=False, error="khong_o_che_do_ONLINE")
        people = [ref for ref, link in self._links.items() if link.team_id == card.team_id]
        text = card_message(card)
        if self._is_drill() and not card.drill:  # thẻ lập trước khi có cờ ``drill``
            text = f"{DRILL_VI}\n{text}"
        delivered, error = False, None if people else "chua_lien_ket"
        for chat_id in people:
            try:
                self.client.send_card(chat_id, text, buttons)
                delivered = True
            except (ConnectionError, TelegramError) as exc:
                error = type(exc).__name__
        return DeliveryResult(delivered=delivered, simulated=False, error=None if delivered else error)

    def poll(self, after: str | None, timeout_s: int) -> list[TeamUpdate]:
        raw = self.client.get_updates(int(after) + 1 if after else None, timeout_s)
        return [_parse(item) for item in sorted(raw, key=lambda item: int(item["update_id"]))]


class TeamReplies:
    """Đưa nút bấm và lý do của đội trưởng vào ``team_channel_reply``, rồi nói lại cho người bấm biết kết quả."""

    def __init__(self, center: CommandCenter, channel: TelegramTeamChannel) -> None:
        self.center = center
        self._channel = channel
        # (người bấm, mã câu hỏi) → thẻ đang chờ lý do. Khởi động lại thì mất: đội trưởng bấm lại nút.
        self._asked: OrderedDict[tuple[str, int], str] = OrderedDict()

    def accept(self, update: TeamUpdate, *, simulated: bool) -> None:
        del simulated
        if update.sender and (link := self._channel.link(update.sender)) is not None:
            with self.center.store.lock:  # đội trưởng bấm hay nhắn gì cũng là đội còn liên lạc được
                self.center.team_contact.heard(link.team_id, "kenh_nhan_tin")
        if update.callback_id is not None:
            self._pressed(update)
        elif update.sender and self._channel.link(update.sender) is not None:
            self._wrote(update)

    def _pressed(self, update: TeamUpdate) -> None:
        status, _, key = update.data.partition(":")
        card_id = self._card_id(key)
        action = _ACTION_OF.get(status)
        if action is None or card_id is None:
            if self._channel.link(update.sender) is not None:
                self._tell(update, BUTTON_GONE_VI, alert=True)
            return
        self._act(update, card_id, action)

    def _wrote(self, update: TeamUpdate) -> None:
        asked = (update.sender, update.reply_to) if update.reply_to is not None else None
        card_id = self._asked.get(asked) if asked is not None else None
        if asked is None or card_id is None or not update.text.strip():
            self._tell(update, NOT_READ_VI)
        elif self._act(update, card_id, "khong_tiep_can", update.text.strip()[:NOTE_MAX]):
            del self._asked[asked]

    def _act(self, update: TeamUpdate, card_id: str, action: TeamActionStatus, note: str = "") -> bool:
        """``True`` khi bàn trực đã trả lời dứt khoát. Lỗi bất ngờ không làm tắc nút của các đội khác: báo người bấm là
        chưa ghi được, để họ bấm lại."""
        try:
            done = self.center.team_channel_reply(
                card_id, action, update.sender, note, client_action_id=f"telegram:{update.update_id}"
            )
        except TeamActionError as exc:
            if exc.code == "TEAM:THIEU_GHI_CHU":
                self._ask_reason(update, card_id, str(exc))
                return False
            self._tell(update, str(exc), alert=True)
            return True
        except Exception as exc:  # thông điệp lỗi có thể mang nội dung tin
            log.error("nút của đội qua kênh nhắn tin lỗi (%s)", type(exc).__name__)
            self._tell(update, NOT_RECORDED_VI, alert=True)
            return False
        if done is not None:  # ``None``: người gửi chưa liên kết, đã ghi AUTH:TU_CHOI, không trả lời
            self._tell(update, f"Đã ghi: {ACTION_VI[action]}.")
        return True

    def _ask_reason(self, update: TeamUpdate, card_id: str, question: str) -> None:
        try:
            self._asked[update.sender, self._channel.client.ask(update.sender, question)] = card_id
        except (ConnectionError, TelegramError):
            self._tell(update, NOT_RECORDED_VI, alert=True)
            return
        while len(self._asked) > _ASKED_MAX:
            self._asked.popitem(last=False)
        self._tell(update, question)

    def _card_id(self, key: str) -> str | None:
        if len(key) != _KEY_LEN:
            return None
        with self.center.store.lock:
            found = [c for c in self.center.store.cards if c.startswith(f"card-{key}")]
        return found[0] if len(found) == 1 else None

    def _tell(self, update: TeamUpdate, text: str, *, alert: bool = False) -> None:
        """Việc đã ghi hay chưa không phụ thuộc lời báo này, nên lỗi gửi chỉ ghi log."""
        client = self._channel.client
        try:
            if update.callback_id is not None:
                try:
                    client.answer(update.callback_id, text, alert=alert)
                    return
                except TelegramError:  # quá lâu sau lần bấm thì Telegram không nhận câu trả lời của nút nữa
                    pass
            client.send_card(update.sender, text)
        except (ConnectionError, TelegramError) as exc:
            log.warning("không báo lại được cho đội trưởng qua kênh nhắn tin (%s)", type(exc).__name__)


class TeamPoller(ChannelPoller):
    """Vòng lặp của F05, dừng ở mọi chế độ khác ONLINE."""

    actor_id = "kenh-doi"

    def __init__(
        self, channel: TelegramTeamChannel, replies: TeamReplies, cursors: CursorStore, **kwargs: Any
    ) -> None:
        super().__init__(channel, replies, cursors, **kwargs)
        self._is_open = channel.is_open

    def _paused(self) -> bool:
        return not self._is_open()


class TeamBotRuntime:
    """Hai luồng: lấy nút bấm và gửi thẻ. Gửi ở luồng riêng để người duyệt điều động không phải chờ mạng."""

    def __init__(self, center: CommandCenter, channel: TelegramTeamChannel, cursors: CursorStore) -> None:
        self._center = center
        self._stop = threading.Event()
        self.poller = TeamPoller(channel, TeamReplies(center, channel), cursors, sleep=self._wait)
        center.use_team_channel(channel)
        self._threads = [
            threading.Thread(target=self.poller.run, args=(self._stop,), name="cuunan-kenh-doi", daemon=True),
            threading.Thread(target=self._send_loop, name="cuunan-the-doi", daemon=True),
        ]

    def _wait(self, seconds: float) -> None:
        self._stop.wait(seconds)

    def _send_loop(self) -> None:
        while not self._stop.is_set():
            try:
                self._center.deliver_cards()
            except Exception as exc:
                log.error("gửi thẻ qua kênh của đội lỗi (%s)", type(exc).__name__)
            self._wait(SEND_EVERY_S)

    def start(self) -> TeamBotRuntime:
        for thread in self._threads:
            thread.start()
        return self

    def stop(self, timeout_s: float = 2.0) -> None:
        """Lượt long polling đang chờ có thể lâu hơn ``timeout_s``; luồng là daemon nên không giữ tiến trình."""
        self._stop.set()
        for thread in self._threads:
            thread.join(timeout_s)


def build_team_bot(center: CommandCenter, *, transport: Any = None) -> TeamBotRuntime | None:
    """``None`` khi kênh thật không bật (mặc định). ``transport``: máy chủ giả của kiểm thử, không mở mạng."""
    s = center.settings
    if s.team_channel != "telegram" or s.team_telegram_bot_token is None:
        return None
    links = team_links(AccountBook.load(s.accounts_file()), actual_operation=s.cap_status == "Actual")
    if not links:
        log.warning("kênh Telegram của đội đã bật nhưng chưa tài khoản đội trưởng nào có mã Telegram")
    channel = TelegramTeamChannel(
        TeamBotClient(s.team_telegram_bot_token, transport=transport),
        links,
        is_open=lambda: center.mode == OperatingMode.ONLINE,
        is_drill=lambda: center.rehearsal_mode,
    )
    durable = s.store_backend == "sqlite"
    cursors = JsonCursorStore(s.state_dir / "team_channel_cursor.json") if durable else MemoryCursorStore()
    return TeamBotRuntime(center, channel, cursors)
