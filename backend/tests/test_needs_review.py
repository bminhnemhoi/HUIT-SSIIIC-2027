"""Phương án C của F03: thử lại hai lần rồi chuyển vào hàng "Cần người xem" (F03 T004, T005; AC-F03-08).

Ba ca đầu viết trước mã (c2cca7f, xfail strict), xanh từ F03 T007 và F07 T041. Lỗi mang `fault` nói rõ loại hỏng: không
suy loại từ câu chữ của thông báo lỗi. Các ca sau thêm cùng mã: lỗi hạ tầng không làm ngập hàng, chạy lại một tin.
"""

from __future__ import annotations

from typing import Any

import httpx
import pytest

from cuunan.config import LlmProvider
from cuunan.domain.enums import Channel, Hazard, IncidentState, Priority, Vulnerable, WaterTrend
from cuunan.extraction import LlmError, LlmFields, OllamaClient
from cuunan.service import CommandCenter, ReviewDecision
from tests.test_center_flow import MSG_A, RELATIVE_P2


class BrokenLlm:
    """Máy khách giả cục bộ (không rời máy) mà đầu ra luôn hỏng."""

    provider = "ollama"
    cloud = False

    def __init__(self, error: Exception) -> None:
        self.error = error
        self.calls = 0

    def model_for(self, large: bool) -> str:
        return "fake-small"

    def extract(self, text: str, *, large: bool = False, attempt: int = 0):
        self.calls += 1
        raise self.error


class ContradictoryLlm(BrokenLlm):
    """Đúng cấu trúc, sai nghĩa: nạn nhân đang kẹt trên mái mà mô hình khẳng định "đã an toàn"."""

    def __init__(self) -> None:
        super().__init__(LlmError("không dùng"))

    def extract(self, text: str, *, large: bool = False, attempt: int = 0) -> LlmFields:
        self.calls += 1
        return LlmFields(
            reporter_is_victim=True,
            people_count=1,
            vulnerable=[],
            hazards=[Hazard.MAC_KET],
            water_trend=WaterTrend.DANG_RUT,
            says_already_safe=True,
            is_reshare=True,
            address_text="thôn Mỹ Xuân xã Hòa Thịnh huyện Tây Hòa Phú Yên",
            confidence=0.95,
        )


def _center(settings, llm: BrokenLlm) -> CommandCenter:
    return CommandCenter(settings.model_copy(update={"llm_provider": LlmProvider.OLLAMA}), client=llm)


def _items(center: CommandCenter) -> list[Any]:
    queue = getattr(center.store, "needs_review", {})
    return list(queue.values() if hasattr(queue, "values") else queue)


def _only_item(center: CommandCenter) -> Any:
    items = _items(center)
    assert len(items) == 1, f"hàng Cần người xem có {len(items)} mục, cần đúng 1"
    return items[0]


def _text(value: Any) -> str:
    """Giá trị chuỗi của một trường, dù là chuỗi hay enum."""
    return str(getattr(value, "value", value))


def test_two_retries_then_needs_review(settings):
    """Sai ở mọi lần gọi: đúng 3 lần gọi (1 đầu, 2 thử lại), rồi một mục trong hàng với `attempts = 2`; sự vụ chưa là P1
    sang REVIEW."""
    llm = BrokenLlm(LlmError("ollama: ValidationError (1 lỗi)", fault="sai_cau_truc"))
    center = _center(settings, llm)
    r = center.ingest(RELATIVE_P2, Channel.ZALO)
    assert llm.calls == 3
    item = _only_item(center)
    assert item.attempts == 2
    assert _text(item.reason) == "sai_cau_truc"
    assert item.incident_id == r.incident_id
    inc = center.incident(r.incident_id)
    assert inc.triage is not None
    assert inc.triage.category != Priority.P1
    assert inc.state == IncidentState.REVIEW
    assert center.ledger.verify()


def test_p1_keeps_place_with_note(settings):
    """Sự vụ P1 giữ chỗ ở hàng P1 (không bị đẩy xuống REVIEW), mục trong hàng ghi mức lúc thêm là P1."""
    llm = BrokenLlm(LlmError("ollama: ValidationError (1 lỗi)", fault="sai_cau_truc"))
    center = _center(settings, llm)
    r = center.ingest(MSG_A, Channel.ZALO)
    assert llm.calls == 3
    item = _only_item(center)
    assert _text(item.priority_at_flag) == "P1"
    inc = center.incident(r.incident_id)
    assert inc.triage is not None
    assert inc.triage.category == Priority.P1
    assert inc.state != IncidentState.REVIEW


