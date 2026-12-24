"""F09 T026 (AC-F09-18): gộp tay hai sự vụ mang cờ "có thể trùng"; đảo ngược được bằng lệnh tách.

Đường đóng sự vụ bị gộp theo research.md R6 (TRIAGED → REVIEW → REJECTED do chính người gộp), xác nhận ngày 19/12/2026
(F09 T028).
"""

import pytest

from cuunan.domain.enums import (
    CallbackResult,
    Channel,
    EvidenceType,
    Hazard,
    Priority,
    SenderKind,
    SourceFlagKind,
    Vulnerable,
)
from cuunan.domain.enums import IncidentState as S
from cuunan.domain.models import SourceFlag
from cuunan.domain.state_machine import p1_overdue
from cuunan.fusion.evidence import VerificationStatus, verification_status
from cuunan.service import NotFoundError
from tests.test_center_flow import FLAG_A, FLAG_B, MSG_A, RELATIVE_P2

RANK = {Priority.P1: 0, Priority.CHO_NGUOI_DUYET: 1, Priority.P2: 2, Priority.P3: 3}


def _flagged_pair(center, phone="0900000331"):
    a = center.ingest(FLAG_A, Channel.ZALO, phone=phone)
    b = center.ingest(FLAG_B, Channel.ZALO, phone=phone)
    inc_a, inc_b = center.incident(a.incident_id), center.incident(b.incident_id)
    assert [c.incident_id for c in inc_b.possible_duplicates] == [inc_a.incident_id]
    return inc_a, inc_b


def test_manual_merge_keeps_highest_priority_and_is_reversible(center, operator):
    inc_a, inc_b = _flagged_pair(center)
    highest = min((inc_a.triage.category, inc_b.triage.category), key=RANK.__getitem__)
    old_ticket, moved = inc_a.ticket_code, list(inc_a.report_ids)
    n = len(center.ledger)

    out = center.merge_incidents(inc_b.incident_id, inc_a.incident_id, "Đã gọi lại: cùng nhà bà H.", operator)

    assert out["kept"]["incident_id"] == inc_b.incident_id
    assert out["absorbed"] == {
        "incident_id": inc_a.incident_id,
        "ticket_code": old_ticket,
        "state": "REJECTED",
    }
    assert inc_b.report_ids[-len(moved) :] == moved
    assert all(center.store.msg_to_incident[m] == inc_b.incident_id for m in moved)
    assert RANK[inc_b.triage.category] <= RANK[highest]  # không thấp hơn mức cao nhất của hai sự vụ
    assert inc_a.state == S.REJECTED
    assert inc_b.possible_duplicates == [] and inc_a.possible_duplicates == []  # noqa: PT018
    rows = list(center.ledger)[n:]
    [merge] = [e for e in rows if e.action == "MANUAL_MERGE"]
    assert merge.incident_id == inc_b.incident_id
    assert merge.actor_id == operator.actor_id
    assert merge.payload["absorbed_incident_id"] == inc_a.incident_id
    assert merge.payload["absorbed_ticket_code"] == old_ticket
    assert merge.payload["moved_report_ids"] == moved
    closing = [e for e in rows if e.incident_id == inc_a.incident_id and e.action.startswith("STATE:")]
    assert closing[-1].action == "STATE:REVIEW->REJECTED"
    assert all(e.actor_id == operator.actor_id for e in closing)
    status = center.ticket_status(old_ticket)  # mã phiếu cũ vẫn tra được
    assert status["merged_into"] == inc_b.ticket_code
    assert inc_b.ticket_code in status["status_vi"]

    back = center.split_report(inc_b.incident_id, moved[0], "Gộp nhầm, tách lại", operator)  # đảo ngược được
    assert center.incident(back["new"]["incident_id"]).report_ids == moved


def test_manual_merge_rejects_dispatching_or_wrong_role(center, operator, commander):
    from cuunan.domain.enums import ActorKind, Role
    from cuunan.domain.state_machine import Actor

    inc_a, inc_b = _flagged_pair(center, phone="0900000332")
    waiting = center.ingest("cứu với nước lên nhanh quá có em bé 2 tháng", Channel.ZALO)  # NEED_INFO
    team_lead = Actor(ActorKind.HUMAN, "doi-truong-c", Role.DOI_TRUONG)
    n = len(center.ledger)
    with pytest.raises(ValueError, match="chính nó"):
        center.merge_incidents(inc_a.incident_id, inc_a.incident_id, "cùng hộ", operator)
    with pytest.raises(ValueError, match="TRIAGED"):
        center.merge_incidents(inc_a.incident_id, waiting.incident_id, "cùng hộ", operator)
    with pytest.raises(ValueError, match="lý do"):
        center.merge_incidents(inc_a.incident_id, inc_b.incident_id, " ", operator)
    with pytest.raises(PermissionError):
        center.merge_incidents(inc_a.incident_id, inc_b.incident_id, "cùng hộ", team_lead)
    with pytest.raises(NotFoundError):
        center.merge_incidents(inc_a.incident_id, "inc-khong-co", "cùng hộ", operator)
    assert [e.action for e in list(center.ledger)[n:]] in ([], ["AUTH:TU_CHOI"])
    assert inc_a.state != S.REJECTED and inc_b.state != S.REJECTED  # noqa: PT018
    center.merge_incidents(inc_a.incident_id, inc_b.incident_id, "cùng hộ", commander)  # chi_huy được


