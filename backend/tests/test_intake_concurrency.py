"""Tiếp nhận tin không giữ khóa kho trong lúc trích xuất (audit r4).

Trước đây ``ingest`` giữ ``store.lock`` suốt cả đồ thị tiếp nhận, kể cả lời gọi LLM (tới ``llm_timeout_s`` = 60 s):
mọi lệnh của người trực, các truy vấn đọc, I4/I5 và tin khác đều đứng chờ. Nay bước trích xuất chạy ngoài khóa; chỉ
bước ghi (nhật ký EXTRACT, gộp, xếp mức, báo tin) chạy dưới khóa, theo đúng thứ tự nhận tin, nên kết quả gộp trùng
giống hệt như khi xử lý lần lượt.
"""

from __future__ import annotations

import logging
import threading

from fastapi.testclient import TestClient

from cuunan.api import main as api
from cuunan.domain.enums import Channel, Hazard, Vulnerable, WaterTrend
from cuunan.extraction import LlmFields
from cuunan.service import CommandCenter, IngestResult
from cuunan.service.center import IntakeSupersededError
from tests.test_api import CHI_HUY
from tests.test_center_flow import MSG_A, MSG_B

FIELDS = LlmFields(
    reporter_is_victim=False,
    people_count=2,
    vulnerable=[Vulnerable.NGUOI_GIA],
    hazards=[Hazard.MAC_KET],
    water_trend=WaterTrend.DANG_LEN,
    says_already_safe=False,
    address_text="thôn Mỹ Xuân xã Hòa Thịnh huyện Tây Hòa Phú Yên",
    confidence=0.9,
)
SLOW = "Cứu với"  # chỉ có trong MSG_A: tin A là tin gặp mô hình chậm


class GatedLlm:
    """LLM giả. Tin chứa ``gate_on`` chờ tới khi được thả (mô hình chậm); ``barrier``: các lời gọi phải chạy cùng lúc."""

    provider = "ollama"
    cloud = False

    def __init__(self, gate_on: str | None = None, barrier: threading.Barrier | None = None) -> None:
        self.gate_on = gate_on
        self.barrier = barrier
        self.entered = threading.Event()  # tin bị chặn đã vào LLM
        self.release = threading.Event()
        self.passed = threading.Event()  # một tin không bị chặn đã trích xuất xong

    def model_for(self, large: bool) -> str:
        return "fake-small"

    def extract(self, text: str, *, large: bool = False) -> LlmFields:
        if self.barrier is not None:
            self.barrier.wait()
        if self.gate_on is not None and self.gate_on in text:
            self.entered.set()
            assert self.release.wait(10)
        else:
            self.passed.set()
        return FIELDS


class Ingest(threading.Thread):
    def __init__(self, center: CommandCenter, text: str) -> None:
        super().__init__(daemon=True)
        self.center, self.text = center, text
        self.result: IngestResult | None = None
        self.error: BaseException | None = None

    def run(self) -> None:
        try:
            self.result = self.center.ingest(self.text, Channel.ZALO)
        except BaseException as exc:  # kiểm thử đọc lại lỗi ở luồng chính
            self.error = exc


def _actions(center: CommandCenter, action: str) -> list[str]:
    return [e.payload["msg_id"] for e in center.ledger if e.action == action]


def test_the_store_lock_is_free_while_the_llm_works(settings, clock):
    llm = GatedLlm(gate_on=SLOW)
    center = CommandCenter(settings, client=llm, clock=clock)
    a = Ingest(center, MSG_A)
    a.start()
    try:
        assert llm.entered.wait(5)
        got = center.store.lock.acquire(timeout=2)
        if got:
            center.store.lock.release()
        assert got, "ingest giữ khóa kho suốt lời gọi LLM"
        assert center.queue() == []  # bàn trực vẫn đọc được; tin đang trích xuất chưa thành sự vụ
        assert center.tick() == []  # giám sát I4/I5 vẫn chạy
        assert _actions(center, "MSG:RECEIVED")
        assert not _actions(center, "EXTRACT")
    finally:
        llm.release.set()
        a.join(10)
    assert a.error is None
    assert a.result is not None
    assert not a.result.merged
    assert center.store.msg_to_incident[a.result.msg_id] == a.result.incident_id
    assert center.ledger.verify()


