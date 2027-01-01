"""Lệnh đo khi rút mạng (tools/do_rut_mang.py): mục nào hỏng phải ra "không đạt", mạng còn thì biên bản không dùng được.

Phần gọi API chạy với chính ứng dụng trong tiến trình; phần bật máy chủ và chạy pytest con là việc của buổi đo thật.
"""

from __future__ import annotations

import importlib.util
import socket
import sys
from datetime import datetime
from pathlib import Path

import pytest

from tests.test_demo_diem_danh import s1 as s1

TOOLS = Path(__file__).resolve().parents[2] / "tools"


@pytest.fixture
def tool(monkeypatch):
    monkeypatch.syspath_prepend(str(TOOLS))
    spec = importlib.util.spec_from_file_location("do_rut_mang", TOOLS / "do_rut_mang.py")
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    monkeypatch.setitem(sys.modules, "do_rut_mang", module)
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def played(tool, s1):
    """Máy chủ vừa phát 25 tin đầu của S1, cùng dòng kết quả của lượt phát."""
    with s1("luot") as c:

        def send(method, path, body, headers):
            r = c.request(method, path, json=body, headers=headers)
            is_json = r.headers["content-type"].startswith("application/json")
            return r.status_code, (r.json() if is_json else r.text)

        desk = tool.Desk(send)
        yield desk, tool.replay_round(desk, "lượt 1", 100_000, 25, sleep=lambda _: None)


class _Route:
    """Ổ cắm giả: ``connect`` tới địa chỉ có đường đi thì yên, không có thì báo lỗi như Windows khi tắt Wi-Fi."""

    reachable: tuple[int, ...] = ()

    def __init__(self, family, _kind):
        self.family = family

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return None

    def connect(self, _address):
        if self.family not in self.reachable:
            raise OSError(10051, "A socket operation was attempted to an unreachable network")


@pytest.mark.parametrize(
    ("reachable", "down"), [((), True), ((socket.AF_INET,), False), ((socket.AF_INET6,), False)]
)
def test_any_route_out_means_the_network_is_still_up(tool, monkeypatch, reachable, down):
    monkeypatch.setattr(_Route, "reachable", reachable)
    monkeypatch.setattr(tool.socket, "socket", _Route)
    assert tool.network_is_down() is down


def test_a_round_and_the_ledger_steps_pass_on_a_healthy_server(tool, played, tmp_path):
    desk, row = played
    assert row.ok, row.said
    assert "OFFLINE, 25/25 tin, 0 lỗi, độ trễ lớn nhất" in row.said
    rows = tool.ledger_rows(desk, tmp_path)
    assert [r.said for r in rows if not r.ok] == []
    assert {r.step for r in rows} == {
        "mục 4",
        "mục 7",
        "mục 8, xuất và kiểm độc lập",
        "mục 8, neo",
        "mục 8, sửa một dòng",
    }


@pytest.mark.parametrize(
    ("needle", "step"), [("/api/demo/reset", "mục 7"), ("/api/ledger/anchor", "mục 8, neo")]
)
def test_a_server_that_breaks_a_rule_is_reported(tool, played, tmp_path, needle, step):
    desk, _ = played
    send = desk._send

    def forged(method, path, body, headers):
        status, out = send(method, path, body, headers)
        return (200, {"status": "ok"}) if needle in path else (status, out)

    failed = {r.step for r in tool.ledger_rows(tool.Desk(forged), tmp_path) if not r.ok}
    assert failed == {step}


def test_a_round_with_a_lost_message_does_not_pass(tool):
    status = {"running": False, "sent": 9, "total": 10, "errors": [], "max_lag_s": 0.0}

    def short(method, path, _body, _headers):
        return 200, ({"mode": "OFFLINE"} if path == "/health" else status)

    assert tool.replay_round(tool.Desk(short), "lượt 1", 60, 10).ok is False


@pytest.mark.parametrize("down", [True, False])
def test_the_record_says_when_it_cannot_be_used(tool, down):
    row = tool.Row("F02 T048", "mục 2", "654 bản ghi", False)
    text = tool.record(
        [row],
        down=down,
        trial=False,
        at=datetime(2027, 1, 4, 20, 0),
        where="máy thử",
        commit="Commit abc, mã sạch",
    )
    assert ("MẠNG CHƯA RÚT" in text) is not down
    assert "| F02 T048 | mục 2 | 654 bản ghi | **KHÔNG** |" in text


def test_every_test_file_it_runs_exists(tool):
    names = [f for _, _, files in tool.SUITES for f in files.split()]
    here = Path(__file__).parent
    assert [f for f in names if not (here / f"{f}.py").is_file() and not (here / f).is_dir()] == []
