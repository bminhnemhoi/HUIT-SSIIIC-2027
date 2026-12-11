"""F05 T029, T030: token bot không lọt vào nhật ký; tham chiếu tệp không đọc được tệp ngoài kho. Dữ liệu tổng hợp."""

from __future__ import annotations

import json
import logging

import httpx
import pytest
from pydantic import SecretStr

from cuunan.domain.enums import Channel
from cuunan.domain.models import CitizenMessage
from cuunan.intake.channels import AttachmentRejectedError, AttachmentStore, TelegramHttpClient

TOKEN = "123456:TOKEN-TONG-HOP-khong-phai-that"
JPEG = b"\xff\xd8\xff\xe0" + b"\x00" * 32


def _bot_api(request: httpx.Request) -> httpx.Response:
    path = request.url.path
    if "/file/bot" in path:
        return httpx.Response(200, stream=httpx.ByteStream(JPEG))  # thân dạng luồng như qua mạng
    method = path.rsplit("/", 1)[-1]
    results = {"getUpdates": [], "getFile": {"file_id": "f", "file_path": "photos/f.jpg"}, "sendMessage": {}}
    return httpx.Response(200, content=json.dumps({"ok": True, "result": results[method]}))


def test_bot_token_not_in_logs_at_info(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.DEBUG)  # tiến trình bật nhật ký chi tiết ở gốc
    client = TelegramHttpClient(SecretStr(TOKEN), transport=httpx.MockTransport(_bot_api))
    assert client.get_updates(None, 0) == []
    assert client.get_file("f") == JPEG
    client.send_message(
        "chat-1",
        CitizenMessage(
            ticket_code="K7M2QX",
            contact_ref=None,
            channel=Channel.TELEGRAM,
            template_id="TIEP_NHAN",
            body_vi="tin thu",
        ),
    )
    assert TOKEN not in caplog.text
    assert "TOKEN-TONG-HOP" not in caplog.text


def test_bot_api_error_does_not_carry_token() -> None:
    def refuse(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("không kết nối được", request=request)

    client = TelegramHttpClient(SecretStr(TOKEN), transport=httpx.MockTransport(refuse))
    with pytest.raises(ConnectionError) as info:
        client.get_updates(None, 0)
    assert "TOKEN-TONG-HOP" not in str(info.value)
    assert info.value.__cause__ is None


@pytest.mark.parametrize(
    "ref",
    [
        "image:../../x",
        "image:..\\..\\x.jpg",
        "voice:/etc/passwd",
        "image:" + "a" * 64 + ".jpg/../../x",
        "image:" + "A" * 64 + ".jpg",
        "image:" + "a" * 64 + ".exe",
        "video:" + "a" * 64 + ".jpg",
        "image",
    ],
)
def test_attachment_read_rejects_refs_outside_store(tmp_path, ref) -> None:
    (tmp_path / "x").write_bytes(b"ngoai kho")
    store = AttachmentStore(tmp_path / "kho")
    store.put(JPEG)
    with pytest.raises(AttachmentRejectedError):
        store.read(ref)


def test_attachment_read_returns_stored_file(tmp_path) -> None:
    store = AttachmentStore(tmp_path / "kho")
    assert store.read(store.put(JPEG).ref) == JPEG
    memory = AttachmentStore()
    assert memory.read(memory.put(JPEG).ref) == JPEG
