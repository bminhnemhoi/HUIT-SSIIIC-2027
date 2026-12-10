"""Luồng đầu–cuối qua supervisor: tiếp nhận → gộp → xếp mức → đề xuất → người duyệt → đội → xong."""

import pytest

from cuunan.domain.enums import CallbackResult, Channel, IncidentState, Priority, SenderKind
from cuunan.policy import PolicyViolationError
from cuunan.service import PlanDecision, ReviewDecision

S = IncidentState
MSG_A = "Cứu với nước lên tới mái rồi, nhà ở thôn Mỹ Xuân xã Hòa Thịnh huyện Tây Hòa Phú Yên, có bà 85 tuổi nằm liệt. SĐT 0900000123"
RESHARE = "Mọi người xem video này, ông cụ ngồi trên nóc nhà kêu cứu ở Hòa Thịnh, nước cuồn cuộn. Share mạnh!"
MSG_B = "Nha ba ngoai em o thon My Xuan, Hoa Thinh, Tay Hoa dang ket tren mai, ba 85 tuoi liet. Em o Sai Gon ko lien lac dc"


def test_full_rescue_flow(center, clock, commander, operator, team_lead):
    a = center.ingest(MSG_A, Channel.ZALO, sender_kind=SenderKind.NAN_NHAN)
    clock.advance(minutes=20)
    b = center.ingest(MSG_B, Channel.ZALO, sender_kind=SenderKind.NGUOI_THAN)
    assert b.merged
    assert b.incident_id == a.incident_id
    inc = center.incident(a.incident_id)
    assert inc.triage.category == Priority.P1
    assert inc.state == S.TRIAGED
    assert any(e.type.value == "vung_ngap" for e in inc.evidence)

    plan = center.propose_dispatch()
    assert plan["status"] == "DE_XUAT"
    assert center.incident(a.incident_id).state == S.PROPOSED

    with pytest.raises(PolicyViolationError):  # trực xã không có quyền giao đội (I1, POL-004)
        center.decide_plan(plan["plan_id"], PlanDecision(approve=[a.incident_id]), operator)
    assert center.incident(a.incident_id).state == S.PROPOSED  # đồ thị vẫn đứng chờ

    decided = center.decide_plan(plan["plan_id"], PlanDecision(approve=[a.incident_id]), commander)
    assert decided["status"] == "DA_DUYET"
    assert decided["approver_id"] == commander.actor_id
    inc = center.incident(a.incident_id)
    assert inc.state == S.ASSIGNED
    team_id = inc.assigned_team_id

    center.team_update(team_id, a.incident_id, "nhan", team_lead)
    center.team_update(team_id, a.incident_id, "da_an_toan", team_lead)
    assert center.incident(a.incident_id).state == S.RESOLVED
    assert center.store.teams[team_id].status.value == "san_sang"

    templates = [m.template_id for m in center.store.outbox]
    assert templates[:1] == ["TIEP_NHAN"]
    assert "DA_GIAO_DOI" in templates
    assert center.ledger.verify()


def test_raw_phone_never_stored_outside_vault(center):
    center.ingest(MSG_A, Channel.SMS)
    assert all("0900000123" not in m.text for m in center.store.messages.values())
    assert all("0900000123" not in e.model_dump_json() for e in center.ledger)
    assert "0900000123" in center.vault._data.values()


# Ký tự định dạng vô hình (Unicode Cf) mà Zalo, Facebook hay bộ gõ chèn vào giữa các chữ số khi dán
INVISIBLE = ["\u200b", "\u200c", "\u200d", "\u2060", "\ufeff", "\u00ad"]
# Ký tự máy bỏ qua khi hiển thị nhưng không thuộc Cf (Default_Ignorable_Code_Point): dấu nối tổ hợp, ký tự lấp chỗ
# tiếng Hàn, nguyên âm câm tiếng Khmer, bộ chọn biến thể tiếng Mông Cổ và của emoji
IGNORABLE = [
    "\u034f",
    "\u115f",
    "\u1160",
    "\u17b4",
    "\u180b",
    "\u3164",
    "\ufe00",
    "\ufe0f",
    "\uffa0",
    "\U000e0100",
]
# Ký tự nhìn như khoảng trống hay khung số: chữ nổi trống (U+2800), khung phím số của emoji (U+20E3)
BLANK_SEPARATORS = ["\u2800", "\u20e3"]


