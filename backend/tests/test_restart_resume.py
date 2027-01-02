"""Tắt ngang rồi mở lại: phiên còn nguyên, tác dụng phụ xảy ra đúng một lần (F03 T011, T012, T014; AC-F03-03, AC-F03-10,
FR-008, FR-009, FR-011).

"Tắt ngang" ở đây là ``kill``: không lần ghi nốt nào. Một ca cuối làm thật với tiến trình con và ``os._exit``.
"""

from __future__ import annotations

import subprocess
import sys
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from cuunan.api import main as api
from cuunan.config import OperatingMode, Settings, get_settings
from cuunan.domain.enums import (
    ActorKind,
    CallbackResult,
    Channel,
    IncidentState,
    Priority,
    Role,
    SenderKind,
    TeamStatus,
)
from cuunan.domain.models import DecisionLogEntry
from cuunan.domain.state_machine import Actor
from cuunan.extraction.image_models import TriState, VisionFields, WaterLevel
from cuunan.extraction.vision import FakeVisionClient
from cuunan.ledger import DecisionLedger
from cuunan.modes import ModeChangeRequest
from cuunan.replay import ReplayRunner, load_scenario
from cuunan.replay.scenario import settings_for
from cuunan.service import CommandCenter, PlanDecision, ReviewDecision
from cuunan.service.durable import RESTORE_ACTION, StateMismatchError
from cuunan.service.images import ImageUpload
from tests.durable_tools import durable, kill, snapshot
from tests.intake_helpers import submit
from tests.report_data import signed_cap
from tests.test_api import CHI_HUY, TRUC
from tests.test_center_flow import MSG_A, MSG_B, MSG_OTHER_P1, RESHARE
from tests.test_image_intake import AC_F21_04, jpeg_b64
from tests.test_replay import _write_scenario
from tests.test_team_buttons import _assigned

S1 = "S1-dong-dak-lak-2025-11"
SCENE = VisionFields(
    water_level=WaterLevel.KHONG_RO,
    on_roof=TriState.KHONG_RO,
    boat_visible=TriState.KHONG_RO,
    structural_damage=TriState.KHONG_RO,
    scene_vi="ảnh mờ",
    confidence=0.2,
)


@pytest.fixture
def start(settings, clock):
    """Mở bàn trực trên cùng thư mục trạng thái; bản mở trước bị tắt ngang."""
    opened: list[CommandCenter] = []

    def open_again(**kw) -> CommandCenter:
        if opened and opened[-1].store._db is not None:  # type: ignore[attr-defined]
            kill(opened[-1])
        opened.append(CommandCenter(durable(settings), use_configured_client=False, clock=clock, **kw))
        return opened[-1]

    yield open_again
    if opened:
        kill(opened[-1])


def actions(center: CommandCenter) -> list[str]:
    return [e.action for e in center.ledger]


def empty(center: CommandCenter) -> bool:
    store = center.store
    return not any((store.messages, store.incidents, store.plans, store.outbox, store.tickets))


def restore_entry(center: CommandCenter) -> dict:
    [entry] = [e for e in center.ledger if e.action == RESTORE_ACTION][-1:]
    return entry.payload


def propose(center: CommandCenter, operator: Actor) -> tuple[str, list[str]]:
    plan = center.propose_dispatch(operator)
    return plan["plan_id"], [a["incident_id"] for a in plan["assignments"]]


@pytest.mark.parametrize("missing", [{"persist_ledger": False}, {"checkpoint_backend": "memory"}])
def test_a_durable_store_needs_its_ledger_and_checkpoints(settings, missing):
    with pytest.raises(ValidationError, match="CUUNAN_STORE_BACKEND=sqlite cần kèm"):
        durable(settings, **missing)


# ------------------------------------------------------------------ AC-F03-03
def test_resume_after_restart_side_effect_once(start, operator, commander):
    """AC-F03-03: phương án đang chờ duyệt, tắt máy, mở lại, duyệt: đúng một lệnh giao và một tin cho mỗi sự vụ."""
    center = start()
    center.ingest(MSG_A, Channel.ZALO, sender_kind=SenderKind.NAN_NHAN)
    center.ingest(MSG_OTHER_P1, Channel.ZALO, sender_kind=SenderKind.NAN_NHAN)
    plan_id, approve = propose(center, operator)
    before, plan = snapshot(center), center.store.plans[plan_id]
    assert approve

    center = start()
    assert snapshot(center) == before  # sự vụ, tin, phương án, đội, phiếu, hộp thư đi…
    assert center.store.plans[plan_id] == plan
    assert not center.store.needs_review

    center.decide_plan(plan_id, PlanDecision(approve=approve), commander)
    center = start()
    for incident_id in approve:
        inc = center.incident(incident_id)
        assert inc.state == IncidentState.ASSIGNED
        assert inc.assigned_team_id is not None
        assert center.store.teams[inc.assigned_team_id].status != TeamStatus.SAN_SANG
    done = Counter(actions(center))
    assert done["STATE:PROPOSED->ASSIGNED"] == len(approve)
    assert done["PLAN:DA_DUYET"] == 1
    assert sum(m.template_id == "DA_GIAO_DOI" for m in center.store.outbox) == len(approve)
    with pytest.raises(ValueError, match="đã có quyết định lúc"):
        center.decide_plan(plan_id, PlanDecision(approve=approve), commander)
    assert center.ledger.verify()


