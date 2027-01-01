"""Tin kèm ảnh đi qua luồng tiếp nhận (F21 T013, T014, T015; AC-F21-04, AC-F21-05, AC-F21-06).

Ảnh chỉ thêm bằng chứng trọng số 0 và cờ "cần người xem": không đổi mức, trạng thái, C hay số nguồn độc lập.
Viết thay Vai C (Minh, 16/12/2026); chủ F21 rà lại.
"""

from __future__ import annotations

import base64
import io
import json
import random

import httpx
import pytest
from PIL import Image, ImageDraw

from cuunan.domain.enums import Channel, EvidenceType, Hazard, ResultSource
from cuunan.extraction.image_models import ImageFlagKind, RepostSign, TriState, VisionFields, WaterLevel
from cuunan.extraction.vision import (
    SIGN_LABELS,
    WATER_QUESTIONS,
    WATER_SCHEMA,
    YES_NO_LABELS,
    FakeVisionClient,
    OllamaVisionClient,
    VisionError,
)
from cuunan.service import CommandCenter
from cuunan.service.images import ImageUpload

AC_F21_04 = "cuu voi nha e o thon 2 Hoa Thinh, Tay Hoa nuoc toi mai roi, 2 me con dang tren mai, e gui hinh"
NO_TRAPPED = "Nhà em ở thôn Mỹ Xuân xã Hòa Thịnh huyện Tây Hòa Phú Yên, nước đang lên ngoài sân."


def jpeg_b64(seed: int = 1) -> str:
    r = random.Random(seed)
    img = Image.new("RGB", (640, 480), tuple(r.randrange(256) for _ in range(3)))
    d = ImageDraw.Draw(img)
    for _ in range(25):
        x0, y0 = r.randrange(600), r.randrange(440)
        d.rectangle(
            (x0, y0, x0 + r.randrange(40, 260), y0 + r.randrange(40, 200)),
            fill=tuple(r.randrange(256) for _ in range(3)),
        )
    out = io.BytesIO()
    img.save(out, "JPEG", quality=90)
    return base64.b64encode(out.getvalue()).decode("ascii")


def roof(**kw) -> VisionFields:
    base = {
        "water_level": WaterLevel.NGAP_TOI_MAI,
        "people_visible": 2,
        "on_roof": TriState.CO,
        "boat_visible": TriState.KHONG,
        "structural_damage": TriState.KHONG_RO,
        "scene_vi": "Nhà một tầng ngập tới mái, hai người ngồi trên mái tôn.",
        "confidence": 0.85,
    }
    return VisionFields(**(base | kw))


# Câu trả lời năm câu hỏi vật mốc cho từng bậc mực nước, theo thứ tự của ``WATER_QUESTIONS``
WATER_ANSWERS = {
    WaterLevel.KHONG_THAY_NUOC: "có không có có có",
    WaterLevel.DUOI_DAU_GOI: "có có có có có",
    WaterLevel.NGANG_HONG: "có có có không có",
    WaterLevel.NGANG_NGUC_TRO_LEN: "có có có không không",
    WaterLevel.NGAP_TOI_MAI: "có có không không không",
    WaterLevel.KHONG_RO: "không có không không không",
}


def as_answer(fields: VisionFields, **kw) -> dict:
    """Câu trả lời thô của mô hình mà hệ thống phải đọc ra đúng ``fields``."""

    def label(labels: dict, value):
        return next(k for k, v in labels.items() if v is value)

    return {
        "scene_vi": fields.scene_vi,
        **dict(zip(WATER_QUESTIONS, WATER_ANSWERS[fields.water_level].split(), strict=True)),
        "people_visible": fields.people_visible,
        "people_on_roof": fields.people_visible if fields.on_roof is TriState.CO else 0,
        "boat_visible": label(YES_NO_LABELS, fields.boat_visible),
        "structural_damage": label(YES_NO_LABELS, fields.structural_damage),
        "repost_signs": [label(SIGN_LABELS, s) for s in fields.repost_signs],
        "confidence": fields.confidence,
    } | kw


@pytest.fixture
def img_settings(settings, tmp_path):
    return settings.model_copy(
        update={"media_dir": tmp_path / "media", "vision_cache": tmp_path / "cache" / "vision.json"}
    )


def make(img_settings, clock, responses):
    client = FakeVisionClient(responses)
    center = CommandCenter(img_settings, use_configured_client=False, clock=clock, vision_client=client)
    return center, client


