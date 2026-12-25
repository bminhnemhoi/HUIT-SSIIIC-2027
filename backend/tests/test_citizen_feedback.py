"""F16: tin báo người dân theo trạng thái và câu trả lời của người báo theo mã phiếu.

Kiểm thử T006–T008, T015–T017 và US4 của ``specs/016-citizen-feedback/tasks.md``. Mọi tin là tin TỔNG HỢP.
"""

import pytest

from cuunan.comms.templates import CATALOGUE
from cuunan.comms.wait_guidance import HIGH_GROUND_RULES
from cuunan.domain.enums import ActorKind, CallbackResult, Channel, IncidentState, Priority, SenderKind
from cuunan.domain.models import CitizenMessage
from cuunan.service import NotFoundError, PlanDecision, ReviewDecision
from cuunan.service.center import IngestResult
from cuunan.triage.scoring import LIFE_RULES
from tests.test_center_flow import MSG_A, MSG_B, RELATIVE_P2, RELATIVES

S = IncidentState


def _assigned(center, commander) -> tuple[str, str]:
    r = center.ingest(MSG_A, Channel.ZALO, sender_kind=SenderKind.NAN_NHAN)
    plan = center.propose_dispatch()
    center.decide_plan(plan["plan_id"], PlanDecision(approve=[r.incident_id]), commander)
    inc = center.incident(r.incident_id)
    assert inc.state == S.ASSIGNED
    return r.incident_id, r.ticket_code


def _stale(center, clock) -> tuple[str, str]:
    r = center.ingest(RELATIVE_P2, Channel.ZALO, sender_kind=SenderKind.NGUOI_THAN)
    assert r.priority == Priority.P2.value
    clock.advance(hours=7)
    center.tick()
    assert center.incident(r.incident_id).state == S.STALE
    return r.incident_id, r.ticket_code


# --- US1: tin theo trạng thái --------------------------------------------------------------------------------------


def test_en_route_message_sent(center, clock, commander, team_lead):
    """AC-F16-01 (khóa hành vi): đội bấm "Nhận" → đúng một tin DOI_DANG_DEN, ≤ 60 giây sau lần chuyển EN_ROUTE."""
    iid, ticket = _assigned(center, commander)
    clock.advance(minutes=3)
    center.team_update(center.incident(iid).assigned_team_id, iid, "nhan", team_lead)
    sent = [m for m in center.store.outbox if m.template_id == "DOI_DANG_DEN"]
    assert len(sent) == 1
    assert sent[0].ticket_code == ticket
    assert "Tin tự động" in sent[0].body_vi
    assert "112" in sent[0].body_vi
    log = center.ledger.for_incident(iid)
    [moved] = [e for e in log if e.action == "STATE:ASSIGNED->EN_ROUTE"]
    [out] = [e for e in log if e.action == "OUTBOX" and e.payload["template_id"] == "DOI_DANG_DEN"]
    assert 0 <= (out.at - moved.at).total_seconds() <= 60


def test_assigned_message_has_no_eta(center, commander):
    """AC-F16-05: tin "đã giao đội" không có số phút, không có chữ số nào ngoài mã phiếu, đúng câu đã chốt."""
    _, ticket = _assigned(center, commander)
    [msg] = [m for m in center.store.outbox if m.template_id == "DA_GIAO_DOI"]
    first_line = msg.body_vi.split("\n")[0]
    assert first_line == (
        f"Mã {ticket}: đã phân công đội cứu hộ. Hệ thống sẽ nhắn khi đội lên đường. Ở nơi cao, giữ pin điện thoại."
    )
    assert "phút" not in msg.body_vi
    assert not any(ch.isdigit() for ch in msg.body_vi.replace(ticket, "").replace("112", ""))


def _msg(channel: Channel) -> CitizenMessage:
    return CitizenMessage(
        ticket_code="ABC234", contact_ref=None, channel=channel, template_id="TIEP_NHAN", body_vi="x"
    )


def test_replay_messages_not_deliverable():
    """AC-F16-06: tin sinh từ trình phát lại không bao giờ được gửi ra kênh thật."""
    from cuunan.comms.delivery import is_deliverable

    assert is_deliverable(_msg(Channel.REPLAY)) is False
    assert is_deliverable(_msg(Channel.ZALO)) is True
    assert is_deliverable(_msg(Channel.SMS)) is True


