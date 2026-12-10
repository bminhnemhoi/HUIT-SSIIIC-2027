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


def test_tick_raises_p1_alert_and_stale(center, clock):
    r = center.ingest(MSG_B, Channel.ZALO, sender_kind=SenderKind.NGUOI_THAN)
    clock.advance(minutes=45)
    assert r.incident_id in center.tick()
    clock.advance(hours=7)
    center.tick()
    assert center.incident(r.incident_id).state == S.STALE
    assert center.ticket_status(r.ticket_code)["status_vi"].startswith("Cần xác nhận")


def test_ledger_has_one_entry_per_transition(center):
    r = center.ingest(MSG_A, Channel.ZALO)
    states = [e for e in center.ledger.for_incident(r.incident_id) if e.action.startswith("STATE:")]
    assert [e.action for e in states] == [
        "STATE:RECEIVED->NORMALISED",
        "STATE:NORMALISED->CLUSTERED",
        "STATE:CLUSTERED->UNCONFIRMED",
        "STATE:UNCONFIRMED->TRIAGED",
    ]


# --- F18 T011 (AC-F18-06, phần cổng): khi xếp lại mà hệ thống tính ra mức thấp hơn P1, đề nghị hạ mức của hệ thống
# phải đi qua cổng chính sách và bị POL-001 chặn (có bản ghi), mức giữ P1, trạng thái không đổi để sự vụ còn trong
# hàng chờ điều động. Phần giữ sàn P1 là F01 T022, T023 (Vai B); nối cổng là F18 T016. Cả ba đang ở nhánh cục bộ
# fix/gd0-an-toan chưa đẩy (specs/README.md mục 4.2), nên kiểm thử để xfail strict: tự báo đỏ khi nhánh đó gộp.
RETRIAGE_FIRST = "Cứu với nước lên tới mái rồi, nhà ở thôn Mỹ Xuân xã Hòa Thịnh huyện Tây Hòa"
RETRIAGE_SECOND = "nuoc dang rut roi nhung van con ket tren mai"


@pytest.mark.xfail(
    strict=True, reason="chờ F01 T022, T023 và F18 T016 (nhánh fix/gd0-an-toan): hệ thống còn tự hạ P1"
)
def test_system_retriage_cannot_downgrade_p1(center, clock):
    first = center.ingest(RETRIAGE_FIRST, Channel.ZALO, phone="0900000456")
    inc = center.incident(first.incident_id)
    assert inc.triage is not None
    assert inc.triage.category == Priority.P1
    state_before = inc.state
    clock.advance(minutes=15)
    second = center.ingest(RETRIAGE_SECOND, Channel.ZALO, phone="0900000456")
    assert second.incident_id == first.incident_id  # cùng số, tin cập nhật không nêu hộ khác: gộp (F09 R3)

    inc = center.incident(first.incident_id)
    assert inc.triage is not None
    assert inc.triage.category == Priority.P1
    assert inc.state == state_before
    blocks = [
        e
        for e in center.ledger.for_incident(first.incident_id)
        if e.action == "POLICY:CHAN" and any(r["rule_id"] == "POL-001" for r in e.payload["rules"])
    ]
    assert len(blocks) == 1
    assert blocks[0].payload["by"].startswith("system:")
    assert "hệ thống đề xuất hạ mức, chờ người quyết" in inc.triage.rationale_vi


# --- F09 T004 (AC-F09-05): tin không dấu dùng tên huyện cũ vào cùng sự vụ, và lý do gộp nêu khóa thôn chung.
def test_unaccented_old_district_merge_names_hamlet(center, clock):
    a = center.ingest(MSG_A, Channel.ZALO, sender_kind=SenderKind.NAN_NHAN)
    clock.advance(minutes=20)
    b = center.ingest(MSG_B, Channel.ZALO, sender_kind=SenderKind.NGUOI_THAN)
    assert b.incident_id == a.incident_id
    [merge] = [e for e in center.ledger.for_incident(a.incident_id) if e.action == "MERGE"]
    assert any("thon my xuan" in r for r in merge.payload["reasons"])
