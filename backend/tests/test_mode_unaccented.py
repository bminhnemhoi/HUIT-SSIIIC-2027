"""OFFLINE, bộ đệm rỗng, máy khách cục bộ hỏng: tin không dấu và tin dùng tên xã cũ không bị mất (F19 T003, AC-F19-13).

Bộ quy tắc là đường lùi cuối. Hai tin khó nhất của người dân (viết không dấu, và gọi bằng tên đơn vị hành chính trước
1/7/2025) phải vào hàng đợi với nhãn ``rules`` và có vị trí đủ để điều đội, chứ không rơi ra ngoài.
"""

from __future__ import annotations

from cuunan.config import LlmProvider, OperatingMode
from cuunan.domain.enums import Channel
from cuunan.extraction import LlmError
from cuunan.service import CommandCenter

UNACCENTED = "cuu voi nuoc len toi mai nha"
UNACCENTED_WITH_PLACE = "cuu voi nuoc len toi mai nha o thon My Xuan xa Hoa Thinh huyen Tay Hoa Phu Yen"
# Địa danh trước sáp nhập: huyện Tây Hòa, tỉnh Phú Yên (nay thuộc tỉnh Đắk Lắk)
OLD_COMMUNE = (
    "Nước ngập tới ngực, nhà tôi ở xã Hòa Thịnh, huyện Tây Hòa, tỉnh Phú Yên, có bà 85 tuổi liệt giường"
)


class LocalModelDown:
    """Máy khách cục bộ giả (chạy trên máy này) mà tiến trình mô hình không chạy."""

    provider = "ollama"
    cloud = False

    def __init__(self) -> None:
        self.calls = 0

    def model_for(self, large: bool) -> str:
        return "fake-local"

    def extract(self, text: str, *, large: bool = False):
        self.calls += 1
        raise LlmError("ollama: không kết nối được")


def _offline(settings, tmp_path):
    s = settings.model_copy(
        update={
            "mode": OperatingMode.OFFLINE,
            "llm_provider": LlmProvider.OLLAMA,
            "llm_cache_path": tmp_path / "empty-cache.json",
            "llm_cache_seed_path": None,
        }
    )
    llm = LocalModelDown()
    return CommandCenter(s, client=llm), llm


def test_unaccented_old_commune_offline_not_dropped(settings, tmp_path):
    center, llm = _offline(settings, tmp_path)
    bare = center.ingest(UNACCENTED, Channel.ZALO, phone="0900000141")
    placed = center.ingest(UNACCENTED_WITH_PLACE, Channel.ZALO, phone="0900000142")
    old = center.ingest(OLD_COMMUNE, Channel.ZALO, phone="0900000143")

    assert llm.calls == 3  # máy khách cục bộ được thử cả ba lần, và hỏng cả ba
    extracts = [e for e in center.ledger if e.action == "EXTRACT"]  # ghi trước khi có sự vụ: theo thứ tự tin
    assert len(extracts) == 3
    for e in extracts:
        assert e.payload["source"] == "rules"
        assert e.payload["llm_error"]
    # Không tin nào rơi: cả ba có sự vụ và nằm trong hàng đợi (hai tin cùng thôn có thể gộp thành một sự vụ).
    queued = {q["incident_id"] for q in center.queue()}
    assert {bare.incident_id, placed.incident_id, old.incident_id} <= queued

    # Tên xã cũ giải ra được đơn vị hiện hành: có vị trí để điều đội.
    loc = center.incident(old.incident_id).location
    assert loc is not None
    assert loc.in_area is True
    assert center.ledger.verify()
