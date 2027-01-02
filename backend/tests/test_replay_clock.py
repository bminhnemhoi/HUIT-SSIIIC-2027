"""Đồng hồ kịch bản giữa hai tin (F04 FR-005, sửa ngày 24/12/2026 để thời gian tới người nhận của F35 tính đúng).

Trước đây đồng hồ đứng ở giờ của tin vừa tiêm cho tới tin kế tiếp: người trực bấm duyệt sau 5 phút kịch bản mà nhật ký
ghi 0 phút. Thời gian thực là ``FakeMono``, nên kiểm thử không ngủ theo nhịp kịch bản.
"""

from __future__ import annotations

import threading
import time
from datetime import timedelta

from cuunan.domain.enums import Priority
from cuunan.replay.runner import ReplayRunner
from tests.test_replay_control import CHI_HUY, scenario
from tests.test_replay_rehearsal import FakeMono, Recorder, make_runner, runners, wait_until  # noqa: F401


def _fake_gate(center, monkeypatch, gate):
    monkeypatch.setattr(center, "ingest", gate)
    monkeypatch.setattr(center, "tick", lambda: [])
    return gate


class StepGate:
    """Thay ``center.ingest``: mỗi tin chờ một lượt thả riêng."""

    def __init__(self) -> None:
        self.calls = 0
        self.step = threading.Semaphore(0)

    def __call__(self, *args: object, **kwargs: object) -> None:
        self.calls += 1
        assert self.step.acquire(timeout=10)


def test_an_action_between_two_messages_gets_a_time_between_them(center, data_dir, make_runner):  # noqa: F811
    mono = FakeMono()
    sc = scenario(data_dir, [0, 600])  # 10 giây thực giữa hai tin ở 60x
    runner = make_runner(mono)
    runner.start(sc, speed=60, requested_by=CHI_HUY)
    assert wait_until(lambda: runner.status.sent == 1)
    (inc,) = center.store.incidents.values()
    mono.advance(4)  # người trực cần 4 giây thực = 240 giây kịch bản
    center.set_priority(inc.incident_id, Priority.P1, "gọi lại: nước lên nhanh", CHI_HUY)
    (entry,) = [e for e in center.ledger if e.action == "PRIORITY_OVERRIDE"]
    assert entry.at == sc.base_time + timedelta(seconds=240)
    mono.advance(6)
    assert wait_until(lambda: runner.status.sent == 2)
    second = [e for e in center.ledger if e.action == "MSG:RECEIVED"][1]
    assert second.at == sc.at(sc.messages[1])  # tin vẫn mang đúng giờ của kịch bản


def test_the_clock_never_passes_the_next_message_and_never_goes_back(
    center,
    data_dir,
    monkeypatch,
    make_runner,  # noqa: F811
):
    mono = FakeMono()
    gate = _fake_gate(center, monkeypatch, StepGate())
    sc = scenario(data_dir, [0, 600, 1200])
    runner = make_runner(mono)
    runner.start(sc, speed=600, requested_by=CHI_HUY)
    assert wait_until(lambda: gate.calls == 1)  # tin đầu đang xử lý
    mono.advance(1.5)  # đã quá giờ của tin 2 theo lịch
    assert center.now() == sc.base_time  # đang ghi một tin thì đồng hồ đứng ở giờ của tin đó
    seen = [center.now()]
    gate.step.release()
    assert wait_until(lambda: gate.calls == 2)
    seen.append(center.now())
    assert seen[-1] == sc.at(sc.messages[1])  # trễ lịch: không vượt giờ của tin chưa tiêm
    gate.step.release(2)
    mono.advance(0.5)  # tới giờ của tin cuối
    assert wait_until(lambda: seen.append(center.now()) or not runner.status.running)
    mono.advance(3)
    seen.append(center.now())
    assert seen == sorted(seen)
    assert seen[-1] == sc.at(sc.messages[2]) + timedelta(seconds=3)


class HeldLoop:
    """Hàm chờ của trình phát: giữ luồng phát lại cho tới khi kiểm thử thả, để đọc đồng hồ trước khi tin kịp vào."""

    def __init__(self) -> None:
        self.waiting = threading.Event()
        self.go = threading.Event()

    def __call__(self, stop: threading.Event, seconds: float) -> bool:
        self.waiting.set()
        self.go.wait(10)
        time.sleep(0.001)
        return stop.is_set()


