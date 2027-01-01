"""Kênh phản ánh của người có dữ liệu bị xử lý (F28 T073), theo ``specs/028-transparency-pack/contracts/kenh-phan-anh.md``.

Căn cứ: Luật 91/2025/QH15 Điều 19 khoản 2 điểm d (cơ chế tiếp nhận phản ánh), Điều 10 khoản 1 và Điều 14 khoản 2
(không áp dụng hạn chế, xóa khi xử lý theo Điều 19); NĐ 356/2025/NĐ-CP Điều 5 (thời hạn, nguồn thứ cấp).
Số điện thoại trong tệp là số tổng hợp dạng 0900000xxx.
"""

from __future__ import annotations

from datetime import datetime, timedelta

import pytest
from fastapi.testclient import TestClient

from cuunan.api import main as api
from cuunan.comms import templates
from cuunan.comms.data_requests import DONE_DAYS, DataRequestReceipt, add_working_days, is_data_request
from cuunan.domain.enums import (
    ActorKind,
    Channel,
    DataRequestKind,
    DataRequestOutcome,
    DataRequestState,
    Role,
)
from cuunan.domain.state_machine import Actor
from cuunan.intake.models import IntakeReceipt
from tests.conftest import TZ
from tests.test_api import CHI_HUY, QUAN_TRI, TRUC
from tests.test_restart_resume import durable, kill

PHONE = "0900000123"
COMPLAINT = f"PHẢN ÁNH: tôi muốn biết hệ thống giữ số {PHONE} của tôi để làm gì và giữ bao lâu"
DANGER = "PHAN ANH nha toi nuoc dang len, ong ba bi ket tren mai, chua ai toi"


@pytest.fixture
def admin() -> Actor:
    return Actor(ActorKind.HUMAN, "quan-tri-d", Role.QUAN_TRI)


def _dsr(center, action: str | None = None):
    return [
        e for e in center.ledger if e.action.startswith("DSR:") and (action is None or e.action == action)
    ]


def _complain(center, text: str = COMPLAINT, channel: Channel = Channel.ZALO, **kw) -> DataRequestReceipt:
    receipt = center.accept(text, channel, phone=PHONE, **kw)
    assert isinstance(receipt, DataRequestReceipt)
    return receipt


# ------------------------------------------------------------------ mục 1: nhận diện
@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("PHẢN ÁNH: số của tôi bị lưu sai", True),
        ("Phan anh: so cua toi bi luu sai", True),
        ("   phan anh ABC234 sai ten", True),
        ("phan anh", True),
        ("phan anhxyz gi do", False),
        ("toi muon phan anh viec luu so", False),
        ("", False),
    ],
)
def test_keyword_is_recognised_only_at_the_start(text, expected):
    assert is_data_request(text) is expected


def test_complaint_becomes_a_data_request_not_a_rescue_message(center):
    receipt = _complain(center)
    assert list(center.store.data_requests) == [receipt.request_id]
    assert not center.store.messages  # không thành tin cứu nạn
    assert len(center.intake_queue) == 0
    req = center.store.data_requests[receipt.request_id]
    assert req.state == DataRequestState.MOI
    assert req.ticket_code == receipt.ticket_code
    assert req.channel == Channel.ZALO
    assert PHONE not in req.text
    assert req.contact_ref is not None
    assert PHONE not in req.contact_ref
    assert center.vault.reveal(req.contact_ref) == PHONE
    assert req.kind is None
    assert req.done_due_at is None


def test_message_with_any_hazard_stays_on_the_rescue_path(center):
    """Tin có mối nguy theo bộ quy tắc không bị giữ ở hàng phản ánh, dù bắt đầu bằng "phan anh"."""
    receipt = center.accept(DANGER, Channel.ZALO, phone=PHONE)
    assert isinstance(receipt, IntakeReceipt)
    assert not center.store.data_requests
    assert len(center.store.messages) == 1


