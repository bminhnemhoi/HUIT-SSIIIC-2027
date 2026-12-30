"""F32 US7: bộ giả lập trả lời cho diễn tập và Chung kết (contracts/checkin-flow.md mục "Bộ giả lập trả lời")."""

from __future__ import annotations

import json
from datetime import timedelta
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from cuunan.api import main as api
from cuunan.checkin.service import CheckInError
from cuunan.service import CommandCenter
from tests.conftest import T0, Clock
from tests.test_api import TRUC
from tests.test_checkin_rounds import CMD, TRUC_ACTOR, entries, go_online, homes, opened, real_center, sent

REPLIES = Path(__file__).resolve().parents[2] / "data" / "reference" / "checkin_sim_replies.json"


N_SIM = 120  # đủ nhiều để chắc chắn có câu trùng giờ đến (độ trễ 60–900 giây): thứ tự giữa chúng cũng phải cố định


def _run(settings, seed: int) -> tuple[list[tuple[str, str]], CommandCenter]:
    clock = Clock(T0)
    center = CommandCenter(settings, use_configured_client=False, clock=clock)
    rid = sent(center, homes(N_SIM))
    assert center.checkin.start_simulator(rid, TRUC_ACTOR, seed=seed) == N_SIM
    clock.advance(minutes=20)
    center.tick()
    replies = entries(center, "CHECKIN:REPLY")
    assert replies
    assert all(e.payload["simulated"] for e in replies)
    return [(e.payload["household_id"], e.payload["result"]) for e in replies], center


def test_simulator_is_deterministic(settings, checkin_template):
    """AC-F32-23: cùng hạt giống cho cùng tập câu trả lời, cùng thứ tự; câu nào không định tuyến được thì vào cổng."""
    first, center = _run(settings, seed=7)
    again, _ = _run(settings, seed=7)
    other, _ = _run(settings, seed=8)
    assert first == again
    assert first != other
    (started,) = entries(center, "CHECKIN:SIMULATOR")
    assert started.payload["seed"] == 7
    to_gate = sum(1 for _, result in first if result in {"can_giup", "tra_loi_khac"})
    assert (
        len(center.store.messages) == to_gate
    )  # "Cần giúp" và câu khác thành tin của cổng, mang khóa liên lạc
    assert all(m.contact_ref and m.contact_ref.startswith("ref-") for m in center.store.messages.values())
    results = {result for _, result in first}
    assert {"on", "da_so_tan"} <= results


def test_simulator_refuses_real_channel(settings, clock, checkin_template):
    """AC-F32-24: đợt có người nhận trên kênh thật: bật bộ giả lập bị từ chối, không câu trả lời giả nào."""
    center, real = real_center(settings, clock)
    go_online(center)
    rid = opened(center, homes(3))
    center.checkin.approve(rid, CMD)
    center.checkin.pump()
    assert len(real.sent) == 3
    with pytest.raises(CheckInError) as err:
        center.checkin.start_simulator(rid, TRUC_ACTOR, seed=1)
    assert err.value.status_code == 409
    clock.advance(minutes=20)
    center.tick()
    assert not entries(center, "CHECKIN:SIMULATOR")
    assert not entries(center, "CHECKIN:REPLY")


def test_simulator_needs_waiting_round(center, checkin_template):
    rid = opened(center, homes(2))
    with pytest.raises(CheckInError) as err:
        center.checkin.start_simulator(rid, TRUC_ACTOR, seed=1)
    assert err.value.status_code == 409


def test_simulator_http(settings, monkeypatch, checkin_template):
    monkeypatch.setattr(api, "get_settings", lambda: settings)
    with TestClient(api.app) as client:
        center = api.app.state.center
        rid = sent(center, homes(5))
        assert client.get(f"/api/checkins/{rid}", headers=TRUC).json()["simulator_on"] is False
        r = client.post(f"/api/checkins/{rid}/simulator", headers=TRUC, json={"seed": 3})
        assert r.status_code == 200, r.text
        assert r.json() == {"scheduled": 5}
        assert client.get(f"/api/checkins/{rid}", headers=TRUC).json()["simulator_on"] is True
        assert [e.payload["seed"] for e in entries(center, "CHECKIN:SIMULATOR")] == [3]


def test_sim_replies_are_synthetic():
    """T002: câu "trả lời khác" tổng hợp, có dấu và không dấu, không tên hay số thật, không khớp từ khóa điểm danh."""
    from cuunan.checkin.replies import parse_checkin_reply

    data = json.loads(REPLIES.read_text(encoding="utf-8"))
    rows = data["replies"]
    assert data["synthetic"] is True
    assert len(rows) >= 30
    assert len(set(rows)) == len(rows)
    assert any(r.isascii() for r in rows)
    assert any(not r.isascii() for r in rows)
    assert all(parse_checkin_reply(r) is None for r in rows)
    assert not any(any(ch.isdigit() for ch in r) for r in rows)


def test_simulated_replies_respect_deadline(settings, checkin_template):
    """Câu giả đến sau hạn thì mang cờ "muộn": độ trễ 1–15 phút theo giờ kịch bản, hạn 30 phút."""
    clock = Clock(T0)
    center = CommandCenter(settings, use_configured_client=False, clock=clock)
    rid = sent(center, homes(20), minutes=30)
    center.checkin.start_simulator(rid, TRUC_ACTOR, seed=11)
    clock.advance(minutes=31)
    center.tick()
    replies = entries(center, "CHECKIN:REPLY")
    assert replies
    assert not any(e.payload["late"] for e in replies)
    assert center.checkin.round(rid).state == "da_dong"
    assert all(e.at <= T0 + timedelta(minutes=16) for e in replies)