SECOND_HOME = (
    "Nhà bà ngoại em ở thôn Phú Thứ xã Hòa Đồng huyện Tây Hòa Phú Yên, nước vào nhà, 2 người cần nước uống."
    " Em ở xa không về được."
)


def _two_relatives(center):
    a = center.ingest(RELATIVE_P2, Channel.ZALO, sender_kind=SenderKind.NGUOI_THAN, phone="0900000104")
    b = center.ingest(SECOND_HOME, Channel.ZALO, sender_kind=SenderKind.NGUOI_THAN, phone="0900000105")
    assert a.incident_id != b.incident_id
    return center.incident(a.incident_id), center.incident(b.incident_id)


def test_reporter_of_a_merged_incident_can_still_answer(center, clock, operator):
    """Người báo của sự vụ đã gộp nhận câu "còn nguy hiểm không" bằng mã cũ; câu trả lời CON phải mở lại sự vụ giữ lại,
    không thành một tin mới còn sự vụ thật thì nằm im ở STALE."""
    kept, absorbed = _two_relatives(center)
    old_ticket = absorbed.ticket_code
    center.merge_incidents(kept.incident_id, absorbed.incident_id, "cùng một nhà", operator)
    clock.advance(hours=7)
    center.tick()
    assert kept.state == S.STALE
    [asked] = [
        m for m in center.store.outbox if m.template_id == "CON_NGUY_HIEM" and m.ticket_code == old_ticket
    ]
    assert old_ticket in asked.body_vi
    sent = [
        e.incident_id
        for e in center.ledger
        if e.action == "OUTBOX" and e.payload["template_id"] == "CON_NGUY_HIEM"
    ]
    assert sent == [kept.incident_id] * 2  # nhật ký ghi tin thuộc sự vụ đang mở, không phải sự vụ đã đóng
    messages = len(center.store.messages)

    center.accept("CON", Channel.ZALO, phone="0900000105")

    assert len(center.store.messages) == messages
    assert kept.state == S.TRIAGED
    assert absorbed.state == S.REJECTED


def test_merging_a_waiting_incident_into_a_stale_one_reopens_it(center, clock, operator):
    """FR-010: tin không nói đã an toàn gộp vào sự vụ STALE thì sự vụ về hàng chờ. Gộp tay cũng vậy: sự vụ P1 vừa gộp
    không được theo sự vụ giữ lại nằm ngoài hàng điều động."""
    kept = center.incident(
        center.ingest(
            SECOND_HOME, Channel.ZALO, sender_kind=SenderKind.NGUOI_THAN, phone="0900000105"
        ).incident_id
    )
    clock.advance(hours=7)
    center.tick()
    assert kept.state == S.STALE
    urgent = center.incident(center.ingest(MSG_A, Channel.ZALO).incident_id)
    assert urgent.triage.category == Priority.P1

    center.merge_incidents(kept.incident_id, urgent.incident_id, "cùng một nhà", operator)

    assert kept.triage.category == Priority.P1
    assert kept.state == S.TRIAGED
    plan = center.propose_dispatch()
    assert [a["incident_id"] for a in plan["assignments"]] == [kept.incident_id]


def test_merging_a_located_incident_unblocks_one_that_waits_for_a_place(center, operator):
    """Sự vụ giữ lại đang chờ vị trí nhận vị trí của sự vụ bị gộp thì hết phải chờ."""
    kept = center.incident(
        center.ingest("cứu với nước lên nhanh quá có em bé 2 tháng", Channel.ZALO).incident_id
    )
    assert kept.state == S.NEED_INFO
    located = center.incident(center.ingest(MSG_A, Channel.ZALO).incident_id)

    center.merge_incidents(kept.incident_id, located.incident_id, "gọi lại: cùng một nhà", operator)

    assert kept.location.lat is not None
    assert kept.triage.category == Priority.P1
    assert kept.state == S.TRIAGED
    assert center.propose_dispatch()["assignments"][0]["incident_id"] == kept.incident_id


BATTERY_VICTIM = (
    "Tôi kẹt trên mái nhà ở thôn Phú Thứ xã Hòa Đồng huyện Tây Hòa Phú Yên, nước tới cổ, cứu tôi với"
)


