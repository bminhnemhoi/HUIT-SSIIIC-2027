"""Lệnh diễn tập các lượt S1 liên tiếp (tools/dien_tap_ba_luot.py, F27 T033): chạy với chính ứng dụng trong tiến trình.

Điều phải giữ: lượt hỏng không bao giờ được in là đạt, và lệnh không xóa phiên khi chưa được đồng ý.
"""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path
from typing import Any

import pytest

from tests.test_demo_diem_danh import demo, has_s1
from tests.test_demo_diem_danh import s1 as s1

_PATH = Path(__file__).resolve().parents[2] / "tools" / "dien_tap_ba_luot.py"
_spec = importlib.util.spec_from_file_location("dien_tap_ba_luot", _PATH)
assert _spec is not None
assert _spec.loader is not None
tap = importlib.util.module_from_spec(_spec)
sys.modules.setdefault("demo_diem_danh", demo)
_spec.loader.exec_module(tap)

FAST = 100_000.0  # tốc độ lớn nhất API nhận; nhịp phát không phải điều được thử ở đây


def desk_of(client, forge=None):
    def send(method, path, body, headers):
        r = client.request(method, path, json=body, headers=headers)
        is_json = r.headers["content-type"].startswith("application/json")
        status, out = r.status_code, (r.json() if is_json else r.text)
        return forge(method, path, status, out) if forge else (status, out)

    return demo.Desk(send)


@has_s1
def test_two_runs_pass_with_the_same_numbers_and_leave_evidence(s1, tmp_path):
    lines: list[str] = []
    with s1("hai-luot") as c:
        report = tap.rehearse(desk_of(c), 2, FAST, 120.0, tmp_path, lines.append)
    assert [r["loi"] for r in report["luot"]] == [None, None]
    assert report["so_luot_dat"] == 2
    assert report["cac_luot_cung_so"]
    facts = report["luot"][0]["so_lieu"]
    assert facts["tin"] == facts["tin_phat"] + 1  # thêm đúng một tin thực địa
    assert facts["lenh"] > 0
    assert facts["cap"] == "Exercise"
    assert set(facts["p1_ngoai_phuong_an"].values()) <= {"cho_nguoi_xem", "thieu_vi_tri"}
    assert all("ĐẠT" in line for line in lines)
    for n in (1, 2):
        for name in ("bao-cao-nhanh.txt", "cap.xml", "nhat-ky.jsonl"):
            assert (tmp_path / f"luot-{n}-{name}").stat().st_size > 0


@has_s1
@pytest.mark.parametrize(
    ("path", "answer", "step"),
    [
        ("/api/reports/sitrep", (500, {}), "bao_cao_nhanh"),
        ("/api/reports/cap", (200, f'<alert xmlns="{tap.CAP_NS}"><status>Actual</status></alert>'), "cap"),
        ("/api/ledger/verify", (200, {"valid": False, "entries": 9, "broken_seq": 3}), "nhat_ky"),
    ],
    ids=["may-chu-loi", "cap-that", "nhat-ky-dut"],
)
def test_a_bad_answer_fails_the_run_at_its_step(s1, path, answer, step):
    lines: list[str] = []
    with s1("hong") as c:
        desk = desk_of(c, lambda _m, p, status, out: answer if p == path else (status, out))
        report = tap.rehearse(desk, 1, FAST, 120.0, None, lines.append)
    assert report["so_luot_dat"] == 0
    assert report["luot"][0]["loi"]
    assert list(report["luot"][0]["buoc_s"])[-1] == step
    assert "LỖI" in lines[0]
    assert "ĐẠT" not in lines[0]


def incident(**changes: Any) -> dict[str, Any]:
    base = {"incident_id": "i1", "ticket_code": "AAAAAA", "priority": "P1", "state": "TRIAGED"}
    return base | {"assigned_team_id": None, "location": {"lat": 13.0}} | changes


def plan(**reasons: str) -> dict[str, Any]:
    return {"unassigned": list(reasons), "unassigned_reasons": reasons}


@pytest.mark.parametrize(
    ("row", "reasons", "listed", "waiting"),
    [
        (incident(), {}, True, None),
        (incident(state="ESCALATED"), {}, True, None),
        (incident(state="NEED_INFO"), {}, True, None),  # có vị trí mà vẫn nằm lại: không được cho qua
        (incident(state="NEED_INFO", location={"lat": None}), {}, True, "thieu_vi_tri"),
        (incident(state="REVIEW"), {}, True, "cho_nguoi_xem"),
        (incident(), {"i1": "THIEU_DOI"}, False, None),
        (incident(state="ASSIGNED", assigned_team_id="t1"), {}, False, None),
        (incident(state="RESOLVED"), {}, False, None),
        (incident(priority="P2"), {}, False, None),
    ],
)
def test_which_p1_counts_as_stuck(row, reasons, listed, waiting):
    outside = tap.p1_without_order([row], plan(**reasons))
    assert bool(outside) is listed
    if listed:
        assert tap.p1_waiting(row) == waiting


def test_reset_refuses_a_server_that_is_online():
    health = {"mode": "ONLINE", "messages": 0, "incidents": 0, "ledger_valid": True}
    run = tap.Run(demo.Desk(lambda *_: (200, health)), FAST, 1.0, None)
    with pytest.raises(demo.BrokenPromiseError, match="ONLINE"):
        run.reset()


def test_nothing_is_sent_without_yes_or_to_another_machine(monkeypatch, capsys):
    monkeypatch.setattr(tap, "rehearse", lambda *_: pytest.fail("đã chạy khi chưa được phép"))
    assert tap.main(["--may-chu", "http://127.0.0.1:8101"]) == 2
    assert "--yes" in capsys.readouterr().err
    assert tap.main(["--may-chu", "http://192.0.2.1:8000", "--yes"]) == 2


@pytest.mark.parametrize(
    ("passed", "same", "code"),
    [(3, True, 0), (2, True, 1), (3, False, 1)],
    ids=["dat", "co-luot-loi", "khac-so"],
)
def test_exit_code_and_result_file(monkeypatch, tmp_path, passed, same, code):
    monkeypatch.setattr(tap, "require_synthetic", lambda _: None)
    monkeypatch.setattr(tap, "rehearse", lambda *_: {"so_luot_dat": passed, "cac_luot_cung_so": same})
    args = ["--may-chu", "http://127.0.0.1:8101", "--yes", "--ra", str(tmp_path)]
    assert tap.main(args) == code
    assert json.loads((tmp_path / "ket-qua.json").read_text(encoding="utf-8"))["so_luot_dat"] == passed
