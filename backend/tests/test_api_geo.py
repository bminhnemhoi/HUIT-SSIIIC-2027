"""API vị trí trực tuyến: trạng thái, gợi ý, tra địa điểm, ứng viên cho sự vụ, nguồn gốc ghim, ô địa chỉ.

Mọi gọi "Goong" ở đây là ``httpx.MockTransport`` với khóa giả; khóa không được xuất hiện trong bất kỳ
phản hồi nào.
"""

import threading

import httpx
import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr

from cuunan.api import main as api
from cuunan.config import OperatingMode
from cuunan.geo.service import build_geo_service
from tests.goong_fixtures import FAKE_KEY, FakeGoong, forbid_network, json_response

TRUC = {"X-Actor-Id": "truc-b", "X-Actor-Role": "truc_xa"}
MSG_PII = (
    "Cứu với, bà Nguyễn Thị Lan 0900000123 kẹt trên mái ở thôn Mỹ Xuân, xã Hòa Thịnh, "
    "huyện Tây Hòa, Phú Yên, nước lên tới nóc"
)
GOONG = {
    "geo_provider": "goong",
    "goong_api_key": SecretStr(FAKE_KEY),
    "goong_base_url": "https://goong.test",
}


def _client(monkeypatch, settings):
    monkeypatch.setattr(api, "get_settings", lambda: settings)
    return TestClient(api.app)


@pytest.fixture
def client(settings, monkeypatch):
    with _client(monkeypatch, settings) as c:  # cấu hình mặc định: không bật Goong
        yield c


@pytest.fixture
def offline(settings, monkeypatch):
    s = settings.model_copy(update=GOONG)  # có khóa nhưng OFFLINE: không được gọi ra ngoài
    with _client(monkeypatch, s) as c:
        center = c.app.state.center
        center.geo = build_geo_service(
            s, center.policy, center.resolver, transport=httpx.MockTransport(forbid_network)
        )
        yield c


@pytest.fixture
def fake():
    return FakeGoong()


@pytest.fixture
def online(settings, monkeypatch, fake):
    s = settings.model_copy(update={**GOONG, "mode": OperatingMode.ONLINE})
    with _client(monkeypatch, s) as c:
        center = c.app.state.center
        center.geo = build_geo_service(s, center.policy, center.resolver, transport=fake.transport())
        yield c


def test_health_has_geo_block_and_default_is_local(client):
    geo = client.get("/health").json()["geo"]
    assert geo == {
        "provider": "none",
        "active": False,
        "reason": geo["reason"],
        "quota_remaining": None,
        "calls_today": 0,
        "cache_entries": 0,
    }
    assert "cục bộ" in geo["reason"]


def test_status_offline_with_key_is_inactive_and_masks_key(offline):
    r = offline.get("/api/geo/status")
    body = r.json()
    assert body["provider"] == "goong"
    assert body["active"] is False
    assert "OFFLINE" in body["reason_vi"]
    assert body["key_status"] == f"đã đặt ({len(FAKE_KEY)} ký tự)"
    assert body["daily_limit"] == 800
    assert FAKE_KEY not in r.text
    assert offline.app.state.center.geo.client_constructed is False


def test_suggest_offline_is_local_only(offline):
    body = offline.get(
        "/api/geo/suggest", params={"q": "hoa thinh tay hoa", "live": "true"}, headers=TRUC
    ).json()
    assert body["items"]
    assert {i["source"] for i in body["items"]} == {"local"}
    assert body["items"][0]["place_ref"].startswith("local:22276")
    assert body["live_used"] is False
    assert "OFFLINE" in body["note_vi"]


def test_suggest_online_merges_local_and_live(online, fake):
    r = online.get(
        "/api/geo/suggest", params={"q": "hoa thinh tay hoa", "limit": 8, "live": "true"}, headers=TRUC
    )
    body = r.json()
    assert body["live_used"] is True
    assert {"local", "live"} <= {i["source"] for i in body["items"]}
    live = [i for i in body["items"] if i["source"] == "live"]
    assert all(i["lat"] is None for i in live)  # gợi ý Goong không có tọa độ: gọi /api/geo/place
    assert FAKE_KEY not in r.text
    assert len(fake.requests) == 1
    local_only = online.get(
        "/api/geo/suggest", params={"q": "hoa thinh", "live": "false"}, headers=TRUC
    ).json()
    assert {i["source"] for i in local_only["items"]} == {"local"}
    default = online.get("/api/geo/suggest", params={"q": "hoa thinh dong"}).json()  # mặc định: cục bộ
    assert default["live_used"] is False
    assert len(fake.requests) == 1
    assert online.get("/api/geo/suggest", params={"q": "x"}).status_code == 422


