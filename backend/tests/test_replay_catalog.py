"""Thẻ mô tả kịch bản của màn Diễn tập (F04 T049): vai trò tập, kênh gốc mô phỏng; không lộ tập giữ riêng hay lời tin."""

from __future__ import annotations

import json
import time
from datetime import datetime

from cuunan.config import get_settings
from cuunan.replay import catalog
from tests.test_api import CHI_HUY, client  # noqa: F401  (fixture)

TRUC_XA = {"X-Actor-Id": "truc-xa-b", "X-Actor-Role": "truc_xa"}


def _scenario(data_dir, name, meta=None, rows=None):
    folder = data_dir / "scenarios" / name
    folder.mkdir(parents=True)
    rows = rows or [
        {"msg_id": "a", "t_offset_s": 0, "channel": "zalo", "text": "BI MAT MOT"},
        {"msg_id": "b", "t_offset_s": 5400, "channel": "sms", "text": "BI MAT HAI"},
        {"msg_id": "c", "t_offset_s": 60, "channel": "zalo", "text": "BI MAT BA"},
    ]
    (folder / "messages.jsonl").write_text("\n".join(json.dumps(r) for r in rows), encoding="utf-8")
    (folder / "labels.jsonl").write_text('{"msg_id": "a", "urgency": "P1"}\n', encoding="utf-8")
    if meta is not None:
        (folder / "scenario.json").write_text(json.dumps(meta), encoding="utf-8")


def test_card_says_dataset_role_channels_and_hours(client, data_dir):  # noqa: F811
    _scenario(
        data_dir,
        "T-1",
        {
            "title": "Lũ thử",
            "synthetic": True,
            "base_time": "2025-11-19T18:00:00+07:00",
            "dataset_role": "hieu_chuan",
        },
    )
    [card] = client.get("/api/replay/scenarios", headers=TRUC_XA).json()
    assert card == {
        "scenario_id": "T-1",
        "title": "Lũ thử",
        "synthetic": True,
        "dataset_role": "hieu_chuan",
        "label_review_status": "CHUA_RA_SOAT",
        "warning_vi": "Nhãn chưa rà; không dùng làm kết quả",
        "base_time": "2025-11-19T18:00:00+07:00",
        "last_message_at": "2025-11-19T19:30:00+07:00",
        "message_count": 3,
        "origin_channels": {"zalo": 2, "sms": 1},
        "offsets_s": [0, 60, 5400],
    }


def test_card_never_carries_message_text_or_labels(client, data_dir):  # noqa: F811
    _scenario(data_dir, "T-1", {})
    body = client.get("/api/replay/scenarios", headers=CHI_HUY).text
    assert "BI MAT" not in body
    assert "P1" not in body


def test_undeclared_role_counts_as_development_and_synthetic_is_not_assumed(client, data_dir):  # noqa: F811
    _scenario(data_dir, "T-1")
    [card] = client.get("/api/replay/scenarios", headers=CHI_HUY).json()
    assert card["dataset_role"] == "phat_trien"
    assert card["title"] == "T-1"
    assert card["synthetic"] is False  # kịch bản không khai thì không tự nhận là tổng hợp


def test_held_out_scenarios_are_never_opened(client, data_dir, monkeypatch):  # noqa: F811
    _scenario(data_dir, "T-1", {})
    _scenario(data_dir, "T-GIU-RIENG", {"dataset_role": "giu_rieng"})
    opened = []
    real = catalog.load_scenario
    monkeypatch.setattr(catalog, "load_scenario", lambda d, n: opened.append(n) or real(d, n))
    cards = client.get("/api/replay/scenarios", headers=CHI_HUY).json()
    assert [c["scenario_id"] for c in cards] == ["T-1"]
    assert opened == ["T-1"]


def test_a_broken_scenario_does_not_hide_the_others(client, data_dir):  # noqa: F811
    _scenario(data_dir, "T-1", {})
    _scenario(data_dir, "T-HONG", {}, rows=[{"msg_id": "khong co loi van"}])
    cards = client.get("/api/replay/scenarios", headers=CHI_HUY).json()
    assert [c["scenario_id"] for c in cards] == ["T-1"]


def test_cards_match_the_playable_list_of_the_repo():
    cards = catalog.scenario_cards(get_settings().data_dir)
    assert [c["scenario_id"][:3] for c in cards] == ["S1-", "S3-", "S5-"]
    assert all(c["dataset_role"] != "giu_rieng" for c in cards)
    s1 = cards[0]
    assert sum(s1["origin_channels"].values()) == s1["message_count"] == 77


def test_status_carries_the_running_scenario_clock(client, data_dir):  # noqa: F811
    """Màn Diễn tập hiện giờ kịch bản đang chạy, không phải giờ của tin vừa tiêm: giữa hai tin đồng hồ vẫn đi."""
    assert client.get("/api/replay").json()["clock_now"] is None  # chưa phát thì chưa có giờ kịch bản
    base = "2025-11-19T18:00:00+07:00"
    _scenario(
        data_dir,
        "T-1",
        {"base_time": base},
        rows=[
            {"msg_id": "a", "t_offset_s": 0, "text": "nước lên"},
            {"msg_id": "b", "t_offset_s": 360000, "text": "nước lên nữa"},
        ],
    )
    body = {"scenario": "T-1", "speed": 3600}
    assert client.post("/api/replay/start", json=body, headers=CHI_HUY).status_code == 200
    try:
        deadline = time.monotonic() + 10
        while client.get("/api/replay").json()["sent"] < 1 and time.monotonic() < deadline:
            time.sleep(0.02)
        first = client.get("/api/replay").json()
        time.sleep(0.2)
        client.post("/api/replay/pause", headers=CHI_HUY)
        held = client.get("/api/replay").json()
        assert held["sent"] == first["sent"] == 1  # chưa tới tin thứ hai
        assert held["scenario_time"] == base  # giờ của tin vừa tiêm đứng yên
        assert datetime.fromisoformat(held["clock_now"]) > datetime.fromisoformat(first["clock_now"])
        time.sleep(0.1)
        assert client.get("/api/replay").json()["clock_now"] == held["clock_now"]  # tạm dừng thì đứng
    finally:
        client.post("/api/replay/stop", headers=CHI_HUY)