def test_household_review_messages_not_deliverable():
    """Sự vụ mở từ rà soát hộ (kênh ``ra_soat``, F38) không có người gửi: không tin nào được gửi qua kênh đó."""
    from cuunan.comms.delivery import is_deliverable

    assert is_deliverable(_msg(Channel.RA_SOAT)) is False


# --- US3: người báo trả lời theo mã phiếu --------------------------------------------------------------------------


def test_citizen_safe_reply_on_stale_waits_for_callback(center, clock, operator):
    """AC-F16-04, AC-F16-10 (sửa theo quyết định Vai A 16/12/2026, giữ bảng tác nhân F01 FR-014): STALE + an_toan
    không tự đóng. Lời báo vào nhật ký với tác nhân dan:<mã>, sự vụ hiện cờ trong danh sách gọi lại; người trực gọi
    lại "đã an toàn" thì mới RESOLVED và có XAC_NHAN_AN_TOAN. Chuỗi băm còn nguyên."""
    iid, ticket = _stale(center, clock)
    out = center.citizen_reply(f"  {ticket.lower()} ", "an_toan")
    assert out["ticket_code"] == ticket
    assert out["message_vi"] == "Cảm ơn, cán bộ xã sẽ gọi lại để xác nhận."
    assert out["closed"] is False
    assert center.incident(iid).state == S.STALE
    [rep] = [e for e in center.ledger.for_incident(iid) if e.action == "CITIZEN:REPLY"]
    assert (rep.actor_kind, rep.actor_id) == (ActorKind.HUMAN, f"dan:{ticket}")
    assert rep.payload["ack"] == "SE_GOI_LAI"
    [row] = [r for r in center.callback_queue(operator) if r["incident_id"] == iid]
    assert row["citizen_reported_safe_at"] is not None

    center.record_callback(iid, CallbackResult.DA_AN_TOAN, "gọi lại: đã an toàn", operator)
    assert center.incident(iid).state == S.RESOLVED
    [e] = [e for e in center.ledger.for_incident(iid) if e.action == "STATE:STALE->RESOLVED"]
    assert e.actor_id == operator.actor_id
    assert center.store.outbox[-1].template_id == "XAC_NHAN_AN_TOAN"
    assert all(r["incident_id"] != iid for r in center.callback_queue(operator))
    assert center.ledger.verify()


def test_citizen_danger_reply_requeues_stale(center, clock):
    """AC-F16-08: STALE + con_nguy_hiem → TRIAGED và có quyết định xếp ưu tiên mới."""
    iid, ticket = _stale(center, clock)
    before = len([e for e in center.ledger.for_incident(iid) if e.action.startswith("TRIAGE")])
    out = center.citizen_reply(ticket, "con_nguy_hiem")
    assert out["closed"] is False
    assert out["message_vi"].startswith("Đã ghi nhận bạn vẫn còn nguy hiểm.")
    assert center.incident(iid).state == S.TRIAGED
    # người dân không có vai nội bộ: hệ thống chuyển theo lời báo, người báo nằm ở CITIZEN:REPLY
    [move] = [e for e in center.ledger.for_incident(iid) if e.action == "STATE:STALE->TRIAGED"]
    assert move.actor_kind == ActorKind.SYSTEM
    [rep] = [e for e in center.ledger.for_incident(iid) if e.action == "CITIZEN:REPLY"]
    assert rep.actor_id == f"dan:{ticket}"
    after = len([e for e in center.ledger.for_incident(iid) if e.action.startswith("TRIAGE")])
    assert after == before + 1
    clock.advance(minutes=30)
    center.tick()  # I5 tính lại từ lúc người báo xác nhận, không đưa sự vụ về STALE ngay
    assert center.incident(iid).state == S.TRIAGED


def test_safe_reply_never_closes_active_incident(center, commander):
    """AC-F16-09: sự vụ đang xử lý nhận "đã an toàn" thì không đổi trạng thái; mã lạ không đổi sự vụ nào."""
    iid, ticket = _assigned(center, commander)
    out = center.citizen_reply(ticket, "an_toan")
    assert out["message_vi"] == "Cảm ơn, cán bộ xã sẽ gọi lại để xác nhận."
    assert out["closed"] is False
    assert center.incident(iid).state == S.ASSIGNED
    [rep] = [e for e in center.ledger.for_incident(iid) if e.action == "CITIZEN:REPLY"]
    assert rep.actor_id == f"dan:{ticket}"
    assert rep.payload["kind"] == "an_toan"
    states = {i: inc.state for i, inc in center.store.incidents.items()}
    with pytest.raises(NotFoundError):
        center.citizen_reply("ZZZZZZ", "an_toan")
    assert {i: inc.state for i, inc in center.store.incidents.items()} == states


