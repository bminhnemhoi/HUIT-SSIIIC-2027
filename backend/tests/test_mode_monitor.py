"""Bộ theo dõi kết nối (F19 User Story 4, T018; AC-F19-03, AC-F19-14, research R7).

Hàm dò và đồng hồ đều giả: không cần mạng thật. Ba lần dò lỗi liên tiếp thì hạ thẳng về OFFLINE qua POL-013 với tác nhân
hệ thống ``mode-monitor``; không bao giờ tự nâng; đề nghị nâng chỉ bật sau một khoảng dò thành công liên tục. Người chọn
OFFLINE thì không dò; chính bộ theo dõi hạ về OFFLINE thì vẫn dò để biết lúc có mạng lại.
"""

from __future__ import annotations

import httpx
import pytest
from cuunan.modes.monitor import MONITOR_ID, http_probe

from cuunan.config import OperatingMode as M
from cuunan.domain.enums import ActorKind, Role
from cuunan.domain.state_machine import Actor
from cuunan.modes import ModeChangeRequest
from cuunan.service.center import CommandCenter

CHI_HUY = Actor(ActorKind.HUMAN, "cb-chihuy-01", Role.CHI_HUY)
STABLE_S = 600.0


class Net:
    """Hàm dò giả: trả kết quả theo kịch bản và đếm số lần dò."""

    def __init__(self) -> None:
        self.up = True
        self.calls = 0

    def __call__(self) -> bool:
        self.calls += 1
        return self.up


class Clock:
    def __init__(self) -> None:
        self.t = 0.0

    def __call__(self) -> float:
        return self.t


@pytest.fixture
def net() -> Net:
    return Net()


@pytest.fixture
def clock() -> Clock:
    return Clock()


def _center(settings, net: Net, clock: Clock, mode: M = M.ONLINE) -> CommandCenter:
    center = CommandCenter(settings.model_copy(update={"mode": mode}), use_configured_client=False)
    center.connect_monitor(net, clock=clock, failures=3, stable_s=STABLE_S)
    return center


def _steps(center: CommandCenter, clock: Clock, n: int, every_s: float = 15.0) -> None:
    for _ in range(n):
        clock.t += every_s
        assert center.monitor is not None
        center.monitor.step()


def _changes(center: CommandCenter) -> list[dict]:
    return [e.payload | {"actor": e.actor_id} for e in center.ledger if e.action == "MODE:DOI"]


@pytest.mark.parametrize("start", [M.ONLINE, M.DEGRADED])
def test_three_failures_downgrade_to_offline(settings, net, clock, start):
    center = _center(settings, net, clock, start)
    net.up = False
    _steps(center, clock, 2)
    assert center.mode == start  # hai lần lỗi chưa đủ
    _steps(center, clock, 1)
    assert center.mode == M.OFFLINE  # thẳng về OFFLINE, không qua DEGRADED (research R7)
    [change] = _changes(center)
    assert (change["actor"], change["kind"], change["from_mode"], change["to_mode"]) == (
        MONITOR_ID,
        "tu_dong",
        start.value,
        "OFFLINE",
    )
    assert "3 lần" in change["reason"]
    snap = center.mode_state.get()
    assert (snap.changed_by, snap.kind) == (f"system:{MONITOR_ID}", "tu_dong")
    assert center.ledger.verify()


def test_flapping_no_oscillation_no_auto_upgrade(settings, net, clock):
    center = _center(settings, net, clock)
    for up in [False, False, True] * 10:  # lúc được lúc mất: chưa lần nào đủ ba lỗi liên tiếp
        net.up = up
        _steps(center, clock, 1)
    assert center.mode == M.ONLINE
    assert _changes(center) == []

    net.up = False
    _steps(center, clock, 3)
    assert center.mode == M.OFFLINE
    for up in [True] * 30 + [False] + [True] * 30:  # mỗi lần lỗi bắt đầu lại khoảng ổn định
        net.up = up
        _steps(center, clock, 1)
    assert center.mode == M.OFFLINE  # không bao giờ tự nâng
    assert not center.mode_state.get().upgrade_suggested  # 30 × 15 giây < 10 phút
    _steps(center, clock, 10)
    assert center.mode == M.OFFLINE
    assert center.mode_state.get().upgrade_suggested  # đủ 10 phút liên tục: chỉ đề nghị, người bấm mới nâng
    assert len(_changes(center)) == 1


def test_probe_continues_only_after_auto_offline(settings, net, clock):
    center = _center(settings, net, clock, M.OFFLINE)  # OFFLINE do cấu hình lúc khởi động
    _steps(center, clock, 5)
    assert net.calls == 0

    center.modes.change(
        ModeChangeRequest(from_mode=M.OFFLINE, to_mode=M.ONLINE, reason="có mạng lại"), CHI_HUY
    )
    _steps(center, clock, 2)
    assert net.calls == 2  # khác OFFLINE thì dò

    center.modes.change(ModeChangeRequest(from_mode=M.ONLINE, to_mode=M.OFFLINE, reason="rút mạng"), CHI_HUY)
    _steps(center, clock, 5)
    assert net.calls == 2  # người chọn OFFLINE: không dò

    center.modes.change(ModeChangeRequest(from_mode=M.OFFLINE, to_mode=M.DEGRADED, reason="còn 4G"), CHI_HUY)
    net.up = False
    _steps(center, clock, 3)
    assert center.mode == M.OFFLINE
    calls = net.calls
    _steps(center, clock, 4)
    assert net.calls == calls + 4  # chính bộ theo dõi hạ: vẫn dò để biết lúc có mạng lại


