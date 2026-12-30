"""F18 T063 (AC-F18-23, contracts/policy-api.md mục 3): người chỉ huy đọc đủ nội dung sẽ gửi trước khi duyệt.

Bản xem trước phải trùng với thứ thật sự rời hệ thống, và không nới quyền đọc của ai: đội trưởng không đọc tin của người
báo, người chưa đánh giá độc lập không thấy mức.
"""

from __future__ import annotations

import json

import pytest

from cuunan.domain.enums import ActorKind, Channel, Role, SenderKind
from cuunan.domain.models import state_unlocked
from cuunan.domain.state_machine import Actor
from cuunan.interop.handoff import describe
from cuunan.interop.models import HandoffKind
from cuunan.policy.rules import pol_002_citizen_template
from cuunan.service import CommandCenter
from tests.interop.conftest import THEFT, desk_of
from tests.test_center_flow import MSG_A

TEAM_LEAD = Actor(ActorKind.HUMAN, "doi-truong-c", Role.DOI_TRUONG)
PHONE = "0900000104"


@pytest.fixture
def ask_every_message(monkeypatch):
    """Coi mẫu tiếp nhận là chưa duyệt, để tin gửi người báo phải chờ người chỉ huy."""
    template = pol_002_citizen_template.CATALOGUE["TIEP_NHAN"]
    monkeypatch.setitem(
        pol_002_citizen_template.CATALOGUE,
        "TIEP_NHAN",
        template.model_copy(update={"approved_by": None, "approved_on": None}),
    )


def _waiting(center, action: str):
    return next(p for p in center.pending_actions() if p.action.action == action and p.status == "CHO")


@pytest.mark.parametrize("channel", [Channel.ZALO, Channel.SMS])
def test_message_preview_is_exactly_what_leaves(center, commander, ask_every_message, channel):
    center.ingest(MSG_A, channel, sender_kind=SenderKind.NAN_NHAN, phone=PHONE)
    item = _waiting(center, "GUI_TIN_DAN")
    seen = center.pending_preview(item, commander)
    assert seen is not None
    assert (seen["channel"], seen["pushed"], seen["template_id"]) == (channel.value, True, "TIEP_NHAN")

    done = center.decide_pending(item.action_id, True, "đã đọc", commander)
    (sent,) = [r for r in center.outbound.items() if r.message.template_id == "TIEP_NHAN"]
    assert (seen["body_vi"], seen["sms"]) == (sent.message.body_vi, sent.sms)
    assert (seen["channel"], seen["ticket_code"]) == (sent.message.channel.value, sent.message.ticket_code)
    assert center.pending_preview(done, commander) is None  # đã gửi: nội dung xem ở hộp thư đi


def test_message_without_a_push_channel_says_so(center, commander, ask_every_message):
    center.ingest(MSG_A, Channel.WEB, sender_kind=SenderKind.NAN_NHAN, phone=PHONE)
    seen = center.pending_preview(_waiting(center, "GUI_TIN_DAN"), commander)
    assert (seen["pushed"], seen["sms"]) == (False, None)
    assert seen["body_vi"]


def test_message_preview_has_no_contact_and_is_hidden_from_team_leads(
    center, commander, operator, ask_every_message
):
    receipt = center.ingest(MSG_A, Channel.ZALO, sender_kind=SenderKind.NAN_NHAN, phone=PHONE)
    item = _waiting(center, "GUI_TIN_DAN")
    contact = center.store.messages[receipt.msg_id].contact_ref
    assert contact is not None
    for reader in (commander, operator):
        text = json.dumps(center.pending_preview(item, reader), ensure_ascii=False)
        assert PHONE not in text
        assert contact not in text
    assert center.pending_preview(item, TEAM_LEAD) is None


def test_partner_preview_is_exactly_the_card_the_desk_receives(center, commander, operator):
    incident_id = center.ingest(
        THEFT, Channel.ZALO, sender_kind=SenderKind.NAN_NHAN, phone="0900000123"
    ).incident_id
    center.interop.propose(incident_id, HandoffKind.TROM_CUOP, operator)
    item = _waiting(center, "GUI_DOI_TAC")
    seen = center.pending_preview(item, commander)
    assert seen is not None
    assert (seen["simulated"], seen["hidden_fields"], seen["data_drift"]) == (True, [], [])
    assert "0900000123" not in json.dumps(seen, ensure_ascii=False)
    assert center.pending_preview(item, TEAM_LEAD) is None

    center.decide_pending(item.action_id, True, "đã đọc", commander)
    center.interop.pump()
    (entry,) = desk_of(center).book.values()
    assert seen["fields"] == [f.model_dump(mode="json") for f in describe(entry.body, [])]


def test_partner_preview_flags_changed_data(center, commander, operator):
    incident_id = center.ingest(THEFT, Channel.ZALO, sender_kind=SenderKind.NAN_NHAN).incident_id
    center.interop.propose(incident_id, HandoffKind.TROM_CUOP, operator)
    with state_unlocked():
        center.incident(incident_id).people_count = 9
    seen = center.pending_preview(_waiting(center, "GUI_DOI_TAC"), commander)
    assert seen["data_drift"] == ["people_count"]


def test_partner_preview_keeps_the_level_hidden_until_the_viewer_assessed(
    settings, clock, operator, commander
):
    center = CommandCenter(
        settings.model_copy(update={"blind_assessment": True}), use_configured_client=False, clock=clock
    )
    incident_id = center.ingest(
        "Cứu với, nhà tôi ở xã Hòa Thịnh, huyện Tây Hòa, Phú Yên bị kẹt trên mái, có kẻ lạ vào cướp đồ",
        Channel.ZALO,
        sender_kind=SenderKind.NAN_NHAN,
    ).incident_id
    center.interop.propose(incident_id, HandoffKind.TROM_CUOP, operator)
    seen = center.pending_preview(_waiting(center, "GUI_DOI_TAC"), commander)
    assert seen is not None
    assert seen["hidden_fields"] == ["priority"]
    level = next(f for f in seen["fields"] if f["name"] == "priority")
    assert level["value_vi"] == "đang che, chờ bạn đánh giá"
