"""Ảnh chỉ được mô tả trên máy này, và mô hình chậm không chặn bàn trực (F21 T025, T026; AC-F21-12, AC-F21-13).

Một máy chủ mô hình giả chạy ở 127.0.0.1; mọi kết nối mạng tới nơi khác bị chặn bằng cách thay ``socket.connect``.
Viết thay Vai B (Minh, 16/12/2026); chủ F21 rà lại.
"""

from __future__ import annotations

import json
import socket
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import ClassVar

import pytest
from fastapi.testclient import TestClient

from cuunan.api import main as api
from cuunan.config import OperatingMode
from cuunan.domain.enums import Channel, ResultSource
from cuunan.extraction.image_models import ImageFlagKind
from cuunan.extraction.llm import LlmFields
from cuunan.service import CommandCenter
from cuunan.service.images import ImageUpload
from tests.intake_helpers import settle, wait_for_images
from tests.test_image_intake import AC_F21_04, as_answer, jpeg_b64, roof

LOCAL = {"127.0.0.1", "::1", "localhost"}


@pytest.fixture
def network_blocked(monkeypatch):
    """Chặn mọi kết nối ra ngoài 127.0.0.1; ghi lại các đích đã thử."""
    tried: list[str] = []
    real_connect = socket.socket.connect

    def guarded(self, address):
        host = address[0] if isinstance(address, tuple) else str(address)
        tried.append(host)
        if host not in LOCAL:
            raise OSError(f"mạng bị chặn trong kiểm thử: {host}")
        return real_connect(self, address)

    monkeypatch.setattr(socket.socket, "connect", guarded)
    return tried


class _FakeOllama(BaseHTTPRequestHandler):
    delay_s = 0.0
    bodies: ClassVar[list[dict]] = []
    load_s = 0.0  # thời gian nạp mô hình; bên gọi bỏ giữa chừng thì lần sau nạp lại từ đầu, như Ollama thật
    loaded = True

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        cls = type(self)
        if not cls.loaded and not self._load(cls.load_s):
            return
        if self.path == "/api/chat":
            cls.bodies.append(body)
            time.sleep(cls.delay_s)
        out = json.dumps({"message": {"content": json.dumps(as_answer(roof()))}}).encode()
        try:
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(out)))
            self.end_headers()
            self.wfile.write(out)
        except OSError:
            pass  # bên gọi đã bỏ vì quá giờ

    def _load(self, seconds: float) -> bool:
        self.connection.settimeout(seconds)
        try:
            gone = self.connection.recv(1, socket.MSG_PEEK) == b""
        except TimeoutError:
            gone = False
        except OSError:
            gone = True
        self.connection.settimeout(None)
        type(self).loaded = not gone
        return not gone

    def log_message(self, *args):
        pass


@pytest.fixture
def fake_ollama():
    handler = type("Handler", (_FakeOllama,), {"delay_s": 0.0, "bodies": []})
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    t = threading.Thread(target=server.serve_forever, daemon=True)
    t.start()
    yield handler, f"http://127.0.0.1:{server.server_address[1]}"
    server.shutdown()
    server.server_close()


def _vision_settings(settings, url, **kw):
    return settings.model_copy(
        update={"vision_provider": "ollama", "vision_url": url, "vision_model": "gemma4:e4b", **kw}
    )


def test_image_described_by_local_model_with_network_blocked(settings, clock, fake_ollama, network_blocked):
    handler, url = fake_ollama
    s = _vision_settings(settings, url)
    center = CommandCenter(s, clock=clock)
    r = center.ingest(AC_F21_04, Channel.ZALO, images=[ImageUpload("image/jpeg", jpeg_b64(21))])
    (obs,) = center.images.observations_for(r.incident_id)
    assert obs.source is ResultSource.LIVE
    assert len(handler.bodies) == 2, "một ảnh hỏi hai lượt: mực nước, rồi người, thuyền và hư hại"
    assert {b["model"] for b in handler.bodies} == {"gemma4:e4b"}
    assert set(network_blocked) <= LOCAL
    # Lần sau (phiên mới, cùng tệp đệm): không gọi mô hình, nhãn cached
    again = CommandCenter(s, clock=clock)
    r2 = again.ingest(AC_F21_04, Channel.ZALO, images=[ImageUpload("image/jpeg", jpeg_b64(21))])
    (obs2,) = again.images.observations_for(r2.incident_id)
    assert obs2.source is ResultSource.CACHED
    assert len(handler.bodies) == 2


