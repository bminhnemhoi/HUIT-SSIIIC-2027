"""F16 US5 (T034, T036): hàng đợi tin ra có thử lại, chống gửi trùng và rơi về SMS (contracts/outbound-queue.md).

Bộ nối ở đây là bản giả lập: không có mạng, không có số thật. Đồng hồ là đồng hồ giả của ``conftest``.
"""

from __future__ import annotations

from datetime import timedelta

import pytest

from cuunan.comms.channels.fake_template import FakeTemplateAdapter
from cuunan.comms.outbound import (
    BACKOFF,
    MAX_ATTEMPTS,
    MemoryOutbox,
    OutboundItem,
    OutboundWorker,
    SendOutcome,
)
from cuunan.comms.templates import render
from cuunan.domain.enums import Channel, IncidentState, SenderKind
from cuunan.service import PlanDecision
from cuunan.store.sqlite import SqliteStore
from tests.conftest import T0, Clock
from tests.test_center_flow import MSG_A, MSG_OTHER_P1

S = IncidentState


class FlakyAdapter:
    """Bộ nối giả lập: lỗi tạm thời ``fail_first[template_id]`` lần đầu của mỗi mẫu, sau đó nhận tin."""

    simulated = True

    def __init__(self, channel: Channel, fail_first: dict[str, int] | None = None) -> None:
        self.channel = channel
        self._left = dict(fail_first or {})
        self.delivered: list[tuple[str, str]] = []  # (mã mẫu, mã phiếu)
        self.texts: list[str | None] = []  # bản SMS mà bộ nối nhận

    def send(self, item: OutboundItem) -> SendOutcome:
        tpl = item.message.template_id
        if self._left.get(tpl, 0) > 0:
            self._left[tpl] -= 1
            return "loi_tam"
        self.delivered.append((tpl, item.message.ticket_code))
        self.texts.append(item.sms)
        return "da_gui"


def _item(
    key: str = "k-1", *, channel: Channel = Channel.ZALO, contact: str | None = "ref-1"
) -> OutboundItem:
    msg = render("DOI_DANG_DEN", ticket="ABC234", channel=channel, contact_ref=contact)
    return OutboundItem(
        item_id=f"out-{key}", idempotency_key=key, message=msg, status="cho_gui", next_attempt_at=T0
    )


def _en_route(center, commander, team_lead, text: str = MSG_A, **ingest) -> str:
    r = center.ingest(text, Channel.ZALO, sender_kind=SenderKind.NAN_NHAN, **ingest)
    plan = center.propose_dispatch()
    center.decide_plan(plan["plan_id"], PlanDecision(approve=[r.incident_id]), commander)
    center.team_update(center.incident(r.incident_id).assigned_team_id, r.incident_id, "nhan", team_lead)
    assert center.incident(r.incident_id).state == S.EN_ROUTE
    return r.incident_id


def _row(center, template_id: str):
    [row] = [i for i in center.outbound.items() if i.message.template_id == template_id]
    return row


# --- AC-F16-17 ------------------------------------------------------------------------------------------------------


def test_transient_failure_retried_once_delivered(center, clock, commander, team_lead):
    """Bộ nối lỗi tạm thời hai lần: tin "đội đang tới" tới nơi đúng một lần, ở lần thử thứ ba; khóa chống gửi trùng
    chặn dòng thứ hai cùng khóa."""
    iid = _en_route(center, commander, team_lead)
    row = _row(center, "DOI_DANG_DEN")
    assert (row.status, row.attempts, row.incident_id) == ("cho_gui", 0, iid)
    assert not center.outbound.add(row.model_copy(update={"item_id": "out-lan-hai"}))
    assert len([i for i in center.outbound.items() if i.idempotency_key == row.idempotency_key]) == 1

    zalo = FlakyAdapter(Channel.ZALO, {"DOI_DANG_DEN": 2})
    worker = center.outbound_worker({Channel.ZALO: zalo})
    worker.run_once()
    assert _row(center, "DOI_DANG_DEN").next_attempt_at == clock() + BACKOFF[0]
    clock.advance(seconds=4)
    worker.run_once()  # chưa tới giờ thử lại
    assert _row(center, "DOI_DANG_DEN").attempts == 1
    clock.advance(seconds=1)
    worker.run_once()
    clock.advance(seconds=30)
    worker.run_once()
    clock.advance(hours=1)
    worker.run_once()

    sent = [d for d in zalo.delivered if d[0] == "DOI_DANG_DEN"]
    assert len(sent) == 1
    row = _row(center, "DOI_DANG_DEN")
    assert (row.status, row.attempts, row.fallback_used) == ("da_gui", 3, False)
    assert not [e for e in center.ledger.for_incident(iid) if e.action == "OUTBOX:FAILED"]


