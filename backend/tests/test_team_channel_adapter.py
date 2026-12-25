"""F15 T025 (AC-F15-16, AC-F15-17): thẻ và nút bấm qua bot Telegram của đội, trên một máy chủ Bot API giả.

Máy chủ giả trả lời ngay trong tiến trình (``httpx.MockTransport``): không mở mạng, không gửi tin thật. Dữ liệu tổng hợp.
"""

from __future__ import annotations

import json
import threading
from typing import Any

import httpx
import pytest
from pydantic import SecretStr, ValidationError

from cuunan.auth.accounts import AccountBook
from cuunan.cards.channel_adapter import (
    BUTTON_GONE_VI,
    DRILL_VI,
    NOT_READ_VI,
    TeamBotRuntime,
    build_team_bot,
    team_links,
)
from cuunan.config import OperatingMode, Settings
from cuunan.domain.enums import IncidentState, Role
from cuunan.service import CommandCenter
from tests.test_auth_login import make_account
from tests.test_team_buttons import _assigned

S = IncidentState
TOKEN = "654321:TOKEN-DOI-TONG-HOP"
PHONE = "0900000123"  # số trong MSG_A
LEAD = "7001"
STRANGER = "9009"


class FakeBotApi:
    """Bot API giả: giữ cập nhật tới khi được xác nhận, ghi lại mọi lời gọi."""

    def __init__(self) -> None:
        self.calls: list[tuple[str, dict[str, Any]]] = []
        self.updates: list[dict[str, Any]] = []
        self.down = False
        self.refuse: dict[str, int] = {}  # hàm → mã lỗi
        self._ids = iter(range(100, 10_000))

    def __call__(self, request: httpx.Request) -> httpx.Response:
        method, body = request.url.path.rsplit("/", 1)[-1], json.loads(request.content)
        self.calls.append((method, body))
        if self.down:
            raise httpx.ConnectError("mất mạng", request=request)
        if (code := self.refuse.get(method)) is not None:
            return httpx.Response(200, json={"ok": False, "error_code": code})
        if method == "getUpdates":
            self.updates = [u for u in self.updates if u["update_id"] >= body.get("offset", 0)]
            return httpx.Response(200, json={"ok": True, "result": self.updates})
        result = {"message_id": next(self._ids)} if method == "sendMessage" else True
        return httpx.Response(200, json={"ok": True, "result": result})

    def of(self, method: str) -> list[dict[str, Any]]:
        return [body for name, body in self.calls if name == method]

    def press(self, sender: str, data: str) -> None:
        update_id = next(self._ids)
        press = {"id": f"cb-{update_id}", "from": {"id": int(sender)}, "data": data}
        self.updates.append({"update_id": update_id, "callback_query": press})

    def write(self, sender: str, text: str | None, *, reply_to: int | None = None) -> None:
        update_id = next(self._ids)
        message: dict[str, Any] = {
            "message_id": update_id,
            "from": {"id": int(sender)},
            "chat": {"id": int(sender), "type": "private"},
        }
        if text is not None:
            message["text"] = text
        if reply_to is not None:
            message["reply_to_message"] = {"message_id": reply_to}
        self.updates.append({"update_id": update_id, "message": message})


@pytest.fixture
def bot() -> FakeBotApi:
    return FakeBotApi()


@pytest.fixture
def center(settings, clock, request) -> CommandCenter:
    update = {
        "mode": getattr(request, "param", OperatingMode.ONLINE),
        "team_channel": "telegram",
        "team_telegram_bot_token": SecretStr(TOKEN),
        "auth_mode": "login",
        "session_secret": SecretStr("x" * 40),
    }
    return CommandCenter(settings.model_copy(update=update), use_configured_client=False, clock=clock)


def _runtime(center: CommandCenter, bot: FakeBotApi) -> TeamBotRuntime:
    """Bộ nối đã lắp nhưng chưa chạy luồng nào: kiểm thử tự gọi từng lượt. Mỗi đội một đội trưởng có mã Telegram riêng."""
    one = make_account("doi-truong", Role.DOI_TRUONG, team_id="T")  # băm mật khẩu một lần, cho nhanh
    AccountBook(
        [
            one.model_copy(
                update={"user_id": f"doi-truong-{i}", "team_id": team, "telegram_id": f"{LEAD}{i}"}
            )
            for i, team in enumerate(sorted(center.store.teams))
        ]
    ).save(center.settings.accounts_file())
    runtime = build_team_bot(center, transport=httpx.MockTransport(bot))
    assert runtime is not None
    return runtime