@pytest.mark.parametrize(
    "text",
    [
        "PHAN ANH cuu voi",
        "Phản ánh: chưa ai đến cứu nhà tôi",
        "phan anh mat lien lac voi me toi tu toi qua",
        "phan anh me toi 80 tuoi o mot minh",
        "Phản ánh: đội chưa tới, nhà tôi nguy hiểm lắm",
        "phan anh giup toi voi",
        "phan anh ong toi bi benh can cap cuu",
    ],
)
def test_rescue_words_keep_a_complaint_on_the_rescue_path(center, text):
    """Người dân hay dùng chữ "phản ánh" để báo chậm cứu hộ; bộ quy tắc gán mối nguy "khác" cho nhiều tin như vậy, nên
    từ ngữ kêu cứu hay nhóm dễ tổn thương cũng giữ tin ở luồng cứu nạn (contracts/kenh-phan-anh.md mục 1)."""
    assert is_data_request(text)
    receipt = center.accept(text, Channel.ZALO, phone=PHONE)
    assert isinstance(receipt, IntakeReceipt)
    assert not center.store.data_requests


def test_only_live_channels_are_routed(center):
    receipt = center.accept(COMPLAINT, Channel.HOTLINE, phone=PHONE)
    assert isinstance(receipt, IntakeReceipt)
    assert not center.store.data_requests


def test_web_complaint_without_phone_is_still_a_request(center):
    receipt = center.accept("phan anh: trang web hien sai ten xa cua toi", Channel.WEB)
    assert isinstance(receipt, DataRequestReceipt)
    assert center.store.data_requests[receipt.request_id].contact_ref is None


def test_related_ticket_only_when_the_ticket_exists(center):
    rescue = center.accept("Nha toi o thon 3 bi ngap, can ho tro luong thuc", Channel.ZALO, phone=PHONE)
    assert isinstance(rescue, IntakeReceipt)
    known = _complain(center, f"phan anh ma {rescue.ticket_code} ghi sai dia chi nha toi")
    unknown = _complain(center, "phan anh ma WXYZ23 ghi sai dia chi nha toi")
    assert center.store.data_requests[known.request_id].related_ticket == rescue.ticket_code
    assert center.store.data_requests[unknown.request_id].related_ticket is None


def test_resend_with_the_same_key_returns_the_first_receipt(center):
    first = _complain(center, idempotency_key="zalo:upd-0001")
    again = _complain(center, idempotency_key="zalo:upd-0001")
    assert again == first
    assert len(center.store.data_requests) == 1
    assert len(_dsr(center, "DSR:RECEIVED")) == 1


def test_edited_resend_with_the_same_key_is_not_swallowed(center):
    """Trả lời lần đầu bị rớt, người dân sửa lại rồi gửi: cùng khóa mà khác chữ hay khác số thì là phản ánh mới, như
    luồng tin cứu nạn. Trả biên nhận cũ thì họ thấy "đã nhận" mà xã không bao giờ đọc được bản sửa."""
    see = center.accept("Phản ánh: tôi muốn xem dữ liệu", Channel.WEB, idempotency_key="http:khoa-1")
    delete = center.accept("Phản ánh: tôi muốn xóa dữ liệu", Channel.WEB, idempotency_key="http:khoa-1")
    with_phone = center.accept(
        "Phản ánh: tôi muốn xóa dữ liệu", Channel.WEB, phone=PHONE, idempotency_key="http:khoa-1"
    )
    assert len({see.request_id, delete.request_id, with_phone.request_id}) == 3
    saved = center.store.data_requests
    assert saved[delete.request_id].text == "Phản ánh: tôi muốn xóa dữ liệu"
    assert saved[with_phone.request_id].contact_ref is not None
    again = center.accept("Phản ánh: tôi muốn xem dữ liệu", Channel.WEB, idempotency_key="http:khoa-1")
    assert again == see  # gửi lại y nguyên thì vẫn là đúng phản ánh đó
    assert len(saved) == 3


# ------------------------------------------------------------------ mục 2: biên nhận, hạn phản hồi, tin xác nhận
def test_reply_due_skips_the_weekend():
    friday = datetime(2026, 12, 25, 10, 0, tzinfo=TZ)
    assert friday.weekday() == 4
    assert add_working_days(friday, 2) == datetime(2026, 12, 29, 10, 0, tzinfo=TZ)
    saturday = datetime(2026, 12, 26, 9, 30, tzinfo=TZ)
    assert add_working_days(saturday, 2) == datetime(2026, 12, 29, 9, 30, tzinfo=TZ)
    wednesday = datetime(2026, 12, 23, 8, 0, tzinfo=TZ)
    assert add_working_days(wednesday, 2) == datetime(2026, 12, 25, 8, 0, tzinfo=TZ)


def test_request_carries_its_reply_deadline(center, clock):
    receipt = _complain(center)
    req = center.store.data_requests[receipt.request_id]
    assert req.received_at == clock()
    assert req.reply_due_at == add_working_days(clock(), 2)