def test_a_late_message_still_holds_the_clock(center, data_dir, monkeypatch):
    """Lịch đã qua giờ của tin 2 mà tin chưa vào: đồng hồ dừng ở giờ tin 2, để tin 2 không mang giờ lùi."""
    mono, held = FakeMono(), HeldLoop()
    _fake_gate(center, monkeypatch, Recorder())
    sc = scenario(data_dir, [0, 600, 6000])
    runner = ReplayRunner(center, monotonic=mono, wait=held)
    runner.start(sc, speed=600, requested_by=CHI_HUY)
    try:
        assert held.waiting.wait(5)
        assert runner.status.sent == 1
        mono.advance(3)  # lịch: 1.800 giây kịch bản
        assert center.now() == sc.at(sc.messages[1])
        held.go.set()
        assert wait_until(lambda: runner.status.sent == 2)
        assert wait_until(lambda: center.now() == sc.base_time + timedelta(seconds=1800))
    finally:
        held.go.set()
        runner.stop()


def test_the_clock_does_not_run_ahead_while_a_seek_injects(center, data_dir, monkeypatch):
    mono, held = FakeMono(), HeldLoop()
    _fake_gate(center, monkeypatch, Recorder())
    sc = scenario(data_dir, [0, 3600, 7200])
    runner = ReplayRunner(center, monotonic=mono, wait=held)
    runner.start(sc, speed=60, requested_by=CHI_HUY)
    try:
        assert held.waiting.wait(5)
        mono.advance(10)
        before = center.now()
        assert before == sc.base_time + timedelta(minutes=10)
        gate = _fake_gate(center, monkeypatch, StepGate())
        target = sc.base_time + timedelta(seconds=5400)
        runner.seek(target, CHI_HUY)
        assert center.now() == before  # chưa tin nào được tiêm bù: không nhảy trước, cũng không lùi
        held.go.set()
        assert wait_until(lambda: gate.calls == 1)
        assert center.now() == sc.at(sc.messages[1])  # đang tiêm tin 2, chưa nhảy tới mốc tua
        gate.step.release(2)
        assert wait_until(lambda: any(e.action == "REPLAY:TUA" for e in center.ledger))
        assert center.now() == target
    finally:
        held.go.set()
        runner.stop()


def test_the_clock_keeps_running_after_an_early_stop(center, data_dir, monkeypatch, make_runner):  # noqa: F811
    """Dừng sớm rồi làm tiếp trên hàng chờ: đồng hồ chạy 1x từ lúc dừng, không đứng ở tin cuối đã tiêm."""
    mono = FakeMono()
    rec = _fake_gate(center, monkeypatch, Recorder())
    sc = scenario(data_dir, [0, 3600])
    runner = make_runner(mono)
    runner.start(sc, speed=60, requested_by=CHI_HUY)
    assert wait_until(lambda: len(rec.sent) == 1)
    mono.advance(5)
    runner.stop(CHI_HUY)
    assert wait_until(lambda: not runner.status.running)
    at_stop = center.now()
    assert at_stop == sc.base_time + timedelta(minutes=5)
    mono.advance(90)
    assert center.now() == at_stop + timedelta(seconds=90)
    assert not center.store.messages


def test_ledger_times_never_go_back_while_people_work_during_a_replay(center, data_dir, make_runner):  # noqa: F811
    """Đồng hồ thật, nhiều luồng: người trực đổi mức liên tục trong lúc tin đang vào; giờ trong nhật ký không lùi.

    Hai mươi tin dồn dập rồi một tin rất xa: máy chậm tới đâu vẫn có lúc thao tác rơi vào giữa hai tin."""
    crowd = list(range(0, 1200, 60))
    sc = scenario(data_dir, [*crowd, 1_000_000])
    runner = make_runner(time.monotonic)
    runner.start(sc, speed=1200, requested_by=CHI_HUY)
    flips = between = 0
    while runner.status.running and between < 5:
        between += runner.status.sent == len(crowd)
        with center.store.lock:
            ids = list(center.store.incidents)
        if ids:
            level = Priority.P1 if flips % 2 == 0 else Priority.P2
            center.set_priority(ids[0], level, "đổi mức liên tục trong kiểm thử", CHI_HUY)
            flips += 1
        time.sleep(0.005)
    runner.stop(CHI_HUY)
    assert wait_until(lambda: not runner.status.running)
    assert (runner.status.sent, runner.status.errors) == (len(crowd), [])
    assert flips >= 5
    entries = list(center.ledger)
    first = next(i for i, e in enumerate(entries) if e.action == "REPLAY:BAT_DAU")
    times = [e.at for e in entries[first:]]  # trước đó là dòng sổ sách theo đồng hồ máy
    assert times == sorted(times)
    window = [e.at for e in center.ledger if e.action == "PRIORITY_OVERRIDE"]
    stamps = {sc.at(m) for m in sc.messages}
    assert any(t not in stamps for t in window)  # có thao tác rơi giữa hai tin