def snapshot(center: CommandCenter, incident_id: str):
    inc = center.incident(incident_id)
    t = inc.triage
    return (
        inc.state,
        t.category if t else None,
        tuple(t.rule_hits) if t else (),
        inc.credibility,
        inc.independent_sources,
    )


def test_image_evidence_created_and_verification_unchanged(img_settings, clock, settings):
    plain = CommandCenter(
        settings.model_copy(update={"media_dir": img_settings.media_dir}),
        use_configured_client=False,
        clock=clock,
    )
    base = plain.ingest(AC_F21_04, Channel.ZALO)
    center, client = make(img_settings, clock, [roof()])
    r = center.ingest(AC_F21_04, Channel.ZALO, images=[ImageUpload("image/jpeg", jpeg_b64())])
    assert snapshot(center, r.incident_id) == snapshot(plain, base.incident_id)
    assert client.calls == 1
    inc = center.incident(r.incident_id)
    photos = [e for e in inc.evidence if e.type == EvidenceType.ANH]
    assert len(photos) == 1
    ev = photos[0]
    assert ev.weight == 0
    assert "ngập tới mái" in ev.detail
    assert "2 người" in ev.detail
    assert "Nhà một tầng" not in ev.detail  # không chép scene_vi của mô hình vào bằng chứng
    obs = center.images.observations_for(r.incident_id)
    assert len(obs) == 1
    assert obs[0].source is ResultSource.LIVE
    assert obs[0].evidence_id == ev.evidence_id
    msg = center.store.messages[r.msg_id]
    assert msg.attachments == [obs[0].image_id]


def test_unaccented_text_with_image_same_triage_as_text_only(img_settings, clock, settings):
    plain = CommandCenter(settings, use_configured_client=False, clock=clock)
    a = plain.ingest(AC_F21_04, Channel.ZALO)
    center, _ = make(img_settings, clock, [roof()])
    b = center.ingest(AC_F21_04, Channel.ZALO, images=[ImageUpload("image/jpeg", jpeg_b64())])
    assert (b.state, b.priority) == (a.state, a.priority)
    assert center.incident(b.incident_id).triage.rule_hits == plain.incident(a.incident_id).triage.rule_hits


def test_image_only_message_needs_info_without_backfill(img_settings, clock):
    center, _ = make(img_settings, clock, [roof()])
    r = center.ingest("", Channel.WEB, images=[ImageUpload("image/jpeg", jpeg_b64())])
    assert r.state == "NEED_INFO"
    assert center.store.messages[r.msg_id].text == "[Tin chỉ có ảnh]"
    inc = center.incident(r.incident_id)
    assert inc.people_count is None  # quan sát ảnh không điền vào tin đã trích
    assert Hazard.MAC_KET not in inc.hazards  # ảnh thấy người trên mái, nhưng hiểm họa chỉ lấy từ chữ
    req = center._requests[r.msg_id]
    assert req.people_count is None


def test_text_or_image_required(img_settings, clock):
    center, _ = make(img_settings, clock, [])
    with pytest.raises(ValueError):
        center.ingest("", Channel.WEB)


def test_image_never_changes_priority_or_state(img_settings, clock, monkeypatch):
    center, _ = make(img_settings, clock, [roof(repost_signs=["khung_chup_man_hinh"])])

    def boom(*a, **kw):
        raise AssertionError("ảnh không được gọi bước xếp mức hay chuyển trạng thái")

    real_run = center.images.process

    def guarded(*a, **kw):
        with monkeypatch.context() as m:
            m.setattr(center, "_retriage", boom)
            m.setattr(center, "_walk", boom)
            m.setattr(center, "_open_review", boom)
            m.setattr("cuunan.service.center.transition", boom, raising=False)
            return real_run(*a, **kw)

    monkeypatch.setattr(center.images, "process", guarded)
    before = len(center.ledger)
    r = center.ingest(AC_F21_04, Channel.ZALO, images=[ImageUpload("image/jpeg", jpeg_b64())])
    assert r.priority == "P1"
    actions = [e.action for e in list(center.ledger)[before:]]
    image_part = actions[actions.index("IMAGE:DESCRIBED") :]
    assert not [a for a in image_part if a.startswith(("TRIAGE", "STATE", "TRANSITION"))]
    flags = center.images.flags(incident_id=r.incident_id)
    assert [f.kind for f in flags] == [ImageFlagKind.CO_THE_DANG_LAI]
    assert flags[0].origin is ResultSource.LIVE


