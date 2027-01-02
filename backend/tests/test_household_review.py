"""F12 US5 — hàng rà soát hộ chưa rõ tình trạng và ô độ phủ (AC-F12-18, AC-F12-19; ``specs/012-operator-console``).

Tên kiểu dữ liệu theo F38 (``specs/038-silent-households/data-model.md``): ``Household``, ``HouseholdState``,
``HouseholdStatus``, ``StatusSource``, ``ReviewRow``, ``Coverage``. Vùng ngập của đồ gá kiểm thử là hình chữ nhật
vĩ 12.86–12.92, kinh 109.22–109.30; điểm IN nằm trong, điểm OUT nằm ngoài.
"""

from __future__ import annotations

import json
from collections.abc import Iterator
from datetime import timedelta
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from cuunan.api import main as api
from cuunan.domain.enums import ActorKind, Role
from cuunan.domain.households import (
    Household,
    HouseholdState,
    HouseholdStatus,
    StatusSource,
)
from cuunan.domain.state_machine import Actor
from cuunan.nlp.normalize import PHONE
from cuunan.service import households as households_module
from cuunan.service.households import SAFE_STAY_VALID_FOR, HouseholdService
from tests.conftest import T0
from tests.test_api import CHI_HUY, DOI, QUAN_TRI, TRUC

IN = (12.89, 109.26)
OUT = (13.20, 109.50)
NHAN_VIEN = Actor(ActorKind.HUMAN, "truc-xa-b", Role.TRUC_XA)
S = HouseholdState


def hh(hid: str, at: tuple[float, float] = IN, **kw) -> Household:
    base = {
        "household_id": hid,
        "commune_code": "22276",
        "thon": "Thôn 1",
        "lat": at[0],
        "lon": at[1],
        "location_resolution": "nha",
        "members": 3,
    }
    return Household.model_validate({**base, **kw})


def load(center, *households: Household) -> HouseholdService:
    center.households.load(list(households))
    return center.households


def ids(rows) -> list[str]:
    return [r.household_id for r in rows]


# ------------------------------------------------------------------ hợp đồng dữ liệu
def test_status_requires_expiry_only_for_safe_stay():
    common = {"event_id": "e1", "household_id": "H1", "source": "dan_tra_loi", "actor_id": "x", "at": T0}
    with pytest.raises(ValidationError, match="expires_at"):
        HouseholdStatus.model_validate({**common, "state": "o_lai_an_toan"})
    with pytest.raises(ValidationError, match="expires_at"):
        HouseholdStatus.model_validate({**common, "state": "da_so_tan", "expires_at": T0})
    ok = HouseholdStatus.model_validate(
        {**common, "state": "o_lai_an_toan", "expires_at": T0 + SAFE_STAY_VALID_FOR}
    )
    assert ok.state == S.O_LAI_AN_TOAN


def test_status_needs_an_incident_when_support_is_needed():
    common = {"event_id": "e1", "household_id": "H1", "source": "can_bo", "actor_id": "x", "at": T0}
    with pytest.raises(ValidationError, match="incident_id"):
        HouseholdStatus.model_validate({**common, "state": "can_ho_tro"})


def test_household_rejects_phone_numbers_and_unknown_fields():
    with pytest.raises(ValidationError):
        hh("H1", contact_ref="0900000123")  # khóa liên lạc không được là số thô
    with pytest.raises(ValidationError):
        hh("H1", thon="Thôn 2 gọi 0900000123")
    with pytest.raises(ValidationError):
        hh("H1", ho_ten="Nguyễn Văn A")  # không có chỗ cho họ tên
    with pytest.raises(ValidationError, match="lat"):
        Household.model_validate(
            {
                "household_id": "H1",
                "commune_code": "1",
                "thon": "T",
                "lat": 12.9,
                "location_resolution": "thon",
                "members": 1,
            }
        )


