"""F04 AC-F04-10, AC-F04-11: dừng rồi bấm lại không bao giờ chạy hai luồng phát; lệnh dừng nói thật "chưa dừng xong";
phát lại bị từ chối khi kho đã dùng hoặc khi nhật ký đã có bản ghi muộn hơn giờ gốc của kịch bản (đồng hồ sẽ lùi).

Bản ghi nào được tính cho "đồng hồ lùi": mọi bản ghi của nhật ký hiện tại TRỪ dòng sổ sách của chính chuỗi và của trình
phát (``LEDGER:*``, ``DEMO_RESET*``, ``REPLAY:*``). Chuỗi mới sau khi làm mới dữ liệu demo mở bằng ``LEDGER:CHUOI_MOI``
mang giờ máy, nên nếu tính dòng đó thì mọi lượt phát S1 sau một lần làm mới đều bị từ chối.
"""

from __future__ import annotations

import json
import shutil
import socket
import threading
import time
from datetime import UTC, timedelta

import pytest
from fastapi.testclient import TestClient

from cuunan.api import main as api
from cuunan.config import Settings, get_settings
from cuunan.domain.enums import ActorKind, Channel
from cuunan.domain.households import HouseholdState
from cuunan.replay import list_scenarios, load_scenario
from cuunan.replay.runner import ReplayConflictError, ReplayRunner
from cuunan.replay.scenario import settings_for
from cuunan.service import CommandCenter
from tests.conftest import Clock
from tests.test_center_flow import MSG_A
from tests.test_replay import _s1_rules_replay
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
    # Khởi động lại chỉ thêm đúng một dòng MODE:KHOI_DONG (F19), không có gì khác.
    assert len(restarted.ledger) == before[0] + 1
    assert list(restarted.ledger)[-1].action == "MODE:KHOI_DONG"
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
    for action in (
        "LEDGER:CHUOI_MOI",
        "DEMO_RESET",
        "DEMO_RESET:THAT_BAI",
        "REPLAY:BAT_DAU",
        "REPLAY:DUNG",
        "AUTH:DANG_NHAP_SAI",
    ):
        center.ledger.append(actor_kind=ActorKind.SYSTEM, actor_id="t", action=action, at=late)
    status = ReplayRunner(center).run_sync(sc)
    assert (status.sent, status.errors) == (1, [])


def test_a_desk_left_idle_after_the_reset_can_still_start_the_replay(settings, data_dir):
    """Buổi diễn: làm mới dữ liệu lúc khởi động, vài phút sau mới bấm phát.

    Sổ hộ mẫu ghi "ở lại, an toàn" tới tối 19/11/2025. Tính theo giờ máy thì chúng hết hạn từ lâu, và lượt canh giờ đã ghi
    32 dòng ``HOUSEHOLD:STATUS`` mang giờ hôm nay, nên nút Bắt đầu phát trả 409."""
    sc = scenario(data_dir, [0])
    register = data_dir / "scenarios" / settings.scenario / "households.json"
    register.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy(Settings(_env_file=None).data_dir / "scenarios" / settings.scenario / register.name, register)
    wall = Clock(sc.base_time + timedelta(days=400))
    center = CommandCenter(settings, use_configured_client=False, clock=wall)
    runner = ReplayRunner(center)
    runner.reset_demo(CHI_HUY)
    wall.advance(minutes=10)
    center.tick()
    assert [e.action for e in center.ledger] == ["LEDGER:CHUOI_MOI"]
    states = {center.households.current_state(h.household_id) for h in center.households.all_households()}
    assert HouseholdState.MAT_LIEN_LAC in states, "đọc trạng thái thì hạn vẫn được áp"
    assert HouseholdState.O_LAI_AN_TOAN not in states

    status = runner.run_sync(sc)
    assert (status.sent, status.errors) == (1, [])
    center.set_clock(
        lambda: sc.base_time + timedelta(hours=12)
    )  # giờ kịch bản đi qua các hạn đó: nay mới ghi
    center.tick()
    expired = [
        e for e in center.ledger if e.action == "HOUSEHOLD:STATUS" and e.payload["source"] == "het_han"
    ]
    assert expired
    assert center.ledger.verify()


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


# ------------------------------------------------------------------ F04 US1, US2 (Vai E): lịch, cổng, tất định, OFFLINE
S1_ID = "S1-dong-dak-lak-2025-11"
HAS_S1 = S1_ID in list_scenarios(get_settings().data_dir)
PHONE = "0900000123"  # số tổng hợp


