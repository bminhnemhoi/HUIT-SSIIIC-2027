"""F36, bản cắt gọn (contracts/console-api.md mục 1): các điểm mà màn hình gọi."""

from __future__ import annotations

from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from cuunan.api import main as api
from tests.interop.conftest import THEFT

CHI_HUY = {"X-Actor-Id": "chi-huy-a", "X-Actor-Role": "chi_huy"}
TRUC = {"X-Actor-Id": "truc-b", "X-Actor-Role": "truc_xa"}
DOI = {"X-Actor-Id": "doi-c", "X-Actor-Role": "doi_truong"}
QUAN_TRI = {"X-Actor-Id": "quan-tri-d", "X-Actor-Role": "quan_tri"}
FIELDS = [
    "incident_id",
    "security_kind",
    "priority",
    "people_count",
    "location",
    "commune_name",
    "first_report_at",
]


@pytest.fixture
def client(settings, monkeypatch) -> Iterator[TestClient]:
    monkeypatch.setattr(api, "get_settings", lambda: settings)
    with TestClient(api.app) as c:
        yield c


@pytest.fixture
def ask(client, report) -> dict:
    return {"incident_id": report(api.app.state.center, THEFT), "kind": "trom_cuop"}


def test_whole_flow_over_http(client, ask):
    targets = client.get("/api/interop/handoff-targets", headers=TRUC).json()
    assert targets["simulated"] is True
    assert targets["field_names"] == FIELDS
    assert {k["code"]: (k["can_send"], k["call"]) for k in targets["kinds"]} == {
        "trom_cuop": (True, "113"),
        "gay_roi": (True, "113"),
        "danh_nhau": (True, "113"),
        "mat_tich_nghi_bi_hai": (True, "113"),
        "chay": (False, "114"),
        "sap_nha": (False, "114"),
        "cap_cuu_y_te": (False, "115"),
    }
    seen = client.post("/api/interop/handoffs/preview", json=ask, headers=TRUC).json()
    assert (seen["can_send"], seen["simulated"], list(seen["body"])) == (True, True, FIELDS)

    r = client.post("/api/interop/handoffs", json=ask, headers=TRUC)
    assert r.status_code == 202
    card = r.json()
    assert (card["state"], card["simulated"], card["body"]) == ("cho_duyet", True, seen["body"])
    assert client.post("/api/interop/handoffs", json=ask, headers=TRUC).status_code == 200  # đã có thẻ đó
    assert client.get("/api/interop/desk", headers=TRUC).json()["received"] == []

    decision = f"/api/policy/pending/{card['action_id']}/decision"
    denied = client.post(decision, json={"approve": True, "note": "tự duyệt"}, headers=TRUC)
    assert denied.status_code == 403
    assert client.get("/api/interop/desk", headers=TRUC).json()["received"] == []

    done = client.post(decision, json={"approve": True, "note": "đã gọi 113"}, headers=CHI_HUY)
    assert done.status_code == 200
    assert done.json()["result"] == {
        "handoff_id": card["handoff_id"],
        "partner_id": "tong_dai_113",
        "simulated": True,
    }
    sent = client.get(f"/api/interop/handoffs/{card['handoff_id']}", headers=TRUC).json()
    assert (sent["state"], sent["acceptance_code"]) == ("da_gui", "MP-113-000001")  # gửi ngay, không đợi tick
    assert client.get("/api/interop/handoffs", params=ask | {"kind": ""}, headers=TRUC).json() == [sent]
    desk = client.get("/api/interop/desk", headers=TRUC).json()
    assert desk["simulated"] is True
    assert desk["received"][0]["simulated"] is True
    assert desk["received"][0]["body"] == seen["body"]
    assert (
        client.post(decision, json={"approve": True, "note": "bấm lại"}, headers=CHI_HUY).status_code == 409
    )