# ------------------------------------------------------------------ AC-F12-18: thứ tự A, B, C, D
def test_review_queue_order_vulnerable_first(center, clock):
    a = hh("A", cannot_self_move=True, last_contact_at=T0 - timedelta(minutes=30))
    b = hh("B", lives_alone=True, last_contact_at=T0 - timedelta(hours=2))
    c = hh("C", single_storey=True, last_contact_at=T0 - timedelta(hours=1))
    d = hh("D", last_contact_at=T0 - timedelta(hours=9))  # im lặng lâu nhất nhưng không có cờ nào
    svc = load(center, d, c, b, a)  # nạp lộn xộn
    assert ids(svc.review_queue()) == ["A", "B", "C", "D"]


def test_review_queue_breaks_ties_by_silence_then_id(center):
    svc = load(
        center,
        hh("H3", cannot_self_move=True, last_contact_at=T0 - timedelta(hours=1)),
        hh("H2", cannot_self_move=True, last_contact_at=T0 - timedelta(hours=5)),
        hh("H1", cannot_self_move=True, last_contact_at=T0 - timedelta(hours=1)),
        hh("H0", cannot_self_move=True),  # chưa từng liên lạc được: im lặng nhất, đứng đầu
        hh("HX", cannot_self_move=True, lives_alone=True, last_contact_at=T0),  # nhiều cờ hơn thì xếp trước
    )
    assert ids(svc.review_queue()) == ["HX", "H0", "H2", "H1", "H3"]


def test_review_queue_only_holds_unknown_households_inside_the_flood_zone(center):
    svc = load(
        center,
        hh("IN-CHUA-RO", cannot_self_move=True),
        hh("IN-MAT", lives_alone=True),
        hh("IN-DA-ROI"),
        hh("IN-AN-TOAN"),
        hh("OUT-CHUA-RO", at=OUT, cannot_self_move=True),
    )
    svc.record_status("IN-MAT", S.MAT_LIEN_LAC, StatusSource.HET_HAN, "he-thong", T0)
    svc.record_status("IN-DA-ROI", S.DA_SO_TAN, StatusSource.DIEM_SO_TAN, "to-truong", T0)
    svc.record_status("IN-AN-TOAN", S.O_LAI_AN_TOAN, StatusSource.DAN_TRA_LOI, "nguoi-dan", T0)
    rows = svc.review_queue()
    assert ids(rows) == ["IN-CHUA-RO", "IN-MAT"]
    assert [r.state for r in rows] == ["chua_ro", "mat_lien_lac"]


def test_review_row_explains_itself_without_personal_data(center):
    svc = load(
        center,
        hh(
            "A",
            cannot_self_move=True,
            single_storey=True,
            contact_ref="ref-abc",
            last_contact_at=T0 - timedelta(hours=6, minutes=20),
        ),
        hh("B", lives_alone=True),
    )
    a, b = svc.review_queue()
    assert a.flags == ["Người không tự di chuyển được", "Nhà một tầng"]
    assert a.silent_minutes == 380
    assert a.reason_vi == "Người không tự di chuyển được · nhà một tầng · im lặng 6 giờ 20 phút"
    assert a.suggestion == "goi_xac_minh"  # có khóa liên lạc: gọi xác minh trước
    assert (b.suggestion, b.silent_minutes) == ("di_kiem_tra", None)
    assert b.reason_vi == "Người già sống một mình · chưa từng liên lạc được"
    dumped = json.dumps([r.model_dump(mode="json") for r in (a, b)], ensure_ascii=False)
    assert "ref-abc" not in dumped
    assert not PHONE.search(dumped)


# ------------------------------------------------------------------ không sinh sự vụ
def test_household_never_creates_incident(center, clock):
    svc = load(
        center,
        hh("A", cannot_self_move=True, lives_alone=True, single_storey=True),
        hh("B", lives_alone=True),
    )
    seq = center.store.last_seq
    svc.review_queue()
    svc.coverage()
    clock.advance(hours=48)
    center.tick()  # I4/I5 chạy; hộ im lặng cả hai ngày vẫn không thành sự vụ
    svc.review_queue()
    svc.request_check("A", NHAN_VIEN, "đề nghị cử người")
    assert center.store.incidents == {}
    assert center.store.msg_to_incident == {}
    assert center.store.plans == {}
    assert center.store.outbox == []
    assert center.store.last_seq == seq  # không sự kiện luồng nào, cũng không cảnh báo
    assert center.queue() == []


