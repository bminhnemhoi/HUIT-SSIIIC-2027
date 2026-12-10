"""Sổ bằng chứng: vùng ngập minh họa (dữ liệu tổng hợp) được hiện ra nhưng không bao giờ là xác nhận.

Lớp ngập của bản demo là đa giác tổng hợp đặt quanh chính các tâm xã mà sự vụ bám vào. Nếu tính nó vào điểm
tin cậy C, sự vụ sẽ tự xác nhận chính nó (44/59 sự vụ của S1). Vì vậy bằng chứng từ lớp này mang cờ
``illustrative``, ghi rõ "Vùng ngập minh họa (dữ liệu tổng hợp)" và có trọng số 0 trong C.
"""

import json

import pytest
from pydantic import ValidationError

from cuunan.domain.enums import CallbackResult, Channel, EvidenceType, Hazard, Vulnerable
from cuunan.domain.models import ILLUSTRATIVE_FLOOD_VI, EvidenceItem
from cuunan.fusion import credibility, evidence_for_report
from cuunan.fusion.evidence import W_HAZARD
from cuunan.geo import FloodLayer
from tests.conftest import T0
from tests.test_triage import _inc


def _layer(tmp_path, source: str) -> FloodLayer:
    ring = [[109.2, 12.8], [109.3, 12.8], [109.3, 12.95], [109.2, 12.95], [109.2, 12.8]]
    gj = {
        "type": "FeatureCollection",
        "depth_classes": {"1_2m": "1 đến 2 m"},
        "features": [
            {
                "type": "Feature",
                "properties": {"zone_id": "Z-1", "source": source, "depth_class": "1_2m"},
                "geometry": {"type": "Polygon", "coordinates": [ring]},
            }
        ],
    }
    p = tmp_path / f"{source}.geojson"
    p.write_text(json.dumps(gj), encoding="utf-8")
    return FloodLayer.load(p)


def _with_zone_evidence(tmp_path, source: str):
    inc = _inc([Hazard.KHAC], [Vulnerable.NGUOI_GIA])
    ev = evidence_for_report(inc, inc.requests[0], _layer(tmp_path, source), T0)
    zone = [e for e in ev if e.type == EvidenceType.VUNG_NGAP]
    assert len(zone) == 1, "vị trí của ca thử nằm trong đa giác"
    return inc, ev, zone[0]


def test_illustrative_zone_evidence_is_flagged_and_says_so_in_vietnamese(tmp_path):
    _, _, zone = _with_zone_evidence(tmp_path, "minh_hoa_tong_hop")
    assert zone.illustrative is True
    assert zone.detail.startswith(ILLUSTRATIVE_FLOOD_VI)
    assert "1 đến 2 m" in zone.detail
    assert "không tính vào độ tin cậy" in zone.detail
    assert zone.source.startswith(ILLUSTRATIVE_FLOOD_VI)
    assert zone.weight == 0.0


@pytest.mark.parametrize("source", ["minh_hoa_tong_hop", "synthetic"])
def test_illustrative_zone_adds_nothing_to_credibility(tmp_path, source):
    inc, ev, _ = _with_zone_evidence(tmp_path, source)
    without = inc.model_copy(update={"evidence": [e for e in ev if e.type != EvidenceType.VUNG_NGAP]})
    with_zone = inc.model_copy(update={"evidence": ev})
    c0, parts0 = credibility(without)
    c1, parts1 = credibility(with_zone)
    assert c1 == c0
    assert parts1 == parts0  # không thêm khớp hiểm họa, không thêm nguồn độc lập, không phải gọi lại
    assert parts1["khop_hiem_hoa"] == 0.0


def test_observed_zone_still_counts_as_hazard_match(tmp_path):
    inc, ev, zone = _with_zone_evidence(tmp_path, "copernicus_ems")
    assert zone.illustrative is False
    assert ILLUSTRATIVE_FLOOD_VI not in zone.detail
    without = inc.model_copy(update={"evidence": [e for e in ev if e.type != EvidenceType.VUNG_NGAP]})
    c0, _ = credibility(without)
    c1, parts = credibility(inc.model_copy(update={"evidence": ev}))
    assert parts["khop_hiem_hoa"] == 1.0
    assert c1 == pytest.approx(c0 + W_HAZARD)


def test_illustrative_evidence_can_never_be_a_callback():
    with pytest.raises(ValidationError):
        EvidenceItem(
            type=EvidenceType.GOI_LAI,
            detail="gọi lại",
            source="minh họa",
            at=T0,
            callback_result=CallbackResult.XAC_NHAN,
            illustrative=True,
        )


def test_illustrative_evidence_carries_no_weight():
    with pytest.raises(ValidationError):
        EvidenceItem(
            type=EvidenceType.VUNG_NGAP, detail="Z", source="minh họa", at=T0, illustrative=True, weight=0.2
        )


def test_center_flags_demo_zone_and_keeps_it_out_of_credibility(center):
    """conftest đặt một vùng ngập ``synthetic`` quanh Hòa Thịnh: đúng tình huống của bản demo."""
    from tests.test_center_flow import MSG_A

    r = center.ingest(MSG_A, Channel.ZALO)
    inc = center.incident(r.incident_id)
    zone = [e for e in inc.evidence if e.type == EvidenceType.VUNG_NGAP]
    assert zone
    assert zone[0].illustrative
    _, parts = credibility(inc)
    assert parts["khop_hiem_hoa"] == 0.0
    triage_rows = [e for e in center.ledger if e.action == "TRIAGE" and e.incident_id == r.incident_id]
    assert triage_rows[-1].payload["credibility_parts"]["khop_hiem_hoa"] == 0.0
