"""F36 T076, T077, T091, T092, T093, bản cắt gọn (AC-F36-24, 25, 26, 27): bàn 113 mô phỏng, lúc nó hỏng, và trạng thái nó báo về.

Mất kết nối hay hết giờ thì thẻ thử lại với cùng khóa, bàn nhận không có hai thẻ, và hết lượt thử thì hệ thống nói thẳng
"Chưa gửi được, hãy gọi 113". Trạng thái của bàn kia không bao giờ đổi trạng thái, mức hay đội của sự vụ.
"""

from __future__ import annotations

import pytest

from cuunan.auth.permissions import RoleDeniedError
from cuunan.domain.enums import Channel, SenderKind
from cuunan.interop.handoff import build_body, idempotency_key
from cuunan.interop.models import DeskReceipt, DeskStatus, HandoffKind, PartnerHandoff
from cuunan.interop.service import FAILED_VI, MAX_ATTEMPTS
from cuunan.interop.sim import DeskError, SimulatedDesk113, canonical, digest
from cuunan.service import PlanDecision
from tests.interop.conftest import actions, desk_of
from tests.test_center_flow import MSG_A

THEFT = HandoffKind.TROM_CUOP
FAR = 61  # giây: quá mọi khoảng lùi dần


@pytest.fixture
def approved(center, operator, commander, incident_id):
    """Một thẻ đã duyệt, chưa gửi."""
    card = center.interop.propose(incident_id, THEFT, operator)[0]
    center.decide_pending(card.action_id, True, "duyệt", commander)
    return card.handoff_id


def _drain(center, clock, times: int) -> None:
    for _ in range(times):
        center.interop.pump()
        clock.advance(seconds=FAR)


# ------------------------------------------------------------------ sổ của bàn mô phỏng
def test_desk_deduplicates_by_key(center, clock, incident_id):
    desk, body = SimulatedDesk113(), build_body(center.incident(incident_id), THEFT)
    raw, key = canonical(body), idempotency_key(incident_id, 1)
    first = desk.deliver(key, raw, digest(raw), clock())
    clock.advance(seconds=9)
    again = desk.deliver(key, raw, digest(raw), clock())
    assert (again.acceptance_code, again.received_at) == (first.acceptance_code, first.received_at)
    assert (first.duplicate, again.duplicate) == (False, True)
    assert (len(desk.book), desk.book[key].deliveries) == (1, 2)
    other = desk.deliver(idempotency_key(incident_id, 2), raw, digest(raw), clock())
    assert other.acceptance_code == "MP-113-000002"


def test_desk_refuses_a_changed_or_foreign_card(center, clock, incident_id):
    desk, body = SimulatedDesk113(), build_body(center.incident(incident_id), THEFT)
    raw = canonical(body)
    with pytest.raises(DeskError, match="THAN_BI_SUA"):
        desk.deliver("k", raw + b" ", digest(raw), clock())
    extra = raw[:-1] + b', "contact_phone": "0900000123"}'
    with pytest.raises(DeskError, match="SAI_LUOC_DO"):
        desk.deliver("k", extra, digest(extra), clock())
    assert desk.book == {}
    desk.deliver("k", raw, digest(raw), clock())
    changed = canonical(body.model_copy(update={"people_count": 9}))
    with pytest.raises(DeskError, match="TRUNG_KHOA_KHAC_NOI_DUNG"):
        desk.deliver("k", changed, digest(changed), clock())


def test_nothing_here_can_claim_to_be_real(center, clock, operator, incident_id):
    """Cờ ``simulated`` là kiểu ``Literal[True]``: dựng một mã, trạng thái hay thẻ "thật" là lỗi."""
    for model in (DeskReceipt, DeskStatus, PartnerHandoff):
        assert model.model_fields["simulated"].default is True
        with pytest.raises(ValueError, match="simulated"):
            model.model_validate({"simulated": False})


# ------------------------------------------------------------------ lúc bàn kia hỏng
def test_outage_ends_in_call_113(center, clock, operator, approved):
    desk_of(center).mode = "mat_ket_noi"
    center.interop.pump()
    view = center.interop.card(approved, operator)
    assert (view.state, view.attempts) == ("dang_gui", 1)
    assert view.call_hint_vi.startswith(FAILED_VI)
    _drain(center, clock, MAX_ATTEMPTS + 3)
    view = center.interop.card(approved, operator)
    assert (view.state, view.attempts) == ("that_bai", MAX_ATTEMPTS)
    assert view.call_hint_vi == view.state_vi == "Chưa gửi được, hãy gọi 113"
    assert view.acceptance_code is None
    assert desk_of(center).book == {}
    assert actions(center).count("INTEROP:DELIVERY_ATTEMPT") == MAX_ATTEMPTS
    assert actions(center).count("INTEROP:DELIVERY_FAILED") == 1
    assert "INTEROP:HANDOFF_ACK" not in actions(center)