def test_battery_answer_after_a_merge_goes_to_the_kept_incident(center, operator):
    """Câu hỏi pin gửi trước khi gộp, trả lời sau khi gộp: "30" là câu trả lời, không phải một lời kêu cứu mới."""
    kept = center.incident(center.ingest(MSG_A, Channel.ZALO).incident_id)
    absorbed = center.incident(
        center.ingest(
            BATTERY_VICTIM, Channel.ZALO, sender_kind=SenderKind.NAN_NHAN, phone="0900000105"
        ).incident_id
    )
    assert "HOI_PIN" in [m.template_id for m in center.store.outbox]
    center.merge_incidents(kept.incident_id, absorbed.incident_id, "gọi lại: cùng một nhà", operator)
    messages = len(center.store.messages)

    center.accept("30", Channel.ZALO, phone="0900000105")

    assert len(center.store.messages) == messages
    assert center.store.last_seen[kept.incident_id].battery_pct == 30


def test_battery_answer_after_a_split_goes_to_the_new_incident(center, operator):
    """Tin của người được hỏi pin bị tách sang sự vụ khác: phần trăm pin theo người đó, không hiện ở nhà người khác."""
    first = center.incident(center.ingest(MSG_A, Channel.ZALO, phone="0900000104").incident_id)
    second = center.incident(
        center.ingest(
            BATTERY_VICTIM, Channel.ZALO, sender_kind=SenderKind.NAN_NHAN, phone="0900000105"
        ).incident_id
    )
    report = second.report_ids[0]
    center.merge_incidents(first.incident_id, second.incident_id, "tưởng cùng một nhà", operator)
    back = center.split_report(first.incident_id, report, "gọi lại: hai nhà khác nhau", operator)

    center.accept("30", Channel.ZALO, phone="0900000105")

    assert first.incident_id not in center.store.last_seen
    assert center.store.last_seen[back["new"]["incident_id"]].battery_pct == 30


PINNED = (12.8950, 109.2600)


def _at(inc):
    return (inc.location.lat, inc.location.lon)


def test_pinned_place_of_the_absorbed_incident_is_kept(center, operator):
    """Người trực đã gọi lại và ghim đúng nhà; gộp tay không được đưa đội về tâm thôn máy đoán. Gộp nhầm rồi tách ra
    thì điểm ghim đi theo đúng nhà đó."""
    kept, absorbed = _two_relatives(center)
    guessed = _at(kept)
    report = absorbed.report_ids[0]
    center.set_location(absorbed.incident_id, *PINNED, operator, "gọi lại, người nhà chỉ trên bản đồ")

    center.merge_incidents(kept.incident_id, absorbed.incident_id, "cùng một nhà", operator)

    assert _at(kept) == PINNED

    back = center.split_report(kept.incident_id, report, "gọi lại: hai nhà khác nhau", operator)

    assert _at(kept) == guessed
    assert _at(center.incident(back["new"]["incident_id"])) == PINNED


def test_splitting_a_report_keeps_the_pinned_place(center, operator):
    """Tách một tin không thuộc nhà này: điểm người trực đã ghim cho sự vụ gốc còn nguyên, và người trực được nhắc."""
    kept, absorbed = _two_relatives(center)
    report = absorbed.report_ids[0]
    center.merge_incidents(kept.incident_id, absorbed.incident_id, "cùng một nhà", operator)
    center.set_location(kept.incident_id, *PINNED, operator, "gọi lại, người nhà chỉ trên bản đồ")

    out = center.split_report(kept.incident_id, report, "tin này của nhà khác", operator)

    assert _at(kept) == PINNED
    assert _at(center.incident(out["new"]["incident_id"])) != PINNED
    assert any("đã ghim" in w for w in out["warnings"])


def test_waiting_time_counts_from_the_first_call_after_a_merge(center, clock, operator):
    """Gộp sự vụ đã chờ lâu vào sự vụ vừa tới: người gặp nạn chờ từ tin đầu tiên, không phải từ tin mới. Đếm lại từ đầu
    thì cảnh báo P1 quá hạn đến muộn và báo cáo ghi thiếu thời gian chờ."""
    old = center.incident(center.ingest(MSG_A, Channel.ZALO).incident_id)
    first_call = old.first_reported_at
    clock.advance(minutes=100)
    new = center.incident(
        center.ingest(
            SECOND_HOME, Channel.ZALO, sender_kind=SenderKind.NGUOI_THAN, phone="0900000105"
        ).incident_id
    )
    center.merge_incidents(new.incident_id, old.incident_id, "cùng một nhà", operator)
    assert new.triage.category == Priority.P1
    assert new.first_reported_at == first_call
    assert p1_overdue(new, clock(), 60)

    third = center.ingest(
        "Thon Phu Thu xa Hoa Dong can gao", Channel.ZALO, phone="0900000106", source_ref="tin-3"
    )
    if third.incident_id != new.incident_id:
        center.merge_incidents(new.incident_id, third.incident_id, "cùng một nhà", operator)
    center.split_report(new.incident_id, third.msg_id, "nhà khác", operator)
    assert new.first_reported_at == first_call  # tách một tin khác không đếm lại từ đầu