def _lead_of(center: CommandCenter, team: str) -> str:
    return f"{LEAD}{sorted(center.store.teams).index(team)}"


def _press(runtime: TeamBotRuntime, bot: FakeBotApi, sender: str, action: str, n: int = 0) -> None:
    """Bấm nút ``action`` trên thẻ thứ ``n`` đã gửi."""
    cards = [b for b in bot.of("sendMessage") if "inline_keyboard" in b.get("reply_markup", {})]
    rows = [row[0]["callback_data"] for row in cards[n]["reply_markup"]["inline_keyboard"]]
    bot.press(sender, next(d for d in rows if d.startswith(f"{action}:")))
    runtime.poller.poll_once()


# ---------------------------------------------------------------------------------------- bật tắt
def test_off_by_default(settings, clock):
    center = CommandCenter(settings, use_configured_client=False, clock=clock)
    assert center.settings.team_channel == "simulated"
    assert build_team_bot(center) is None
    with_token = settings.model_copy(update={"team_telegram_bot_token": SecretStr(TOKEN)})
    assert build_team_bot(CommandCenter(with_token, use_configured_client=False, clock=clock)) is None


@pytest.mark.parametrize(
    ("change", "message"),
    [
        ({"team_telegram_bot_token": None}, "cần CUUNAN_TEAM_TELEGRAM_BOT_TOKEN"),
        ({"telegram_bot_token": TOKEN}, "phải khác CUUNAN_TELEGRAM_BOT_TOKEN"),
        ({"auth_mode": "demo"}, "cần CUUNAN_AUTH_MODE=login"),
    ],
)
def test_real_channel_needs_its_own_bot_and_login(change, message):
    good: dict[str, Any] = {
        "team_channel": "telegram",
        "team_telegram_bot_token": TOKEN,
        "auth_mode": "login",
        "session_secret": "x" * 40,
        "_env_file": None,
    }
    assert TOKEN not in repr(Settings(**good))
    with pytest.raises(ValidationError, match=message):
        Settings(**(good | change))


@pytest.mark.parametrize("center", [OperatingMode.OFFLINE, OperatingMode.DEGRADED], indirect=True)
def test_nothing_leaves_the_machine_unless_online(center, bot, commander, monkeypatch):
    runtime = _runtime(center, bot)
    monkeypatch.setattr(runtime.poller, "_sleep", lambda seconds: None)
    iid, _ = _assigned(center, commander)
    center.deliver_cards()
    runtime.poller.run(max_rounds=1)
    assert bot.calls == []
    card = next(c for c in center.store.cards.values() if c.incident_id == iid)
    assert (card.channel_delivered, card.channel_simulated) == (False, False)


# ---------------------------------------------------------------------------------------- gửi thẻ
def test_card_reaches_only_the_leader_of_the_team(center, bot, commander):
    _runtime(center, bot)
    iid, team = _assigned(center, commander)
    assert bot.calls == []  # người duyệt không chờ mạng: luồng của kênh gửi sau
    assert center.deliver_cards() == 1
    (sent,) = bot.of("sendMessage")
    card = next(c for c in center.store.cards.values() if c.incident_id == iid)
    assert sent["chat_id"] == _lead_of(center, team)
    assert sent["text"].startswith(DRILL_VI)  # dữ liệu tổng hợp: không ai được tưởng là lệnh thật
    assert card.ticket_code in sent["text"]
    assert PHONE not in json.dumps(sent, ensure_ascii=False)
    buttons = [row[0] for row in sent["reply_markup"]["inline_keyboard"]]
    assert [b["text"] for b in buttons] == ["Nhận", "Đã tới", "Đã đưa ra an toàn", "Không tiếp cận được"]
    assert all(len(b["callback_data"].encode()) <= 64 for b in buttons)
    assert (card.channel_delivered, card.channel_simulated) == (True, False)
    assert center.deliver_cards() == 0