def test_retries_back_off(center, clock, approved):
    desk_of(center).mode = "mat_ket_noi"
    waits = []
    for _ in range(4):
        center.interop.pump()
        card = center.store.partner_handoffs[approved]
        waits.append((card.next_attempt_at - clock()).total_seconds())
        center.interop.pump()  # chưa tới giờ: không thử
        assert center.store.partner_handoffs[approved].attempts == card.attempts
        clock.advance(seconds=waits[-1])
    assert waits == [2, 4, 8, 16]


def test_lost_reply_does_not_make_two_cards(center, clock, operator, approved):
    """Bàn kia đã nhận nhưng trả lời không về: gửi lại cùng khóa, nhận lại đúng mã cũ."""
    desk_of(center).mode = "het_gio"
    _drain(center, clock, 2)
    assert center.interop.card(approved, operator).state == "dang_gui"
    desk_of(center).mode = "binh_thuong"
    center.interop.pump()
    view = center.interop.card(approved, operator)
    (entry,) = desk_of(center).book.values()
    assert (view.state, view.acceptance_code, entry.deliveries) == ("da_gui", entry.acceptance_code, 3)


@pytest.mark.parametrize(
    ("mode", "state", "attempts", "cards"),
    [
        ("trung", "da_gui", 1, 1),  # bàn kia nói đã có thẻ: xong, với mã nó đưa
        ("tu_choi", "that_bai", 1, 0),  # từ chối là lỗi hẳn, không thử lại
        ("sai_khuon", "that_bai", 2, 1),  # trả lời sai khuôn: thử lại đúng một lần
        ("mat_ket_noi", "that_bai", MAX_ATTEMPTS, 0),
        ("het_gio", "that_bai", MAX_ATTEMPTS, 1),  # bàn kia có một thẻ dù ta gửi tám lần
    ],
)
def test_adapter_handles_each_fault(center, clock, operator, approved, mode, state, attempts, cards):
    desk_of(center).mode = mode
    _drain(center, clock, MAX_ATTEMPTS + 2)
    view = center.interop.card(approved, operator)
    assert (view.state, view.attempts, len(desk_of(center).book)) == (state, attempts, cards)
    if state == "that_bai":
        assert (view.call_hint_vi, view.acceptance_code) == (FAILED_VI, None)
    else:
        assert view.acceptance_code == "MP-113-000001"


def test_unexpected_crash_of_the_desk_does_not_stop_the_tick(center, clock, operator, approved, monkeypatch):
    def broken(*_: object) -> DeskReceipt:
        raise RuntimeError("bàn kia sập")

    monkeypatch.setattr(desk_of(center), "deliver", broken)
    center.tick()
    view = center.interop.card(approved, operator)
    assert (view.state, view.attempts) == ("dang_gui", 1)
    assert center.store.partner_handoffs[approved].last_error == "LOI_KHONG_RO"


def test_card_replaced_while_it_is_being_sent_stays_failed(
    center, operator, commander, incident_id, approved, monkeypatch
):
    """Người chỉ huy duyệt bản mới đúng lúc bản cũ đang gọi bàn kia và hết giờ: bản cũ đóng một lần, không thử lại."""
    desk = desk_of(center)
    deliver = desk.deliver

    def replaced_midway(*args):
        monkeypatch.setattr(desk, "deliver", deliver)
        center.fields.edit(incident_id, operator, "đã hỏi lại", people_count=6)
        new = center.interop.propose(incident_id, THEFT, operator)[0]
        center.decide_pending(new.action_id, True, "duyệt bản mới", commander)
        raise DeskError("HET_GIO", retry=True)

    monkeypatch.setattr(desk, "deliver", replaced_midway)
    center.interop.pump()
    old = center.store.partner_handoffs[approved]
    assert (old.state, old.last_error, old.next_attempt_at) == ("that_bai", "CO_BAN_MOI", None)
    assert actions(center).count("INTEROP:DELIVERY_FAILED") == 1
    center.interop.pump()
    (entry,) = desk.book.values()
    assert entry.body is not None
    assert entry.body.people_count == 6


def test_approval_older_than_an_hour_is_not_sent(center, clock, operator, approved):
    clock.advance(minutes=61)
    center.interop.pump()
    assert center.interop.card(approved, operator).state == "that_bai"
    assert desk_of(center).book == {}


