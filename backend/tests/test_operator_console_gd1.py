"""F12 — Bàn trực xã, phần máy chủ GĐ1 (tách khỏi test_operator_console.py khi gộp nhánh GĐ0) (``specs/012-operator-console``): chào phiên SSE và danh mục xã có tên cũ.

Kiểm thử hàng rà soát hộ ở ``test_household_review.py``; chuyển giao do F14 làm (``test_dispatch_handover.py``).
"""

from __future__ import annotations

import threading
from collections.abc import Iterator
from datetime import UTC, datetime

import pytest
from fastapi.testclient import TestClient

from cuunan.api import main as api
from tests.test_center_flow import MSG_A
from tests.test_event_stream import SseEvent, read_stream

NOW = datetime(2025, 11, 19, 21, 0, tzinfo=UTC)


@pytest.fixture
def client(settings, monkeypatch) -> Iterator[TestClient]:
    monkeypatch.setattr(api, "get_settings", lambda: settings)
    monkeypatch.setattr(api, "SSE_POLL_S", 0.02)
    with TestClient(api.app) as c:
        yield c


# ------------------------------------------------------------------ T015: chào phiên SSE
def test_event_stream_hello_has_boot_id(client):
    """AC-F12-05: sự kiện đầu mỗi kết nối mang mã phiên máy chủ và số thứ tự cuối, khớp ``/health``."""
    client.post("/api/messages", json={"text": MSG_A})
    health = client.get("/health").json()
    got = read_stream(client, "/api/events", lambda ev: len(ev) >= 1)
    hello = got[0]
    assert hello["event"] == "stream.hello"
    assert "id" not in hello
    assert hello["data"] == {"boot_id": health["boot_id"], "last_seq": health["last_seq"]}
    assert health["last_seq"] >= 1


def test_first_connection_without_since_does_not_replay_history(client):
    """Kết nối không có ``since`` bắt đầu từ số cuối: chỉ nhận sự kiện xảy ra SAU lúc nối, không phát lại lịch sử."""
    client.post("/api/messages", json={"text": MSG_A})
    last = client.get("/health").json()["last_seq"]
    fired = threading.Event()

    def until(ev: list[SseEvent]) -> bool:
        if not fired.is_set() and ev:  # đã có hello: phát một sự kiện mới
            fired.set()
            api.app.state.center.store.emit("incident.upserted", NOW, {"moi": True})
        return any(e["event"] == "incident.upserted" for e in ev)

    got = read_stream(client, "/api/events", until)
    assert got[0]["event"] == "stream.hello"
    assert got[0]["data"]["last_seq"] == last
    assert "stream.reset" not in [e["event"] for e in got]
    assert [(int(e["id"]), e["data"]) for e in got[1:]] == [(last + 1, {"moi": True})]  # không có lịch sử


def test_explicit_since_zero_still_replays_the_buffer(client):
    """Khóa hành vi của hợp đồng C1: ``since=0`` tường minh là "chưa có gì", nhận cả bộ đệm."""
    client.post("/api/messages", json={"text": MSG_A})
    got = read_stream(client, "/api/events?since=0", lambda ev: len(ev) >= 2)
    assert [e["event"] for e in got][:2] == ["stream.hello", "incident.upserted"]
    assert got[1]["id"] == "1"


# ------------------------------------------------------------------ T040: danh mục xã có tên cũ
def test_communes_list_maps_old_names(client):
    """AC-F12-17: mỗi xã mới kèm các tên cũ đã gộp; tìm "hoa thinh" ra xã mới tương ứng."""
    r = client.get("/api/reference/communes", params={"q": "hoa thinh"})
    assert r.status_code == 200
    rows = r.json()
    assert rows, "tìm 'hoa thinh' phải ra ít nhất một xã"
    hit = next(c for c in rows if c["name"] == "Xã Hòa Thịnh")
    assert set(hit) == {"commune_code", "name", "province", "old_names"}
    assert hit["province"] == "Tỉnh Đắk Lắk"
    assert "Hòa Thịnh" in hit["old_names"]
    assert hit["commune_code"].isdigit()


def test_communes_list_without_query_is_the_whole_catalog_sorted(client):
    rows = client.get("/api/reference/communes").json()
    assert len(rows) > 50
    assert len({c["commune_code"] for c in rows}) == len(rows)  # mỗi xã mới đúng một dòng
    assert [c["name"] for c in rows] == sorted(c["name"] for c in rows)
    assert all(isinstance(c["old_names"], list) for c in rows)


def test_communes_search_matches_an_old_name_of_a_merged_commune(client):
    """Xã mới gộp từ nhiều xã cũ: gõ tên một xã cũ ra xã mới đã gộp nó, không cần gõ tên mới."""
    rows = client.get("/api/reference/communes").json()
    merged = next(c for c in rows if len(c["old_names"]) >= 2)
    old = next(n for n in merged["old_names"] if n not in merged["name"])
    found = client.get("/api/reference/communes", params={"q": old}).json()
    assert merged["commune_code"] in {c["commune_code"] for c in found}


def test_communes_search_with_no_match_is_empty_not_an_error(client):
    r = client.get("/api/reference/communes", params={"q": "khong co xa nay"})
    assert (r.status_code, r.json()) == (200, [])
