"""Ollama chưa bật: hỏi ``/api/show`` mỗi tin làm S1 chậm quá ngưỡng 60 giây (F03 AC-F03-04).

Trên Windows mỗi lần kết nối bị từ chối tốn khoảng 2 giây. Bộ đệm trúng cả 77 tin của S1 mà vẫn mất 164 giây vì mỗi tin
đều hỏi lại ``cloud`` trước khi tra bộ đệm. Sau một lần không kết nối được, máy khách nhớ trong vài giây rồi mới hỏi lại.
"""

from __future__ import annotations

import httpx
import pytest

from cuunan.extraction import llm as llm_mod
from cuunan.extraction.llm import UNREACHABLE_RECHECK_S, OllamaClient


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
    """Ollama giả: ``up`` False thì từ chối kết nối; ``body`` là câu trả lời của ``/api/show``."""

    def __init__(self) -> None:
        self.up = False
        self.body: dict = {"details": {"family": "qwen3"}}
        self.asked = 0

    def __call__(self, url, json=None, timeout=None, **kw):
        self.asked += 1
        if not self.up:
            raise httpx.ConnectError("refused", request=httpx.Request("POST", url))
        return httpx.Response(200, json=self.body, request=httpx.Request("POST", url))


@pytest.fixture
def server(monkeypatch: pytest.MonkeyPatch) -> Server:
    s = Server()
    monkeypatch.setattr(llm_mod.httpx, "post", s)
    return s


def client() -> OllamaClient:
    return OllamaClient("http://localhost:11434", "qwen3:1.7b")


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
