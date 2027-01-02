"""Chạy các bộ nối kênh cùng API (F05 T030).

Bot nào có khóa thì chạy bot đó (``CUUNAN_ZALO_BOT_TOKEN``, ``CUUNAN_TELEGRAM_BOT_TOKEN``); không có khóa nào thì không có
kết nối nào. Cổng SMS giả lập chạy theo ``CUUNAN_SMS_CHANNEL`` (F30 T050), không mở mạng. Mỗi bộ nối một luồng nhận tin; một luồng chung gửi hàng đợi tin ra của F16: tin của sự
vụ P1 trước, trong hạn mức của từng kênh (F30 US6).
"""

from __future__ import annotations

import logging
import threading
from collections.abc import Sequence
from typing import TYPE_CHECKING

from cuunan.comms.outbound import P1_RANK, SendRules
from cuunan.comms.send_rate import SendGate
from cuunan.config import OperatingMode
from cuunan.domain.enums import ActorKind, Channel, Priority
from cuunan.intake.channels.base import ChannelAdapter, ChannelGateway, ChannelSender
from cuunan.intake.channels.fake_sms import SMS_FOLDER, SmsSpool
from cuunan.intake.channels.poller import ChannelPoller, CursorStore, JsonCursorStore, MemoryCursorStore
from cuunan.intake.channels.sms import SmsAdapter
from cuunan.intake.channels.telegram import TelegramAdapter, TelegramHttpClient
from cuunan.intake.channels.zalo import ZaloAdapter, ZaloHttpClient

if TYPE_CHECKING:
    from cuunan.comms.outbound import OutboundItem
    from cuunan.service.center import CommandCenter

log = logging.getLogger(__name__)

SEND_EVERY_S = 1.0
# [Mục tiêu] Số lời gọi gửi tối đa mỗi phút của một kênh, theo gói thấp nhất nêu ở F30 (spec.md mục Giả định); chưa có số
# của nhà cung cấp cho từng kênh.
SEND_PER_MIN = 100
# Thứ tự gửi theo mức hiện tại của sự vụ. Sự vụ chờ người duyệt chưa ai biết nặng nhẹ nên đi ngay sau P1.
SEND_RANK = {Priority.P1: P1_RANK, Priority.CHO_NGUOI_DUYET: 1, Priority.P2: 2, Priority.P3: 3}


class ChannelRuntime:
    def __init__(
        self, center: CommandCenter, adapters: Sequence[ChannelAdapter], cursors: CursorStore
    ) -> None:
        self._center = center
        self.adapters = list(adapters)
        self._stop = threading.Event()
        self._rules = SendRules(
            gate=SendGate({a.channel: SEND_PER_MIN for a in self.adapters}),
            ranks=self._ranks,
            on_slow=self._log_slow,
            on_superseded=self._log_superseded,
        )
        gateway = ChannelGateway(center)
        self._threads = [
            threading.Thread(
                target=ChannelPoller(a, gateway, cursors, sleep=self._wait).run,
                args=(self._stop,),
                name=f"cuunan-kenh-{a.channel.value}",
                daemon=True,
            )
            for a in self.adapters
        ]
        self._threads.append(threading.Thread(target=self._send_loop, name="cuunan-tin-ra", daemon=True))

    def _wait(self, seconds: float) -> None:
        self._stop.wait(seconds)

    def send_due(self) -> int:
        """Gửi các tin đến hạn; ở OFFLINE chỉ kênh không cần Internet, tin của kênh khác nằm chờ trong hàng đợi. Tin của
        sự vụ P1 chờ quá lâu, ở kênh nào cũng vậy, được báo cho bàn trực."""
        if self._stop.is_set():
            return 0
        online_only = {a.channel for a in self.adapters if a.needs_internet}

        def may_send(channel: Channel) -> bool:
            if self._stop.is_set():
                return False
            return channel not in online_only or self._center.mode != OperatingMode.OFFLINE

        senders = {a.channel: ChannelSender(a, self._center.vault) for a in self.adapters}
        return self._center.outbound_worker(senders).drain(may_send, self._rules)

    def _ranks(self) -> dict[str, int]:
        """(Dưới khóa kho) Hạng hiện tại của từng sự vụ đã xếp mức; mã của sự vụ đã gộp lấy hạng của sự vụ giữ lại."""
        incidents = self._center.store.incidents
        ranks: dict[str, int] = {}
        for incident_id, inc in incidents.items():
            while inc.merged_into is not None and inc.merged_into in incidents:
                inc = incidents[inc.merged_into]
            if inc.triage is not None:
                ranks[incident_id] = SEND_RANK[inc.triage.category]
        return ranks

    def _log_slow(self, channel: Channel, slow: bool) -> None:
        """(Dưới khóa kho) Kênh từ chối vì hạn mức nhiều lần liền, hoặc đã nhận tin lại: bàn trực phải biết vì tin nằm
        chờ, không thành "chưa gửi được"."""
        self._center.ledger.append(
            actor_kind=ActorKind.SYSTEM,
            actor_id="truyen-thong",
            action="CHANNEL:HEALTH",
            payload={
                "channel": channel.value,
                "from": "ok" if slow else "slow",
                "to": "slow" if slow else "ok",
                "error": "qua_han_muc" if slow else None,
            },
            at=self._center.now(),
        )

    def _log_superseded(self, old: OutboundItem, new: OutboundItem) -> None:
        """(Dưới khóa kho) Tin trạng thái cũ không gửi nữa vì đã có tin mới hơn cho cùng người báo và sự vụ."""
        self._center.ledger.append(
            actor_kind=ActorKind.SYSTEM,
            actor_id="truyen-thong",
            action="CHANNEL:SUPERSEDED",
            incident_id=old.incident_id,
            payload={"old_item_id": old.item_id, "new_item_id": new.item_id},
            at=self._center.now(),
        )

    def _send_loop(self) -> None:
        while not self._stop.is_set():
            try:
                self.send_due()
            except Exception as exc:  # thông điệp lỗi có thể mang nội dung tin
                log.error("gửi tin ra lỗi (%s)", type(exc).__name__)
            self._wait(SEND_EVERY_S)

    def start(self) -> ChannelRuntime:
        for thread in self._threads:
            thread.start()
        return self

    def stop(self, timeout_s: float = 2.0) -> None:
        """Lượt long polling đang chờ có thể lâu hơn ``timeout_s``; luồng là daemon nên không giữ tiến trình."""
        self._stop.set()
        for thread in self._threads:
            thread.join(timeout_s)


def build_channels(center: CommandCenter) -> ChannelRuntime | None:
    s = center.settings
    adapters: list[ChannelAdapter] = []
    if s.zalo_bot_token is not None and s.zalo_bot_token.get_secret_value().strip():
        adapters.append(ZaloAdapter(ZaloHttpClient(s.zalo_bot_token)))
    if s.telegram_bot_token is not None and s.telegram_bot_token.get_secret_value().strip():
        adapters.append(TelegramAdapter(TelegramHttpClient(s.telegram_bot_token)))
    if s.sms_simulated:
        adapters.append(SmsAdapter(SmsSpool(s.state_dir / SMS_FOLDER)))
    if not adapters:
        return None
    # Kho trong bộ nhớ mất tin khi tắt: con trỏ cũng phải mất theo, để tin chưa xác nhận được giao lại.
    durable = s.store_backend == "sqlite"
    cursors = JsonCursorStore(s.state_dir / "channel_cursor.json") if durable else MemoryCursorStore()
    return ChannelRuntime(center, adapters, cursors)