def test_place_local_and_live(online):
    local = online.get("/api/geo/place", params={"ref": "local:22276"})
    assert local.status_code == 200
    assert local.json()["resolution"] == "xa"
    assert local.json()["source"] == "local"
    live = online.get("/api/geo/place", params={"ref": "goong:pid-thon-my-xuan"}, headers=TRUC).json()
    assert live["resolution"] == "thon_to"
    assert live["source"] == "live"
    assert live["uncertainty_m"] == 1000
    assert (
        online.get("/api/geo/place", params={"ref": "goong:pid-ngoai-dia-ban"}, headers=TRUC).status_code
        == 404
    )
    assert online.get("/api/geo/place", params={"ref": "local:khong-co"}).status_code == 404


def test_place_needing_goong_is_503_offline(offline):
    r = offline.get("/api/geo/place", params={"ref": "goong:pid-thon-my-xuan"}, headers=TRUC)
    assert r.status_code == 503
    assert r.json()["code"] == "GEO_UNAVAILABLE"
    assert FAKE_KEY not in r.text


def test_invalid_key_error_body_never_contains_key(settings, monkeypatch):
    s = settings.model_copy(update={**GOONG, "mode": OperatingMode.ONLINE})

    def bad(request):
        assert request.url.params["api_key"] == FAKE_KEY  # khóa chỉ nằm trong yêu cầu ra Goong
        return json_response({"error": {"code": "API_KEY_INVALID", "message": "invalid"}}, 403)

    with _client(monkeypatch, s) as c:
        center = c.app.state.center
        center.geo = build_geo_service(s, center.policy, center.resolver, transport=httpx.MockTransport(bad))
        r = c.get("/api/geo/place", params={"ref": "goong:pid-thon-my-xuan"}, headers=TRUC)
        assert r.status_code == 503
        assert r.json()["detail"] == "Khóa Goong không hợp lệ"
        st = c.get("/api/geo/status")
        assert st.json()["last_error"] == "API_KEY_INVALID"
        for text in (r.text, st.text, c.get("/health").text, c.get("/api/ledger").text):
            assert FAKE_KEY not in text


def test_location_candidates_send_tokens_only_and_are_ledgered(online, fake):
    iid = online.post("/api/messages", json={"text": MSG_PII}).json()["incident_id"]
    assert online.post(f"/api/incidents/{iid}/location-candidates").status_code == 401
    assert fake.requests == []
    r = online.post(f"/api/incidents/{iid}/location-candidates", headers=TRUC)
    assert r.status_code == 200
    body = r.json()
    assert body["incident_id"] == iid
    assert body["geo_active"] is True
    assert 0 < body["live_calls"] <= 4
    top = body["items"][0]
    assert top["source"] == "live"
    assert top["in_commune"] is True
    assert top["resolution"] == "thon_to"
    assert any(i["source"] == "local" for i in body["items"])
    for secret in ("Nguyễn", "Lan", "0900000123", "kẹt", "nóc"):
        assert secret not in fake.sent_text
    geo_rows = [
        e
        for e in online.get("/api/ledger", params={"incident_id": iid}).json()
        if e["action"] == "GEO:CANDIDATES"
    ]
    assert len(geo_rows) == 1
    assert (geo_rows[0]["actor_kind"], geo_rows[0]["actor_id"]) == ("human", "truc-b")  # ai đã yêu cầu
    payload = geo_rows[0]["payload"]
    assert payload["requested_by"] == "human:truc-b:truc_xa"
    assert payload["service"] == "dich-vu-ban-do"
    assert payload["provider"] == "goong"
    assert payload["result_count"] == len(body["items"])
    assert all(len(h) == 64 for h in payload["query_sha256"])
    assert "Mỹ Xuân" not in str(payload)  # chỉ băm, không lưu truy vấn thô
    # lần hai: lấy từ bộ đệm, không gọi thêm
    before = len(fake.requests)
    again = online.post(f"/api/incidents/{iid}/location-candidates", headers=TRUC).json()
    assert again["live_calls"] == 0
    assert again["cache_hits"] > 0
    assert "cached" in again["sources"]
    assert len(fake.requests) == before
    assert online.get("/api/ledger/verify").json()["valid"] is True


