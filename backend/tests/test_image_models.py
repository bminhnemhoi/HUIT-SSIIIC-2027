"""Hợp đồng kiểu dữ liệu ảnh (F21 T007; data-model mục 1–5).

Viết thay Vai C (Minh, 16/12/2026) để mở khóa T018, T019; chủ F21 rà lại.
"""

from __future__ import annotations

from datetime import UTC, datetime

import pytest
from cuunan.extraction.image_models import (
    FLAG_ORDER,
    FlagConclusion,
    FlagStatus,
    ImageAttachment,
    ImageFlag,
    ImageFlagKind,
    ImageObservation,
    RepostSign,
    TriState,
    VisionFields,
    WaterLevel,
    flag_reason,
)
from pydantic import ValidationError

from cuunan.domain.enums import ResultSource, Role

AT = datetime(2025, 11, 19, 21, 0, tzinfo=UTC)


def _att(**kw):
    base = {
        "image_id": "img_ab12",
        "msg_id": "msg-1",
        "sha256": "a" * 64,
        "fingerprint": 123,
        "mime": "image/jpeg",
        "width": 10,
        "height": 10,
        "size_bytes": 100,
        "exif_stripped": True,
        "stored_ref": "a" * 64 + ".jpg",
        "position": 0,
        "received_at": AT,
    }
    return ImageAttachment(**(base | kw))


def _fields(**kw):
    base = {
        "water_level": WaterLevel.NGAP_TOI_MAI,
        "people_visible": 2,
        "on_roof": TriState.CO,
        "boat_visible": TriState.KHONG,
        "structural_damage": TriState.KHONG_RO,
        "repost_signs": [],
        "scene_vi": "Nhà ngập tới mái, hai người trên mái.",
        "confidence": 0.8,
    }
    return VisionFields(**(base | kw))


def test_attachment_valid():
    assert _att().mime == "image/jpeg"


def test_attachment_rejects_unstripped_readable_image():
    with pytest.raises(ValidationError):
        _att(exif_stripped=False)


@pytest.mark.parametrize("ref", ["https://x/y.jpg", "../a.jpg", "dir/a.jpg"])
def test_attachment_rejects_external_or_nested_stored_ref(ref):
    with pytest.raises(ValidationError):
        _att(stored_ref=ref)


def test_attachment_readable_needs_fingerprint_and_size():
    with pytest.raises(ValidationError):
        _att(fingerprint=None)
    with pytest.raises(ValidationError):
        _att(width=None)


def test_unreadable_attachment_may_lack_fingerprint():
    a = _att(
        mime="khac",
        fingerprint=None,
        width=None,
        height=None,
        exif_stripped=False,
        stored_ref="b" * 64 + ".bin",
    )
    assert a.fingerprint is None


def test_attachment_has_no_coordinate_field():
    names = set(ImageAttachment.model_fields)
    assert not names & {"lat", "lon", "latitude", "longitude", "coordinates"}
    with pytest.raises(ValidationError):
        _att(lat=12.9)


def test_attachment_fingerprint_is_unsigned_64_bit():
    assert _att(fingerprint=2**64 - 1).fingerprint == 2**64 - 1
    with pytest.raises(ValidationError):
        _att(fingerprint=2**64)
    with pytest.raises(ValidationError):
        _att(fingerprint=-1)


def test_observation_rejects_zero_people_on_roof():
    with pytest.raises(ValidationError):
        _fields(people_visible=0, on_roof=TriState.CO)


def test_vision_fields_reject_unaccented_scene():
    with pytest.raises(ValidationError):
        _fields(scene_vi="nha ngap toi mai")
    assert _fields(scene_vi="Không rõ").scene_vi == "Không rõ"


def test_vision_fields_reject_duplicate_or_too_many_repost_signs():
    with pytest.raises(ValidationError):
        _fields(repost_signs=[RepostSign.CHU_CHEN, RepostSign.CHU_CHEN])


