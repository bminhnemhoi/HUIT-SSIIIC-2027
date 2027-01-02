"""Sổ bằng chứng và điểm tin cậy C (0–1) — công thức công khai (báo cáo mục 6.3).

C KHÔNG dùng để loại tin: một ca nguy hiểm tính mạng có C thấp vẫn được xếp P1 và đi gọi lại
(POL-005). C chỉ giúp người trực biết nên tin tới đâu và gọi lại ca nào trước.

    C = clamp(0.20 + 0.30·nguồn_độc_lập + 0.20·khớp_hiểm_họa + 0.15·nhất_quán
              + 0.30·gọi_lại − 0.30·mâu_thuẫn, 0, 1)

Bằng chứng minh họa (``illustrative``, ví dụ "Vùng ngập minh họa (dữ liệu tổng hợp)" của bản demo) vẫn nằm trong
sổ để người trực thấy, nhưng có trọng số 0: không làm tăng C, không phải nguồn độc lập, không phải xác nhận. Lớp
ngập demo được đặt quanh chính các tâm xã mà sự vụ bám vào; tính nó vào C là để sự vụ tự xác nhận chính mình.
"""

from __future__ import annotations

from collections.abc import Iterable
from datetime import datetime, timedelta, timezone
from enum import StrEnum

from cuunan.domain.enums import CallbackResult, Channel, EvidenceType, LocationResolution
from cuunan.domain.models import (
    ILLUSTRATIVE_FLOOD_VI,
    EvidenceItem,
    ExtractedRequest,
    Incident,
    Location,
)
from cuunan.fusion.rain import RainCache, RainReading
from cuunan.fusion.sources import (
    RECORDED_BY_VI,
    RELATIVE_ONLY_CAP,
    count_observers,
    tally_sources,
)
from cuunan.geo.coords import FloodLayer, FloodZone
from cuunan.geo.precision import PRECISE_MAX_M, is_precise, uncertainty_m

W_BASE, W_INDEP, W_HAZARD, W_CONSIST, W_CALLBACK, W_CONTRA = 0.20, 0.30, 0.20, 0.15, 0.30, 0.30
# Bằng chứng vùng ngập chỉ được tính khi vị trí là một điểm đã biết (F10 GĐ1); tâm xã, kể cả nhãn số nhà: chỉ ghi
APPROXIMATE_VI = "theo vị trí gần đúng"
# Công khai ở /api/meta (F10 T048): đúng các hằng số công thức dùng, không chép tay
CREDIBILITY_WEIGHTS: dict[str, float] = {
    "base": W_BASE,
    "nguon_doc_lap": W_INDEP,
    "khop_hiem_hoa": W_HAZARD,
    "nhat_quan": W_CONSIST,
    "goi_lai": W_CALLBACK,
    "mau_thuan": W_CONTRA,
}
ON_SITE_ROLE_VI = {"to_truong": "tổ trưởng", "truong_thon": "trưởng thôn", "doi_cuu_ho": "đội cứu hộ"}
RESHARE_NOTE = "chia sẻ lại, không tính là nguồn độc lập"
ILLUSTRATIVE_RAIN_VI = "Mưa minh họa (dữ liệu tổng hợp)"
RAIN_CHANGED_BY_VI = "vị trí hoặc tin của sự vụ đã đổi"
VN_TZ = timezone(timedelta(hours=7))  # không có giờ mùa hè


class VerificationStatus(StrEnum):
    """Nhãn xác minh (F10 data-model mục 4). Không ai đặt tay: chỉ tính từ sổ bằng chứng."""

    CHUA_XAC_MINH = "chua_xac_minh"
    DA_XAC_MINH = "da_xac_minh"
    GOI_LAI_BAO_SAI = "goi_lai_bao_sai"
    DA_AN_TOAN = "da_an_toan"


VERIFICATION_LABEL_VI: dict[VerificationStatus, str] = {
    VerificationStatus.CHUA_XAC_MINH: "chưa xác minh",
    VerificationStatus.DA_XAC_MINH: "đã xác minh bằng gọi lại",
    VerificationStatus.GOI_LAI_BAO_SAI: "gọi lại báo sai thông tin",
    VerificationStatus.DA_AN_TOAN: "gọi lại: đã an toàn",
}
_STATUS_OF = {
    CallbackResult.XAC_NHAN: VerificationStatus.DA_XAC_MINH,
    CallbackResult.SAI_THONG_TIN: VerificationStatus.GOI_LAI_BAO_SAI,
    CallbackResult.DA_AN_TOAN: VerificationStatus.DA_AN_TOAN,
}


