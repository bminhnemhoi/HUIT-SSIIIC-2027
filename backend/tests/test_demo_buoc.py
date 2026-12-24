"""Các bước trình diễn chưa có màn hình (tools/demo_buoc.py): chạy với chính ứng dụng trong tiến trình, qua API công khai."""

from __future__ import annotations

import importlib.util
from datetime import timedelta
from pathlib import Path

import pytest

from cuunan.api import main as api
from cuunan.interop.models import HandoffKind
from tests.intake_helpers import wait_for_incident
from tests.test_center_flow import MSG_A
from tests.test_demo_diem_danh import client as client
from tests.test_demo_diem_danh import demo

_PATH = Path(__file__).resolve().parents[2] / "tools" / "demo_buoc.py"
_spec = importlib.util.spec_from_file_location("demo_buoc", _PATH)
assert _spec is not None
assert _spec.loader is not None
buoc = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(buoc)

THEFT = "Có người lạ phá cửa trộm đồ nhà dân đi sơ tán ở thôn Mỹ Xuân xã Hòa Thịnh, gọi 0900000177"


@pytest.fixture
def desk(client):
    def send(method, path, body, headers):
        r = client.request(method, path, json=body, headers=headers)
        is_json = r.headers["content-type"].startswith("application/json")
        return r.status_code, (r.json() if is_json else r.text)

    return demo.Desk(send)


@pytest.fixture
def lines():
    return []


def _ticket(client, desk, text: str) -> str:
    code = desk.call("POST", "/api/messages", demo.OFFICER, {"text": text})["ticket_code"]
    wait_for_incident(client, code)
    return code


def _ordered(client, desk) -> str:
    """Một P1 đã giao đội, đội chưa bấm Nhận."""
    code = _ticket(client, desk, MSG_A)
    plan = desk.call("POST", "/api/dispatch/propose", demo.COMMANDER)
    ids = [a["incident_id"] for a in plan["assignments"]]
    desk.call("POST", f"/api/dispatch/{plan['plan_id']}/decision", demo.COMMANDER, {"approve": ids})
    inc = buoc._find(desk, code)
    assert (inc["state"], inc["priority"]) == ("ASSIGNED", "P1")
    return code


def _ten_minutes_later() -> None:
    center = api.app.state.center
    with center.store.lock:
        center.team_contact.check_silence(center.now() + timedelta(minutes=11))


def _lie(desk, needle: str):
    """Máy chủ hỏng: lời gọi có ``needle`` trong đường dẫn luôn trả 200."""
    send = desk._send

    def forged(method, path, body, headers):
        if needle in path and headers["X-Actor-Role"] == "truc_xa":
            return 200, {}
        return send(method, path, body, headers)

    return demo.Desk(forged)


def test_silent_team_then_recall_then_reached(client, desk, lines):
    code = _ordered(client, desk)
    buoc.orders(desk, lines.append)
    assert lines[0] == "1 lệnh đang giao, 0 lệnh có báo đội im lặng."
    _ten_minutes_later()
    lines.clear()
    buoc.orders(desk, lines.append)
    assert lines[0].endswith("1 lệnh có báo đội im lặng.")
    assert "ĐỘI IM LẶNG" in lines[1]

    buoc.contact(desk, code, False, lines.append)
    assert "Lệnh vẫn của đội" in lines[-1]
    lines.clear()
    buoc.recall(desk, code.lower(), "Đội chưa bấm Nhận", lines.append)
    assert "bị từ chối (403)" in lines[0]
    after = buoc._find(desk, code)
    assert (after["state"], after["priority"], after["assigned_team_id"]) == ("TRIAGED", "P1", None)
    [held] = after["teams_held_off"]

    buoc.contact(desk, code, False, lines.append)
    assert "chưa được đề xuất lại" in lines[-1]
    assert buoc._find(desk, code)["teams_held_off"] == [held]
    buoc.contact(desk, code, True, lines.append)
    assert buoc._find(desk, code)["teams_held_off"] == []
    with pytest.raises(demo.RefusedError, match="không có đội nào"):
        buoc.contact(desk, code, True, lines.append)


