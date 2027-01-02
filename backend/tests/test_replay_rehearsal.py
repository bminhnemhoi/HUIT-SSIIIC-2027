"""Diễn tập GĐ1 (F04 US6): tạm dừng, chạy tiếp, tua, đồng hồ sau tin cuối, phiên mới, độ trễ.

AC-F04-20, 21, 22, 24, 25. Thời gian thực được thay bằng đồng hồ giả (``FakeMono``) truyền vào ``ReplayRunner``; luồng
phát kiểm lại lịch mỗi ``POLL_S`` nên kiểm thử không phải ngủ theo nhịp kịch bản.
T036, T037, T038, T041 viết thay Vai E; T040 của Vai B (Minh, 16/12/2026). Chủ F04 rà lại.
"""

from __future__ import annotations

import threading
import time
from datetime import timedelta

import pytest

from cuunan.domain.enums import ActorKind, Role
from cuunan.domain.state_machine import Actor
from cuunan.ledger import verify_lines
from cuunan.replay.runner import ReplayConflictError, ReplayRunner
from tests.test_replay_control import CHI_HUY, scenario

QUAN_TRI = Actor(ActorKind.HUMAN, "quan-tri-d", Role.QUAN_TRI)


class FakeMono:
    """Đồng hồ đơn điệu giả: chỉ chạy khi kiểm thử gọi ``advance``."""

    def __init__(self) -> None:
        self.t = 1000.0
        self._lock = threading.Lock()

    def __call__(self) -> float:
        with self._lock:
            return self.t

    def advance(self, seconds: float) -> None:
        with self._lock:
            self.t += seconds


class Recorder:
    """Thay ``center.ingest``: ghi mã tin kịch bản theo thứ tự tiêm; ``delay_s`` giả cổng chậm (thời gian giả)."""

    def __init__(self, mono: FakeMono | None = None, delay_s: float = 0.0) -> None:
        self.sent: list[str] = []
        self.mono = mono
        self.delay_s = delay_s

    def __call__(self, *args, source_ref=None, **kwargs):
        if self.mono is not None and self.delay_s:
            self.mono.advance(self.delay_s)
        self.sent.append(source_ref)


def wait_until(cond, timeout=5.0):
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        if cond():
            return True
        time.sleep(0.01)
    return False


@pytest.fixture
def runners():
    """Mọi trình phát tạo trong kiểm thử được dừng ở cuối, để không để luồng phát nào sống sang kiểm thử khác."""
    made: list[ReplayRunner] = []
    yield made
    for r in made:
        r.stop()


@pytest.fixture
def make_runner(center, runners):
    def make(mono):
        r = ReplayRunner(center, monotonic=mono, stop_timeout_s=2.0)
        runners.append(r)
        return r

    return make


# ------------------------------------------------------------------ AC-F04-20
def test_pause_resume_no_duplicate_no_loss(center, data_dir, monkeypatch, make_runner):
    mono = FakeMono()
    rec = Recorder()
    monkeypatch.setattr(center, "ingest", rec)
    monkeypatch.setattr(center, "tick", lambda: [])
    sc = scenario(data_dir, [0, 600, 1200, 1800])  # mỗi 10 phút kịch bản = 10 giây thực ở 60x
    runner = make_runner(mono)
    runner.start(sc, speed=60, requested_by=CHI_HUY)
    assert wait_until(lambda: len(rec.sent) == 1)
    mono.advance(5)  # nửa đường tới tin 2
    runner.pause(CHI_HUY)
    assert runner.status.paused
    frozen = center.now()
    mono.advance(300)  # dừng 5 phút thực
    time.sleep(0.2)
    assert len(rec.sent) == 1  # không tin nào tiêm trong lúc dừng
    assert center.now() == frozen  # đồng hồ kịch bản đứng yên
    runner.resume(CHI_HUY)
    time.sleep(0.2)
    assert len(rec.sent) == 1  # còn 5 giây nữa mới tới tin 2
    mono.advance(5)
    assert wait_until(lambda: len(rec.sent) == 2)
    mono.advance(20)
    assert wait_until(lambda: len(rec.sent) == 4)
    assert rec.sent == [f"T-CONTROL-{i}" for i in range(4)]
    actions = [e.action for e in center.ledger if e.action.startswith("REPLAY:")]
    assert actions[:3] == ["REPLAY:BAT_DAU", "REPLAY:TAM_DUNG", "REPLAY:CHAY_TIEP"]


def test_pause_and_resume_need_a_running_replay(center, data_dir, make_runner):
    runner = make_runner(FakeMono())
    with pytest.raises(ReplayConflictError):
        runner.pause(CHI_HUY)
    with pytest.raises(ReplayConflictError):
        runner.resume(CHI_HUY)


