import json
import threading
import time
import xml.etree.ElementTree as ET
from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient

from cuunan.api import main as api
from cuunan.domain.enums import Channel
from cuunan.geo import pluscode
from cuunan.reports import CAP_NS
from tests.intake_helpers import post_incident, wait_for_incident
from tests.test_center_flow import MSG_A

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
    root = ET.fromstring(client.get("/api/reports/cap", headers=CHI_HUY).content)
    assert root.tag == f"{{{CAP_NS}}}alert"
    assert root.findtext(f"{{{CAP_NS}}}status") == "Exercise"  # dữ liệu tổng hợp: không phát "Actual"
    assert root.find(f"{{{CAP_NS}}}info/{{{CAP_NS}}}area/{{{CAP_NS}}}circle") is not None
    assert client.get("/api/ledger/verify").json()["valid"] is True


@pytest.mark.parametrize("path", ["/api/reports/cap", "/api/reports/cap.xml"])
def test_cap_export_is_for_the_commander_only(client, path):
    """Hợp đồng C3: có danh tính, chỉ người chỉ huy, qua POL-006, ghi nhật ký. Đường cũ .xml chặn y hệt."""
    post_incident(client, MSG_A)
    assert client.get(path).status_code == 401
    for who in (TRUC, DOI):
        r = client.get(path, headers=who)
        assert r.status_code == 403
        assert r.json()["detail"] == "POL-006: Gửi báo cáo ra ngoài cần chỉ huy ký duyệt"
        assert r.json()["verdict"] == "HOI_NGUOI"
    ok = client.get(path, headers=CHI_HUY)
    assert ok.status_code == 200
    assert ok.headers["content-type"].startswith("application/xml")
    assert ET.fromstring(ok.content).tag == f"{{{CAP_NS}}}alert"
    actions = [e["action"] for e in client.get("/api/ledger").json()]
    assert actions.count("POLICY:HOI_NGUOI") == 2
    assert actions[-1] == "REPORT:XUAT_CAP"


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


def test_second_replay_start_is_a_conflict(client, data_dir):
    body = _slow_scenario(data_dir)
    first = client.post("/api/replay/start", json=body, headers=CHI_HUY)
    assert first.status_code == 200
    try:
        r = client.post("/api/replay/start", json=body, headers=CHI_HUY)
        assert r.status_code == 409  # không phải 500
        r = client.post(
            "/api/replay/start", json=body
        )  # bản web chưa gửi danh tính: vẫn là 409, không dính POL-011
        assert r.status_code == 409
        assert not [e for e in client.get("/api/ledger").json() if e["action"].startswith("POLICY:")]
    finally:
        client.post("/api/replay/stop", headers=CHI_HUY)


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
    "/api/reports/sitrep",
    "/api/tickets/{code}",
]


def test_store_reads_wait_for_a_writer_holding_the_lock(client):
    posted = client.post("/api/messages", json={"text": MSG_A}).json()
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
    assert "không được gửi trường này" in body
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


# ------------------------------------------------------------------ F05 GĐ0: thời gian trả mã phiếu, tin lặp
def test_ticket_p95_under_5s_offline(client, settings):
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
    first = client.post("/api/messages", json={"text": MSG_A, "channel": "web"}, headers=h).json()
    other = client.post(
        "/api/messages",
        json={"text": "Nhà tôi ở thôn 3 xã Hòa Thịnh ngập tới cổ, 2 người già", "channel": "web"},
        headers=h,
    ).json()
    assert other["ticket_code"] != first["ticket_code"]


def test_http_key_does_not_collide_with_adapter_key(client):
    """Khóa gửi qua HTTP nằm ở vùng tên riêng: không trùng được ``update_id`` mà bộ nối Zalo đưa vào cổng."""
    center = client.app.state.center
    via_adapter = center.ingest(MSG_A, Channel.WEB, idempotency_key="1234567890")
    via_http = client.post(
        "/api/messages", json={"text": MSG_A}, headers={"Idempotency-Key": "1234567890"}
    ).json()
    assert via_http["ticket_code"] != via_adapter.ticket_code


# --- F16 GĐ0: tra cứu và trả lời theo mã phiếu (hợp đồng contracts/ticket-http.md) --------------------------------


def test_ticket_reply_has_only_public_fields(client):
    """AC-F16-03 (khóa hành vi): câu trả lời tra cứu chỉ có ba trường công khai."""
    code = client.post("/api/messages", json={"text": MSG_A, "channel": "web"}).json()["ticket_code"]
    body = client.get(f"/api/tickets/{code}").json()
    assert set(body) == {"ticket_code", "status_vi", "updated_at"}
    for leak in ("contact_ref", "priority", "location", "team", "text", "incident_id"):
        assert leak not in body


def test_ticket_lookup_normalises_and_404_vi(client):
    """AC-F16-07: mã viết thường có khoảng trắng vẫn ra đúng sự vụ; mã không có trả câu tiếng Việt."""
    code = client.post("/api/messages", json={"text": MSG_A, "channel": "web"}).json()["ticket_code"]
    r = client.get(f"/api/tickets/%20{code.lower()}%20")
    assert r.status_code == 200
    assert r.json()["ticket_code"] == code
    miss = client.get("/api/tickets/ZZZZZZ")
    assert miss.status_code == 404
    assert miss.json() == {"detail": "Không tìm thấy mã này"}


def test_reply_endpoint_contract(client):
    """Điểm trả lời: 200 đúng bốn trường, 404 câu tiếng Việt, 422 khi kind lạ, không cần header danh tính."""
    code = client.post("/api/messages", json={"text": MSG_A, "channel": "web"}).json()["ticket_code"]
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
