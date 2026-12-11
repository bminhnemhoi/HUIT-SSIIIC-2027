"""Phương án C của F03: thử lại hai lần rồi chuyển vào hàng "Cần người xem" (F03 T004, T005; AC-F03-08).

Hàng "Cần người xem" (`store.needs_review`), số lần thử lại và bản ghi `EXTRACT:LOAI` chưa có trong mã (F03 T007
cùng nhóm GĐ1, kèm tín hiệu F07-T041), nên mọi ca là xfail strict với `raises=AssertionError`: hiện mô hình hỏng chỉ được gọi một lần rồi rơi về bộ
quy tắc. Khi mã xong chúng XPASS và bộ kiểm đỏ để nhắc gỡ dấu. Chỉ dùng điểm gài sẵn `CommandCenter(settings, client=...)`
và nhật ký; hàng "Cần người xem" đọc qua `getattr` để thiếu thuộc tính cho ra AssertionError chứ không phải AttributeError.
"""

from __future__ import annotations

from typing import Any

import pytest

from cuunan.config import LlmProvider
from cuunan.domain.enums import Channel, Hazard, IncidentState, Priority, WaterTrend
from cuunan.extraction import LlmError, LlmFields
from cuunan.service import CommandCenter
from tests.test_center_flow import MSG_A, RELATIVE_P2

pending = pytest.mark.xfail(
    strict=True,
    reason="chờ F03 T007: thử lại hai lần, hàng Cần người xem, EXTRACT:LOAI",
    raises=AssertionError,
)


class BrokenLlm:
    """Máy khách giả cục bộ (không rời máy) mà đầu ra luôn hỏng."""

    provider = "ollama"
    cloud = False

    def __init__(self, error: Exception) -> None:
        self.error = error
        self.calls = 0

    def model_for(self, large: bool) -> str:
        return "fake-small"

    def extract(self, text: str, *, large: bool = False):
        self.calls += 1
        raise self.error


class ContradictoryLlm(BrokenLlm):
    """Đúng cấu trúc, sai nghĩa: nạn nhân đang kẹt trên mái mà mô hình khẳng định "đã an toàn"."""

    def __init__(self) -> None:
        super().__init__(LlmError("không dùng"))

    def extract(self, text: str, *, large: bool = False) -> LlmFields:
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


@pending
def test_two_retries_then_needs_review(settings):
    """Sai ở mọi lần gọi: đúng 3 lần gọi (1 đầu, 2 thử lại), rồi một mục trong hàng với `attempts = 2`; sự vụ chưa là P1
    sang REVIEW."""
    llm = BrokenLlm(LlmError("ollama: ValidationError (1 lỗi)"))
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


@pending
def test_p1_keeps_place_with_note(settings):
    """Sự vụ P1 giữ chỗ ở hàng P1 (không bị đẩy xuống REVIEW), mục trong hàng ghi mức lúc thêm là P1."""
    llm = BrokenLlm(LlmError("ollama: ValidationError (1 lỗi)"))
    center = _center(settings, llm)
    r = center.ingest(MSG_A, Channel.ZALO)
    assert llm.calls == 3
    item = _only_item(center)
    assert _text(item.priority_at_flag) == "P1"
    inc = center.incident(r.incident_id)
    assert inc.triage is not None
    assert inc.triage.category == Priority.P1
    assert inc.state != IncidentState.REVIEW


@pending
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
