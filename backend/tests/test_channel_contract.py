"""F30 US5: hợp đồng chung của các bộ nối kênh (contracts/channel-contract.md). Dữ liệu tổng hợp, không mở mạng.

Tài khoản chính thức và ứng dụng nhỏ chưa có bản giả lập (T005, T019); bộ này chạy ba bản đã có: Zalo Bot, Telegram, SMS.
"""

from __future__ import annotations

import json
import socket

import pytest
from fastapi.testclient import TestClient

from cuunan.api import main
from cuunan.config import OperatingMode
from cuunan.intake.channels.base import ChannelAdapter, ChannelGateway
from cuunan.intake.channels.fake_sms import FakeSmsGateway
from cuunan.intake.channels.fake_telegram import FakeTelegramServer, fake_telegram_adapter
from cuunan.intake.channels.fake_zalo import FakeZaloServer, fake_zalo_adapter
from cuunan.intake.channels.poller import ChannelPoller, MemoryCursorStore
from cuunan.intake.channels.runtime import ChannelRuntime
from cuunan.intake.channels.sms import SmsAdapter
from cuunan.service import CommandCenter

PHONE = "0900000123"
HELP = "nha toi o thon 3 xa Hoa Thinh, nuoc ngap toi mai, 3 nguoi"


def _zalo() -> ChannelAdapter:
    server = FakeZaloServer(token="1:t")
    server.push_text("chat-1", HELP)
    return fake_zalo_adapter(server)


def _telegram() -> ChannelAdapter:
    server = FakeTelegramServer()
    server.push_text("chat-1", HELP)
    return fake_telegram_adapter(server)


def _sms() -> ChannelAdapter:
    gateway = FakeSmsGateway()
    gateway.receive(PHONE, HELP)
    return SmsAdapter(gateway)


# --- T053, AC-F30-23
@pytest.mark.parametrize("build", [_zalo, _telegram, _sms], ids=["zalo_bot_sim", "telegram_sim", "sms_sim"])
def test_simulators_no_network_and_labelled(settings, clock, monkeypatch, build):
    """Chặn mọi ổ cắm, kể cả tới chính máy này, trong lúc tin vào và tin ra."""
    online = settings.model_copy(update={"mode": OperatingMode.ONLINE})
    center = CommandCenter(online, use_configured_client=False, clock=clock)
    opened: list[str] = []

    class Refused(socket.socket):
        def __init__(self, *args: object, **_: object) -> None:
            opened.append("socket")
            raise OSError("bản giả lập mở ổ cắm")

    def refuse(*_: object, **__: object) -> None:
        opened.append("getaddrinfo")
        raise OSError("bản giả lập hỏi tên miền")

    with monkeypatch.context() as blocked:
        blocked.setattr(socket, "socket", Refused)
        blocked.setattr(socket, "getaddrinfo", refuse)
        adapter = build()
        ChannelPoller(adapter, ChannelGateway(center), MemoryCursorStore(), sleep=lambda _: None).poll_once()
        while center.run_once() is not None:
            pass
        sent = ChannelRuntime(center, [adapter], MemoryCursorStore()).send_due()
    assert opened == []
    assert sent > 0
    (message,) = center.store.messages.values()
    assert message.simulated

    monkeypatch.setattr(main.app.state, "center", center, raising=False)
    monkeypatch.setattr(
        main.app.state, "auth", None, raising=False
    )  # bài khác có thể để lại chế độ đăng nhập
    client = TestClient(main.app)  # không chạy tiến trình nền của máy chủ
    delivery = client.get("/api/outbox/delivery").json()
    assert [(row["status"], row["simulated"]) for row in delivery["items"]] == [("da_gui", True)] * sent
    listed = client.get("/api/outbox").json()
    assert listed
    # Nhãn là trường dữ liệu; chữ gửi người dân giữ đúng mẫu đã duyệt, không chèn tiền tố
    assert all("[" not in (row.sms or "") for row in center.outbound.items())
    assert PHONE not in json.dumps([delivery, listed])
