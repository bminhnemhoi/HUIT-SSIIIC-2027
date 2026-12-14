"""F12 (bàn trực xã), phần máy chủ GĐ0: thứ tự hàng đợi, bộ đếm tin vào, bảng bằng chứng của chi tiết sự vụ."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from cuunan.api import main as api
from cuunan.domain.enums import LocationResolution, Priority
from cuunan.domain.models import Incident, Location, TriageDecision
from tests.conftest import T0
from tests.test_center_flow import MSG_A, MSG_B

# Tin không dấu, có SĐT và tên cũ của xã (Hòa Thịnh, Tây Hòa, Phú Yên)
MSG_PHONE = (
    "Cuu voi nuoc len toi mai roi, nha o thon My Xuan xa Hoa Thinh huyen Tay Hoa Phu Yen, "
    "co ba 85 tuoi nam liet. SDT 0900000123"
)
BABY = "cứu với nước lên nhanh quá có em bé 2 tháng"


@pytest.fixture
def client(settings, monkeypatch):
    monkeypatch.setattr(api, "get_settings", lambda: settings)
    with TestClient(api.app) as c:
        yield c


def _incident(
    cat: Priority | None, urgency: float = 50, credibility: float = 0.5, name: str = "x"
) -> Incident:
    inc = Incident(
        report_ids=[f"m-{name}"],
        location=Location(lat=12.89, lon=109.25, resolution=LocationResolution.TOA_DO, confidence=0.9),
        first_reported_at=T0,
        last_update_at=T0,
        credibility=credibility,
        ticket_code=name.upper(),
    )
    if cat is not None:
        inc.triage = TriageDecision(
            incident_id=inc.incident_id,
            urgency=urgency,
            credibility=credibility,
            actionability=0.6,
            criteria={},
            category=cat,
            abstained=cat == Priority.CHO_NGUOI_DUYET,
            rule_hits=["R_TINH_MANG_X"] if cat == Priority.P1 else [],
            rationale_vi="x",
            evidence_ids=["e"],
            ruleset_version="r",
            model_version="m",
        )
    return inc


# ------------------------------------------------------------------ T011: thứ tự hàng đợi (khóa hành vi)
def test_queue_order_priority_then_urgency(center):
    rows = [
        _incident(None, name="unrated"),
        _incident(Priority.P3, 90, name="p3"),
        _incident(Priority.P2, 40, name="p2-low"),
        _incident(Priority.P2, 70, name="p2-high"),
        _incident(Priority.CHO_NGUOI_DUYET, 30, name="review"),
        _incident(Priority.P1, 20, name="p1-low"),
        _incident(Priority.P1, 80, name="p1-high"),
    ]
    for r in rows:
        center.store.incidents[r.incident_id] = r
    order = [q["ticket_code"] for q in center.queue()]
    assert order == ["P1-HIGH", "P1-LOW", "REVIEW", "P2-HIGH", "P2-LOW", "P3", "UNRATED"]


def test_low_credibility_p1_stays_above_p2(center):
    p2 = _incident(Priority.P2, 95, credibility=0.9, name="p2")
    p1 = _incident(Priority.P1, 10, credibility=0.2, name="p1")
    for r in (p2, p1):
        center.store.incidents[r.incident_id] = r
    assert [q["ticket_code"] for q in center.queue()] == ["P1", "P2"]


# ------------------------------------------------------------------ T013: /health đếm tin vào
def test_health_counts_messages_and_incidents(client):
    for text in (MSG_A, MSG_B, BABY):
        assert client.post("/api/messages", json={"text": text, "channel": "zalo"}).status_code == 201
    h = client.get("/health").json()
    assert h["messages"] == 3
    assert h["incidents"] == 2


def test_health_messages_starts_at_zero(client):
    assert client.get("/health").json()["messages"] == 0


# ------------------------------------------------------------------ T024: bảng bằng chứng
def _post(client, text: str = MSG_PHONE) -> str:
    r = client.post("/api/messages", json={"text": text, "channel": "zalo"})
    assert r.status_code == 201
    return r.json()["incident_id"]


def test_detail_has_masked_original_text(client):
    iid = _post(client)
    d = client.get(f"/api/incidents/{iid}")
    assert "0900000123" not in d.text
    reqs = d.json()["requests"]
    assert reqs
    for r in reqs:
        assert "[SĐT]" in r["text"]
        assert "Hoa Thinh" in r["text"]  # tên cũ người dân dùng còn nguyên để hiện ở bảng bằng chứng
        assert "0900000123" not in r["text"]


def test_detail_text_stays_masked_even_if_the_store_holds_a_raw_phone(client):
    """Lớp phòng thủ thứ hai: kho tin lỡ chứa số thô thì chi tiết vẫn che."""
    iid = _post(client)
    center = api.app.state.center
    for m in center.store.messages.values():
        object.__setattr__(m, "text", m.text.replace("[SĐT]", "0900000123"))
        assert "0900000123" in m.text
    d = client.get(f"/api/incidents/{iid}")
    assert "0900000123" not in d.text
    assert "[SĐT]" in d.json()["requests"][0]["text"]


def test_detail_marks_cited_evidence(client):
    iid = _post(client)
    d = client.get(f"/api/incidents/{iid}").json()
    center = api.app.state.center
    t = center.incident(iid).triage
    assert t is not None
    assert d["evidence_ids"] == t.evidence_ids
    assert d["evidence_ids"]
    assert d["ruleset_version"] == t.ruleset_version
    assert d["model_version"] == t.model_version


def test_detail_text_missing_from_store_is_empty(client):
    iid = _post(client)
    api.app.state.center.store.messages.clear()
    d = client.get(f"/api/incidents/{iid}").json()
    assert all(r["text"] == "" for r in d["requests"])


def test_list_and_stream_rows_have_no_message_text(client):
    _post(client)
    rows = client.get("/api/incidents").json()
    assert rows
    assert all("requests" not in r and "evidence_ids" not in r for r in rows)
    assert "Hoa Thinh" not in client.get("/api/incidents").text
    center = api.app.state.center
    emitted = [e.data for e in center.store.events_since(0)]  # sự kiện đẩy cũng không mang văn bản tin
    assert emitted
    assert all("Hoa Thinh" not in str(d) for d in emitted)


def test_detail_without_triage_has_null_decision_fields(center):
    inc = _incident(None, name="raw")
    center.store.incidents[inc.incident_id] = inc
    from cuunan.service.console_detail import enrich_detail
    from cuunan.service.views import incident_view

    d = enrich_detail(incident_view(inc, detail=True), inc, center.store.messages)
    assert d["evidence_ids"] == []
    assert d["ruleset_version"] is None
    assert d["model_version"] is None


# ------------------------------------------------------------------ F12 T029: bán kính không chắc chắn trên bàn trực
def test_console_location_uses_f08_uncertainty(client):
    """Chi tiết sự vụ trả đúng bán kính của F08: tâm xã ≥ 3000 m, ghim ≤ 100 m, không địa chỉ thì None.

    Bàn trực hiển thị ``uncertainty_m`` của sự vụ, không tự tính lại: tâm xã là cỡ cả xã (hợp đồng C2 ≥ 3 km), còn
    vị trí người trực ghim là một điểm thật (≤ 100 m). Tin không có địa chỉ nào thì không có bán kính.
    """
    center = api.app.state.center

    commune = _post(client, MSG_A)  # chỉ có tên xã: vị trí giải về tâm xã
    loc = client.get(f"/api/incidents/{commune}").json()["location"]
    assert loc["uncertainty_m"] >= 3000
    assert loc["uncertainty_m"] == center.incident(commune).location.uncertainty_m

    pin = {"lat": 12.8896, "lon": 109.257}  # cùng tọa độ mẫu của test_api.py
    headers = {"X-Actor-Id": "truc-b", "X-Actor-Role": "truc_xa"}
    pinned = client.post(f"/api/incidents/{commune}/location", json=pin, headers=headers)
    assert pinned.status_code == 200
    assert pinned.json()["location"]["uncertainty_m"] <= 100
    assert pinned.json()["location"]["uncertainty_m"] == center.incident(commune).location.uncertainty_m

    unknown = _post(client, BABY)  # không có địa chỉ nào
    assert client.get(f"/api/incidents/{unknown}").json()["location"]["uncertainty_m"] is None


# ------------------------------------------------------------------ F12 T030: bằng chứng ngập tổng hợp nói rõ là tổng hợp
def test_synthetic_flood_evidence_says_synthetic(client):
    """Vùng ngập của bản demo hiện đúng một bằng chứng, ghi rõ "dữ liệu tổng hợp" và không cộng vào điểm tin cậy C."""
    from cuunan.fusion.evidence import credibility

    iid = _post(client, MSG_A)  # MSG_A nằm trong vùng ngập tổng hợp của conftest
    evidence = client.get(f"/api/incidents/{iid}").json()["evidence"]
    zones = [e for e in evidence if e["type"] == "vung_ngap"]
    assert len(zones) == 1
    zone = zones[0]
    assert zone["illustrative"] is True
    assert "dữ liệu tổng hợp" in zone["source"]

    inc = api.app.state.center.incident(iid)
    without = inc.model_copy(update={"evidence": [e for e in inc.evidence if not e.illustrative]})
    assert credibility(inc)[0] == credibility(without)[0]
