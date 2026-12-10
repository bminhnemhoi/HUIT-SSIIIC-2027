"""F04 AC-F04-10, AC-F04-11: dừng rồi bấm lại không bao giờ chạy hai luồng phát; lệnh dừng nói thật "chưa dừng xong";
phát lại bị từ chối khi kho đã dùng hoặc khi nhật ký đã có bản ghi muộn hơn giờ gốc của kịch bản (đồng hồ sẽ lùi).

Bản ghi nào được tính cho "đồng hồ lùi": mọi bản ghi của nhật ký hiện tại TRỪ dòng sổ sách của chính chuỗi và của trình
phát (``LEDGER:*``, ``DEMO_RESET*``, ``REPLAY:*``). Chuỗi mới sau khi làm mới dữ liệu demo mở bằng ``LEDGER:CHUOI_MOI``
mang giờ máy, nên nếu tính dòng đó thì mọi lượt phát S1 sau một lần làm mới đều bị từ chối.
"""

from __future__ import annotations

import time
from datetime import UTC, timedelta

import pytest
from fastapi.testclient import TestClient

from cuunan.api import main as api
from cuunan.domain.enums import ActorKind, Channel
from cuunan.replay.runner import ReplayConflictError, ReplayRunner
from cuunan.service import CommandCenter
from tests.conftest import Clock
from tests.test_center_flow import MSG_A
from tests.test_replay_control import CHI_HUY, SlowIngest, replay_threads, scenario

BACKWARD = "phát lại sẽ làm đồng hồ lùi"
USED_STORE = "Bấm “Làm mới dữ liệu demo” rồi phát lại"
STILL_STOPPING = "chưa dừng xong"
CHI_HUY_HEADERS = {"X-Actor-Id": "chi-huy-a", "X-Actor-Role": "chi_huy"}


def _snapshot(center: CommandCenter) -> tuple:
    return (
        len(center.ledger),
        center.ledger.head,
        len(center.store.messages),
        len(center.store.incidents),
        center.store.last_seq,
        center.now(),
    )


# ------------------------------------------------------------------ AC-F04-10: dừng rồi bấm lại
def test_stop_then_start_never_runs_two_threads(center, data_dir, monkeypatch):
    slow = SlowIngest()  # cổng chậm: mỗi tin chặn như một lời gọi LLM 6 giây
    monkeypatch.setattr(center, "ingest", slow)
    sc = scenario(data_dir, [0, 0, 0])
    runner = ReplayRunner(center, stop_timeout_s=0.1)
    runner.start(sc, speed=100_000, requested_by=CHI_HUY)
    assert slow.entered.wait(5)
    assert (runner.status.running, runner.status.stopping) == (True, False)

    runner.stop(CHI_HUY)  # luồng còn kẹt trong tin đầu: chưa dừng xong
    assert (runner.status.running, runner.status.stopping) == (True, True)
    with pytest.raises(ReplayConflictError, match=STILL_STOPPING):
        runner.start(sc, speed=100_000, requested_by=CHI_HUY)
    assert replay_threads() == 1

    slow.release.set()
    thread = runner._thread
    assert thread is not None
    thread.join(5)
    assert (runner.status.running, runner.status.stopping) == (False, False)  # luồng tự báo đã dừng hẳn
    assert replay_threads() == 0


def test_stop_answers_stopping_through_the_api(settings, data_dir, monkeypatch):
    monkeypatch.setattr(api, "get_settings", lambda: settings)
    sc = scenario(data_dir, [0, 0], name="T-STOPPING")
    with TestClient(api.app) as client:
        slow = SlowIngest()
        monkeypatch.setattr(api.app.state.center, "ingest", slow)
        api.app.state.runner._stop_timeout_s = 0.1
        body = {"scenario": sc.scenario_id, "speed": 100_000}
        assert client.post("/api/replay/start", json=body, headers=CHI_HUY_HEADERS).status_code == 200
        assert slow.entered.wait(5)
        assert client.get("/api/replay").json()["stopping"] is False

        stopped = client.post("/api/replay/stop", headers=CHI_HUY_HEADERS).json()
        assert (stopped["running"], stopped["stopping"]) == (True, True)  # màn Diễn tập: "chưa dừng xong"
        again = client.post("/api/replay/start", json=body, headers=CHI_HUY_HEADERS)
        assert again.status_code == 409
        assert STILL_STOPPING in again.json()["detail"]

        slow.release.set()
        deadline = time.monotonic() + 10
        while client.get("/api/replay").json()["running"] and time.monotonic() < deadline:
            time.sleep(0.02)
        status = client.get("/api/replay").json()
        assert (status["running"], status["stopping"], status["sent"]) == (False, False, 1)


