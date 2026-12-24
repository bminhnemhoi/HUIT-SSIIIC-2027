"""F16 T037: hàng đợi tin ra trên CSDL thí điểm Postgres (contracts/outbound-queue.md, data-model.md mục 3).

Chạy bằng tài khoản đăng nhập của ứng dụng (``cuunan_app_login``) trên một CSDL nhân từ CSDL mẫu đã nạp
``infra/db/schema.sql`` (xem ``tests/pilot_db.py``). Thiếu ``CUUNAN_DB_URL`` hoặc ``CUUNAN_DB_ADMIN_URL`` thì bỏ qua; job
``pilot-db`` của CI đặt ``CUUNAN_REQUIRE_PILOT=1`` nên ở đó không được bỏ qua.

Bộ nối là bản giả lập: không mạng, không số thật. Đồng hồ là đồng hồ giả của ``conftest``; hàng đợi so giờ theo đồng hồ của
ứng dụng truyền vào, không theo ``now()`` của CSDL.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Callable
from datetime import timedelta

import pytest

from cuunan.comms.outbound import BACKOFF, OutboundItem, OutboundWorker, SendOutcome
from cuunan.comms.pg_outbound import CLAIM_LEASE, PgOutbox
from cuunan.comms.templates import render
from cuunan.domain.enums import Channel
from tests.conftest import T0, Clock
from tests.pilot_db import requires_pilot

pytestmark = requires_pilot


class ProcessStopped(BaseException):
    """Tiến trình gửi bị dừng ngang (tắt máy, bị giết): không phải ``Exception`` nên tiến trình gửi không bắt được."""


class CountingAdapter:
    """Bộ nối giả lập đếm số lần mỗi tin tới nơi. ``stop_at``: lượt gửi thứ mấy thì tiến trình bị dừng ngang, trước khi
    tin của lượt đó đi. ``interleave``: việc chạy chen vào ngay trước lượt gửi đầu tiên."""

    simulated = True

    def __init__(self, channel: Channel, *, stop_at: int | None = None) -> None:
        self.channel = channel
        self.stop_at = stop_at
        self.calls = 0
        self.delivered: Counter[str] = Counter()
        self.interleave: Callable[[], object] | None = None

    def send(self, item: OutboundItem) -> SendOutcome:
        if self.interleave is not None:
            run, self.interleave = self.interleave, None
            run()
        self.calls += 1
        if self.stop_at is not None and self.calls == self.stop_at:
            raise ProcessStopped
        self.delivered[item.idempotency_key] += 1
        return "da_gui"


def _rows(n: int) -> list[OutboundItem]:
    rows = []
    for i in range(n):
        msg = render("DOI_DANG_DEN", ticket=f"T{i:05d}", channel=Channel.ZALO, contact_ref=f"ref-{i}")
        rows.append(
            OutboundItem(
                item_id=f"out-{i}",
                idempotency_key=f"key-{i}",
                message=msg,
                status="cho_gui",
                next_attempt_at=T0,
                incident_id=f"inc-{i}",
            )
        )
    return rows


def _worker(
    outbox: PgOutbox, adapter: CountingAdapter, clock: Clock, failed: list[OutboundItem]
) -> OutboundWorker:
    return OutboundWorker(
        outbox,  # pyright: ignore[reportArgumentType]  # cùng giao diện với MemoryOutbox
        {Channel.ZALO: adapter},
        clock=clock,
        can_sms=lambda ref: False,
        on_failed=failed.append,
    )


def test_outbox_survives_restart_pg(pilot_db):
    """Tiến trình gửi bị dừng ngang ở tin thứ 8 trên 20. Tiến trình mới mở kết nối mới: tin đã gửi không gửi lại; tin bị
    giữ dở được nhận lại sau hạn giữ; mỗi tin tới nơi đúng một lần."""
    clock = Clock()
    first = PgOutbox(pilot_db.url)
    for row in _rows(20):
        assert first.add(row)
    assert not first.add(_rows(1)[0].model_copy(update={"item_id": "out-lan-hai"}))  # khóa chống gửi trùng
    assert len(first.items()) == 20

    stopped = CountingAdapter(Channel.ZALO, stop_at=8)
    failed: list[OutboundItem] = []
    with pytest.raises(ProcessStopped):
        _worker(first, stopped, clock, failed).run_once()
    first.close()  # tiến trình chết: kết nối mất, không dọn gì

    second = PgOutbox(pilot_db.url)  # khởi động lại
    statuses = Counter(item.status for item in second.items())
    assert statuses == {"da_gui": 7, "dang_gui": 13}

    resumed = CountingAdapter(Channel.ZALO)
    worker = _worker(second, resumed, clock, failed)
    assert worker.run_once() == 0  # còn trong hạn giữ của tiến trình cũ: chưa ai được lấy
    clock.advance(seconds=CLAIM_LEASE.total_seconds() + 1)
    assert worker.run_once() == 13

    delivered = stopped.delivered + resumed.delivered
    assert set(delivered) == {f"key-{i}" for i in range(20)}
    assert all(count == 1 for count in delivered.values())
    assert all(item.status == "da_gui" for item in second.items())
    assert not failed
    second.close()


def test_two_workers_never_take_the_same_row_pg(pilot_db):
    """Hai tiến trình gửi, hai kết nối, cùng một bảng: tiến trình thứ hai chạy chen vào giữa lượt gửi của tiến trình thứ
    nhất. Dòng đang được một bên giữ thì bên kia bỏ qua (khóa dòng bỏ qua dòng đang khóa); mỗi tin tới nơi đúng một lần."""
    clock = Clock()
    one, two = PgOutbox(pilot_db.url, batch=5), PgOutbox(pilot_db.url, batch=5)
    for row in _rows(12):
        assert one.add(row)
    failed: list[OutboundItem] = []
    first_adapter, second_adapter = CountingAdapter(Channel.ZALO), CountingAdapter(Channel.ZALO)
    first, second = _worker(one, first_adapter, clock, failed), _worker(two, second_adapter, clock, failed)

    first_adapter.interleave = second.run_once
    assert first.run_once() == 5
    assert second_adapter.calls == 5  # tiến trình thứ hai lấy đúng năm dòng khác
    assert first.run_once() + second.run_once() == 2

    delivered = first_adapter.delivered + second_adapter.delivered
    assert set(delivered) == {f"key-{i}" for i in range(12)}
    assert all(count == 1 for count in delivered.values())
    assert not set(first_adapter.delivered) & set(second_adapter.delivered)
    one.close()
    two.close()


def test_a_claim_is_atomic_and_skips_locked_rows_pg(pilot_db):
    """``due`` giữ dòng ngay trong câu lệnh chọn: kết nối khác gọi ngay sau, chưa ai ghi gì thêm, cũng không thấy lại các
    dòng đó. Dòng mà một tiến trình khác đang khóa (giao dịch chưa xác nhận) thì bị bỏ qua, không phải chờ."""
    one, two = PgOutbox(pilot_db.url, batch=4), PgOutbox(pilot_db.url)
    for row in _rows(10):
        assert one.add(row)
    first = [item.item_id for item in one.due(T0, [Channel.ZALO])]
    assert first == [f"out-{i}" for i in range(4)]

    holder = pilot_db.connect()
    try:
        holder.run("START TRANSACTION")
        holder.run("SELECT item_id FROM cuunan.citizen_outbox WHERE item_id = 'out-4' FOR UPDATE")
        two.con.run("SET statement_timeout = 3000")  # chờ khóa thì hỏng sau 3 giây thay vì treo
        second = [item.item_id for item in two.due(T0, [Channel.ZALO])]
        assert second == [f"out-{i}" for i in range(5, 10)]
        holder.run("ROLLBACK")
    finally:
        holder.close()
    assert [item.item_id for item in two.due(T0, [Channel.ZALO])] == ["out-4"]
    assert {item.status for item in one.items()} == {"dang_gui"}
    one.close()
    two.close()


def test_messages_of_one_transition_are_written_together_pg(pilot_db):
    """Các tin của một lần chuyển trạng thái vào hàng trong một giao dịch: một dòng hỏng thì không dòng nào được ghi."""
    outbox = PgOutbox(pilot_db.url)
    good, other = _rows(2)
    broken = other.model_copy(update={"item_id": good.item_id})  # trùng khóa chính
    with pytest.raises(Exception, match="citizen_outbox"):
        outbox.add_all([good, broken])
    assert outbox.items() == []
    assert outbox.add_all(_rows(2)) == 2
    assert [item.item_id for item in outbox.items()] == ["out-0", "out-1"]
    outbox.close()


def test_retry_and_fallback_state_round_trips_pg(pilot_db):
    """Mọi trường của dòng (số lượt, giờ thử lại, kênh sau khi rơi về SMS, nhãn mô phỏng, bản SMS) đọc lại đúng như đã
    ghi; ứng dụng không xóa được dòng nào."""
    from pg8000.exceptions import DatabaseError

    outbox = PgOutbox(pilot_db.url)
    [row] = _rows(1)
    assert outbox.add(row.model_copy(update={"sms": "Doi cuu ho dang den. Tin tu dong. Khan cap goi 112."}))
    sms = row.message.model_copy(update={"channel": Channel.SMS})
    changed = row.model_copy(
        update={
            "message": sms,
            "status": "cho_gui",
            "attempts": 3,
            "fallback_used": True,
            "simulated": True,
            "next_attempt_at": T0.replace(minute=17),
            "sms": "Doi cuu ho dang den. Tin tu dong. Khan cap goi 112.",
        }
    )
    outbox.save(changed)
    assert outbox.items() == [changed]
    assert outbox.due(T0, [Channel.ZALO]) == []  # kênh đã đổi sang SMS, chưa tới giờ
    assert [i.item_id for i in outbox.due(T0.replace(minute=17), [Channel.SMS])] == [row.item_id]
    outbox.close()
    con = pilot_db.connect()  # tài khoản của ứng dụng
    try:
        with pytest.raises(DatabaseError):
            con.run("DELETE FROM cuunan.citizen_outbox")
    finally:
        con.close()


def test_p1_is_claimed_first_and_the_limit_holds_pg(pilot_db):
    """F30 T062: hạng của sự vụ do tiến trình gửi đưa vào quyết định dòng nào được giữ trước; cùng hạng thì theo thứ tự
    vào hàng; sự vụ không có trong bảng hạng đi sau."""
    outbox = PgOutbox(pilot_db.url, batch=5)
    for item in _rows(6):
        assert outbox.add(item)
    ranks = {"inc-4": 0, "inc-1": 2, "inc-5": 0}
    assert [i.item_id for i in outbox.due(T0, [Channel.ZALO], ranks=ranks, limit=1)] == ["out-4"]
    assert [i.item_id for i in outbox.due(T0, [Channel.ZALO], ranks=ranks)] == [
        "out-5",
        "out-1",
        "out-0",
        "out-2",
        "out-3",
    ]
    outbox.close()


def test_rows_are_not_stuck_when_the_clock_steps_back_pg(pilot_db):
    """Đồng hồ lùi 3 giờ: dòng hẹn thử lại, dòng bị kênh bảo chờ và dòng đang giữ dở đều được lấy lại; hẹn còn đúng hạn
    thì vẫn chờ."""
    outbox = PgOutbox(pilot_db.url)
    retry, refused, held, waiting = _rows(4)
    for item in (retry, refused, held, waiting):
        assert outbox.add(item)
    now = T0 + timedelta(hours=3)
    assert len(outbox.due(now, [Channel.ZALO])) == 4
    outbox.save(retry.model_copy(update={"attempts": 1, "next_attempt_at": now + BACKOFF[0]}))
    outbox.save(refused.model_copy(update={"refused": 4, "next_attempt_at": now + timedelta(seconds=65)}))
    outbox.save(waiting.model_copy(update={"attempts": 4, "next_attempt_at": T0 + BACKOFF[3]}))
    assert [i.item_id for i in outbox.due(now + timedelta(seconds=1), [Channel.ZALO])] == ["out-3"]
    outbox.save(waiting.model_copy(update={"attempts": 4, "next_attempt_at": T0 + BACKOFF[3]}))
    assert [i.item_id for i in outbox.due(T0, [Channel.ZALO])] == ["out-0", "out-1", "out-2"]
    outbox.close()


def test_newer_status_follows_the_same_rule_pg(pilot_db):
    """F30 T063: cùng luật thay tin với bản bộ nhớ, và trạng thái "đã thay" ghi được vào bảng."""
    outbox = PgOutbox(pilot_db.url)
    base = _rows(1)[0]

    def item(key: str, template: str, **update: object) -> OutboundItem:
        message = base.message.model_copy(update={"template_id": template})
        return base.model_copy(
            update={
                "item_id": key,
                "idempotency_key": key,
                "message": message,
                "incident_id": "inc-9",
                **update,
            }
        )

    old, ticket = item("den", "DOI_DANG_DEN"), item("phieu", "TIEP_NHAN")
    other = item("khac", "XAC_NHAN_AN_TOAN", incident_id="inc-8")
    safe = item("an-toan", "XAC_NHAN_AN_TOAN")
    for row in (old, ticket, other, safe):
        assert outbox.add(row)
    newer = outbox.newer_status(old, [Channel.ZALO])
    assert newer is not None
    assert newer.item_id == "an-toan"
    assert outbox.newer_status(ticket, [Channel.ZALO]) is None
    assert outbox.newer_status(other, [Channel.ZALO]) is None
    assert outbox.newer_status(old, [Channel.SMS]) is None  # tin mới nằm ở kênh không có bộ nối
    outbox.save(old.model_copy(update={"status": "da_thay", "superseded_by": "an-toan"}))
    assert [i.item_id for i in outbox.due(T0, [Channel.ZALO])] == ["phieu", "khac", "an-toan"]
    outbox.close()


def test_overdue_rows_are_marked_once_and_still_claimed_pg(pilot_db):
    """Tin của sự vụ P1 chờ quá lâu: đổi trạng thái đúng một lần, vẫn được lấy để gửi tiếp."""
    outbox = PgOutbox(pilot_db.url)
    for item in _rows(3):
        assert outbox.add(item)
    late = outbox.mark_overdue(T0, ["inc-1"], [Channel.ZALO])
    assert [(i.item_id, i.status, i.overdue) for i in late] == [("out-1", "chua_gui_duoc", True)]
    assert outbox.mark_overdue(T0, ["inc-1"], [Channel.ZALO]) == []
    assert outbox.mark_overdue(T0 - timedelta(minutes=1), ["inc-0"], [Channel.ZALO]) == []
    assert outbox.mark_overdue(T0, ["inc-0"], [Channel.SMS]) == []
    assert [i.item_id for i in outbox.due(T0, [Channel.ZALO])] == ["out-0", "out-1", "out-2"]
    outbox.close()
