"""Đám mây hỏng giữa chừng ở ONLINE: không mất tin nào (F19 T002, AC-F19-05).

Máy khách đám mây giả chạy tốt hai tin đầu rồi ném ``LlmError`` từ tin thứ ba. Mọi tin vẫn thành sự vụ (hoặc gộp vào
sự vụ có sẵn), tin lỗi mang nhãn ``rules`` và bản ghi ``EXTRACT`` có ``llm_error``.
"""

from __future__ import annotations

from cuunan.config import OperatingMode
from cuunan.domain.enums import Channel, Hazard, WaterTrend
from cuunan.extraction import LlmError, LlmFields
from cuunan.service import CommandCenter

GOOD = LlmFields(
    reporter_is_victim=True,
    people_count=2,
    vulnerable=[],
    hazards=[Hazard.NUOC_DANG],
    water_trend=WaterTrend.DANG_LEN,
    says_already_safe=False,
    address_text="thôn Mỹ Xuân xã Hòa Thịnh huyện Tây Hòa Phú Yên",
    confidence=0.9,
)


class CloudDiesFromThirdCall:
    provider = "anthropic"
    cloud = True

    def __init__(self) -> None:
        self.calls = 0

    def model_for(self, large: bool) -> str:
        return "fake-cloud"

    def extract(self, text: str, *, large: bool = False) -> LlmFields:
        self.calls += 1
        if self.calls >= 3:
            raise LlmError("anthropic: hết hạn mức")
        return GOOD


# Năm tin; tin cuối cùng nói lại hộ của tin đầu bằng lời khác (không trúng bộ đệm), nên có thể gộp hoặc không: phép
# kiểm không phụ thuộc vào việc gộp.
MESSAGES = [
    "Nhà tôi ở thôn Mỹ Xuân xã Hòa Thịnh huyện Tây Hòa Phú Yên nước vào nhà, có ông già 80 tuổi",
    "Nhà ở thôn Phú Thứ xã Hòa Đồng huyện Tây Hòa Phú Yên hết đồ ăn hai ngày rồi",
    "Cứu với nước lên tới mái ở thôn Mỹ Phú xã Hòa Thịnh huyện Tây Hòa Phú Yên, có bà 85 tuổi liệt",
    "Cứu với nước ngập tới ngực ở thôn Phú Lâm xã Hòa Thịnh huyện Tây Hòa Phú Yên, có em bé 2 tháng",
    "Nước đã vào nhà tôi ở thôn Mỹ Xuân xã Hòa Thịnh huyện Tây Hòa Phú Yên, ông già 80 tuổi không đi được",
]


def test_cloud_failure_mid_run_keeps_message(settings):
    llm = CloudDiesFromThirdCall()
    center = CommandCenter(settings.model_copy(update={"mode": OperatingMode.ONLINE}), client=llm)
    for i, text in enumerate(MESSAGES):
        center.ingest(text, Channel.ZALO, phone=f"09000001{i:02d}")

    extracts = [e for e in center.ledger if e.action == "EXTRACT"]
    merged = [e for e in center.ledger if e.action == "MERGE"]
    assert len(extracts) == len(MESSAGES)  # tin nào cũng được trích xuất, lỗi hay không
    # Mọi tin vẫn thành sự vụ hoặc gộp vào sự vụ có sẵn: sự vụ + số tin đã gộp = số tin gửi.
    assert len(center.store.incidents) + len(merged) == len(MESSAGES)

    sources = [e.payload["source"] for e in extracts]
    errors = [e.payload.get("llm_error") for e in extracts]
    assert sources[:2] == ["live", "live"]
    assert errors[:2] == [None, None]
    assert sources[2:] == ["rules"] * (len(MESSAGES) - 2)
    assert all(err and "anthropic" in err for err in errors[2:])
    assert center.ledger.verify()