def test_reply_after_resolved_does_not_reopen(center, clock, operator):
    """Bảng hợp đồng mục 2: sự vụ đã RESOLVED không đổi, an_toan → DA_AN_TOAN_TRUOC, con_nguy_hiem → DANG_XU_LY."""
    iid, ticket = _stale(center, clock)
    center.citizen_reply(ticket, "an_toan")
    center.record_callback(iid, CallbackResult.DA_AN_TOAN, "gọi lại: đã an toàn", operator)
    assert center.citizen_reply(ticket, "an_toan")["message_vi"] == "Đã ghi nhận bạn an toàn trước đó."
    again = center.citizen_reply(ticket, "con_nguy_hiem")
    assert again["message_vi"].startswith("Đã ghi nhận. Cán bộ xã đang xử lý")
    assert center.incident(iid).state == S.RESOLVED


def _said_safe(center, operator) -> set[str]:
    """Sự vụ mang cờ "người dân báo an toàn" trong danh sách gọi lại."""
    return {r["incident_id"] for r in center.callback_queue(operator) if r["citizen_reported_safe_at"]}


def _drain(center) -> None:
    while len(center.intake_queue):
        center.run_once()


def _closed(center, clock, operator) -> tuple[str, str]:
    iid, ticket = _stale(center, clock)
    center.record_callback(iid, CallbackResult.DA_AN_TOAN, "gọi lại: đã an toàn", operator)
    assert center.incident(iid).state == S.RESOLVED
    return iid, ticket


def test_still_in_danger_after_closing_opens_a_new_incident(center, clock, operator):
    """Mục Trường hợp biên của đặc tả: sự vụ đã đóng không mở lại được, nên câu "vẫn còn nguy hiểm" vào cổng như một tin
    mới có mã phiếu cũ; người dân không bị trả lời "đang xử lý" trong khi không ai thấy gì."""
    old_id, ticket = _closed(center, clock, operator)
    old_text = center.store.messages[center.incident(old_id).report_ids[0]].text
    center.citizen_reply(ticket, "con_nguy_hiem")
    _drain(center)
    [new_id] = set(center.store.incidents) - {old_id}
    new = center.incident(new_id)
    assert center.incident(old_id).state == S.RESOLVED
    assert new.state == S.TRIAGED
    assert new.location.commune_code == center.incident(old_id).location.commune_code
    [msg] = [center.store.messages[r] for r in new.report_ids]
    assert ticket in msg.text
    assert msg.text.endswith(old_text)  # bàn trực thấy mã phiếu cũ và tin gốc
    # Người dân chỉ biết mã cũ: tra mã đó từ nay ra sự vụ mới, câu trả lời sau cũng tới sự vụ mới
    assert center.ticket_status(ticket)["status_vi"] != "Đã an toàn"
    center.citizen_reply(ticket, "an_toan")
    assert new_id in _said_safe(center, operator)
    assert center.ledger.verify()


UNACCENTED = "Chong toi lo buoi loc mau, nam la ngop, nha o thon Phu Thu xa Tay Hoa"


def test_new_message_is_read_like_the_original(center, operator):
    """Lời dẫn là chữ của hệ thống: tin gốc không dấu phải được đọc như lúc người dân gửi, không lẫn dấu của lời dẫn."""
    r = center.ingest(UNACCENTED, Channel.ZALO, sender_kind=SenderKind.NGUOI_THAN)
    old = center.incident(r.incident_id)
    center.record_callback(r.incident_id, CallbackResult.DA_AN_TOAN, "gọi lại: đã an toàn", operator)
    center.citizen_reply(r.ticket_code, "con_nguy_hiem")
    _drain(center)
    new = center.incident(center.store.tickets[r.ticket_code])
    assert new.incident_id != old.incident_id
    assert old.vulnerable
    assert (new.vulnerable, new.hazards, new.people_count) == (old.vulnerable, old.hazards, old.people_count)
    assert new.triage.category == old.triage.category


