"""Tác vụ định kỳ chạy khi không có phát lại (F03 T010, AC-F03-15; đối chiếu T015).

I4 (P1 quá hạn chưa có đội thì cảnh báo lên trên) không được chỉ sống nhờ trình phát lại gọi ``tick()``: ở buổi vận
hành thật không có trình phát lại, nên ứng dụng phải tự gọi ``tick`` theo chu kỳ (``lifespan`` của API). Trình phát lại
vẫn gọi ``tick`` sau mỗi tin như cũ (T015: "trình phát lại vẫn gọi tick như cũ").
"""

from __future__ import annotations

import time
from datetime import UTC, datetime, timedelta

from fastapi.testclient import TestClient

from cuunan.api import main as api
from cuunan.replay import ReplayRunner, load_scenario
from tests.intake_helpers import deliver
from tests.test_center_flow import MSG_A
from tests.test_replay import _write_scenario


def _alert_count(client: TestClient, incident_id: str) -> int:
    entries = client.get("/api/ledger", params={"incident_id": incident_id}).json()
    return sum(1 for e in entries if e["action"] == "ALERT:P1_QUA_HAN")


def test_periodic_tick_without_replay(settings, monkeypatch):
    fast = settings.model_copy(update={"tick_interval_s": 0.05})
    monkeypatch.setattr(api, "get_settings", lambda: fast)
    two_hours_ago = datetime.now(UTC) - timedelta(hours=2)
    with TestClient(api.app) as client:
        # Giờ nhận đặt sẵn là việc của bộ nối kênh và trình phát lại: form web không gửi được (F05 GĐ1)
        iid = deliver(client, MSG_A, "web", received_at=two_hours_ago)["incident_id"]
        deadline = time.monotonic() + 10
        while _alert_count(client, iid) == 0 and time.monotonic() < deadline:
            time.sleep(0.05)
        assert _alert_count(client, iid) == 1
        time.sleep(0.3)  # nhiều chu kỳ nữa: vẫn đúng một cảnh báo, không lặp
        assert _alert_count(client, iid) == 1
        assert list(client.app.state.center.store.alerts_sent) == [iid]


def test_replay_runner_still_ticks_after_each_message(settings, monkeypatch):
    _write_scenario(settings.data_dir)
    from cuunan.service import CommandCenter

    center = CommandCenter(settings, use_configured_client=False)
    ticks: list[int] = []
    real_tick = center.tick
    monkeypatch.setattr(center, "tick", lambda: (ticks.append(1), real_tick())[1])
    scenario = load_scenario(settings.data_dir, "T1")
    status = ReplayRunner(center).run_sync(scenario)
    assert not status.errors
    assert len(ticks) == status.sent == 3
