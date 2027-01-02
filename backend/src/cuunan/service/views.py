"""Biểu diễn gọn của đối tượng miền cho API/SSE. Không chứa SĐT (chỉ ``contact_ref``)."""

from __future__ import annotations

from typing import Any

from cuunan.domain.enums import LocationResolution
from cuunan.domain.models import DispatchPlan, Incident, Location
from cuunan.fusion.evidence import VERIFICATION_LABEL_VI, verification_status
from cuunan.geo.place_note import at_commune_centre, place_note_vi
from cuunan.geo.precision import PRECISE_MAX_M, is_precise
from cuunan.service.blind import mask_proposal


def shown_as_precise(loc: Location) -> bool:
    """``precise`` của hợp đồng ``location`` (F08 mục 2): ``True`` kéo theo ``resolution = toa_do`` và có ghi bán kính."""
    return (
        loc.resolution == LocationResolution.TOA_DO
        and loc.uncertainty_m is not None
        and is_precise(loc, PRECISE_MAX_M)
    )


def incident_view(i: Incident, *, detail: bool = False, hide_proposal: bool | None = None) -> dict[str, Any]:
    """``hide_proposal``: ``None`` khi chế độ đánh giá độc lập tắt (đầu ra không đổi, không thêm trường);
    ``True`` che mức, điểm, lý do của máy (F13 AC-F13-18); ``False`` cho người đã chọn mức của mình."""
    t = i.triage
    loc = i.location
    # Tên thôn là lời của người gửi: bàn trực thấy ở phiếu chi tiết (``enrich_detail``), còn lại chỉ khi đã giao cho một đội
    named = i.assigned_team_id is not None
    verification = verification_status(i)  # F10: nhãn tính từ sổ bằng chứng, không ai đặt tay
    view: dict[str, Any] = {
        "incident_id": i.incident_id,
        "ticket_code": i.ticket_code,
        "state": i.state.value,
        "priority": t.category.value if t else None,
        "urgency": t.urgency if t else None,
        "credibility": i.credibility,
        "verification": verification.value,
        "verification_vi": VERIFICATION_LABEL_VI[verification],
        "actionability": t.actionability if t else None,
        "abstained": t.abstained if t else None,
        "decided_by": t.decided_by.value if t else None,
        "rule_hits": t.rule_hits if t else [],
        "rationale_vi": t.rationale_vi if t else None,
        "rationale_source": t.rationale_source.value if t else None,
        "rationale_model_version": t.rationale_model_version if t else None,
        "location": {
            "lat": loc.lat,
            "lon": loc.lon,
            "resolution": loc.resolution.value,
            "confidence": loc.confidence,
            "commune": loc.commune_name,
            "commune_code": loc.commune_code,
            "province": loc.province_name,
            "old_admin": loc.old_admin_text,
            "plus_code": loc.plus_code,  # chỉ có khi tọa độ đến từ GPS, link bản đồ hay chính Plus Code
            # Hợp đồng C2: bán kính trung thực (m) và tọa độ có trong địa bàn không (None: chưa kiểm được)
            "uncertainty_m": loc.uncertainty_m,
            "in_area": loc.in_area,
            "precise": shown_as_precise(loc),  # F08 T017, khóa cộng thêm: điểm thật, bán kính ≤ 100 m
            "doubt_vi": loc.doubt_vi,  # tin nêu xã này mà tọa độ ở xã khác: câu báo người trực
            # F08 T050: điểm là tâm xã hay điểm của thôn, và tên thôn tin nêu
            "hamlet": loc.hamlet_vi if named else None,
            "commune_centre": at_commune_centre(loc),
            "place_note_vi": place_note_vi(loc, named=named),
        },
        "people_count": i.people_count,
        "vulnerable": [v.value for v in i.vulnerable],
        "hazards": [h.value for h in i.hazards],
        "water_trend": i.water_trend.value,
        "reports": len(i.report_ids),
        "independent_sources": i.independent_sources,
        # Nhãn trung thực (bất biến 7): kết quả trích xuất đến từ đâu
        "result_sources": sorted({r.source.value for r in i.requests}),
        "assigned_team_id": i.assigned_team_id,
        "support_team_ids": list(i.support_team_ids),  # F14 T027: màn Đội và hộp thu hồi lệnh đọc trường này
        # F09: cờ "có thể trùng" (mã phiếu sự vụ kia, điểm, loại, lý do) và sự vụ gốc khi tin được tách ra
        "possible_duplicates": [c.model_dump(mode="json") for c in i.possible_duplicates],
        "split_from": i.split_from,
        "merged_into": i.merged_into,
        "arrived_at": i.arrived_at.isoformat() if i.arrived_at else None,
        "first_reported_at": i.first_reported_at.isoformat(),
        "last_update_at": i.last_update_at.isoformat(),
    }
    if detail:
        view["criteria"] = t.criteria if t else {}
        view["evidence"] = [e.model_dump(mode="json") for e in i.evidence]
        view["requests"] = [
            {
                "report_id": r.report_id,
                "channel": r.channel.value,
                "received_at": r.received_at.isoformat(),
                "sender_kind": r.sender_kind.value,
                "people_count": r.people_count,
                "vulnerable": [v.value for v in r.vulnerable],
                "hazards": [h.value for h in r.hazards],
                "says_already_safe": r.says_already_safe,
                "missing_fields": r.missing_fields,
                "extraction_confidence": r.extraction_confidence,
                "source": r.source.value,
                "model_version": r.model_version,
                "has_contact": r.contact_ref is not None,
            }
            for r in i.requests
        ]
        view["override_reason"] = t.override_reason if t else None
    if hide_proposal is not None:
        view["blind_pending"] = hide_proposal
        if hide_proposal:
            mask_proposal(view)
    return view


def plan_view(p: DispatchPlan) -> dict[str, Any]:
    return p.model_dump(mode="json")