def test_suggestion_is_withdrawn_when_the_network_drops_again_and_cleared_by_a_change(settings, net, clock):
    center = _center(settings, net, clock)
    net.up = False
    _steps(center, clock, 3)
    net.up = True
    _steps(center, clock, 41)  # hơn 10 phút
    assert center.mode_state.get().upgrade_suggested
    net.up = False
    _steps(center, clock, 1)
    assert not center.mode_state.get().upgrade_suggested
    kinds = [
        (e.kind, e.data["upgrade_suggested"])
        for e in center.store.events_since(0)
        if e.kind == "mode.suggestion"
    ]
    assert kinds == [("mode.suggestion", True), ("mode.suggestion", False)]  # mỗi lần lật cờ một sự kiện

    net.up = True
    _steps(center, clock, 41)
    assert center.mode_state.get().upgrade_suggested
    center.modes.change(
        ModeChangeRequest(from_mode=M.OFFLINE, to_mode=M.ONLINE, reason="đã kiểm mạng"), CHI_HUY
    )
    assert center.mode == M.ONLINE
    assert not center.mode_state.get().upgrade_suggested  # người đã nâng: đề nghị hết hiệu lực


def test_a_probe_that_raises_counts_as_a_failure(settings, clock):
    def broken() -> bool:
        raise OSError("mất mạng")

    center = CommandCenter(settings.model_copy(update={"mode": M.ONLINE}), use_configured_client=False)
    center.connect_monitor(broken, clock=clock, failures=3, stable_s=STABLE_S)
    _steps(center, clock, 3)
    assert center.mode == M.OFFLINE


def test_a_human_change_in_between_is_not_overwritten(settings, net, clock):
    """Người đổi chế độ đúng lúc bộ theo dõi định hạ: lệnh của bộ theo dõi lệch ``from_mode``, không ghi đè; lượt dò lỗi kế
    tiếp hạ từ chế độ mới."""
    center = _center(settings, net, clock)
    net.up = False
    _steps(center, clock, 2)

    def human_first() -> bool:
        if center.mode == M.ONLINE:
            req = ModeChangeRequest(from_mode=M.ONLINE, to_mode=M.DEGRADED, reason="chuyển sang 4G")
            center.modes.change(req, CHI_HUY)
        return False

    assert center.monitor is not None
    center.monitor._probe = human_first  # đổi giữa lúc dò và lúc hạ
    _steps(center, clock, 1)
    assert center.mode in {M.DEGRADED, M.OFFLINE}
    _steps(center, clock, 1)
    assert center.mode == M.OFFLINE
    changes = _changes(center)
    assert [c["actor"] for c in changes] == ["cb-chihuy-01", MONITOR_ID]
    assert changes[-1]["from_mode"] == "DEGRADED"
    assert center.ledger.verify()


def test_no_monitor_without_a_probe_address(settings):
    """Mặc định không dò gì (demo chạy OFFLINE, bất biến 7): không có địa chỉ dò thì không có bộ theo dõi."""
    assert settings.mode_probe_url is None
    assert CommandCenter(settings, use_configured_client=False).monitor is None
    probing = settings.model_copy(update={"mode_probe_url": "https://example.com/ping"})
    assert CommandCenter(probing, use_configured_client=False).monitor is not None


def test_http_probe_carries_no_data():
    seen: list[httpx.Request] = []

    def answer(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(503)  # máy chủ trả lời, dù là lỗi: mạng vẫn thông

    assert http_probe("https://example.com/ping", 2.0, transport=httpx.MockTransport(answer))()
    [req] = seen
    assert (req.method, str(req.url), req.content) == ("HEAD", "https://example.com/ping", b"")
    assert "cookie" not in req.headers
    assert "authorization" not in req.headers

    def down(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("không kết nối được", request=request)

    assert not http_probe("https://example.com/ping", 2.0, transport=httpx.MockTransport(down))()


def test_probe_address_must_be_http(settings):
    from pydantic import ValidationError

    from cuunan.config import Settings

    with pytest.raises(ValidationError):
        Settings.model_validate(settings.model_dump() | {"mode_probe_url": "ftp://example.com"})


def test_mode_view_shows_the_suggestion(settings, net, clock, monkeypatch):
    from fastapi.testclient import TestClient

    from cuunan.api import main as api

    monkeypatch.setattr(api, "get_settings", lambda: settings.model_copy(update={"mode": M.ONLINE}))
    with TestClient(api.app) as c:
        center = api.app.state.center
        center.connect_monitor(net, clock=clock, failures=3, stable_s=STABLE_S)
        net.up = False
        _steps(center, clock, 3)
        net.up = True
        _steps(center, clock, 41)
        body = c.get("/api/mode").json()
        assert (body["mode"], body["kind"], body["changed_by"], body["upgrade_suggested"]) == (
            "OFFLINE",
            "tu_dong",
            f"system:{MONITOR_ID}",
            True,
        )