def test_one_phone_with_two_homes_keeps_one_question_per_home(center, clock, operator):
    """Một số báo hai nhà, cả hai đã được hỏi "còn nguy hiểm không". Gộp nhầm rồi tách: "AN TOAN" không được tự tính cho
    nhà kia, phải hỏi lại là nhà nào."""
    phone = "0900000105"
    first, second = (
        center.incident(
            center.ingest(text, Channel.ZALO, sender_kind=SenderKind.NGUOI_THAN, phone=phone).incident_id
        )
        for text in (RELATIVE_P2, SECOND_HOME)
    )
    clock.advance(hours=7)
    center.tick()
    assert first.state == second.state == S.STALE
    center.record_callback(second.incident_id, CallbackResult.XAC_NHAN, "còn chờ", operator)
    report = second.report_ids[0]
    codes = {first.ticket_code, second.ticket_code}
    center.merge_incidents(first.incident_id, second.incident_id, "tưởng cùng một nhà", operator)
    back = center.split_report(first.incident_id, report, "gọi lại: hai nhà khác nhau", operator)

    asked = center.accept("AN TOAN", Channel.ZALO, phone=phone)

    assert set(asked.ticket_codes) == codes
    assert not [r for r in center.callback_queue(operator) if r["citizen_reported_safe_at"]]
    chosen = center.accept(second.ticket_code, Channel.ZALO, phone=phone)
    assert chosen.incident_id == back["new"]["incident_id"]


def test_battery_answer_after_a_split_never_lands_on_the_other_home_of_the_same_phone(center, operator):
    """Cùng một số báo thêm nhà khác, và chỉ nhà đang kẹt được hỏi pin: "5" là pin của người đang kẹt."""
    phone = "0900000105"
    other = center.incident(
        center.ingest(RELATIVE_P2, Channel.ZALO, sender_kind=SenderKind.NGUOI_THAN, phone=phone).incident_id
    )
    victim = center.incident(
        center.ingest(BATTERY_VICTIM, Channel.ZALO, sender_kind=SenderKind.NAN_NHAN, phone=phone).incident_id
    )
    report = victim.report_ids[0]
    center.merge_incidents(other.incident_id, victim.incident_id, "tưởng cùng một nhà", operator)
    back = center.split_report(other.incident_id, report, "gọi lại: hai nhà khác nhau", operator)

    center.accept("5", Channel.ZALO, phone=phone)

    assert other.incident_id not in center.store.last_seen
    assert center.store.last_seen[back["new"]["incident_id"]].battery_pct == 5


def _undo(center, kept, report, operator):
    back = center.split_report(kept.incident_id, report, "gọi lại: hai nhà khác nhau", operator)
    return center.incident(back["new"]["incident_id"])


def _reported_safe(center, operator):
    return {r["incident_id"] for r in center.callback_queue(operator) if r["citizen_reported_safe_at"]}


def test_what_people_said_follows_the_incident_and_comes_back(center, operator):
    """Kết quả gọi lại, xác nhận tại chỗ và lời báo an toàn của sự vụ bị gộp không mất khi gộp, và về đúng nhà khi tách
    ra: nhà kia không được mang nhãn "đã xác minh" hay "đã an toàn" của nhà này."""
    kept, absorbed = _two_relatives(center)
    report = absorbed.report_ids[0]
    center.record_callback(absorbed.incident_id, CallbackResult.XAC_NHAN, "còn chờ", operator)
    center.record_on_site(absorbed.incident_id, "to_truong", "đã tới xem", operator)
    center.citizen_reply(absorbed.ticket_code, "an_toan")
    spoken = {EvidenceType.GOI_LAI, EvidenceType.NGUOI_TAI_CHO}

    center.merge_incidents(kept.incident_id, absorbed.incident_id, "cùng một nhà", operator)

    assert verification_status(kept) == VerificationStatus.DA_XAC_MINH
    assert kept.independent_sources == 3  # hai người báo và tổ trưởng
    assert _reported_safe(center, operator) == {kept.incident_id}

    new = _undo(center, kept, report, operator)

    assert verification_status(new) == VerificationStatus.DA_XAC_MINH
    assert verification_status(kept) == VerificationStatus.CHUA_XAC_MINH
    assert spoken <= {e.type for e in new.evidence}
    assert not spoken & {e.type for e in kept.evidence}
    assert (kept.independent_sources, new.independent_sources) == (1, 2)
    assert _reported_safe(center, operator) == {new.incident_id}