def test_backoff_then_undelivered_after_five_attempts():
    """Dãy chờ 5 giây, 30 giây, 2 phút, 10 phút; hết 5 lượt, không có số để rơi về SMS thì "chưa gửi được"."""
    clock = Clock()
    outbox = MemoryOutbox()
    assert outbox.add(_item(contact=None))
    failed: list[OutboundItem] = []
    zalo = FlakyAdapter(Channel.ZALO, {"DOI_DANG_DEN": 99})
    worker = OutboundWorker(
        outbox, {Channel.ZALO: zalo}, clock=clock, can_sms=lambda _: False, on_failed=failed.append
    )
    waits = []
    for _ in range(MAX_ATTEMPTS):
        worker.run_once()
        [row] = outbox.items()
        if row.status == "cho_gui":
            waits.append(row.next_attempt_at - clock())
            clock.t = row.next_attempt_at
    assert (
        waits
        == list(BACKOFF)
        == [
            timedelta(seconds=5),
            timedelta(seconds=30),
            timedelta(minutes=2),
            timedelta(minutes=10),
        ]
    )
    [row] = outbox.items()
    assert (row.status, row.attempts) == ("chua_gui_duoc", MAX_ATTEMPTS) == ("chua_gui_duoc", 5)
    assert [f.idempotency_key for f in failed] == ["k-1"]
    clock.advance(days=1)
    assert worker.run_once() == 0
    assert zalo.delivered == []


def test_replay_messages_are_never_sent():
    """Tin của kênh phát lại không bao giờ tới bộ nối (AC-F16-06), kể cả khi dòng bị đặt nhầm "chờ gửi" và có bộ nối
    cho kênh đó; dòng đã gửi không bị gửi lại."""
    outbox = MemoryOutbox()
    assert outbox.add(_item("k-replay", channel=Channel.REPLAY))
    assert outbox.add(_item("k-xong").model_copy(update={"status": "da_gui", "attempts": 1}))
    replay, zalo = FlakyAdapter(Channel.REPLAY), FlakyAdapter(Channel.ZALO)
    worker = OutboundWorker(
        outbox,
        {Channel.REPLAY: replay, Channel.ZALO: zalo},
        clock=Clock(),
        can_sms=lambda _: True,
        on_failed=lambda _: None,
    )
    assert worker.run_once() == 0
    assert replay.delivered == []
    assert zalo.delivered == []


def test_replayed_disaster_messages_are_queued_as_already_sent(center):
    """Ở trung tâm: tin sinh ra khi phát lại kịch bản vào hàng ở "đã gửi" để diễn tập, không chờ bộ nối nào."""
    center.ingest(MSG_A, Channel.REPLAY, sender_kind=SenderKind.NAN_NHAN)
    rows = [i for i in center.outbound.items() if i.message.channel == Channel.REPLAY]
    assert rows
    assert {i.status for i in rows} == {"da_gui"}


# --- AC-F16-19 ------------------------------------------------------------------------------------------------------


def test_fallback_to_sms_then_undelivered(center, clock, commander, team_lead):
    """Mẫu tin của nhà cung cấp "chưa duyệt": người báo có số thì tin rơi về SMS (bản không dấu); không có số thì dòng ở
    "chưa gửi được" và có đúng một bản ghi ``OUTBOX:FAILED``, không mang số hay nội dung tin."""
    with_phone = _en_route(center, commander, team_lead)  # MSG_A có số 0900000123
    zalo = FakeTemplateAdapter(approved=frozenset())
    sms = FlakyAdapter(Channel.SMS)
    worker = center.outbound_worker({Channel.ZALO: zalo, Channel.SMS: sms})
    worker.run_once()
    worker.run_once()
    row = _row(center, "DOI_DANG_DEN")
    assert (row.status, row.fallback_used, row.message.channel) == ("da_gui", True, Channel.SMS)
    assert ("DOI_DANG_DEN", row.message.ticket_code) in sms.delivered
    # bộ nối SMS gửi bản không dấu (AC-F16-18), không phải câu có dấu
    assert row.sms is not None
    assert row.sms in sms.texts
    assert row.sms.isascii()
    assert row.message.ticket_code in row.sms
    assert zalo.simulated
    assert zalo.label_vi == "mô phỏng"
    assert not [e for e in center.ledger.for_incident(with_phone) if e.action == "OUTBOX:FAILED"]

    clock.advance(hours=2)
    no_phone = _en_route(center, commander, team_lead, MSG_OTHER_P1, contact_ref="zalo-nguoi-dung-7")
    [row] = [
        i
        for i in center.outbound.items()
        if i.incident_id == no_phone and i.message.template_id == "DOI_DANG_DEN"
    ]
    worker.run_once()
    row = next(i for i in center.outbound.items() if i.idempotency_key == row.idempotency_key)
    assert (row.status, row.fallback_used, row.message.channel) == ("chua_gui_duoc", False, Channel.ZALO)
    [failed] = [
        e
        for e in center.ledger.for_incident(no_phone)
        if e.action == "OUTBOX:FAILED" and e.payload["template_id"] == "DOI_DANG_DEN"
    ]
    assert failed.payload["attempts"] == 1
    assert "0900000" not in str(failed.payload)
    assert "zalo-nguoi-dung-7" not in str(failed.payload)
    assert "body" not in str(failed.payload)


