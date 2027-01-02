"""F35 T072 rút gọn: chỉ huy mở báo cáo sau diễn tập, không cần gõ lệnh. Đọc báo cáo không đổi gì trong hệ thống."""

from __future__ import annotations

import json
import time

import pytest

from cuunan.api import routes_drill_report
from cuunan.domain.enums import ActorKind, Channel
from cuunan.drills.report import HEADER_VI
from cuunan.replay.runner import ReplayRunner
from tests.test_api import CHI_HUY, DOI, QUAN_TRI, TRUC, _slow_scenario, client  # noqa: F401
from tests.test_center_flow import MSG_A
from tests.test_human_review import PHU_HIEP

URL = "/api/drill/reports/latest"


@pytest.fixture
def played(client, data_dir):  # noqa: F811
    """Một buổi hai tin đã phát hết; tin thứ hai mang nhãn P1."""
    folder = data_dir / "scenarios" / "T-DRILL"
    folder.mkdir(parents=True)
    messages = [(MSG_A, 0, "P2"), (PHU_HIEP, 60, "P1")]
    (folder / "messages.jsonl").write_text(
        "\n".join(
            json.dumps({"msg_id": f"D-{i}", "t_offset_s": t, "text": text})
            for i, (text, t, _) in enumerate(messages)
        ),
        encoding="utf-8",
    )
    (folder / "labels.jsonl").write_text(
        "\n".join(
            json.dumps(
                {"msg_id": f"D-{i}", "incident_id": f"G-{i}", "household_id": f"H-{i}", "urgency": level}
            )
            for i, (_, _, level) in enumerate(messages)
        ),
        encoding="utf-8",
    )
    r = client.post("/api/replay/start", json={"scenario": "T-DRILL", "speed": 6000}, headers=CHI_HUY)
    assert r.status_code == 200
    deadline = time.monotonic() + 20
    while client.get("/api/replay").json()["running"]:
        assert time.monotonic() < deadline
        time.sleep(0.02)
    return client


def _state(c):
    center = c.app.state.center
    return (
        [e.model_dump_json() for e in center.ledger],
        [i.model_dump_json() for i in center.store.incidents.values()],
    )


def test_the_commander_opens_the_report_and_nothing_changes(played):
    iid = played.get("/api/incidents").json()[0]["incident_id"]
    r = played.post(
        f"/api/incidents/{iid}/priority",
        json={"priority": "P1", "reason": "gọi lại: nước lên nhanh"},
        headers=TRUC,
    )
    assert r.status_code == 200, r.text
    before = _state(played)
    report = played.get(URL, headers=CHI_HUY).json()
    text = played.get(URL + ".md", headers=QUAN_TRI)
    assert _state(played) == before
    assert report["header_vi"] == HEADER_VI
    assert (report["complete"], report["operator"], report["playback"]["speed"]) == (True, "nguoi", 6000)
    assert [c["messages"] for c in report["cases"]] == [["D-0"], ["D-1"]]
    assert report["under_triage"]["label_p1"] == 1
    assert report["under_triage"]["system_not_computable"] == 0
    (owned,) = [c for c in report["cases"] if c["owner"]]
    assert (owned["incident_id"], owned["owner"]["by"]) == (iid, "trực ban xã")
    assert text.headers["content-type"].startswith("text/markdown")
    assert text.text.startswith("# DIỄN TẬP")
    assert "nước lên nhanh" not in text.text


@pytest.mark.parametrize("path", [URL, URL + ".md"])
def test_people_being_drilled_cannot_read_the_answers(played, path):
    assert played.get(path).status_code == 401
    for who in (TRUC, DOI):
        r = played.get(path, headers=who)
        assert (r.status_code, r.json()["op"]) == (403, "replay.control")


def test_no_session_and_a_running_session_have_no_report(client, data_dir):  # noqa: F811
    assert client.get(URL, headers=CHI_HUY).status_code == 404
    body = _slow_scenario(data_dir)
    assert client.post("/api/replay/start", json=body, headers=CHI_HUY).status_code == 200
    try:
        r = client.get(URL, headers=CHI_HUY)
        assert r.status_code == 409
        assert "đang phát" in r.json()["detail"]
    finally:
        client.post("/api/replay/stop", headers=CHI_HUY)
    deadline = time.monotonic() + 20
    while client.get("/api/replay").json()["running"]:
        assert time.monotonic() < deadline
        time.sleep(0.02)
    stopped = client.get(URL, headers=CHI_HUY).json()
    assert stopped["complete"] is False
    assert stopped["notices_vi"][0].startswith("Buổi chưa hoàn tất: dừng ở giờ kịch bản")


def test_a_held_out_scenario_gets_no_report_and_its_labels_are_not_read(client, data_dir, monkeypatch):  # noqa: F811
    folder = data_dir / "scenarios" / "T-GIU"
    folder.mkdir(parents=True)
    (folder / "messages.jsonl").write_text('{"msg_id": "G-0", "text": "nước lên"}\n', encoding="utf-8")
    (folder / "scenario.json").write_text('{"dataset_role": "giu_rieng"}', encoding="utf-8")
    center = client.app.state.center
    center.ledger.append(
        actor_kind=ActorKind.HUMAN,
        actor_id="chi-huy-a",
        action="REPLAY:BAT_DAU",
        payload={
            "scenario_id": "T-GIU",
            "speed": 60.0,
            "sent": 0,
            "total": 1,
            "role": "chi_huy",
        },
        at=center.now(),
    )
    monkeypatch.setattr(routes_drill_report, "load_scenario", lambda *a: pytest.fail("đã đọc tập giữ riêng"))
    r = client.get(URL, headers=CHI_HUY)
    assert r.status_code == 403
    assert "tập giữ riêng" in r.json()["detail"]
    last = list(center.ledger)[-1]
    assert (last.action, last.payload["command"], last.payload["reason"]) == (
        "REPLAY:TU_CHOI",
        "report",
        "tap_giu_rieng",
    )


def test_real_operation_has_no_drill_report(played):
    played.app.state.center.settings.cap_status = "Actual"
    r = played.get(URL, headers=CHI_HUY)
    assert r.status_code == 409
    assert "chế độ diễn tập" in r.json()["detail"]


def test_after_a_restart_the_ledger_alone_still_gives_a_report(played):
    played.app.state.runner = ReplayRunner(played.app.state.center)
    report = played.get(URL, headers=CHI_HUY).json()
    assert report["playback"]["messages_sent"] == 2
    assert report["under_triage"]["system_not_computable"] == 1


def test_the_report_waits_while_blind_assessments_are_open(played):
    r = played.post("/api/blind-assessment/mode", json={"on": True, "reason": "tập huấn"}, headers=CHI_HUY)
    assert r.status_code == 200
    assert played.get(URL, headers=CHI_HUY).status_code == 200  # ca có từ trước lúc bật thì không bị che
    played.app.state.center.ingest(
        "Cứu với, nước lên tới mái nhà ở thôn Phước Mỹ xã Hòa Thịnh, đang mắc kẹt", Channel.ZALO
    )
    r = played.get(URL, headers=CHI_HUY)
    assert r.status_code == 409
    assert "chưa chốt mức độc lập" in r.json()["detail"]