def test_fields_edited_by_the_desk_survive_merges_and_splits(center, operator):
    """Người trực gọi lại, sửa thành 9 người và thêm người nằm liệt. Gộp với một tin khác hay tách một tin khác ra thì số
    đó vẫn còn: đội đi phải đủ chỗ."""
    kept, absorbed = _two_relatives(center)
    report = absorbed.report_ids[0]
    center.fields.edit(
        absorbed.incident_id,
        operator,
        "gọi lại: đếm lại người",
        people_count=9,
        vulnerable=[Vulnerable.NAM_LIET],
        hazards=[Hazard.NUOC_DANG],
    )

    center.merge_incidents(kept.incident_id, absorbed.incident_id, "cùng một nhà", operator)

    assert kept.people_count == 9
    assert Vulnerable.NAM_LIET in kept.vulnerable
    assert Hazard.NUOC_DANG in kept.hazards
    new = _undo(center, kept, report, operator)
    assert new.people_count == 9
    assert Vulnerable.NAM_LIET in new.vulnerable
    assert kept.people_count is None

    # nhà này bốn người, nhà kia chín: gộp nhầm rồi tách thì mỗi nhà về đúng số của mình
    center.fields.edit(kept.incident_id, operator, "gọi lại: bốn người", people_count=4)
    other = center.ingest(RELATIVE_P2, Channel.ZALO, phone="0900000107", source_ref="tin-khac")
    assert other.incident_id == kept.incident_id
    center.merge_incidents(kept.incident_id, new.incident_id, "lại tưởng cùng một nhà", operator)
    _undo(center, kept, other.msg_id, operator)
    assert kept.people_count == 9  # tin của nhà chín người còn ở đây
    assert _undo(center, kept, report, operator).people_count == 9
    assert kept.people_count == 4


def test_split_keeps_what_later_reports_added_to_an_edit(center, clock, operator):
    """Người trực sửa còn ba người, rồi một tin mới báo bảy người gộp vào. Tách một tin thứ ba ra không kéo số về ba."""
    kept, _ = _two_relatives(center)
    center.fields.edit(kept.incident_id, operator, "gọi lại: ba người", people_count=3)
    clock.advance(minutes=5)
    reports = [
        center.ingest(text, Channel.ZALO, sender_kind=SenderKind.NGUOI_THAN, phone=phone, source_ref=phone)
        for text, phone in (
            (RELATIVE_P2 + ". Nhà có 7 người", "0900000106"),
            (RELATIVE_P2, "0900000107"),
        )
    ]
    assert {r.incident_id for r in reports} == {kept.incident_id}
    assert kept.people_count == 7
    _undo(center, kept, reports[1].msg_id, operator)
    assert kept.people_count == 7
    _undo(center, kept, reports[0].msg_id, operator)
    assert kept.people_count == 3


def test_ticket_of_an_incident_merged_twice_opens_the_right_home(center, operator):
    """Tách, gộp lại rồi lại tách: mã phiếu cấp ở lần tách đầu vẫn là của nhà đó. Trước đây nó mở trạng thái của nhà kia,
    và bấm "đã an toàn" bằng mã đó ghi cho nhà kia."""
    kept, absorbed = _two_relatives(center)
    report = absorbed.report_ids[0]
    center.merge_incidents(kept.incident_id, absorbed.incident_id, "tưởng cùng một nhà", operator)
    first = _undo(center, kept, report, operator)
    code = first.ticket_code
    center.merge_incidents(kept.incident_id, first.incident_id, "lại tưởng cùng một nhà", operator)
    assert center.ticket_status(code)["merged_into"] == kept.ticket_code

    second = _undo(center, kept, report, operator)

    assert center.ticket_status(code)["merged_into"] == second.ticket_code
    center.citizen_reply(code, "an_toan")
    assert _reported_safe(center, operator) == {second.incident_id}


def test_p1_set_by_the_desk_comes_back_after_a_wrong_merge(center, operator):
    """Người trực đã nâng lên P1. Gộp nhầm rồi tách ra: không ai hạ mức, nên nhà đó vẫn ở P1 (I3)."""
    kept, absorbed = _two_relatives(center)
    report = absorbed.report_ids[0]
    assert absorbed.triage.category != Priority.P1
    center.set_priority(absorbed.incident_id, Priority.P1, "gọi lại: bà khó thở", operator)
    center.merge_incidents(kept.incident_id, absorbed.incident_id, "tưởng cùng một nhà", operator)
    assert _undo(center, kept, report, operator).triage.category == Priority.P1


def test_merging_never_lowers_the_kept_incident(center, operator):
    """AC-F09-18: mức của sự vụ giữ lại không thấp hơn mức cao nhất của hai sự vụ. Tin "nước đang rút" của sự vụ bị gộp
    làm điểm tụt xuống P3, tức là rời hàng điều động mà không ai quyết."""
    kept, absorbed = (
        center.incident(center.ingest(text, Channel.ZALO, phone=phone).incident_id)
        for text, phone in (
            (
                "Nhà tôi ở thôn Mỹ Xuân xã Hòa Thịnh huyện Tây Hòa Phú Yên, nước đang lên nhanh, vào nhà rồi, có 5 người và"
                " 2 trẻ nhỏ, cần sơ tán",
                "0900000104",
            ),
            (
                "Nhà ở thôn Phú Thứ xã Hòa Đồng huyện Tây Hòa Phú Yên, nước đang rút rồi, cần xin mì gói",
                "0900000105",
            ),
        )
    )
    assert (kept.triage.category, absorbed.triage.category) == (Priority.P2, Priority.P3)
    center.merge_incidents(kept.incident_id, absorbed.incident_id, "cùng một nhà", operator)
    assert kept.triage.category == Priority.P2
    assert kept.state == S.TRIAGED


