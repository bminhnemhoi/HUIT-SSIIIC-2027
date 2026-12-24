"""Lệnh diễn một đợt điểm danh (tools/demo_diem_danh.py, F32): chạy với chính ứng dụng trong tiến trình, qua API công khai."""

from __future__ import annotations

import importlib.util
import json
import sys
import threading
from collections.abc import Callable, Iterator
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from cuunan.api import main as api
from cuunan.config import get_settings
from cuunan.domain.models import DRILL_LINE_VI
from cuunan.replay.scenario import list_scenarios
from tests.test_checkin_rounds import RealConnector, homes

_PATH = Path(__file__).resolve().parents[2] / "tools" / "demo_diem_danh.py"
_spec = importlib.util.spec_from_file_location("demo_diem_danh", _PATH)
assert _spec is not None
assert _spec.loader is not None
demo = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = demo  # dataclass cần tìm thấy module khi nạp
_spec.loader.exec_module(demo)

DATA = get_settings().data_dir  # kịch bản thật của repo; đồ gá ``data_dir`` chỉ là bản rút gọn
S1 = demo.SCENARIO
has_s1 = pytest.mark.skipif(S1 not in list_scenarios(DATA), reason="chưa có S1")
QUIET = {"say": lambda _: None, "sleep": lambda _: None}


def sender(client: TestClient, forge: Callable[[str, str, int, Any], tuple[int, Any]] | None = None):
    """Đường gửi của lệnh, nối thẳng vào ứng dụng; ``forge`` sửa câu trả lời để giả một máy chủ hỏng."""

    def send(method: str, path: str, body: dict[str, Any] | None, headers: dict[str, str]):
        r = client.request(method, path, json=body, headers=headers)
        status, out = r.status_code, r.json()
        return forge(method, path, status, out) if forge else (status, out)

    return send


@pytest.fixture
def client(settings, monkeypatch, checkin_template) -> Iterator[TestClient]:
    monkeypatch.setattr(api, "get_settings", lambda: settings)
    with TestClient(api.app) as c:
        yield c


@pytest.fixture
def s1(settings, monkeypatch, tmp_path):
    """Mở ứng dụng với dữ liệu S1 thật, mỗi lần gọi là một máy chủ mới."""

    def open_app(name: str) -> TestClient:
        s = settings.model_copy(update={"data_dir": DATA, "scenario": S1, "state_dir": tmp_path / name})
        monkeypatch.setattr(api, "get_settings", lambda: s)
        return TestClient(api.app)

    return open_app


def actions() -> list[str]:
    return [e.action for e in api.app.state.center.ledger]


def test_drill_line_is_the_one_the_server_prints():
    assert demo.DRILL_LINE == DRILL_LINE_VI


@has_s1
def test_round_from_the_start_adds_up_and_repeats_for_the_same_seed(s1):
    """Từ bàn trực trống: phát S1 tới +3 giờ, mở đợt, tua qua hạn; hai máy chủ mới cho cùng kết quả."""
    results, printed = [], []
    for name in ("a", "b"):
        lines: list[str] = []
        with s1(name) as c:
            out = demo.run(
                demo.Desk(sender(c)), demo.Options(from_start=True), confirm=lambda: True, say=lines.append
            )
            center = api.app.state.center
            assert out.closed
            assert out.recipients == sum(out.counts[r] for r in demo.RESULTS)
            assert out.silent, "S1 có hộ im lặng ở hạt giống này; không thì ca kiểm thử không chứng minh gì"
            for home in out.silent:  # im lặng không bao giờ thành an toàn trong sổ hộ
                assert center.households.current_state(home).value not in demo.SAFE_STATES
            assert out.said_safe == out.counts["on"] + out.counts["da_so_tan"]
            assert out.unknown == len(out.silent) + len(out.unreached)
            assert set(out.need_help) == set(out.incidents)
            for incident in out.incidents.values():
                assert incident in center.store.incidents
            assert not center.replay_running
        results.append((out.in_area, out.recipients, out.counts, out.silent, out.need_help, out.unreached))
        printed.append("\n".join(lines))
    assert results[0] == results[1]
    unknown = printed[0].split("CHƯA RÕ", 1)[1]
    assert all(home in unknown for home in results[0][3])


