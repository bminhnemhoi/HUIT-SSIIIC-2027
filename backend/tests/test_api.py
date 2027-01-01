import json
import sqlite3
import threading
import time
import xml.etree.ElementTree as ET
from contextlib import closing
from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient

from cuunan.api import main as api
from cuunan.domain.enums import ActorKind, Channel
from cuunan.geo import pluscode
from cuunan.ledger import verify_lines
from cuunan.nlp.normalize import NORMALISER_VERSION
from cuunan.reports import CAP_NS
from tests.intake_helpers import (
    deliver,
    post_incident,
    settle,
    submit,
    wait_for_images,
    wait_for_incident,
)
from tests.test_center_flow import MSG_A, MSG_OTHER_P1

CHI_HUY = {"X-Actor-Id": "chi-huy-a", "X-Actor-Role": "chi_huy"}
TRUC = {"X-Actor-Id": "truc-b", "X-Actor-Role": "truc_xa"}
DOI = {"X-Actor-Id": "doi-c", "X-Actor-Role": "doi_truong"}
QUAN_TRI = {"X-Actor-Id": "quan-tri-d", "X-Actor-Role": "quan_tri"}


@pytest.fixture
def client(settings, monkeypatch):
    monkeypatch.setattr(api, "get_settings", lambda: settings)
    with TestClient(api.app) as c:
        yield c


def test_health_and_meta(client):
    h = client.get("/health").json()
    assert h["status"] == "ok"
    assert h["mode"] == "OFFLINE"
    assert h["ledger_valid"] is True
    assert "P1" in client.get("/api/meta").json()["priorities"]


def test_post_message_and_ticket(client):
    r = client.post("/api/messages", json={"text": MSG_A, "channel": "web"})
    assert r.status_code == 201
    body = r.json()
    t = client.get(f"/api/tickets/{body['ticket_code']}").json()
    assert t["status_vi"]
    iid = wait_for_incident(client, body["ticket_code"])
    response = client.get(f"/api/incidents/{iid}")
    assert response.json()["priority"] == "P1"
    assert "0900000123" not in response.text


def test_ticket_reply_has_only_public_fields(client):
    ticket = submit(client, {"text": MSG_A})["ticket_code"]
    reply = client.get(f"/api/tickets/{ticket}")
    assert reply.status_code == 200
    # merged_into (F09 GĐ1): mã phiếu sự vụ giữ lại khi phiếu này đã bị gộp; null khi chưa gộp. Cũng là mã công khai.
    assert set(reply.json()) == {"ticket_code", "status_vi", "updated_at", "merged_into"}


def test_ticket_lookup_normalises_and_404_vi(client):
    ticket = submit(client, {"text": MSG_A})["ticket_code"]
    canonical = client.get(f"/api/tickets/{ticket}")
    normalized = client.get(f"/api/tickets/%20{ticket.lower()}%20")
    assert normalized.status_code == canonical.status_code == 200
    assert normalized.json() == canonical.json()
    missing = client.get("/api/tickets/khong-co")
    assert missing.status_code == 404
    assert missing.json() == {"detail": "Không tìm thấy mã này"}


def test_phone_field_goes_to_vault_only(client):
    phone = "0900000124"
    text = "Nước lên tới mái, có người kẹt ở thôn Mỹ Xuân xã Hòa Thịnh."
    payload = submit(client, {"text": text, "phone": phone})
    center = api.app.state.center
    message = center.store.messages[payload["msg_id"]]
    assert phone not in message.text
    assert message.contact_ref is not None
    assert message.contact_ref != phone
    assert center.vault._data[message.contact_ref] == phone
    assert phone not in client.get(f"/api/incidents/{payload['incident_id']}").text
    assert phone not in client.get("/api/ledger").text


def test_ticket_p95_under_5s_offline(client):
    health = client.get("/health").json()
    assert health["mode"] == "OFFLINE"
    assert health["llm_provider"] == "none"
    elapsed = []
    for _ in range(20):
        started = time.perf_counter()
        response = client.post("/api/messages", json={"text": MSG_A})
        elapsed.append(time.perf_counter() - started)
        assert response.status_code == 201
        assert len(response.json()["ticket_code"]) == 6
    p95 = sorted(elapsed)[18]
    print(f"OFFLINE ticket p95: {p95:.3f}s over {len(elapsed)} requests")
    assert p95 <= 5, f"p95 {p95:.3f}s"


def test_citizen_form_masks_a_phone_split_by_an_invisible_character(client):
    """Cổng người dân: SĐT dán kèm ký tự vô hình (nội dung và ô SĐT) không còn trong tin lưu, API hay nhật ký."""
    text = "Cứu với nước lên tới mái ở thôn Mỹ Xuân xã Hòa Thịnh, gọi 0900\u200b000123"
    r = client.post("/api/messages", json={"text": text, "channel": "web", "phone": "0900\u2060000124"})
    assert r.status_code == 201
    center = api.app.state.center
    stored = [m.text for m in center.store.messages.values()]  # bản lưu là thứ đi tiếp tới LLM
    assert stored
    assert all("[SĐT]" in t and "000123" not in t and "\u200b" not in t for t in stored)
    assert {"0900000123", "0900000124"} <= set(center.vault._data.values())
    iid = wait_for_incident(client, r.json()["ticket_code"])
    detail = client.get(f"/api/incidents/{iid}").text
    ledger = client.get("/api/ledger").text
    for body in (detail, ledger):
        assert "000123" not in body
        assert "000124" not in body


def test_actions_need_identity_and_role(client):
    iid = post_incident(client, MSG_A)["incident_id"]
    assert client.post(f"/api/incidents/{iid}/callback", json={"result": "xac_nhan"}).status_code == 401
    assert client.post("/api/dispatch/propose").status_code == 401
    plan = client.post("/api/dispatch/propose", headers=TRUC).json()
    r = client.post(f"/api/dispatch/{plan['plan_id']}/decision", json={"approve": [iid]}, headers=TRUC)
    assert r.status_code == 403
    r = client.post(f"/api/dispatch/{plan['plan_id']}/decision", json={"approve": [iid]}, headers=CHI_HUY)
    assert r.status_code == 200
    assert r.json()["status"] == "DA_DUYET"
    proposed = [e for e in client.get("/api/ledger").json() if e["action"] == "PLAN:DE_XUAT"]
    assert proposed[-1]["payload"]["requested_by"] == "human:truc-b:truc_xa"  # ai bấm đề xuất


def test_team_status_requires_team_lead_or_commander(client):
    iid = post_incident(client, MSG_A)["incident_id"]
    plan = client.post("/api/dispatch/propose", headers=TRUC).json()
    client.post(f"/api/dispatch/{plan['plan_id']}/decision", json={"approve": [iid]}, headers=CHI_HUY)
    team_id = client.get(f"/api/incidents/{iid}").json()["assigned_team_id"]
    body = {"incident_id": iid, "status": "nhan"}
    assert client.post(f"/api/teams/{team_id}/status", json=body, headers=TRUC).status_code == 403
    assert client.post(f"/api/teams/{team_id}/status", json=body, headers=DOI).status_code == 200


