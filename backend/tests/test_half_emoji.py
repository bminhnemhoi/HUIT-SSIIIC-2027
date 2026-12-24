"""Nửa emoji (nửa cặp thay thế, ví dụ do ô nhập cắt chữ giữa chừng) không làm mất tin và không làm kho ngừng ghi."""

from __future__ import annotations

import json

import pytest

from cuunan.domain.enums import ActorKind, Channel, IncidentState, Priority, SenderKind
from cuunan.service import CommandCenter, PlanDecision
from cuunan.service.center import IntakeReceipt
from tests.durable_tools import durable, kill
from tests.test_api import TRUC
from tests.test_api import client as client
from tests.test_center_flow import MSG_A, MSG_OTHER_P1

HALF = "\ud83d"


@pytest.fixture
def start(settings, clock):
    opened: list[CommandCenter] = []

    def open_again() -> CommandCenter:
        if opened:
            kill(opened[-1])
        opened.append(CommandCenter(durable(settings), use_configured_client=False, clock=clock))
        return opened[-1]

    yield open_again
    if opened:
        kill(opened[-1])


def _says_help(center: CommandCenter, msg_id: str) -> bool:
    text = center.store.messages[msg_id].text
    return "mái" in text and HALF not in text


@pytest.mark.parametrize("queued", [False, True])
def test_message_with_half_an_emoji_is_kept_and_ranked(start, queued):
    center = start()
    text = f"{MSG_A} {HALF}"
    if queued:
        receipt = center.accept(
            text,
            Channel.WEB,
            phone=f"0900000123{HALF}",
            address=f"Hòa Thịnh {HALF}",
            idempotency_key="khoa-0001",
        )
        assert isinstance(receipt, IntakeReceipt)
        msg_id = receipt.msg_id
        while center.run_once() is not None:
            pass
    else:
        msg_id = center.ingest(text, Channel.WEB, sender_kind=SenderKind.NAN_NHAN).msg_id
    assert _says_help(center, msg_id)
    center = start()
    assert _says_help(center, msg_id)
    incident = center.store.incidents[center.store.msg_to_incident[msg_id]]
    assert incident.triage is not None
    assert incident.triage.category == Priority.P1


def test_a_whole_emoji_split_in_two_halves_is_kept(center):
    result = center.ingest(f"{MSG_A} \ud83c\udd98", Channel.WEB)
    assert center.store.messages[result.msg_id].text.endswith("\U0001f198")


def test_staff_reason_with_half_an_emoji_does_not_stop_later_messages(start, commander):
    center = start()
    first = center.ingest(MSG_A, Channel.ZALO).incident_id
    center.set_priority(first, Priority.P2, f"người nhà báo đã an toàn {HALF}", commander)
    [entry] = [e for e in center.ledger if e.action == "PRIORITY_OVERRIDE"]
    assert entry.payload["reason"].startswith("người nhà báo đã an toàn")
    later = center.ingest(MSG_OTHER_P1, Channel.ZALO).msg_id
    assert center.store.write_ok
    center = start()
    assert later in center.store.messages
    triage = center.store.incidents[first].triage
    assert triage is not None
    assert triage.category == Priority.P2


def test_plan_note_with_half_an_emoji_does_not_break_the_approval(start, operator, commander):
    center = start()
    first = center.ingest(MSG_A, Channel.ZALO).incident_id
    plan = center.propose_dispatch(operator)
    center.decide_plan(plan["plan_id"], PlanDecision(approve=[first], note=f"đi ngay {HALF}"), commander)
    assert center.store.incidents[first].state == IncidentState.ASSIGNED
    assert center.store.write_ok


def test_a_call_typed_with_half_an_emoji_is_kept(client):
    body = {"text": f"{MSG_A} {HALF}", "phone": "0900000123"}
    response = client.post(
        "/api/intake/calls", content=json.dumps(body), headers={"content-type": "application/json", **TRUC}
    )
    assert response.status_code == 201, response.text


def test_ledger_never_refuses_an_entry_for_half_an_emoji(center):
    entry = center.ledger.append(
        actor_kind=ActorKind.HUMAN,
        actor_id=f"truc-ban{HALF}",
        action="TEST",
        payload={f"khoá{HALF}": [f"a{HALF}", {"b": f"c{HALF}"}]},
        idempotency_key=f"k{HALF}",
    )
    assert entry.actor_id == "truc-ban"
    assert entry.payload == {"khoá": ["a", {"b": "c"}]}
    assert center.ledger.find("k") == entry
    center.ledger.verify()


def test_a_poisoned_value_in_the_store_does_not_block_the_others(start):
    """Lưới sau cùng: chữ hỏng vào kho bằng đường nào (đầu ra mô hình, mã mới) thì các dòng khác vẫn được ghi."""
    center = start()
    first = center.ingest(MSG_A, Channel.ZALO).msg_id
    message = center.store.messages[first]
    with center.store.lock:
        center.store.messages[first] = message.model_copy(update={"text": f"{message.text}{HALF}"})
    later = center.ingest(MSG_OTHER_P1, Channel.ZALO).msg_id
    assert center.store.write_ok
    center = start()
    assert later in center.store.messages
    assert center.store.messages[first].text == message.text


def test_web_form_takes_a_message_with_half_an_emoji(client):
    body = {"text": f"{MSG_A} {HALF}", "phone": f"0900000123{HALF}", "address": f"Hòa Thịnh {HALF}"}
    response = client.post(
        "/api/messages", content=json.dumps(body), headers={"content-type": "application/json"}
    )  # trình duyệt gửi "\\ud83d"
    assert response.status_code == 201, response.text
    assert len(client.app.state.center.store.messages) == 1