def test_both_pinned_places_return_to_their_own_home(center, operator):
    """Hai sự vụ đều đã ghim. Gộp nhầm rồi tách tin của sự vụ GIỮ LẠI: mỗi nhà về đúng điểm đã ghim cho nó."""
    kept, absorbed = _two_relatives(center)
    own = (12.8890, 109.2580)
    report = kept.report_ids[0]
    center.set_location(kept.incident_id, *own, operator, "gọi lại")
    center.set_location(absorbed.incident_id, *PINNED, operator, "gọi lại")
    center.merge_incidents(kept.incident_id, absorbed.incident_id, "tưởng cùng một nhà", operator)
    assert _at(kept) == own
    new = _undo(center, kept, report, operator)
    assert _at(new) == own
    assert _at(kept) == PINNED


def test_flood_zone_evidence_follows_the_place_taken_from_the_merged_incident(center, operator):
    """Sự vụ giữ lại nhận vị trí trong vùng ngập thì có bằng chứng vùng ngập (luật tính mạng đọc nó); tách ra thì thôi."""
    kept, absorbed = _two_relatives(center)
    report = absorbed.report_ids[0]
    center.set_location(
        kept.incident_id, 12.9722, 109.2415, operator, "ngoài vùng ngập", source="goi_y_dia_chi"
    )

    def in_zone(inc):
        return any(e.type == EvidenceType.VUNG_NGAP and e.active for e in inc.evidence)

    center.set_location(absorbed.incident_id, *PINNED, operator, "trong vùng ngập")
    assert (in_zone(kept), in_zone(absorbed)) == (False, True)
    center.merge_incidents(kept.incident_id, absorbed.incident_id, "cùng một nhà", operator)
    assert _at(kept) == PINNED
    assert in_zone(kept)
    new = _undo(center, kept, report, operator)
    assert (in_zone(kept), in_zone(new)) == (False, True)


def test_reopened_incident_does_not_go_stale_at_the_next_tick(center, clock, operator):
    """Sự vụ giữ lại từng được gọi lại xác nhận 7 giờ trước rồi sang STALE. Gộp một sự vụ đang chờ vào thì nó về hàng chờ
    và ở lại đó, không sang STALE lần nữa ngay nhịp sau."""
    kept, _ = _two_relatives(center)
    center.record_callback(kept.incident_id, CallbackResult.XAC_NHAN, "còn chờ", operator)
    clock.advance(hours=7)
    center.tick()
    assert kept.state == S.STALE
    fresh = center.ingest(
        SECOND_HOME.replace("Phú Thứ", "Phú Diễn"),
        Channel.ZALO,
        sender_kind=SenderKind.NGUOI_THAN,
        phone="0900000109",
    )
    center.merge_incidents(kept.incident_id, fresh.incident_id, "cùng một nhà", operator)
    assert kept.state == S.TRIAGED
    clock.advance(minutes=1)
    center.tick()
    assert kept.state == S.TRIAGED


def test_low_battery_follows_the_merged_incident(center, operator):
    """Câu trả lời pin nhận trước khi gộp: cờ pin yếu theo sang sự vụ giữ lại, và về lại khi tách."""
    kept = center.incident(center.ingest(MSG_A, Channel.ZALO, phone="0900000104").incident_id)
    absorbed = center.incident(
        center.ingest(
            BATTERY_VICTIM, Channel.ZALO, sender_kind=SenderKind.NAN_NHAN, phone="0900000105"
        ).incident_id
    )
    report = absorbed.report_ids[0]
    center.accept("9", Channel.ZALO, phone="0900000105")
    center.merge_incidents(kept.incident_id, absorbed.incident_id, "cùng một nhà", operator)
    assert center.store.last_seen[kept.incident_id].battery_pct == 9
    new = _undo(center, kept, report, operator)
    assert center.store.last_seen[new.incident_id].battery_pct == 9
    assert kept.incident_id not in center.store.last_seen


def test_choice_of_ticket_asked_before_a_merge_still_works(center, clock, operator):
    """Dân trả lời "AN TOAN", hệ thống hỏi lại nhà nào, rồi người trực gộp hai nhà. Mã phiếu người đó gửi vẫn là câu trả
    lời cho sự vụ giữ lại, không thành một tin mới."""
    phone = "0900000105"
    first, second = (
        center.incident(
            center.ingest(text, Channel.ZALO, sender_kind=SenderKind.NGUOI_THAN, phone=phone).incident_id
        )
        for text in (RELATIVE_P2, SECOND_HOME)
    )
    clock.advance(hours=7)
    center.tick()
    center.record_callback(second.incident_id, CallbackResult.XAC_NHAN, "còn chờ", operator)
    asked = center.accept("AN TOAN", Channel.ZALO, phone=phone)
    assert second.ticket_code in asked.ticket_codes
    center.merge_incidents(first.incident_id, second.incident_id, "cùng một nhà", operator)
    messages = len(center.store.messages)

    chosen = center.accept(second.ticket_code, Channel.ZALO, phone=phone)

    assert chosen.incident_id == first.incident_id
    assert len(center.store.messages) == messages
    assert _reported_safe(center, operator) == {first.incident_id}


