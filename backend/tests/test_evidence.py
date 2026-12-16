"""Sổ bằng chứng.

1. Vùng ngập minh họa (dữ liệu tổng hợp) được hiện ra nhưng không bao giờ là xác nhận. Lớp ngập của bản demo là đa giác
   tổng hợp đặt quanh chính các tâm xã mà sự vụ bám vào. Nếu tính nó vào điểm tin cậy C, sự vụ sẽ tự xác nhận chính nó
   (44/59 sự vụ của S1). Vì vậy bằng chứng từ lớp này mang cờ ``illustrative``, ghi rõ "Vùng ngập minh họa (dữ liệu
   tổng hợp)" và có trọng số 0 trong C.
2. F10: nhãn xác minh theo lần gọi lại có thông tin gần nhất, và đếm nguồn độc lập không tính tin chia sẻ lại. Tên kiểm
   thử theo specs/010-evidence-credibility/tasks.md (T002, T015, T019 của Vai E) để Vai E duyệt lại thay vì viết mới.

Dữ liệu tổng hợp; số điện thoại dạng 0900000xxx.
"""

import json
from datetime import timedelta

import pytest
from pydantic import ValidationError

from cuunan.domain.enums import CallbackResult, Channel, EvidenceType, Hazard, Priority, Vulnerable
from cuunan.domain.models import ILLUSTRATIVE_FLOOD_VI, EvidenceItem
from cuunan.fusion import callback_evidence, credibility, evidence_for_report, merge_into, new_incident
from cuunan.fusion.evidence import (
    VERIFICATION_LABEL_VI,
    W_HAZARD,
    VerificationStatus,
    count_independent_sources,
    latest_informative_callback,
    verification_status,
)
from cuunan.geo import FloodLayer
from tests.conftest import T0
from tests.test_dedup import _req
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


# ------------------------------------------------------------------ F10: nhãn xác minh, nguồn độc lập

V = VerificationStatus
R = CallbackResult


def _with_calls(*results: CallbackResult, extra: tuple[EvidenceItem, ...] = ()):
    inc = new_incident(_req("a"))
    calls = [
        callback_evidence(r, "truc-xa", "", T0 + timedelta(minutes=10 * (i + 1)))
        for i, r in enumerate(results)
    ]
    inc.evidence = [*extra, *calls]
    return inc


@pytest.mark.parametrize(
    ("calls", "want"),
    [
        ((), V.CHUA_XAC_MINH),
        ((R.CHUA_LIEN_LAC_DUOC,), V.CHUA_XAC_MINH),
        ((R.XAC_NHAN,), V.DA_XAC_MINH),
        ((R.XAC_NHAN, R.CHUA_LIEN_LAC_DUOC), V.DA_XAC_MINH),
        ((R.XAC_NHAN, R.SAI_THONG_TIN), V.GOI_LAI_BAO_SAI),
        ((R.XAC_NHAN, R.DA_AN_TOAN), V.DA_AN_TOAN),
        ((R.SAI_THONG_TIN, R.CHUA_LIEN_LAC_DUOC, R.XAC_NHAN), V.DA_XAC_MINH),
    ],
)
def test_verification_status_uses_latest_informative_callback(calls, want):
    inc = _with_calls(*calls)
    assert verification_status(inc) == want
    assert VERIFICATION_LABEL_VI[want]


def test_latest_callback_is_by_time_not_by_list_order():
    """Bằng chứng ghi muộn (người trực nhập lại) vẫn xét theo thời điểm gọi."""
    inc = new_incident(_req("a"))
    late_entry = callback_evidence(R.XAC_NHAN, "truc-xa", "", T0 + timedelta(minutes=5))
    inc.evidence = [callback_evidence(R.SAI_THONG_TIN, "truc-xa", "", T0 + timedelta(minutes=30)), late_entry]
    last = latest_informative_callback(inc)
    assert last is not None
    assert last.callback_result == R.SAI_THONG_TIN
    assert verification_status(inc) == V.GOI_LAI_BAO_SAI


def test_unreachable_after_confirmed_keeps_credibility():
    context = (
        EvidenceItem(type=EvidenceType.VUNG_NGAP, detail="vùng ngập Z1", source="lớp ngập", at=T0),
        EvidenceItem(
            type=EvidenceType.NHAT_QUAN_NOI_TAI, detail="Địa chỉ giải được", source="công cụ vị trí", at=T0
        ),
    )
    c_confirmed, _ = credibility(_with_calls(R.XAC_NHAN, extra=context))
    c_unreachable, parts = credibility(_with_calls(R.XAC_NHAN, R.CHUA_LIEN_LAC_DUOC, extra=context))
    assert c_unreachable == c_confirmed  # gọi không được không xóa lần xác nhận trước
    assert parts["goi_lai"] == 1.0
    c_false, parts = credibility(
        _with_calls(R.XAC_NHAN, R.CHUA_LIEN_LAC_DUOC, R.SAI_THONG_TIN, extra=context)
    )
    assert parts["goi_lai"] == -1.0
    assert c_confirmed - c_false == pytest.approx(0.60)  # từ cộng 0,30 sang trừ 0,30


