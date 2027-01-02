"""Ollama chưa bật: hỏi ``/api/show`` mỗi tin làm S1 chậm quá ngưỡng 60 giây (F03 AC-F03-04).

Trên Windows mỗi lần kết nối bị từ chối tốn khoảng 2 giây. Bộ đệm trúng cả 77 tin của S1 mà vẫn mất 164 giây vì mỗi tin
đều hỏi lại ``cloud`` trước khi tra bộ đệm. Sau một lần không kết nối được, máy khách nhớ trong vài giây rồi mới hỏi lại.
"""

from __future__ import annotations

import httpx
import pytest

from cuunan.extraction import llm as llm_mod
from cuunan.extraction.llm import UNREACHABLE_RECHECK_S, LlmError, OllamaClient
from cuunan.fusion.semantic import OllamaEmbedder
from cuunan.reports.rewrite import OllamaWriter
from tests.test_extraction_service import FIELDS

URL = "http://localhost:11434"
CLOUD_ALIAS = {"remote_host": "https://ollama.com:443", "remote_model": "gpt-oss:120b"}


class Clock:
    def __init__(self) -> None:
        self.now = 1000.0

    def __call__(self) -> float:
        return self.now


@pytest.fixture
def clock(monkeypatch: pytest.MonkeyPatch) -> Clock:
    c = Clock()
    monkeypatch.setattr(llm_mod.time, "monotonic", c)
    return c


class Server:
    """Ollama giả: ``up`` False thì từ chối kết nối; ``body`` là câu trả lời của ``/api/show``.

    ``asked`` đếm lần hỏi ``/api/show`` (không mang văn bản); ``sent`` ghi các lời gọi mang văn bản của người dân."""

    def __init__(self) -> None:
        self.up = False
        self.body: dict = {"details": {"family": "qwen3"}}
        self.asked = 0
        self.sent: list[str] = []

    def __call__(self, url, json=None, timeout=None, **kw):
        request = httpx.Request("POST", url)
        if url.endswith("/api/show"):
            self.asked += 1
        else:
            self.sent.append(url.rsplit("/", 1)[-1])
        if not self.up:
            raise httpx.ConnectError("refused", request=request)
        if url.endswith("/api/chat"):
            return httpx.Response(
                200, json={"message": {"content": FIELDS.model_dump_json()}}, request=request
            )
        if url.endswith("/api/embed"):
            return httpx.Response(
                200, json={"embeddings": [[0.6, 0.8] for _ in json["input"]]}, request=request
            )
        return httpx.Response(200, json=self.body, request=request)


@pytest.fixture
def server(monkeypatch: pytest.MonkeyPatch) -> Server:
    s = Server()
    monkeypatch.setattr(llm_mod.httpx, "post", s)
    return s


def client() -> OllamaClient:
    return OllamaClient(URL, "qwen3:1.7b")


def test_a_run_of_messages_asks_a_down_ollama_once(server: Server, clock: Clock) -> None:
    c = client()
    assert [c.cloud for _ in range(77)] == [False] * 77
    assert server.asked == 1


def test_it_asks_again_after_the_window_because_ollama_may_have_just_started(
    server: Server, clock: Clock
) -> None:
    c = client()
    assert c.cloud is False
    clock.now += UNREACHABLE_RECHECK_S - 0.1
    assert c.cloud is False
    assert server.asked == 1
    clock.now += 0.2
    assert c.cloud is False
    assert server.asked == 2


def test_an_alias_of_a_cloud_model_is_caught_at_the_first_look_after_the_window(
    server: Server, clock: Clock
) -> None:
    c = client()
    assert c.cloud is False  # Ollama tắt
    server.up, server.body = True, {"remote_host": "https://ollama.com:443", "remote_model": "gpt-oss:120b"}
    clock.now += UNREACHABLE_RECHECK_S + 0.1
    assert c.cloud is True
    assert c.cloud is True
    assert server.asked == 2  # có câu trả lời rõ thì nhớ luôn, như trước


def test_a_local_answer_is_remembered_for_good(server: Server, clock: Clock) -> None:
    server.up = True
    c = client()
    assert [c.cloud for _ in range(5)] == [False] * 5
    clock.now += 3600
    assert c.cloud is False
    assert server.asked == 1


