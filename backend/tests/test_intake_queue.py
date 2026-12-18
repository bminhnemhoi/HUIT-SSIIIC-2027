from concurrent.futures import ThreadPoolExecutor
from time import monotonic

import pytest

from cuunan.domain.enums import Channel
from cuunan.service import CommandCenter, NotFoundError
from tests.test_center_flow import MSG_A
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


def test_repeated_pending_accept_returns_first_receipt(center):
    first = center.accept(MSG_A, Channel.WEB, idempotency_key="repeat-123")
    second = center.accept(MSG_A, Channel.WEB, idempotency_key="repeat-123")
    assert first == second
    assert len(center.store.messages) == 1
    assert center.run_once().ticket_code == first.ticket_code
    assert center.run_once() is None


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
