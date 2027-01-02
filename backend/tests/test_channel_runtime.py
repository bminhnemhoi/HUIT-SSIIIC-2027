"""F05 T030: bộ nối chạy cùng API theo khóa trong cấu hình; khóa bot không lọt vào nhật ký hay lỗi. Dữ liệu tổng hợp,
không mở mạng. Phần lớn ca kiểm thử của Hiếu Nguyễn (nhánh feat/hieu-nguyen-f05-channels)."""

from __future__ import annotations

import json
import logging
import threading
from datetime import UTC, datetime, timedelta

import httpx
import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr

from cuunan.config import OperatingMode, Settings
from cuunan.domain.enums import Channel
from cuunan.intake.channels.fake_telegram import FakeTelegramServer, fake_telegram_adapter
from cuunan.intake.channels.fake_zalo import FakeZaloServer
from cuunan.intake.channels.poller import JsonCursorStore, MemoryCursorStore
from cuunan.intake.channels.runtime import ChannelRuntime, build_channels
from cuunan.intake.channels.sms import SmsAdapter
from cuunan.intake.channels.telegram import TelegramAdapter, TelegramHttpClient
from cuunan.intake.channels.zalo import ZaloAdapter, ZaloHttpClient
from cuunan.service import CommandCenter

TOKEN = "123456:TOKEN-TONG-HOP-khong-phai-that"
JPEG = b"\xff\xd8\xff\xe0" + b"\x00" * 32


def _center(settings: Settings, clock, **update: object) -> CommandCenter:
    return CommandCenter(settings.model_copy(update=update), use_configured_client=False, clock=clock)


def test_only_bots_with_a_token_run(settings, clock):
    assert build_channels(_center(settings, clock)) is None
    assert build_channels(_center(settings, clock, zalo_bot_token=SecretStr("  "))) is None
    both = {"zalo_bot_token": SecretStr(TOKEN), "telegram_bot_token": SecretStr(TOKEN)}
    runtime = build_channels(_center(settings, clock, **both))
    assert runtime is not None
    assert [type(a) for a in runtime.adapters] == [ZaloAdapter, TelegramAdapter]
    assert not any(a.simulated for a in runtime.adapters)


# --- F30 T050: công tắc cổng SMS giả lập
@pytest.mark.parametrize(
    ("setting", "mode", "synthetic", "runs"),
    [
        ("auto", OperatingMode.OFFLINE, True, True),
        ("auto", OperatingMode.OFFLINE, False, False),
        ("auto", OperatingMode.DEGRADED, True, False),
        ("auto", OperatingMode.ONLINE, True, False),
        ("simulated", OperatingMode.ONLINE, True, True),
        ("simulated", OperatingMode.OFFLINE, False, False),
        ("none", OperatingMode.OFFLINE, True, False),
    ],
)
def test_simulated_sms_runs_only_offline_or_by_name(settings, clock, setting, mode, synthetic, runs):
    center = _center(settings, clock, sms_channel=setting, mode=mode, data_synthetic=synthetic)
    runtime = build_channels(center)
    assert (runtime is not None) == runs
    if runtime is not None:
        assert [(type(a), a.simulated, a.needs_internet) for a in runtime.adapters] == [
            (SmsAdapter, True, False)
        ]


def test_sms_setting_is_read_at_start_and_refuses_real_data(monkeypatch):
    monkeypatch.delenv("CUUNAN_SMS_CHANNEL", raising=False)
    assert Settings(_env_file=None).sms_channel == "auto"  # pyright: ignore[reportCallIssue]
    monkeypatch.setenv("CUUNAN_SMS_CHANNEL", "simulated")
    monkeypatch.setenv("CUUNAN_DATA_SYNTHETIC", "false")
    with pytest.raises(ValueError, match="CUUNAN_SMS_CHANNEL"):
        Settings(_env_file=None)  # pyright: ignore[reportCallIssue]


def test_tokens_come_from_the_environment_and_stay_hidden(monkeypatch):
    monkeypatch.setenv("CUUNAN_TELEGRAM_BOT_TOKEN", TOKEN)
    monkeypatch.setenv("CUUNAN_ZALO_BOT_TOKEN", TOKEN)
    s = Settings(_env_file=None)  # pyright: ignore[reportCallIssue]
    assert s.telegram_bot_token is not None
    assert s.telegram_bot_token.get_secret_value() == TOKEN
    assert s.zalo_bot_token is not None
    assert TOKEN not in repr(s)


def test_runtime_receives_and_answers_in_the_background(settings, clock):
    center = _center(settings, clock, mode=OperatingMode.ONLINE)
    server = FakeTelegramServer()
    server.push_text("chat-1", "nha toi o thon 3 xa Hoa Thinh, nuoc ngap toi mai, 3 nguoi")
    answered = threading.Event()
    send = server.send_message

    def send_message(chat_id: str, text: str) -> None:
        send(chat_id, text)
        answered.set()

    server.send_message = send_message  # pyright: ignore[reportAttributeAccessIssue]
    runtime = ChannelRuntime(center, [fake_telegram_adapter(server)], MemoryCursorStore()).start()
    try:
        for _ in range(100):
            if center.run_once() is not None:
                break
            threading.Event().wait(0.05)
        assert answered.wait(10)
    finally:
        runtime.stop()
    assert server.sent[0][0] == "chat-1"