# ------------------------------------------------------------------ AC-F04-21
def test_seek_forward_injects_skipped_messages_in_order(center, data_dir, monkeypatch, make_runner):
    mono = FakeMono()
    rec = Recorder()
    monkeypatch.setattr(center, "ingest", rec)
    monkeypatch.setattr(center, "tick", lambda: [])
    hours = [0, 2, 4, 6, 7.5, 9]  # từ giờ gốc của kịch bản
    sc = scenario(data_dir, [int(h * 3600) for h in hours])
    runner = make_runner(mono)
    runner.start(sc, speed=60, requested_by=CHI_HUY)
    assert wait_until(lambda: len(rec.sent) == 1)
    runner.pause(CHI_HUY)
    target = sc.base_time + timedelta(hours=7)
    runner.seek(target, CHI_HUY)
    assert wait_until(lambda: len(rec.sent) == 4)  # tin ở giờ 2, 4, 6 được tiêm ngay, theo thứ tự
    assert rec.sent == ["T-CONTROL-0", "T-CONTROL-1", "T-CONTROL-2", "T-CONTROL-3"]
    assert wait_until(lambda: center.now() == target)  # đồng hồ đặt ở mốc sau khi tiêm xong
    assert runner.status.paused  # tua khi đang dừng: vẫn dừng
    with pytest.raises(ReplayConflictError, match="tua lùi"):
        runner.seek(sc.base_time + timedelta(hours=5), CHI_HUY)
    runner.resume(CHI_HUY)
    mono.advance(30 * 60 / 60 + 0.1)  # 30 phút kịch bản tới tin giờ 7.5
    assert wait_until(lambda: len(rec.sent) == 5)
    seek = [e for e in center.ledger if e.action == "REPLAY:TUA"]
    assert len(seek) == 1
    assert seek[0].payload["injected"] == 3


# ------------------------------------------------------------------ AC-F04-22
def test_clock_keeps_running_after_end(center, data_dir, monkeypatch, make_runner):
    mono = FakeMono()
    rec = Recorder()
    monkeypatch.setattr(center, "ingest", rec)
    monkeypatch.setattr(center, "tick", lambda: [])
    sc = scenario(data_dir, [0, 60])
    runner = make_runner(mono)
    runner.start(sc, speed=60, requested_by=CHI_HUY)
    mono.advance(1.01)
    assert wait_until(lambda: not runner.status.running)
    last = sc.base_time + timedelta(seconds=60)
    assert center.now() == last
    mono.advance(600)  # 10 phút thực
    assert center.now() == last + timedelta(minutes=10)


def test_periodic_tick_sees_the_clock_after_the_end(center, data_dir, make_runner):
    """F04 T045: tác vụ định kỳ của F03 (I4) dùng đồng hồ chạy tiếp sau tin cuối, nên một P1 chưa có đội vẫn được
    báo quá hạn khi buổi diễn tập đã phát hết tin."""
    mono = FakeMono()
    sc = scenario(data_dir, [0])
    runner = make_runner(mono)
    runner.start(sc, speed=60, requested_by=CHI_HUY)
    assert wait_until(lambda: not runner.status.running)
    (inc,) = center.store.incidents.values()
    assert inc.triage is not None
    assert inc.triage.category.value == "P1"

    def overdue_alerts():
        return [e for e in center.ledger if e.action == "ALERT:P1_QUA_HAN"]

    center.tick()
    assert not overdue_alerts()  # vừa phát xong: chưa quá hạn
    minutes = center.settings.p1_escalation_minutes
    mono.advance(minutes * 60 + 60)  # quá T phút thực sau tin cuối
    center.tick()
    (alert,) = overdue_alerts()
    assert alert.incident_id == inc.incident_id
    assert alert.at == sc.base_time + timedelta(minutes=minutes + 1)


# ------------------------------------------------------------------ AC-F04-24
def test_new_session_archives_previous_ledger(center, data_dir):
    runner = ReplayRunner(center)
    runner.run_sync(scenario(data_dir, [0, 60]))
    old_boot = center.store.boot_id
    seq_before = center.store.last_seq
    assert seq_before > 0
    new_boot = runner.reset_demo(QUAN_TRI)
    archives = list((center.settings.state_dir / "ledger-archive").glob("*.jsonl"))
    assert len(archives) == 1
    assert verify_lines(archives[0].read_text(encoding="utf-8").splitlines())  # chuỗi cũ còn kiểm chứng được
    assert not center.store.incidents
    assert not center.store.messages
    assert center.store.last_seq >= seq_before  # số thứ tự sự kiện không về 0
    first = next(iter(center.ledger))
    assert first.action == "LEDGER:CHUOI_MOI"
    assert first.payload["previous_boot_id"] == old_boot
    assert first.payload["boot_id"] == new_boot


# ------------------------------------------------------------------ AC-F04-25
def test_status_reports_max_lag_when_gate_is_slow(center, data_dir, monkeypatch, make_runner):
    mono = FakeMono()
    rec = Recorder(mono, delay_s=5.0)  # mỗi tin mất 5 giây (thời gian giả)
    monkeypatch.setattr(center, "ingest", rec)
    monkeypatch.setattr(center, "tick", lambda: [])
    sc = scenario(data_dir, [0, 600, 1200, 1800])  # 1 giây thực giữa hai tin ở 600x
    runner = make_runner(mono)
    runner.start(sc, speed=600, requested_by=CHI_HUY)
    assert wait_until(lambda: not runner.status.running)
    assert rec.sent == [f"T-CONTROL-{i}" for i in range(4)]  # không bỏ, không đảo
    assert runner.status.max_lag_s == pytest.approx(12.0)  # tin cuối: lịch 3 giây, thực tế 15 giây
    assert runner.status.late_count == 3
