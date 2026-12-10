"""Luồng sự kiện SSE tự phục hồi (hợp đồng C1).

Mỗi lần nối, backend gửi ``stream.hello`` (không có id) với ``boot_id`` và ``last_seq``. Nếu vị trí ``since`` của
client không thuộc thế hệ dữ liệu hiện tại (backend đã khởi động lại, dữ liệu demo đã làm mới, hoặc sự kiện đã
rơi khỏi bộ đệm), backend gửi ``stream.reset`` rồi phát lại từ 0, thay vì im lặng như trước (audit: giao diện vẫn
ghi "Cập nhật trực tiếp" mà không nhận gì).
"""

from __future__ import annotations

import json
import threading
from collections.abc import Callable
from datetime import UTC, datetime
from typing import Any

import pytest
from fastapi.testclient import TestClient

from cuunan.api import main as api
from cuunan.store import MemoryStore
from tests.test_center_flow import MSG_A

NOW = datetime(2025, 11, 19, 21, 0, tzinfo=UTC)
SseEvent = dict[str, Any]


# ------------------------------------------------------------------ kho: vị trí nào thì phải làm lại từ đầu
def _store_with(n: int) -> MemoryStore:
    store = MemoryStore()
    for i in range(n):
        store.emit("incident.upserted", NOW, {"i": i})
    return store


def test_fresh_client_gets_every_buffered_event_without_reset():
    store = _store_with(3)
    batch = store.stream(0)
    assert (batch.reset, [e.seq for e in batch.events], batch.last_seq) == (False, [1, 2, 3], 3)
    assert batch.boot_id == store.boot_id


def test_client_inside_this_generation_continues_where_it_stopped():
    store = _store_with(3)
    batch = store.stream(2, store.boot_id)
    assert (batch.reset, [e.seq for e in batch.events]) == (False, [3])
    assert store.stream(3).events == []


def test_since_beyond_the_latest_seq_means_the_backend_restarted():
    store = _store_with(2)  # tiến trình mới: seq đếm lại từ 1
    batch = store.stream(40)
    assert batch.reset
    assert [e.seq for e in batch.events] == [1, 2]


def test_client_from_another_boot_is_told_to_start_over():
    store = _store_with(5)
    batch = store.stream(3, "boot-cu")  # client nhớ boot_id của tiến trình trước, seq tình cờ còn hợp lệ
    assert batch.reset
    assert [e.seq for e in batch.events] == [1, 2, 3, 4, 5]


def test_reset_opens_a_new_generation_and_seq_keeps_growing():
    store = _store_with(3)
    old_boot = store.boot_id
    new_boot = store.reset()
    assert new_boot == store.boot_id != old_boot
    assert store.stream(0).events == []
    store.emit("incident.upserted", NOW, {"i": "moi"})
    assert store.last_seq == 4  # không quay về 0: vị trí cũ nào cũng nhận ra được
    for since in (1, 3):  # client dừng ở thế hệ trước, kể cả đúng ở sự kiện cuối của nó
        batch = store.stream(since)
        assert batch.reset, since
        assert [e.seq for e in batch.events] == [4]
    assert not store.stream(4).reset
    assert store.stream(3, old_boot).reset


def test_reset_clears_operational_data():
    store = _store_with(1)
    store.incidents["x"] = object()  # type: ignore[assignment]
    store.messages["m"] = object()  # type: ignore[assignment]
    store.plans["p"] = object()  # type: ignore[assignment]
    store.tickets["T"] = "x"
    store.msg_to_incident["m"] = "x"
    store.outbox.append(object())  # type: ignore[arg-type]
    store.alerts_sent.add("x")
    store.reset()
    tables = [store.incidents, store.messages, store.plans, store.tickets, store.msg_to_incident]
    assert [len(t) for t in tables] == [0] * len(tables)
    assert store.outbox == []
    assert store.alerts_sent == set()


def test_events_dropped_from_the_buffer_force_a_reset():
    store = MemoryStore()
    store._events = type(store._events)(maxlen=3)
    for i in range(6):
        store.emit("incident.upserted", NOW, {"i": i})
    assert [e.seq for e in store.stream(0).events] == [4, 5, 6]
    assert not store.stream(3).reset  # tiếp ngay sau sự kiện cũ nhất còn giữ: không thiếu gì
    gap = store.stream(2)  # sự kiện 3 đã rơi khỏi bộ đệm
    assert gap.reset
    assert [e.seq for e in gap.events] == [4, 5, 6]