def test_a_team_that_could_not_get_through_is_remembered_after_restart(start, operator, commander, team_lead):
    """Đội báo không tiếp cận được, tắt máy, mở lại: lần đề xuất sau vẫn ưu tiên đội khác. Hết đội khác thì đề xuất lại
    đúng đội đó và nhật ký ghi rõ."""
    center = start()
    incident_id = center.ingest(MSG_A, Channel.ZALO, sender_kind=SenderKind.NAN_NHAN).incident_id
    plan_id, approve = propose(center, operator)
    center.decide_plan(plan_id, PlanDecision(approve=approve), commander)
    first = center.incident(incident_id).assigned_team_id
    assert first is not None
    center.team_update(first, incident_id, "nhan", team_lead)
    center.team_update(first, incident_id, "khong_tiep_can", team_lead, note="cầu tràn bị cuốn")
    assert center.store.teams[first].status == TeamStatus.SAN_SANG

    center = start()
    again = center.propose_dispatch(operator)
    assert [a["incident_id"] for a in again["assignments"]] == [incident_id]
    assert again["assignments"][0]["team_id"] != first
    assert [e for e in center.ledger if e.action == "PLAN:DE_XUAT"][-1].payload["same_team_again"] == []

    center.decide_plan(again["plan_id"], PlanDecision(approve=[]), commander)
    for team_id, team in list(center.store.teams.items()):
        if team_id != first:
            center.store.teams[team_id] = team.model_copy(update={"status": TeamStatus.DANG_LAM_NHIEM_VU})
    last = center.propose_dispatch(operator)
    assert [(a["incident_id"], a["team_id"]) for a in last["assignments"]] == [(incident_id, first)]
    entry = [e for e in center.ledger if e.action == "PLAN:DE_XUAT"][-1]
    assert entry.payload["same_team_again"] == [incident_id]


def test_resumed_review_accepts_the_decision_once(start, operator):
    """Sự vụ đang hỏi người ở REVIEW: mở lại vẫn hỏi đúng câu đó, và quyết định của người còn sau lần tắt kế tiếp."""
    incident_id = start().ingest(RESHARE, Channel.ZALO).incident_id
    center = start()
    assert incident_id in center.pending_reviews()
    assert not center.store.needs_review
    raised = ReviewDecision(action="doi_muc", priority=Priority.P1, reason="đã gọi lại, còn kẹt trên mái")
    center.review(incident_id, raised, operator)
    inc = start().incident(incident_id)
    assert inc.state == IncidentState.TRIAGED
    assert inc.triage is not None
    assert (inc.triage.category, inc.triage.decided_by) == (Priority.P1, "human")


@pytest.mark.parametrize("failing", ["PRIORITY_OVERRIDE", "STATE:REVIEW->TRIAGED"])
def test_a_review_that_fails_half_way_is_asked_again(start, operator, monkeypatch, failing):
    """Một lần ghi nhật ký hỏng giữa lúc duyệt: sự vụ vẫn ở hàng chờ duyệt và nhận quyết định sau, không kẹt ở REVIEW (không
    ai duyệt được, không phương án nào nhận) tới lần khởi động kế tiếp."""
    center = start()
    incident_id = center.ingest(RESHARE, Channel.ZALO).incident_id
    commit = center.ledger._commit

    def disk_full(entry) -> None:
        if entry.action == failing:
            raise OSError(28, "No space left on device")
        commit(entry)

    monkeypatch.setattr(center.ledger, "_commit", disk_full)
    low = ReviewDecision(action="doi_muc", priority=Priority.P3, reason="tin đăng lại")
    with pytest.raises(OSError, match="No space"):
        center.review(incident_id, low, operator)
    monkeypatch.undo()
    assert incident_id in center.pending_reviews()
    raised = ReviewDecision(action="doi_muc", priority=Priority.P1, reason="đã gọi lại, còn kẹt trên mái")
    center.review(incident_id, raised, operator)
    inc = center.incident(incident_id)
    assert inc.state == IncidentState.TRIAGED
    assert inc.triage is not None
    assert (inc.triage.category, inc.triage.override_reason) == (Priority.P1, raised.reason)


# ------------------------------------------------------------------ AC-F03-10
def test_apply_rerun_is_idempotent(start, operator, commander, monkeypatch):
    """AC-F03-10: tiến trình chết sau khi nút áp dụng đã ghi nhật ký mà kho và điểm lưu chưa kịp ghi.

    Mở lại: sự vụ về trước lệnh duyệt (chưa ai được báo là đã giao), người trực thấy nó ở hàng cần xem, phương án chỉ được
    trả về hàng chờ. Đề xuất và duyệt lại thì mỗi sự vụ có đúng một đội và người dân có đúng một tin.
    """
    center = start()
    r = center.ingest(MSG_A, Channel.ZALO, sender_kind=SenderKind.NAN_NHAN)
    plan_id, approve = propose(center, operator)
    center.store.lock.acquire()  # giữ khóa ngoài: lệnh duyệt chạy hết nhưng chưa có lần ghi kho nào
    center.decide_plan(plan_id, PlanDecision(approve=approve), commander)
    cut = len(center.ledger)

    center = start()
    inc = center.incident(r.incident_id)
    assert inc.state == IncidentState.PROPOSED
    assert not any(m.template_id == "DA_GIAO_DOI" for m in center.store.outbox)
    assert all(t.status == TeamStatus.SAN_SANG for t in center.store.teams.values())
    told = restore_entry(center)
    assert told["undone_entries"] > 0
    assert told["undone_from_seq"] + told["undone_entries"] == cut
    [item] = center.store.needs_review.values()
    assert (item.incident_id, item.reason) == (r.incident_id, "diem_luu_hong")

    with pytest.raises(ValueError, match="không duyệt được"):
        center.decide_plan(plan_id, PlanDecision(approve=approve), commander)
    center.decide_plan(plan_id, PlanDecision(), commander)
    again, approve = propose(center, operator)
    center.decide_plan(again, PlanDecision(approve=approve), commander)
    assert center.incident(r.incident_id).state == IncidentState.ASSIGNED
    assert sum(m.template_id == "DA_GIAO_DOI" for m in center.store.outbox) == 1
    assert center.ledger.verify()


