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

from datetime import datetime

from cuunan.domain.enums import CallbackResult, EvidenceType, LocationResolution
from cuunan.domain.models import ILLUSTRATIVE_FLOOD_VI, EvidenceItem, ExtractedRequest, Incident
from cuunan.geo.coords import FloodLayer, FloodZone

W_BASE, W_INDEP, W_HAZARD, W_CONSIST, W_CALLBACK, W_CONTRA = 0.20, 0.30, 0.20, 0.15, 0.30, 0.30


def evidence_for_report(
    inc: Incident, req: ExtractedRequest, flood: FloodLayer, now: datetime
) -> list[EvidenceItem]:
    """Bằng chứng sinh ra khi một tin mới gắn vào sự vụ (tất định, có nguồn)."""
    out = [
        EvidenceItem(
            type=EvidenceType.BAO_CAO_DOC_LAP,
            detail=f"Tin {req.report_id} qua {req.channel.value} ({req.sender_kind.value})",
            source=f"kênh {req.channel.value}",
            at=req.received_at,
        )
    ]
    loc = req.location
    if (
        loc.lat is not None
        and loc.lon is not None
        and not any(e.type == EvidenceType.VUNG_NGAP for e in inc.evidence)
    ):
        zone = flood.zone_at(loc.lat, loc.lon)
        if zone is not None:
            out.append(_zone_evidence(zone, flood.version, now))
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


def _zone_evidence(zone: FloodZone, layer_version: str, now: datetime) -> EvidenceItem:
    depth = zone.depth_label or zone.depth_class or "không rõ độ sâu"
    if zone.illustrative:
        return EvidenceItem(
            type=EvidenceType.VUNG_NGAP,
            detail=f"{ILLUSTRATIVE_FLOOD_VI}: vị trí nằm trong đa giác {zone.zone_id} (độ sâu giả định {depth})."
            " Không phải quan trắc nên không tính vào độ tin cậy, không phải nguồn độc lập hay xác nhận.",
            source=f"{ILLUSTRATIVE_FLOOD_VI} [{layer_version}]",
            at=now,
            illustrative=True,
        )
    return EvidenceItem(
        type=EvidenceType.VUNG_NGAP,
        detail=f"Vị trí nằm trong vùng ngập {zone.zone_id} ({depth})",
        source=f"lớp ngập {zone.source} [{layer_version}]",
        at=now,
    )


def callback_evidence(result: CallbackResult, by: str, note: str, at: datetime) -> EvidenceItem:
    return EvidenceItem(
        type=EvidenceType.GOI_LAI,
        detail=note or result.value,
        source=f"gọi lại bởi {by}",
        at=at,
        callback_result=result,
    )


def credibility(inc: Incident) -> tuple[float, dict[str, float]]:
    ev = [e for e in inc.evidence if not e.illustrative]  # dữ liệu minh họa không bao giờ cộng vào C
    n_sources = inc.independent_sources
    indep = 0.0 if n_sources <= 1 else (0.6 if n_sources == 2 else 1.0)
    hazard = 1.0 if any(e.type == EvidenceType.VUNG_NGAP for e in ev) else 0.0
    consist = 1.0 if any(e.type == EvidenceType.NHAT_QUAN_NOI_TAI for e in ev) else 0.0
    calls = [e.callback_result for e in ev if e.type == EvidenceType.GOI_LAI]
    callback = 0.0
    if calls:
        last = calls[-1]
        callback = {CallbackResult.XAC_NHAN: 1.0, CallbackResult.SAI_THONG_TIN: -1.0}.get(last, 0.0)  # type: ignore[arg-type]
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
