"""Luật đối chiếu ảnh (F21 T020, T021, T023; AC-F21-08 … AC-F21-11). Viết thay Vai C (Minh, 16/12/2026)."""

from __future__ import annotations

import base64
import io
import random
from datetime import UTC, datetime, timedelta

import pytest
from PIL import Image, ImageDraw

from cuunan.domain.enums import Channel
from cuunan.extraction.image_models import ImageFlagKind, RepostSign, TriState, WaterLevel
from cuunan.extraction.vision import FakeVisionClient
from cuunan.fusion.image_checks import IMAGE_RULES, capture_flag
from cuunan.fusion.image_hash import fingerprints, match_distance
from cuunan.service import CommandCenter
from cuunan.service.images import ImageUpload
from tests.durable_tools import durable, kill
from tests.test_image_intake import AC_F21_04, jpeg_b64, roof

HAMLET_2 = "Cứu với, nhà em ở thôn 2 xã Hòa Thịnh huyện Tây Hòa Phú Yên, nước tới mái, 2 mẹ con trên mái. SĐT 0900000101"
MY_XUAN = "Cứu với, nhà ở thôn Mỹ Xuân xã Hòa Thịnh huyện Tây Hòa Phú Yên, nước tới mái, 2 người trên mái. SĐT 0900000102"
# Xã khác: bộ gộp theo văn bản và vị trí không gộp hai tin này, nên kiểm thử chỉ đo phần của ảnh (AC-F21-09)
PHU_THU = (
    "Cứu với, nước ngập tới mái, hai ông bà 80 tuổi kẹt trên gác ở thôn Phú Thứ, xã Hòa Đồng, huyện Tây Hòa"
)


@pytest.fixture
def img_settings(settings, tmp_path):
    return settings.model_copy(update={"media_dir": tmp_path / "media", "vision_cache": tmp_path / "v.json"})


def make(img_settings, clock, n=6):
    client = FakeVisionClient([roof() for _ in range(n)])
    return CommandCenter(img_settings, use_configured_client=False, clock=clock, vision_client=client)


def kinds(center, incident_id):
    return [f.kind for f in center.images.flags(incident_id=incident_id)]


def test_repost_older_than_24h_flagged_and_kept_in_queue(img_settings, clock):
    center = make(img_settings, clock)
    data = jpeg_b64(7)
    clock.t = clock.t.astimezone(UTC)  # như đồng hồ máy chủ
    a = center.ingest(HAMLET_2, Channel.ZALO, images=[ImageUpload("image/jpeg", data)])
    clock.advance(hours=30)
    b = center.ingest(MY_XUAN, Channel.ZALO, images=[ImageUpload("image/jpeg", data)])
    assert a.incident_id != b.incident_id
    flags = center.images.flags(incident_id=b.incident_id)
    repost = [f for f in flags if f.kind is ImageFlagKind.CO_THE_DANG_LAI]
    assert len(repost) == 1
    assert repost[0].related_incident_id == a.incident_id
    assert repost[0].hamming == 0
    assert "trùng ảnh của sự vụ" in repost[0].reason_vi
    assert "lúc 21:00 19/11" in repost[0].reason_vi  # giờ Việt Nam, dù tin mang giờ UTC
    assert center.incident(b.incident_id).state.value != "REJECTED"
    assert b.priority == "P1"
    assert b.incident_id in [row["incident_id"] for row in center.queue()]


def test_same_image_two_hamlets_not_merged_not_extra_source(img_settings, clock):
    center = make(img_settings, clock)
    data = jpeg_b64(8)
    a = center.ingest(HAMLET_2, Channel.ZALO, phone="0900000101", images=[ImageUpload("image/jpeg", data)])
    clock.advance(minutes=20)
    b = center.ingest(PHU_THU, Channel.ZALO, phone="0900000102", images=[ImageUpload("image/jpeg", data)])
    assert a.incident_id != b.incident_id
    assert ImageFlagKind.TRUNG_ANH_SU_VU_KHAC in kinds(center, a.incident_id)
    assert ImageFlagKind.TRUNG_ANH_SU_VU_KHAC in kinds(center, b.incident_id)
    fa = next(
        f
        for f in center.images.flags(incident_id=a.incident_id)
        if f.kind is ImageFlagKind.TRUNG_ANH_SU_VU_KHAC
    )
    assert fa.related_incident_id == b.incident_id
    assert center.incident(a.incident_id).independent_sources == 1
    assert center.incident(b.incident_id).independent_sources == 1


def test_capture_time_before_event_flagged(img_settings, clock):
    first = datetime(2025, 11, 19, 21, 0).astimezone()
    flag = capture_flag(first - timedelta(days=400), first)
    assert flag is not None
    assert flag.kind is ImageFlagKind.ANH_CHUP_TRUOC_SU_VU
    assert capture_flag(first - timedelta(hours=2), first) is None
    assert capture_flag(None, first) is None