def test_running_the_apply_node_twice_changes_nothing(start, operator, commander):
    """Chính nút áp dụng bị gọi lại với cùng khóa (LangGraph chạy lại nút sau ``interrupt()``)."""
    center = start()
    center.ingest(MSG_A, Channel.ZALO, sender_kind=SenderKind.NAN_NHAN)
    plan_id, approve = propose(center, operator)
    thread = center._plan_threads[plan_id]
    center.decide_plan(plan_id, PlanDecision(approve=approve), commander)
    ledger, outbox = len(center.ledger), len(center.store.outbox)
    key = f"{thread}:apply:{plan_id}"
    assert center.ledger.find(key) is not None
    center.apply_plan_decision(plan_id, {"approve": approve}, idempotency_key=key)
    inc = center.incident(approve[0])
    # F16 T029: tin "đã giao đội" đi theo lần chuyển; khóa của lần chuyển gắn với thread nên nút chạy lại không gửi nữa
    sent = [e for e in center.ledger if e.action == "OUTBOX" and e.payload["template_id"] == "DA_GIAO_DOI"]
    assert len(sent) == 1
    once = f"{thread}:DA_GIAO_DOI:{inc.incident_id}"
    assert center.notifier.on_transition(inc, IncidentState.PROPOSED, IncidentState.ASSIGNED, once) == []
    assert (len(center.ledger), len(center.store.outbox)) == (ledger, outbox)


def test_reporters_keep_their_ticket_codes_after_a_restart(start, operator):
    """F05 GĐ1, F16 T031: mỗi tin có mã phiếu riêng; biên nhận chỉ sống trong phiên, nên sau khi khởi động lại mã của
    từng người báo được lấy lại từ nhật ký bền. Tin báo trạng thái sau đó mang đúng mã người đó đã nhận."""
    center = start()
    first = center.ingest(MSG_A, Channel.ZALO, sender_kind=SenderKind.NAN_NHAN, phone="0900000201")
    second = center.ingest(MSG_B, Channel.ZALO, sender_kind=SenderKind.NGUOI_THAN, phone="0900000202")
    assert second.incident_id == first.incident_id
    assert second.ticket_code != first.ticket_code
    again = start()
    codes = {again._receipt_for(r.msg_id).ticket_code for r in (first, second)}
    assert codes == {first.ticket_code, second.ticket_code}
    seen = len(again.store.outbox)
    again.record_callback(first.incident_id, CallbackResult.DA_AN_TOAN, "Tổng hợp: đã được đưa đi.", operator)
    sent = again.store.outbox[seen:]
    assert {m.ticket_code for m in sent if m.template_id == "XAC_NHAN_AN_TOAN"} == codes


def test_split_after_a_restart_moves_the_reporter_ticket(start, operator):
    """F05 AC-F05-07 x F09: biên nhận chỉ sống trong phiên. Tách tin sau khi khởi động lại vẫn đưa mã phiếu riêng của
    tin sang sự vụ mới, để người báo tra mã thấy đúng sự vụ của mình."""
    center = start()
    first = center.ingest(MSG_A, Channel.ZALO, sender_kind=SenderKind.NAN_NHAN, phone="0900000211")
    second = center.ingest(MSG_B, Channel.ZALO, sender_kind=SenderKind.NGUOI_THAN, phone="0900000212")
    assert second.incident_id == first.incident_id
    again = start()
    out = again.split_report(
        first.incident_id, second.msg_id, "Tổng hợp: hai hộ khác nhau, đã gọi lại.", operator
    )
    new_id = out["new"]["incident_id"]
    assert again.store.tickets[second.ticket_code] == new_id
    assert again.store.tickets[first.ticket_code] == first.incident_id
    assert again._receipt_for(second.msg_id).incident_id == new_id


def test_a_failing_apply_leaves_a_plan_the_commander_can_return(start, operator, commander, monkeypatch):
    center = start()
    r = center.ingest(MSG_A, Channel.ZALO, sender_kind=SenderKind.NAN_NHAN)
    plan_id, approve = propose(center, operator)

    def broken(*_: object, **__: object) -> None:
        raise RuntimeError("lỗi giả lập")

    monkeypatch.setattr(center, "apply_plan_decision", broken)
    with pytest.raises(RuntimeError, match="lỗi giả lập"):
        center.decide_plan(plan_id, PlanDecision(approve=approve), commander)
    monkeypatch.undo()
    center.decide_plan(plan_id, PlanDecision(), commander)
    assert center.incident(r.incident_id).state == IncidentState.TRIAGED