def test_real_operation_has_no_drill_line(center, bot, commander):
    _runtime(center, bot)
    center.settings = center.settings.model_copy(update={"cap_status": "Actual"})
    _assigned(center, commander)
    center.deliver_cards()
    assert DRILL_VI not in bot.of("sendMessage")[0]["text"]


def test_channel_down_flags_console(center, bot, clock, commander, team_lead):
    _runtime(center, bot)
    bot.down = True
    iid, team = _assigned(center, commander)
    for _ in range(5):
        center.deliver_cards()
        clock.advance(seconds=30)
    assert len(bot.of("sendMessage")) == 3
    card = next(c for c in center.store.cards.values() if c.incident_id == iid)
    assert (card.status, card.channel_delivered) == ("hieu_luc", False)
    center.team_update(team, iid, "nhan", team_lead)  # trang hiện trường vẫn dùng được
    assert center.incident(iid).state == S.EN_ROUTE


def test_revoked_card_has_no_button(center, bot, commander, team_lead):
    _runtime(center, bot)
    iid, team = _assigned(center, commander)
    center.deliver_cards()
    center.team_update(team, iid, "nhan", team_lead)
    center.team_update(team, iid, "da_an_toan", team_lead)
    center.deliver_cards()
    last = bot.of("sendMessage")[-1]
    assert "THU HỒI" in last["text"]
    assert "reply_markup" not in last


# ---------------------------------------------------------------------------------------- nút bấm
def test_channel_replies_use_same_rules(center, bot, commander):
    runtime = _runtime(center, bot)
    iid, team = _assigned(center, commander)
    center.deliver_cards()
    lead = _lead_of(center, team)

    _press(runtime, bot, lead, "da_toi")
    assert "Bấm Nhận trước" in bot.of("answerCallbackQuery")[-1]["text"]
    assert center.incident(iid).state == S.ASSIGNED

    _press(runtime, bot, lead, "nhan")
    assert center.incident(iid).state == S.EN_ROUTE
    assert bot.of("answerCallbackQuery")[-1] | {"callback_query_id": ""} == {
        "callback_query_id": "",
        "text": "Đã ghi: Nhận.",
        "show_alert": False,
    }
    _press(runtime, bot, lead, "da_toi")
    assert center.incident(iid).arrived_at is not None
    _press(runtime, bot, lead, "da_an_toan")
    assert center.incident(iid).state == S.RESOLVED
    move = next(e for e in center.ledger.for_incident(iid) if e.action.endswith("EN_ROUTE"))
    assert move.actor_id == f"doi-truong-{sorted(center.store.teams).index(team)}"
    assert lead not in json.dumps([e.model_dump(mode="json") for e in center.ledger], ensure_ascii=False)


def test_not_reached_asks_for_the_reason_first(center, bot, commander):
    """Lý do là câu trả lời cho đúng câu hỏi của bot. Chữ viết ở chỗ khác không bao giờ trả sự vụ về hàng chờ."""
    runtime = _runtime(center, bot)
    iid, team = _assigned(center, commander)
    center.deliver_cards()
    lead = _lead_of(center, team)
    _press(runtime, bot, lead, "nhan")
    _press(runtime, bot, lead, "khong_tiep_can")
    question = bot.of("sendMessage")[-1]
    assert question["reply_markup"] == {"force_reply": True}
    assert center.incident(iid).state == S.EN_ROUTE

    bot.write(lead, "cảm ơn anh em")
    bot.write(lead, None)  # ảnh: đội phải biết bàn trực không thấy
    runtime.poller.poll_once()
    assert [b["text"] for b in bot.of("sendMessage")[-2:]] == [NOT_READ_VI, NOT_READ_VI]
    assert center.incident(iid).state == S.EN_ROUTE

    asked = max(runtime.poller._gateway._asked)[1]  # pyright: ignore[reportAttributeAccessIssue]
    bot.write(lead, "nước chảy xiết", reply_to=asked)
    runtime.poller.poll_once()
    assert center.incident(iid).state == S.TRIAGED
    reasons = [e.payload.get("reason") for e in center.ledger.for_incident(iid)]
    assert "nước chảy xiết" in reasons