def test_network_call_happens_outside_store_lock(settings, monkeypatch):
    s = settings.model_copy(update={**GOONG, "mode": OperatingMode.ONLINE})
    seen: list[bool] = []
    holder: dict = {}

    def probe(request):
        got: list[bool] = []

        def other_thread():
            ok = holder["lock"].acquire(timeout=1)
            if ok:
                holder["lock"].release()
            got.append(ok)

        t = threading.Thread(target=other_thread)
        t.start()
        t.join()
        seen.append(got[0])
        return

    fake = FakeGoong(probe)
    with _client(monkeypatch, s) as c:
        center = c.app.state.center
        holder["lock"] = center.store.lock
        center.geo = build_geo_service(s, center.policy, center.resolver, transport=fake.transport())
        iid = c.post("/api/messages", json={"text": MSG_PII}).json()["incident_id"]
        c.post(f"/api/incidents/{iid}/location-candidates", headers=TRUC)
    assert seen
    assert all(seen)  # luồng khác lấy được khóa kho trong lúc đang "gọi mạng"


def test_set_location_records_provenance(client):
    iid = client.post("/api/messages", json={"text": "cứu với nước lên nhanh quá có em bé 2 tháng"}).json()[
        "incident_id"
    ]
    body = {
        "lat": 12.9010,
        "lon": 109.2610,
        "source": "goi_y_dia_chi",
        "provider": "goong",
        "label": "Mỹ Xuân, Hòa Thịnh, Đắk Lắk",
        "place_ref": "goong:pid-thon-my-xuan",
        "resolution": "thon_to",
    }
    r = client.post(f"/api/incidents/{iid}/location", json=body, headers=TRUC)
    assert r.status_code == 200
    loc = r.json()["location"]
    assert loc["resolution"] == "thon_to"  # gợi ý cấp thôn không bị nâng thành "tọa độ"
    assert loc["confidence"] == 0.6
    assert loc["commune"] == "Xã Hòa Thịnh"  # xã giải lại từ nhãn bằng danh bạ cục bộ
    row = [
        e
        for e in client.get("/api/ledger", params={"incident_id": iid}).json()
        if e["action"] == "SET_LOCATION"
    ]
    assert row[-1]["payload"]["source"] == "goi_y_dia_chi"
    assert row[-1]["payload"]["provider"] == "goong"
    assert row[-1]["payload"]["to"] == "thon_to"
    # AC-F02-10 (gộp 18/12/2026): nhật ký không giữ tọa độ, nhãn hay mã địa điểm (tra ngược ra tọa độ); chỉ băm vị trí
    assert {"lat", "lon", "label", "place_ref"}.isdisjoint(row[-1]["payload"])
    assert "pid-thon-my-xuan" not in str(row[-1])
    assert "12.901" not in str(row[-1])
    assert len(row[-1]["payload"]["loc_hash"]) == 16
    assert loc["uncertainty_m"] == 1000  # bán kính cấp thôn như cách Goong xếp loại kết quả
    # Ghim tay (không gửi nguồn) giữ nguyên hành vi cũ
    r = client.post(f"/api/incidents/{iid}/location", json={"lat": 12.95, "lon": 109.25}, headers=TRUC)
    assert r.json()["location"]["resolution"] == "toa_do"
    assert r.json()["location"]["confidence"] == 0.95
    rows = [
        e
        for e in client.get("/api/ledger", params={"incident_id": iid}).json()
        if e["action"] == "SET_LOCATION"
    ]
    assert rows[-1]["payload"]["source"] == "ghim"
    bad = client.post(
        f"/api/incidents/{iid}/location", json={**body, "provider": "Goong Maps!"}, headers=TRUC
    )
    assert bad.status_code == 422


