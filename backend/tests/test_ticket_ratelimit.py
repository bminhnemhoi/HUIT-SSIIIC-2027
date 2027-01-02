"""F16 T050 (AC-F16-24): chặn dò mã phiếu. Giới hạn dùng chung cho tra cứu và trả lời."""

import pytest
from fastapi.testclient import TestClient

from cuunan.api import main as api
from cuunan.api.ratelimit import SlidingWindowLimiter
from tests.intake_helpers import submit

LIMIT_VI = "Bạn tra cứu quá nhiều lần, thử lại sau ít phút. Khẩn cấp gọi 112."


@pytest.fixture
def client(settings, monkeypatch):
    monkeypatch.setattr(api, "get_settings", lambda: settings)
    with TestClient(api.app) as c:
        yield c


def _codes(n: int) -> list[str]:
    return [f"ZZZ{i:03d}" for i in range(n)]


def test_ticket_bruteforce_locked(client):
    """10 mã khác nhau vẫn trả 404 thường; mã thứ 11 trả 429 có "112", điểm trả lời dùng chung giới hạn."""
    for code in _codes(10):
        assert client.get(f"/api/tickets/{code}").status_code == 404
    locked = client.get("/api/tickets/ZZZ999")
    assert locked.status_code == 429
    assert locked.json()["detail"] == LIMIT_VI
    # điểm trả lời dùng chung giới hạn; trong thời gian khóa không có trạng thái nào được trả
    r = client.post("/api/tickets/ZZZ000/reply", json={"kind": "an_toan"})
    assert r.status_code == 429
    assert "112" in r.json()["detail"]


def test_repeating_same_code_is_not_counted(client):
    for _ in range(30):
        assert client.get("/api/tickets/ZZZ000").status_code == 404


def test_real_ticket_lookup_still_works_under_limit(client):
    posted = client.post(
        "/api/messages", json={"text": "Nước lên tới mái, 3 người kẹt ở thôn 2 xã Hòa Thịnh"}
    )
    code = posted.json()["ticket_code"]
    for c in _codes(9):
        client.get(f"/api/tickets/{c}")
    assert client.get(f"/api/tickets/{code}").status_code == 200


def test_limiter_window_slides_and_keys_are_independent():
    now = [0.0]
    lim = SlidingWindowLimiter(max_distinct=2, window_s=60, clock=lambda: now[0])
    assert lim.allow("a", "c1")
    assert lim.allow("a", "c2")
    assert not lim.allow("a", "c3")  # khóa
    assert lim.allow("b", "c1")  # địa chỉ khác không bị ảnh hưởng
    now[0] = 61.0
    assert lim.allow("a", "c3")  # hết cửa sổ thì mở lại


def test_limiter_never_stores_raw_address():
    lim = SlidingWindowLimiter(max_distinct=2, window_s=60, clock=lambda: 0.0)
    lim.allow("203.0.113.9", "c1")
    assert "203.0.113.9" not in repr(vars(lim))


def test_valid_codes_do_not_count_toward_probe_limit(client):
    """Nhiều hộ cùng một địa chỉ (NAT, máy trạm xã) tra mã thật không tự khóa nhau."""
    codes = [
        submit(client, {"text": f"Nước lên tới mái, {i + 2} người kẹt ở thôn {i + 1} xã Hòa Thịnh"})[
            "ticket_code"
        ]
        for i in range(12)
    ]
    for c in codes:
        assert client.get(f"/api/tickets/{c}").status_code == 200


def test_limiter_memory_bounded_per_key():
    lim = SlidingWindowLimiter(max_distinct=3, window_s=60, clock=lambda: 0.0)
    for _ in range(1000):
        lim.allow("a", "c1")
    assert sum(len(v) for v in lim._events.values()) == 1