@pytest.mark.parametrize("failing", ["PLAN:DA_DUYET", "CARD:TAO"])
def test_an_approval_that_fails_half_way_leaves_nothing_half_done(
    start, operator, commander, monkeypatch, failing
):
    """Một lần ghi nhật ký hỏng giữa lúc duyệt: trước đây sự vụ đã "có đội", đội bận, người dân được báo, mà không thẻ nào
    tới đội và phương án không duyệt lại được. Nay mọi thứ về trước lúc duyệt, như khi tiến trình tắt ngang."""
    center = start()
    r = center.ingest(MSG_A, Channel.ZALO, sender_kind=SenderKind.NAN_NHAN, phone="0900000123")
    plan_id, approve = propose(center, operator)
    team = center.store.plans[plan_id].assignments[0].team_id
    waiting = [i.idempotency_key for i in center.store.outbound.items()]
    commit = center.ledger._commit

    def disk_full(entry) -> None:
        if entry.action == failing:
            raise OSError(28, "No space left on device")
        commit(entry)

    monkeypatch.setattr(center.ledger, "_commit", disk_full)
    with pytest.raises(OSError, match="No space"):
        center.decide_plan(plan_id, PlanDecision(approve=approve), commander)
    monkeypatch.undo()
    inc = center.incident(r.incident_id)
    assert (inc.state, inc.assigned_team_id) == (IncidentState.PROPOSED, None)
    assert center.store.teams[team].status == TeamStatus.SAN_SANG
    assert center.store.plans[plan_id].status == "DE_XUAT"
    assert not center.store.cards
    assert not center.store.active_card_ids
    assert [i.idempotency_key for i in center.store.outbound.items()] == waiting
    assert [i.reason for i in center.store.needs_review.values()] == ["diem_luu_hong"]

    center.decide_plan(plan_id, PlanDecision(), commander)  # trả về hàng chờ rồi lập phương án mới
    again, approve = propose(center, operator)
    center.decide_plan(again, PlanDecision(approve=approve), commander)
    assert center.incident(r.incident_id).state == IncidentState.ASSIGNED
    assert center.store.active_card_ids.keys() == {r.incident_id}


# ------------------------------------------------------------------ FR-009: không bỏ tin
def test_a_message_cut_off_during_extraction_is_finished_after_restart(start, monkeypatch):
    center = start()
    first = center.ingest(MSG_A, Channel.ZALO, sender_kind=SenderKind.NAN_NHAN)

    def power_cut(*_: object, **__: object) -> None:
        kill(center)
        raise SystemExit

    monkeypatch.setattr(center, "step_extract", power_cut)
    with pytest.raises(BaseException):  # noqa: B017  (tiến trình đã chết: lỗi nào cũng được)
        center.ingest(MSG_OTHER_P1, Channel.SMS, idempotency_key="gui-lai", phone="0900000777")

    center = start()
    [lost] = [m for m in center.store.messages if m not in center.store.msg_to_incident]
    assert restore_entry(center)["unfinished_messages"] == 1
    assert center.resume_interrupted() == 1
    assert center.resume_interrupted() == 0
    inc = center.incident(center.store.msg_to_incident[lost])
    assert inc.incident_id != first.incident_id
    assert inc.triage is not None
    assert inc.triage.category == Priority.P1
    # người gửi bấm gửi lại với cùng khóa: nhận đúng kết quả của tin cũ, không sinh sự vụ thứ hai
    again = center.ingest(MSG_OTHER_P1, Channel.SMS, idempotency_key="gui-lai", phone="0900000777")
    assert again.incident_id == inc.incident_id
    assert len(center.store.incidents) == 2
    contact = center.store.messages[lost].contact_ref
    assert contact is not None
    assert center.vault.reveal(contact) == "0900000777"


def test_a_message_that_fails_again_goes_to_a_person(start, monkeypatch):
    center = start()
    monkeypatch.setattr(center, "step_extract", lambda *_, **__: (_ for _ in ()).throw(SystemExit()))
    with pytest.raises(BaseException):  # noqa: B017
        center.ingest(MSG_A, Channel.ZALO)
    center = start()
    monkeypatch.setattr(
        center, "step_extract", lambda *_, **__: (_ for _ in ()).throw(RuntimeError("vẫn lỗi"))
    )
    assert center.resume_interrupted() == 0
    [item] = center.store.needs_review.values()
    assert (item.incident_id, item.reason) == (None, "diem_luu_hong")
    assert len(center.store.messages) == 1
    [row] = center.needs_review.rows("truc-xa-b")
    assert "thôn Mỹ Xuân" in row["text_redacted"]
    assert row["incident_id"] is None

    center = start()  # lần mở sau chạy được: mục tự đóng, sự vụ P1 vào hàng chờ điều đội
    assert center.resume_interrupted() == 1
    assert [i.status for i in center.store.needs_review.values()] == ["da_dong"]
    [inc] = center.store.incidents.values()
    assert inc.state == IncidentState.TRIAGED


def test_images_waiting_for_a_description_are_taken_up_again(start, monkeypatch):
    center = start()
    monkeypatch.setattr(center.images, "submit", lambda *_: None)  # chết trước khi mô tả
    r = center.ingest(AC_F21_04, Channel.ZALO, images=[ImageUpload("image/jpeg", jpeg_b64())])
    assert set(center.images.status.values()) == {"cho_mo_ta"}
    center = start(vision_client=FakeVisionClient([SCENE]))
    assert len(center.images.attachments) == 1
    center.resume_interrupted()
    assert "cho_mo_ta" not in center.images.status.values()
    assert center.store.msg_to_incident[r.msg_id] == r.incident_id


