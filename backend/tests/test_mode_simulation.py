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


@pytest.mark.parametrize("real_operation", [{"data_synthetic": False}, {"cap_status": "Actual"}])
def test_refused_outside_rehearsal(settings, real_operation):
    center = _center(settings.model_copy(update=real_operation))
    with pytest.raises(SimulationRefusedError):
        center.set_simulated_outage(True, CHI_HUY)
    assert center.simulated_outage is False


@pytest.mark.parametrize("role", [Role.DOI_TRUONG, Role.TRUC_XA])
def test_only_those_who_can_raise_the_mode_may_switch_it(settings, role):
    """Trực xã bật được thì chỉ huy nâng lên lại bị hạ tiếp: công tắc thuộc người có quyền nâng chế độ."""
    center = _center(settings)
    with pytest.raises(PermissionError):
        center.set_simulated_outage(True, Actor(ActorKind.HUMAN, "cb-01", role))
    assert center.simulated_outage is False


def test_switching_resets_the_failure_count(settings):
    """Lỗi giả và lỗi thật không cộng dồn: tắt mô phỏng rồi một nhịp chập chờn không được hạ chế độ."""
    center, clock, up = _center(settings), Clock(), [True]
    center.connect_monitor(lambda: up[0], clock=clock, failures=3, stable_s=30.0)
    center.set_simulated_outage(True, CHI_HUY)
    _steps(center, clock, 2)
    center.set_simulated_outage(False, CHI_HUY)
    up[0] = False
    _steps(center, clock, 1)
    assert center.mode == M.ONLINE


def test_switch_is_unchanged_when_the_ledger_write_fails(settings, monkeypatch):
    center = _center(settings)

    def broken(**_):
        raise OSError("đĩa đầy")

    monkeypatch.setattr(center.ledger, "append", broken)
    with pytest.raises(OSError, match="đĩa đầy"):
        center.set_simulated_outage(True, CHI_HUY)
    assert center.simulated_outage is False


def test_demo_reset_ends_the_simulation(settings):
    center = _center(settings)
    center.set_simulated_outage(True, CHI_HUY)
    center.reset_demo(CHI_HUY)
    assert center.simulated_outage is False


def test_api_switch_and_mode_view(settings, monkeypatch):
    monkeypatch.setattr(api, "get_settings", lambda: settings)
    chi_huy = {"X-Actor-Id": "chi-huy-a", "X-Actor-Role": "chi_huy"}
    with TestClient(api.app) as client:
        assert client.get("/api/mode").json()["simulated_outage"] is False
        denied = client.post(
            "/api/mode/simulate-outage",
            json={"on": True},
            headers={"X-Actor-Id": "truc-b", "X-Actor-Role": "truc_xa"},
        )
        assert denied.status_code == 403
        out = client.post("/api/mode/simulate-outage", json={"on": True}, headers=chi_huy)
        assert out.status_code == 200
        assert out.json()["simulated_outage"] is True
        assert client.get("/api/mode").json()["simulated_outage"] is True