class RecordingIngest:
    """Thay ``center.ingest``: chỉ ghi mã tin kịch bản, giờ nhận và đồng hồ ảo lúc tiêm; không chạy pipeline."""

    def __init__(self, now: list[float] | None = None) -> None:
        self.calls: list[tuple[str | None, object, float | None]] = []
        self._now = now

    def __call__(self, text, channel, received_at=None, **kwargs):
        self.calls.append((kwargs.get("source_ref"), received_at, self._now[0] if self._now else None))


def _one_message(data_dir, text: str, name: str = "T-GATE", channel: str = "zalo"):
    folder = data_dir / "scenarios" / name
    folder.mkdir(parents=True)
    row = {
        "msg_id": f"{name}-0",
        "t_offset_s": 0,
        "channel": channel,
        "sender_kind": "nan_nhan",
        "text": text,
    }
    (folder / "messages.jsonl").write_text(json.dumps(row, ensure_ascii=False), encoding="utf-8")
    return load_scenario(data_dir, name)


@pytest.mark.skipif(not HAS_S1, reason="chưa có S1")
def test_s1_order_and_schedule_at_60x_virtual_clock(center, monkeypatch):
    """AC-F04-01, AC-F04-07: phát S1 ở 60x với đồng hồ ảo. Hàm chờ giả ``wait(stop, giây) -> đã dừng`` tiến đồng hồ
    ảo thay vì ngủ, nên kiểm thử chạy ngay mà vẫn đo được lịch: tin thứ i được tiêm lúc độ lệch / 60 giây."""
    s1 = load_scenario(get_settings().data_dir, S1_ID)
    now = [0.0]
    rec = RecordingIngest(now)
    monkeypatch.setattr(center, "ingest", rec)

    def wait(stop: threading.Event, seconds: float) -> bool:
        now[0] += max(seconds, 0.0)
        return stop.is_set()

    runner = ReplayRunner(center, monotonic=lambda: now[0], wait=wait)
    runner.start(s1, speed=60.0, requested_by=CHI_HUY)
    assert runner._thread is not None
    runner._thread.join(10)
    assert len(rec.calls) == len(s1.messages) == 77
    assert [c[0] for c in rec.calls] == [m.msg_id for m in s1.messages]
    assert [c[1] for c in rec.calls] == [s1.at(m) for m in s1.messages]  # giờ gốc cộng độ lệch
    assert [round(c[2] or 0.0, 6) for c in rec.calls] == [round(m.t_offset_s / 60, 6) for m in s1.messages]
    assert runner.status.errors == []


def test_injection_lateness_under_one_second(center, data_dir, monkeypatch):
    """AC-F04-01 theo thời gian thực: 5 tin cách nhau 60 giây kịch bản, phát 60x (1 giây thực mỗi tin)."""
    rec = RecordingIngest()
    monkeypatch.setattr(center, "ingest", rec)
    sc = scenario(data_dir, [0, 60, 120, 180, 240], name="T-LATE")
    runner = ReplayRunner(center)
    runner.start(sc, speed=60.0, requested_by=CHI_HUY)
    assert runner._thread is not None
    runner._thread.join(15)
    assert len(rec.calls) == 5
    assert (
        runner.status.max_lag_s <= 1.0
    )  # [Mục tiêu] của tiêu chí 1; tên trường theo contracts/replay-api.md


def test_injected_messages_pass_the_intake_gate(center, data_dir):
    """AC-F04-05 (phần cổng): mã tin kịch bản làm tham chiếu nguồn, số liên lạc chỉ còn là khóa, đúng một bản ghi
    nhận tin, nhật ký không chứa số thô. Phần kênh ``replay`` ở kiểm thử dưới (F04 T010)."""
    sc = _one_message(data_dir, f"Cuu voi nuoc len toi mai thon My Xuan xa Hoa Thinh, goi {PHONE}")
    assert ReplayRunner(center).run_sync(sc).errors == []
    (msg,) = center.store.messages.values()
    assert msg.source_ref == "T-GATE-0"
    assert PHONE not in msg.text
    assert msg.contact_ref
    assert PHONE not in msg.contact_ref
    received = [e for e in center.ledger if e.action == "MSG:RECEIVED"]
    assert len(received) == 1
    assert PHONE not in json.dumps([e.payload for e in center.ledger], ensure_ascii=False, default=str)