def test_reports_and_ledger(client):
    post_incident(client, MSG_A)
    s = client.get("/api/reports/sitrep").json()
    assert s["numbers"]["by_priority"]["P1"] == 1
    assert "BÁO CÁO NHANH" in s["text_vi"]
    _sign_draft(client)
    root = ET.fromstring(client.get("/api/reports/cap", headers=CHI_HUY).content)
    assert root.tag == f"{{{CAP_NS}}}alert"
    assert root.findtext(f"{{{CAP_NS}}}status") == "Exercise"  # dữ liệu tổng hợp: không phát "Actual"
    assert root.find(f"{{{CAP_NS}}}info/{{{CAP_NS}}}area/{{{CAP_NS}}}circle") is not None
    assert client.get("/api/ledger/verify").json()["valid"] is True


def _sign_draft(client) -> dict:
    """F17 contracts/report-api.md: cán bộ trực lập nháp, chỉ huy duyệt đúng dấu vết; trả bản nháp đã lập."""
    draft = client.post("/api/reports/drafts", headers=TRUC).json()
    approved = client.post(
        f"/api/reports/{draft['report_id']}/approve",
        json={"fingerprint": draft["fingerprint"]},
        headers=CHI_HUY,
    )
    assert approved.status_code == 200
    return draft


@pytest.mark.parametrize("path", ["/api/reports/cap", "/api/reports/cap.xml"])
def test_cap_export_is_for_the_commander_only(client, path):
    """Hợp đồng C3: có danh tính, chỉ người chỉ huy, qua POL-006, ghi nhật ký. Đường cũ .xml chặn y hệt.

    F17 T014 (contracts mục 0): lối tắt cho bản đã duyệt mới nhất. Chưa có bản nào được duyệt thì kể cả chỉ huy cũng
    nhận 403 ``HOI_NGUOI``, không có tệp; chỉ huy duyệt một bản rồi mới tải được, và tải đúng bản đó.
    """
    submit(client, {"text": MSG_A})
    assert client.get(path).status_code == 401
    for who in (TRUC, DOI):
        r = client.get(path, headers=who)
        assert r.status_code == 403
        assert r.json()["detail"] == "POL-006: Gửi báo cáo ra ngoài cần chỉ huy ký duyệt"
        assert r.json()["verdict"] == "HOI_NGUOI"
    unsigned = client.get(path, headers=CHI_HUY)
    assert unsigned.status_code == 403
    assert unsigned.json()["verdict"] == "HOI_NGUOI"
    assert "chưa được chỉ huy duyệt" in unsigned.json()["detail"]
    draft = _sign_draft(client)
    ok = client.get(path, headers=CHI_HUY)
    assert ok.status_code == 200
    assert ok.headers["content-type"].startswith("application/xml")
    assert ET.fromstring(ok.content).tag == f"{{{CAP_NS}}}alert"
    assert ok.text == draft["cap"]["xml"]
    actions = [e["action"] for e in client.get("/api/ledger").json()]
    assert actions.count("POLICY:HOI_NGUOI") == 3
    assert actions[-1] == "REPORT:XUAT_CAP"


def test_policy_error_body_carries_reason_codes(client):
    """F18 T060: thân lỗi 403 của cổng mang ``reason_codes`` cùng thứ tự với ``rules`` để giao diện dịch lý do (F43);
    mục trong hàng "Chờ người có thẩm quyền" mang ``reason_code`` trên từng kết luận."""
    submit(client, {"text": MSG_A})
    asked = client.get("/api/reports/cap", headers=TRUC)
    assert asked.status_code == 403
    body = asked.json()
    assert body["rules"] == ["POL-006: Gửi báo cáo ra ngoài cần chỉ huy ký duyệt"]
    assert body.get("reason_codes") == ["REPORT_RELEASE_NEEDS_COMMANDER"]
    pending = client.get("/api/policy/pending", headers=CHI_HUY).json()
    item = next(p for p in pending if p["action_id"] == body["action_id"])
    assert [r.get("reason_code") for r in item["rules"]] == ["REPORT_RELEASE_NEEDS_COMMANDER"]


def test_unknown_incident_404(client):
    assert client.get("/api/incidents/khong-co").status_code == 404


def test_flood_zones_and_clock(client):
    gj = client.get("/api/reference/flood-zones").json()
    assert gj["features"][0]["properties"]["zone_id"] == "Z-TEST-1"
    assert client.get("/health").json()["now"]


def test_incident_detail_marks_illustrative_flood_evidence(client):
    iid = post_incident(client, MSG_A)["incident_id"]
    d = client.get(f"/api/incidents/{iid}").json()
    zone = [e for e in d["evidence"] if e["type"] == "vung_ngap"]
    assert zone, "MSG_A nằm trong vùng ngập tổng hợp của conftest"
    assert zone[0]["illustrative"] is True
    assert zone[0]["detail"].startswith("Vùng ngập minh họa (dữ liệu tổng hợp)")
    assert all(e["illustrative"] is False for e in d["evidence"] if e["type"] != "vung_ngap")


def _slow_scenario(data_dir):
    """Tin đầu phát ngay, các tin sau cách một giờ: phát ở tốc độ 1 thì vẫn đang chạy suốt bài kiểm thử."""
    folder = data_dir / "scenarios" / "T-RUNNING"
    folder.mkdir(parents=True)
    rows = [{"msg_id": f"T-{i}", "t_offset_s": i * 3600, "text": MSG_A} for i in range(3)]
    (folder / "messages.jsonl").write_text("\n".join(json.dumps(r) for r in rows), encoding="utf-8")
    (folder / "labels.jsonl").write_text("", encoding="utf-8")
    return {"scenario": "T-RUNNING", "speed": 1}


# F04 T046: luật vai của lệnh phát lại là chỉ huy hoặc quản trị (Vai A quyết 16/12/2026), nên cả hai vai đều gặp 409.
@pytest.mark.parametrize("who", [CHI_HUY, QUAN_TRI], ids=["chi_huy", "quan_tri"])
def test_second_replay_start_is_a_conflict(client, data_dir, who):
    body = _slow_scenario(data_dir)
    first = client.post("/api/replay/start", json=body, headers=who)
    assert first.status_code == 200
    try:
        r = client.post("/api/replay/start", json=body, headers=who)
        assert r.status_code == 409  # không phải 500
        r = client.post(
            "/api/replay/start", json=body
        )  # bản web chưa gửi danh tính: vẫn là 409, không dính POL-011
        assert r.status_code == 409
        assert not [e for e in client.get("/api/ledger").json() if e["action"].startswith("POLICY:")]
    finally:
        client.post("/api/replay/stop", headers=who)