def latest_informative_callback(inc: Incident) -> EvidenceItem | None:
    """Lần gọi lại có thông tin gần nhất THEO THỜI ĐIỂM GỌI (``at``), bỏ qua "chưa liên lạc được": gọi không được
    không xóa lần xác nhận trước. Cùng thời điểm thì lần ghi sau thắng."""
    calls = [
        e
        for e in inc.evidence
        if e.type == EvidenceType.GOI_LAI
        and e.callback_result not in (None, CallbackResult.CHUA_LIEN_LAC_DUOC)
    ]
    return max(reversed(calls), key=lambda e: e.at, default=None) if calls else None


def unreachable_after_confirmation(inc: Incident) -> bool:
    """Lần gọi lại gần nhất theo thời điểm là "chưa liên lạc được", và lần có thông tin trước đó là xác nhận.

    C vẫn giữ lần xác nhận (F10 T017), nhưng xếp mức cần biết lần gọi mới nhất không gặp được ai (xem
    ``triage.scoring``: ca không có luật tính mạng mà bỏ lần xác nhận thì C thấp vẫn về người trực)."""
    calls = [e for e in inc.evidence if e.type == EvidenceType.GOI_LAI and e.callback_result is not None]
    if not calls:
        return False
    newest = max(reversed(calls), key=lambda e: e.at)
    confirmed = latest_informative_callback(inc)
    return (
        newest.callback_result == CallbackResult.CHUA_LIEN_LAC_DUOC
        and confirmed is not None
        and confirmed.callback_result == CallbackResult.XAC_NHAN
    )


STILL_IN_DANGER_VI = "Người dân báo vẫn còn nguy hiểm"


def still_in_danger_evidence(ticket: str, at: datetime) -> EvidenceItem:
    """Người giữ mã phiếu trả lời "vẫn còn nguy hiểm" (F16): lời của người đã báo tin, không phải một nguồn độc lập mới."""
    return EvidenceItem(
        type=EvidenceType.BAO_CAO_DOC_LAP,
        detail=f"{STILL_IN_DANGER_VI} (mã phiếu {ticket})",
        source="trả lời theo mã phiếu",
        at=at,
    )


def _reported_after(inc: Incident, call: EvidenceItem) -> bool:
    """Sau lần gọi lại ``call`` có tin mới, hay người dân báo vẫn còn nguy hiểm. Tin nói đã an toàn thì không tính. So theo
    giờ của lời báo rồi thứ tự trong sổ: tin nhận trước cuộc gọi mà xử lý xong sau cuộc gọi không phải tin mới."""
    said_safe = tuple(f"Tin {r.report_id} " for r in inc.requests if r.says_already_safe)
    order = next(i for i, e in enumerate(inc.evidence) if e is call)
    return any(
        e.type == EvidenceType.BAO_CAO_DOC_LAP
        and (e.at, i) > (call.at, order)
        and not e.detail.startswith(said_safe)
        for i, e in enumerate(inc.evidence)
    )


def verification_status(inc: Incident) -> VerificationStatus:
    last = latest_informative_callback(inc)
    if last is None or last.callback_result is None:
        return VerificationStatus.CHUA_XAC_MINH
    if last.callback_result == CallbackResult.DA_AN_TOAN and _reported_after(inc, last):
        return VerificationStatus.CHUA_XAC_MINH  # lời "đã an toàn" cũ hơn lời kêu cứu: phải gọi lại
    return _STATUS_OF.get(last.callback_result, VerificationStatus.CHUA_XAC_MINH)


def count_independent_sources(requests: Iterable[ExtractedRequest]) -> int:
    """Số người quan sát khác nhau trong các tin: cùng số liên lạc (đã băm) hoặc trùng chữ là một người (AC-F10-13); tin
    chia sẻ lại không tính (AC-F10-11). Sự vụ chỉ có tin chia sẻ lại có 0 nguồn."""
    return count_observers(requests)


def count_sources(inc: Incident) -> int:
    """Nguồn độc lập của sự vụ: người báo tin được tính cộng người xác nhận tại hiện trường (``fusion.sources``)."""
    tally = tally_sources(inc)
    return tally.direct + tally.indirect


