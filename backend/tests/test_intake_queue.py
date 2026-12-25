from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from time import monotonic

import pytest
from fastapi.testclient import TestClient

from cuunan.api import main as api
from cuunan.domain.enums import Channel, IncidentState, SenderKind
from cuunan.intake.queue import IntakeItem, IntakeQueue
from cuunan.service import CommandCenter, NotFoundError
from tests.test_center_flow import MSG_A, MSG_B, RELATIVE_P2
from tests.test_intake_concurrency import SLOW, GatedLlm


def test_ticket_before_ai_with_slow_model(settings, clock):
    llm = GatedLlm(gate_on=SLOW)
    center = CommandCenter(settings, client=llm, clock=clock)
    first = center.accept(MSG_A, Channel.WEB)

    with ThreadPoolExecutor(max_workers=1) as executor:
        running = executor.submit(center.run_once)
        try:
            assert llm.entered.wait(5)
            start = monotonic()
            pending = [center.accept(MSG_A, Channel.WEB) for _ in range(19)]
            assert monotonic() - start < 5
            assert all(r.msg_id in center.store.messages for r in [first, *pending])
            assert center.ticket_status(first.ticket_code)["status_vi"] == "Đã nhận"
        finally:
            llm.release.set()
        completed = [running.result(timeout=5)]
    completed.extend(center.run_once() for _ in pending)
    assert [result.msg_id for result in completed] == [r.msg_id for r in [first, *pending]]
    assert center.run_once() is None


def test_each_reporter_gets_own_ticket_on_merge(center):
    receipts = [
        center.accept(MSG_A, Channel.WEB, phone=number)
        for number in ("0900000123", "0900000124", "0900000125")
    ]
    assert len({r.ticket_code for r in receipts}) == 3
    results = [center.run_once() for _ in receipts]
    assert len({r.incident_id for r in results}) == 1
    assert [r.ticket_code for r in results] == [r.ticket_code for r in receipts]
    assert center.incident(results[0].incident_id).ticket_code == receipts[0].ticket_code
    assert [center.ticket_status(r.ticket_code)["status_vi"] for r in receipts].count(
        center.ticket_status(receipts[0].ticket_code)["status_vi"]
    ) == 3


def test_split_keeps_ticket(center, operator):
    """AC-F05-07 x F09: tách một tin ra sự vụ riêng không đổi mã phiếu của tin nào. Mã của tin đã tách trỏ sang sự vụ
    mới, mã của tin còn lại vẫn trỏ sự vụ cũ."""
    first = center.ingest(MSG_A, Channel.WEB, phone="0900000351")
    second = center.ingest(MSG_B, Channel.ZALO, phone="0900000352")
    assert first.incident_id == second.incident_id
    out = center.split_report(
        first.incident_id, second.msg_id, "Hai hộ khác nhau, đã gọi lại xác nhận", operator
    )
    new_id = out["new"]["incident_id"]
    assert new_id != first.incident_id
    assert center.store.tickets[first.ticket_code] == first.incident_id
    assert center.store.tickets[second.ticket_code] == new_id
    assert [center._receipt_for(r.msg_id).ticket_code for r in (first, second)] == [
        first.ticket_code,
        second.ticket_code,
    ]


def test_repeated_pending_accept_returns_first_receipt(center):
    first = center.accept(MSG_A, Channel.WEB, idempotency_key="repeat-123")
    second = center.accept(MSG_A, Channel.WEB, idempotency_key="repeat-123")
    assert first == second
    assert len(center.store.messages) == 1
    assert center.run_once().ticket_code == first.ticket_code
    assert center.run_once() is None


def test_a_resend_after_a_failed_ledger_write_is_taken_as_a_new_message(center, monkeypatch):
    """Ghi nhật ký hỏng lúc nhận tin: người gửi thấy lỗi và gửi lại cùng khóa. Trước đây lần gửi lại được trả "đã nhận" kèm
    mã phiếu mà không ai xử lý tin, vì khóa đã được giữ chỗ trước khi ghi được nhật ký."""
    commit = center.ledger._commit

    def disk_full(entry) -> None:
        if entry.action == "MSG:RECEIVED":
            raise OSError(28, "No space left on device")
        commit(entry)

    monkeypatch.setattr(center.ledger, "_commit", disk_full)
    with pytest.raises(OSError, match="No space"):
        center.accept(MSG_A, Channel.ZALO, idempotency_key="zalo:1")
    monkeypatch.undo()
    again = center.accept(MSG_A, Channel.ZALO, idempotency_key="zalo:1")
    done = center.run_once()
    assert done is not None
    assert done.msg_id == again.msg_id
    assert center.ticket_status(again.ticket_code)["status_vi"] != "Đã nhận"