def test_waiting_card_shows_the_approver_what_will_be_sent(client, ask):
    """Người chỉ huy đọc đủ bảy dòng của thẻ ngay ở hàng chờ duyệt, như với tin gửi dân; nhật ký và nội dung của hành động
    vẫn không chép thẻ. Vai không xem được thẻ 113 thì ở đây cũng không thấy nội dung."""
    card = client.post("/api/interop/handoffs", json=ask, headers=TRUC).json()

    def body_for(headers) -> str | None:
        (item,) = client.get("/api/policy/pending", headers=headers).json()
        assert item["action"] == "GUI_DOI_TAC"
        return item["body_vi"]

    lines = [f"{f['label_vi']}: {f['value_vi']}" for f in card["fields"]]
    assert len(lines) == 7
    assert body_for(CHI_HUY) == body_for(TRUC) == "\n".join(lines)
    assert body_for(QUAN_TRI) is None
    (stored,) = api.app.state.center.store.pending.values()
    assert "body_vi" not in stored.action.payload


def test_refusals_carry_the_number_to_call(client, ask):
    r = client.post("/api/interop/handoffs", json=ask | {"kind": "sap_nha"}, headers=TRUC)
    assert (r.status_code, r.json()["call"]) == (409, "114")
    assert "gọi 114" in r.json()["message_vi"]
    r = client.post("/api/interop/handoffs", json=ask | {"kind": "cap_cuu_y_te"}, headers=TRUC)
    assert (r.status_code, r.json()["call"]) == (409, "115")


def test_real_mode_is_refused(client, ask):
    r = client.post("/api/interop/handoffs", json=ask | {"adapter": "real"}, headers=CHI_HUY)
    assert r.status_code == 403
    assert r.json()["reason_codes"] == ["PARTNER_REAL_DESK_REFUSED"]
    assert "Chưa có kết nối thật tới 113" in r.json()["detail"]


def test_caller_cannot_slip_a_field_in(client, ask):
    for extra in ({"contact_phone": "0900000123"}, {"note": "gọi anh Tuấn"}, {"approver_id": "chi-huy-a"}):
        r = client.post("/api/interop/handoffs", json=ask | extra, headers=TRUC)
        assert r.status_code == 422
        assert "0900000123" not in r.text


@pytest.mark.parametrize(
    ("method", "path"),
    [
        ("GET", "/api/interop/handoff-targets"),
        ("GET", "/api/interop/handoffs"),
        ("GET", "/api/interop/handoffs/hf-1"),
        ("GET", "/api/interop/desk"),
        ("POST", "/api/interop/handoffs/preview"),
        ("POST", "/api/interop/handoffs"),
        ("PUT", "/api/interop/desk"),
    ],
)
def test_needs_an_identity_and_a_desk_role(client, ask, method, path):
    body = {"mode": "mat_ket_noi"} if method == "PUT" else ask if method == "POST" else None
    assert client.request(method, path, json=body).status_code == 401
    assert client.request(method, path, json=body, headers=DOI).status_code == 403


def test_outage_drill_over_http(client, ask):
    assert client.put("/api/interop/desk", json={"mode": "mat_ket_noi"}, headers=TRUC).status_code == 403
    r = client.put("/api/interop/desk", json={"mode": "mat_ket_noi"}, headers=CHI_HUY)
    assert (r.status_code, r.json()["mode"], r.json()["simulated"]) == (200, "mat_ket_noi", True)
    card = client.post("/api/interop/handoffs", json=ask, headers=TRUC).json()
    decision = f"/api/policy/pending/{card['action_id']}/decision"
    assert client.post(decision, json={"approve": True, "note": "duyệt"}, headers=CHI_HUY).status_code == 200
    view = client.get(f"/api/interop/handoffs/{card['handoff_id']}", headers=TRUC).json()
    assert view["state"] == "dang_gui"
    assert view["call_hint_vi"].startswith("Chưa gửi được, hãy gọi 113")


def test_unknown_ids_are_404(client, ask):
    lost = ask | {"incident_id": "inc-khong-co"}
    assert client.post("/api/interop/handoffs/preview", json=lost, headers=TRUC).status_code == 404
    assert client.post("/api/interop/handoffs", json=lost, headers=TRUC).status_code == 404
    assert client.get("/api/interop/handoffs/hf-khong-co", headers=TRUC).status_code == 404