def _digits(text: str) -> str:
    return "".join(ch for ch in text if ch.isdigit())


@pytest.mark.parametrize("mark", INVISIBLE + IGNORABLE + BLANK_SEPARATORS)
def test_phone_split_by_an_invisible_character_is_still_masked(center, mark):
    text = f"Cứu với nước lên tới mái ở thôn Mỹ Xuân xã Hòa Thịnh, gọi 0900{mark}000123 nha"
    r = center.ingest(text, Channel.ZALO)
    stored = [m.text for m in center.store.messages.values()]
    assert all("[SĐT]" in t and mark not in t for t in stored)  # bản lưu: đã che, không còn ký tự vô hình
    assert all("000123" not in t for t in stored)
    assert all("000123" not in e.model_dump_json() for e in center.ledger)
    assert "0900000123" in center.vault._data.values()
    inc = center.incident(r.incident_id)
    assert inc.requests[0].contact_ref == center.vault.store("0900000123")  # gộp trùng theo SĐT vẫn nhận ra


def test_phone_typed_as_keycap_emoji_digits_is_still_masked(center):
    """Số gõ bằng emoji phím số ("0️⃣9️⃣0️⃣…": chữ số + U+FE0F + U+20E3) vẫn là SĐT, phải vào kho PII."""
    keycaps = "".join(f"{d}\ufe0f\u20e3" for d in "0900000123")
    r = center.ingest(
        f"Cứu với nước lên tới mái ở thôn Mỹ Xuân xã Hòa Thịnh, gọi {keycaps} nha", Channel.ZALO
    )
    stored = [m.text for m in center.store.messages.values()]
    assert all("[SĐT] nha" in t and _digits(t) == "" for t in stored)
    assert all("000123" not in _digits(e.model_dump_json()) for e in center.ledger)
    assert center.incident(r.incident_id).requests[0].contact_ref == center.vault.store("0900000123")


def test_phone_field_with_an_invisible_character_keeps_the_real_number(center):
    r = center.ingest(
        "Cứu với nước lên tới mái ở thôn Mỹ Xuân xã Hòa Thịnh", Channel.WEB, phone="0900\u200b000124"
    )
    assert "0900000124" in center.vault._data.values()
    assert center.incident(r.incident_id).requests[0].contact_ref == center.vault.store("0900000124")


def test_unlocated_life_case_is_need_info_but_still_p1(center):
    r = center.ingest("cứu với nước lên nhanh quá có em bé 2 tháng", Channel.ZALO)
    assert r.state == "NEED_INFO"
    assert r.priority == "P1"
    assert [m.template_id for m in center.store.outbox] == ["TIEP_NHAN", "HOI_VI_TRI"]


def test_operator_pin_unblocks_need_info(center, operator):
    r = center.ingest("cứu với nước lên nhanh quá có em bé 2 tháng", Channel.ZALO)
    center.set_location(r.incident_id, 12.889, 109.257, operator)
    assert center.incident(r.incident_id).state == S.TRIAGED


def test_review_flow_human_decides(center, operator):
    """Tin chia sẻ lại có dấu hiệu tính mạng → hệ thống không tự quyết, chờ người xác minh (interrupt)."""
    r = center.ingest(RESHARE, Channel.ZALO)
    inc = center.incident(r.incident_id)
    assert inc.state == S.REVIEW
    assert inc.triage.abstained
    assert r.incident_id in center.pending_reviews()
    center.review(
        r.incident_id,
        ReviewDecision(action="doi_muc", priority=Priority.P3, reason="video cũ, đã xác minh"),
        operator,
    )
    inc = center.incident(r.incident_id)
    assert inc.state == S.TRIAGED
    assert inc.triage.decided_by.value == "human"
    assert r.incident_id not in center.pending_reviews()