def test_api_starts_and_stops_the_channels(settings, monkeypatch):
    from cuunan.api import main

    calls: list[str] = []

    class Runtime:
        def start(self) -> None:
            calls.append("start")

        def stop(self) -> None:
            calls.append("stop")

    monkeypatch.setattr(main, "get_settings", lambda: settings, raising=False)
    monkeypatch.setattr(main, "build_channels", lambda center: Runtime())
    with TestClient(main.app):
        assert calls == ["start"]
    assert calls == ["start", "stop"]


def test_cursor_file_survives_and_keeps_channels_apart(tmp_path):
    path = tmp_path / "state" / "cursor.json"
    JsonCursorStore(path).save(Channel.TELEGRAM, "101")
    JsonCursorStore(path).save(Channel.SMS, "abc")
    again = JsonCursorStore(path)
    assert (again.load(Channel.TELEGRAM), again.load(Channel.SMS)) == ("101", "abc")
    assert again.load(Channel.ZALO) is None
    assert [p.name for p in path.parent.iterdir()] == ["cursor.json"]  # không để lại tệp tạm


# --- khóa bot nằm trong đường dẫn Bot API: không được vào nhật ký hay thông điệp lỗi
def _telegram_api(request: httpx.Request) -> httpx.Response:
    path = request.url.path
    if "/file/bot" in path:
        return httpx.Response(200, stream=httpx.ByteStream(JPEG))
    results = {"getUpdates": [], "getFile": {"file_id": "f", "file_path": "photos/f.jpg"}, "sendMessage": {}}
    return httpx.Response(200, content=json.dumps({"ok": True, "result": results[path.rsplit("/", 1)[-1]]}))


def test_telegram_token_stays_out_of_logs_and_errors(caplog):
    caplog.set_level(logging.DEBUG)
    client = TelegramHttpClient(SecretStr(TOKEN), transport=httpx.MockTransport(_telegram_api))
    assert client.get_updates(None, 0) == []
    assert client.get_file("f") == JPEG
    client.send_message("chat-1", "tin thu")

    def refuse(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError(f"không kết nối được {request.url}", request=request)

    broken = TelegramHttpClient(SecretStr(TOKEN), transport=httpx.MockTransport(refuse))
    for call in (lambda: broken.get_updates(None, 0), lambda: broken.send_message("chat-1", "x")):
        with pytest.raises(ConnectionError) as info:
            call()
        assert "TOKEN-TONG-HOP" not in str(info.value)
        assert info.value.__cause__ is None
    assert "TOKEN-TONG-HOP" not in caplog.text


def test_zalo_token_stays_out_of_logs_and_errors(caplog):
    caplog.set_level(logging.DEBUG)
    server = FakeZaloServer(token=TOKEN)
    server.push_image("chat-a", JPEG)
    adapter = ZaloAdapter(ZaloHttpClient(SecretStr(TOKEN), transport=server.transport()))
    assert len(adapter.poll(None, 1)) == 1
    assert adapter.poll(None, 1) == []  # 408 là hết giờ chờ, không phải lỗi
    server.outage(until=datetime.now(UTC) + timedelta(hours=1))
    with pytest.raises(ConnectionError) as info:
        adapter.poll(None, 1)
    assert "TOKEN-TONG-HOP" not in str(info.value)
    assert info.value.__cause__ is None
    assert "TOKEN-TONG-HOP" not in caplog.text
    assert all(p.startswith("/bot") for p in server.paths)


def test_bot_calls_do_not_silence_other_http_logs(caplog):
    """Che khóa bot bằng cách tắt logger httpx của cả tiến trình thì nhật ký của phần khác (Goong) mất theo."""
    caplog.set_level(logging.DEBUG)
    TelegramHttpClient(SecretStr(TOKEN), transport=httpx.MockTransport(_telegram_api)).get_updates(None, 0)
    assert "HTTP Request" not in caplog.text
    with httpx.Client(transport=httpx.MockTransport(lambda _: httpx.Response(200))) as client:
        client.get("https://goong.test/geocode")
    assert "HTTP Request: GET https://goong.test/geocode" in caplog.text


def test_zalo_wrong_token_and_compressed_file(caplog):
    server = FakeZaloServer(token=TOKEN)
    with pytest.raises(ConnectionError, match="401"):
        ZaloAdapter(ZaloHttpClient(SecretStr("sai:token"), transport=server.transport())).poll(None, 1)
    server.gzip_files = True  # chặn bom nén: tệp trả về dạng nén thì từ chối, tin vẫn nhận
    server.push_image("chat-a", JPEG)
    (update,) = ZaloAdapter(ZaloHttpClient(SecretStr(TOKEN), transport=server.transport())).poll(None, 1)
    assert (update.attachments, update.missing) == ((), ("[Ảnh không tải được]",))