def test_an_accepted_order_is_not_recalled(client, desk, lines):
    code = _ordered(client, desk)
    inc = buoc._find(desk, code)
    who = {"X-Actor-Id": "doi-truong-demo", "X-Actor-Role": "doi_truong"}
    press = {"incident_id": inc["incident_id"], "status": "nhan"}
    desk.call("POST", f"/api/teams/{inc['assigned_team_id']}/status", who, press)
    with pytest.raises(demo.RefusedError, match="đã bấm Nhận"):
        buoc.recall(desk, code, "đổi ý", lines.append)
    assert buoc._find(desk, code)["state"] == "EN_ROUTE"


def test_113_gets_a_card_only_after_the_commander(client, desk, lines):
    code = _ticket(client, desk, THEFT)
    sim = api.app.state.center.interop.desk
    assert buoc.desk_113(desk, code, "sap_nha", lambda: True, lines.append)  # sai chỗ: chỉ số phải gọi
    assert "114" in lines[-1]
    assert not buoc.desk_113(desk, code, "trom_cuop", lambda: False, lines.append)
    assert len(sim.book) == 0
    lines.clear()
    assert buoc.desk_113(desk, code, "gay_roi", lambda: True, lines.append)
    assert len(sim.book) == 1
    assert any("MP-113-" in x for x in lines)
    assert "113 thật chưa biết" in lines[-1]


def test_province_labels_and_drill_report(client, desk, lines, tmp_path):
    code = _ticket(client, desk, MSG_A)
    inc = buoc._find(desk, code)
    buoc.province(desk, lines.append)
    [total] = [x for x in lines if x.strip().startswith("Tổng")]
    assert total.split()[1:] == ["1", "1", "1"]
    lines.clear()
    change = {"priority": "P2", "reason": "đã gọi lại"}
    desk.call("POST", f"/api/incidents/{inc['incident_id']}/priority", demo.COMMANDER, change)
    buoc.labels(desk, lines.append)
    assert any("P1 → P2 (1)" in x for x in lines)
    with pytest.raises(demo.RefusedError, match="Chưa có buổi diễn tập"):
        buoc.drill_report(desk, tmp_path / "x.md", lines.append)


def test_stops_when_the_server_lets_the_duty_officer_do_a_commanders_job(client, desk, lines):
    code = _ordered(client, desk)
    with pytest.raises(demo.BrokenPromiseError):
        buoc.recall(_lie(desk, "/recall"), code, "thử", lines.append)
    assert buoc._find(desk, code)["state"] == "ASSIGNED"
    theft = _ticket(client, desk, THEFT)
    with pytest.raises(demo.BrokenPromiseError):
        buoc.desk_113(_lie(desk, "/api/policy/pending"), theft, "trom_cuop", lambda: True, lines.append)
    assert len(api.app.state.center.interop.desk.book) == 0


def test_command_line_refuses_other_machines_and_knows_every_kind(capsys):
    assert buoc.main(["--may-chu", "http://192.168.1.10:8000", "tinh"]) == 2
    assert "KHÔNG LÀM ĐƯỢC" in capsys.readouterr().err
    assert set(buoc.KINDS) == {k.value for k in HandoffKind}


def test_nothing_is_sent_when_the_data_is_not_synthetic(monkeypatch, capsys):
    asked = []

    def real_data(method, path, body, headers):
        asked.append(path)
        return 200, {"text_vi": "BÁO CÁO NHANH"}

    monkeypatch.setattr(buoc, "http_sender", lambda _: real_data)
    assert buoc.main(["thu-hoi", "ABCDEF", "--ly-do", "thử"]) == 2
    assert asked == ["/api/reports/sitrep"]
    assert "tổng hợp" in capsys.readouterr().err


def test_unknown_ticket_is_said_plainly(client, desk, lines):
    with pytest.raises(demo.RefusedError, match="ZZZZZZ"):
        buoc.recall(desk, "zzzzzz", "thử", lines.append)