def test_ack_uses_the_complaint_wording_vai_a_approved(center):
    receipt = _complain(center)
    assert receipt.ack_template == "PHAN_ANH_DA_NHAN"
    assert receipt.ack_vi.startswith(f"Đã nhận phản ánh về dữ liệu cá nhân, mã {receipt.ticket_code}.")
    assert "Giữ mã này khi liên hệ lại." in receipt.ack_vi
    assert "qua số" not in receipt.ack_vi  # form web không bắt buộc số: không hứa gọi lại
    assert templates.FOOTER in receipt.ack_vi
    assert receipt.ticket_code in receipt.ack_sms
    assert len(receipt.ack_sms) <= 160
    assert center.store.data_requests[receipt.request_id].ack_template == "PHAN_ANH_DA_NHAN"


def test_ack_falls_back_to_the_receipt_template_while_its_own_is_unapproved(center, monkeypatch):
    own = templates.CATALOGUE["PHAN_ANH_DA_NHAN"]
    unapproved = own.model_copy(update={"approved_by": None, "approved_on": None})
    monkeypatch.setitem(templates.CATALOGUE, "PHAN_ANH_DA_NHAN", unapproved)
    receipt = _complain(center)
    assert receipt.ack_template == "TIEP_NHAN"
    assert receipt.ticket_code in receipt.ack_vi
    assert templates.FOOTER in receipt.ack_vi
    assert receipt.ticket_code in receipt.ack_sms
    assert center.store.data_requests[receipt.request_id].ack_template == "TIEP_NHAN"


def test_received_entry_names_no_text_number_or_contact(center):
    receipt = _complain(center)
    req = center.store.data_requests[receipt.request_id]
    [entry] = _dsr(center, "DSR:RECEIVED")
    assert entry.payload == {
        "request_id": receipt.request_id,
        "ticket_code": receipt.ticket_code,
        "channel": "zalo",
        "pii_masked": 1,
        "has_related_ticket": False,
        "ack_template": "PHAN_ANH_DA_NHAN",
    }
    flat = str(entry.payload)
    assert PHONE not in flat
    assert req.contact_ref not in flat
    assert "giữ bao lâu" not in flat


# ------------------------------------------------------------------ mục 3, 4: xử lý
def test_commander_responds_then_closes(center, commander, clock):
    receipt = _complain(center)
    rid = receipt.request_id
    clock.advance(hours=3)
    center.respond_data_request(rid, DataRequestKind.XEM, commander)
    req = center.store.data_requests[rid]
    assert req.state == DataRequestState.DA_PHAN_HOI
    assert req.kind == DataRequestKind.XEM
    assert req.responded_at == clock()
    assert req.done_due_at == req.received_at + timedelta(days=DONE_DAYS[DataRequestKind.XEM])
    assert DONE_DAYS[DataRequestKind.XEM] == 10
    center.close_data_request(rid, DataRequestOutcome.DA_THUC_HIEN, None, commander)
    req = center.store.data_requests[rid]
    assert req.state == DataRequestState.DA_DONG
    assert req.closed_at == clock()
    assert req.handled_by == commander.actor_id
    [responded] = _dsr(center, "DSR:RESPONDED")
    [closed] = _dsr(center, "DSR:CLOSED")
    assert responded.actor_id == commander.actor_id
    assert responded.payload == {
        "request_id": rid,
        "kind": "xem",
        "done_due_at": req.done_due_at.isoformat(),
        "late": False,
    }
    assert closed.payload == {"request_id": rid, "outcome": "da_thuc_hien", "late": False}


@pytest.mark.parametrize(
    ("kind", "days"),
    [
        (DataRequestKind.SUA, 10),
        (DataRequestKind.CUNG_CAP, 10),
        (DataRequestKind.HAN_CHE, 15),
        (DataRequestKind.PHAN_DOI, 15),
        (DataRequestKind.XOA, 20),
        (DataRequestKind.PHAN_ANH, 10),
    ],
)
def test_done_deadline_by_kind(kind, days):
    assert DONE_DAYS[kind] == days