# ------------------------------------------------------------------ FR-011: không đoán
def test_corrupt_checkpoint_goes_to_needs_review(start, operator, commander):
    """Tệp điểm lưu hỏng hẳn: bàn trực vẫn mở, tệp cũ được cất, sự vụ đang chờ vào hàng "Cần người xem"."""
    center = start()
    r = center.ingest(MSG_A, Channel.ZALO, sender_kind=SenderKind.NAN_NHAN)
    plan_id, approve = propose(center, operator)
    kill(center)
    path = center.settings.state_dir / "checkpoints.sqlite"
    for suffix in ("-wal", "-shm"):
        path.with_name(path.name + suffix).unlink(missing_ok=True)
    path.write_bytes(b"\0 hong " * 2000)

    center = start()
    assert list(path.parent.glob("checkpoints.sqlite.hong-*"))
    [item] = center.store.needs_review.values()
    assert (item.incident_id, item.reason) == (r.incident_id, "diem_luu_hong")
    assert center.incident(r.incident_id).state == IncidentState.PROPOSED  # không tự đổi trạng thái
    with pytest.raises(ValueError, match="không duyệt được"):
        center.decide_plan(plan_id, PlanDecision(approve=approve), commander)

    center = start()  # tắt lần nữa: phương án vẫn chỉ được trả về, không thêm mục thứ hai
    assert len(center.store.needs_review) == 1
    center.decide_plan(plan_id, PlanDecision(), commander)
    assert center.incident(r.incident_id).state == IncidentState.TRIAGED


def test_a_lost_review_checkpoint_asks_again(start, operator):
    center = start()
    incident_id = center.ingest(RESHARE, Channel.ZALO).incident_id
    center.checkpointer.delete_thread(f"review:{incident_id}")
    center = start()
    assert [i.reason for i in center.store.needs_review.values()] == ["diem_luu_hong"]
    assert incident_id in center.pending_reviews()
    choice = ReviewDecision(action="doi_muc", priority=Priority.P3, reason="đã đọc lại tin gốc")
    center.review(incident_id, choice, operator)
    assert center.incident(incident_id).state == IncidentState.TRIAGED


def test_a_replaced_ledger_is_refused(start):
    """Kho còn mà nhật ký bị thay: sự vụ sẽ không có dấu vết quyết định, nên bàn trực không tự mở tiếp."""
    center = start()
    center.ingest(MSG_A, Channel.ZALO)
    kill(center)
    for path in center.settings.state_dir.glob("ledger.sqlite3*"):
        path.unlink()
    with pytest.raises(StateMismatchError, match=r"cuunan\.ops\.reset"):
        CommandCenter(center.settings, use_configured_client=False)


# ------------------------------------------------------------------ trạng thái an toàn và làm mới
def test_the_automation_stop_stays_on_after_restart(start, commander):
    """Khởi động lại không phải là cách bật lại tự động hóa: chỉ người chỉ huy bật (POL-024)."""
    center = start()
    center.automation.stop("đề xuất sai liên tiếp", commander)
    center = start()
    assert center.automation.stopped
    with pytest.raises(Exception, match="dừng"):
        center.propose_dispatch(commander)


def test_mode_returns_to_the_configured_one_after_restart(start, commander):
    """AC-F19-10: khởi động lại thì về chế độ cấu hình. Lần đổi trước đó vẫn ở nhật ký và không bị coi là thao tác dở."""
    center = start()
    center.ingest(MSG_A, Channel.ZALO, sender_kind=SenderKind.NAN_NHAN)
    assert center.mode == OperatingMode.OFFLINE
    switch = ModeChangeRequest(
        from_mode=OperatingMode.OFFLINE, to_mode=OperatingMode.DEGRADED, reason="có mạng lại"
    )
    center.modes.change(switch, commander)
    assert center.mode == OperatingMode.DEGRADED
    center = start()
    assert center.mode == OperatingMode.OFFLINE
    entry = restore_entry(center)
    assert (entry["undone_entries"], entry["flagged_incidents"]) == (0, [])
    assert actions(center).count("MODE:KHOI_DONG") == 2
    assert actions(center).count("MODE:DOI") == 1
    assert center.ledger.verify()


def test_demo_reset_clears_the_disk(start, settings):
    center = start()
    center.ingest(MSG_A, Channel.ZALO)  # có số 0900000123
    boss = Actor(ActorKind.HUMAN, "quan-tri-d", Role.QUAN_TRI)
    center.reset_demo(boss)
    assert len(center.vault) == 0
    center = start()
    assert empty(center)
    kill(center)
    for name in ("store.sqlite", "vault.sqlite"):
        for path in center.settings.state_dir.glob(f"{name}*"):
            assert b"0900000123" not in path.read_bytes()


def test_a_reset_cut_short_is_completed_at_startup(start, monkeypatch):
    """Nhật ký đã mở chuỗi mới mà kho chưa kịp xóa: lần khởi động sau xóa nốt, không dựng lại dữ liệu vừa bị bỏ."""
    center = start()
    center.ingest(MSG_A, Channel.ZALO)

    def power_cut(*_: object) -> None:
        raise SystemExit

    monkeypatch.setattr(center.store, "reset", power_cut)
    center.store.lock.acquire()
    with pytest.raises(SystemExit):
        center.reset_demo(Actor(ActorKind.HUMAN, "quan-tri-d", Role.QUAN_TRI))
    center = start()
    assert empty(center)
    assert len(center.vault) == 0
    assert actions(center)[0] == "LEDGER:CHUOI_MOI"


# ------------------------------------------------------------------ S1: khởi động lại không đổi kết quả
def _play(center_at, scenario, clock, restart_every: int | None) -> CommandCenter:
    center = center_at()
    for i, m in enumerate(scenario.messages):
        if restart_every and i and i % restart_every == 0:
            center = center_at()
        clock.t = scenario.at(m)
        center.ingest(m.text, m.channel, sender_kind=m.sender_kind, source_ref=m.msg_id)
        center.tick()
    return center