def test_review_reject_requires_human(center, operator):
    r = center.ingest(RESHARE, Channel.ZALO)
    center.review(r.incident_id, ReviewDecision(action="bac_bo", reason="tin cũ, đã xác minh"), operator)
    assert center.incident(r.incident_id).state == S.REJECTED


def test_human_cannot_be_silently_overridden_downward(center, operator):
    r = center.ingest(MSG_A, Channel.ZALO)
    center.set_priority(r.incident_id, Priority.P2, "gọi lại: đã sơ tán lên nhà cao tầng hàng xóm", operator)
    center.ingest("thon My Xuan Hoa Thinh Tay Hoa nuoc van len", Channel.ZALO)
    assert center.incident(r.incident_id).triage.category in {Priority.P1, Priority.P2}
    overrides = [e for e in center.ledger if e.action == "PRIORITY_OVERRIDE"]
    assert overrides
    assert overrides[0].payload["from"] == "P1"


def test_callback_confirms_then_safe_resolves(center, operator):
    r = center.ingest(MSG_B, Channel.ZALO)
    center.record_callback(r.incident_id, CallbackResult.XAC_NHAN, "còn kẹt", operator)
    inc = center.incident(r.incident_id)
    assert inc.credibility > 0.5
    center.record_callback(r.incident_id, CallbackResult.DA_AN_TOAN, "đã được hàng xóm đưa đi", operator)
    assert center.incident(r.incident_id).state == S.RESOLVED


def test_tick_raises_p1_alert_and_keeps_a_relative_reported_p1_queued(center, clock):
    """I4 cảnh báo P1 quá hạn; I5 không đưa P1 sang STALE (STALE rời hàng chờ điều đội)."""
    r = center.ingest(MSG_B, Channel.ZALO, sender_kind=SenderKind.NGUOI_THAN)
    assert r.priority == Priority.P1.value
    clock.advance(minutes=45)
    assert r.incident_id in center.tick()
    clock.advance(hours=7)
    center.tick()
    assert center.incident(r.incident_id).state == S.TRIAGED
    assert center.ticket_status(r.ticket_code)["status_vi"] == "Đang chờ điều đội"


RELATIVE_P2 = (
    "Nhà bà ngoại em ở thôn Mỹ Xuân xã Hòa Thịnh huyện Tây Hòa Phú Yên, nước vào nhà, bà cần nước uống và thuốc."
    " Em ở Sài Gòn không về được"
)


def test_tick_marks_a_relative_reported_p2_stale_and_asks_the_citizen(center, clock):
    r = center.ingest(RELATIVE_P2, Channel.ZALO, sender_kind=SenderKind.NGUOI_THAN)
    assert r.priority == Priority.P2.value
    sent = len(center.store.outbox)
    clock.advance(hours=7)
    center.tick()
    assert center.incident(r.incident_id).state == S.STALE
    assert center.ticket_status(r.ticket_code)["status_vi"].startswith("Cần xác nhận")
    assert [m.template_id for m in center.store.outbox[sent:]] == ["CON_NGUY_HIEM"]


def test_ledger_has_one_entry_per_transition(center):
    r = center.ingest(MSG_A, Channel.ZALO)
    states = [e for e in center.ledger.for_incident(r.incident_id) if e.action.startswith("STATE:")]
    assert [e.action for e in states] == [
        "STATE:RECEIVED->NORMALISED",
        "STATE:NORMALISED->CLUSTERED",
        "STATE:CLUSTERED->UNCONFIRMED",
        "STATE:UNCONFIRMED->TRIAGED",
    ]