def evidence_for_report(
    inc: Incident,
    req: ExtractedRequest,
    flood: FloodLayer,
    now: datetime,
) -> list[EvidenceItem]:
    """Bằng chứng sinh ra khi một tin mới gắn vào sự vụ (tất định, có nguồn)."""
    if req.channel == Channel.RA_SOAT:
        first = _register_evidence(req)
    else:
        first = EvidenceItem(
            type=EvidenceType.BAO_CAO_DOC_LAP,
            detail=f"Tin {req.report_id} qua {req.channel.value} ({req.sender_kind.value})"
            + (f", {RESHARE_NOTE}" if req.is_reshare else ""),
            source=f"kênh {req.channel.value}",
            at=req.received_at,
        )
    out = [first]
    loc = req.location
    if not any(e.type == EvidenceType.VUNG_NGAP and e.active for e in inc.evidence):
        water = _water_evidence(flood, loc, req.received_at, now)
        if water is not None:
            out.append(water)
    if loc.resolution != LocationResolution.KHONG_RO:
        out.append(
            EvidenceItem(
                type=EvidenceType.NHAT_QUAN_NOI_TAI,
                detail=f"Địa chỉ giải được: {loc.commune_name or '?'}"
                + (f" (tên cũ: {loc.old_admin_text})" if loc.old_admin_text else ""),
                source="công cụ vị trí (vietnamadminunits)",
                at=now,
            )
        )
    if req.says_already_safe:
        out.append(
            EvidenceItem(
                type=EvidenceType.MAU_THUAN,
                detail=f"Tin {req.report_id} nói đã an toàn/đã được cứu — cần người xác nhận",
                source=f"kênh {req.channel.value}",
                at=req.received_at,
            )
        )
    return out


def _register_evidence(req: ExtractedRequest) -> EvidenceItem:
    """Sự vụ kiểm tra của F38 (kênh ``ra_soat``): chưa có ai báo tin, nên không ghi là "báo cáo độc lập".

    Hai đường mở, hai nguồn gốc khác nhau: kiểm tra một hộ lấy từ sổ hộ của xã; khảo sát một ô im lặng lấy từ lớp số
    nhà và tin nhắn, không dính tới sổ hộ. Chỉ chép mã hộ hay mã ô ở đầu ``raw_text``, không chép phần còn lại. Mở đầu
    bằng mã tin để tách sự vụ biết bằng chứng này thuộc tin nào.
    """
    raw = req.location.raw_text
    if raw.startswith("Ô lưới "):
        opened = f"khảo sát vùng im lặng ({raw.split(' (')[0]})"
        source = "lớp số nhà và tin nhắn"
    else:
        opened = f"sổ hộ của xã ({raw.split(', ')[0]})"
        source = "sổ hộ của xã"
    return EvidenceItem(
        type=EvidenceType.HO_SO_HO,
        detail=f"Tin {req.report_id} mở từ {opened}, không phải tin người dân",
        source=source,
        at=req.received_at,
    )


def refresh_zone_evidence(inc: Incident, flood: FloodLayer, now: datetime, by_vi: str) -> bool:
    """Vị trí sự vụ vừa đổi (ghim tay, tin gộp có vị trí tốt hơn): dựng lại bằng chứng vùng ngập (F10 GĐ1, AC-F10-21).

    Bằng chứng vùng ngập còn hiệu lực mà không còn khớp vị trí mới được giữ lại với nhãn "đã thay bởi ``by_vi``" và
    trọng số 0, không bị xóa. Vị trí mới nằm trong một vùng thì thêm bằng chứng cho vùng đó. Vị trí mới ở ngoài vùng phủ
    của lớp thì không sinh bằng chứng phủ định nào (AC-F10-16). Trả ``True`` khi sổ có thay đổi. Không ghi nhật ký:
    lệnh gọi hàm này ghi bản ghi của chính nó.
    """
    loc = inc.location
    told_at = max((r.received_at for r in inc.requests), default=now)
    fresh = _water_evidence(flood, loc, told_at, now, by_vi)
    changed = False
    kept: list[EvidenceItem] = []
    for e in inc.evidence:
        if e.type == EvidenceType.VUNG_NGAP and e.active:
            if fresh is not None and _same_zone(e, fresh):
                fresh = None  # vị trí mới vẫn ở đúng vùng đó: giữ nguyên bằng chứng cũ
            else:
                e = _superseded(e, by_vi)
                changed = True
        kept.append(e)
    if fresh is not None:
        kept.append(fresh)
        changed = True
    if changed:
        inc.evidence = kept
    return changed