# ------------------------------------------------------------------ AC-F04-11: kho đã dùng hoặc đồng hồ lùi
def test_start_refused_on_used_store_or_backward_clock(settings, data_dir):
    sc = scenario(data_dir, [0, 60])
    persisted = settings.model_copy(update={"persist_ledger": True})

    # Kho đã có tin (một tin thử gửi qua form lúc 08:00 ngày 12/12/2026): từ chối vì kho đã dùng.
    live_at = Clock(sc.base_time.replace(year=2026, month=12, day=12, hour=8, minute=0))
    first = CommandCenter(persisted, use_configured_client=False, clock=live_at)
    first.ingest(MSG_A, Channel.WEB, live_at())
    before = _snapshot(first)
    for attempt in (lambda r: r.start(sc, speed=1, requested_by=CHI_HUY), lambda r: r.run_sync(sc)):
        with pytest.raises(ReplayConflictError, match=USED_STORE):
            attempt(ReplayRunner(first))
    assert _snapshot(first) == before
    first.ledger.close()  # tiến trình cũ đã tắt: nhả tệp kho nhật ký (Windows không chuyển được tệp đang mở)

    # Máy chủ khởi động lại với nhật ký ghi ra tệp: kho trống nhưng nhật ký còn bản ghi lúc 08:00 12/12/2026, muộn hơn
    # giờ gốc 19/11/2025 của kịch bản. Phát lại sẽ làm thời điểm trong nhật ký lùi: từ chối, không đổi gì.
    restarted = CommandCenter(persisted, use_configured_client=False, clock=Clock(live_at()))
    assert not restarted.store.messages
    assert len(restarted.ledger) == before[0]
    before = _snapshot(restarted)
    runner = ReplayRunner(restarted)
    for attempt in (lambda: runner.start(sc, speed=1, requested_by=CHI_HUY), lambda: runner.run_sync(sc)):
        with pytest.raises(ReplayConflictError, match=BACKWARD) as exc:
            attempt()
        assert "Làm mới dữ liệu demo" in str(exc.value)
        assert "08:00 12/12/2026" in str(exc.value)
    assert _snapshot(restarted) == before
    assert (runner.status.running, replay_threads()) == (False, 0)
    assert restarted.ledger.verify()

    # Làm mới dữ liệu demo: chuỗi cũ được cất, chuỗi mới chỉ có LEDGER:CHUOI_MOI (giờ máy, không tính) → phát được.
    runner.reset_demo(CHI_HUY)
    assert [e.action for e in restarted.ledger] == ["LEDGER:CHUOI_MOI"]
    status = runner.run_sync(sc)
    assert (status.sent, status.errors) == (2, [])
    assert restarted.ledger.verify()


def test_bookkeeping_lines_do_not_count_as_a_backward_clock(center, data_dir):
    sc = scenario(data_dir, [0])
    late = sc.base_time + timedelta(days=400)
    for action in ("LEDGER:CHUOI_MOI", "DEMO_RESET", "DEMO_RESET:THAT_BAI", "REPLAY:BAT_DAU", "REPLAY:DUNG"):
        center.ledger.append(actor_kind=ActorKind.SYSTEM, actor_id="t", action=action, at=late)
    status = ReplayRunner(center).run_sync(sc)
    assert (status.sent, status.errors) == (1, [])


@pytest.mark.parametrize(
    "action", ["MSG:RECEIVED", "PRIORITY_OVERRIDE", "POLICY:HOI_NGUOI", "ALERT:P1_QUA_HAN"]
)
def test_any_other_late_entry_refuses_the_replay(center, data_dir, action):
    """Bản ghi của người (ghi đè, lời từ chối của cổng chính sách) và của hệ thống đều mang thời điểm thật."""
    sc = scenario(data_dir, [0])
    # bản ghi đổi mức của người phải mang người duyệt và băm đầu vào (F02 D4, D5)
    evidence = {"approver_id": "t", "inputs_hash": "0" * 64} if action == "PRIORITY_OVERRIDE" else {}
    center.ledger.append(
        actor_kind=ActorKind.HUMAN,
        actor_id="t",
        action=action,
        at=sc.base_time + timedelta(seconds=1),
        **evidence,
    )
    with pytest.raises(ReplayConflictError, match=BACKWARD):
        ReplayRunner(center).run_sync(sc)


def test_entries_at_or_before_the_base_time_are_fine(center, data_dir):
    sc = scenario(data_dir, [0])
    for at in (sc.base_time - timedelta(hours=3), sc.base_time):
        center.ledger.append(actor_kind=ActorKind.HUMAN, actor_id="t", action="MSG:RECEIVED", at=at)
    status = ReplayRunner(center).run_sync(sc)
    assert (status.sent, status.errors) == (1, [])


def test_naive_timestamps_are_read_as_utc(center, data_dir):
    """Nhật ký cũ hay sửa tay có giờ không múi: đọc như UTC, không ném TypeError khi so với giờ gốc có múi."""
    sc = scenario(data_dir, [0])
    one_hour_late_utc = (sc.base_time + timedelta(hours=1)).astimezone(UTC).replace(tzinfo=None)
    center.ledger.append(
        actor_kind=ActorKind.HUMAN, actor_id="t", action="MSG:RECEIVED", at=one_hour_late_utc
    )
    with pytest.raises(ReplayConflictError, match=BACKWARD):
        ReplayRunner(center).run_sync(sc)