def test_pressing_still_in_danger_twice_makes_one_new_message(center, clock, operator):
    old_id, ticket = _closed(center, clock, operator)
    before = len(center.store.messages)
    for _ in range(3):
        center.citizen_reply(ticket, "con_nguy_hiem")
    _drain(center)
    center.citizen_reply(ticket, "con_nguy_hiem")  # sự vụ mới đang mở: không thêm tin nào nữa
    _drain(center)
    assert len(center.store.messages) == before + 1
    assert len(center.store.incidents) == 2
    assert center.incident(old_id).state == S.RESOLVED


def test_still_in_danger_again_after_the_second_incident_closes(center, clock, operator):
    _, ticket = _closed(center, clock, operator)
    center.citizen_reply(ticket, "con_nguy_hiem")
    _drain(center)
    second = center.store.tickets[ticket]
    center.record_callback(second, CallbackResult.DA_AN_TOAN, "gọi lại: đã an toàn", operator)
    center.citizen_reply(ticket, "con_nguy_hiem")
    _drain(center)
    third = center.incident(center.store.tickets[ticket])
    assert third.incident_id != second
    assert third.state == S.TRIAGED
    assert center.store.messages[third.report_ids[0]].text.count(ticket) == 1  # không chồng lời dẫn


def test_still_in_danger_reopens_a_rejected_incident(center, operator, commander):
    """I6: người bác bỏ một sự vụ, tin mới nói còn nguy hiểm thì mở lại; nút trên trang tra mã cũng là tin mới."""
    r = center.ingest(MSG_A, Channel.ZALO, sender_kind=SenderKind.NAN_NHAN)
    center.record_callback(r.incident_id, CallbackResult.SAI_THONG_TIN, "không có ai kẹt", operator)
    center.review(r.incident_id, ReviewDecision(action="bac_bo", reason="gọi lại: tin sai"), commander)
    assert center.incident(r.incident_id).state == S.REJECTED
    out = center.citizen_reply(r.ticket_code, "con_nguy_hiem")
    assert center.incident(r.incident_id).state == S.TRIAGED
    assert out["message_vi"].startswith("Đã ghi nhận bạn vẫn còn nguy hiểm")


@pytest.mark.parametrize(
    ("kinds", "flagged"),
    [(["an_toan"], True), (["con_nguy_hiem"], False), (["an_toan", "con_nguy_hiem"], False)],
)
def test_reply_before_the_incident_exists_is_kept(center, operator, kinds, flagged):
    """Mã phiếu có ngay lúc nhận tin, sự vụ thì phải chờ trích xuất: bấm trả lời trong khoảng đó không được mất."""
    receipt = center.accept(MSG_A, Channel.WEB)
    for kind in kinds:
        out = center.citizen_reply(receipt.ticket_code.lower(), kind)
        assert out["status_vi"] == center.ticket_status(receipt.ticket_code)["status_vi"]
        assert out["closed"] is False
    replies = [e for e in center.ledger if e.action == "CITIZEN:REPLY"]
    assert [e.payload["kind"] for e in replies] == kinds
    assert {e.actor_id for e in replies} == {f"dan:{receipt.ticket_code}"}
    _drain(center)
    [iid] = center.store.incidents
    assert (iid in _said_safe(center, operator)) is flagged


def test_last_of_two_opposite_replies_wins(center, operator):
    """Trường hợp biên của đặc tả: "an toàn" rồi "còn nguy hiểm" thì câu sau thắng khi sự vụ chưa đóng."""
    r = center.ingest(MSG_A, Channel.ZALO, sender_kind=SenderKind.NAN_NHAN)
    center.citizen_reply(r.ticket_code, "an_toan")
    assert _said_safe(center, operator) == {r.incident_id}
    center.citizen_reply(r.ticket_code, "con_nguy_hiem")
    assert _said_safe(center, operator) == set()


# --- US4: tin theo từng người báo và mỗi lần chuyển trạng thái -----------------------------------------------------


def _reporters(center, clock) -> list[IngestResult]:
    reports = []
    for text, phone in RELATIVES:
        reports.append(center.ingest(text, Channel.ZALO, sender_kind=SenderKind.NGUOI_THAN, phone=phone))
        clock.advance(minutes=20)
    assert len({report.incident_id for report in reports}) == 1
    assert len(center.incident(reports[0].incident_id).requests) == 3
    return reports


def _new_messages(center, offset: int) -> list[CitizenMessage]:
    return [getattr(item, "message", item) for item in center.store.outbox[offset:]]