def sync_rain_evidence(inc: Incident, rain: RainCache, now: datetime) -> None:
    """Đưa bằng chứng mưa về đúng với sự vụ lúc này (F10 US6, AC-F10-15).

    Mưa là của xã nơi sự vụ đang ở, vào giờ của các tin thuộc sự vụ, nên tính từ sự vụ chứ không gắn theo từng tin: tách,
    gộp, ghim hay chạy lại tin đều chỉ cần gọi hàm này. Bằng chứng còn đúng thì giữ; hết đúng thì đánh dấu đã thay.
    """
    commune = inc.location.commune_code
    readings = [r for req in inc.requests if (r := rain.over_threshold(commune, req.received_at))]
    place = (
        inc.location.commune_name or f"xã {commune}"
    )  # người trực đọc tên; mã chỉ đứng thay khi chưa có tên
    place = place[:1].lower() + place[1:]
    wanted = [_rain_item(rain, place, r, now) for r in sorted(set(readings), key=lambda r: r.start)]
    valid = {w.detail for w in wanted}
    held = False
    kept: list[EvidenceItem] = []
    for e in inc.evidence:
        if e.type == EvidenceType.MUA and e.active:
            if e.detail in valid and not held:
                held = True
            else:
                e = _superseded(e, RAIN_CHANGED_BY_VI)
        kept.append(e)
    if wanted and not held:
        kept.append(wanted[0])
    inc.evidence = kept


def _rain_item(rain: RainCache, place: str, reading: RainReading, now: datetime) -> EvidenceItem:
    """Lượng mưa là số của cả xã, nên vị trí chỉ chính xác tới xã vẫn tính. Số dựng thì chỉ ghi, không tính (AG8)."""
    start, end, cached = (t.astimezone(VN_TZ) for t in (reading.start, reading.end, rain.cached_at))
    mm, threshold = (f"{v:g}".replace(".", ",") for v in (reading.mm, rain.threshold_mm))
    detail = (
        f"Mưa {mm} mm ở {place} từ {start:%H:%M %d/%m} đến {end:%H:%M %d/%m} (giờ Việt Nam),"
        f" vượt ngưỡng {threshold} mm. {rain.attribution} ({rain.licence})"
    )
    if rain.synthetic:
        detail = f"{ILLUSTRATIVE_RAIN_VI}: {detail}. Không tính vào độ tin cậy."
    return EvidenceItem(
        type=EvidenceType.MUA,
        detail=detail,
        source=f"bản lưu mưa, {rain.provider}, lưu {cached:%d/%m/%Y %H:%M} [{place}]",
        at=now,
        weight=0.0 if rain.synthetic else W_HAZARD,
        illustrative=rain.synthetic,
    )


def _superseded(e: EvidenceItem, by_vi: str) -> EvidenceItem:
    """Bằng chứng không còn khớp vị trí mới: giữ lại để giải trình, trọng số 0."""
    detail = f"{e.detail} [đã thay bởi {by_vi}]"
    return e.model_copy(update={"superseded_by": by_vi, "weight": 0.0, "detail": detail})


def _same_zone(old: EvidenceItem, fresh: EvidenceItem) -> bool:
    """Cùng vùng của cùng phiên bản lớp, cùng mức tính (vị trí gần đúng rồi ghim đúng thì thay để được tính): so nguồn,
    trọng số và phần mô tả trước ghi chú "theo ..." về nguồn vị trí."""
    return (
        old.source == fresh.source
        and old.weight == fresh.weight
        and old.detail.split(" — ")[0] == fresh.detail.split(" — ")[0]
    )


def _water_evidence(
    flood: FloodLayer, loc: Location, told_at: datetime, now: datetime, by_vi: str = ""
) -> EvidenceItem | None:
    """Lớp ngập nói gì về một vị trí: điểm nằm trong vùng nước, hoặc (vị trí gần đúng) có nước trong phạm vi sai số."""
    if loc.lat is None or loc.lon is None:
        return None
    precise = is_precise(loc, PRECISE_MAX_M)
    zone = flood.zone_at(loc.lat, loc.lon, told_at)
    if zone is not None:
        return _zone_evidence(zone, flood.version, now, by_vi, told_at=told_at, precise=precise)
    radius = uncertainty_m(loc)
    if precise or radius is None:
        return None
    near = flood.water_within(loc.lat, loc.lon, radius, told_at)
    if near is None:
        return None
    found, metres = near
    return _zone_evidence(
        found, flood.version, now, by_vi, told_at=told_at, precise=False, around=(radius, metres)
    )