def test_a_slow_model_load_is_not_counted_as_a_failed_description(settings, clock, fake_ollama):
    """Nạp mô hình lâu hơn thời gian chờ một ảnh: bỏ giữa chừng thì Ollama hủy việc nạp, thử lại bao nhiêu lần cũng hỏng."""
    handler, url = fake_ollama
    handler.loaded, handler.load_s = False, 1.5
    s = _vision_settings(settings, url, vision_timeout_s=0.5)
    center = CommandCenter(s, use_configured_client=True, clock=clock)
    r = center.ingest(AC_F21_04, Channel.ZALO, images=[ImageUpload("image/jpeg", jpeg_b64())])
    row = center.images.view(r.incident_id)[0]
    assert row["observation"] is not None
    assert not any(f["kind"] == ImageFlagKind.CHUA_MO_TA_DUOC.value for f in row["flags"])
    assert len(handler.bodies) == 2, "mô tả được ngay lần đầu, không tốn lần thử lại nào"
    assert handler.bodies[0]["keep_alive"], "giữ mô hình trong bộ nhớ giữa hai ảnh cách nhau vài phút"


def test_model_timeout_does_not_block_text_or_console(settings, fake_ollama, network_blocked, monkeypatch):
    handler, url = fake_ollama
    handler.delay_s = 5.0
    s = _vision_settings(settings, url, vision_timeout_s=1.0, vision_max_retries=0)
    monkeypatch.setattr(api, "get_settings", lambda: s)
    with TestClient(api.app) as client:
        t0 = time.perf_counter()
        r = client.post(
            "/api/messages",
            json={"text": AC_F21_04, "images": [{"mime": "image/jpeg", "data_b64": jpeg_b64(22)}]},
        )
        assert r.status_code == 201
        assert r.json()["ticket_code"]
        assert time.perf_counter() - t0 < 1.0  # mã phiếu không chờ mô hình đọc ảnh
        t1 = time.perf_counter()
        assert client.get("/api/incidents").status_code == 200
        assert time.perf_counter() - t1 < 1.0
        center = client.app.state.center
        settled = settle(client, r.json()["ticket_code"])
        incident_id = settled["incident_id"]
        wait_for_images(client)
        flags = center.images.flags(incident_id=incident_id)
        assert [f.kind for f in flags] == [ImageFlagKind.CHUA_MO_TA_DUOC]
        assert "quá thời gian" in flags[0].reason_vi
        assert settled["priority"] == "P1"


class _CloudTextLlm:
    """LLM văn bản ở đám mây (giả, không mở kết nối): ghi lại mọi thứ được gửi đi."""

    provider = "anthropic"
    cloud = True

    def __init__(self) -> None:
        self.sent: list[str] = []

    def model_for(self, large: bool) -> str:
        return "cloud-text"

    def extract(self, text: str, *, large: bool = False) -> LlmFields:
        self.sent.append(text)
        raise RuntimeError("không dùng trong kiểm thử này")


def test_image_never_sent_to_cloud_online(settings, clock, fake_ollama, network_blocked):
    handler, url = fake_ollama
    s = _vision_settings(settings, url, mode=OperatingMode.ONLINE)
    cloud = _CloudTextLlm()
    center = CommandCenter(s, clock=clock, client=cloud)
    data = jpeg_b64(23)
    r = center.ingest(AC_F21_04, Channel.ZALO, images=[ImageUpload("image/jpeg", data)])
    assert center.images.observations_for(r.incident_id)
    assert len(handler.bodies) == 2  # ảnh đi tới mô hình cục bộ
    assert all(data[:200] not in t and "data:image/" not in t for t in cloud.sent)
    assert set(network_blocked) <= LOCAL


@pytest.mark.parametrize("model", ["gemma4:31b-cloud", "glm-4.6:cloud"])
def test_cloud_suffixed_vision_model_rejected(settings, model):
    s = settings.model_copy(update={"vision_provider": "ollama", "vision_model": model})
    with pytest.raises(ValueError, match="cục bộ"):
        CommandCenter(s)