def test_image_contradicting_text_flagged(img_settings, clock):
    dry = roof(
        water_level=WaterLevel.KHONG_THAY_NUOC,
        people_visible=0,
        on_roof=TriState.KHONG,
        scene_vi="Sân nhà khô, không thấy người.",
        confidence=0.9,
    )
    client = FakeVisionClient([dry])
    center = CommandCenter(img_settings, use_configured_client=False, clock=clock, vision_client=client)
    r = center.ingest(MY_XUAN, Channel.ZALO, images=[ImageUpload("image/jpeg", jpeg_b64(9))])
    mismatches = [
        f for f in center.images.flags(incident_id=r.incident_id) if f.kind is ImageFlagKind.KHONG_KHOP_LOI_KE
    ]
    assert len(mismatches) == 2  # IMG-R1 (ngập tới mái) và IMG-R2 (2 người)
    assert r.priority == "P1"
    rule_ids = sorted(e.payload["rule_id"] for e in center.ledger if e.action == "IMAGE:FLAG")
    assert rule_ids == ["IMG-R1", "IMG-R2"]


def test_two_images_same_message_disagree(img_settings, clock):
    dry = roof(
        water_level=WaterLevel.KHONG_THAY_NUOC,
        on_roof=TriState.KHONG,
        people_visible=None,
        scene_vi="Sân khô.",
    )
    client = FakeVisionClient([roof(), dry])
    center = CommandCenter(img_settings, use_configured_client=False, clock=clock, vision_client=client)
    r = center.ingest(
        AC_F21_04,
        Channel.ZALO,
        images=[ImageUpload("image/jpeg", jpeg_b64(10)), ImageUpload("image/jpeg", jpeg_b64(11))],
    )
    assert ImageFlagKind.ANH_CUNG_TIN_KHONG_KHOP in kinds(center, r.incident_id)


def test_rule_table_is_public_and_vietnamese():
    ids = {r["rule_id"] for r in IMAGE_RULES}
    assert {"IMG-R1", "IMG-R2", "IMG-R3", "IMG-L1", "IMG-D1", "IMG-D2", "IMG-K1", "IMG-T1"} <= ids
    assert all(r["when_vi"] for r in IMAGE_RULES)


# --- T024, AC-F21-09: ảnh được nhiều số chuyển tiếp không phải nhiều người tận mắt thấy.

# Hai tin cùng một nhà, hai số, chữ khác nhau: bộ gộp đưa vào một sự vụ
HOUSE_A = "Cứu nhà tôi ở thôn Mỹ Xuân xã Hòa Thịnh, nước tới mái, 3 người, có bé 4 tuổi"
HOUSE_B = "Cứu nhà tôi ở thôn Mỹ Xuân xã Hòa Thịnh, nước ngập mái rồi, bé 4 tuổi, 3 người"


def _two_reports(center, clock, first_image: str, second_image: str):
    a = center.ingest(
        HOUSE_A, Channel.ZALO, phone="0900000111", images=[ImageUpload("image/jpeg", first_image)]
    )
    clock.advance(minutes=5)
    b = center.ingest(
        HOUSE_B, Channel.ZALO, phone="0900000112", images=[ImageUpload("image/jpeg", second_image)]
    )
    assert a.incident_id == b.incident_id
    return center.incident(a.incident_id)


def _recompressed(data: str) -> str:
    """Như ảnh đi qua ứng dụng nhắn tin: thu nhỏ và nén lại, nên tệp khác nhau."""
    img = Image.open(io.BytesIO(base64.b64decode(data))).resize((480, 360))
    out = io.BytesIO()
    img.save(out, "JPEG", quality=60)
    return base64.b64encode(out.getvalue()).decode("ascii")


def _flat(colour: tuple[int, int, int]) -> str:
    """Ảnh gần như không có chi tiết: đêm tối, mặt nước đục."""
    out = io.BytesIO()
    Image.new("RGB", (640, 480), colour).save(out, "JPEG", quality=90)
    return base64.b64encode(out.getvalue()).decode("ascii")


@pytest.mark.parametrize("forward", [str, _recompressed])
def test_forwarded_image_in_one_incident_is_not_a_second_source(img_settings, clock, forward):
    center = make(img_settings, clock)
    data = jpeg_b64(9)
    inc = _two_reports(center, clock, data, forward(data))
    assert inc.independent_sources == 1
    view = center.incident_detail(inc.incident_id)["source_tally"]
    assert list(view["excluded"].values()) == ["trung_anh"]


def test_two_different_images_stay_two_sources(img_settings, clock):
    inc = _two_reports(make(img_settings, clock), clock, jpeg_b64(10), jpeg_b64(11))
    assert inc.independent_sources == 2