def test_life_signal_only_in_image_flags_top_of_review(img_settings, clock):
    center, _ = make(
        img_settings,
        clock,
        [
            roof(
                people_visible=3,
                scene_vi="Ba người đứng trên mái nhà, nước ngập tới mái.",
                repost_signs=["chu_chen"],
            )
        ],
    )
    r = center.ingest(NO_TRAPPED, Channel.ZALO, images=[ImageUpload("image/jpeg", jpeg_b64())])
    inc = center.incident(r.incident_id)
    assert not any(h.startswith("R_TINH_MANG") for h in inc.triage.rule_hits)
    before = (r.priority, r.state)
    flags = center.images.flags(incident_id=r.incident_id)
    assert flags[0].kind is ImageFlagKind.DAU_HIEU_TINH_MANG_TRONG_ANH
    assert flags[0].origin is ResultSource.RULES
    assert (
        center.incident(r.incident_id).triage.category.value,
        center.incident(r.incident_id).state.value,
    ) == before


class ActsWhileDescribing(FakeVisionClient):
    """Người trực thao tác đúng lúc mô hình đang mô tả ảnh (khóa kho đang nhả)."""

    act = staticmethod(lambda: None)

    def describe(self, image_bytes: bytes, mime: str) -> VisionFields:
        self.act()
        return super().describe(image_bytes, mime)


ELSEWHERE = "Nhà tôi ở thôn Phú Lễ xã Hòa Thành thị xã Đông Hòa Phú Yên, nước đang lên ngoài sân."
LIFE = ImageFlagKind.DAU_HIEU_TINH_MANG_TRONG_ANH


def _shown(center: CommandCenter, incident_id: str) -> tuple[int, list[ImageFlagKind], int]:
    """(cờ đang mở ở hàng đợi, cờ ở chi tiết sự vụ, bằng chứng ảnh) của sự vụ."""
    kinds = [f["kind"] for row in center.images.view(incident_id) for f in row["flags"]]
    photos = [e for e in center.incident(incident_id).evidence if e.type == EvidenceType.ANH]
    return center.images.counts(incident_id)[1], kinds, len(photos)


@pytest.mark.parametrize("when", ["while_described", "after"])
def test_life_signal_follows_the_message_into_the_merged_incident(img_settings, clock, operator, when):
    """AC-F21-05: dấu hiệu tính mạng trong ảnh phải hiện ở sự vụ đang xử lý, không nằm lại ở sự vụ đã gộp đi."""
    client = ActsWhileDescribing([roof(people_visible=3)])
    center = CommandCenter(img_settings, use_configured_client=False, clock=clock, vision_client=client)
    kept = center.ingest(ELSEWHERE, Channel.ZALO).incident_id

    def merge() -> None:
        [other] = [i for i in center.store.incidents if i != kept]
        center.merge_incidents(kept, other, "cùng một nhà", operator)

    if when == "while_described":
        client.act = merge
    r = center.ingest(NO_TRAPPED, Channel.ZALO, images=[ImageUpload("image/jpeg", jpeg_b64())])
    if when == "after":
        merge()
    assert center.store.msg_to_incident[r.msg_id] == kept
    assert _shown(center, kept) == (1, [LIFE.value], 1)
    assert [f.incident_id for f in center.images.flags()] == [kept]


def test_life_signal_follows_the_message_when_it_is_split_off(img_settings, clock, operator):
    client = ActsWhileDescribing([roof(people_visible=3)])
    center = CommandCenter(img_settings, use_configured_client=False, clock=clock, vision_client=client)
    first = center.ingest(NO_TRAPPED, Channel.ZALO, phone="0900000123")
    client.act = lambda: center.split_report(
        first.incident_id, list(center.store.messages)[-1], "hai nhà khác nhau", operator
    )
    r = center.ingest(
        NO_TRAPPED, Channel.ZALO, phone="0900000123", images=[ImageUpload("image/jpeg", jpeg_b64())]
    )
    new = center.store.msg_to_incident[r.msg_id]
    assert new != first.incident_id
    assert _shown(center, new) == (1, [LIFE.value], 1)
    assert _shown(center, first.incident_id) == (0, [], 0)