def _outcome(center: CommandCenter) -> tuple[dict, list[str], Counter]:
    """Kết quả không phụ thuộc mã ngẫu nhiên: nhóm tin theo sự vụ, trạng thái và mức; trình tự nhật ký; tin gửi dân."""
    ref = {m.msg_id: m.source_ref for m in center.store.messages.values()}
    groups = {
        frozenset(ref[r] for r in inc.report_ids): (
            inc.state,
            inc.triage.category if inc.triage else None,
            round(inc.credibility, 6),
            inc.people_count,
        )
        for inc in center.store.incidents.values()
    }
    log = [
        a for a in actions(center) if a not in {RESTORE_ACTION, "MODE:KHOI_DONG"}
    ]  # mỗi lần mở máy một dòng
    return groups, log, Counter(m.template_id for m in center.store.outbox)


@pytest.mark.skipif(not (get_settings().data_dir / "scenarios" / S1).is_dir(), reason="chưa có S1")
def test_restarts_during_s1_do_not_change_the_outcome(tmp_path, clock):
    """Phát S1 một mạch và phát S1 với bảy lần tắt ngang cho cùng sự vụ, mức, gộp trùng, nhật ký và tin gửi dân."""
    base = get_settings()
    scenario = load_scenario(base.data_dir, S1)
    plain = settings_for(base, scenario).model_dump() | {
        "llm_provider": "none",
        "llm_cache_path": tmp_path / "llm.json",
        "media_dir": tmp_path / "media",
        "vision_cache": tmp_path / "vision.json",
    }
    opened: list[CommandCenter] = []

    def restarting() -> CommandCenter:
        if opened:
            expected = snapshot(opened[-1])
            kill(opened[-1])
        settings = durable(Settings.model_validate(plain | {"state_dir": tmp_path / "ben"}))
        opened.append(CommandCenter(settings, use_configured_client=False, clock=clock))
        if len(opened) > 1:
            assert snapshot(opened[-1]) == expected
        return opened[-1]

    def steady() -> CommandCenter:
        settings = Settings.model_validate(
            plain
            | {"state_dir": tmp_path / "thuong", "store_backend": "memory", "checkpoint_backend": "memory"}
            | {"persist_ledger": False}
        )
        return CommandCenter(settings, use_configured_client=False, clock=clock)

    once = _outcome(_play(steady, scenario, clock, None))
    cut = _outcome(_play(restarting, scenario, clock, 10))
    assert len(opened) >= 7
    assert cut[0] == once[0]
    assert cut[1] == once[1]
    assert cut[2] == once[2]
    assert opened[-1].ledger.verify()
    kill(opened[-1])


def test_the_scenario_clock_continues_after_restart(settings):
    """Dữ liệu phát lại mang giờ năm 2025. Mở lại mà theo giờ máy thì mọi P1 thành "quá hạn" ngay."""
    _write_scenario(settings.data_dir)
    scenario = load_scenario(settings.data_dir, "T1")
    center = CommandCenter(durable(settings), use_configured_client=False)
    ReplayRunner(center).run_sync(scenario)
    ended = center.now()
    alerts = actions(center).count("ALERT:P1_QUA_HAN")
    kill(center)
    center = CommandCenter(durable(settings), use_configured_client=False)
    try:
        assert center.data_scenario == "T1"
        assert timedelta(0) <= center.now() - ended + timedelta(seconds=6) < timedelta(minutes=2)
        center.tick()
        assert actions(center).count("ALERT:P1_QUA_HAN") == alerts
    finally:
        kill(center)


# ------------------------------------------------------------------ qua API và tiến trình thật
def test_periodic_tick_while_plan_waiting(settings, monkeypatch):
    """AC-F03-15, I4: một phương án đang chờ duyệt không chặn tác vụ định kỳ; mở lại ứng dụng thì vẫn vậy."""
    fast = durable(settings, tick_interval_s=0.05)
    monkeypatch.setattr(api, "get_settings", lambda: fast)
    with TestClient(api.app) as client:
        submit(client, {"text": MSG_A})
        plan = client.post("/api/dispatch/propose", headers=TRUC).json()
        ticks: list[float] = []
        center = client.app.state.center  # type: ignore[attr-defined]
        real = center.tick
        monkeypatch.setattr(center, "tick", lambda: (ticks.append(time.monotonic()), real())[1])
        deadline = time.monotonic() + 10
        while len(ticks) < 3 and time.monotonic() < deadline:
            time.sleep(0.02)
        assert len(ticks) >= 3
        health = client.get("/health").json()
        assert (health["store_durable"], health["store_write_ok"]) == (True, True)
    with TestClient(api.app) as client:  # tắt đúng cách rồi mở lại
        approve = [a["incident_id"] for a in plan["assignments"]]
        url = f"/api/dispatch/{plan['plan_id']}/decision"
        assert client.post(url, json={"approve": approve}, headers=CHI_HUY).status_code == 200
        second = client.post(url, json={"approve": approve}, headers=CHI_HUY)
        assert second.status_code == 409
        assert second.json()["code"] == "PLAN:DA_CO_QUYET_DINH"


_CHILD = """
import os, sys
from cuunan.config import Settings
from cuunan.domain.enums import ActorKind, Channel, Role
from cuunan.domain.state_machine import Actor
from cuunan.service import CommandCenter

center = CommandCenter(Settings.model_validate_json(sys.stdin.read()), use_configured_client=False)
r = center.ingest(sys.argv[1], Channel.ZALO)
plan = center.propose_dispatch(Actor(ActorKind.HUMAN, "truc-xa-b", Role.TRUC_XA))
print(r.incident_id, plan["plan_id"], flush=True)
os._exit(9)
"""