def _km(metres: float) -> str:
    return (
        f"{metres / 1000:.1f} km".replace(".", ",") if metres >= 950 else f"{round(metres, -1) or 10:.0f} m"
    )


def flood_image_note(inc: Incident, flood: FloodLayer) -> str | None:
    """Vì sao sự vụ không có bằng chứng vùng ngập, khi lớp đang dùng là ảnh vệ tinh thật (AC-F10-16).

    Không phải bằng chứng, không vào sổ, không đổi C hay mức. Chỉ để người trực không đọc chỗ trống thành "không ngập"."""
    loc, taken = inc.location, flood.captured_at
    if taken is None or loc.lat is None or loc.lon is None:
        return None
    if any(e.type == EvidenceType.VUNG_NGAP and e.active for e in inc.evidence):
        return None
    if not flood.covers(loc.lat, loc.lon):
        return "Không có ảnh vệ tinh ở vị trí này. Chưa biết ở đây có ngập hay không."
    shot = f"Ảnh vệ tinh lúc {taken.astimezone(VN_TZ):%H:%M ngày %d/%m/%Y}"
    if inc.requests and all(abs(r.received_at - taken) > flood.max_gap for r in inc.requests):
        gap = f"{flood.max_gap / timedelta(hours=1):g}".replace(".", ",")
        return f"{shot} chụp cách tin này quá {gap} giờ nên không dùng. Chưa biết ở đây có ngập hay không."
    here = "ở vị trí này" if is_precise(loc, PRECISE_MAX_M) else "quanh vị trí gần đúng này"
    return f"{shot} không thấy nước {here}. Ảnh loại này hay sót nước trong khu nhà và dưới tán cây, nên vẫn có thể đang ngập."


def _image_gap_vi(taken: datetime, told_at: datetime) -> str:
    """Ảnh chụp trước hay sau tin bao lâu. Kịch bản phát lại dùng ảnh có sau, người xem phải thấy điều đó."""
    hours = round(abs(taken - told_at) / timedelta(hours=1))
    return f"ảnh chụp {'sau' if taken > told_at else 'trước'} tin {f'{hours} giờ' if hours else 'chưa tới 1 giờ'}"


def _zone_evidence(
    zone: FloodZone,
    layer_version: str,
    now: datetime,
    located_by: str = "",
    *,
    told_at: datetime | None = None,
    precise: bool = True,
    around: tuple[float, float] | None = None,
) -> EvidenceItem:
    """``around``: (sai số của vị trí, khoảng cách tới vùng nước), khi điểm đang ghim khô mà quanh nó có nước."""
    depth = zone.depth_label or zone.depth_class or "không rõ độ sâu"
    suffix = f" — theo {located_by}" if located_by else ""
    if zone.illustrative:
        return EvidenceItem(
            type=EvidenceType.VUNG_NGAP,
            detail=f"{ILLUSTRATIVE_FLOOD_VI}: vị trí nằm trong đa giác {zone.zone_id} (độ sâu giả định {depth})."
            " Không phải quan trắc nên không tính vào độ tin cậy, không phải nguồn độc lập hay xác nhận."
            + suffix,
            source=f"{ILLUSTRATIVE_FLOOD_VI} [{layer_version}]",
            at=now,
            illustrative=True,
        )
    detail = f"Vị trí nằm trong vùng ngập {zone.zone_id} ({depth})"
    if around is not None:
        detail = (
            f"Vị trí mới biết trong khoảng {_km(around[0])}; trong khoảng đó có vùng ngập, gần nhất là {zone.zone_id}"
            f" cách điểm đang ghim {_km(around[1])}"
        )
    if zone.attribution:
        detail += f". {zone.attribution}"
    if zone.captured_at is not None and told_at is not None:
        detail += f" — {_image_gap_vi(zone.captured_at, told_at)}"
    detail += suffix
    if not precise:
        # F10 GĐ1 (spec, trường hợp biên): tâm xã hay thôn nằm trong vùng ngập không xác nhận được hộ nào; chỉ ghi
        detail += f" — {APPROXIMATE_VI}, không tính vào độ tin cậy"
    return EvidenceItem(
        type=EvidenceType.VUNG_NGAP,
        detail=detail,
        source=_observed_source(zone, layer_version),
        at=now,
        weight=W_HAZARD if precise else 0.0,
    )