def test_reading_the_stream_does_not_wait_for_the_store_lock():
    """Bước LLM có thể giữ khóa kho tới 60 s; luồng SSE không được đứng theo (audit r4)."""
    store = _store_with(1)
    held, release = threading.Event(), threading.Event()

    def writer() -> None:
        with store.lock:
            held.set()
            release.wait(10)

    w = threading.Thread(target=writer)
    w.start()
    try:
        assert held.wait(5)
        done = threading.Event()
        threading.Thread(target=lambda: (store.stream(0), done.set())).start()
        assert done.wait(2)
    finally:
        release.set()
        w.join(5)


# ------------------------------------------------------------------ qua HTTP
@pytest.fixture
def client(settings, monkeypatch):
    monkeypatch.setattr(api, "get_settings", lambda: settings)
    monkeypatch.setattr(api, "SSE_POLL_S", 0.02)
    with TestClient(api.app) as c:
        yield c


def read_stream(
    client: TestClient,
    url: str,
    until: Callable[[list[SseEvent]], bool],
    timeout: float = 10.0,
) -> list[SseEvent]:
    """Đọc ``url`` như EventSource tới khi ``until(events)`` đúng. Mỗi sự kiện: event, data (đã giải JSON), id."""
    got: list[SseEvent] = []
    done = threading.Event()
    with client.stream("GET", url) as r:
        assert r.status_code == 200

        def pump() -> None:
            cur: SseEvent = {}
            for line in r.iter_lines():
                if line.startswith(":"):  # ping
                    continue
                if line:
                    name, _, value = line.partition(":")
                    cur[name] = value[1:] if value.startswith(" ") else value
                    continue
                if cur:
                    cur["data"] = json.loads(cur["data"])
                    got.append(cur)
                    cur = {}
                    if until(got):
                        done.set()
                        return

        t = threading.Thread(target=pump, daemon=True)
        t.start()
        done.wait(timeout)
    assert done.is_set(), [e["event"] for e in got]
    return got


def _names(events: list[SseEvent]) -> list[str]:
    return [e["event"] for e in events]


def test_every_connection_starts_with_hello_without_id(client):
    client.post("/api/messages", json={"text": MSG_A})
    health = client.get("/health").json()
    got = read_stream(client, "/api/events?since=0", lambda ev: len(ev) >= 2)
    hello = got[0]
    assert hello["event"] == "stream.hello"
    assert "id" not in hello
    assert hello["data"]["boot_id"] == health["boot_id"]
    assert hello["data"]["last_seq"] >= 1
    assert got[1]["event"] == "incident.upserted"
    assert got[1]["id"] == "1"
    assert "stream.reset" not in _names(got)


def test_client_ahead_of_a_restarted_backend_gets_reset_then_everything(client):
    client.post("/api/messages", json={"text": MSG_A})
    last = client.get("/health").json()
    got = read_stream(client, "/api/events?since=9999", lambda ev: len(ev) >= 3)
    assert _names(got)[:3] == ["stream.hello", "stream.reset", "incident.upserted"]
    reset = got[1]
    assert "id" not in reset
    assert reset["data"] == got[0]["data"]
    assert reset["data"]["boot_id"] == last["boot_id"]
    assert got[2]["id"] == "1"  # phát lại từ 0


def test_client_with_an_old_boot_id_gets_reset(client):
    client.post("/api/messages", json={"text": MSG_A})
    got = read_stream(client, "/api/events?since=1&boot_id=tien-trinh-cu", lambda ev: len(ev) >= 3)
    assert _names(got)[:3] == ["stream.hello", "stream.reset", "incident.upserted"]


def test_open_stream_is_told_when_the_data_generation_changes(client):
    center = api.app.state.center
    client.post("/api/messages", json={"text": MSG_A})
    before = client.get("/health").json()
    old_last = center.store.last_seq
    fired = threading.Event()

    def until(ev: list[SseEvent]) -> bool:
        if not fired.is_set() and len(ev) >= 2:  # đã nhận hello và sự kiện cũ: dữ liệu đổi thế hệ
            fired.set()
            center.store.reset()
            center.store.emit("incident.upserted", NOW, {"moi": True})
        names = _names(ev)
        return "stream.reset" in names and len(ev) > names.index("stream.reset") + 1

    got = read_stream(client, "/api/events?since=0", until)
    names = _names(got)
    cut = names.index("stream.reset")
    assert names[0] == "stream.hello"
    assert all(int(e["id"]) <= old_last for e in got[1:cut])  # trước dấu reset: chỉ sự kiện thế hệ cũ
    reset, fresh = got[cut], got[cut + 1]
    assert reset["data"]["boot_id"] == center.store.boot_id != before["boot_id"]
    assert int(fresh["id"]) == old_last + 1  # seq đi tiếp, không đếm lại
    assert reset["data"]["last_seq"] in {old_last, old_last + 1}  # tùy lượt đọc rơi trước hay sau sự kiện mới
    assert fresh["data"] == {"moi": True}
    assert client.get("/health").json()["boot_id"] == center.store.boot_id