def test_each_reporter_gets_ack_at_their_own_contact(center):
    first = center.accept(MSG_A, Channel.WEB, phone="0900000123")
    second = center.accept(MSG_A, Channel.SMS, phone="0900000124")
    center.run_once()
    center.run_once()
    acks = [m for m in center.store.outbox if m.template_id == "TIEP_NHAN"]
    assert [(m.ticket_code, m.channel) for m in acks] == [
        (first.ticket_code, Channel.WEB),
        (second.ticket_code, Channel.SMS),
    ]
    assert [center.vault.reveal(m.contact_ref) for m in acks] == ["0900000123", "0900000124"]


def test_reset_removes_pending_receipts(center, commander):
    old = center.accept(MSG_A, Channel.WEB, idempotency_key="repeat-123")
    center.reset_demo(commander)
    with pytest.raises(NotFoundError):
        center.ticket_status(old.ticket_code)
    assert center.run_once() is None
    new = center.accept(MSG_A, Channel.WEB, idempotency_key="repeat-123")
    assert new.msg_id != old.msg_id
    assert center.run_once().ticket_code == new.ticket_code


def test_failed_background_intake_retries_after_backoff(center, clock, monkeypatch, operator):
    original = center.step_extract
    calls = 0

    def fail_once(msg_id):
        nonlocal calls
        calls += 1
        if calls == 1:
            raise RuntimeError("thông tin chẩn đoán riêng")
        return original(msg_id)

    monkeypatch.setattr(center, "step_extract", fail_once)
    original_receipt = center.accept(MSG_A, Channel.WEB, idempotency_key="test-retry")
    assert center.run_once() is None
    assert center.run_once() is None
    assert calls == 1
    assert center.accept(MSG_A, Channel.WEB, idempotency_key="test-retry") == original_receipt

    clock.advance(seconds=1)
    result = center.run_once()
    assert result is not None
    assert result.msg_id == original_receipt.msg_id
    assert calls == 2
    assert center.run_once() is None
    assert [e.action for e in center.ledger].count("MSG:RECEIVED") == 1
    assert not center.failed_intake(operator)


def test_retry_is_not_put_off_for_hours_when_the_clock_steps_back(center, clock, monkeypatch):
    """Đồng hồ máy được chỉnh lùi hai giờ (đồng bộ giờ sau khi có mạng lại): lượt thử hẹn sau một giây không thành sau
    hai giờ. Trong lúc đó tin chưa có sự vụ và chưa ở hàng nào người trực nhìn thấy."""
    original = center.step_extract
    monkeypatch.setattr(center, "step_extract", lambda *_: (_ for _ in ()).throw(RuntimeError("mô hình lỗi")))
    receipt = center.accept(MSG_A, Channel.WEB)
    assert center.run_once() is None
    monkeypatch.setattr(center, "step_extract", original)
    clock.advance(hours=-2)
    result = center.run_once()
    assert result is not None
    assert result.msg_id == receipt.msg_id
    assert result.priority == "P1"


def test_repeated_background_failure_stays_visible(center, clock, monkeypatch, operator):
    existing = center.ingest(RELATIVE_P2, Channel.ZALO, sender_kind=SenderKind.NGUOI_THAN)
    calls = 0

    def always_fails(msg_id):
        nonlocal calls
        calls += 1
        raise RuntimeError("thông tin chẩn đoán riêng")

    monkeypatch.setattr(center, "step_extract", always_fails)
    receipt = center.accept(MSG_A, Channel.WEB, idempotency_key="test-failure")
    clock.advance(hours=7)
    assert center.run_once() is None
    assert center.run_once() is None
    center.tick()
    assert center.incident(existing.incident_id).state == IncidentState.TRIAGED

    clock.advance(seconds=1)
    assert center.run_once() is None
    clock.advance(seconds=1)
    assert center.run_once() is None
    assert calls == 2
    clock.advance(seconds=1)
    assert center.run_once() is None
    clock.advance(seconds=10)
    assert center.run_once() is None
    assert calls == 3

    [entry] = [e for e in center.ledger if e.action == "MSG:PROCESS_FAILED"]
    assert entry.payload == {"msg_id": receipt.msg_id, "error_type": "RuntimeError", "attempts": 3}
    [failed] = center.failed_intake(operator)
    assert failed["msg_id"] == receipt.msg_id
    assert failed["status_vi"] == "Cần xử lý tay"
    monkeypatch.setattr(api.app.state, "center", center, raising=False)
    client = TestClient(api.app)
    assert client.get("/api/intake/failed").status_code == 401
    team = {"X-Actor-Id": "doi-thu", "X-Actor-Role": "doi_truong"}
    assert client.get("/api/intake/failed", headers=team).status_code == 403
    desk = {"X-Actor-Id": "truc-thu", "X-Actor-Role": "truc_xa"}
    response = client.get("/api/intake/failed", headers=desk)
    assert response.status_code == 200
    [visible] = response.json()
    assert visible["msg_id"] == receipt.msg_id
    assert "thông tin chẩn đoán riêng" not in response.text
    assert center.accept(MSG_A, Channel.WEB, idempotency_key="test-failure") == receipt
    assert center.run_once() is None
    assert receipt.msg_id not in center.store.msg_to_incident
    center.tick()
    assert center.incident(existing.incident_id).state == IncidentState.STALE
    assert center.ledger.verify()