def _observed_source(zone: FloodZone, layer_version: str) -> str:
    """Nguồn của bằng chứng vùng ngập quan trắc: bản lưu, nguồn cấp và thời điểm ảnh (không phải lúc nạp)."""
    if zone.provider is None and zone.captured_at is None:
        return f"lớp ngập {zone.source} [{layer_version}]"
    parts = ["bản lưu lớp ngập quan trắc"]
    if zone.provider:
        parts.append(zone.provider)
    if zone.captured_at is not None:
        parts.append(f"ảnh {zone.captured_at.astimezone(VN_TZ):%d/%m/%Y %H:%M}")
    return ", ".join(parts) + f" [{layer_version}]"


def callback_evidence(
    result: CallbackResult, by: str, note: str, at: datetime, answers_vi: str = ""
) -> EvidenceItem:
    """``answers_vi``: bốn câu trả lời đã che (F10 GĐ1), ghi trước ghi chú."""
    detail = "; ".join(part for part in (answers_vi, note) if part)
    return EvidenceItem(
        type=EvidenceType.GOI_LAI,
        detail=detail or result.value,
        source=f"gọi lại bởi {by}",
        at=at,
        callback_result=result,
    )


def on_site_evidence(who_role: str, by: str, note: str, at: datetime) -> EvidenceItem:
    """Xác nhận của người tại chỗ hay báo cáo của đội: trọng số 0, góp vào C qua số nguồn độc lập, không phải gọi lại."""
    role = ON_SITE_ROLE_VI.get(who_role, who_role)
    return EvidenceItem(
        type=EvidenceType.DOI_HIEN_TRUONG if who_role == "doi_cuu_ho" else EvidenceType.NGUOI_TAI_CHO,
        detail=f"{'Báo cáo hiện trường' if who_role == 'doi_cuu_ho' else 'Xác nhận tại chỗ'} của {role}"
        + (f": {note}" if note else ""),
        source=f"{role}{RECORDED_BY_VI}{by})",
        at=at,
    )


def credibility(inc: Incident) -> tuple[float, dict[str, float]]:
    # dữ liệu minh họa và bằng chứng đã bị thay (F10 GĐ1) không bao giờ cộng vào C
    ev = [e for e in inc.evidence if not e.illustrative and e.active]
    n_sources = inc.independent_sources
    indep = 0.0 if n_sources <= 1 else (0.6 if n_sources == 2 else 1.0)
    if inc.requests and tally_sources(inc).direct == 0:
        indep = min(indep, RELATIVE_ONLY_CAP)  # chỉ có người thân ở xa (AC-F10-12)
    # khớp hiểm họa khi vùng ngập quan trắc (vị trí cấp tọa độ hoặc số nhà) hoặc mưa của xã có trọng số dương;
    # có cả hai cũng chỉ tính một lần (F10 research.md R-06)
    hazards = {EvidenceType.VUNG_NGAP, EvidenceType.MUA}
    hazard = 1.0 if any(e.type in hazards and e.weight > 0 for e in ev) else 0.0
    consist = 1.0 if any(e.type == EvidenceType.NHAT_QUAN_NOI_TAI for e in ev) else 0.0
    last = latest_informative_callback(inc)  # F10 T017: "chưa liên lạc được" không xóa lần xác nhận trước
    callback = 0.0
    if last is not None and last.callback_result is not None:
        callback = {CallbackResult.XAC_NHAN: 1.0, CallbackResult.SAI_THONG_TIN: -1.0}.get(
            last.callback_result, 0.0
        )
    contra = 1.0 if any(e.type == EvidenceType.MAU_THUAN for e in ev) else 0.0
    parts = {
        "nguon_doc_lap": indep,
        "khop_hiem_hoa": hazard,
        "nhat_quan": consist,
        "goi_lai": callback,
        "mau_thuan": contra,
    }
    c = (
        W_BASE
        + W_INDEP * indep
        + W_HAZARD * hazard
        + W_CONSIST * consist
        + W_CALLBACK * callback
        - W_CONTRA * contra
    )
    return round(min(max(c, 0.0), 1.0), 3), parts