def test_two_messages_extract_at_the_same_time_and_still_merge(settings, clock):
    # Hai lời gọi LLM phải gặp nhau ở barrier: nếu tin thứ hai còn chờ khóa kho thì barrier hết giờ và cả hai lỗi.
    llm = GatedLlm(barrier=threading.Barrier(2, timeout=5))
    center = CommandCenter(settings, client=llm, clock=clock)
    runs = [Ingest(center, MSG_A), Ingest(center, MSG_B)]
    for r in runs:
        r.start()
    for r in runs:
        r.join(15)
    assert [r.error for r in runs] == [None, None]
    results = [r.result for r in runs if r.result is not None]
    assert len(results) == 2
    assert len(center.store.incidents) == 1  # gộp trùng vẫn đúng: một hộ, một sự vụ
    assert {r.incident_id for r in results} == set(center.store.incidents)
    received = _actions(center, "MSG:RECEIVED")
    # Tin nhận trước được ghi trước; tin sau gộp vào sự vụ của nó.
    assert _actions(center, "EXTRACT") == received
    assert center.incident(results[0].incident_id).report_ids == received
    assert [r.merged for r in sorted(results, key=lambda r: received.index(r.msg_id))] == [False, True]
    assert center.ledger.verify()


def test_a_later_message_waits_for_an_earlier_slow_one(settings, clock):
    llm = GatedLlm(gate_on=SLOW)
    center = CommandCenter(settings, client=llm, clock=clock)
    a, b = Ingest(center, MSG_A), Ingest(center, MSG_B)
    a.start()
    try:
        assert llm.entered.wait(5)
        b.start()
        assert llm.passed.wait(5), "tin B không trích xuất được khi tin A đang chờ LLM"
        b.join(0.5)
        assert b.is_alive(), "tin B được ghi trước tin A nhận trước nó"
        assert center.store.incidents == {}
    finally:
        llm.release.set()
        a.join(10)
        b.join(10)
    assert (a.error, b.error) == (None, None)
    assert a.result is not None
    assert b.result is not None
    assert (a.result.merged, b.result.merged) == (False, True)
    assert b.result.incident_id == a.result.incident_id
    assert center.incident(a.result.incident_id).report_ids == [a.result.msg_id, b.result.msg_id]
    assert _actions(center, "EXTRACT") == [a.result.msg_id, b.result.msg_id]
    assert center.ledger.verify()


def test_the_wait_for_an_earlier_message_is_bounded(settings, clock, caplog):
    # Tin trước bị treo lâu hơn mọi lần gọi LLM nó được phép (6 x 0,5 s): tin sau không chờ mãi.
    llm = GatedLlm(gate_on=SLOW)
    center = CommandCenter(settings.model_copy(update={"llm_timeout_s": 0.5}), client=llm, clock=clock)
    a, b, c = Ingest(center, MSG_A), Ingest(center, MSG_B), Ingest(center, MSG_B + " Cập nhật: nước vẫn lên.")
    a.start()
    try:
        assert llm.entered.wait(5)
        with caplog.at_level(logging.WARNING, logger="cuunan.service.center"):
            b.start()
            b.join(10)
        assert not b.is_alive()
        assert b.error is None
        assert b.result is not None
        assert not b.result.merged
        assert a.is_alive()
        assert any("thứ tự" in r.getMessage() for r in caplog.records)
        c.start()  # tin trễ đã bị bỏ qua một lần thì tin sau không chờ nó thêm 3 s nữa
        c.join(2)
        assert not c.is_alive()
        assert c.error is None
        assert c.result is not None
        assert c.result.merged
        assert a.is_alive()
    finally:
        llm.release.set()
        a.join(10)
    assert a.error is None
    assert a.result is not None
    assert a.result.merged
    assert a.result.incident_id == b.result.incident_id
    assert center.ledger.verify()


def test_a_demo_reset_during_extraction_drops_the_message(settings, clock, commander, monkeypatch):
    llm = GatedLlm(gate_on=SLOW)
    center = CommandCenter(settings, client=llm, clock=clock)
    waiting = threading.Event()
    await_turn = center._await_turn

    def spy(*args: object) -> None:
        waiting.set()  # B còn giữ khóa kho tới lúc chờ lượt: làm mới chỉ chạy được khi B đã thật sự chờ
        await_turn(*args)  # type: ignore[arg-type]

    monkeypatch.setattr(center, "_await_turn", spy)
    a, b = Ingest(center, MSG_A), Ingest(center, MSG_B)
    a.start()
    try:
        assert llm.entered.wait(5)
        b.start()
        assert waiting.wait(5)  # B đã trích xuất xong, đang chờ tới lượt sau A
        center.reset_demo(commander)
        b.join(5)  # làm mới đánh thức tin đang chờ lượt: nó bỏ đi, không đợi A
        assert not b.is_alive()
    finally:
        llm.release.set()
        a.join(10)
    for run in (a, b):
        assert isinstance(run.error, IntakeSupersededError)
        assert "làm mới" in str(run.error)
    store = center.store
    assert (store.incidents, store.messages, store.msg_to_incident) == ({}, {}, {})
    assert center._extracted == {}
    # Chuỗi nhật ký mới không có dòng nào của tin thuộc thế hệ cũ.
    assert [e.action for e in center.ledger] == ["LEDGER:CHUOI_MOI"]
    assert center.ledger.verify()
    again = center.ingest(MSG_B, Channel.ZALO)  # bàn trực dùng tiếp bình thường
    assert not again.merged
    assert len(store.incidents) == 1