def test_featureless_images_do_not_merge_two_observers(img_settings, clock):
    """Hai ảnh trơn khác nhau có dấu vân tay gần nhau: không được tính hai hộ thành một người."""
    inc = _two_reports(make(img_settings, clock), clock, _flat((110, 90, 60)), _flat((40, 40, 40)))
    assert inc.independent_sources == 2


def test_s1_0062_style_reshare_image_not_rejected(img_settings, clock):
    text = (
        "Ảnh này cả nhà ông bà cụ ngồi trên mái nhà kêu cứu, nước mênh mông, ai biết ở đâu không, "
        "share giúp cho đội cứu hộ!!!"
    )
    client = FakeVisionClient([roof(repost_signs=[RepostSign.KHUNG_CHUP_MAN_HINH])])
    center = CommandCenter(img_settings, use_configured_client=False, clock=clock, vision_client=client)
    plain = CommandCenter(img_settings, use_configured_client=False, clock=clock).ingest(text, Channel.ZALO)
    sent = center.ingest(text, Channel.ZALO, images=[ImageUpload("image/jpeg", jpeg_b64(12))])
    inc = center.incident(sent.incident_id)
    assert ImageFlagKind.CO_THE_DANG_LAI in kinds(center, sent.incident_id)
    assert inc.state.value != "REJECTED"
    assert sent.priority == plain.priority  # ảnh không hạ mức


HOUSE_C = "Cứu nhà tôi ở thôn Mỹ Xuân xã Hòa Thịnh, mái sắp ngập hết, 3 người, bé 4 tuổi"


def _scene(seed: int) -> Image.Image:
    """Cùng bố cục "trời trên, nước dưới", khác chỗ mái nhà và người: kiểu ảnh lũ hay gặp."""
    r = random.Random(seed)
    img = Image.new("RGB", (640, 480), (190, 210, 235))
    d = ImageDraw.Draw(img)
    d.rectangle((0, 240, 640, 480), fill=(120, 95, 60))
    x, w, h = r.randrange(40, 460), r.randrange(80, 160), r.randrange(30, 70)
    d.polygon([(x, 270), (x + w // 2, 270 - h), (x + w, 270)], fill=(150, 60, 50))
    px = x + r.randrange(0, w)
    d.rectangle((px, 270 - h - 20, px + 10, 270 - h + 10), fill=(30, 30, 40))
    return img


def _b64(img: Image.Image) -> str:
    out = io.BytesIO()
    img.save(out, "JPEG", quality=90)
    return base64.b64encode(out.getvalue()).decode("ascii")


def test_similar_looking_scenes_stay_two_sources(img_settings, clock):
    first, second = _scene(3), _scene(8)
    assert match_distance(fingerprints(first), fingerprints(second)) <= 6  # dấu vân tay không tách được
    inc = _two_reports(make(img_settings, clock), clock, _b64(first), _b64(second))
    assert inc.independent_sources == 2


def test_every_picture_of_a_message_is_checked(img_settings, clock):
    center = make(img_settings, clock)
    elsewhere, shared = jpeg_b64(13), jpeg_b64(14)
    center.ingest(PHU_THU, Channel.ZALO, phone="0900000110", images=[ImageUpload("image/jpeg", elsewhere)])
    clock.advance(minutes=1)
    b = center.ingest(HOUSE_A, Channel.ZALO, phone="0900000111", images=[ImageUpload("image/jpeg", shared)])
    both = [ImageUpload("image/jpeg", elsewhere), ImageUpload("image/jpeg", shared)]
    c = center.ingest(HOUSE_B, Channel.ZALO, phone="0900000112", images=both)
    assert b.incident_id == c.incident_id
    assert center.incident(b.incident_id).independent_sources == 1


def test_same_picture_shares_a_key_whatever_the_recording_order(img_settings, clock):
    center = make(img_settings, clock)
    up = [ImageUpload("image/jpeg", jpeg_b64(15))]
    early = center.images.store_uploads(up, msg_id="tin-som", received_at=clock())
    clock.advance(seconds=1)
    late = center.images.store_uploads(up, msg_id="tin-muon", received_at=clock())
    center.images.record_received(late, clock())  # tin đến sau giải mã ảnh xong trước
    center.images.record_received(early, clock())
    assert center.images.origin_keys("tin-som") == center.images.origin_keys("tin-muon") != []


def test_forwarded_picture_after_restart_is_not_a_new_source(img_settings, clock):
    config = durable(img_settings)
    data = jpeg_b64(16)
    first = make(config, clock)
    inc = _two_reports(first, clock, data, _recompressed(data))
    incident_id = inc.incident_id
    kill(first)

    second = make(config, clock)
    try:
        sent = second.ingest(
            HOUSE_C,
            Channel.ZALO,
            phone="0900000113",
            images=[ImageUpload("image/jpeg", _recompressed(_recompressed(data)))],
        )
        assert sent.incident_id == incident_id
        assert second.incident(incident_id).independent_sources == 1
    finally:
        kill(second)