def test_wrong_info_callback_keeps_system_p1(center, operator):
    """C giảm nhưng mức P1 do luật tính mạng không bị hạ (chỉ người hạ được P1)."""
    r = center.ingest(
        "Cứu với nước lên tới mái rồi, nhà ở thôn Mỹ Xuân xã Hòa Thịnh huyện Tây Hòa, có bà 85 tuổi nằm liệt",
        Channel.ZALO,
    )
    center.record_callback(r.incident_id, R.XAC_NHAN, "", operator)
    center.record_callback(r.incident_id, R.CHUA_LIEN_LAC_DUOC, "", operator)
    center.record_callback(r.incident_id, R.SAI_THONG_TIN, "", operator)
    inc = center.incident(r.incident_id)
    assert verification_status(inc) == V.GOI_LAI_BAO_SAI
    assert inc.triage is not None
    assert inc.triage.category == Priority.P1


# --- AC-F10-11: tin chia sẻ lại không phải nguồn độc lập.
DIRECT = "Nhà tui ở thôn 2 xã Hòa Mỹ nước lên tới mái rồi, có 4 người"
RESHARE = "mn share giup: nha o thon 2 Hoa My nuoc len toi mai, 4 nguoi ket!!!"


def test_count_independent_sources_skips_reshares():
    direct = _req("a", contact="pii://contact/101")
    shared = _req("b", contact="pii://contact/102").model_copy(update={"is_reshare": True})
    again = _req("c", contact="pii://contact/101")
    assert count_independent_sources([direct, shared, again]) == 1
    assert count_independent_sources([shared]) == 0
    assert count_independent_sources([_req("x"), _req("y")]) == 2  # không có số: khóa theo mã tin


def test_reshare_not_counted_as_independent_source(center, clock):
    first = center.ingest(DIRECT, Channel.ZALO, phone="0900000101")
    c_before = center.incident(first.incident_id).credibility
    clock.advance(minutes=15)
    second = center.ingest(RESHARE, Channel.ZALO, phone="0900000102")
    assert second.incident_id == first.incident_id
    inc = center.incident(first.incident_id)
    assert inc.independent_sources == 1
    reports = [e for e in inc.evidence if e.type == EvidenceType.BAO_CAO_DOC_LAP]
    assert any("chia sẻ lại, không tính là nguồn độc lập" in e.detail for e in reports)
    assert inc.credibility == c_before


def test_incident_created_from_reshare_only_has_zero_sources(center):
    r = center.ingest(RESHARE, Channel.ZALO, phone="0900000102")
    assert center.incident(r.incident_id).independent_sources == 0


def test_merge_counts_sources_without_reshares():
    inc = new_incident(_req("a", contact="pii://contact/101"))
    merge_into(inc, _req("b", contact="pii://contact/102").model_copy(update={"is_reshare": True}), T0)
    assert inc.independent_sources == 1
    merge_into(inc, _req("c", contact="pii://contact/103"), T0)
    assert inc.independent_sources == 2


def test_report_evidence_marks_reshare():
    req = _req("b").model_copy(update={"is_reshare": True})
    inc = new_incident(_req("a"))
    [report, *_] = evidence_for_report(inc, req, FloodLayer([], "test"), T0)
    assert "chia sẻ lại, không tính là nguồn độc lập" in report.detail


# --- F10 GĐ1 US7 (T037): xác nhận của người tại chỗ là một nguồn trực tiếp, không phải xác minh (I2).
def test_on_site_confirmation_counts_direct_not_confirmed(center, operator):
    r = center.ingest(
        "Cứu với nước lên tới mái rồi, nhà ở thôn Mỹ Xuân xã Hòa Thịnh huyện Tây Hòa, có bà 85 tuổi nằm liệt",
        Channel.ZALO,
    )
    before = center.incident(r.incident_id)
    sources, state, c_before = before.independent_sources, before.state, before.credibility
    view = center.record_on_site(r.incident_id, "to_truong", "đã thấy nước tới mái, gọi 0900000188", operator)
    inc = center.incident(r.incident_id)
    assert inc.independent_sources == sources + 1
    assert [e.type for e in inc.evidence].count(EvidenceType.NGUOI_TAI_CHO) == 1
    assert verification_status(inc) == V.CHUA_XAC_MINH  # không đổi nhãn
    assert inc.state == state  # không chuyển trạng thái, không vào CONFIRMED
    assert not inc.has_successful_callback
    assert inc.credibility >= c_before
    assert any(e["type"] == "nguoi_tai_cho" for e in view["evidence"])  # nhãn xác minh trên view: PR #65
    entry = [e for e in center.ledger if e.action == "ON_SITE"][-1]
    assert entry.payload["who_role"] == "to_truong"
    assert "0900000188" not in entry.model_dump_json()
    # Cùng người tại chỗ xác nhận lần nữa: vẫn một nguồn
    center.record_on_site(r.incident_id, "to_truong", "nước vẫn lên", operator)
    assert center.incident(r.incident_id).independent_sources == sources + 1
    # Tin mới gộp vào sau đó không làm mất nguồn tại chỗ
    center.ingest("Nhà bà ngoại ở thôn Mỹ Xuân xã Hòa Thịnh nước tới mái, bà 85 tuổi liệt", Channel.SMS)
    assert center.incident(r.incident_id).independent_sources >= sources + 1