def test_vision_fields_reject_boat_carrying_people_with_no_water():
    with pytest.raises(ValidationError):
        _fields(
            water_level=WaterLevel.KHONG_THAY_NUOC,
            boat_visible=TriState.CO,
            on_roof=TriState.KHONG,
            scene_vi="Thuyền đang chở người trên sân khô.",
        )


def test_vision_fields_reject_phone_in_scene():
    with pytest.raises(ValidationError):
        _fields(scene_vi="Bảng ghi số 0900000123 trên mái nhà.")


def test_vision_fields_schema_has_no_ai_generated_value():
    text = str(VisionFields.model_json_schema()).lower()
    assert "ai" not in {v.value for v in RepostSign}
    assert "tong_hop" not in text
    assert "ai_tao" not in text


def test_observation_rejects_rules_source():
    with pytest.raises(ValidationError):
        ImageObservation(
            image_id="img_ab12",
            evidence_id="ev-1",
            **_fields().model_dump(),
            source=ResultSource.RULES,
            model_version="gemma4:e4b",
            prompt_version="vision-1",
            described_at=AT,
        )


def test_flag_has_no_priority_or_state_fields():
    names = set(ImageFlag.model_fields)
    assert not names & {"priority", "urgency", "score", "state", "credibility", "c"}


def test_flag_reason_is_accented_vietnamese():
    for kind in ImageFlagKind:
        reason = flag_reason(kind, detail="IMG-R1", incident="inc-1", at="21:00", day="18/11/2025")
        assert "cần người xem" in reason
        assert 1 <= len(reason) <= 300
    with pytest.raises(ValidationError):
        ImageFlag(
            image_id="img_ab12",
            incident_id="inc-1",
            kind=ImageFlagKind.CHUA_MO_TA_DUOC,
            reason_vi="chua mo ta duoc",
            origin=ResultSource.RULES,
            created_at=AT,
        )


def test_flag_conclusion_iff_closed_and_reviewer_role():
    base = {
        "image_id": "img_ab12",
        "incident_id": "inc-1",
        "kind": ImageFlagKind.CHUA_MO_TA_DUOC,
        "reason_vi": flag_reason(ImageFlagKind.CHUA_MO_TA_DUOC, detail="quá thời gian"),
        "origin": ResultSource.RULES,
        "created_at": AT,
    }
    assert ImageFlag(**base).status is FlagStatus.MO
    with pytest.raises(ValidationError):
        ImageFlag(**base, conclusion=FlagConclusion.DUNG_HIEN_TRUONG)
    with pytest.raises(ValidationError):
        ImageFlag(**base, status=FlagStatus.DA_KET_LUAN, conclusion=FlagConclusion.DUNG_HIEN_TRUONG)
    with pytest.raises(ValidationError):
        ImageFlag(
            **base,
            status=FlagStatus.DA_KET_LUAN,
            conclusion=FlagConclusion.DUNG_HIEN_TRUONG,
            reviewed_by="a",
            reviewed_role=Role.DOI_TRUONG,
        )
    ok = ImageFlag(
        **base,
        status=FlagStatus.DA_KET_LUAN,
        conclusion=FlagConclusion.DUNG_HIEN_TRUONG,
        reviewed_by="a",
        reviewed_role=Role.TRUC_XA,
    )
    assert ok.flag_id.startswith("flg_")


def test_duplicate_flag_names_other_incident():
    with pytest.raises(ValidationError):
        ImageFlag(
            image_id="img_ab12",
            incident_id="inc-1",
            kind=ImageFlagKind.TRUNG_ANH_SU_VU_KHAC,
            reason_vi=flag_reason(ImageFlagKind.TRUNG_ANH_SU_VU_KHAC, incident="inc-2"),
            origin=ResultSource.RULES,
            created_at=AT,
        )


def test_flag_order_puts_life_signal_first():
    assert FLAG_ORDER[0] is ImageFlagKind.DAU_HIEU_TINH_MANG_TRONG_ANH
    assert set(FLAG_ORDER) == set(ImageFlagKind)