def test_a_killed_process_is_resumed_by_the_next_one(settings, commander):
    """Tiến trình thật chết bằng ``os._exit`` (không ``finally``, không ``atexit``); tiến trình này duyệt tiếp."""
    made = durable(settings)
    child = subprocess.run(
        [sys.executable, "-X", "utf8", "-c", _CHILD, MSG_A],
        input=made.model_dump_json(),
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=120,
        cwd=Path(__file__).resolve().parents[1],
        check=False,
    )
    assert child.returncode == 9, child.stderr
    incident_id, plan_id = child.stdout.split()[-2:]
    center = CommandCenter(made, use_configured_client=False)
    try:
        center.decide_plan(plan_id, PlanDecision(approve=[incident_id]), commander)
        assert center.incident(incident_id).state == IncidentState.ASSIGNED
        assert Counter(actions(center))["STATE:PROPOSED->ASSIGNED"] == 1
    finally:
        center.close()


def test_a_resend_before_the_resume_does_not_strand_the_message(start, monkeypatch):
    """Tin dở dang mà người gửi bấm gửi lại ngay khi máy vừa mở: vẫn được xử lý trong lần chạy này."""
    center = start()
    monkeypatch.setattr(center, "step_extract", lambda *_, **__: (_ for _ in ()).throw(SystemExit()))
    first = center.accept(MSG_A, Channel.WEB, idempotency_key="khoa-gui-lai")
    with pytest.raises(SystemExit):
        center.run_once()
    center = start()
    again = center.accept(MSG_A, Channel.WEB, idempotency_key="khoa-gui-lai")
    new = center.accept(MSG_OTHER_P1, Channel.WEB)
    assert again.ticket_code == first.ticket_code
    with ThreadPoolExecutor(max_workers=1) as pool:
        resuming = pool.submit(center.resume_interrupted)
        while center.run_once() is not None:  # tin mới nhận số thứ tự trước nên không chờ tin dở dang
            pass
        assert resuming.result(timeout=30) == 1  # chỉ tin dở dang; tin mới ở hàng của tiến trình nền
    assert center.store.msg_to_incident.keys() == {first.msg_id, new.msg_id}


def test_ticket_of_an_unfinished_message_is_known_right_after_a_restart(start):
    """Mã phiếu đã đưa cho người dân không thành "không tìm thấy" trong lúc tin chờ được xử lý lại."""
    center = start()
    receipt = center.accept(MSG_A, Channel.WEB)
    before = center.ticket_status(receipt.ticket_code)
    center = start()
    assert center.ticket_status(receipt.ticket_code) == before


def test_a_safe_reply_given_while_waiting_survives_a_restart(start, operator):
    """F16 AC-F16-26: người dân báo an toàn khi tin còn chờ, máy chủ tắt rồi mở lại: sự vụ lập sau đó vẫn mang cờ."""
    center = start()
    receipt = center.accept(MSG_A, Channel.WEB)
    center.citizen_reply(receipt.ticket_code, "an_toan")
    center = start()
    assert center.resume_interrupted() == 1
    [iid] = center.store.incidents
    [row] = [r for r in center.callback_queue(operator) if r["incident_id"] == iid]
    assert row["citizen_reported_safe_at"] is not None


def test_a_revoked_card_is_still_announced_after_a_restart(start, commander, team_lead):
    """Đội đang giữ thẻ, thẻ bị thu hồi rồi máy tắt trước lượt gửi: mở lại vẫn báo THU HỒI, đúng một lần."""
    center = start()
    iid, team = _assigned(center, commander)
    [card] = center.store.cards.values()
    assert card.channel_version == 1  # đội đã nhận thẻ
    center.team_update(team, iid, "nhan", team_lead)
    center.team_channel.available = False  # type: ignore[union-attr]
    center.team_update(team, iid, "khong_tiep_can", team_lead, "nước chảy xiết")
    center.deliver_cards()
    center = start()
    center.deliver_cards()
    assert [(m.kind, m.card_id) for m in center.team_channel.sent] == [("thu_hoi", card.card_id)]  # type: ignore[union-attr]
    center = start()
    center.deliver_cards()
    assert not center.team_channel.sent  # type: ignore[union-attr]


def test_a_ledger_entry_written_while_the_store_is_saved_does_not_lock_the_desk_out(start, monkeypatch):
    """Luồng trích xuất ghi nhật ký ngoài khóa kho (POL-003): bản ghi chen vào đúng lúc kho chép "nhật ký đã tới đâu" thì lần
    mở sau vẫn mở được."""
    center = start()
    center.ingest(MSG_A, Channel.ZALO)
    ledger, count = center.ledger, DecisionLedger.__len__
    late: list[DecisionLogEntry] = []

    def count_then_another_thread_writes(self: DecisionLedger) -> int:
        n = count(self)
        if self is ledger and not late:
            late.append(ledger.append(actor_kind=ActorKind.SYSTEM, actor_id="luong-khac", action="THU"))
        return n

    monkeypatch.setattr(DecisionLedger, "__len__", count_then_another_thread_writes)
    with center.store.lock:
        pass  # nhả khóa là ghi kho
    monkeypatch.undo()
    assert late
    center = start()
    assert [i.state for i in center.store.incidents.values()] == [IncidentState.TRIAGED]
    assert restore_entry(center)["undone_from_seq"] == late[0].seq