def test_replay_controls_check_a_given_identity_and_are_logged(client, data_dir):
    """Diễn tập bơm tin tổng hợp vào bàn trực và đổi đồng hồ: người xưng vai trò thì phải là chỉ huy hoặc quản trị
    mới được bắt đầu. Dừng là hướng an toàn nên ai cũng dừng được. Cả hai đều ghi nhật ký."""
    body = _slow_scenario(data_dir)
    for who in (TRUC, DOI):
        r = client.post("/api/replay/start", json=body, headers=who)
        assert r.status_code == 403
        assert r.json()["detail"] == "chỉ người chỉ huy hoặc quản trị được điều khiển diễn tập"
    assert client.get("/api/replay").json()["running"] is False
    assert client.post("/api/replay/start", json=body, headers=QUAN_TRI).status_code == 200
    deadline = time.monotonic() + 10
    while client.get("/api/replay").json()["sent"] < 1 and time.monotonic() < deadline:
        time.sleep(0.02)
    stopped = client.post("/api/replay/stop", headers=TRUC)
    assert stopped.status_code == 200
    assert stopped.json()["running"] is False
    ledger = client.get("/api/ledger").json()
    actions = [e["action"] for e in ledger]
    start, stop = ledger[actions.index("REPLAY:BAT_DAU")], ledger[actions.index("REPLAY:DUNG")]
    assert actions.index("REPLAY:BAT_DAU") < actions.index("MSG:RECEIVED") < actions.index("REPLAY:DUNG")
    assert (start["actor_id"], start["payload"]["role"], start["payload"]["scenario_id"]) == (
        "quan-tri-d",
        "quan_tri",
        "T-RUNNING",
    )
    assert (stop["actor_id"], stop["payload"]["sent"]) == ("truc-b", 1)
    assert start["at"] == ledger[actions.index("MSG:RECEIVED")]["at"]  # giờ kịch bản, như các dòng khác
    assert client.post("/api/replay/stop", headers=TRUC).status_code == 200  # không chạy: không ghi thêm
    assert [e["action"] for e in client.get("/api/ledger").json()].count("REPLAY:DUNG") == 1


def test_replay_controls_without_identity_still_work_and_are_logged_as_unknown(client, data_dir):
    """Bản web chưa gửi X-Actor-* khi bấm phát lại/dừng: không được trả 401 (nút dừng là hướng an toàn).
    Nhật ký ghi rõ là không rõ người bấm, không ghi nhầm là hệ thống."""
    body = _slow_scenario(data_dir)
    assert client.post("/api/replay/start", json=body).status_code == 200
    stopped = client.post("/api/replay/stop")
    assert stopped.status_code == 200
    assert stopped.json()["running"] is False
    ledger = client.get("/api/ledger").json()
    rows = {e["action"]: e for e in ledger if e["action"] in {"REPLAY:BAT_DAU", "REPLAY:DUNG"}}
    for row in rows.values():
        assert (row["actor_kind"], row["actor_id"], row["payload"]["role"]) == (
            "human",
            "khong-ro-danh-tinh",
            None,
        )
    assert set(rows) == {"REPLAY:BAT_DAU", "REPLAY:DUNG"}


def test_background_tick_raises_p1_overdue_alert_without_replay(settings, monkeypatch):
    """I4 chạy định kỳ trong API (lifespan), không chỉ khi trình phát lại gọi tick()."""
    fast = settings.model_copy(update={"tick_interval_s": 0.05})
    monkeypatch.setattr(api, "get_settings", lambda: fast)
    two_hours_ago = datetime.now(UTC) - timedelta(hours=2)
    with TestClient(api.app) as c:
        iid = c.app.state.center.ingest(MSG_A, Channel.WEB, received_at=two_hours_ago).incident_id
        actions: list[str] = []
        deadline = time.monotonic() + 10
        while "ALERT:P1_QUA_HAN" not in actions and time.monotonic() < deadline:
            time.sleep(0.05)
            actions = [e["action"] for e in c.get("/api/ledger", params={"incident_id": iid}).json()]
        time.sleep(0.2)  # vài lượt nữa: không cảnh báo trùng
        actions = [e["action"] for e in c.get("/api/ledger", params={"incident_id": iid}).json()]
        assert actions.count("ALERT:P1_QUA_HAN") == 1
        ticker = api.app.state.ticker
        assert not ticker.done()
    assert ticker.cancelled()  # tắt API thì tác vụ định kỳ được hủy gọn


# Mọi GET đọc kho (dict sự vụ, kế hoạch, đội, hộp thư đi...) phải đọc dưới khóa kho. Không khóa thì một luồng
# khác (phát lại, I4/I5, lệnh của người) thêm phần tử giữa lúc duyệt: "dictionary changed size during
# iteration" thành HTTP 500, hoặc trả về sự vụ đang sửa dở (audit, r13_dict_iter_race.py).
STORE_READS = [
    "/api/incidents",
    "/api/incidents/{iid}",
    "/api/reviews",
    "/api/teams",
    "/api/dispatch/plans",
    "/api/outbox",
    "/api/outbox/delivery",
    "/api/reports/sitrep",
    "/api/tickets/{code}",
]


def test_store_reads_wait_for_a_writer_holding_the_lock(client):
    posted = submit(client, {"text": MSG_A})
    client.post("/api/dispatch/propose", headers=TRUC)
    iid = wait_for_incident(client, posted["ticket_code"])
    paths = [p.format(iid=iid, code=posted["ticket_code"]) for p in STORE_READS]
    lock = api.app.state.center.store.lock
    held, release = threading.Event(), threading.Event()

    def writer():
        with lock:
            held.set()
            release.wait(10)

    status: dict[str, int] = {}

    def read(path):
        status[path] = client.get(path).status_code

    w = threading.Thread(target=writer)
    w.start()
    assert held.wait(5)
    readers = [threading.Thread(target=read, args=(p,)) for p in paths]
    try:
        for r in readers:
            r.start()
        assert client.get("/health").status_code == 200  # kiểm tra sống không chờ khóa
        time.sleep(0.3)
        answered_while_locked = dict(status)
    finally:
        release.set()
        w.join(5)
        for r in readers:
            r.join(10)
    assert answered_while_locked == {}
    assert status == dict.fromkeys(paths, 200)


# ------------------------------------------------------------------ dò thử tin gõ trực tiếp (10/12/2026)


@pytest.mark.parametrize("text", ["   ", "\n\t \n", "  a  "])
def test_blank_message_is_rejected_with_a_vietnamese_reason(client, text):
    """Chỉ có khoảng trắng từng được nhận thành một sự vụ rỗng trên bàn trực."""
    r = client.post("/api/messages", json={"text": text, "phone": "0900000230"})
    assert r.status_code == 422
    assert "nội dung" in json.dumps(r.json(), ensure_ascii=False)
    assert not client.get("/api/incidents").json()


def test_public_server_time_cannot_be_overridden(client):
    r = client.post("/api/messages", json={"text": MSG_A, "received_at": "2025-11-19T21:00:00"})
    assert r.status_code == 422
    body = json.dumps(r.json(), ensure_ascii=False)
    assert "Giờ nhận do hệ thống đặt" in body  # contracts/intake-http.md mục 1
    assert "0900000123" not in body  # không lặp lại nội dung tin (có SĐT) trong lỗi


