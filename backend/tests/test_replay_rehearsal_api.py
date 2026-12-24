"""API diễn tập GĐ1 (F04 US6): tạm dừng, chạy tiếp, tua, và trạng thái có độ trễ (AC-F04-20, 21, 23, 25).

Các lệnh mới theo cùng luật vai trò với ``/api/replay/start``: người xưng vai trò phải là chỉ huy hoặc quản trị. Lần bị
từ chối được ghi nhật ký ``REPLAY:TU_CHOI`` (AC-F04-23). Vai A chốt 16/12: giữ ``chi_huy`` và ``quan_tri``, không thu
hẹp về riêng ``quan_tri``. Ngoài chế độ diễn tập thì đúng vai cũng bị từ chối (T046, cuối tệp).
"""

from __future__ import annotations

import json
from datetime import datetime, timedelta

import pytest

from tests.test_api import CHI_HUY, QUAN_TRI, _slow_scenario, client  # noqa: F401  (fixture)

TRUC_XA = {"X-Actor-Id": "truc-xa-b", "X-Actor-Role": "truc_xa"}


@pytest.fixture
def running(client, data_dir):  # noqa: F811
    body = _slow_scenario(data_dir)
    assert client.post("/api/replay/start", json=body, headers=CHI_HUY).status_code == 200
    yield body
    client.post("/api/replay/stop", headers=CHI_HUY)


def test_status_has_pause_and_lag_fields(client):  # noqa: F811
    st = client.get("/api/replay").json()
    assert {"paused", "max_lag_s", "late_count"} <= st.keys()


def test_starting_an_unknown_or_broken_scenario_says_why(client, data_dir):  # noqa: F811
    """Hợp đồng ``replay-api.md`` mục 1: kịch bản không có thì 404, hỏng thì 422; không phải lỗi 500, không lộ đường dẫn
    trên máy chủ, và tên kịch bản không đi ra ngoài thư mục ``scenarios``."""
    outside = data_dir / "ngoai"
    outside.mkdir()
    (outside / "messages.jsonl").write_text('{"msg_id": "m1", "text": "nước lên"}\n', encoding="utf-8")
    (data_dir / "scenarios").mkdir(exist_ok=True)
    for name in (None, "khong-co", "../ngoai", "..", "\x00"):
        r = client.post("/api/replay/start", json={"scenario": name}, headers=CHI_HUY)
        assert r.status_code == 404, (name, r.text)
        assert str(data_dir) not in r.text
    broken = data_dir / "scenarios" / "hong"
    broken.mkdir(parents=True)
    for line in ('{"msg_id": "m1"}', "khong phai json"):
        (broken / "messages.jsonl").write_text(line + "\n", encoding="utf-8")
        r = client.post("/api/replay/start", json={"scenario": "hong"}, headers=CHI_HUY)
        assert r.status_code == 422, r.text
    assert client.get("/api/replay").json()["running"] is False


def _held_out(data_dir, name="T-GIU-RIENG", role="giu_rieng"):
    folder = data_dir / "scenarios" / name
    folder.mkdir(parents=True)
    (folder / "messages.jsonl").write_text('{"msg_id": "T-0", "text": "nước lên"}\n', encoding="utf-8")
    (folder / "labels.jsonl").write_text("", encoding="utf-8")
    (folder / "scenario.json").write_text(json.dumps({"dataset_role": role}), encoding="utf-8")
    return name


@pytest.mark.parametrize("listed_in", ["scenario.json", "FROZEN.md"])
def test_a_held_out_scenario_cannot_be_started(client, data_dir, listed_in):  # noqa: F811
    """Tập giữ riêng chỉ được đo một lần (``eval/PROTOCOL.md`` mục 2.1): phát ở màn Diễn tập là đã xem tin của nó. Vai
    trò trong ``scenario.json`` bị sửa thì sổ đóng băng vẫn giữ. Từ chối trước khi tin nào vào kho, có ghi nhật ký."""
    in_file = listed_in == "scenario.json"
    name = _held_out(data_dir, role="giu_rieng" if in_file else "phat_trien")
    if not in_file:
        register = data_dir.parent / "eval" / "FROZEN.md"
        register.parent.mkdir(exist_ok=True)
        register.write_text(f"| data/scenarios/{name}/messages.jsonl | {'0' * 64} |\n", encoding="utf-8")
    ok = _slow_scenario(data_dir)["scenario"]
    assert client.get("/api/replay").json()["available"] == [ok]
    r = client.post("/api/replay/start", json={"scenario": name}, headers=CHI_HUY)
    assert r.status_code == 403, r.text
    assert "giữ riêng" in r.json()["detail"]
    status = client.get("/api/replay").json()
    assert (status["running"], status["sent"], status["scenario_id"]) == (False, 0, None)
    assert client.get("/api/incidents").json() == []
    log = client.get("/api/ledger").json()
    assert [e["payload"] for e in log if e["action"] == "REPLAY:TU_CHOI"] == [
        {"command": "start", "role": "chi_huy", "reason": "tap_giu_rieng"}
    ]
    assert not [e for e in log if e["action"] in {"REPLAY:BAT_DAU", "MSG:RECEIVED"}]


def test_the_default_scenario_is_refused_too_when_it_is_held_out(client, data_dir):  # noqa: F811
    client.app.state.center.settings.scenario = _held_out(data_dir)
    assert client.post("/api/replay/start", json={}, headers=CHI_HUY).status_code == 403


