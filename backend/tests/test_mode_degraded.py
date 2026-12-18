"""DEGRADED ở GĐ1: phân đường trích xuất theo độ dài tin (F19 T023, AC-F19-16, research.md R6).

Ở DEGRADED (chỉ còn 4G), tin đã che có độ dài không quá ``degraded_cloud_max_chars`` đi mô hình đám mây nhỏ (qua
POL-003); tin dài hơn đi mô hình cục bộ; không có mô hình cục bộ thì bộ quy tắc. Không leo mô hình lớn. Quy tắc tất
định chọn đường, không phải mô hình (CC-04). ONLINE và OFFLINE giữ nguyên như trước.

Hai máy khách giả ghi lại văn bản nhận được; không có lời gọi mạng thật.
"""

from __future__ import annotations

from cuunan.config import OperatingMode
from cuunan.domain.enums import Channel, Hazard, WaterTrend
from cuunan.extraction import LlmFields
from cuunan.service import CommandCenter

LIMIT = 120

FIELDS = LlmFields(
    reporter_is_victim=True,
    people_count=2,
    vulnerable=[],
    hazards=[Hazard.NUOC_DANG],
    water_trend=WaterTrend.DANG_LEN,
    says_already_safe=False,
    address_text="thôn Mỹ Xuân xã Hòa Thịnh huyện Tây Hòa Phú Yên",
    confidence=0.3,  # thấp: ở ONLINE sẽ leo mô hình lớn; ở DEGRADED thì không
)

SHORT = "Nước vào nhà ở thôn Mỹ Xuân xã Hòa Thịnh huyện Tây Hòa Phú Yên, có hai người"
LONG = (
    "Nhà tôi ở thôn Phú Thứ xã Hòa Đồng huyện Tây Hòa Phú Yên, nước lên từ tối qua tới giờ chưa rút, "
    "trong nhà có hai ông bà già hơn 80 tuổi đi lại khó khăn, điện thoại sắp hết pin, mong đội cứu hộ tới sớm"
)


class Recorder:
    """Máy khách giả: ghi văn bản và cờ ``large`` của từng lời gọi."""

    def __init__(self, provider: str, model: str, *, cloud: bool) -> None:
        self.provider = provider
        self.cloud = cloud
        self._model = model
        self.calls: list[tuple[str, bool]] = []

    def model_for(self, large: bool) -> str:
        return f"{self._model}-lon" if large else self._model

    def extract(self, text: str, *, large: bool = False, attempt: int = 0) -> LlmFields:
        self.calls.append((text, large))
        return FIELDS


def _center(settings, mode=OperatingMode.DEGRADED, *, local=True, local_cloud=False):
    cloud = Recorder("anthropic", "may-dam-may-nho", cloud=True)
    near = Recorder("ollama", "may-cuc-bo", cloud=local_cloud) if local else None
    s = settings.model_copy(update={"mode": mode, "degraded_cloud_max_chars": LIMIT})
    return CommandCenter(s, client=cloud, local_client=near), cloud, near


def _extract(center: CommandCenter):
    return [e for e in center.ledger if e.action == "EXTRACT"][-1].payload


def test_degraded_routes_by_length(settings):
    assert len(SHORT) <= LIMIT < len(LONG)
    center, cloud, near = _center(settings)
    center.ingest(SHORT, Channel.ZALO)
    short = _extract(center)
    center.ingest(LONG, Channel.ZALO)
    long = _extract(center)

    assert [t for t, _ in cloud.calls] == [SHORT]  # chỉ tin ngắn ra đám mây
    assert near is not None
    assert [t for t, _ in near.calls] == [LONG]  # tin dài ở lại máy
    assert not any(large for _, large in cloud.calls + near.calls)  # không leo mô hình lớn
    assert (short["source"], short["route"], short["escalated"]) == ("live", "dam_may_nho", False)
    assert (long["source"], long["route"], long["escalated"]) == ("live", "cuc_bo", False)
    assert short["mode"] == long["mode"] == "DEGRADED"


def test_degraded_long_message_without_local_model_uses_rules(settings):
    center, cloud, _ = _center(settings, local=False)
    center.ingest(LONG, Channel.ZALO)
    entry = _extract(center)
    assert cloud.calls == []  # tin dài không ra đám mây
    assert (entry["source"], entry["route"]) == ("rules", "quy_tac")
    assert "không có mô hình cục bộ" in entry["llm_error"]
    assert entry["needs_review"] is False  # kết quả quy tắc dùng được, không phải lỗi mô hình


def test_a_local_client_that_runs_remotely_is_not_local(settings):
    """Ollama trỏ sang máy khác hoặc mô hình ``:cloud``: văn bản rời máy, nên không được nhận làm mô hình cục bộ."""
    center, cloud, near = _center(settings, local_cloud=True)
    center.ingest(LONG, Channel.ZALO)
    assert near is not None
    assert near.calls == []
    assert cloud.calls == []
    assert _extract(center)["route"] == "quy_tac"


def test_length_is_measured_on_the_masked_text(settings):
    """Số điện thoại đã thành ``[SĐT]`` ở cổng tiếp nhận: ngưỡng tính trên văn bản đã che, đúng văn bản sẽ gửi đi."""
    phone_heavy = SHORT + " gọi " + ", ".join(f"09000001{i:02d}" for i in range(4))
    assert len(phone_heavy) > LIMIT  # văn bản gốc vượt ngưỡng
    center, cloud, near = _center(settings)
    center.ingest(phone_heavy, Channel.ZALO)
    assert len(cloud.calls) == 1  # văn bản đã che (bốn số thành [SĐT]) không vượt ngưỡng
    assert len(cloud.calls[0][0]) <= LIMIT
    assert "0900000100" not in cloud.calls[0][0]
    assert near is not None
    assert near.calls == []


def test_online_ignores_length_and_may_escalate(settings):
    center, cloud, near = _center(settings, mode=OperatingMode.ONLINE)
    center.ingest(LONG, Channel.ZALO)
    assert [(t, large) for t, large in cloud.calls] == [
        (LONG, False),
        (LONG, True),
    ]  # độ tin cậy thấp: leo lớn
    assert near is not None
    assert near.calls == []
    assert "route" not in _extract(center)  # ngoài DEGRADED không có khóa phân đường


def test_offline_never_calls_the_cloud_client(settings):
    center, cloud, near = _center(settings, mode=OperatingMode.OFFLINE)
    center.ingest(SHORT, Channel.ZALO)
    assert cloud.calls == []
    assert near is not None
    assert near.calls == []  # OFFLINE như trước: máy khách chính là đám mây thì dùng quy tắc