def test_admin_may_handle_but_desk_officer_and_team_may_not(center, admin, operator, team_lead):
    rid = _complain(center).request_id
    for actor in (operator, team_lead):
        with pytest.raises(PermissionError):
            center.respond_data_request(rid, DataRequestKind.XEM, actor)
        with pytest.raises(PermissionError):
            center.data_requests(actor)
    assert len([e for e in center.ledger if e.action == "AUTH:TU_CHOI"]) == 4
    assert center.store.data_requests[rid].state == DataRequestState.MOI
    center.respond_data_request(rid, DataRequestKind.SUA, admin)
    assert [r["request_id"] for r in center.data_requests(admin)] == [rid]


def test_close_rules(center, commander):
    rid = _complain(center).request_id
    with pytest.raises(LookupError):
        center.respond_data_request("khong-co", DataRequestKind.XEM, commander)
    with pytest.raises(RuntimeError, match="chưa phản hồi"):
        center.close_data_request(rid, DataRequestOutcome.DA_THUC_HIEN, None, commander)
    center.respond_data_request(rid, DataRequestKind.XEM, commander)
    with pytest.raises(ValueError, match="Điều 19"):
        center.close_data_request(
            rid, DataRequestOutcome.KHONG_AP_DUNG_DIEU_19, "đã gọi báo cho người yêu cầu", commander
        )
    with pytest.raises(ValueError, match="10 ký tự"):
        center.close_data_request(rid, DataRequestOutcome.KHONG_THUC_HIEN, "ngắn", commander)
    center.close_data_request(
        rid, DataRequestOutcome.KHONG_THUC_HIEN, f"đã gọi số {PHONE} báo lý do không sửa được", commander
    )
    req = center.store.data_requests[rid]
    assert req.outcome_note is not None
    assert PHONE not in req.outcome_note
    with pytest.raises(RuntimeError, match="đã đóng"):
        center.close_data_request(rid, DataRequestOutcome.DA_THUC_HIEN, None, commander)
    with pytest.raises(RuntimeError, match="đã đóng"):
        center.respond_data_request(rid, DataRequestKind.XEM, commander)
    assert all("ghi_chu" not in e.payload and "note" not in e.payload for e in _dsr(center))


def test_deletion_request_closes_as_not_applicable_under_article_19(center, commander):
    rid = _complain(center, "phan anh: xin xoa so dien thoai cua toi").request_id
    center.respond_data_request(rid, DataRequestKind.XOA, commander)
    with pytest.raises(ValueError, match="10 ký tự"):
        center.close_data_request(rid, DataRequestOutcome.KHONG_AP_DUNG_DIEU_19, None, commander)
    center.close_data_request(
        rid,
        DataRequestOutcome.KHONG_AP_DUNG_DIEU_19,
        "đã gọi lại, giải thích dữ liệu xóa 30 ngày sau khi đóng sự vụ",
        commander,
    )
    assert center.store.data_requests[rid].outcome == DataRequestOutcome.KHONG_AP_DUNG_DIEU_19


def test_overdue_flags_and_late_entries(center, commander, clock):
    rid = _complain(center).request_id
    [row] = center.data_requests(commander)
    assert (row["reply_overdue"], row["done_overdue"]) == (False, False)
    clock.advance(days=3)  # T0 là thứ Tư 21:00: hạn phản hồi là thứ Sáu 21:00
    [row] = center.data_requests(commander)
    assert row["reply_overdue"] is True
    center.respond_data_request(rid, DataRequestKind.PHAN_ANH, commander)
    [row] = center.data_requests(commander)
    assert row["reply_overdue"] is False  # đã phản hồi, dù trễ
    assert _dsr(center, "DSR:RESPONDED")[0].payload["late"] is True
    clock.advance(days=8)
    [row] = center.data_requests(commander)
    assert row["done_overdue"] is True
    center.close_data_request(rid, DataRequestOutcome.DA_THUC_HIEN, None, commander)
    assert _dsr(center, "DSR:CLOSED")[0].payload["late"] is True
    [row] = center.data_requests(commander)
    assert row["done_overdue"] is False


def test_queue_lists_newest_first_without_the_contact_ref(center, commander, clock):
    first = _complain(center).request_id
    clock.advance(minutes=5)
    second = _complain(center, "phan anh: xin ban sao du lieu cua toi").request_id
    rows = center.data_requests(commander)
    assert [r["request_id"] for r in rows] == [second, first]
    assert all("contact_ref" not in r for r in rows)
    assert rows[0]["has_contact"] is True