@pytest.mark.parametrize("answer", [500, "not-an-object"])
def test_an_unclear_answer_still_fails_closed_and_is_not_covered_by_the_window(
    monkeypatch: pytest.MonkeyPatch, clock: Clock, answer: object
) -> None:
    """Chỉ "không kết nối được" được nhớ ngắn hạn: câu trả lời lỗi hay sai dạng vẫn coi là rời máy (đóng khi lỗi)."""
    calls = []

    def post(url, json=None, timeout=None, **kw):
        calls.append(url)
        if answer == 500:
            return httpx.Response(500, json={"error": "x"}, request=httpx.Request("POST", url))
        return httpx.Response(200, json=["x"], request=httpx.Request("POST", url))

    monkeypatch.setattr(llm_mod.httpx, "post", post)
    c = client()
    assert c.cloud is True
    assert c.cloud is True


# --- Chốt trước khi gửi (quyết định ngày 23/12/2026 của Vai A cho PR #208) ---------------------------------------------
# ``cloud`` còn trả ``False`` trong khoảng nhớ "không kết nối được", để tin trúng bộ đệm khỏi chờ. Nhưng văn bản chỉ được
# rời tiến trình khi Ollama đã xác nhận mô hình chạy ở máy này: mỗi máy khách hỏi lại ngay trước lời gọi mang văn bản.
SENDERS = {
    "trich-xuat": (lambda: OllamaClient(URL, "qwen3:1.7b"), lambda c: c.extract("cuu voi nuoc len toi mai")),
    "viet-van": (lambda: OllamaWriter(URL, "qwen3:1.7b"), lambda c: c.write("hệ thống", "người dùng")),
    "nhung": (lambda: OllamaEmbedder(URL, "bge-m3", 5.0), lambda c: c.embed(["cuu voi nuoc len toi mai"])),
}


@pytest.mark.parametrize("kind", SENDERS)
def test_a_cloud_alias_that_starts_inside_the_window_never_gets_the_text(
    server: Server, clock: Clock, kind: str
) -> None:
    """Ollama bật giữa khoảng nhớ với một bí danh của mô hình đám mây: tin này không đi, và từ tin sau ``cloud`` là
    ``True`` nên mọi tin đi qua cổng đám mây (POL-003) như mọi mô hình ngoài máy khác."""
    make, send = SENDERS[kind]
    c = make()
    assert c.cloud is False  # Ollama tắt: nhớ vài giây
    server.up, server.body = True, CLOUD_ALIAS
    clock.now += 1.0
    assert c.cloud is False  # còn trong khoảng nhớ: khóa bộ đệm như cũ
    with pytest.raises(LlmError) as err:
        send(c)
    assert err.value.fault is None  # lỗi hạ tầng: không thử lại, không đưa tin vào hàng "Cần người xem"
    assert server.sent == []
    assert c.cloud is True


@pytest.mark.parametrize("kind", SENDERS)
def test_a_local_model_that_starts_inside_the_window_is_used_and_asked_once(
    server: Server, clock: Clock, kind: str
) -> None:
    make, send = SENDERS[kind]
    c = make()
    assert c.cloud is False
    server.up = True
    clock.now += 1.0
    send(c)
    send(c)
    assert len(server.sent) == 2
    assert server.asked == 2  # một lần lúc tắt, một lần trước lời gọi đầu; sau đó đã biết chắc là cục bộ
    assert c.cloud is False


@pytest.mark.parametrize("kind", SENDERS)
def test_sending_while_ollama_is_still_down_sends_nothing(server: Server, clock: Clock, kind: str) -> None:
    make, send = SENDERS[kind]
    c = make()
    assert c.cloud is False
    with pytest.raises(LlmError) as err:
        send(c)
    assert err.value.fault is None
    assert server.sent == []
    assert server.asked == 2


def test_a_model_known_to_be_cloud_is_left_to_the_cloud_gate(server: Server, clock: Clock) -> None:
    """Tên mô hình ``:cloud`` đã là đám mây từ đầu: cổng POL-003 và chế độ vận hành quyết ở tầng trên, chốt này không hỏi."""
    server.up = True
    c = OllamaClient(URL, "gemma4:31b-cloud")
    c.extract("cuu voi nuoc len toi mai")
    assert (server.asked, server.sent) == (0, ["chat"])
