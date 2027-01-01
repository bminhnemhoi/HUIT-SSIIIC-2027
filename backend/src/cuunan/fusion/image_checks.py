"""Luật đối chiếu ảnh (F21 T018, T022, T023; research.md R-05, R-07). Tất định, nhãn ``rules``, công khai ở /api/meta.

Mỗi luật chỉ sinh CỜ "cần người xem". Không luật nào đổi mức, trạng thái, C hay số nguồn độc lập của sự vụ: ảnh không
khớp chỉ là cờ, nên báo nhầm rẻ hơn bỏ sót. Ngưỡng là ``[Mục tiêu]``, chỉnh trên bộ phát triển.

Riêng ``image_origin_key`` không phải luật cờ: nó cho bộ đếm nguồn của F10 biết hai tin gửi cùng một bức (AC-F21-09),
và so chặt hơn ngưỡng gắn cờ vì gộp nhầm thì hai người quan sát thật thành một.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta

from cuunan.extraction.image_models import (
    REPOST_SIGN_VI,
    ImageFlagKind,
    TriState,
    VisionFields,
    WaterLevel,
)
from cuunan.fusion.evidence import VN_TZ
from cuunan.fusion.image_hash import match_distance, nearest, same_content
from cuunan.nlp.normalize import fold

# [Mục tiêu] khoảng cách Hamming tối đa để coi hai ảnh là một (research.md R-05)
DUPLICATE_MAX_DISTANCE = 10
# Ảnh trùng ảnh của sự vụ có tin đầu tiên sớm hơn quá mức này: có thể là ảnh đăng lại
REPOST_AGE = timedelta(hours=24)
# Đếm nguồn chặt hơn gắn cờ: gộp nhầm thì hai hộ thật thành một người, còn cờ chỉ nhờ người xem
ORIGIN_MAX_DISTANCE = 6
# Ảnh chụp trước tin đầu tiên của sự vụ quá mức này: ảnh cũ
CAPTURED_BEFORE = timedelta(hours=24)
# [Mục tiêu] IMG-R2 chỉ tin "không thấy người" khi mô hình chắc từ mức này
NO_PEOPLE_MIN_CONFIDENCE = 0.7

DEEP_WATER = frozenset({WaterLevel.NGANG_NGUC_TRO_LEN, WaterLevel.NGAP_TOI_MAI})
_DEEP_PHRASES = ("toi mai", "toi noc", "len mai", "ngap mai", "ngap noc", "ngap toi mai", "ngap sau")


@dataclass(frozen=True, slots=True)
class FlagDraft:
    """Cờ trước khi gắn mã ảnh, sự vụ và thời điểm."""

    kind: ImageFlagKind
    rule_id: str
    detail: str = ""
    related_incident_id: str | None = None
    hamming: int | None = None
    incident_ref: str = ""
    day: str = ""
    matched_image_id: str | None = None  # ảnh trùng của sự vụ kia (IMG-D1, IMG-D2)


IMAGE_RULES: tuple[dict[str, str], ...] = (
    {
        "rule_id": "IMG-R1",
        "flag": ImageFlagKind.KHONG_KHOP_LOI_KE.value,
        "when_vi": "Lời kể nói nước ngập tới mái hoặc tới nóc, ảnh không thấy nước",
    },
    {
        "rule_id": "IMG-R2",
        "flag": ImageFlagKind.KHONG_KHOP_LOI_KE.value,
        "when_vi": f"Lời kể có từ 2 người, ảnh không thấy người với độ chắc ≥ {NO_PEOPLE_MIN_CONFIDENCE}",
    },
    {
        "rule_id": "IMG-R3",
        "flag": ImageFlagKind.ANH_CUNG_TIN_KHONG_KHOP.value,
        "when_vi": "Hai ảnh cùng tin: một không thấy nước, một ngập tới mái",
    },
    {
        "rule_id": "IMG-L1",
        "flag": ImageFlagKind.DAU_HIEU_TINH_MANG_TRONG_ANH.value,
        "when_vi": "Chưa luật tính mạng nào kích hoạt, ảnh thấy người trên mái hoặc nước ngang ngực trở lên có người",
    },
    {
        "rule_id": "IMG-D1",
        "flag": ImageFlagKind.CO_THE_DANG_LAI.value,
        "when_vi": f"Ảnh trùng (Hamming ≤ {DUPLICATE_MAX_DISTANCE}) ảnh của sự vụ có tin đầu tiên sớm hơn quá 24 giờ",
    },
    {
        "rule_id": "IMG-D2",
        "flag": ImageFlagKind.TRUNG_ANH_SU_VU_KHAC.value,
        "when_vi": "Ảnh trùng ảnh của sự vụ khác trong vòng 24 giờ: liên kết, không gộp",
    },
    {
        "rule_id": "IMG-K1",
        "flag": ImageFlagKind.CO_THE_DANG_LAI.value,
        "when_vi": "Ảnh nằm trong khung nền trơn có mép thẳng, như ảnh chụp màn hình, mà mô hình không nói dấu hiệu nào",
    },
    {
        "rule_id": "IMG-T1",
        "flag": ImageFlagKind.ANH_CHUP_TRUOC_SU_VU.value,
        "when_vi": "Giờ chụp trong ảnh (coi là giờ Việt Nam) sớm hơn tin đầu tiên của sự vụ quá 24 giờ",
    },
)


def life_signal(fields: VisionFields, *, life_rule_fired: bool) -> FlagDraft | None:
    """IMG-L1: ảnh cho thấy nguy hiểm tính mạng mà chữ chưa kích hoạt luật tính mạng nào."""
    if life_rule_fired:
        return None
    seen_people = fields.people_visible is not None and fields.people_visible >= 1
    if fields.on_roof is TriState.CO or (fields.water_level in DEEP_WATER and seen_people):
        return FlagDraft(ImageFlagKind.DAU_HIEU_TINH_MANG_TRONG_ANH, "IMG-L1")
    return None


def repost_signs_flag(fields: VisionFields) -> FlagDraft | None:
    """Dấu hiệu đăng lại do mô hình thấy (nguồn ``live``/``cached``, không phải ``rules``)."""
    if not fields.repost_signs:
        return None
    detail = ", ".join(REPOST_SIGN_VI[s] for s in fields.repost_signs)
    return FlagDraft(ImageFlagKind.CO_THE_DANG_LAI, "IMG-M1", detail=detail)


def frame_flag() -> FlagDraft:
    """IMG-K1: khung chụp màn hình do luật nhận ra (``image_hash.in_plain_frame``), không cần mô hình đọc ảnh."""
    return FlagDraft(
        ImageFlagKind.CO_THE_DANG_LAI, "IMG-K1", detail="ảnh nằm trong khung nền trơn, như ảnh chụp màn hình"
    )


def narrative_flags(fields: VisionFields, *, text: str, people_count: int | None) -> list[FlagDraft]:
    """IMG-R1, IMG-R2: đối chiếu một ảnh với lời kể của tin mang nó."""
    out: list[FlagDraft] = []
    folded = fold(text)
    if fields.water_level is WaterLevel.KHONG_THAY_NUOC and any(p in folded for p in _DEEP_PHRASES):
        out.append(
            FlagDraft(
                ImageFlagKind.KHONG_KHOP_LOI_KE, "IMG-R1", detail="lời kể nói ngập sâu, ảnh không thấy nước"
            )
        )
    if (
        people_count is not None
        and people_count >= 2
        and fields.people_visible == 0
        and fields.confidence >= NO_PEOPLE_MIN_CONFIDENCE
    ):
        out.append(
            FlagDraft(
                ImageFlagKind.KHONG_KHOP_LOI_KE,
                "IMG-R2",
                detail=f"lời kể có {people_count} người, ảnh không thấy người",
            )
        )
    return out


def same_message_conflict(levels: Sequence[WaterLevel]) -> bool:
    """IMG-R3: trong cùng tin, một ảnh không thấy nước và một ảnh ngập tới mái."""
    return WaterLevel.KHONG_THAY_NUOC in levels and WaterLevel.NGAP_TOI_MAI in levels


def capture_flag(captured_at: datetime | None, first_reported_at: datetime) -> FlagDraft | None:
    """IMG-T1: ảnh chụp trước tin đầu tiên của sự vụ quá 24 giờ."""
    if captured_at is None or captured_at >= first_reported_at - CAPTURED_BEFORE:
        return None
    return FlagDraft(ImageFlagKind.ANH_CHUP_TRUOC_SU_VU, "IMG-T1", day=captured_at.strftime("%d/%m/%Y"))


@dataclass(frozen=True, slots=True)
class KnownImage:
    """Ảnh đã có của sự vụ KHÁC: bộ dấu vân tay, sự vụ chứa nó và tin đầu tiên của sự vụ đó."""

    prints: tuple[int, ...]
    incident_id: str
    ticket: str
    first_reported_at: datetime


def duplicate_flag(
    prints: tuple[int, ...], first_reported_at: datetime, known: Mapping[str, KnownImage]
) -> FlagDraft | None:
    """IMG-D1, IMG-D2: quét tuyến tính dấu vân tay của ảnh thuộc sự vụ khác (``known`` đã loại sự vụ hiện tại)."""
    hit = nearest(prints, {k: v.prints for k, v in known.items()}, max_distance=DUPLICATE_MAX_DISTANCE)
    if hit is None:
        return None
    other = known[hit[0]]
    ref = other.ticket or other.incident_id
    if other.first_reported_at < first_reported_at - REPOST_AGE:
        at = other.first_reported_at.astimezone(VN_TZ).strftime("%H:%M %d/%m")
        return FlagDraft(
            ImageFlagKind.CO_THE_DANG_LAI,
            "IMG-D1",
            detail=f"trùng ảnh của sự vụ {ref} lúc {at}",
            related_incident_id=other.incident_id,
            hamming=hit[1],
            matched_image_id=hit[0],
        )
    return FlagDraft(
        ImageFlagKind.TRUNG_ANH_SU_VU_KHAC,
        "IMG-D2",
        related_incident_id=other.incident_id,
        hamming=hit[1],
        incident_ref=ref,
        matched_image_id=hit[0],
    )


@dataclass(frozen=True)
class SeenImage:
    """Một ảnh đã nhận, đủ để so xem hai tin có gửi cùng một bức không."""

    image_id: str
    sha256: str
    prints: tuple[int, ...]
    signature: Callable[[], bytes | None]  # chỉ đọc lại tệp khi dấu vân tay đã gần nhau


def _same_picture(a: SeenImage, b: SeenImage) -> bool:
    if a.sha256 == b.sha256:
        return True
    if not (a.prints and b.prints) or match_distance(a.prints, b.prints) > ORIGIN_MAX_DISTANCE:
        return False
    mine, theirs = a.signature(), b.signature()
    return mine is not None and theirs is not None and same_content(mine, theirs)


def image_origin_key(own: SeenImage, recorded: Iterable[SeenImage]) -> str | None:
    """Ảnh đã ghi nhận đầu tiên là cùng một bức với ``own`` (F21 T024, AC-F21-09), để hai tin gửi nó dùng chung một
    khóa người quan sát của F10; ``None`` khi chưa ai gửi bức này."""
    return next((other.image_id for other in recorded if _same_picture(own, other)), None)