def test_household_module_has_no_path_to_incident_creation():
    assert not hasattr(households_module, "Incident")
    assert not hasattr(HouseholdService, "ingest")


# ------------------------------------------------------------------ AC-F12-19: hết hạn và độ phủ
def test_safe_status_expires_to_lost_contact(center, clock):
    svc = load(center, hh("H1", lives_alone=True))
    event = svc.record_status("H1", S.O_LAI_AN_TOAN, StatusSource.DAN_TRA_LOI, "nguoi-dan", T0)
    assert event.expires_at == T0 + SAFE_STAY_VALID_FOR == T0 + timedelta(hours=6)  # [Mục tiêu] 6 giờ
    assert svc.current_state("H1") == S.O_LAI_AN_TOAN
    assert svc.review_queue() == []
    clock.advance(hours=5, minutes=59)
    assert svc.current_state("H1") == S.O_LAI_AN_TOAN
    assert svc.review_queue() == []
    clock.advance(minutes=1)  # đúng hạn: hết hiệu lực
    assert svc.current_state("H1") == S.MAT_LIEN_LAC
    (row,) = svc.review_queue()
    assert (row.household_id, row.state) == ("H1", "mat_lien_lac")
    assert row.silent_minutes == 360  # im lặng tính từ lần liên lạc cuối (lúc báo an toàn)


def test_new_message_renews_the_safe_status(center, clock):
    svc = load(center, hh("H1"))
    svc.record_status("H1", S.O_LAI_AN_TOAN, StatusSource.DAN_TRA_LOI, "nguoi-dan", T0)
    clock.advance(hours=5)
    svc.record_status("H1", S.O_LAI_AN_TOAN, StatusSource.DAN_TRA_LOI, "nguoi-dan", clock())
    clock.advance(hours=5)  # quá 6 giờ kể từ lần đầu, chưa quá 6 giờ kể từ lần sau
    assert svc.current_state("H1") == S.O_LAI_AN_TOAN


def test_expiry_follows_the_system_clock_not_the_wall_clock(center, clock):
    """Phát lại: đồng hồ hệ thống là giờ kịch bản; hạn tính theo đó, không theo giờ máy."""
    svc = load(center, hh("H1"))
    svc.record_status("H1", S.O_LAI_AN_TOAN, StatusSource.DAN_TRA_LOI, "nguoi-dan", T0)
    center.set_clock(lambda: T0 + timedelta(hours=7))
    assert svc.current_state("H1") == S.MAT_LIEN_LAC
    center.set_clock(lambda: T0 + timedelta(hours=1))
    assert svc.current_state("H1") == S.O_LAI_AN_TOAN


def test_coverage_counts_known_over_flood_zone(center, clock):
    svc = load(
        center,
        hh("DA-SO-TAN"),
        hh("AN-TOAN"),
        hh("CAN-HO-TRO"),
        hh("DA-KIEM-TRA"),
        hh("CHUA-RO"),
        hh("MAT-LL"),
        hh("OUT", at=OUT),
    )
    svc.record_status("DA-SO-TAN", S.DA_SO_TAN, StatusSource.DIEM_SO_TAN, "to-truong", T0)
    svc.record_status("AN-TOAN", S.O_LAI_AN_TOAN, StatusSource.DAN_TRA_LOI, "nguoi-dan", T0)
    svc.record_status("CAN-HO-TRO", S.CAN_HO_TRO, StatusSource.CAN_BO, "truc-xa-b", T0, incident_id="inc-1")
    svc.record_status("DA-KIEM-TRA", S.DA_KIEM_TRA, StatusSource.DOI_DANH_DAU, "doi-1", T0)
    svc.record_status("MAT-LL", S.MAT_LIEN_LAC, StatusSource.HET_HAN, "he-thong", T0)
    svc.record_status("OUT", S.DA_SO_TAN, StatusSource.DIEM_SO_TAN, "to-truong", T0)  # ngoài vùng: không tính
    cov = svc.coverage()
    assert (cov.known, cov.in_flood, cov.ratio) == (4, 6, pytest.approx(4 / 6))
    assert cov.has_registry
    assert cov.flood_layer_version == center.flood.version
    clock.advance(hours=6)  # "an toàn" hết hạn: độ phủ giảm, không im lặng tính là an toàn
    assert svc.coverage().known == 3