@has_s1
def test_from_start_needs_an_empty_desk(s1):
    with s1("a") as c:
        c.post("/api/messages", json={"text": "Nhà tôi ngập tới mái, thôn 1 xã Hòa Thịnh, cứu với"})
        with pytest.raises(demo.RefusedError, match="Làm mới dữ liệu demo"):
            demo.run(demo.Desk(sender(c)), demo.Options(from_start=True), confirm=lambda: True, **QUIET)
        assert "REPLAY:BAT_DAU" not in actions()


def test_running_desk_keeps_the_round_open_until_the_commander_closes(client):
    """Không ``--tu-dau``: đồng hồ thật nên chưa hộ nào trả lời; mọi hộ là CHƯA RÕ, đóng sớm cũng không đổi điều đó."""
    api.app.state.center.households.load(homes(4))
    opts = demo.Options(hamlets=("Thôn 1",), wait_s=2)
    still_open = demo.run(demo.Desk(sender(client)), opts, confirm=lambda: True, **QUIET)
    assert (still_open.closed, still_open.said_safe, still_open.unknown) == (False, 0, 4)
    api.app.state.center.households.load(homes(4, prefix="K"))
    opts = demo.Options(hamlets=("Thôn 1",), wait_s=2, close=True)
    closed = demo.run(demo.Desk(sender(client)), opts, confirm=lambda: True, **QUIET)
    assert (closed.closed, closed.said_safe, closed.unknown) == (True, 0, 4)
    assert closed.silent == ["K-0000", "K-0001", "K-0002", "K-0003"]


def test_without_the_commanders_word_nothing_goes_out(client):
    api.app.state.center.households.load(homes(3))
    out = demo.run(
        demo.Desk(sender(client)), demo.Options(hamlets=("Thôn 1",)), confirm=lambda: False, **QUIET
    )
    assert out is None
    assert "CHECKIN:CANCELLED" in actions()
    assert "CHECKIN:APPROVED" not in actions()
    assert "OUTBOX" not in actions()


def test_refuses_when_the_server_does_not_say_the_data_is_synthetic(settings, monkeypatch, checkin_template):
    s = settings.model_copy(update={"data_synthetic": False})
    monkeypatch.setattr(api, "get_settings", lambda: s)
    with TestClient(api.app) as c:
        api.app.state.center.households.load(homes(3))
        with pytest.raises(demo.RefusedError, match="tổng hợp"):
            demo.run(demo.Desk(sender(c)), demo.Options(hamlets=("Thôn 1",)), confirm=lambda: True, **QUIET)
        assert not [a for a in actions() if a.startswith("CHECKIN")]


def test_a_round_on_a_real_channel_is_dropped_before_approval(settings, monkeypatch, checkin_template):
    # Actual thì máy chủ không chịu chạy ở danh tính demo, nên lấy một giá trị ngoài danh sách để có đợt đi kênh thật
    s = settings.model_copy(update={"cap_status": "System"})
    monkeypatch.setattr(api, "get_settings", lambda: s)
    with TestClient(api.app) as c:
        center = api.app.state.center
        center.households.load(homes(3))
        real = RealConnector()
        center.checkin.register_connector(real)
        with pytest.raises(demo.RefusedError, match="kênh thật"):
            demo.run(demo.Desk(sender(c)), demo.Options(hamlets=("Thôn 1",)), confirm=lambda: True, **QUIET)
        assert real.sent == []
        assert "CHECKIN:APPROVED" not in actions()