def test_kept_incident_keeps_the_newest_battery_and_the_newest_confirmation(center, clock, operator):
    """Gộp hai sự vụ cùng có câu trả lời pin và lần gọi lại xác nhận: lấy cái mới hơn, dù nó ở bên nào."""
    old, new = (
        center.incident(
            center.ingest(text, Channel.ZALO, sender_kind=SenderKind.NAN_NHAN, phone=phone).incident_id
        )
        for text, phone in ((MSG_A, "0900000104"), (BATTERY_VICTIM, "0900000105"))
    )
    center.record_callback(old.incident_id, CallbackResult.XAC_NHAN, "còn chờ", operator)
    center.accept("50", Channel.ZALO, phone="0900000104")
    clock.advance(minutes=30)
    center.record_callback(new.incident_id, CallbackResult.XAC_NHAN, "còn chờ", operator)
    center.accept("9", Channel.ZALO, phone="0900000105")
    confirmed, report = new.last_confirmed_at, new.report_ids[0]

    center.merge_incidents(old.incident_id, new.incident_id, "cùng một nhà", operator)
    assert center.store.last_seen[old.incident_id].battery_pct == 9
    assert old.last_confirmed_at == confirmed

    again = _undo(center, old, report, operator)
    center.accept("50", Channel.ZALO, phone="0900000104")
    clock.advance(minutes=5)
    center.accept("8", Channel.ZALO, phone="0900000105")
    center.merge_incidents(again.incident_id, old.incident_id, "cùng một nhà", operator)
    assert center.store.last_seen[again.incident_id].battery_pct == 8
    assert again.last_confirmed_at == confirmed


def test_what_people_said_stays_until_the_last_report_leaves(center, operator):
    """Sự vụ bị gộp có hai tin. Tách một tin ra thì kết quả gọi lại, lời báo an toàn và mã phiếu cũ còn ở sự vụ giữ lại:
    tin kia của nhà đó vẫn ở đây."""
    kept, absorbed = _two_relatives(center)
    second = center.ingest(
        SECOND_HOME, Channel.ZALO, sender_kind=SenderKind.NGUOI_THAN, phone="0900000106", source_ref="tin-hai"
    )
    assert second.incident_id == absorbed.incident_id
    center.record_callback(absorbed.incident_id, CallbackResult.XAC_NHAN, "còn chờ", operator)
    center.citizen_reply(absorbed.ticket_code, "an_toan")
    center.merge_incidents(kept.incident_id, absorbed.incident_id, "cùng một nhà", operator)

    new = _undo(center, kept, second.msg_id, operator)

    assert EvidenceType.GOI_LAI in {e.type for e in kept.evidence}
    assert EvidenceType.GOI_LAI not in {e.type for e in new.evidence}
    assert _reported_safe(center, operator) == {kept.incident_id}
    assert center.ticket_status(absorbed.ticket_code)["merged_into"] == kept.ticket_code


def test_safe_report_sent_after_a_merge_goes_with_its_own_ticket(center, clock, operator):
    """Hai người báo ở một sự vụ, rồi tách ra. Người thứ hai đã báo an toàn bằng mã của mình: cờ "người dân báo an toàn"
    và bằng chứng của lời đó là của nhà ấy, không ở lại với nhà còn đang chờ cứu."""
    kept, absorbed = _two_relatives(center)
    report = absorbed.report_ids[0]
    center.merge_incidents(kept.incident_id, absorbed.incident_id, "tưởng cùng một nhà", operator)
    clock.advance(hours=7)
    center.tick()
    assert kept.state == S.STALE
    center.accept("AN TOAN", Channel.ZALO, phone="0900000105")
    assert _reported_safe(center, operator) == {kept.incident_id}

    new = _undo(center, kept, report, operator)

    assert _reported_safe(center, operator) == {new.incident_id}
    assert EvidenceType.MAU_THUAN in {e.type for e in new.evidence}
    assert EvidenceType.MAU_THUAN not in {e.type for e in kept.evidence}


@pytest.mark.parametrize("first", ["truoc_khi_gop", "sau_khi_gop"])
@pytest.mark.parametrize("second", ["truoc_khi_gop", "sau_khi_gop"])
def test_safe_report_of_the_other_reporter_stays(center, clock, operator, first, second):
    """Cả hai người báo đều đã báo an toàn, trước hay sau lần gộp nhầm: tách ra thì mỗi nhà giữ lời báo của mình."""
    kept, absorbed = _two_relatives(center)
    report, said = absorbed.report_ids[0], {}

    def report_safe(when: str) -> None:
        for inc, at in ((absorbed, first), (kept, second)):
            clock.advance(minutes=5)
            if at == when:
                center.citizen_reply(inc.ticket_code, "an_toan")
                said[inc.incident_id] = clock().isoformat()

    report_safe("truoc_khi_gop")
    center.merge_incidents(kept.incident_id, absorbed.incident_id, "tưởng cùng một nhà", operator)
    report_safe("sau_khi_gop")
    new = _undo(center, kept, report, operator)
    rows = {r["incident_id"]: r["citizen_reported_safe_at"] for r in center.callback_queue(operator)}
    assert rows[kept.incident_id] == said[kept.incident_id]
    assert rows[new.incident_id] == said[absorbed.incident_id]