def test_each_reporter_gets_own_message(center, clock, commander, team_lead):
    reports = _reporters(center, clock)
    iid = reports[0].incident_id
    plan = center.propose_dispatch()
    center.decide_plan(plan["plan_id"], PlanDecision(approve=[iid]), commander)
    inc = center.incident(iid)
    assert inc.state == S.ASSIGNED

    offset = len(center.store.outbox)
    center.team_update(inc.assigned_team_id, iid, "nhan", team_lead)
    assert inc.state == S.EN_ROUTE
    sent = _new_messages(center, offset)
    assert len(sent) == 3
    assert len({report.ticket_code for report in reports}) == 3
    assert {(msg.contact_ref, msg.ticket_code, msg.channel) for msg in sent} == {
        (center.store.messages[report.msg_id].contact_ref, report.ticket_code, Channel.ZALO)
        for report in reports
    }
    assert all(msg.template_id in {"DOI_DANG_DEN", "DOI_DANG_DEN_ETA"} for msg in sent)
    assert all(msg.ticket_code in msg.body_vi for msg in sent)


def test_multiple_sources_without_callback_do_not_send_confirmed(center, clock):
    report, *_ = _reporters(center, clock)
    inc = center.incident(report.incident_id)

    assert not inc.has_successful_callback
    assert inc.state != S.CONFIRMED
    assert all(msg.template_id != "DA_XAC_MINH" for msg in _new_messages(center, 0))


@pytest.mark.parametrize("event", ["confirmed", "blocked"])
def test_confirmed_and_blocked_messages(center, operator, commander, team_lead, monkeypatch, event):
    # DA_XAC_MINH và PHAN_CONG_LAI có trong bộ mẫu, Vai A duyệt ngày 19/12/2026 (F16 US7).
    if event == "confirmed":
        # Dừng đồ thị ở UNCONFIRMED để gọi lại diễn ra trước khi hệ thống xếp mức.
        with monkeypatch.context() as patch:
            patch.setattr(center, "step_triage", lambda _incident_id, _msg_id=None: {})
            report = center.ingest(MSG_A, Channel.ZALO)
        iid = report.incident_id
        assert center.incident(iid).state == S.UNCONFIRMED
        offset = len(center.store.outbox)
        center.record_callback(iid, CallbackResult.XAC_NHAN, "Tổng hợp: vẫn còn kẹt.", operator)
        assert center.incident(iid).has_successful_callback
        assert any(
            entry.action == "STATE:UNCONFIRMED->CONFIRMED" for entry in center.ledger.for_incident(iid)
        )
        template = "DA_XAC_MINH"
        ticket = report.ticket_code
    else:
        iid, ticket = _assigned(center, commander)
        team_id = center.incident(iid).assigned_team_id
        center.team_update(team_id, iid, "nhan", team_lead)
        offset = len(center.store.outbox)
        center.team_update(team_id, iid, "khong_tiep_can", team_lead, note="cầu tràn bị cuốn")
        assert center.incident(iid).state == S.TRIAGED
        assert any(entry.action == "STATE:EN_ROUTE->BLOCKED" for entry in center.ledger.for_incident(iid))
        template = "PHAN_CONG_LAI"

    matching = [msg for msg in _new_messages(center, offset) if msg.template_id == template]
    assert len(matching) == 1, f"expected one {template} message"
    (message,) = matching
    assert message.ticket_code == ticket
    if event == "blocked":
        body = message.body_vi.replace(ticket, "").replace("112", "")
        assert "phút" not in body.lower()
        assert not any(char.isdigit() for char in body)


def test_one_message_per_public_transition(center, operator):
    report = center.ingest(RELATIVE_P2, Channel.ZALO, sender_kind=SenderKind.NGUOI_THAN)
    inc = center.incident(report.incident_id)
    assert inc.state == S.TRIAGED
    offset = len(center.store.outbox)
    before = len(center.ledger)

    center.record_callback(inc.incident_id, CallbackResult.DA_AN_TOAN, "Tổng hợp: đã được đưa đi.", operator)

    transitions = [entry for entry in list(center.ledger)[before:] if entry.action.startswith("STATE:")]
    assert [entry.action for entry in transitions] == ["STATE:TRIAGED->STALE", "STATE:STALE->RESOLVED"]
    assert [msg.template_id for msg in _new_messages(center, offset)] == ["XAC_NHAN_AN_TOAN"]
    replayed = center.notifier.on_transition(inc, S.TRIAGED, S.RESOLVED, transitions[-1].seq)
    assert not replayed
    assert [msg.template_id for msg in _new_messages(center, offset)] == ["XAC_NHAN_AN_TOAN"]