def test_internal_validation_error_does_not_echo_the_message(client, monkeypatch):
    """Lỗi kiểm tra dữ liệu bên trong (pydantic) là 422 kèm lý do tiếng Việt, không phải 409 lặp lại dữ liệu vào."""
    from pydantic import BaseModel

    class _Strict(BaseModel):
        n: int

    def boom(*_a, **_k):
        _Strict.model_validate({"n": "SĐT 0900000123"})

    monkeypatch.setattr(type(client.app.state.center), "accept", boom)
    r = client.post("/api/messages", json={"text": MSG_A})
    assert r.status_code == 422
    assert "0900000123" not in r.text
    assert "dữ liệu" in r.json()["detail"]


def test_incident_view_has_precision_and_plus_code(client):
    """F08 T014, T017 (AC-F08-08, AC-F08-17, AC-F08-18) theo hợp đồng C2 đã chốt ở #46.

    Khác bản nháp ``contracts/location-api.md`` mục 2 ở hai điểm, theo C2: bán kính lấy đúng nguồn tọa độ (link bản
    đồ 50 m, ghim 30 m; tâm xã là cỡ cả xã, ≥ 3 km), và tâm xã không có Plus Code (mã 10 ký tự sẽ giả vờ chính xác tới
    15 m). Khóa mới ``precise`` (cộng thêm): đúng khi tọa độ là một điểm thật (``toa_do``) có bán kính ≤ 100 m.
    """
    link = post_incident(client, "cuu voi https://maps.google.com/?q=12.889,109.257")
    loc = client.get(f"/api/incidents/{link['incident_id']}").json()["location"]
    assert loc["resolution"] == "toa_do"
    assert loc["precise"] is True
    assert 0 < loc["uncertainty_m"] <= 100
    assert loc["plus_code"] == pluscode.encode(12.889, 109.257)

    house = post_incident(client, "nha o thon My Xuan xa Hoa Thinh so nha 12 nuoc len toi mai")
    row = next(r for r in client.get("/api/incidents").json() if r["incident_id"] == house["incident_id"])
    loc = row["location"]
    assert loc["resolution"] == "so_nha"
    assert loc["precise"] is False  # tọa độ là tâm xã dù tin có số nhà
    assert loc["uncertainty_m"] >= 3000
    assert loc["plus_code"] is None
    assert {"in_area", "commune_code", "lat", "lon"} <= set(loc)  # khóa cũ giữ nguyên

    pin = {"lat": 12.8896, "lon": 109.257}
    pinned = client.post(f"/api/incidents/{house['incident_id']}/location", json=pin, headers=TRUC).json()
    loc = pinned["location"]
    assert (loc["resolution"], loc["precise"]) == ("toa_do", True)
    assert loc["uncertainty_m"] <= 100
    assert loc["plus_code"] == pluscode.encode(12.8896, 109.257)

    unknown = post_incident(client, "cuu voi nuoc len nhanh qua")
    loc = client.get(f"/api/incidents/{unknown['incident_id']}").json()["location"]
    assert (loc["lat"], loc["uncertainty_m"], loc["precise"], loc["plus_code"]) == (None, None, False, None)


def test_ledger_verify_pinpoints_a_file_edit_without_restart(settings, monkeypatch, ledger_with):
    """F02 T015: sửa nhật ký đã lưu ở số thứ tự 50 khi máy chủ đang chạy; API báo đúng 50, cờ ở /health thành lỗi.

    Chuỗi cũ ở dạng JSONL được nhập vào kho lúc khởi động (D3); người có toàn quyền gỡ trigger rồi sửa bản ghi 50.
    """
    persisted = settings.model_copy(update={"persist_ledger": True})
    monkeypatch.setattr(api, "get_settings", lambda: persisted)
    ledger_with(100, persisted.state_dir / "ledger.jsonl")
    path = persisted.state_dir / "ledger.sqlite3"
    with TestClient(api.app) as c:
        assert c.get("/api/ledger/verify").json() == {
            "valid": True,
            "entries": 101,  # 100 bản ghi cũ và dòng MODE:KHOI_DONG của lần khởi động này (F19)
            "head": api.app.state.center.ledger.head,
        }
        with closing(sqlite3.connect(path)) as db, db:
            db.execute("DROP TRIGGER decision_log_no_update")
            row = db.execute("SELECT entry_json FROM decision_log WHERE seq = 50").fetchone()
            db.execute(
                "UPDATE decision_log SET entry_json = ? WHERE seq = 50",
                (row[0].replace('"k":50', '"k":5000'),),
            )
        body = c.get("/api/ledger/verify").json()
        assert (body["valid"], body["broken_seq"], body["reason"]) == (False, 50, "hash_mismatch")
        assert "số thứ tự 50" in body["error"]
        assert c.get("/health").json()["ledger_valid"] is False


# ------------------------------------------------------------------ F02 T030: xuất toàn bộ nhật ký (AC-F02-12, AC-F02-14)
def _fill_ledger(n: int) -> None:
    for k in range(n):
        api.app.state.center.ledger.append(
            actor_kind=ActorKind.SYSTEM, actor_id="kiem-thu", action=f"TEST:{k}", payload={"k": k}
        )


def test_ledger_export_full_chain(client):
    """Hơn 5.000 bản ghi: tệp xuất có đủ chuỗi từ seq 0, tóm tắt trùng đầu chuỗi đang hiện; lần xuất có bản ghi EXPORT."""
    _fill_ledger(5100)
    shown = client.get("/api/ledger/verify").json()
    r = client.get("/api/ledger/export", headers=CHI_HUY)
    assert r.status_code == 200, r.text
    assert r.headers["content-type"].startswith("application/x-ndjson")
    assert r.headers["content-disposition"] == f'attachment; filename="nhat-ky-{shown["head"][:12]}.jsonl"'
    summary, *lines = r.text.splitlines()
    head = json.loads(summary)
    assert head["kind"] == "summary"
    assert (head["entries"], head["head"], head["to_seq"]) == (
        shown["entries"],
        shown["head"],
        shown["entries"] - 1,
    )
    assert (head["canonical_version"], head["audience"], head["approver_id"]) == ("1", "noi_bo", "chi-huy-a")
    assert datetime.fromisoformat(head["exported_at"])
    assert len(lines) == shown["entries"] > 5000
    assert json.loads(lines[0])["seq"] == 0
    assert verify_lines(lines)[-1] == shown["head"]  # đúng như lưu: kiểm lại được từng dòng
    last = api.app.state.center.ledger.check()
    assert last["entries"] == shown["entries"] + 1  # bản ghi EXPORT không nằm trong tệp vừa xuất
    export = list(api.app.state.center.ledger)[-1]
    assert (export.action, export.actor_kind, export.approver_id) == ("EXPORT", "human", "chi-huy-a")
    assert export.payload["entries"] == shown["entries"]
    assert (export.payload["head"], export.payload["to_seq"]) == (shown["head"], shown["entries"] - 1)
    assert export.payload["audience"] == "noi_bo"