def test_a_message_stays_visible_when_its_failure_cannot_be_recorded(center, clock, monkeypatch, operator):
    """Đĩa đầy kéo dài: cả ba lượt lỗi, và bản ghi báo lỗi cũng không ghi được. Tin vẫn phải nằm ở "Cần xử lý tay": nó
    không còn ở hàng nào khác, nên thiếu ở đó thì không ai biết có một lời kêu cứu đang chờ."""
    receipt = center.accept(MSG_A, Channel.ZALO)

    def disk_full(_entry) -> None:
        raise OSError(28, "No space left on device")

    monkeypatch.setattr(center.ledger, "_commit", disk_full)
    for _ in range(2):
        assert center.run_once() is None
        clock.advance(seconds=10)
    with pytest.raises(OSError, match="No space"):
        center.run_once()
    monkeypatch.undo()
    assert [f["msg_id"] for f in center.failed_intake(operator)] == [receipt.msg_id]


def test_failed_intake_blocks_i5_only_for_its_incident(center, clock, monkeypatch):
    affected = center.ingest(RELATIVE_P2, Channel.ZALO, sender_kind=SenderKind.NGUOI_THAN)
    unrelated = center.ingest(
        "Nhà ông em ở xã Hòa Xuân Đông huyện Đông Hòa Phú Yên, nước vào nhà, ông cần nước uống và thuốc.",
        Channel.ZALO,
        sender_kind=SenderKind.NGUOI_THAN,
    )
    assert affected.incident_id != unrelated.incident_id

    def fail_after_fusion(incident_id, *rest):
        assert incident_id == affected.incident_id
        raise RuntimeError("lỗi khi xếp mức")

    monkeypatch.setattr(center, "step_triage", fail_after_fusion)
    receipt = center.accept(RELATIVE_P2, Channel.ZALO, sender_kind=SenderKind.NGUOI_THAN)
    assert center.run_once() is None
    clock.advance(seconds=1)
    assert center.run_once() is None
    clock.advance(seconds=2)
    assert center.run_once() is None
    assert receipt.msg_id in center.intake_queue.failed
    assert receipt.msg_id in center.incident(affected.incident_id).report_ids

    clock.advance(hours=7)
    center.tick()

    assert center.incident(affected.incident_id).state == IncidentState.TRIAGED
    assert center.incident(unrelated.incident_id).state == IncidentState.STALE
    assert [m.ticket_code for m in center.store.outbox if m.template_id == "CON_NGUY_HIEM"] == [
        unrelated.ticket_code
    ]


def test_retry_resumes_after_fusion_without_recording_report_twice(center, clock, monkeypatch):
    original = center.step_triage
    calls = 0

    def fail_once(incident_id, *rest):
        nonlocal calls
        calls += 1
        if calls == 1:
            raise RuntimeError("lỗi tạm khi xếp mức")
        return original(incident_id, *rest)

    monkeypatch.setattr(center, "step_triage", fail_once)
    receipt = center.accept(MSG_A, Channel.WEB)
    assert center.run_once() is None
    clock.advance(seconds=1)
    result = center.run_once()
    assert result is not None
    assert result.msg_id == receipt.msg_id
    assert center.incident(result.incident_id).report_ids == [receipt.msg_id]
    assert len([e for e in center.ledger if e.action == "EXTRACT"]) == 1


def test_lanes_do_not_wait_for_each_other(clock):
    """F20: làn tin chữ không thấy tin thoại, và lượt thử lại của tin thoại không chắn lượt thử của tin chữ."""
    now = clock()
    queue = IntakeQueue()
    items = {
        n: IntakeItem(f"m{n}", "b", n, None, voice=n < 4, deferred=n == 1, attempts=n in (3, 5))
        for n in range(1, 6)
    }
    queue.schedule_retry(items[3], now)
    queue.schedule_retry(items[5], now)
    for n in (1, 2, 4):
        queue.push(items[n])
    later = now + timedelta(seconds=5)
    assert len(queue) == 5
    assert [queue.pop(later, voice=False) for _ in range(3)] == [items[5], items[4], None]
    # làn thoại: lượt thử lại, tin thường, rồi người gửi dồn dập; không tin nào bị bỏ
    assert [queue.pop(later, voice=True) for _ in range(4)] == [items[3], items[2], items[1], None]
    assert len(queue) == 0