def test_semantic_rejection_logged(settings):
    """AC-F03-08: đầu ra đúng cấu trúc nhưng sai nghĩa bị loại và việc loại được ghi, chỉ mang mã, không có văn bản tin."""
    llm = ContradictoryLlm()
    center = _center(settings, llm)
    center.ingest(MSG_A, Channel.ZALO)
    rejected = [e for e in center.ledger if e.action == "EXTRACT:LOAI"]
    assert rejected, "không có bản ghi EXTRACT:LOAI"
    payload = rejected[0].payload
    assert {"msg_id", "reason", "attempt"} <= set(payload)
    assert "0900000123" in MSG_A  # tin gốc có số điện thoại thật, nên kiểm tra bên dưới có nghĩa
    assert "Mỹ Xuân" not in str(payload)
    assert "0900000123" not in str(payload)


def test_a_dead_model_server_does_not_flood_the_queue(settings):
    """Máy chủ mô hình tắt là lỗi hạ tầng: mọi tin chạy bằng quy tắc, không thử lại, không tin nào vào hàng."""
    llm = BrokenLlm(LlmError("ollama: ConnectError"))
    center = _center(settings, llm)
    r = center.ingest(RELATIVE_P2, Channel.ZALO)
    assert llm.calls == 1
    assert _items(center) == []
    assert center.incident(r.incident_id).state == IncidentState.TRIAGED


def test_a_timeout_is_not_retried_but_needs_a_look(settings):
    llm = BrokenLlm(LlmError("ollama: ReadTimeout", fault="het_thoi_gian"))
    center = _center(settings, llm)
    center.ingest(RELATIVE_P2, Channel.ZALO)
    assert llm.calls == 1  # không nhân thời gian chờ (F07 research R-05)
    item = _only_item(center)
    assert (item.reason, item.attempts) == ("het_thoi_gian", 0)


def test_retry_that_works_leaves_no_item(settings):
    """Lượt thử lại trả kết quả tốt: dùng kết quả đó, vẫn ghi lượt bị loại, không cần người xem."""

    class SecondTimeLucky(BrokenLlm):
        def extract(self, text: str, *, large: bool = False, attempt: int = 0):
            self.calls += 1
            if attempt == 0:
                raise self.error
            return GOOD

    llm = SecondTimeLucky(LlmError("ollama: ValidationError (1 lỗi)", fault="sai_cau_truc"))
    center = _center(settings, llm)
    center.ingest(RELATIVE_P2, Channel.ZALO)
    assert llm.calls == 2
    assert _items(center) == []
    extract = next(e for e in center.ledger if e.action == "EXTRACT")
    assert extract.payload["source"] == "live"
    assert extract.payload["attempts"] == 2
    assert extract.payload["needs_review"] is False
    assert [e.payload["attempt"] for e in center.ledger if e.action == "EXTRACT:LOAI"] == [1]


GOOD = LlmFields(
    reporter_is_victim=False,
    people_count=6,
    vulnerable=[],
    hazards=[Hazard.NUOC_DANG],
    water_trend=WaterTrend.DANG_LEN,
    says_already_safe=False,
    address_text=None,
    confidence=0.9,
)


class RepairableLlm(BrokenLlm):
    """Hỏng cho tới khi được sửa (người trực bấm chạy lại sau khi mô hình khỏe lại)."""

    def __init__(self) -> None:
        super().__init__(LlmError("ollama: ValidationError (1 lỗi)", fault="sai_cau_truc"))
        self.fixed = False

    def extract(self, text: str, *, large: bool = False, attempt: int = 0):
        if self.fixed:
            self.calls += 1
            return GOOD
        return super().extract(text, large=large, attempt=attempt)