@pytest.mark.parametrize(
    ("who", "audience", "status"),
    [
        (TRUC, "ben_ngoai", 403),
        (DOI, "ben_ngoai", 403),
        (QUAN_TRI, "ben_ngoai", 403),
        (CHI_HUY, "ben_ngoai", 200),
        (TRUC, "noi_bo", 403),
        (DOI, "noi_bo", 403),
        (QUAN_TRI, "noi_bo", 200),
    ],
)
def test_ledger_export_requires_role(client, who, audience, status):
    """AC-F02-14: ra ngoài cần chi_huy (POL-006); bản nội bộ cần chi_huy hoặc quan_tri. Lần chặn đều có bản ghi."""
    _fill_ledger(3)
    before = len(api.app.state.center.ledger)
    r = client.get("/api/ledger/export", params={"audience": audience}, headers=who)
    assert r.status_code == status, r.text
    entries = list(api.app.state.center.ledger)[before:]
    assert len(entries) == 1
    [entry] = entries
    if status == 200:
        assert (entry.action, entry.payload["audience"]) == ("EXPORT", audience)
        return
    body = r.json()
    assert body["detail"]  # thông báo tiếng Việt
    if audience == "ben_ngoai":
        assert any(rule.startswith("POL-006") for rule in body["rules"])
        assert entry.action.startswith("POLICY:")
        assert entry.payload["requested"] == "XUAT_BAO_CAO"
    else:
        assert body["op"] == "ledger.export"
        assert (entry.action, entry.payload["op"]) == ("AUTH:TU_CHOI", "ledger.export")


def test_ledger_export_refuses_a_broken_chain(settings, monkeypatch, ledger_with):
    """contracts/ledger-api.md mục 3: chuỗi đứt thì không xuất, trả 409 nêu broken_seq; không ghi bản ghi xuất."""
    persisted = settings.model_copy(update={"persist_ledger": True})
    monkeypatch.setattr(api, "get_settings", lambda: persisted)
    ledger_with(20, persisted.state_dir / "ledger.jsonl")
    path = persisted.state_dir / "ledger.sqlite3"
    with TestClient(api.app) as c:
        with closing(sqlite3.connect(path)) as db, db:
            db.execute("DROP TRIGGER decision_log_no_delete")
            db.execute("DELETE FROM decision_log WHERE seq = 7")
        r = c.get("/api/ledger/export", headers=CHI_HUY)
        assert r.status_code == 409
        assert r.json()["broken_seq"] == 7
        assert "EXPORT" not in [e.action for e in api.app.state.center.ledger]


def test_ledger_export_needs_an_identity(client):
    assert client.get("/api/ledger/export").status_code == 401


# --- F07 T006 (AC-F07-08): nhãn nguồn, mã mô hình trên chi tiết sự vụ; mô hình đang ghim trên tình trạng hệ thống.
def test_incident_detail_has_source_and_model_version(client):
    iid = submit(client, {"text": MSG_A})["incident_id"]
    detail = client.get(f"/api/incidents/{iid}").json()
    assert detail["result_sources"] == ["rules"]
    req = detail["requests"][0]
    assert req["source"] == "rules"
    assert req["model_version"].startswith("rules-extractor-")


def test_health_shows_pinned_model(client, settings, monkeypatch):
    assert client.get("/health").json()["llm_model"] is None  # llm_provider = none
    settings.llm_provider = "ollama"
    settings.ollama_model = "gemma4:e4b"
    with TestClient(api.app) as other:  # dựng lại trung tâm với bộ khách Ollama (không gọi mạng khi dựng)
        health = other.get("/health").json()
    assert health["llm_provider"] == "ollama"
    assert health["llm_model"] == "gemma4:e4b"


# --- F06 T030 (AC-F06-17): văn bản tin đã che trong chi tiết sự vụ.
def test_incident_detail_shows_original_text(client):
    iid = submit(client, {"text": MSG_A})["incident_id"]
    detail = client.get(f"/api/incidents/{iid}")
    req = detail.json()["requests"][0]
    assert req["text"].startswith("Cứu với nước lên tới mái rồi")
    assert "[SĐT]" in req["text"]
    assert "0900000123" not in detail.text
    listing = client.get("/api/incidents").json()  # danh sách không mang văn bản tin
    assert all("text" not in r for i in listing for r in i.get("requests", []))


@pytest.mark.parametrize("lead", ["", "  "], ids=["sat-le", "co-khoang-trang-dau"])
def test_incident_detail_shows_original_and_normalised(client, lead):
    """F06 T030, AC-F06-17: văn bản gốc đã che số đặt cạnh cụm đã khôi phục dấu; vị trí trỏ đúng vào văn bản đang hiện."""
    text = lead + "Nha toi o thon 2 xa Hoa Thinh, nuoc len toi mai, co ba ngoai 80t, goi 0900000123"
    iid = submit(client, {"text": text})["incident_id"]
    detail = client.get(f"/api/incidents/{iid}")
    req = detail.json()["requests"][0]
    assert req["text"] == text.strip().replace(
        "0900000123", "[SĐT]"
    )  # cổng tiếp nhận cắt khoảng trắng hai đầu
    norm = req["normalised"]
    assert (norm["source"], norm["normaliser_version"]) == ("rules", NORMALISER_VERSION)
    assert any(p["restored"] == "nước lên tới mái" for p in norm["key_phrases"])
    for part in norm["key_phrases"]:
        assert req["text"][part["start"] : part["end"]] == part["surface"]
    for seg in norm["address_segments"]:
        assert req["text"][seg["start"] : seg["end"]] == seg["text"]
    assert norm["address_segments"]
    assert "0900000123" not in detail.text
    listing = client.get("/api/incidents").json()  # danh sách không mang văn bản hay bản chuẩn hóa
    assert all("normalised" not in r for i in listing for r in i.get("requests", []))


# --- F10 GĐ1 US7 (T036, T039, T048): bốn câu gọi lại, danh sách cần gọi lại, trọng số C công khai.
ANSWERS = {
    "who": "hai ông bà già",
    "where": "cạnh chợ Hòa Thịnh, gọi 0900000177",
    "people": 2,
    "danger": "nước tới mái",
}


def _ledger_rows(action: str) -> list[dict]:
    return [e.model_dump(mode="json") for e in api.app.state.center.ledger if e.action == action]


def test_callback_with_four_questions(client, settings):
    settings.callback_answers_required = True  # GĐ1: bật khi ô bốn câu của bàn trực (F10 T041) đã có
    iid = submit(client, {"text": MSG_A})["incident_id"]
    url = f"/api/incidents/{iid}/callback"
    for result in ("xac_nhan", "sai_thong_tin"):  # bắt buộc với xác nhận, sai thông tin
        r = client.post(url, json={"result": result}, headers=TRUC)
        assert r.status_code == 422
        assert r.json()["detail"][0]["loc"] == ["body", "answers"]
    assert client.post(url, json={"result": "chua_lien_lac_duoc"}, headers=TRUC).status_code == 200
    bad = {**ANSWERS, "people": 0}  # 1–500 người
    assert client.post(url, json={"result": "xac_nhan", "answers": bad}, headers=TRUC).status_code == 422
    r = client.post(url, json={"result": "xac_nhan", "answers": ANSWERS}, headers=TRUC)
    assert r.status_code == 200
    confirmed = [e for e in r.json()["evidence"] if e["callback_result"] == "xac_nhan"]
    assert len(confirmed) == 1
    assert "cạnh chợ Hòa Thịnh" in confirmed[0]["detail"]
    assert "2 người" in confirmed[0]["detail"]
    assert "nước tới mái" in confirmed[0]["detail"]
    entry = _ledger_rows("CALLBACK")[-1]
    assert entry["payload"]["answers"]["people"] == 2
    assert "cạnh chợ Hòa Thịnh" in entry["payload"]["answers"]["where"]
    for body in (client.get("/api/ledger").text, client.get(f"/api/incidents/{iid}").text):
        assert "0900000177" not in body  # số trong câu trả lời bị che (F02) ở nhật ký và ở chi tiết