def test_coverage_without_registry_or_flood_households_has_no_ratio(center):
    empty = center.households.coverage()
    assert (empty.known, empty.in_flood, empty.ratio, empty.has_registry) == (0, 0, None, False)
    load(center, hh("OUT", at=OUT))
    only_outside = center.households.coverage()
    assert (only_outside.in_flood, only_outside.ratio, only_outside.has_registry) == (0, None, True)


def test_recording_status_is_logged_without_personal_data(center):
    svc = load(center, hh("H1", contact_ref="ref-abc"))
    before = len(center.ledger)
    svc.record_status("H1", S.DA_SO_TAN, StatusSource.DIEM_SO_TAN, "to-truong", T0)
    (entry,) = list(center.ledger)[before:]
    assert entry.action == "HOUSEHOLD:STATUS"
    assert entry.payload["household_id"] == "H1"
    assert entry.payload["state"] == "da_so_tan"
    assert "ref-abc" not in json.dumps(entry.payload)
    assert center.ledger.verify()


def test_unknown_household_status_is_refused(center):
    with pytest.raises(KeyError):
        center.households.record_status("KHONG-CO", S.DA_SO_TAN, StatusSource.CAN_BO, "x", T0)


# ------------------------------------------------------------------ đề nghị cử người kiểm tra
def test_check_request_waits_for_the_commander_and_is_idempotent(center):
    svc = load(center, hh("A", cannot_self_move=True))
    before = len(center.ledger)
    req, created = svc.request_check("A", NHAN_VIEN, "gọi không được")
    assert created
    assert req.status == "CHO_CHI_HUY"
    assert req.decider_role == Role.CHI_HUY
    assert req.requested_by == "truc-xa-b"
    again, created2 = svc.request_check("A", NHAN_VIEN, "bấm lần nữa")
    assert not created2
    assert again.request_id == req.request_id
    added = list(center.ledger)[before:]
    assert [e.action for e in added] == ["HOUSEHOLD:KIEM_TRA_DE_NGHI"]
    assert added[0].payload["household_id"] == "A"
    (row,) = svc.review_queue()  # đề nghị không đưa hộ ra khỏi hàng rà soát
    assert row.open_check_request_id == req.request_id


def test_check_request_refuses_non_human_and_other_roles(center):
    from cuunan.auth.permissions import RoleDeniedError

    svc = load(center, hh("A"))
    for actor in (
        Actor(ActorKind.SYSTEM, "supervisor"),
        Actor(ActorKind.MODEL, "llm", Role.CHI_HUY),
        Actor(ActorKind.HUMAN, "doi-1", Role.DOI_TRUONG),
        Actor(ActorKind.HUMAN, "ql", Role.QUAN_TRI),
    ):
        with pytest.raises(RoleDeniedError):
            svc.request_check("A", actor, "")
    assert svc.pending_requests() == []


def test_check_request_for_an_unknown_household_is_not_found(center):
    from cuunan.service.center import NotFoundError

    with pytest.raises(NotFoundError):
        center.households.request_check("KHONG-CO", NHAN_VIEN, "")