def test_rerun_updates_the_incident_and_keeps_what_the_operator_set(settings, operator):
    """Chạy lại thành công: số người của tin được cập nhật; nhóm người trực đã sửa và vị trí đã ghim không bị ghi đè."""
    llm = RepairableLlm()
    center = _center(settings, llm)
    iid = center.ingest(RELATIVE_P2, Channel.ZALO).incident_id
    center.fields.edit(iid, operator, "gọi lại: có người chạy thận", vulnerable=[Vulnerable.BENH_NEN])
    center.set_location(iid, 12.889, 109.257, operator, "ghim theo lời kể")
    sent = len(center.store.outbox)
    item = _only_item(center)
    llm.fixed = True
    out = center.needs_review.rerun(item.item_id, operator)
    assert out == {
        "item_id": item.item_id,
        "status": "da_chay_lai",
        "new_item_id": None,
        "incident_id": iid,
    }
    inc = center.incident(iid)
    assert len(center.store.incidents) == 1
    assert len(inc.requests) == 1
    assert inc.people_count == 6
    assert inc.requests[0].source.value == "live"
    assert inc.vulnerable == [Vulnerable.BENH_NEN]
    assert (inc.location.lat, inc.location.lon) == (12.889, 109.257)
    assert len(center.store.outbox) == sent  # không gửi lại tin "đã nhận" cho người dân
    assert center.ledger.verify()


def test_failed_rerun_keeps_the_item_open(settings, operator, monkeypatch):
    """Bước ghi của lần chạy lại hỏng giữa chừng: mục vẫn mở để bấm lại, không mất dấu tin."""
    center = _center(settings, RepairableLlm())
    center.ingest(RELATIVE_P2, Channel.ZALO)
    item = _only_item(center)

    def broken(*_args, **_kwargs):
        raise RuntimeError("đĩa đầy")

    with monkeypatch.context() as m:
        m.setattr(center.needs_review, "replace_report", broken)
        with pytest.raises(RuntimeError):
            center.needs_review.rerun(item.item_id, operator)
    assert (item.status, item.rerun_by) == ("mo", None)
    assert center.needs_review.rerun(item.item_id, operator)["status"] == "da_chay_lai"


def test_rerun_is_refused_while_automation_is_stopped(settings, operator):
    center = _center(settings, RepairableLlm())
    center.ingest(RELATIVE_P2, Channel.ZALO)
    item = _only_item(center)
    center.automation.stop("kiểm tra mô hình", operator)
    with pytest.raises(ValueError, match="dừng tự động hóa"):
        center.needs_review.rerun(item.item_id, operator)
    assert item.status == "mo"


def test_reviewing_the_incident_closes_its_item(settings, operator):
    center = _center(settings, RepairableLlm())
    iid = center.ingest(RELATIVE_P2, Channel.ZALO).incident_id
    assert center.incident_detail(iid)["needs_review"]["reason"] == "sai_cau_truc"
    center.review(iid, ReviewDecision(action="giu_muc", reason="đã đọc tin gốc"), operator)
    assert _only_item(center).status == "da_dong"
    assert center.needs_review.rows(operator.actor_id) == []
    assert center.incident_detail(iid)["needs_review"] is None


def test_ollama_retry_changes_the_draw(monkeypatch):
    """Nhiệt độ 0 trả lại y hệt đầu ra hỏng: lượt thử lại đổi nhiệt độ và hạt giống; loại lỗi đi theo nguyên nhân."""
    sent: list[dict[str, Any]] = []

    class Reply:
        def raise_for_status(self) -> None: ...

        def json(self) -> dict[str, Any]:
            return {"message": {"content": "{"}}

    def fake_post(_url, *, json, timeout):
        sent.append(json["options"])
        return Reply()

    monkeypatch.setattr(httpx, "post", fake_post)
    client = OllamaClient("http://127.0.0.1:11434", "m")
    client.cloud = False  # Ollama đã xác nhận chạy ở máy này (PR #208): kiểm thử chỉ xét lời gọi /api/chat
    for attempt in range(2):
        with pytest.raises(LlmError) as err:
            client.extract("nuoc len", attempt=attempt)
        assert err.value.fault == "sai_cau_truc"
    assert sent == [{"temperature": 0}, {"temperature": 0.3, "seed": 1}]


@pytest.mark.parametrize(
    ("error", "fault"),
    [
        (httpx.ReadTimeout("chậm"), "het_thoi_gian"),
        (httpx.ConnectTimeout("tắt"), None),
        (httpx.ConnectError("tắt"), None),
    ],
)
def test_ollama_tells_a_slow_answer_from_a_dead_server(monkeypatch, error, fault):
    def fake_post(*_args, **_kwargs):
        raise error

    monkeypatch.setattr(httpx, "post", fake_post)
    client = OllamaClient("http://127.0.0.1:11434", "m")
    client.cloud = False  # Ollama đã xác nhận chạy ở máy này (PR #208): kiểm thử chỉ xét lời gọi /api/chat
    with pytest.raises(LlmError) as err:
        client.extract("nuoc len")
    assert err.value.fault == fault