def test_callback_answers_optional_until_console_ships(client):
    """Mặc định chưa bắt buộc: bàn trực GĐ0 vẫn ghi được gọi lại không kèm bốn câu tới khi F10 T041 có giao diện."""
    iid = submit(client, {"text": MSG_A})["incident_id"]
    r = client.post(f"/api/incidents/{iid}/callback", json={"result": "xac_nhan"}, headers=TRUC)
    assert r.status_code == 200


MSG_P2 = "Nhà tui ở thôn 2 xã Hòa Mỹ nước vô nhà, có 4 người, chưa nguy hiểm"


def test_callback_queue_order(client):
    ids = [submit(client, {"text": text})["incident_id"] for text in (MSG_P2, MSG_A, MSG_OTHER_P1)]
    main_order = [i["incident_id"] for i in client.get("/api/incidents").json()]
    assert client.get("/api/callback-queue").status_code == 401
    assert client.get("/api/callback-queue", headers=DOI).status_code == 403
    queue = client.get("/api/callback-queue", headers=TRUC).json()
    assert {q["incident_id"] for q in queue} == set(ids)
    keys = [(q["priority"], q["credibility"], -q["waiting_minutes"]) for q in queue]
    rank = {"P1": 0, "CHO_NGUOI_DUYET": 1, "P2": 2, "P3": 3, None: 4}  # như sort_key của F11
    assert [(rank[p], c, w) for p, c, w in keys] == sorted((rank[p], c, w) for p, c, w in keys)
    for q in queue:
        assert q["verification"] == "chua_xac_minh"
        assert q["flags"] == []
    # Danh sách này chỉ đọc: thứ tự danh sách sự vụ chính không đổi vì nó
    assert [i["incident_id"] for i in client.get("/api/incidents").json()] == main_order
    # Sự vụ đã xác minh bằng gọi lại rời danh sách
    client.post(
        f"/api/incidents/{ids[1]}/callback", json={"result": "xac_nhan", "answers": ANSWERS}, headers=TRUC
    )
    assert ids[1] not in {q["incident_id"] for q in client.get("/api/callback-queue", headers=CHI_HUY).json()}


def test_meta_exposes_credibility_weights(client):
    meta = client.get("/api/meta").json()
    assert meta["credibility_weights"] == {
        "base": 0.2,
        "nguon_doc_lap": 0.3,
        "khop_hiem_hoa": 0.2,
        "nhat_quan": 0.15,
        "goi_lai": 0.3,
        "mau_thuan": 0.3,
    }
    assert meta["burst_threshold"] == {"min_numbers": 3, "window_minutes": 10}
    assert meta["rain_threshold_mm"] == 50.0


# --- F09 T020 (AC-F09-17): chỉ bàn trực và người chỉ huy được tách tin.
def _merged_incident(client, phone_a, phone_b):
    from tests.test_center_flow import MSG_A, MSG_B

    a = submit(client, {"text": MSG_A, "phone": phone_a})
    b = deliver(client, MSG_B, "zalo", phone=phone_b)
    assert a["incident_id"] == b["incident_id"]
    detail = client.get(f"/api/incidents/{a['incident_id']}").json()
    return a["incident_id"], detail["requests"][1]["report_id"]


def test_split_requires_desk_or_commander_role(client):
    iid, report = _merged_incident(client, "0900000321", "0900000322")
    body = {"report_id": report, "reason": "Gọi lại: đây là nhà bên cạnh, khác hộ"}
    assert client.post(f"/api/incidents/{iid}/split", json=body).status_code == 401
    assert client.post(f"/api/incidents/{iid}/split", json=body, headers=DOI).status_code == 403
    assert client.post(f"/api/incidents/{iid}/split", json=body, headers=QUAN_TRI).status_code == 403
    short = client.post(f"/api/incidents/{iid}/split", json={**body, "reason": "x"}, headers=TRUC)
    assert short.status_code == 422
    ok = client.post(f"/api/incidents/{iid}/split", json=body, headers=TRUC)
    assert ok.status_code == 200
    assert ok.json()["new"]["ticket_code"]
    assert client.post(f"/api/incidents/{iid}/split", json=body, headers=TRUC).status_code == 409  # lặp lại
    iid2, report2 = _merged_incident(client, "0900000323", "0900000324")
    resp = client.post(
        f"/api/incidents/{iid2}/split", json={"report_id": report2, "reason": "khác hộ"}, headers=CHI_HUY
    )
    assert resp.status_code == 200


# --- F09 T030 (AC-F09-18): gộp tay qua API: 200, 401, 403, 409; mã phiếu cũ trỏ sang sự vụ giữ lại.
def test_merge_api_codes(client):
    from tests.test_center_flow import FLAG_A, FLAG_B

    def post(text):
        return deliver(client, text, "zalo", phone="0900000333")

    a, b = post(FLAG_A), post(FLAG_B)
    url = f"/api/incidents/{b['incident_id']}/merge"
    body = {"absorb_incident_id": a["incident_id"], "reason": "Đã gọi lại: cùng nhà bà H."}
    assert client.post(url, json=body).status_code == 401
    assert client.post(url, json=body, headers=DOI).status_code == 403
    same = {"absorb_incident_id": b["incident_id"], "reason": "cùng hộ"}
    assert client.post(url, json=same, headers=TRUC).status_code == 409
    ok = client.post(url, json=body, headers=CHI_HUY)
    assert ok.status_code == 200
    assert ok.json()["absorbed"]["state"] == "REJECTED"
    assert client.post(url, json=body, headers=TRUC).status_code == 409  # đã đóng, không gộp lại được
    assert client.get(f"/api/tickets/{a['ticket_code']}").json()["merged_into"] == b["ticket_code"]


# ------------------------------------------------------------------ F21: ảnh kèm tin (T030; contracts/image-api.md)
@pytest.fixture
def image_client(settings, monkeypatch):
    """API với bộ mô tả ảnh giả (không cần Ollama). Viết thay Vai B/C (Minh, 16/12/2026)."""
    from cuunan.extraction.vision import FakeVisionClient
    from cuunan.service import center as center_mod
    from tests.test_image_intake import roof

    monkeypatch.setattr(api, "get_settings", lambda: settings)
    monkeypatch.setattr(
        center_mod, "make_vision_client", lambda s: FakeVisionClient([roof() for _ in range(5)])
    )
    with TestClient(api.app) as c:
        yield c