@pytest.mark.parametrize("approved", [frozenset({"DOI_DANG_DEN"})])
def test_provider_template_approved_is_sent_on_the_first_channel(center, commander, team_lead, approved):
    _en_route(center, commander, team_lead)
    zalo = FakeTemplateAdapter(approved=approved)
    worker = center.outbound_worker({Channel.ZALO: zalo, Channel.SMS: FlakyAdapter(Channel.SMS)})
    worker.run_once()
    row = _row(center, "DOI_DANG_DEN")
    assert (row.status, row.fallback_used, row.message.channel) == ("da_gui", False, Channel.ZALO)


def test_rows_survive_a_restart_and_a_half_sent_row_is_retried(tmp_path):
    """Kho SQLite giữ hàng đợi qua lần tắt máy; dòng đang gửi dở về "chờ gửi" để lượt sau gửi tiếp."""
    path = tmp_path / "store.sqlite"
    store = SqliteStore(path)
    with store.lock:
        store.outbound.add(_item("k-cho"))
        store.outbound.add(_item("k-dang").model_copy(update={"status": "dang_gui", "attempts": 1}))
        store.outbound.add(_item("k-xong").model_copy(update={"status": "da_gui", "attempts": 1}))
    store.close(commit=False)
    again = SqliteStore(path)
    try:
        rows = {i.idempotency_key: (i.status, i.attempts) for i in again.outbound.items()}
        assert rows == {"k-cho": ("cho_gui", 0), "k-dang": ("cho_gui", 1), "k-xong": ("da_gui", 1)}
    finally:
        again.close(commit=False)


@pytest.fixture
def client(settings, monkeypatch):
    from fastapi.testclient import TestClient

    from cuunan.api import main as api

    monkeypatch.setattr(api, "get_settings", lambda: settings)
    with TestClient(api.app) as c:
        yield c


def test_desk_sees_delivery_status_without_contact_or_text(client):
    """Bàn trực đọc trạng thái gửi và lọc "chưa gửi được" (AC-F16-19); không có khóa liên lạc, số hay nội dung tin."""
    center = client.app.state.center
    center.ingest(MSG_A, Channel.ZALO, sender_kind=SenderKind.NAN_NHAN)
    queued = len(center.outbound.items())
    assert queued >= 1
    center.outbound_worker({Channel.ZALO: FakeTemplateAdapter()}).run_once()  # không có bộ nối SMS: hết đường
    with center.store.lock:  # một tin khác đã tới nơi: bộ lọc phải bỏ nó ra
        center.outbound.add(_item("k-xong").model_copy(update={"status": "da_gui", "attempts": 1}))

    truc = {"X-Actor-Id": "truc-b", "X-Actor-Role": "truc_xa"}
    r = client.get("/api/outbox/delivery", params={"status": "chua_gui_duoc"}, headers=truc)
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["counts"]["chua_gui_duoc"] == queued
    assert body["counts"]["da_gui"] == 1
    assert len(body["items"]) == queued
    row = body["items"][0]
    assert set(row) == {
        "item_id",
        "incident_id",
        "ticket_code",
        "template_id",
        "channel",
        "status",
        "attempts",
        "fallback_used",
        "next_attempt_at",
        "simulated",
    }
    assert row["status"] == "chua_gui_duoc"
    assert row["simulated"] is True  # bộ nối giả lập: bàn trực hiện nhãn "mô phỏng"
    assert "0900000" not in r.text
    assert "Tin tự động" not in r.text