def test_check_request_closes_once_the_household_is_known_and_can_be_asked_again(center, clock):
    """Đề nghị chỉ chờ khi hộ còn chưa rõ. Hộ báo an toàn thì đề nghị hết việc; sáu giờ sau mất liên lạc lại thì phải đề
    nghị được lần nữa, không nhận lại đề nghị cũ và im lặng."""
    svc = load(center, hh("A", cannot_self_move=True), hh("B"))
    first, _ = svc.request_check("A", NHAN_VIEN, "gọi không được")
    other, _ = svc.request_check("B", NHAN_VIEN, "")
    svc.record_status("A", S.MAT_LIEN_LAC, StatusSource.TO_TRUONG, "to-truong", clock.t)
    assert [r.request_id for r in svc.pending_requests()] == [
        first.request_id,
        other.request_id,
    ]  # vẫn chưa rõ
    svc.record_status("A", S.O_LAI_AN_TOAN, StatusSource.DAN_TRA_LOI, "nguoi-dan", clock.t)
    assert [r.request_id for r in svc.pending_requests()] == [other.request_id]
    clock.advance(hours=7)
    row = next(r for r in svc.review_queue() if r.household_id == "A")
    assert (row.state, row.open_check_request_id) == ("mat_lien_lac", None)
    second, created = svc.request_check("A", NHAN_VIEN, "lại không gọi được")
    assert created
    assert second.request_id != first.request_id


def test_closing_the_episode_closes_the_waiting_requests(center, commander):
    svc = load(center, hh("A"))
    svc.request_check("A", NHAN_VIEN, "")
    svc.close_episode(commander)
    assert svc.pending_requests() == []
    assert svc.request_check("A", NHAN_VIEN, "")[1] is True  # đợt mới: đề nghị mới


def test_check_request_is_refused_while_the_household_has_an_open_incident(center):
    """Đã có sự vụ mở cho hộ thì theo dõi ở sự vụ đó: đề nghị thêm chỉ nằm chờ mà không ai cần quyết."""
    svc = load(center, hh("A", cannot_self_move=True))
    iid, _ = center.create_check_incident("A", NHAN_VIEN)
    svc.write_status("A", S.MAT_LIEN_LAC, StatusSource.TO_TRUONG, NHAN_VIEN)
    before = len(center.ledger)
    with pytest.raises(ValueError, match=iid):
        svc.request_check("A", NHAN_VIEN, "")
    assert svc.pending_requests() == []
    assert len(center.ledger) == before


def test_check_request_is_refused_once_the_household_is_known(center):
    """Hộ vừa báo đã sơ tán trong lúc bàn trực bấm: không để lại đề nghị chờ mãi mà không ai cần quyết."""
    svc = load(center, hh("A"))
    svc.write_status("A", S.DA_SO_TAN, StatusSource.DIEM_SO_TAN, NHAN_VIEN)
    with pytest.raises(ValueError, match="đã rõ tình trạng"):
        svc.request_check("A", NHAN_VIEN, "")
    assert svc.pending_requests() == []


# ------------------------------------------------------------------ qua HTTP
@pytest.fixture
def client(settings, monkeypatch) -> Iterator[TestClient]:
    monkeypatch.setattr(api, "get_settings", lambda: settings)
    with TestClient(api.app) as c:
        yield c


def _load_over_http(client: TestClient) -> HouseholdService:
    svc = api.app.state.center.households
    now = api.app.state.center.now()
    svc.load(
        [
            hh("A", cannot_self_move=True, last_contact_at=now - timedelta(hours=1)),
            hh("B", lives_alone=True, last_contact_at=now - timedelta(hours=3)),
            hh("C", single_storey=True),
            hh("D", at=OUT, cannot_self_move=True),
        ]
    )
    svc.record_status("C", S.DA_SO_TAN, StatusSource.DIEM_SO_TAN, "to-truong", now)
    return svc


def test_review_endpoint_needs_identity_and_a_desk_role(client):
    _load_over_http(client)
    assert client.get("/api/households/review").status_code == 401
    for who in (DOI, QUAN_TRI):
        r = client.get("/api/households/review", headers=who)
        assert r.status_code == 403
        assert r.json()["op"] == "household.view"
    for who in (TRUC, CHI_HUY):
        assert client.get("/api/households/review", headers=who).status_code == 200


