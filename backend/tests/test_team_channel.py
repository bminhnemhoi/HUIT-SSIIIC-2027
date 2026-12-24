"""F15 T023 (AC-F15-16, AC-F15-17): thẻ gửi qua kênh nhắn tin của đội và câu trả lời bấm nút.

Bản mô phỏng không gửi đi đâu. Câu trả lời từ kênh đi qua đúng hàm thao tác của đội, nên cùng luật với trang hiện trường.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field

import pytest

from cuunan.cards.builder import TaskCard
from cuunan.cards.channel import DeliveryResult, SimulatedTeamChannel, TeamLink, card_message
from cuunan.domain.enums import IncidentState, Role
from cuunan.service import CommandCenter, PlanDecision
from cuunan.service.center import TeamActionError
from tests.test_team_buttons import _assigned

S = IncidentState
PHONE = "0900000123"  # số trong MSG_A
LEAD = "nguoi-dung-kenh-7"  # mã người gửi do nền tảng nhắn tin cấp


def _channel(center) -> SimulatedTeamChannel:
    channel = center.team_channel
    assert isinstance(channel, SimulatedTeamChannel)
    return channel


def _card(center, iid: str) -> TaskCard:
    return next(c for c in center.store.cards.values() if c.incident_id == iid)


def _linked(center, commander) -> tuple[str, str, TaskCard]:
    iid, team = _assigned(center, commander)
    _channel(center).links[LEAD] = TeamLink(user_id="doi-truong-c", team_id=team)
    return iid, team, _card(center, iid)


# ---------------------------------------------------------------------------------------- gửi thẻ
def test_card_reaches_the_team_after_approval(center, commander):
    iid, team = _assigned(center, commander)
    card = _card(center, iid)
    (sent,) = _channel(center).sent
    assert (sent.card_id, sent.team_id, sent.kind) == (card.card_id, team, "the")
    assert sent.actions == ("nhan", "da_toi", "da_an_toan", "khong_tiep_can")
    assert (card.channel_delivered, card.channel_simulated) == (True, True)
    assert center.deliver_cards() == 0  # không gửi lặp


def test_message_has_what_the_team_needs_and_no_number(center, commander):
    iid, _ = _assigned(center, commander)
    card = _card(center, iid)
    text = _channel(center).sent[0].text_vi
    for part in (card.ticket_code, card.priority, card.plus_code, "Hòa Thịnh", "nằm liệt", "mắc kẹt"):
        assert str(part) in text, part
    assert "có số liên lạc" in text  # đội biết có số để xem trên thẻ, tin không mang số
    raw = center.store.messages[center.incident(iid).report_ids[0]].text
    assert PHONE not in text
    assert "pii://" not in text
    assert raw not in text


def test_message_without_coordinates_says_so(center, commander):
    iid, _ = _assigned(center, commander)
    card = _card(center, iid).model_copy(
        update={"lat": None, "lon": None, "plus_code": None, "raw_place_text": "sau chùa, cạnh nhà ông Tư"}
    )
    text = card_message(card)
    assert "Chưa có tọa độ" in text
    assert "ông Tư" not in text  # chữ địa chỉ thô không đi qua kênh ngoài


def test_changed_card_is_sent_again(center, commander, operator):
    iid, _ = _assigned(center, commander)
    card = _card(center, iid)
    center.set_location(iid, card.lat + 0.0001, card.lon + 0.0001, operator)
    assert _card(center, iid).channel_delivered is None  # phiên bản mới, đội chưa nhận
    assert center.deliver_cards() == 1
    last = _channel(center).sent[-1]
    assert last.version == card.version + 1
    assert last.text_vi.splitlines()[1].startswith("CẬP NHẬT")  # sau dòng DIỄN TẬP
    assert _card(center, iid).channel_delivered is True


def test_revoked_card_is_announced_only_if_the_team_had_it(center, commander, team_lead):
    iid, team = _assigned(center, commander)
    center.team_update(team, iid, "nhan", team_lead)
    center.team_update(team, iid, "khong_tiep_can", team_lead, "nước chảy xiết")
    center.deliver_cards()
    last = _channel(center).sent[-1]
    assert (last.kind, last.actions) == ("thu_hoi", ())
    card = _card(center, iid)
    assert card.ticket_code in last.text_vi
    assert str(card.plus_code) not in last.text_vi  # đội không còn việc ở đó (FR-007)

    _channel(center).available = False
    iid2, team2 = _again(center, commander)
    before = len(_channel(center).sent)
    center.team_update(team2, iid2, "nhan", team_lead)
    center.team_update(team2, iid2, "da_an_toan", team_lead)
    _channel(center).available = True
    center.deliver_cards()
    assert len(_channel(center).sent) == before


def test_revoke_is_announced_when_only_an_old_version_arrived(center, commander, operator, team_lead):
    """Đội nhận bản 1, bản 2 gửi hỏng: đội vẫn đang giữ địa chỉ trong ứng dụng nên phải nhận tin thu hồi."""
    iid, team = _assigned(center, commander)
    card = _card(center, iid)
    _channel(center).available = False
    center.set_location(iid, card.lat + 0.0001, card.lon + 0.0001, operator)
    center.deliver_cards()
    assert (_card(center, iid).channel_delivered, _card(center, iid).channel_version) == (False, 1)
    _channel(center).available = True
    center.team_update(team, iid, "nhan", team_lead)
    center.team_update(team, iid, "da_an_toan", team_lead)
    center.deliver_cards()
    assert _channel(center).sent[-1].kind == "thu_hoi"


def test_card_revoked_while_it_is_being_sent(center, commander, team_lead):
    """Thẻ bị thu hồi đúng lúc đang gửi: tin thẻ tới sau vẫn được nối bằng tin thu hồi."""
    channel = _channel(center)

    class Slow(SimulatedTeamChannel):
        def send_card(self, card):
            center.team_update(card.team_id, card.incident_id, "nhan", team_lead)
            center.team_update(card.team_id, card.incident_id, "da_an_toan", team_lead)
            return super().send_card(card)

    center.team_channel = slow = Slow(links=channel.links)
    _, _ = _approve_only(center, commander)
    center.deliver_cards()
    assert [m.kind for m in slow.sent] == ["the", "thu_hoi"]


def test_late_revoke_does_not_cancel_the_mission_given_back_to_the_same_team(
    center, clock, commander, team_lead
):
    """Tin thu hồi gửi hỏng, rồi sự vụ giao lại cho đúng đội đó: tin cuối đội thấy phải là nhiệm vụ, không phải lời
    "Không đi tới địa điểm này nữa" của thẻ cũ."""
    iid, team = _assigned(center, commander)
    center.team_update(team, iid, "nhan", team_lead)
    _channel(center).available = False
    center.team_update(team, iid, "khong_tiep_can", team_lead, "nước chảy xiết")
    center.deliver_cards()
    _channel(center).available = True
    plan = center.propose_dispatch()
    swaps = {iid: team} if plan["assignments"][0]["team_id"] != team else {}
    center.decide_plan(plan["plan_id"], PlanDecision(approve=[iid], swaps=swaps), commander)
    assert center.incident(iid).assigned_team_id == team
    for _ in range(3):
        clock.advance(seconds=30)
        center.deliver_cards()
    assert [m.kind for m in _channel(center).sent] == ["the", "the"]


def _approve_only(center, commander) -> tuple[str, str]:
    from cuunan.domain.enums import Channel
    from tests.test_center_flow import MSG_A

    center.ingest(MSG_A, Channel.ZALO)
    from cuunan.service import PlanDecision

    plan = center.propose_dispatch()
    a = plan["assignments"][0]
    center.decide_plan(plan["plan_id"], PlanDecision(approve=[a["incident_id"]]), commander)
    return a["incident_id"], a["team_id"]


def _again(center, commander) -> tuple[str, str]:
    from cuunan.service import PlanDecision

    plan = center.propose_dispatch()
    (iid,) = [a["incident_id"] for a in plan["assignments"]]
    center.decide_plan(plan["plan_id"], PlanDecision(approve=[iid]), commander)
    team = center.incident(iid).assigned_team_id
    assert team is not None
    return iid, team


# ---------------------------------------------------------------------------------------- kênh hỏng
def test_channel_down_flags_console(center, clock, commander):
    """Kênh không khả dụng: thẻ vẫn xem được, bàn trực thấy cờ, thử tối đa 3 lần cách nhau 30 giây."""
    _channel(center).available = False
    iid, team = _assigned(center, commander)
    card = _card(center, iid)
    assert (card.status, card.channel_delivered) == ("hieu_luc", False)
    assert [c.card_id for c in center.team_cards(team, commander)] == [card.card_id]
    flagged = [e.data for e in center.store.events_since(0) if e.kind == "card.upserted"][-1]
    assert flagged["channel_delivered"] is False

    assert center.deliver_cards() == 0
    assert _channel(center).tries == 1  # chưa tới 30 giây
    for expected in (2, 3, 3):
        clock.advance(seconds=30)
        center.deliver_cards()
        assert _channel(center).tries == expected
    assert _card(center, iid).channel_delivered is False


def test_retry_is_not_put_off_for_hours_when_the_clock_steps_back(center, clock, commander):
    _channel(center).available = False
    iid, _ = _assigned(center, commander)
    _channel(center).available = True
    clock.advance(hours=-2)
    center.deliver_cards()
    assert _card(center, iid).channel_delivered is True


def test_channel_recovers(center, clock, commander):
    _channel(center).available = False
    iid, _ = _assigned(center, commander)
    _channel(center).available = True
    clock.advance(seconds=30)
    center.tick()  # tác vụ định kỳ thử lại
    assert _card(center, iid).channel_delivered is True


def test_the_p1_watch_does_not_wait_for_a_channel_that_has_its_own_sender(center, commander):
    """Kênh thật có luồng gửi riêng. Tác vụ định kỳ canh P1 quá hạn không được gọi mạng: kênh treo thì cảnh báo trễ theo."""
    channel = SimulatedTeamChannel()
    center.use_team_channel(channel)
    iid, _ = _assigned(center, commander)
    center.tick()
    assert channel.tries == 0
    assert center.deliver_cards() == 1  # luồng gửi của kênh
    assert _card(center, iid).channel_delivered is True


@dataclass
class _Broken:
    simulated: bool = False
    links: dict[str, TeamLink] = field(default_factory=dict)

    def send_card(self, card: TaskCard) -> DeliveryResult:
        raise ConnectionError(f"không nối được, thẻ {card.card_id}")

    def revoke_card(self, card: TaskCard) -> DeliveryResult:
        raise ConnectionError

    def link(self, sender_ref: str) -> TeamLink | None:
        return self.links.get(sender_ref)


def test_channel_error_never_blocks_the_dispatch(center, commander):
    center.team_channel = _Broken()
    iid, _ = _assigned(center, commander)
    assert center.incident(iid).state == S.ASSIGNED
    assert _card(center, iid).channel_delivered is False


def test_no_simulated_channel_with_real_data(settings, clock):
    """Dữ liệu thật mà ghi "đã nhận" qua kênh mô phỏng là báo sai cho bàn trực: khi đó không có kênh nào."""
    real = CommandCenter(settings.model_copy(update={"data_synthetic": False}), clock=clock)
    assert real.team_channel is None
    off = CommandCenter(settings.model_copy(update={"team_channel": "none"}), clock=clock)
    assert off.team_channel is None


# ---------------------------------------------------------------------------------------- câu trả lời
def test_channel_replies_use_same_rules(center, commander):
    iid, team, card = _linked(center, commander)
    with pytest.raises(TeamActionError, match="Bấm Nhận trước"):
        center.team_channel_reply(card.card_id, "da_toi", LEAD)
    center.team_channel_reply(card.card_id, "nhan", LEAD)
    assert center.incident(iid).state == S.EN_ROUTE
    center.team_channel_reply(card.card_id, "da_toi", LEAD)
    assert center.incident(iid).arrived_at is not None
    with pytest.raises(TeamActionError, match="Ghi ngắn lý do"):
        center.team_channel_reply(card.card_id, "khong_tiep_can", LEAD)
    center.team_channel_reply(card.card_id, "da_an_toan", LEAD)
    assert center.incident(iid).state == S.RESOLVED
    move = next(e for e in center.ledger.for_incident(iid) if e.action.endswith("EN_ROUTE"))
    assert (move.actor_id, move.actor_kind) == ("doi-truong-c", "human")
    assert team


def test_reply_for_another_team_is_refused(center, commander):
    iid, team, card = _linked(center, commander)
    other = next(t for t in center.store.teams if t != team)
    _channel(center).links["nguoi-khac"] = TeamLink(user_id="doi-truong-d", team_id=other)
    with pytest.raises(TeamActionError, match="đội khác"):
        center.team_channel_reply(card.card_id, "nhan", "nguoi-khac")
    assert center.incident(iid).state == S.ASSIGNED


def test_unlinked_sender_is_ignored_and_recorded(center, commander):
    iid, _, card = _linked(center, commander)
    assert center.team_channel_reply(card.card_id, "nhan", PHONE) is None
    assert center.incident(iid).state == S.ASSIGNED
    (denied,) = [e for e in center.ledger if e.action == "AUTH:TU_CHOI"]
    assert denied.payload["chi_tiet"] == "chua_lien_ket"
    assert denied.payload["required_roles"] == [Role.CHI_HUY.value, Role.DOI_TRUONG.value]
    assert PHONE not in json.dumps(denied.model_dump(mode="json"), ensure_ascii=False)


def test_old_button_does_not_touch_the_new_order(center, commander, team_lead):
    """Sự vụ về hàng chờ rồi giao lại đúng đội cũ: nút trên tin của thẻ cũ không được tính cho lệnh mới."""
    iid, team, old = _linked(center, commander)
    center.team_update(team, iid, "nhan", team_lead)
    center.team_update(team, iid, "khong_tiep_can", team_lead, "nước chảy xiết")
    _, team2 = _again(center, commander)
    _channel(center).links[LEAD] = TeamLink(user_id="doi-truong-c", team_id=team2)
    with pytest.raises(TeamActionError, match="đã kết thúc"):
        center.team_channel_reply(old.card_id, "nhan", LEAD)
    assert center.incident(iid).state == S.ASSIGNED