def test_message_address_field_is_used_as_location_hint(client):
    text = "cứu với nước lên nhanh quá, nhà có 3 người"
    without = client.post("/api/messages", json={"text": text}).json()
    assert without["state"] == "NEED_INFO"
    r = client.post(
        "/api/messages",
        json={
            "text": text + " xin cứu",
            "address": "thôn Mỹ Xuân, xã Hòa Thịnh, huyện Tây Hòa, Phú Yên 0900000777",
        },
    )
    assert r.status_code == 201
    inc = client.get(f"/api/incidents/{r.json()['incident_id']}").json()
    assert inc["location"]["commune"] == "Xã Hòa Thịnh"
    assert inc["location"]["resolution"] == "thon_to"
    assert "Phú Yên" in inc["location"]["old_admin"]
    assert "0900000777" not in client.get(f"/api/incidents/{r.json()['incident_id']}").text
    received = [e for e in client.get("/api/ledger").json() if e["action"] == "MSG:RECEIVED"]
    assert received[-1]["payload"]["has_address"] is True
    assert "has_address" not in received[0]["payload"]  # tin không có ô địa chỉ: nhật ký như cũ
    assert client.post("/api/messages", json={"text": text, "address": "x" * 201}).status_code == 422


def test_key_never_in_any_geo_or_meta_response(online):
    iid = online.post("/api/messages", json={"text": MSG_PII}).json()["incident_id"]
    r = online.post(f"/api/incidents/{iid}/location-candidates", headers=TRUC)
    assert r.status_code == 200
    assert FAKE_KEY not in r.text
    urls = [
        "/health",
        "/api/meta",
        "/api/geo/status",
        "/api/geo/suggest?q=my%20xuan%20hoa%20thinh&live=true",
        "/api/geo/place?ref=goong:pid-thon-my-xuan",
        f"/api/incidents/{iid}",
        "/api/ledger",
        "/openapi.json",
    ]
    for url in urls:
        r = online.get(url, headers=TRUC)
        assert r.status_code == 200, url
        assert FAKE_KEY not in r.text, url


# ------------------------------------------------------------------ hồi quy sau phản biện
def test_live_goong_needs_an_operator_identity(online, fake):
    """Người không có danh tính (cổng công khai) không làm tốn lượt Goong, không đẩy dữ liệu ra ngoài."""
    r = online.get("/api/geo/suggest", params={"q": "hoa thinh tay hoa", "live": "true"})
    assert r.status_code == 200
    body = r.json()
    assert body["live_used"] is False
    assert body["items"]  # vẫn có gợi ý cục bộ
    assert "bàn trực" in body["note_vi"]
    place = online.get("/api/geo/place", params={"ref": "goong:pid-thon-my-xuan"})
    assert place.status_code == 503
    assert "bàn trực" in place.json()["detail"]
    assert online.get("/api/geo/place", params={"ref": "local:22276"}).status_code == 200
    assert fake.requests == []
    bad_role = online.get(
        "/api/geo/suggest", params={"q": "hoa thinh", "live": "true"}, headers={**TRUC, "X-Actor-Role": "x"}
    )
    assert bad_role.status_code == 400


def test_coordinates_typed_into_search_never_leave(online, fake):
    for q in ["12.8896, 109.257", "12,8896 109,257", "8X2V+QH"]:
        body = online.get("/api/geo/suggest", params={"q": q, "live": "true"}, headers=TRUC).json()
        assert body["live_used"] is False
        assert "POL-007" in (body["note_vi"] or "")
    assert fake.requests == []
    chan = [e for e in online.app.state.center.ledger if e.action == "POLICY:CHAN"]
    assert chan == []  # gõ phím trong ô tìm không ghi nhật ký (chỉ đếm trong metrics)
    assert online.get("/api/geo/status").json()["metrics"]["blocked_policy"] == 3


@pytest.mark.parametrize("ref", ["goong:a.b.c.d", "goong:x/y/zzzz", "goong:%%%%%%"])
def test_malformed_place_refs_are_404_and_keep_goong_available(online, fake, ref):
    for _ in range(3):
        r = online.get("/api/geo/place", params={"ref": ref}, headers=TRUC)
        assert r.status_code == 404
    st = online.get("/api/geo/status").json()
    assert st["active"] is True
    assert st["breaker_open_until"] is None
    assert st["calls_today"] == 0
    assert fake.requests == []