def test_image_upload_and_detail_view(image_client):
    from tests.test_image_intake import AC_F21_04, jpeg_b64

    c = image_client
    body = submit(c, {"text": AC_F21_04, "images": [{"mime": "image/jpeg", "data_b64": jpeg_b64(3)}]})
    assert body["priority"] == "P1"
    assert len(body["image_ids"]) == 1
    wait_for_images(c)
    detail = c.get(f"/api/incidents/{body['incident_id']}").json()
    (img,) = detail["images"]
    assert img["status"] == "da_mo_ta"
    assert img["observation"]["water_level"] == "ngap_toi_mai"
    assert img["observation"]["disclaimer_vi"] == "Mô tả do máy tạo, có thể sai"
    assert img["observation"]["source"] == "live"
    assert img["captured_at_vi"] == "không rõ thời điểm chụp"
    assert img["geo_hint_vi"] is None
    assert "stored_ref" not in json.dumps(detail)
    assert any(e["type"] == "anh" and e["weight"] == 0 for e in detail["evidence"])
    row = next(x for x in c.get("/api/incidents").json() if x["incident_id"] == body["incident_id"])
    assert row["image_count"] == 1
    ticket = c.get(f"/api/tickets/{body['ticket_code']}").json()
    assert "image" not in json.dumps(ticket)
    media = c.get(f"/api/media/{img['image_id']}", headers=TRUC)
    assert media.status_code == 200
    assert media.headers["content-type"] == "image/jpeg"
    assert media.headers["cache-control"] == "no-store"
    assert c.get(f"/api/media/{img['image_id']}", headers=DOI).status_code == 403
    assert c.get(f"/api/media/{img['image_id']}").status_code == 401
    assert c.get("/api/media/img_khongco", headers=TRUC).status_code == 404
    meta = c.get("/api/meta").json()
    assert {r["rule_id"] for r in meta["image_rules"]} >= {"IMG-R1", "IMG-L1"}


def test_image_only_message_and_limits(image_client):
    from tests.test_image_intake import jpeg_b64

    c = image_client
    r = c.post(
        "/api/messages", json={"text": "", "images": [{"mime": "image/jpeg", "data_b64": jpeg_b64(4)}]}
    )
    assert r.status_code == 201
    assert settle(c, r.json()["ticket_code"])["state"] == "NEED_INFO"
    assert c.post("/api/messages", json={"text": ""}).status_code == 422
    many = [{"mime": "image/jpeg", "data_b64": "eA=="}] * 11
    assert c.post("/api/messages", json={"text": "cuu voi", "images": many}).status_code == 422
    bad = c.post(
        "/api/messages", json={"text": "cuu voi nha toi", "images": [{"mime": "image/png", "data_b64": "!!"}]}
    )
    assert bad.status_code == 201  # ảnh hỏng không làm hỏng lời kêu cứu


def test_flag_review_requires_role_and_logs_once(image_client):
    from tests.test_image_intake import NO_TRAPPED, jpeg_b64

    c = image_client
    body = submit(c, {"text": NO_TRAPPED, "images": [{"mime": "image/jpeg", "data_b64": jpeg_b64(5)}]})
    wait_for_images(c)
    flags = c.get("/api/image-flags", params={"incident_id": body["incident_id"]}, headers=TRUC).json()
    assert flags[0]["kind"] == "dau_hieu_tinh_mang_trong_anh"
    flag_id = flags[0]["flag_id"]
    before = c.get(f"/api/incidents/{body['incident_id']}").json()
    review = {"conclusion": "dung_hien_truong", "note": "Đã gọi lại số 0900000123, đúng nhà"}
    assert c.post(f"/api/image-flags/{flag_id}/review", json=review).status_code == 401
    assert c.post(f"/api/image-flags/{flag_id}/review", json=review, headers=DOI).status_code == 403
    ok = c.post(f"/api/image-flags/{flag_id}/review", json=review, headers=TRUC)
    assert ok.status_code == 200
    out = ok.json()
    assert out["flag"]["status"] == "da_ket_luan"
    assert "0900000123" not in out["flag"]["note"]
    assert "[SĐT]" in out["flag"]["note"]
    assert "dùng thao tác duyệt" in out["hint_vi"]
    again = c.post(f"/api/image-flags/{flag_id}/review", json=review, headers=TRUC)
    assert again.status_code == 409
    after = c.get(f"/api/incidents/{body['incident_id']}").json()
    for key in ("priority", "state", "credibility", "independent_sources"):
        assert after[key] == before[key]
    reviewed = [e for e in after["ledger"] if e["action"] == "IMAGE:FLAG_REVIEWED"]
    assert len(reviewed) == 1
    assert "0900000123" not in json.dumps(after["ledger"])
    assert c.get("/api/image-flags", headers=TRUC).json() == [
        f for f in c.get("/api/image-flags", headers=TRUC).json() if f["status"] == "mo"
    ]


def test_meta_exposes_triage_thresholds(settings, monkeypatch):
    """F11 T013 (AC-F11-08): ngưỡng và phiên bản mô hình chấm đọc từ cấu hình đang chạy, không viết cứng."""
    running = settings.model_copy(update={"triage_theta1": 70.0, "triage_theta2": 35.0})
    monkeypatch.setattr(api, "get_settings", lambda: running)
    with TestClient(api.app) as c:
        meta = c.get("/api/meta").json()
    assert meta["triage_thresholds"] == {
        "theta1": 70.0,
        "theta2": 35.0,
        "abstain_below_extraction_confidence": running.abstain_below_extraction_confidence,
    }
    assert meta["triage_model_version"] == "mcda-v10"
    assert meta["conformal_version"] is None  # F11 T028: chưa có tệp ngưỡng hiệu chuẩn


# --- F10 T007, T009 (AC-F10-07, AC-F10-08): nhãn xác minh có mặt ở hàng đợi và chi tiết, trong mọi bước xử lý.
LOW_BATTERY = (
    "Cuu voi. 2 me con dang ngoi tren mai nha, nuoc ngap het nha roi. Hoa Thinh gan cho. Dt con 5% pin"
)


def test_queue_marks_unverified_life_case(client):
    iid = submit(client, {"text": LOW_BATTERY})["incident_id"]
    row = next(i for i in client.get("/api/incidents").json() if i["incident_id"] == iid)
    assert row["priority"] == "P1"
    assert row["verification"] == "chua_xac_minh"
    assert row["verification_vi"] == "chưa xác minh"
    assert client.get(f"/api/incidents/{iid}").json()["verification"] == "chua_xac_minh"


def test_verification_mark_after_confirmed_callback(client):
    iid = submit(client, {"text": MSG_A})["incident_id"]
    r = client.post(
        f"/api/incidents/{iid}/callback", json={"result": "xac_nhan", "note": "còn kẹt"}, headers=TRUC
    )
    assert r.status_code == 200
    assert r.json()["verification"] == "da_xac_minh"
    assert r.json()["verification_vi"] == "đã xác minh bằng gọi lại"
    plan = client.post("/api/dispatch/propose", headers=TRUC).json()
    client.post(f"/api/dispatch/{plan['plan_id']}/decision", json={"approve": [iid]}, headers=CHI_HUY)
    after = client.get(f"/api/incidents/{iid}").json()
    assert after["state"] == "ASSIGNED"
    assert after["verification"] == "da_xac_minh"  # nhãn giữ qua các bước xử lý sau
    wrong_call = client.post(
        f"/api/incidents/{iid}/callback", json={"result": "sai_thong_tin", "note": "báo nhầm"}, headers=TRUC
    )
    assert wrong_call.status_code == 200
    wrong = client.get(f"/api/incidents/{iid}").json()
    assert wrong["verification"] == "goi_lai_bao_sai"
    assert wrong["verification_vi"] == "gọi lại báo sai thông tin"