# --- US6: hướng dẫn trong lúc chờ, hỏi pin (AC-F16-20, AC-F16-22) -------------------------------------------------
VICTIM_UPDATE = (
    "Nuoc van dang len, ba 85 tuoi van nam liet tren mai, thon My Xuan Hoa Thinh Tay Hoa. SDT 0900000123"
)


def _sent(center, incident_id: str) -> list[str]:
    return [e.payload["template_id"] for e in center.ledger.for_incident(incident_id) if e.action == "OUTBOX"]


def test_wait_guidance_after_ack_for_life_threat(center):
    """Sự vụ mới có dấu hiệu nguy hiểm tính mạng: sau tin xác nhận, người báo nhận đúng câu hướng dẫn đã duyệt rồi câu
    hỏi pin; không có lời khuyên ngoài mẫu."""
    r = center.ingest(MSG_A, Channel.ZALO, sender_kind=SenderKind.NAN_NHAN)
    inc = center.incident(r.incident_id)
    assert inc.triage is not None
    assert any(hit.startswith("R_TINH_MANG") for hit in inc.triage.rule_hits)
    sent = _sent(center, r.incident_id)
    assert sent[0] == "TIEP_NHAN"
    assert sent.index("TIEP_NHAN") < sent.index("HUONG_DAN_CHO") < sent.index("HOI_PIN")
    contact = center.store.messages[r.msg_id].contact_ref
    [guide] = [m for m in center.store.outbox if m.template_id == "HUONG_DAN_CHO"]
    approved = CATALOGUE["HUONG_DAN_CHO"].body_vi.format(ticket=r.ticket_code)
    assert guide.body_vi.splitlines()[0] == approved
    assert (guide.contact_ref, guide.channel, guide.ticket_code) == (contact, Channel.ZALO, r.ticket_code)
    queued = {i.message.template_id: i.status for i in center.outbound.items()}
    assert queued["HUONG_DAN_CHO"] == queued["HOI_PIN"] == "cho_gui"


def test_no_wait_guidance_without_life_threat(center):
    r = center.ingest(RELATIVE_P2, Channel.ZALO, sender_kind=SenderKind.NGUOI_THAN, phone="0900000105")
    assert r.priority == Priority.P2.value
    inc = center.incident(r.incident_id)
    assert inc.triage is not None
    assert not any(hit.startswith("R_TINH_MANG") for hit in inc.triage.rule_hits)
    sent = _sent(center, r.incident_id)
    assert "TIEP_NHAN" in sent
    assert not {"HUONG_DAN_CHO", "HOI_PIN"} & set(sent)


MEDICAL_ONLY = "Bố tôi 70 tuổi đau ngực khó thở, cần cấp cứu, thôn Mỹ Xuân xã Hòa Thịnh. SĐT 0900000131"
LANDSLIDE_ONLY = "Sạt lở đất vùi nhà, 3 người ở trong, thôn Mỹ Xuân xã Hòa Thịnh. SĐT 0900000132"
FLOOD_AND_MEDICAL = "Nước đang lên, 4 người mắc kẹt trên mái, có người bị thương cần cấp cứu, thôn Mỹ Xuân xã Hòa Thịnh. SĐT 0900000133"
FLOOD_AND_LANDSLIDE = (
    "Nước đang lên, 4 người mắc kẹt trong nhà, đất sạt lở sau nhà, thôn Mỹ Xuân xã Hòa Thịnh. SĐT 0900000134"
)
FLOOD_BELOW_A_RUMBLING_HILL = "Nước đang lên, 4 người mắc kẹt trong nhà, đồi sau nhà kêu ầm ầm, thôn Mỹ Xuân xã Hòa Thịnh. SĐT 0900000135"
LIFE_DANGER_ONLY = "Có người nguy hiểm tính mạng ở thôn Mỹ Xuân xã Hòa Thịnh. SĐT 0900000136"