def test_the_web_gate_does_not_hold_the_store_lock_while_it_decodes_images(img_settings, clock, monkeypatch):
    """Giải mã, xóa EXIF và ghi tới 10 ảnh mất nhiều giây: tin kêu cứu khác không phải chờ (FR-002, AC-F21-13)."""
    center, _ = make(img_settings, clock, [roof()])
    held: list[bool] = []
    put = center.images.media.put

    def watched(*args, **kwargs):
        held.append(center.store.lock._is_owned())
        return put(*args, **kwargs)

    monkeypatch.setattr(center.images.media, "put", watched)
    receipt = center.accept(AC_F21_04, Channel.WEB, images=[ImageUpload("image/jpeg", jpeg_b64())])
    assert held == [False]
    result = center.run_once()
    assert result is not None
    assert result.msg_id == receipt.msg_id


def test_a_message_is_queued_together_with_its_turn(center, monkeypatch):
    """Số thứ tự và chỗ trong hàng đợi được cấp trong cùng một lần giữ khóa: tách ra thì tin sau chạy trước và chờ mãi một
    tin chưa vào hàng."""
    seen: list[bool] = []
    push = center.intake_queue.push
    monkeypatch.setattr(
        type(center.intake_queue),
        "push",
        lambda q, item: seen.append(center.store.lock._is_owned()) or push(item),
    )
    center.accept(AC_F21_04, Channel.WEB)
    assert seen == [True]


def test_invalid_observation_retried_twice_then_needs_review(img_settings, clock):
    center, client = make(
        img_settings,
        clock,
        [
            VisionError("đầu ra sai cấu trúc"),
            VisionError("đầu ra mâu thuẫn"),
            VisionError("đầu ra sai cấu trúc"),
        ],
    )
    r = center.ingest(AC_F21_04, Channel.ZALO, images=[ImageUpload("image/jpeg", jpeg_b64())])
    assert client.calls == 3
    assert center.images.observations_for(r.incident_id) == []
    flags = center.images.flags(incident_id=r.incident_id)
    assert [f.kind for f in flags] == [ImageFlagKind.CHUA_MO_TA_DUOC]
    assert "đầu ra sai cấu trúc" in flags[0].reason_vi
    assert r.priority == "P1"  # vẫn xếp mức từ văn bản
    entry = [e for e in center.ledger if e.action == "IMAGE:FLAG"][-1]
    assert entry.payload["kind"] == "chua_mo_ta_duoc"


def test_raw_broken_json_three_times_records_no_observation(img_settings, clock, settings, monkeypatch):
    """AC-F21-06 với chữ thô mô hình trả về, qua đúng máy khách cục bộ: chữ thường, JSON tự mâu thuẫn, rồi JSON cụt.

    Câu trả lời thứ tư hợp lệ không bao giờ được hỏi tới: tối đa hai lần thử lại."""
    answers = [
        "Xin lỗi, tôi không đọc được ảnh này.",
        json.dumps(as_answer(roof(), people_visible=0)),
        '{"scene_vi": "Mái nhà giữa nước.", "building_visible": "có", "people_on_',
        json.dumps(as_answer(roof())),
    ]
    asked: list[str] = []
    water = json.dumps(
        dict(zip(WATER_QUESTIONS, WATER_ANSWERS[WaterLevel.NGAP_TOI_MAI].split(), strict=True))
    )

    def answer(url, json=None, timeout=None):
        del timeout
        body = {}
        if json.get("format") == WATER_SCHEMA:  # lượt hỏi mực nước luôn trả lời đúng
            body = {"message": {"content": water}}
        elif url.endswith("/api/chat"):  # lời gọi /api/generate chỉ để nạp mô hình
            asked.append(url)
            body = {"message": {"content": answers[len(asked) - 1]}}
        return httpx.Response(200, json=body, request=httpx.Request("POST", url))

    monkeypatch.setattr(httpx, "post", answer)
    client = OllamaVisionClient("http://127.0.0.1:11434", "gemma4:e4b")
    center = CommandCenter(img_settings, use_configured_client=False, clock=clock, vision_client=client)
    r = center.ingest(AC_F21_04, Channel.ZALO, images=[ImageUpload("image/jpeg", jpeg_b64())])
    assert asked == ["http://127.0.0.1:11434/api/chat"] * 3
    assert center.images.observations_for(r.incident_id) == []
    assert [e for e in center.incident(r.incident_id).evidence if e.type == EvidenceType.ANH] == []
    assert [e.action for e in center.ledger if e.action.startswith("IMAGE:")] == [
        "IMAGE:RECEIVED",
        "IMAGE:FLAG",
    ]
    (flag,) = center.images.flags(incident_id=r.incident_id)
    assert flag.kind is ImageFlagKind.CHUA_MO_TA_DUOC
    assert len(center.images.cache) == 0  # lần hỏng không được đệm: lần chạy sau thử lại được
    plain = CommandCenter(settings, use_configured_client=False, clock=clock)
    base = plain.ingest(AC_F21_04, Channel.ZALO)
    assert snapshot(center, r.incident_id) == snapshot(plain, base.incident_id)