def test_a_save_survives_an_image_being_stored_by_another_thread(start, monkeypatch):
    """Ảnh được lưu ngoài khóa kho và ghi vào bảng dấu vân tay đúng lúc kho đang chép bảng đó: lần ghi không được hỏng."""
    center = start()
    center.images._prints["img-a"] = (1, 2)
    part = center.store._parts["image_prints"]  # type: ignore[attr-defined]
    doc, seen = part._doc, []

    def another_thread_adds_one(value: object) -> str:
        if not seen:
            seen.append(value)
            center.images._prints["img-b"] = (3, 4)
        return doc(value)

    monkeypatch.setattr(part, "_doc", another_thread_adds_one)
    with center.store.lock:
        pass  # nhả khóa là ghi kho
    assert seen
    assert center.store.write_ok


def test_household_links_survive_restart(start):
    """F38: liên kết hộ–sự vụ và trạng thái trước lần gắn còn nguyên sau khi tắt ngang; gỡ gắn vẫn khôi phục đúng."""
    from cuunan.domain.households import HouseholdState
    from cuunan.domain.models import ReportedLocation
    from tests.test_household_review import hh, load

    center = start()
    load(center, hh("GAN", at=(12.89036, 109.2600)))
    r = center.ingest(
        MSG_A,
        Channel.WEB,
        reported_location=ReportedLocation(lat=12.8900, lon=109.2600, accuracy_m=10, source="pin"),
    )
    assert [lk.household_id for lk in center.households.links_for(r.incident_id)] == ["GAN"]
    center = start()
    (link,) = center.households.links_for(r.incident_id)
    assert (link.household_id, link.method) == ("GAN", "khoang_cach")
    assert center.households.current_state("GAN") == HouseholdState.CAN_HO_TRO
    truc = Actor(ActorKind.HUMAN, "truc-xa-b", Role.TRUC_XA)
    assert center.households.unlink(r.incident_id, "GAN", truc, "ghép nhầm nhà bên") == HouseholdState.CHUA_RO


def test_waiting_check_requests_survive_restart_and_closed_ones_do_not_come_back(start):
    """F12 T047: đề nghị đang chờ còn sau khi tắt ngang; đề nghị đã hết việc thì không sống lại."""
    from cuunan.domain.households import HouseholdState, StatusSource
    from tests.test_household_review import hh, load

    truc = Actor(ActorKind.HUMAN, "truc-xa-b", Role.TRUC_XA)
    center = start()
    svc = load(center, hh("CHO"), hh("XONG"))
    waiting, _ = svc.request_check("CHO", truc, "gọi không được")
    svc.request_check("XONG", truc, "")
    center = start()
    assert len(center.households.pending_requests()) == 2
    center.households.write_status("XONG", HouseholdState.DA_SO_TAN, StatusSource.DIEM_SO_TAN, truc)
    center = start()
    assert center.households.pending_requests() == [waiting]


def test_area_check_survives_restart(start):
    """F38 US6: ô đã có sự vụ khảo sát đang mở vẫn trả sự vụ đó sau khi tắt ngang (không tạo sự vụ thứ hai)."""
    from cuunan.geo.grid import cell_id, cell_of

    cid = cell_id(cell_of(12.8800, 109.2500))
    truc = Actor(ActorKind.HUMAN, "truc-xa-b", Role.TRUC_XA)
    center = start()
    center.silence.load_cells({cid: 35}, source="tong_hop")
    iid, created = center.create_area_check(cid, truc)
    assert created
    center = start()
    center.silence._cells.update(
        {cell_of(12.8800, 109.2500): 35}
    )  # lớp số nhà của đồ gá không nằm trong tệp kịch bản
    assert center.create_area_check(cid, truc) == (iid, False)


# ------------------------------------------------------------------ đợt CAP (F17 R5)
def test_the_cap_series_continues_after_a_restart(start, commander):
    """Bản CAP sau khi khởi động lại vẫn là ``Update`` trỏ bản đã phát hành trước đó, kể cả khi kho được ghi bởi bản cũ
    (một đợt duy nhất, khóa ``last``)."""
    center = start()
    center.ingest(MSG_A, Channel.ZALO, sender_kind=SenderKind.NAN_NHAN)
    signed_cap(center, commander)
    [first] = center._last_caps.values()
    center = start()
    assert list(center._last_caps.values()) == [first]
    assert center.create_report(commander).cap.references == [first.reference]
    rows = center.durable._session()
    rows["cap"] = {"last": first.model_dump(mode="json"), "ids": [], "released": []}
    center._last_caps.clear()
    center.durable._restore_session(rows)
    assert center._last_caps == {"": first}


def test_a_cleared_overdue_alert_stays_cleared_after_a_restart(start, clock, commander, team_lead):
    """I4: P1 quay lại hàng chờ trước khi máy tắt thì bản mở sau vẫn cảnh báo quá hạn lần nữa."""
    center = start()
    r = center.ingest(MSG_A, Channel.ZALO)
    clock.advance(minutes=center.settings.p1_escalation_minutes + 1)
    assert center.tick() == [r.incident_id]
    plan = center.propose_dispatch(commander)
    center.decide_plan(plan["plan_id"], PlanDecision(approve=[r.incident_id]), commander)
    team = center.incident(r.incident_id).assigned_team_id
    center.team_update(team, r.incident_id, "nhan", team_lead)
    center.team_update(team, r.incident_id, "khong_tiep_can", team_lead, "nước chảy xiết")
    center = start()
    assert center.tick() == [r.incident_id]
    assert center.tick() == []