@pytest.mark.parametrize(
    ("text", "rules", "guided"),
    [
        (MEDICAL_ONLY, {"R_TINH_MANG_CAP_CUU_Y_TE"}, False),
        (LANDSLIDE_ONLY, {"R_TINH_MANG_SAT_LO"}, False),
        (FLOOD_AND_MEDICAL, {"R_TINH_MANG_MAC_KET_NUOC_LEN", "R_TINH_MANG_CAP_CUU_Y_TE"}, True),
        (FLOOD_AND_LANDSLIDE, {"R_TINH_MANG_MAC_KET_NUOC_LEN", "R_TINH_MANG_SAT_LO"}, False),
        (FLOOD_BELOW_A_RUMBLING_HILL, {"R_TINH_MANG_MAC_KET_NUOC_LEN"}, False),
        (LIFE_DANGER_ONLY, {"R_TINH_MANG_NOI_THANG"}, False),
    ],
    ids=["cap_cuu", "sat_lo", "ngap_va_cap_cuu", "ngap_va_sat_lo", "ngap_duoi_doi_keu", "noi_thang"],
)
def test_high_ground_advice_only_for_flood_without_landslide_signs(center, text, rules, guided):
    """Vai A chốt 24/12/2026: "lên chỗ cao nhất" không gửi khi chỉ có sạt lở hay cấp cứu, cũng không gửi khi có dấu hiệu
    sạt lở đi cùng ngập. Tin xác nhận mang mã phiếu và số 112 vẫn đi trong mọi trường hợp."""
    r = center.ingest(text, Channel.ZALO, sender_kind=SenderKind.NAN_NHAN)
    inc = center.incident(r.incident_id)
    assert inc.triage is not None
    assert {hit for hit in inc.triage.rule_hits if hit.startswith("R_TINH_MANG")} == rules
    sent = _sent(center, r.incident_id)
    assert ("HUONG_DAN_CHO" in sent) is guided
    assert sent[0] == "TIEP_NHAN"
    [ack] = [m for m in center.store.outbox if m.template_id == "TIEP_NHAN"]
    assert r.ticket_code in ack.body_vi
    assert "gọi 112" in ack.body_vi
    assert any(
        i.message.template_id == "TIEP_NHAN" and i.status == "cho_gui" for i in center.outbound.items()
    )


def test_every_life_rule_is_sorted_for_the_high_ground_advice():
    """Thêm luật tính mạng thì phải quyết định câu "lên chỗ cao nhất" có hợp với nó không; chưa quyết thì không gửi."""
    assert {code for code, _, _ in LIFE_RULES} == HIGH_GROUND_RULES | {
        "R_TINH_MANG_CAP_CUU_Y_TE",
        "R_TINH_MANG_SAT_LO",
        "R_TINH_MANG_NOI_THANG",  # chưa biết là nước, đất hay bệnh
    }


def test_battery_question_goes_to_the_person_at_risk_only(center):
    """Người thân ở xa nhận câu hướng dẫn để nhắn lại cho người đang kẹt, nhưng không bị hỏi pin: pin của máy người
    thân không phải "lần cuối thấy" của người gặp nạn."""
    r = center.ingest(MSG_B, Channel.ZALO, sender_kind=SenderKind.NGUOI_THAN, phone="0900000106")
    inc = center.incident(r.incident_id)
    assert inc.triage is not None
    assert any(hit.startswith("R_TINH_MANG") for hit in inc.triage.rule_hits)
    sent = _sent(center, r.incident_id)
    assert "HUONG_DAN_CHO" in sent
    assert "HOI_PIN" not in sent


def test_battery_asked_at_most_once(center, clock):
    """Không trả lời câu hỏi pin, quá 10 phút: tin mới của cùng người vào cùng sự vụ không kéo theo câu hỏi pin thứ hai,
    và câu hướng dẫn cũng không lặp."""
    r = center.ingest(MSG_A, Channel.ZALO, sender_kind=SenderKind.NAN_NHAN)
    assert _sent(center, r.incident_id).count("HOI_PIN") == 1
    clock.advance(minutes=11)
    center.tick()
    again = center.ingest(VICTIM_UPDATE, Channel.ZALO, sender_kind=SenderKind.NAN_NHAN)
    assert again.incident_id == r.incident_id
    sent = _sent(center, r.incident_id)
    assert sent.count("TIEP_NHAN") == 2  # người báo vẫn nhận xác nhận cho tin mới
    assert sent.count("HOI_PIN") == 1
    assert sent.count("HUONG_DAN_CHO") == 1
    assert [m.template_id for m in center.store.outbox].count("HOI_PIN") == 1