# ------------------------------------------------------------------ F05 GĐ0: thời gian trả mã phiếu, tin lặp
def test_ticket_p95_under_5s_offline_20_sends(client, settings):
    """AC-F05-01 phần thời gian (F05 T007, khóa hành vi): 20 lần gửi, OFFLINE, bộ quy tắc, p95 ≤ 5 giây."""
    assert settings.mode.value == "OFFLINE"
    assert settings.llm_provider.value == "none"
    durations = []
    for i in range(20):
        t0 = time.perf_counter()
        r = client.post("/api/messages", json={"text": f"{MSG_A} (lần {i})", "channel": "web"})
        durations.append(time.perf_counter() - t0)
        assert r.status_code == 201
        assert len(r.json()["ticket_code"]) == 6
    p95 = sorted(durations)[18]  # 19/20 lần nhanh hơn hoặc bằng
    assert p95 <= 5.0, f"p95 = {p95:.3f} s"


def test_idempotency_header_returns_first_result(client):
    """AC-F05-02 qua HTTP (F05 T011): cùng ``Idempotency-Key`` → 201 với đúng thân trả lời của lần đầu."""
    h = {"Idempotency-Key": "web-form-2f9c1a77"}
    first = client.post("/api/messages", json={"text": MSG_A, "channel": "web"}, headers=h)
    again = client.post("/api/messages", json={"text": MSG_A, "channel": "web"}, headers=h)
    assert first.status_code == again.status_code == 201
    assert again.json() == first.json()
    assert len(client.get("/api/ledger", headers=CHI_HUY).json()) >= 1
    short = client.post(
        "/api/messages", json={"text": MSG_A, "channel": "web"}, headers={"Idempotency-Key": "abc"}
    )
    assert short.status_code == 422  # 8–128 ký tự (contracts/intake-http.md)


def test_idempotency_header_other_body_is_new_message(client):
    """Điểm công khai: trùng ``Idempotency-Key`` mà khác nội dung → tin mới, không lộ mã phiếu của người gửi trước."""
    h = {"Idempotency-Key": "web-form-shared-key"}
    first = submit(client, {"text": MSG_A}, headers=h)
    other = submit(client, {"text": "Nhà tôi ở thôn 3 xã Hòa Thịnh ngập tới cổ, 2 người già"}, headers=h)
    assert other["ticket_code"] != first["ticket_code"]


def test_http_key_does_not_collide_with_adapter_key(client):
    """Khóa gửi qua HTTP nằm ở vùng tên riêng: không trùng được ``update_id`` mà bộ nối Zalo đưa vào cổng."""
    center = client.app.state.center
    via_adapter = center.ingest(MSG_A, Channel.WEB, idempotency_key="1234567890")
    via_http = submit(client, {"text": MSG_A}, headers={"Idempotency-Key": "1234567890"})
    assert via_http["ticket_code"] != via_adapter.ticket_code


# --- F16 GĐ0: tra cứu và trả lời theo mã phiếu (hợp đồng contracts/ticket-http.md) --------------------------------


def test_ticket_lookup_leaks_nothing_f16(client):
    """AC-F16-03 (khóa hành vi): câu trả lời tra cứu chỉ có ba trường công khai."""
    code = submit(client, {"text": MSG_A})["ticket_code"]
    body = client.get(f"/api/tickets/{code}").json()
    assert set(body) == {"ticket_code", "status_vi", "updated_at", "merged_into"}  # merged_into: F09 GĐ1
    for leak in ("contact_ref", "priority", "location", "team", "text", "incident_id"):
        assert leak not in body


def test_ticket_lookup_normalises_and_404_vi_f16(client):
    """AC-F16-07: mã viết thường có khoảng trắng vẫn ra đúng sự vụ; mã không có trả câu tiếng Việt."""
    code = submit(client, {"text": MSG_A})["ticket_code"]
    r = client.get(f"/api/tickets/%20{code.lower()}%20")
    assert r.status_code == 200
    assert r.json()["ticket_code"] == code
    miss = client.get("/api/tickets/ZZZZZZ")
    assert miss.status_code == 404
    assert miss.json() == {"detail": "Không tìm thấy mã này"}


def test_reply_endpoint_contract(client):
    """Điểm trả lời: 200 đúng bốn trường, 404 câu tiếng Việt, 422 khi kind lạ, không cần header danh tính."""
    code = submit(client, {"text": MSG_A})["ticket_code"]
    wait_for_incident(client, code)
    ok = client.post(f"/api/tickets/{code}/reply", json={"kind": "con_nguy_hiem"})
    assert ok.status_code == 200
    assert set(ok.json()) == {"ticket_code", "status_vi", "message_vi", "closed"}
    assert ok.json()["closed"] is False
    miss = client.post("/api/tickets/ZZZZZZ/reply", json={"kind": "an_toan"})
    assert miss.status_code == 404
    assert miss.json() == {"detail": "Không tìm thấy mã này"}
    assert client.post(f"/api/tickets/{code}/reply", json={"kind": "xoa_het"}).status_code == 422
    assert client.post(f"/api/tickets/{code}/reply", json={"kind": "an_toan", "extra": 1}).status_code == 422


def test_false_history_flag_in_ledger_is_for_the_desk_only(client):
    """F10 research.md R-09: cờ số từng báo sai chỉ trực xã và chỉ huy thấy, kể cả khi đọc thẳng nhật ký."""
    center = client.app.state.center
    center.ledger.append(
        actor_kind=ActorKind.SYSTEM,
        actor_id="dem-nguon",
        action="SOURCE_FLAG",
        incident_id="inc-r09",
        payload={"kind": "so_tung_bao_sai", "report_ids": ["m1"]},
        at=center.now(),
    )

    def seen(headers):
        rows = client.get("/api/ledger", params={"incident_id": "inc-r09"}, headers=headers).json()
        return [r["action"] for r in rows]

    assert seen(TRUC) == ["SOURCE_FLAG"]
    assert seen(CHI_HUY) == ["SOURCE_FLAG"]
    assert seen({"X-Actor-Id": "qt-1", "X-Actor-Role": "quan_tri"}) == []


@pytest.mark.parametrize("limit", [0, -1, -500])
@pytest.mark.parametrize("path", ["/api/ledger", "/api/outbox", "/api/outbox/delivery"])
def test_a_list_limit_below_one_is_refused(client, path, limit):
    """``danh_sach[-limit:]`` với số âm bỏ các dòng ĐẦU và trả phần còn lại, với 0 thì trả cả danh sách: đều sai ý người gọi."""
    assert client.get(path, params={"limit": limit}, headers=CHI_HUY).status_code == 422
    assert client.get(path, params={"limit": 1}, headers=CHI_HUY).status_code == 200