def test_place_written_in_the_image_is_only_a_hint(img_settings, clock):
    """AC-F21-16: vị trí trong EXIF không thành vị trí của sự vụ; bàn trực chỉ thấy dòng gợi ý, không thấy tọa độ."""
    exif = Image.Exif()
    gps = exif.get_ifd(0x8825)
    gps[1], gps[2], gps[3], gps[4] = "N", (12.0, 53.0, 24.0), "E", (109.0, 15.0, 0.0)  # 12,89 B; 109,25 Đ
    out = io.BytesIO()
    Image.open(io.BytesIO(base64.b64decode(jpeg_b64(31)))).save(out, "JPEG", exif=exif.tobytes())
    upload = ImageUpload("image/jpeg", base64.b64encode(out.getvalue()).decode("ascii"))
    text = "cuu voi, 3 nguoi ket tren mai nha, nuoc len nhanh"
    plain, _ = make(img_settings, clock, [])
    base = plain.incident(plain.ingest(text, Channel.ZALO).incident_id)
    center, _ = make(img_settings, clock, [roof()])
    inc = center.incident(center.ingest(text, Channel.ZALO, images=[upload]).incident_id)
    assert (inc.location, inc.state) == (base.location, base.state)
    assert inc.location.lat is None
    detail = center.incident_detail(inc.incident_id)
    assert detail["images"][0]["geo_hint_vi"] == "vị trí ghi trong ảnh — gợi ý, cần hỏi lại"
    (received,) = [e for e in center.ledger if e.action == "IMAGE:RECEIVED"]
    assert received.payload["has_geo"] is True
    shown = json.dumps(detail, ensure_ascii=False, default=str) + "".join(
        e.model_dump_json() for e in center.ledger
    )
    assert not [s for s in ("12.89", "109.25", "pii://geo") if s in shown]


def test_ledger_entries_have_no_image_bytes_or_scene(img_settings, clock):
    center, _ = make(img_settings, clock, [roof()])
    data = jpeg_b64()
    center.ingest(AC_F21_04, Channel.ZALO, images=[ImageUpload("image/jpeg", data)])
    received = [e for e in center.ledger if e.action == "IMAGE:RECEIVED"]
    described = [e for e in center.ledger if e.action == "IMAGE:DESCRIBED"]
    assert len(received) == 1
    assert len(described) == 1
    blob = "".join(e.model_dump_json() for e in center.ledger)
    assert data[:40] not in blob
    assert "Nhà một tầng" not in blob
    assert "stored_ref" not in blob
    assert described[0].model_version == "fake-vision"
    assert set(received[0].payload) == {
        "image_id",
        "msg_id",
        "sha256",
        "fingerprint_hex",
        "mime",
        "size_bytes",
        "has_captured_at",
        "has_geo",
    }
    assert center.ledger.verify()


def test_broken_and_extra_images_kept_not_described(img_settings, clock):
    center, client = make(img_settings, clock, [roof(), roof(), roof()])
    uploads = [ImageUpload("image/jpeg", "không phải base64!!")] + [
        ImageUpload("image/jpeg", jpeg_b64(s)) for s in range(2, 6)
    ]
    r = center.ingest(AC_F21_04, Channel.ZALO, images=uploads)
    assert len(center.store.messages[r.msg_id].attachments) == 5
    assert client.calls == 2  # ảnh 0 hỏng, ảnh 1 và 2 được mô tả, ảnh 3 và 4 vượt số ảnh được mô tả
    kinds = [f.kind for f in center.images.flags(incident_id=r.incident_id)]
    assert ImageFlagKind.DINH_DANG_KHONG_DOC_DUOC in kinds


