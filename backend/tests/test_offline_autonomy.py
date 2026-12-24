"""F34 T015, T110 cho một máy của xã: bàn trực OFFLINE chạy đủ luồng và tự chạy 72 giờ kịch bản (SC-007).

Đồng hồ giả, tin tổng hợp, chỉ bộ quy tắc. Bản mặc định đi hết 72 giờ kịch bản với ít tin. Bản đủ tải chỉ chạy khi gọi rõ::

    CUUNAN_RUN_AUTONOMY=1 uv run pytest -q -s tests/test_offline_autonomy.py
"""

from __future__ import annotations

import json
import os
import socket

import pytest

from cuunan.config import Settings
from cuunan.replay import autonomy
from tests.netguard import NetworkGuard


def _run(settings: Settings, tmp_path, network_guard: NetworkGuard, **kw) -> dict:
    result = autonomy.run(autonomy.offline_settings(settings, tmp_path), **kw)
    # Bộ chặn của kiểm thử đứng trước bộ đếm của trình mô phỏng, nên phải hỏi cả hai
    assert result["outbound_connections"] == 0
    assert network_guard.attempts == []
    return result


def _assert_kept_through_the_cut(restart: dict) -> None:
    assert restart["incidents_unchanged"]
    assert restart["queue_kept"]
    assert restart["resumed_messages"] == restart["queued_messages"] == 3
    assert restart["queued_p1_is_p1"]
    assert restart["plan_still_waiting"]
    assert restart["plan_approved_after"]


def test_offline_desk_full_flow_no_outbound(settings, tmp_path, network_guard):
    r = _run(settings, tmp_path, network_guard, hours=4, per_hour=8)
    assert min(r["messages_by_channel"].values()) > 0  # form, cuộc gọi nhập tay, SMS giả lập
    assert r["sms_replies"] > 0  # SMS không cần Internet: vẫn trả lời khi OFFLINE
    assert r["messages_lost"] == 0
    assert 0 < r["incidents"] < r["messages_stored"]  # có gộp tin của cùng một nhà
    assert r["reviews"] > 0
    assert r["plans_approved"] > 0
    assert r["rescues_finished"] > 0
    assert r["last_p1_alerted"]
    assert r["modes_seen"] == ["OFFLINE"]
    _assert_kept_through_the_cut(r["restart"])
    assert autonomy.passed(r)


@pytest.mark.parametrize(
    "per_hour",
    [
        0.4,
        pytest.param(
            12,
            marks=[
                pytest.mark.slow,
                pytest.mark.skipif(
                    os.environ.get("CUUNAN_RUN_AUTONOMY") != "1",
                    reason="chạy vài phút: đặt CUUNAN_RUN_AUTONOMY=1",
                ),
            ],
        ),
    ],
)
def test_72h_accelerated_autonomy(settings, tmp_path, network_guard, per_hour):
    r = _run(settings, tmp_path, network_guard, hours=72, per_hour=per_hour)
    print("SC-007", json.dumps(r, ensure_ascii=False))
    assert r["hours"] == 72
    assert r["messages_lost"] == 0
    assert r["last_p1_alerted"]  # P1 của giờ 72 vẫn được cảnh báo
    assert r["modes_seen"] == ["OFFLINE"]  # 72 giờ không tự lên ONLINE
    assert r["ledger_valid"]
    assert r["store_write_ok"]
    assert r["disk_mb_last_hour"] > 0
    _assert_kept_through_the_cut(r["restart"])
    assert autonomy.passed(r)


def test_outbound_attempt_is_blocked_and_counted_even_when_swallowed():
    with autonomy.watch_outbound() as seen:
        for event, args in (
            ("socket.connect", (None, ("203.0.113.9", 443))),
            ("socket.getaddrinfo", ("vi-du.example", 443, 0, 0, 0)),
        ):
            with pytest.raises(OSError, match="OFFLINE"):
                autonomy._audit(event, args)
        with socket.create_server(("127.0.0.1", 0)) as server:  # trong máy: vẫn đi
            socket.create_connection(server.getsockname()).close()
    assert len(seen) == 2


@pytest.mark.parametrize(
    "bad",
    [
        {"messages_lost": 1},
        {"outbound_connections": 1},
        {"modes_seen": ["OFFLINE", "ONLINE"]},
        {"ledger_valid": False},
        {"store_write_ok": False},
        {"last_p1_alerted": False},
        {"restart": None},
    ],
)
def test_any_failed_check_fails_the_run(bad):
    restart = dict.fromkeys(
        ("incidents_unchanged", "queue_kept", "queued_p1_is_p1", "plan_still_waiting", "plan_approved_after"),
        True,
    ) | {"resumed_messages": 3, "queued_messages": 3}
    good = {
        "messages_lost": 0,
        "outbound_connections": 0,
        "modes_seen": ["OFFLINE"],
        "ledger_valid": True,
        "store_write_ok": True,
        "last_p1_alerted": True,
        "restart": restart,
    }
    assert autonomy.passed(good)
    assert not autonomy.passed(good | bad)
