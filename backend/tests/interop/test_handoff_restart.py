"""F36 T012, T014, bản cắt gọn (AC-F36-24, 26): tắt máy giữa lúc duyệt và lúc gửi thì thẻ vẫn tới bàn kia đúng một lần."""

from __future__ import annotations

from collections.abc import Callable, Iterator

import pytest

from cuunan.interop.models import HandoffKind
from cuunan.service import CommandCenter
from tests.durable_tools import durable, kill, snapshot
from tests.interop.conftest import actions, desk_of

THEFT = HandoffKind.TROM_CUOP


@pytest.fixture
def boot(settings, clock) -> Iterator[Callable[[], CommandCenter]]:
    """Mở bàn trực trên kho bền; gọi lại thì bản trước bị tắt ngang."""
    opened: list[CommandCenter] = []

    def run() -> CommandCenter:
        if opened:
            kill(opened.pop())
        opened.append(CommandCenter(durable(settings), use_configured_client=False, clock=clock))
        return opened[-1]

    yield run
    for center in opened:
        kill(center)


@pytest.fixture
def approved(boot, report, operator, commander) -> tuple[CommandCenter, str]:
    center = boot()
    card = center.interop.propose(report(center), THEFT, operator)[0]
    center.decide_pending(card.action_id, True, "duyệt", commander)
    return center, card.handoff_id


def test_restart_between_approval_and_sending_delivers_once(boot, approved, clock, operator, commander):
    before, handoff_id = approved
    assert desk_of(before).book == {}
    center = boot()
    assert center.interop.card(handoff_id, operator).state == "da_duyet"
    center.tick()
    sent = center.interop.card(handoff_id, operator)
    assert (sent.state, sent.approved_by) == ("da_gui", commander.actor_id)
    (entry,) = desk_of(center).book.values()
    assert entry.deliveries == 1
    again = boot()  # khởi động nữa: không gửi lại
    for _ in range(3):
        again.tick()
        clock.advance(seconds=30)
    (entry,) = desk_of(again).book.values()
    assert entry.deliveries == 1
    assert actions(again).count("INTEROP:HANDOFF_SENT") == 1
    assert again.interop.card(handoff_id, operator).acceptance_code == entry.acceptance_code
    assert again.ledger.verify()


def test_restart_after_the_desk_took_it_but_before_we_knew(boot, approved, clock, operator, monkeypatch):
    """Tắt ngang đúng lúc bàn kia vừa nhận: lần sau gửi lại cùng khóa, bàn kia vẫn chỉ có một thẻ."""
    center, handoff_id = approved
    monkeypatch.setattr(center.interop, "_received", lambda *_: None)
    center.interop.pump()
    assert len(desk_of(center).book) == 1
    center.store.commit()
    center = boot()
    assert center.interop.card(handoff_id, operator).state == "dang_gui"
    center.tick()
    (entry,) = desk_of(center).book.values()
    assert entry.deliveries == 2
    assert center.interop.card(handoff_id, operator).acceptance_code == entry.acceptance_code
    assert actions(center).count("INTEROP:HANDOFF_SENT") == 1


def test_restart_before_approval_keeps_the_card_waiting(boot, report, operator, commander):
    center = boot()
    card = center.interop.propose(report(center), THEFT, operator)[0]
    center = boot()
    center.tick()
    assert desk_of(center).book == {}
    assert center.interop.card(card.handoff_id, operator).state == "cho_duyet"
    center.decide_pending(card.action_id, True, "duyệt", commander)
    center.interop.pump()
    assert center.interop.card(card.handoff_id, operator).state == "da_gui"


def test_statuses_and_attempts_survive_a_restart(boot, approved, clock, operator):
    center, handoff_id = approved
    desk_of(center).mode = "mat_ket_noi"
    center.interop.pump()
    center = boot()  # bàn mô phỏng mở lại ở chế độ bình thường, thẻ còn nhớ đã thử một lần
    assert center.interop.card(handoff_id, operator).attempts == 1
    clock.advance(seconds=3)
    center.interop.pump()
    clock.advance(seconds=30)
    center.interop.pump()
    saved = snapshot(center)["partner_handoffs"]
    center = boot()
    assert snapshot(center)["partner_handoffs"] == saved
    view = center.interop.card(handoff_id, operator)
    assert ([s.status for s in view.statuses], view.attempts) == (["da_nhan"], 2)


def test_demo_reset_forgets_every_card(center, report, operator, commander):
    card = center.interop.propose(report(center), THEFT, operator)[0]
    center.decide_pending(card.action_id, True, "duyệt", commander)
    center.interop.pump()
    center.reset_demo(commander)
    assert center.store.partner_handoffs == {}
    assert desk_of(center).book == {}
    assert center.interop.pump() == 0