def test_same_file_twice_in_incident_adds_no_evidence(img_settings, clock):
    center, client = make(img_settings, clock, [roof(), roof()])
    data = jpeg_b64()
    r1 = center.ingest(AC_F21_04, Channel.ZALO, images=[ImageUpload("image/jpeg", data)])
    clock.advance(minutes=5)
    r2 = center.ingest(AC_F21_04 + " nhanh len", Channel.ZALO, images=[ImageUpload("image/jpeg", data)])
    assert r2.incident_id == r1.incident_id
    photos = [e for e in center.incident(r1.incident_id).evidence if e.type == EvidenceType.ANH]
    assert len(photos) == 1
    assert client.calls == 1


def screenshot_b64() -> str:
    """Ảnh chụp màn hình: ảnh gốc nằm giữa một trang nền trắng."""
    photo = Image.open(io.BytesIO(base64.b64decode(jpeg_b64(7))))
    page = Image.new("RGB", (640, 1000), (255, 255, 255))
    page.paste(photo, (0, 200))
    out = io.BytesIO()
    page.save(out, "JPEG", quality=80)
    return base64.b64encode(out.getvalue()).decode("ascii")


@pytest.mark.parametrize("answer", ["missed", "seen", "no_model"])
def test_a_screenshot_is_flagged_even_when_the_model_misses_it(img_settings, clock, answer):
    """AC-F21-08: khung chụp màn hình do luật nhận ra; mô hình đã nói dấu hiệu rồi thì không gắn hai cờ cùng ý."""
    signs = [RepostSign.KHUNG_CHUP_MAN_HINH] if answer == "seen" else []
    center = (
        CommandCenter(img_settings, use_configured_client=False, clock=clock)
        if answer == "no_model"
        else make(img_settings, clock, [roof(repost_signs=signs)])[0]
    )
    r = center.ingest(AC_F21_04, Channel.ZALO, images=[ImageUpload("image/jpeg", screenshot_b64())])
    (flag,) = [
        f for f in center.images.flags(incident_id=r.incident_id) if f.kind is ImageFlagKind.CO_THE_DANG_LAI
    ]
    assert (flag.origin is ResultSource.RULES) == (answer != "seen")
    assert "chụp màn hình" in flag.reason_vi.lower()
    plain = CommandCenter(img_settings, use_configured_client=False, clock=clock)
    text_only = plain.incident(plain.ingest(AC_F21_04, Channel.ZALO).incident_id)
    assert snapshot(center, r.incident_id)[:3] == snapshot(plain, text_only.incident_id)[:3]


def test_too_many_images_rejected(img_settings, clock):
    center, _ = make(img_settings, clock, [])
    with pytest.raises(ValueError):
        center.ingest(AC_F21_04, Channel.ZALO, images=[ImageUpload("image/jpeg", jpeg_b64())] * 11)


@pytest.mark.parametrize("broken", ["write", "read_back"])
def test_a_message_is_kept_when_its_image_cannot_be_stored(img_settings, clock, monkeypatch, broken):
    """Kho ảnh hỏng (thư mục không ghi được, tệp bị chương trình diệt vi-rút giữ): tin vẫn được xếp mức như khi chỉ có chữ, và
    bàn trực thấy có một ảnh chưa đọc được."""
    center, _client = make(img_settings, clock, [])
    if broken == "write":
        img_settings.media_dir.write_text("một tệp nằm đúng chỗ của thư mục ảnh", encoding="utf-8")
    else:
        monkeypatch.setattr(center.images, "_fingerprints", lambda stored: ())
    res = center.ingest(AC_F21_04, Channel.WEB, images=[ImageUpload(mime="image/jpeg", data_b64=jpeg_b64())])
    inc = center.incident(res.incident_id)
    alone, _ = make(
        img_settings.model_copy(update={"media_dir": img_settings.media_dir.parent / "m2"}), clock, []
    )
    text_only = alone.incident(alone.ingest(AC_F21_04, Channel.WEB).incident_id)
    assert inc.triage.category == text_only.triage.category
    (att,) = center.images.attachments.values()
    assert att.mime == "khac"
    assert [f.kind for f in center.images.flags()] == [ImageFlagKind.DINH_DANG_KHONG_DOC_DUOC]