def test_injected_messages_use_replay_channel_and_gate(center, data_dir):
    """AC-F04-05: tin tiêm mang kênh ``replay``; kênh gốc mô phỏng còn trong tin kịch bản cho bộ chấm và màn Diễn tập."""
    sc = _one_message(data_dir, f"Cuu voi nuoc len toi mai thon My Xuan xa Hoa Thinh, goi {PHONE}")
    assert sc.messages[0].origin_channel == Channel.ZALO
    assert ReplayRunner(center).run_sync(sc).errors == []
    (msg,) = center.store.messages.values()
    assert msg.channel == Channel.REPLAY
    assert center.store.outbox  # tin xác nhận của sự vụ phát lại
    assert {m.channel for m in center.store.outbox} == {Channel.REPLAY}


def test_field_text_is_injected_verbatim(center, data_dir):
    """AC-F04-06: trình phát không sửa văn bản tin (không dấu, teencode, tên đơn vị cũ giữ nguyên từng ký tự)."""
    text = "nha e o thon 3 xa hoa thinh huyen tay hoa phu yen, nc len nhanh lm, cuu vs!! co 2 ng gia ko di dc"
    sc = _one_message(data_dir, text, name="T-VERBATIM", channel="sms")
    assert ReplayRunner(center).run_sync(sc).errors == []
    (msg,) = center.store.messages.values()
    assert msg.text == text


# AC-F04-02, AC-F04-03 (T012): khóa hành vi đã có, nên xanh ngay (ngoại lệ có chủ đích của "đỏ trước").
_fresh: dict[str, tuple[CommandCenter, list[str]]] = {}


def _fresh_s1_run(network_guard) -> tuple[CommandCenter, list[str]]:
    """Một lượt phát S1 riêng (nhật ký trong bộ nhớ), kèm các lần thử kết nối ra ngoài máy ghi được trong lượt đó."""
    if "s1" not in _fresh:
        s = get_settings().model_copy(update={"llm_provider": "none", "persist_ledger": False})
        center = CommandCenter(s, use_configured_client=False)
        status = ReplayRunner(center).run_sync(load_scenario(s.data_dir, S1_ID))
        assert status.errors == []
        _fresh["s1"] = (center, network_guard.take())
    return _fresh["s1"]


def _raw_sequence(center: CommandCenter) -> list[tuple]:
    return [
        (m.source_ref, m.channel, m.received_at, m.sender_kind, m.text, m.contact_ref, tuple(m.attachments))
        for m in center.store.messages.values()
    ]


@pytest.mark.skipif(not HAS_S1, reason="chưa có S1")
def test_s1_replays_with_network_blocked(network_guard):
    with pytest.raises(OSError):
        socket.create_connection(
            ("192.0.2.1", 443), timeout=1
        )  # bộ chặn đang bật (TEST-NET-1, không bao giờ tới)
    network_guard.take()
    center, attempts = _fresh_s1_run(network_guard)
    assert attempts == []
    assert len(center.store.messages) == 77


def test_s3_replays_with_network_blocked(network_guard):
    """F04 T034: S3 là tập hiệu chuẩn nên được phát trong kiểm thử; chỉ xem phát hết hay không, không chấm điểm."""
    s = get_settings().model_copy(update={"llm_provider": "none", "persist_ledger": False})
    sc = load_scenario(s.data_dir, "S3-lu-mien-trung-2025-10")
    assert sc.meta["dataset_role"] == "hieu_chuan"
    center = CommandCenter(settings_for(s, sc), use_configured_client=False)
    status = ReplayRunner(center).run_sync(sc)
    assert status.errors == []
    assert len(center.store.messages) == len(sc.messages) == 120
    assert network_guard.take() == []


@pytest.mark.skipif(not HAS_S1, reason="chưa có S1")
def test_two_runs_yield_identical_raw_messages(network_guard):
    first, _ = _s1_rules_replay()
    second, _ = _fresh_s1_run(network_guard)
    a, b = _raw_sequence(first), _raw_sequence(second)
    assert len(a) == 77
    assert a == b  # cùng thứ tự, giờ nhận, văn bản đã che; chỉ mã tin (msg_id) khác


def test_arrival_snapshot_never_breaks_a_replay(center, data_dir, monkeypatch):
    """Ảnh chụp mức sau từng tin (F04 T025) không được biến thành lỗi tiêm tin, kể cả khi cổng trả về rỗng."""
    monkeypatch.setattr(center, "ingest", RecordingIngest())
    sc = scenario(data_dir, [0, 0], name="T-SNAP")
    runner = ReplayRunner(center)
    status = runner.run_sync(sc)
    assert (status.sent, status.errors) == (2, [])
    assert {k: v.level for k, v in runner.arrivals.items()} == {"T-SNAP-0": None, "T-SNAP-1": None}