def test_a_server_that_lets_the_duty_officer_approve_is_called_out(client):
    api.app.state.center.households.load(homes(3))

    def forge(method: str, path: str, status: int, out: Any) -> tuple[int, Any]:
        return (200, {}) if status == 403 else (status, out)

    with pytest.raises(demo.BrokenPromiseError, match="Cán bộ trực"):
        demo.run(
            demo.Desk(sender(client, forge)),
            demo.Options(hamlets=("Thôn 1",)),
            confirm=lambda: True,
            **QUIET,
        )


@pytest.mark.parametrize("lie", ["so_dem", "tong_ket", "so_ho"])
def test_no_conclusion_when_the_servers_numbers_disagree(client, lie):
    """Máy chủ nói sai (thiếu một hộ, hay ghi hộ im lặng là an toàn): lệnh báo lỗi, không in kết luận."""
    api.app.state.center.households.load(homes(3))
    maps = 0

    def forge(method: str, path: str, status: int, out: Any) -> tuple[int, Any]:
        nonlocal maps
        if lie == "so_dem" and isinstance(out, dict) and "counts" in out and "round" in out:
            out["counts"]["on"] += 1
        if lie == "tong_ket" and path.endswith("/summary"):
            out["no_reply"] = out["no_reply"][1:]
        if lie == "so_ho" and path == "/api/households/map":
            maps += 1
            if maps > 1:
                out["features"][0]["properties"]["state"] = "o_lai_an_toan"
        return status, out

    printed: list[str] = []
    with pytest.raises(demo.BrokenPromiseError):
        demo.run(
            demo.Desk(sender(client, forge)),
            demo.Options(hamlets=("Thôn 1",), wait_s=1, close=True),
            confirm=lambda: True,
            say=printed.append,
            sleep=lambda _: None,
        )
    assert not any("Tự báo an toàn" in line for line in printed)


@pytest.mark.parametrize(
    "url",
    [
        "http://192.168.1.10:8000",
        "http://0.0.0.0:8000",
        "https://kairos.example",
        "http://127.0.0.1.example.com:8000",
        "http://127.0.0.1@example.com",
        "http://localhost:8000/khac",
        "ftp://127.0.0.1",
        "127.0.0.1:8000",
        "",
    ],
)
def test_only_this_machine(url, capsys):
    with pytest.raises(demo.RefusedError):
        demo.check_local(url)
    assert demo.main(["--may-chu", url]) == 2
    assert "KHÔNG CHẠY" in capsys.readouterr().err


@pytest.mark.parametrize("url", ["http://127.0.0.1:8000", "http://localhost:8123/", "http://[::1]:8000"])
def test_loopback_addresses_are_accepted(url):
    assert demo.check_local(url).startswith("http://")


def test_http_sender_ignores_proxies_and_does_not_follow_redirects(monkeypatch):
    """Biến proxy của máy và một câu chuyển hướng đều không đưa được lời gọi ra khỏi máy này."""
    seen: list[str] = []

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self) -> None:
            seen.append(self.path)
            if self.path == "/di":
                self.send_response(302)
                self.send_header("Location", "http://192.0.2.1/toi")
                self.end_headers()
                return
            markdown = self.path == "/bao-cao.md"
            self.send_response(200)
            self.send_header("Content-Type", "text/markdown" if markdown else "application/json")
            self.end_headers()
            self.wfile.write("# Báo cáo".encode() if markdown else json.dumps({"ok": True}).encode())

        def log_message(self, format: str, *args: Any) -> None:
            pass

    server = HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    monkeypatch.setenv("HTTP_PROXY", "http://192.0.2.1:3128")
    monkeypatch.setenv("http_proxy", "http://192.0.2.1:3128")
    try:
        send = demo.http_sender(f"http://127.0.0.1:{server.server_port}")
        assert send("GET", "/health", None, {}) == (200, {"ok": True})
        assert send("GET", "/di", None, {})[0] == 302
        assert send("GET", "/bao-cao.md", None, {}) == (200, "# Báo cáo")
    finally:
        server.shutdown()
        server.server_close()
    assert seen == ["/health", "/di", "/bao-cao.md"]