def test_leader_of_another_team_is_refused(center, bot, commander):
    runtime = _runtime(center, bot)
    iid, team = _assigned(center, commander)
    center.deliver_cards()
    other = next(t for t in sorted(center.store.teams) if t != team)
    _press(runtime, bot, _lead_of(center, other), "nhan")
    assert "đội khác" in bot.of("answerCallbackQuery")[-1]["text"]
    assert center.incident(iid).state == S.ASSIGNED


def test_stranger_changes_nothing_and_gets_no_answer(center, bot, commander):
    runtime = _runtime(center, bot)
    iid, _ = _assigned(center, commander)
    center.deliver_cards()
    before = len(bot.of("sendMessage"))
    _press(runtime, bot, STRANGER, "nhan")
    bot.press(STRANGER, "nhan:khong-co-the")
    bot.write(STRANGER, "cho tôi xem thẻ")
    runtime.poller.poll_once()
    assert center.incident(iid).state == S.ASSIGNED
    assert (len(bot.of("sendMessage")), bot.of("answerCallbackQuery")) == (before, [])
    (denied,) = [e for e in center.ledger if e.action == "AUTH:TU_CHOI"]
    assert STRANGER not in json.dumps(denied.model_dump(mode="json"))


def test_unknown_button_says_so_and_does_not_block_the_queue(center, bot, commander, monkeypatch):
    runtime = _runtime(center, bot)
    iid, team = _assigned(center, commander)
    center.deliver_cards()
    lead = _lead_of(center, team)
    bot.press(lead, "xoa_het:" + "0" * 40)
    runtime.poller.poll_once()
    assert bot.of("answerCallbackQuery")[-1]["text"] == BUTTON_GONE_VI

    real = center.team_channel_reply
    monkeypatch.setattr(center, "team_channel_reply", lambda *a, **k: 1 / 0)
    _press(runtime, bot, lead, "nhan")
    assert "Chưa ghi được" in bot.of("answerCallbackQuery")[-1]["text"]
    monkeypatch.setattr(center, "team_channel_reply", real)
    _press(runtime, bot, lead, "nhan")
    assert center.incident(iid).state == S.EN_ROUTE


def test_answer_too_late_for_the_button_goes_as_a_message(center, bot, commander):
    runtime = _runtime(center, bot)
    iid, team = _assigned(center, commander)
    center.deliver_cards()
    bot.refuse["answerCallbackQuery"] = 400
    _press(runtime, bot, _lead_of(center, team), "nhan")
    assert center.incident(iid).state == S.EN_ROUTE
    assert bot.of("sendMessage")[-1]["text"] == "Đã ghi: Nhận."


# ---------------------------------------------------------------------------------------- liên kết tài khoản
def test_links_follow_the_accounts():
    def lead(user: str, telegram_id: str | None, **update: Any):
        account = make_account(
            user, Role.DOI_TRUONG, team_id=f"T-{user}", is_demo=update.pop("is_demo", False)
        )
        return account.model_copy(update={"telegram_id": telegram_id, **update})

    desk = make_account("truc-1", Role.TRUC_XA).model_copy(update={"telegram_id": "55555"})
    book = [
        lead("doi-a", "11111"),
        lead("doi-b", None),
        lead("doi-c", "33333", disabled=True),
        lead("doi-d", "44444", is_demo=True),
        desk,
    ]
    assert set(team_links(book, actual_operation=False)) == {"11111", "44444"}
    assert set(team_links(book, actual_operation=True)) == {"11111"}
    with pytest.raises(ValueError, match="doi-a và doi-e") as info:
        team_links([lead("doi-a", "11111"), lead("doi-e", "11111")], actual_operation=False)
    assert "11111" not in str(info.value)


def test_runtime_sends_and_records_in_the_background(center, bot, commander):
    runtime = _runtime(center, bot).start()
    try:
        iid, team = _assigned(center, commander)
        for _ in range(200):
            if bot.of("sendMessage"):
                break
            threading.Event().wait(0.02)
        cards = bot.of("sendMessage")
        assert cards, "luồng gửi thẻ không chạy"
        bot.press(_lead_of(center, team), cards[0]["reply_markup"]["inline_keyboard"][0][0]["callback_data"])
        for _ in range(200):
            if center.incident(iid).state == S.EN_ROUTE:
                break
            threading.Event().wait(0.02)
        assert center.incident(iid).state == S.EN_ROUTE
    finally:
        runtime.stop()
