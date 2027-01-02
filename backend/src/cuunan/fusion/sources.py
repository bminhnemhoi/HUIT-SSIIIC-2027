"""Đếm nguồn theo người quan sát gốc (F10 US5, research.md R-08, contracts/credibility-function.md).

Một người quan sát là các tin cùng số liên lạc, cùng dấu vân tay văn bản (tin trùng chữ) hoặc cùng bức ảnh. Tin chép lại
rồi sửa vài chữ mang dấu vân tay của tin gốc (``first_wording``, research.md R-11). Nguồn trực tiếp là người tự báo, người tại chỗ, đội cứu hộ; người thân là nguồn gián tiếp. Tin chia sẻ lại, tin "đồng loạt" và tin của số từng
báo sai không cộng nguồn. Đồng loạt và số từng báo sai cần lịch sử của cả đợt, nên trung tâm phát hiện rồi ghi lên sự vụ
(``Incident.excluded_reports``); các hàm ở đây chỉ đọc sự vụ, tất định, không gọi mạng.

Không kết quả nào ở đây chặn số, bỏ tin, hạ mức hay đổi trạng thái (POL-005, I6).
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from datetime import timedelta
from itertools import pairwise

from cuunan.domain.enums import Channel, EvidenceType, SenderKind
from cuunan.domain.models import (
    EvidenceItem,
    ExtractedRequest,
    Incident,
    SourceExclusion,
    SourceTally,
)
from cuunan.fusion.named_people import people, person_keys, shared_people
from cuunan.nlp.normalize import fingerprint, jaccard, normalize_for_match, replace_phones, to_nfc_clean
from cuunan.nlp.own_words import own_words

# Người có mặt ở hiện trường (F10 GĐ1): mỗi người là một nguồn trực tiếp, khóa theo ``source``; không phải gọi lại (I2)
DIRECT_OBSERVER_TYPES = frozenset({EvidenceType.NGUOI_TAI_CHO, EvidenceType.DOI_HIEN_TRUONG})
RECORDED_BY_VI = " (ghi bởi "  # ngăn người quan sát với cán bộ ghi lại trong ``source``
# Chỉ có người thân ở xa thì thành phần nguồn không vượt mức của hai nguồn (AC-F10-12)
RELATIVE_ONLY_CAP = 0.6
# Tin ngắn hơn chừng này từ không lấy dấu vân tay: "cứu với" của ba hộ khác nhau không phải một người hay một đợt dựng
MIN_FINGERPRINT_WORDS = 6
# Tin chép sửa vài chữ (research.md R-11): độ giống Broder (1997) trên các cặp từ liền nhau. Hai hộ cạnh nhau tả cùng cảnh
# ngập bằng một câu ngắn giống nhau tới 0,8, nên chỉ xét tin dài, như ``COPY_WORDS`` của bước gộp trùng [Mục tiêu]
NEAR_COPY_SIM, NEAR_COPY_WORDS = 0.6, 20
# Một sự vụ rất đông tin thì chỉ so với chừng này nội dung khác nhau gần nhất, để một tin không giữ khóa kho lâu
NEAR_COPY_COMPARED = 50


def text_fingerprint(text: str) -> str | None:
    """Dấu vân tay văn bản dùng để đếm người quan sát, ``None`` khi tin quá ngắn để nói lên điều gì.

    Chỉ lấy lời của người gửi (``own_words``), bỏ số điện thoại: ba hộ cùng bấm các nút của biểu mẫu không phải một đợt
    tin dựng sẵn."""
    words = replace_phones(own_words(to_nfc_clean(text)), " ")
    if len(normalize_for_match(words).split()) < MIN_FINGERPRINT_WORDS:
        return None
    return fingerprint(words)


def same_wording(a: str, b: str) -> bool:
    """Hai tin là một bài chép rồi sửa vài chữ, thêm đầu đuôi hay đảo vế câu.

    Khác bất kỳ con số nào (số người, tuổi, số nhà, giờ) hay nêu hai người khác nhau thì không phải: có thể là lời của hộ
    bên cạnh."""
    x, y = (normalize_for_match(replace_phones(own_words(to_nfc_clean(t)), " ")).split() for t in (a, b))
    if min(len(x), len(y)) < NEAR_COPY_WORDS:
        return False
    if sorted(filter(_has_digit, x)) != sorted(filter(_has_digit, y)):
        return False
    if jaccard({f"{v} {w}" for v, w in pairwise(x)}, {f"{v} {w}" for v, w in pairwise(y)}) < NEAR_COPY_SIM:
        return False
    named, other = person_keys(a), person_keys(b)
    return not (people(named) and people(other)) or bool(shared_people(named, other))


def _has_digit(word: str) -> bool:
    return any(c.isdigit() for c in word)


def first_wording(text: str, earlier: Iterable[tuple[str | None, str]]) -> str | None:
    """Dấu vân tay để đếm người quan sát: của tin sớm hơn mà ``text`` chép lại, không có thì của chính ``text``.

    ``earlier`` là (dấu vân tay, chữ) của các tin đã có trong CÙNG sự vụ, cũ trước. Không so qua sự vụ khác: hai hộ cùng
    thôn có câu chữ gần giống nhau là chuyện thường."""
    own = text_fingerprint(text)
    if own is None:
        return None
    wordings = {said: words for said, words in earlier if said is not None}
    if own in wordings:
        return own
    recent = list(wordings.items())[-NEAR_COPY_COMPARED:]
    return next((said for said, words in recent if same_wording(text, words)), own)


def _is_relative(req: ExtractedRequest) -> bool:
    """Chỉ coi là gián tiếp khi tin nói rõ là báo hộ; không biết thì giữ cách đếm cũ."""
    if req.reporter_is_victim:
        return False
    return req.reporter_is_victim is False or req.sender_kind == SenderKind.NGUOI_THAN


def _observers(requests: Iterable[ExtractedRequest]) -> list[list[ExtractedRequest]]:
    """Nhóm các tin theo người quan sát: nối qua số liên lạc, dấu vân tay văn bản hoặc ảnh (hợp nhất bắc cầu).

    Mục mở từ sổ hộ (kênh ``ra_soat``) không phải người quan sát nên không vào nhóm nào (issue #210).
    """
    groups: list[tuple[set[str], list[ExtractedRequest]]] = []
    for r in requests:
        if r.channel == Channel.RA_SOAT:
            continue
        keys = {f"so:{r.contact_ref}" if r.contact_ref else f"tin:{r.report_id}"}
        if r.text_fingerprint:
            keys.add(f"chu:{r.text_fingerprint}")
        keys.update(f"anh:{k}" for k in r.image_origins)
        members = [r]
        rest = []
        for group_keys, group in groups:
            if group_keys & keys:
                keys |= group_keys
                members = [*group, *members]
            else:
                rest.append((group_keys, group))
        groups = [*rest, (keys, members)]
    return [group for _, group in groups]


def count_observers(
    requests: Iterable[ExtractedRequest], excluded: Mapping[str, SourceExclusion] | None = None
) -> int:
    """Số người quan sát khác nhau trong các tin được tính."""
    skip = excluded or {}
    return len(_observers(r for r in requests if not r.is_reshare and r.report_id not in skip))


def tally_sources(inc: Incident) -> SourceTally:
    """Sổ đếm nguồn của một sự vụ: trực tiếp, gián tiếp và các tin không tính kèm lý do."""
    excluded: dict[str, SourceExclusion] = {}
    counted: list[ExtractedRequest] = []
    for r in inc.requests:
        if r.is_reshare:
            excluded[r.report_id] = SourceExclusion.CHIA_SE_LAI
        elif (why := inc.excluded_reports.get(r.report_id)) is not None:
            excluded[r.report_id] = why
        else:
            counted.append(r)
    direct = indirect = 0
    for group in _observers(counted):
        # cùng chữ hoặc cùng ảnh từ số khác: ghi lý do để người trực thấy vì sao không cộng
        first_said: dict[str, str | None] = {}  # dấu vân tay hay khóa ảnh → số gửi đầu tiên trong nhóm
        for r in group:
            said = [(f"chu:{r.text_fingerprint}", SourceExclusion.TRUNG_CHU)] if r.text_fingerprint else []
            said += [(f"anh:{k}", SourceExclusion.TRUNG_ANH) for k in r.image_origins]
            for key, why in said:
                if key not in first_said:
                    first_said[key] = r.contact_ref
                elif r.contact_ref is None or r.contact_ref != first_said[key]:
                    excluded.setdefault(r.report_id, why)
        if all(_is_relative(r) for r in group):
            indirect += 1
        else:
            direct += 1
    direct += count_direct_observers(inc.evidence)
    return SourceTally(direct=direct, indirect=indirect, excluded=excluded)


def count_direct_observers(evidence: Iterable[EvidenceItem]) -> int:
    """Số người khác nhau xác nhận tại hiện trường (người tại chỗ, đội), khóa theo ``source`` bỏ phần người ghi: một
    người xác nhận nhiều lần, hay hai cán bộ cùng ghi lời của một đội, vẫn là một nguồn."""
    return len(
        {
            e.source.partition(RECORDED_BY_VI)[0]
            for e in evidence
            if e.type in DIRECT_OBSERVER_TYPES and not e.illustrative
        }
    )


def burst_report_ids(
    history: Iterable[ExtractedRequest], fingerprint: str, *, min_numbers: int, window: timedelta
) -> set[str]:
    """Mã tin thuộc đợt "đồng loạt" của một nội dung (AC-F10-14).

    Số "mới" là số mà tin đầu tiên trong đợt chính là nội dung này. Từ ``min_numbers`` số mới gửi nội dung này trong
    ``window`` thì mọi tin cùng nội dung của các số đó mang nhãn.
    """
    rows = [r for r in history if r.contact_ref]
    first_at = {}
    for r in rows:
        first_at[r.contact_ref] = min(r.received_at, first_at.get(r.contact_ref, r.received_at))
    same = [r for r in rows if r.text_fingerprint == fingerprint]
    newcomers = sorted(
        {(first_at[r.contact_ref], r.contact_ref) for r in same if r.received_at == first_at[r.contact_ref]}
    )
    marked: set[str | None] = set()
    for i, (start, _) in enumerate(newcomers):
        inside = {contact for at, contact in newcomers[i:] if at - start <= window}
        if len(inside) >= min_numbers:
            marked |= inside
    return {r.report_id for r in same if r.contact_ref in marked}