def test_only_the_commander_sees_the_number(center, commander, admin):
    rid = _complain(center).request_id
    with pytest.raises(PermissionError):
        center.data_request_contact(rid, admin)
    assert center.data_request_contact(rid, commander) == PHONE
    [entry] = _dsr(center, "DSR:CONTACT_REVEALED")
    assert entry.payload == {"request_id": rid}
    assert entry.actor_id == commander.actor_id
    web = center.accept("phan anh: trang web hien sai ten xa", Channel.WEB)
    assert isinstance(web, DataRequestReceipt)
    with pytest.raises(LookupError):
        center.data_request_contact(web.request_id, commander)


def test_requests_survive_a_restart(settings, clock, commander):
    first = _durable_center(settings, clock)
    rid = _complain(first).request_id
    first.respond_data_request(rid, DataRequestKind.SUA, commander)
    kill(first)
    again = _durable_center(settings, clock)
    try:
        req = again.store.data_requests[rid]
        assert req.state == DataRequestState.DA_PHAN_HOI
        assert req.kind == DataRequestKind.SUA
        assert again.data_request_contact(rid, commander) == PHONE
    finally:
        kill(again)


def _durable_center(settings, clock):
    from cuunan.service import CommandCenter

    return CommandCenter(durable(settings), use_configured_client=False, clock=clock)


# ------------------------------------------------------------------ API
@pytest.fixture
def client(settings, monkeypatch):
    monkeypatch.setattr(api, "get_settings", lambda: settings)
    with TestClient(api.app) as c:
        yield c


def test_web_form_complaint_gets_a_ticket_and_an_ack(client):
    r = client.post("/api/messages", json={"text": "Phản ánh: trang web ghi sai tên xã của tôi"})
    assert r.status_code == 201
    body = r.json()
    assert body["ticket_code"] in body["ack_vi"]
    queue = client.get("/api/data-requests", headers=CHI_HUY).json()
    assert [q["ticket_code"] for q in queue] == [body["ticket_code"]]


def test_web_form_sends_the_approved_complaint_ack(client):
    body = client.post("/api/messages", json={"text": "phan anh: xin xem du lieu cua toi"}).json()
    assert body["ack_vi"].startswith("Đã nhận phản ánh về dữ liệu cá nhân")
    assert body["ticket_code"] in body["ack_vi"]
    assert "Giữ mã này khi liên hệ lại." in body["ack_vi"]
    assert "qua số" not in body["ack_vi"]


def test_api_handles_the_queue_by_role(client):
    client.post("/api/messages", json={"text": "phan anh: xin xem du lieu cua toi", "phone": PHONE})
    assert client.get("/api/data-requests", headers=TRUC).status_code == 403
    [row] = client.get("/api/data-requests", headers=QUAN_TRI).json()
    rid = row["request_id"]
    assert row["state"] == "MOI"
    assert "text" in row
    assert PHONE not in row["text"]
    assert (
        client.post("/api/data-requests/khong-co/respond", json={"kind": "xem"}, headers=CHI_HUY).status_code
        == 404
    )
    early = client.post(f"/api/data-requests/{rid}/close", json={"outcome": "da_thuc_hien"}, headers=CHI_HUY)
    assert early.status_code == 409
    bad = client.post(f"/api/data-requests/{rid}/respond", json={"kind": "khong-ro"}, headers=CHI_HUY)
    assert bad.status_code == 422
    ok = client.post(f"/api/data-requests/{rid}/respond", json={"kind": "xem"}, headers=QUAN_TRI)
    assert ok.status_code == 200
    assert ok.json()["state"] == "DA_PHAN_HOI"
    assert client.get(f"/api/data-requests/{rid}/contact", headers=QUAN_TRI).status_code == 403
    contact = client.get(f"/api/data-requests/{rid}/contact", headers=CHI_HUY)
    assert contact.status_code == 200
    assert contact.json() == {"phone": PHONE}
    rule = client.post(
        f"/api/data-requests/{rid}/close",
        json={"outcome": "khong_ap_dung_dieu_19", "note": "đã gọi báo cho người yêu cầu"},
        headers=CHI_HUY,
    )
    assert rule.status_code == 422
    done = client.post(f"/api/data-requests/{rid}/close", json={"outcome": "da_thuc_hien"}, headers=CHI_HUY)
    assert done.status_code == 200
    assert done.json()["state"] == "DA_DONG"
    again = client.post(f"/api/data-requests/{rid}/close", json={"outcome": "da_thuc_hien"}, headers=CHI_HUY)
    assert again.status_code == 409
