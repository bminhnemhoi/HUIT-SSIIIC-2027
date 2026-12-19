"""Đầu ra sai của mô hình không bao giờ vào kho (F03 T003, AC-F03-06, AC-F03-07).

Hai kiểu sai: (1) sai cấu trúc, ở mọi lần gọi; (2) đúng cấu trúc nhưng sai nghĩa (người chết không thể "đã an toàn"
cùng lúc đang kẹt, số người âm, mô hình đòi tự xếp mức). Cả hai: sự vụ dựng từ bộ quy tắc với nhãn ``rules``, bản ghi
``EXTRACT`` có ``llm_error``, kho không có đối tượng nào mang trường của đầu ra sai.
"""

from __future__ import annotations

import pytest

from cuunan.config import LlmProvider
from cuunan.domain.enums import Channel, Hazard, Priority, ResultSource, WaterTrend
from cuunan.extraction import LlmError, LlmFields
from cuunan.service import CommandCenter
from tests.test_center_flow import MSG_A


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


def _extract_entries(center: CommandCenter):
    return [e for e in center.ledger if e.action == "EXTRACT"]


@pytest.mark.parametrize(
    "error",
    [
        LlmError("ollama: ValidationError (1 lỗi)", fault="sai_cau_truc"),
        ValueError("not json"),
        KeyError("hazards"),
    ],
    ids=["llm_error", "value_error", "key_error"],
)
def test_invalid_llm_output_never_stored(settings, error):
    llm = BrokenLlm(error)
    center = CommandCenter(settings.model_copy(update={"llm_provider": LlmProvider.OLLAMA}), client=llm)
    for i in range(3):  # "ở mọi lần gọi": ba tin khác nhau, mô hình hỏng cả ba lần
        r = center.ingest(f"{MSG_A} lần {i}", Channel.ZALO, phone=f"090000012{i}")
        assert center.incident(r.incident_id).triage is not None
    entries = _extract_entries(center)
    assert len(entries) == 3
    assert llm.calls == 9  # mỗi tin: một lần đầu và hai lần thử lại (F07 T041)
    for e in entries:
        assert e.payload["source"] == ResultSource.RULES.value
        assert e.payload["llm_error"]
        assert "lần" not in str(
            e.payload["llm_error"]
        )  # chỉ tên loại lỗi, không văn bản tin hay đầu ra mô hình
    assert center.ledger.verify()


class ContradictoryLlm(BrokenLlm):
    """Đúng cấu trúc, sai nghĩa: nạn nhân đang kẹt trên mái mà mô hình khẳng định "đã an toàn", nước rút, tin lặp lại."""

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


def test_contradictory_llm_output_cannot_lower_a_life_case(settings):
    """Mô hình tự mâu thuẫn không đưa được ca tính mạng ra khỏi P1: cờ "đã an toàn" bị bỏ khi nạn nhân đang kẹt, nên
    kho không có yêu cầu nào mang cờ đó, và mức không tụt (bất biến hạ mức chỉ do người)."""
    llm = ContradictoryLlm()
    center = CommandCenter(settings.model_copy(update={"llm_provider": LlmProvider.OLLAMA}), client=llm)
    r = center.ingest(MSG_A, Channel.ZALO)
    assert llm.calls >= 1
    inc = center.incident(r.incident_id)
    assert inc.triage is not None
    assert inc.triage.category == Priority.P1
    assert center._requests, "kho yêu cầu rỗng: kiểm thử không kiểm được gì"
    assert [req for req in center._requests.values() if req.says_already_safe] == []
    assert center.ledger.verify()