def test_review_endpoint_returns_sorted_rows_and_pages(client):
    _load_over_http(client)
    body = client.get("/api/households/review", headers=TRUC).json()
    assert [r["household_id"] for r in body["rows"]] == ["A", "B"]
    assert body["total"] == 2
    assert body["computed_at"]
    page = client.get("/api/households/review", params={"page": 2, "size": 1}, headers=TRUC).json()
    assert [r["household_id"] for r in page["rows"]] == ["B"]
    assert page["total"] == 2
    assert client.get("/api/households/review", params={"size": 0}, headers=TRUC).status_code == 422


def test_coverage_endpoint(client):
    _load_over_http(client)
    assert client.get("/api/households/coverage").status_code == 401
    body = client.get("/api/households/coverage", headers=CHI_HUY).json()
    assert (body["known"], body["in_flood"], body["has_registry"]) == (1, 3, True)
    assert body["ratio"] == pytest.approx(1 / 3)
    assert body["flood_layer_version"]
    assert body["computed_at"]


def test_check_request_endpoint(client):
    _load_over_http(client)
    url = "/api/households/A/check-request"
    assert client.post(url, json={}).status_code == 401
    denied = client.post(url, json={}, headers=DOI)
    assert denied.status_code == 403
    assert denied.json()["op"] == "household.check_request"
    r = client.post(url, json={"note": "gọi 2 lần không bắt máy"}, headers=TRUC)
    assert r.status_code == 200
    body = r.json()
    assert (body["status"], body["household_id"], body["created"]) == ("CHO_CHI_HUY", "A", True)
    assert body["requested_by"] == "truc-b"
    assert body["decider_role"] == "chi_huy"
    again = client.post(url, json={}, headers=CHI_HUY).json()
    assert (again["created"], again["request_id"]) == (False, body["request_id"])
    assert client.post("/api/households/KHONG-CO/check-request", json={}, headers=TRUC).status_code == 404
    assert client.get("/api/incidents").json() == []  # không sự vụ nào
    assert client.get("/api/outbox").json() == []
    rows = client.get("/api/households/review", headers=TRUC).json()["rows"]
    assert rows[0]["open_check_request_id"] == body["request_id"]


def test_commander_sees_waiting_requests_and_only_he_can_send_a_team(client):
    """T047, AC-F12-18: đề nghị chờ ``chi_huy``. Người chỉ huy thấy ai đề nghị và vì sao, mở sự vụ kiểm tra, rồi việc cử đội
    đi đúng luồng F14: vai trực xã duyệt thì POL-004 chặn, chỉ ``chi_huy`` duyệt được."""
    center = api.app.state.center
    svc = load(center, hh("B", lives_alone=True), hh("A", cannot_self_move=True, vulnerable=["nam_liet"]))
    svc.record_status("A", S.MAT_LIEN_LAC, StatusSource.TO_TRUONG, "to-truong", center.now())
    client.post("/api/households/B/check-request", json={}, headers=TRUC)
    note = "gọi 0900000321 không bắt máy"
    asked = client.post("/api/households/A/check-request", json={"note": note}, headers=TRUC).json()

    url = "/api/households/check-requests"
    assert client.get(url).status_code == 401
    assert client.get(url, headers=DOI).status_code == 403
    rows = client.get(url, headers=CHI_HUY).json()
    assert [r["household_id"] for r in rows] == ["A", "B"]  # thứ tự của hàng rà soát, không phải thứ tự bấm
    waiting = rows[0]
    assert waiting["request_id"] == asked["request_id"]
    assert (waiting["requested_by"], waiting["thon"], waiting["state"]) == (
        "truc-b",
        "Thôn 1",
        "mat_lien_lac",
    )
    assert waiting["reason_vi"].startswith("Người không tự di chuyển được")
    shown = [
        {k: v for k, v in r.items() if k != "request_id"} for r in rows
    ]  # mã ngẫu nhiên có thể toàn chữ số
    assert not PHONE.search(json.dumps(shown, ensure_ascii=False))  # số trong ghi chú đã che
    assert "không bắt máy" in waiting["note"]

    # Đề nghị chưa là gì với bộ điều động: không sự vụ, không lệnh nào
    assert center.store.incidents == {}
    assert client.post("/api/dispatch/propose", headers=TRUC).json()["assignments"] == []
    # Người chỉ huy mở sự vụ kiểm tra: đề nghị hết việc, sự vụ vào phương án nhưng chưa đội nào được giao
    iid = client.post("/api/households/A/check", json={}, headers=CHI_HUY).json()["incident_id"]
    assert [r["household_id"] for r in client.get(url, headers=CHI_HUY).json()] == ["B"]
    assert svc.current_state("A") == S.CAN_HO_TRO
    plan = client.post("/api/dispatch/propose", headers=TRUC).json()
    assert [a["incident_id"] for a in plan["assignments"]] == [iid]
    decide = f"/api/dispatch/{plan['plan_id']}/decision"
    blocked = client.post(decide, json={"approve": [iid]}, headers=TRUC)
    assert blocked.status_code == 403
    assert blocked.json()["reason_codes"] == ["DISPATCH_NOT_COMMANDER"]  # POL-004
    assert center.incident(iid).assigned_team_id is None
    assert client.post(decide, json={"approve": [iid]}, headers=CHI_HUY).status_code == 200
    assert center.incident(iid).state.value == "ASSIGNED"
    assert center.incident(iid).assigned_team_id