def test_the_drill_list_has_no_held_out_set_of_the_repo():
    from cuunan.config import get_settings
    from cuunan.replay.frozen import playable_scenarios

    names = playable_scenarios(get_settings().data_dir)
    assert [n[:3] for n in names] == ["S1-", "S3-", "S5-"]  # S2 và S4 để dành cho một lần đo


def test_pause_resume_through_the_api(client, running):  # noqa: F811
    r = client.post("/api/replay/pause", headers=QUAN_TRI)
    assert r.status_code == 200
    assert r.json()["paused"] is True
    r = client.post("/api/replay/resume", headers=QUAN_TRI)
    assert r.status_code == 200
    assert r.json()["paused"] is False
    actions = [e["action"] for e in client.get("/api/ledger").json()]
    assert "REPLAY:TAM_DUNG" in actions
    assert "REPLAY:CHAY_TIEP" in actions


def test_control_without_a_running_replay_is_a_conflict(client):  # noqa: F811
    for path in ("pause", "resume"):
        assert client.post(f"/api/replay/{path}", headers=CHI_HUY).status_code == 409
    to = datetime(2025, 11, 20, 4, 0).isoformat() + "+07:00"
    assert client.post("/api/replay/seek", json={"to": to}, headers=CHI_HUY).status_code == 409


def test_seek_forward_and_refuse_backward(client, running):  # noqa: F811
    st = client.get("/api/replay").json()
    base = datetime.fromisoformat(st["scenario_time"])
    ahead = (base + timedelta(hours=1, minutes=30)).isoformat()
    r = client.post("/api/replay/seek", json={"to": ahead}, headers=CHI_HUY)
    assert r.status_code == 200
    back = (base + timedelta(minutes=10)).isoformat()
    r = client.post("/api/replay/seek", json={"to": back}, headers=CHI_HUY)
    assert r.status_code == 409
    assert "tua lùi" in r.json()["detail"]


def test_seek_needs_a_timezone(client, running):  # noqa: F811
    r = client.post("/api/replay/seek", json={"to": "2025-11-20T04:00:00"}, headers=CHI_HUY)
    assert r.status_code == 422


@pytest.mark.parametrize("path", ["start", "pause", "resume", "seek"])
def test_denied_control_is_logged(client, data_dir, path):  # noqa: F811
    body = (
        _slow_scenario(data_dir)
        if path == "start"
        else {"to": "2025-11-20T04:00:00+07:00"}
        if path == "seek"
        else None
    )
    r = client.post(f"/api/replay/{path}", json=body, headers=TRUC_XA)
    assert r.status_code == 403
    denied = [e for e in client.get("/api/ledger").json() if e["action"] == "REPLAY:TU_CHOI"]
    assert len(denied) == 1
    assert denied[0]["payload"]["command"] == path
    assert denied[0]["payload"]["role"] == "truc_xa"


# --- AC-F04-23, vế "không ở chế độ diễn tập" (T046): kho có dữ liệu thật thì đúng vai vẫn bị từ chối.
# Hai cách hệ thống tự khai là vận hành thật: dữ liệu không phải tổng hợp, hoặc CAP ở trạng thái Actual (như POL-011).
NOT_REHEARSAL = {
    "du-lieu-that": {"data_synthetic": False},
    "cap-actual": {"cap_status": "Actual", "cap_sender": "ban-chi-huy.xa-thu"},
}


@pytest.fixture(params=sorted(NOT_REHEARSAL))
def live_client(request, settings, tmp_path, monkeypatch):
    from fastapi.testclient import TestClient

    from cuunan.api import main as api
    from tests.test_auth_login import login, login_settings, write_default_accounts

    live = settings.model_copy(update=NOT_REHEARSAL[request.param])
    actual = live.cap_status == "Actual"
    if actual:
        # F26 T021: CAP Actual chỉ khởi động được ở chế độ đăng nhập; danh tính lấy từ phiên, tiêu đề bị bỏ qua
        live = login_settings(live, tmp_path)
        write_default_accounts(tmp_path / "accounts.json")
    monkeypatch.setattr(api, "get_settings", lambda: live)
    with TestClient(api.app) as c:
        if actual:
            assert login(c, "chi-huy-a").status_code == 200
        yield c


@pytest.mark.parametrize("path", ["start", "pause", "resume", "seek"])
def test_control_outside_rehearsal_is_refused_and_logged(live_client, data_dir, path):
    body = (
        _slow_scenario(data_dir)
        if path == "start"
        else {"to": "2025-11-20T04:00:00+07:00"}
        if path == "seek"
        else None
    )
    r = live_client.post(f"/api/replay/{path}", json=body, headers=CHI_HUY)
    assert r.status_code == 403
    assert "diễn tập" in r.json()["detail"]
    denied = [e for e in live_client.get("/api/ledger").json() if e["action"] == "REPLAY:TU_CHOI"]
    assert len(denied) == 1
    assert denied[0]["payload"] == {"command": path, "role": "chi_huy", "reason": "khong_phai_dien_tap"}
    assert live_client.get("/api/replay").json()["running"] is False


def test_stop_outside_rehearsal_is_never_refused(live_client):
    """Dừng là hướng an toàn: không bị từ chối vì danh tính hay chế độ (ngoài diễn tập cũng không có lượt nào chạy)."""
    assert live_client.post("/api/replay/stop", headers=CHI_HUY).status_code == 200
    assert not [e for e in live_client.get("/api/ledger").json() if e["action"] == "REPLAY:TU_CHOI"]