def test_safe_report_taken_back_is_not_raised_again(center, clock, operator):
    """Người báo an toàn, sau lần gộp lại báo còn nguy hiểm: tách ra không dựng lại cờ "đã an toàn" cũ."""
    kept, absorbed = _two_relatives(center)
    report = absorbed.report_ids[0]
    center.citizen_reply(absorbed.ticket_code, "an_toan")
    center.merge_incidents(kept.incident_id, absorbed.incident_id, "tưởng cùng một nhà", operator)
    clock.advance(hours=7)
    center.tick()
    center.citizen_reply(absorbed.ticket_code, "con_nguy_hiem")
    assert not _reported_safe(center, operator)
    _undo(center, kept, report, operator)
    assert not _reported_safe(center, operator)


def test_waiting_incident_is_never_merged_into_a_closed_one(center, operator):
    """Gộp vào một sự vụ đã đóng là làm người đang chờ biến khỏi hàng đợi: từ chối, sự vụ đang chờ giữ nguyên."""
    closed, waiting = _two_relatives(center)
    center.record_callback(closed.incident_id, CallbackResult.DA_AN_TOAN, "đã về nhà", operator)
    assert closed.state == S.RESOLVED
    with pytest.raises(ValueError, match="đã đóng"):
        center.merge_incidents(closed.incident_id, waiting.incident_id, "cùng hộ", operator)
    assert waiting.state == S.TRIAGED
    assert waiting.merged_into is None


def test_ticket_follows_two_merges_in_a_row(center, operator):
    """A gộp vào B, rồi B gộp vào C: mã phiếu của A mở trạng thái của C."""
    b, a = _two_relatives(center)
    c = center.incident(center.ingest(MSG_A.replace("Mỹ Xuân", "Phú Diễn"), Channel.ZALO).incident_id)
    assert c.incident_id not in (a.incident_id, b.incident_id)
    center.merge_incidents(b.incident_id, a.incident_id, "cùng một nhà", operator)
    center.merge_incidents(c.incident_id, b.incident_id, "cùng một nhà", operator)
    assert center.ticket_status(a.ticket_code)["merged_into"] == c.ticket_code


@pytest.mark.parametrize("kept_is_first", [True, False])
def test_new_report_never_reopens_the_absorbed_incident(center, clock, operator, kept_is_first):
    """Sự vụ bị gộp đã đóng: tin mới giống hệt tin của nó vào sự vụ giữ lại, không mở lại nó thành sự vụ thứ hai."""
    pair = _two_relatives(center)
    kept, absorbed = pair if kept_is_first else reversed(pair)
    text = SECOND_HOME if kept_is_first else RELATIVE_P2
    center.merge_incidents(kept.incident_id, absorbed.incident_id, "cùng một nhà", operator)
    clock.advance(minutes=10)
    again = center.ingest(
        text, Channel.ZALO, sender_kind=SenderKind.NGUOI_THAN, phone="0900000199", source_ref="nhac-lai"
    )
    assert again.incident_id != absorbed.incident_id
    assert absorbed.state == S.REJECTED


def test_confirmation_of_the_absorbed_incident_keeps_the_kept_one_waiting(center, clock, operator):
    """Sự vụ giữ lại được gọi xác nhận gần 6 giờ trước, sự vụ bị gộp vừa được gọi xong: sau khi gộp không sang STALE."""
    kept, absorbed = _two_relatives(center)
    center.record_callback(kept.incident_id, CallbackResult.XAC_NHAN, "còn chờ", operator)
    clock.advance(hours=5, minutes=55)
    center.record_callback(absorbed.incident_id, CallbackResult.XAC_NHAN, "còn chờ", operator)
    center.merge_incidents(kept.incident_id, absorbed.incident_id, "cùng một nhà", operator)
    clock.advance(minutes=10)
    center.tick()
    assert kept.state == S.TRIAGED


def test_source_flags_of_the_absorbed_incident_are_kept(center, clock, operator):
    """Cờ nguồn (F10) của sự vụ bị gộp theo tin của nó sang sự vụ giữ lại: người duyệt vẫn thấy tin nào bị nghi."""
    kept, absorbed = _two_relatives(center)
    flag = SourceFlag(kind=SourceFlagKind.DONG_LOAT, report_ids=list(absorbed.report_ids), at=clock())
    absorbed.source_flags = [flag]
    center.merge_incidents(kept.incident_id, absorbed.incident_id, "cùng một nhà", operator)
    assert kept.source_flags == [flag]