def test_check_request_note_is_bounded(client):
    _load_over_http(client)
    r = client.post("/api/households/A/check-request", json={"note": "x" * 500}, headers=TRUC)
    assert r.status_code == 422


# ------------------------------------------------------------------ nạp sổ hộ từ tệp kịch bản
def test_registry_loads_from_the_scenario_file(settings, clock):
    from cuunan.service import CommandCenter

    folder = settings.data_dir / "scenarios" / settings.scenario
    folder.mkdir(parents=True)
    (folder / "households.json").write_text(
        json.dumps(
            {
                "synthetic": True,
                "households": [json.loads(hh("A", cannot_self_move=True).model_dump_json())],
                "initial_status": [
                    {
                        "household_id": "A",
                        "state": "da_so_tan",
                        "source": "diem_so_tan",
                        "actor_id": "to-truong",
                        "at": T0.isoformat(),
                    }
                ],
            }
        ),
        encoding="utf-8",
    )
    center = CommandCenter(settings, use_configured_client=False, clock=clock)
    assert center.households.current_state("A") == S.DA_SO_TAN
    assert center.households.coverage().known == 1
    center.reset_demo(Actor(ActorKind.HUMAN, "chi-huy-a", Role.CHI_HUY))  # làm mới dữ liệu: sổ nạp lại từ tệp
    assert center.households.current_state("A") == S.DA_SO_TAN


def test_s1_synthetic_registry_loads_and_is_free_of_personal_data():
    from cuunan.config import REPO_ROOT
    from cuunan.service.households import load_registry_file

    path = REPO_ROOT / "data" / "scenarios" / "S1-dong-dak-lak-2025-11" / "households.json"
    households, statuses = load_registry_file(path)
    assert len(households) >= 100
    assert len({h.household_id for h in households}) == len(households)
    assert {s.household_id for s in statuses} <= {h.household_id for h in households}
    assert all(h.list_source == "tong_hop" for h in households)
    text = path.read_text(encoding="utf-8")
    assert not PHONE.search(text)
    assert "@" not in text
    assert json.loads(text)["synthetic"] is True
    assert any(h.cannot_self_move for h in households)
    assert any(h.lives_alone for h in households)


def test_s1_registry_drives_a_review_queue_on_the_real_flood_layer(tmp_path):
    from cuunan.config import REPO_ROOT, Settings
    from cuunan.service import CommandCenter

    s = Settings(data_dir=REPO_ROOT / "data", state_dir=tmp_path, llm_cache_path=tmp_path / "c.json")
    center = CommandCenter(s, use_configured_client=False)
    rows = center.households.review_queue()
    cov = center.households.coverage()
    assert rows
    assert cov.in_flood >= len(rows) > 0
    assert cov.has_registry
    assert Path(s.data_dir).exists()
    flags = [(r.flags != [], r.silent_minutes) for r in rows]
    assert flags[0][0], "hộ có cờ yếu thế đứng đầu hàng rà soát"