def test_bad_message_is_logged_and_run_continues(settings, monkeypatch, capsys):
    """F04 T009 (AC-F04-08): tin giữa dài 12000 ký tự (quá 10.000 ký tự của F01 T053) làm cổng tiếp nhận báo lỗi; trình phát ghi lỗi kèm mã tin kịch
    bản, vẫn tiêm tin thứ ba, ``errors`` có đúng một phần tử và lệnh ``cuunan-replay`` trả mã khác 0."""
    from cuunan.replay import cli

    folder = settings.data_dir / "scenarios" / "T-BAD"
    folder.mkdir(parents=True)
    rows = [
        {"msg_id": "T-BAD-1", "t_offset_s": 0, "channel": "zalo", "text": MSG_A},
        {"msg_id": "T-BAD-2", "t_offset_s": 60, "channel": "zalo", "text": "a" * 12000},
        {
            "msg_id": "T-BAD-3",
            "t_offset_s": 120,
            "channel": "zalo",
            "text": "khu pho 3 phuong 9 tuy hoa het do an",
        },
    ]
    (folder / "messages.jsonl").write_text("\n".join(json.dumps(r) for r in rows), encoding="utf-8")
    sc = load_scenario(settings.data_dir, "T-BAD")
    center = CommandCenter(settings, use_configured_client=False)
    status = ReplayRunner(center).run_sync(sc)
    assert status.sent == 3
    assert len(status.errors) == 1
    assert status.errors[0].startswith("T-BAD-2: ")
    assert {m.source_ref for m in center.store.messages.values()} == {"T-BAD-1", "T-BAD-3"}

    monkeypatch.setattr(cli, "get_settings", lambda: settings)
    assert cli.main(["--scenario", "T-BAD", "--provider", "none", "--json"]) == 1
    report = json.loads(capsys.readouterr().out)
    assert report["replay_errors"] == status.errors


def _pace_scenario(settings) -> None:
    folder = settings.data_dir / "scenarios" / "T-PACE"
    folder.mkdir(parents=True)
    rows = [
        {"msg_id": f"T-PACE-{i}", "t_offset_s": i * 60, "channel": "zalo", "text": MSG_A} for i in range(3)
    ]
    (folder / "messages.jsonl").write_text("\n".join(json.dumps(r) for r in rows), encoding="utf-8")
    (folder / "labels.jsonl").write_text("", encoding="utf-8")


def test_paced_cli_replay_reports_lag(settings, monkeypatch, capsys):
    """F04 T048 (AC-F04-25): ``--speed`` phát theo nhịp kịch bản; bảng chỉ số ghi độ trễ lớn nhất và số tin trễ quá 1
    giây. Ở 600x ba tin cách nhau 0,1 giây thực, mỗi tin mất 1,3 giây: tin 2 trễ khoảng 1,2 giây, tin 3 khoảng 2,4."""
    from cuunan.replay import cli

    _pace_scenario(settings)
    real = CommandCenter.ingest

    def slow(self, *a, **k):
        time.sleep(1.3)
        return real(self, *a, **k)

    monkeypatch.setattr(CommandCenter, "ingest", slow)
    monkeypatch.setattr(cli, "get_settings", lambda: settings)
    assert cli.main(["--scenario", "T-PACE", "--provider", "none", "--json", "--speed", "600"]) == 0
    report = json.loads(capsys.readouterr().out)
    assert report["not_injected_msg_ids"] == []  # không bỏ tin nào
    lag = report["replay_lag"]
    assert (lag["speed"], lag["late_threshold_s"], lag["late_count"]) == (600, 1.0, 2)
    assert 2.0 < lag["max_lag_s"] < 5.0


def test_unpaced_cli_replay_has_no_lag_block(settings, monkeypatch, capsys):
    """Không có ``--speed`` thì không phát theo nhịp nên không đo độ trễ: không ghi số 0 như thể đã đo."""
    from cuunan.replay import cli

    _pace_scenario(settings)
    monkeypatch.setattr(cli, "get_settings", lambda: settings)
    assert cli.main(["--scenario", "T-PACE", "--provider", "none", "--json"]) == 0
    assert "replay_lag" not in json.loads(capsys.readouterr().out)