def test_over_http_the_desk_answers_while_a_message_is_extracting(settings, monkeypatch):
    llm = GatedLlm(gate_on=SLOW)
    monkeypatch.setattr(api, "get_settings", lambda: settings)
    monkeypatch.setattr(api, "CommandCenter", lambda s: CommandCenter(s, client=llm))
    with TestClient(api.app) as client:
        sent = []
        post = threading.Thread(
            target=lambda: sent.append(client.post("/api/messages", json={"text": MSG_A, "channel": "web"}))
        )
        post.start()
        try:
            assert llm.entered.wait(5)
            assert client.get("/api/incidents").json() == []  # trước đây đứng chờ tới khi LLM trả lời
            assert client.post("/api/demo/reset", headers=CHI_HUY).status_code == 200
        finally:
            llm.release.set()
            post.join(10)
        (r,) = sent
        assert r.status_code == 201
        assert client.get(f"/api/tickets/{r.json()['ticket_code']}").status_code == 404
        assert client.get("/api/incidents").json() == []
        assert client.get("/health").json()["ledger_valid"] is True


RELATIVE_P2 = (
    "Nhà bà ngoại em 82 tuổi ở thôn Mỹ Xuân xã Hòa Thịnh huyện Tây Hòa Phú Yên, nước vào nhà, bà cần nước uống và thuốc."
    " Em ở Sài Gòn không về được"
)
VICTIM_P2 = "Nhà tôi ở thôn Mỹ Xuân xã Hòa Thịnh huyện Tây Hòa Phú Yên, nước vào nhà, cần nước uống và thuốc cho bà 82 tuổi"


def test_a_tick_during_extraction_does_not_mark_stale_or_message_the_citizen(settings, clock):
    """Rà soát r4: tác vụ nền I4/I5 chạy khi một tin đã nhận còn đang trích xuất (ngoài khóa) thấy sự vụ thiếu tin đó.

    Người thân báo hộ lúc T0; lúc T0+6h01 chính người dân nhắn. Nếu I5 chạy giữa lúc tin của người dân đang trích xuất,
    sự vụ từng bị đưa sang STALE và người dân nhận tin "còn nguy hiểm không" dù vừa nhắn. Kết quả phải giống như xử lý
    lần lượt (tiếp nhận rồi mới tick): sự vụ ở TRIAGED, không có tin gửi đi.
    """
    from cuunan.domain.enums import SenderKind

    center = CommandCenter(settings, use_configured_client=False, clock=clock)
    first = center.ingest(RELATIVE_P2, Channel.ZALO, sender_kind=SenderKind.NGUOI_THAN)
    assert first.priority == "P2"
    clock.advance(
        hours=6, minutes=1
    )  # trình phát lại đặt đồng hồ tới giờ của tin kế tiếp trước khi tiếp nhận

    entered, release = threading.Event(), threading.Event()
    real = center.extraction.extract

    def slow(msg):  # type: ignore[no-untyped-def]
        entered.set()
        assert release.wait(10)
        return real(msg)

    center.extraction.extract = slow  # type: ignore[method-assign]
    sent_before = len(center.store.outbox)
    results: list[IngestResult] = []
    worker = threading.Thread(
        target=lambda: results.append(center.ingest(VICTIM_P2, Channel.ZALO, sender_kind=SenderKind.NAN_NHAN))
    )
    worker.start()
    assert entered.wait(10)
    center.tick()  # một lượt của tác vụ nền, đúng lúc tin đang trích xuất
    release.set()
    worker.join(10)
    center.tick()  # lượt tick của trình phát lại sau khi tiếp nhận

    assert results[0].incident_id == first.incident_id
    assert center.incident(first.incident_id).state.value == "TRIAGED"
    assert "STATE:TRIAGED->STALE" not in [e.action for e in center.ledger.for_incident(first.incident_id)]
    assert [m.template_id for m in center.store.outbox[sent_before:]] == []