def test_proposing_again_after_failure_uses_the_same_key(
    center, clock, operator, commander, incident_id, approved
):
    """Hết lượt thử rồi đề xuất lại đúng nội dung đó: cần duyệt lại, và bàn nhận vẫn chỉ có một thẻ."""
    desk_of(center).mode = "het_gio"
    _drain(center, clock, MAX_ATTEMPTS + 1)
    desk_of(center).mode = "binh_thuong"
    again, created = center.interop.propose(incident_id, THEFT, operator)
    assert created
    assert again.state == "cho_duyet"
    center.decide_pending(again.action_id, True, "duyệt lại", commander)
    center.interop.pump()
    assert center.interop.card(again.handoff_id, operator).state == "da_gui"
    assert len(desk_of(center).book) == 1


# ------------------------------------------------------------------ trạng thái bàn kia báo
def test_desk_statuses_are_shown_as_theirs_and_only_move_forward(center, clock, operator, approved):
    center.interop.pump()
    seen = []
    for seconds in (29, 1, 90, 180, 600):
        clock.advance(seconds=seconds)
        center.interop.pump()
        seen.append([s.status for s in center.interop.card(approved, operator).statuses])
    assert seen == [
        [],
        ["da_nhan"],
        ["da_nhan", "da_dieu_luc_luong"],
        ["da_nhan", "da_dieu_luc_luong", "da_dong"],
        ["da_nhan", "da_dieu_luc_luong", "da_dong"],
    ]
    for status in center.interop.card(approved, operator).statuses:
        assert (status.source_vi, status.simulated) == ("theo 113 (mô phỏng)", True)
    logged = [e for e in center.ledger if e.action == "INTEROP:HANDOFF_STATUS"]
    assert [e.payload["status"] for e in logged] == seen[-1]


def test_statuses_out_of_order_are_ignored(center, clock, operator, approved, monkeypatch):
    center.interop.pump()
    said: list[str] = ["da_dieu_luc_luong", "da_nhan"]
    monkeypatch.setattr(
        desk_of(center),
        "statuses",
        lambda *_: [DeskStatus.model_validate({"status": s, "at": clock()}) for s in said],
    )
    center.interop.pump()
    center.interop.pump()
    assert [s.status for s in center.interop.card(approved, operator).statuses] == ["da_dieu_luc_luong"]
    said.append("da_dong")
    center.interop.pump()
    assert [s.status for s in center.interop.card(approved, operator).statuses] == [
        "da_dieu_luc_luong",
        "da_dong",
    ]
    assert actions(center).count("INTEROP:HANDOFF_STATUS") == 2


def test_partner_status_shown_not_applied(center, clock, operator, commander):
    """Sự vụ đang được đội cứu nạn lo: bàn kia báo "đã đóng" thì trạng thái, mức và đội vẫn y nguyên."""
    iid = center.ingest(
        MSG_A.replace("SĐT 0900000123", ""), Channel.ZALO, sender_kind=SenderKind.NAN_NHAN
    ).incident_id
    inc = center.incident(iid)
    if inc.hazards and any(h.value == "CAP_CUU_Y_TE" for h in inc.hazards):
        inc.hazards = [h for h in inc.hazards if h.value != "CAP_CUU_Y_TE"]
    card = center.interop.propose(iid, THEFT, operator)[0]
    center.decide_pending(card.action_id, True, "duyệt", commander)
    plan = center.propose_dispatch()
    center.decide_plan(plan["plan_id"], PlanDecision(approve=[iid]), commander)
    inc = center.incident(iid)
    before = (inc.state, inc.triage, inc.assigned_team_id, list(inc.support_team_ids))
    assert before[2] is not None
    history = len([e for e in center.ledger if e.action.startswith(("STATE", "PRIORITY", "PLAN"))])
    center.interop.pump()
    for _ in range(3):
        clock.advance(seconds=200)
        center.interop.pump()
    assert center.interop.card(card.handoff_id, operator).statuses[-1].status == "da_dong"
    inc = center.incident(iid)
    assert (inc.state, inc.triage, inc.assigned_team_id, list(inc.support_team_ids)) == before
    assert len([e for e in center.ledger if e.action.startswith(("STATE", "PRIORITY", "PLAN"))]) == history


# ------------------------------------------------------------------ chế độ của bàn mô phỏng
def test_only_commander_or_admin_changes_the_desk_and_only_in_rehearsal(center, operator, commander):
    with pytest.raises(RoleDeniedError):
        center.interop.set_desk_mode("mat_ket_noi", operator)
    view = center.interop.set_desk_mode("mat_ket_noi", commander)
    assert (view["mode"], view["simulated"]) == ("mat_ket_noi", True)
    entry = [e for e in center.ledger if e.action == "INTEROP:SIM_MODE"][-1]
    assert (entry.payload["mode"], entry.payload["simulated"]) == ("mat_ket_noi", True)
    center.settings = center.settings.model_copy(update={"cap_status": "Actual"})
    with pytest.raises(ValueError, match="dữ liệu thật"):
        center.interop.set_desk_mode("binh_thuong", commander)
