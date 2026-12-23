"""Mô phỏng mất mạng cho diễn tập (F19 User Story 4, T022; AC-F19-03, hiến pháp nguyên tắc về bản giả lập).

Công tắc làm hàm dò của bộ theo dõi kết nối báo mất mạng, nên hệ thống tự hạ OFFLINE đúng đường như khi rút cáp, và mọi
chỗ hiện ra đều ghi "mô phỏng". Không lời dò thật nào, không cần mạng.
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from cuunan.api import main as api
from cuunan.config import OperatingMode as M
from cuunan.domain.enums import ActorKind, Role
from cuunan.domain.state_machine import Actor
from cuunan.service.center import CommandCenter, SimulationRefusedError

CHI_HUY = Actor(ActorKind.HUMAN, "cb-chihuy-01", Role.CHI_HUY)
DOI = Actor(ActorKind.HUMAN, "doi-c", Role.DOI_TRUONG)


class Clock:
    def __init__(self) -> None:
        self.t = 0.0

    def __call__(self) -> float:
        return self.t


def _center(settings, mode: M = M.ONLINE) -> CommandCenter:
    return CommandCenter(settings.model_copy(update={"mode": mode}), use_configured_client=False)


def _steps(center: CommandCenter, clock: Clock, n: int) -> None:
    for _ in range(n):
        clock.t += 15.0
        assert center.monitor is not None
        center.monitor.step()


def _entries(center: CommandCenter, action: str) -> list[dict]:
    return [e.payload for e in center.ledger if e.action == action]


def test_simulated_outage_lowers_to_offline_and_says_so(settings):
    center, clock, probes = _center(settings), Clock(), []
    center.connect_monitor(lambda: probes.append(1) is None, clock=clock, failures=3, stable_s=600.0)

    center.set_simulated_outage(True, CHI_HUY)
    _steps(center, clock, 3)

    assert center.mode == M.OFFLINE
    assert probes == []  # đang mô phỏng thì không lời dò thật nào đi ra ngoài
    [change] = _entries(center, "MODE:DOI")
    assert "mô phỏng" in change["reason"]
    assert _entries(center, "MODE:MO_PHONG") == [{"on": True}]
    assert "mô phỏng" in center.mode_note()  # bàn trực hiện dòng này cạnh chế độ


def test_ending_the_simulation_only_suggests_raising(settings):
    center, clock = _center(settings), Clock()
    center.connect_monitor(lambda: True, clock=clock, failures=3, stable_s=30.0)
    center.set_simulated_outage(True, CHI_HUY)
    _steps(center, clock, 3)

    center.set_simulated_outage(False, CHI_HUY)
    _steps(center, clock, 3)

    assert center.mode == M.OFFLINE  # không bao giờ tự nâng
    assert center.mode_state.get().upgrade_suggested is True
    assert "mô phỏng" not in center.mode_note()
    assert _entries(center, "MODE:MO_PHONG") == [{"on": True}, {"on": False}]


def test_works_without_a_probe_address(settings):
    """Laptop demo không đặt ``CUUNAN_MODE_PROBE_URL`` vẫn diễn tập được."""
    center = _center(settings)
    assert center.monitor is None
    center.set_simulated_outage(True, CHI_HUY)
    assert center.monitor is not None
    for _ in range(3):
        center.monitor.step()
    assert center.mode == M.OFFLINE


def test_repeating_the_same_switch_writes_one_entry(settings):
    center = _center(settings)
    center.set_simulated_outage(True, CHI_HUY)
    center.set_simulated_outage(True, CHI_HUY)
    assert _entries(center, "MODE:MO_PHONG") == [{"on": True}]


def test_refused_with_real_data_and_for_team_leads(settings):
    real = _center(settings.model_copy(update={"data_synthetic": False}))
    with pytest.raises(SimulationRefusedError):
        real.set_simulated_outage(True, CHI_HUY)
    assert real.simulated_outage is False

    center = _center(settings)
    with pytest.raises(PermissionError):
        center.set_simulated_outage(True, DOI)
    assert center.simulated_outage is False


def test_demo_reset_ends_the_simulation(settings):
    center = _center(settings)
    center.set_simulated_outage(True, CHI_HUY)
    center.reset_demo(CHI_HUY)
    assert center.simulated_outage is False


def test_api_switch_and_mode_view(settings, monkeypatch):
    monkeypatch.setattr(api, "get_settings", lambda: settings)
    truc = {"X-Actor-Id": "truc-b", "X-Actor-Role": "truc_xa"}
    with TestClient(api.app) as client:
        assert client.get("/api/mode").json()["simulated_outage"] is False
        denied = client.post(
            "/api/mode/simulate-outage",
            json={"on": True},
            headers={"X-Actor-Id": "doi-c", "X-Actor-Role": "doi_truong"},
        )
        assert denied.status_code == 403
        out = client.post("/api/mode/simulate-outage", json={"on": True}, headers=truc)
        assert out.status_code == 200
        assert out.json()["simulated_outage"] is True
        assert client.get("/api/mode").json()["simulated_outage"] is True
