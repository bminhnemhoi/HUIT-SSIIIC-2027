"""Điều khiển trình phát lại: không bao giờ có hai buổi phát lại chạy song song.

Trước đây ``stop()`` chỉ chờ luồng 5 s rồi báo đã dừng; ``start()`` lại xóa chung một cờ dừng, nên luồng cũ (kẹt
trong một tin xử lý chậm, ví dụ LLM) chạy tiếp song song với luồng mới (audit r5). Ở tốc độ cao, vòng phát không
kiểm cờ dừng nên dừng rồi vẫn gửi hết kịch bản.
"""

from __future__ import annotations

import json
import threading

import pytest

from cuunan.domain.enums import ActorKind, Channel, Role
from cuunan.domain.state_machine import Actor
from cuunan.replay.runner import ReplayConflictError, ReplayRunner
from cuunan.replay.scenario import load_scenario
from tests.test_center_flow import MSG_A

CHI_HUY = Actor(ActorKind.HUMAN, "chi-huy-a", Role.CHI_HUY)


def scenario(data_dir, offsets, name="T-CONTROL"):
    folder = data_dir / "scenarios" / name
    folder.mkdir(parents=True)
    rows = [{"msg_id": f"{name}-{i}", "t_offset_s": t, "text": MSG_A} for i, t in enumerate(offsets)]
    (folder / "messages.jsonl").write_text("\n".join(json.dumps(r) for r in rows), encoding="utf-8")
    (folder / "labels.jsonl").write_text("", encoding="utf-8")
    return load_scenario(data_dir, name)


class SlowIngest:
    """Thay ``center.ingest``: mỗi tin chặn tới khi được thả, như một lời gọi LLM chậm."""

    def __init__(self) -> None:
        self.entered = threading.Event()
        self.release = threading.Event()
        self.calls = 0

    def __call__(self, *args: object, **kwargs: object) -> None:
        self.calls += 1
        self.entered.set()
        assert self.release.wait(10)


def replay_threads() -> int:
    return sum(1 for t in threading.enumerate() if t.name == "replay" and t.is_alive())


def test_stop_during_a_slow_message_then_start_never_runs_two_replays(center, data_dir, monkeypatch):
    slow = SlowIngest()
    monkeypatch.setattr(center, "ingest", slow)
    sc = scenario(data_dir, [0, 0, 0])
    runner = ReplayRunner(center, stop_timeout_s=0.1)
    runner.start(sc, speed=100_000, requested_by=CHI_HUY)
    assert slow.entered.wait(5)
    runner.stop(CHI_HUY)  # luồng còn kẹt trong tin đầu
    runner.stop(CHI_HUY)  # bấm dừng lần nữa: không ghi trùng
    assert runner.status.running  # trung thực: chưa dừng hẳn
    with pytest.raises(ReplayConflictError, match="chưa dừng xong"):
        runner.start(sc, speed=100_000, requested_by=CHI_HUY)
    assert replay_threads() == 1
    slow.release.set()
    thread = runner._thread
    assert thread is not None
    thread.join(5)
    assert not runner.status.running
    # Cờ dừng được kiểm trước mỗi tin, kể cả khi tốc độ cao không phải chờ: tin 2 và 3 không được gửi.
    assert (slow.calls, runner.status.sent) == (1, 1)
    runner.start(sc, speed=100_000, requested_by=CHI_HUY)  # luồng cũ đã hết: chạy lại được
    again = runner._thread
    assert again is not None
    again.join(5)
    assert (slow.calls, runner.status.sent, replay_threads()) == (4, 3, 0)
    actions = [e.action for e in center.ledger if e.action.startswith("REPLAY:")]
    assert actions == ["REPLAY:BAT_DAU", "REPLAY:DUNG", "REPLAY:BAT_DAU"]


def test_concurrent_starts_let_exactly_one_replay_run(center, data_dir):
    sc = scenario(data_dir, [0, 3600])
    runner = ReplayRunner(center)
    barrier = threading.Barrier(6)
    outcomes: list[str] = []

    def press_start() -> None:
        barrier.wait()
        try:
            runner.start(sc, speed=1, requested_by=CHI_HUY)
            outcomes.append("ok")
        except ReplayConflictError:
            outcomes.append("409")

    presses = [threading.Thread(target=press_start) for _ in range(6)]
    for p in presses:
        p.start()
    for p in presses:
        p.join(10)
    try:
        assert sorted(outcomes) == ["409"] * 5 + ["ok"]
        assert replay_threads() == 1
    finally:
        runner.stop(CHI_HUY)
    assert replay_threads() == 0


# ------------------------------------------------------------------ phát lại trên kho đã dùng (audit r6)
USED_STORE = "Bấm “Làm mới dữ liệu demo” rồi phát lại"


def test_replay_into_a_used_store_is_refused_before_touching_anything(center, data_dir):
    sc = scenario(data_dir, [0, 60])
    runner = ReplayRunner(center)
    runner.run_sync(sc)
    incidents, entries, last_seq, now = (
        dict(center.store.incidents),
        len(center.ledger),
        center.store.last_seq,
        center.now(),
    )
    for again in (lambda: runner.run_sync(sc), lambda: runner.start(sc, speed=1, requested_by=CHI_HUY)):
        with pytest.raises(ReplayConflictError, match=USED_STORE) as exc:
            again()
        assert "1 sự vụ (2 tin)" in str(exc.value)
    assert center.store.incidents == incidents  # trước đây: tin lần hai gộp vào sự vụ cũ
    assert (len(center.ledger), center.store.last_seq, center.now()) == (entries, last_seq, now)
    assert replay_threads() == 0
    assert not runner.status.running


def test_replay_after_a_demo_reset_starts_clean(center, data_dir, commander):
    sc = scenario(data_dir, [0, 60])
    runner = ReplayRunner(center)
    runner.run_sync(sc)
    first = set(center.store.incidents)
    runner.reset_demo(commander)
    status = runner.run_sync(sc)
    assert (status.sent, status.errors) == (2, [])
    assert len(center.store.incidents) == 1
    assert not first & set(center.store.incidents)  # sự vụ mới, không phải sự vụ cũ được gộp thêm
    assert center.ledger.verify()


def test_a_live_message_before_the_replay_also_needs_a_reset(center, data_dir):
    center.ingest(MSG_A, Channel.WEB)
    with pytest.raises(ReplayConflictError, match=USED_STORE):
        ReplayRunner(center).start(scenario(data_dir, [0]), speed=1, requested_by=CHI_HUY)
