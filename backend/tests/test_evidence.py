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
from datetime import datetime, timedelta

import pytest
from pydantic import ValidationError

from cuunan.config import Settings
from cuunan.domain.enums import CallbackResult, Channel, EvidenceType, Hazard, Priority, Vulnerable
from cuunan.domain.models import ILLUSTRATIVE_FLOOD_VI, EvidenceItem
from cuunan.fusion import callback_evidence, credibility, evidence_for_report, merge_into, new_incident
from cuunan.fusion.evidence import (
    VERIFICATION_LABEL_VI,
    W_HAZARD,
    VerificationStatus,
    count_independent_sources,
    count_sources,
    latest_informative_callback,
    refresh_zone_evidence,
    sync_rain_evidence,
    verification_status,
)
from cuunan.fusion.rain import RainCache
from cuunan.geo import FloodLayer
from cuunan.service import CommandCenter, PlanDecision
from cuunan.service.center import _evidence_of_report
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
    # F10 GĐ1: chỉ vị trí cấp tọa độ hoặc số nhà mới được tính (cấp xã: xem test_approximate_location_...)
    inc, req = _precise_inc()
    ev = evidence_for_report(inc, req, _layer(tmp_path, "copernicus_ems"), T0)
    [zone] = [e for e in ev if e.type == EvidenceType.VUNG_NGAP]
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


def test_team_report_counts_as_direct_source_not_confirmation(center, operator):
    """AC-F10-18, T037: cán bộ ghi báo cáo của đội ở hiện trường; thêm một nguồn trực tiếp, không xác minh."""
    r = center.ingest(
        "Cứu với nước lên tới mái rồi, nhà ở thôn Mỹ Xuân xã Hòa Thịnh, có bà 85 tuổi nằm liệt",
        Channel.ZALO,
    )
    before = center.incident(r.incident_id)
    sources, state = before.independent_sources, before.state
    center.record_on_site(r.incident_id, "doi_cuu_ho", "đội đã tới, thấy 2 người trên mái", operator)
    inc = center.incident(r.incident_id)
    assert [e.type for e in inc.evidence].count(EvidenceType.DOI_HIEN_TRUONG) == 1
    assert EvidenceType.NGUOI_TAI_CHO not in [e.type for e in inc.evidence]
    assert inc.independent_sources == sources + 1
    assert verification_status(inc) == V.CHUA_XAC_MINH
    assert inc.state == state
    assert not inc.has_successful_callback


def _on_the_roof(center):
    return center.ingest(
        "Cứu với nước lên tới mái rồi, nhà ở thôn Mỹ Xuân xã Hòa Thịnh, có bà 85 tuổi nằm liệt", Channel.ZALO
    ).incident_id


def test_one_team_is_one_source_whoever_writes_it_down(center, operator, commander):
    """AC-F10-18: hai cán bộ cùng nghe một đội báo về qua bộ đàm rồi mỗi người ghi một lần. Vẫn là một đội, một nguồn; tổ
    trưởng là người khác nên là nguồn thứ hai."""
    iid = _on_the_roof(center)
    sources = center.incident(iid).independent_sources
    center.record_on_site(iid, "doi_cuu_ho", "thấy hai người trên mái", operator)
    center.record_on_site(iid, "doi_cuu_ho", "đội nhắc lại", commander)
    assert center.incident(iid).independent_sources == sources + 1
    center.record_on_site(iid, "to_truong", "đúng nhà bà Tư", commander)
    assert center.incident(iid).independent_sources == sources + 2


def test_notes_of_the_desk_are_masked_in_the_evidence_book(center, operator):
    """AC-F12-11: số điện thoại cán bộ gõ trong ghi chú không hiện ở sổ bằng chứng (mọi người xem sự vụ đều thấy sổ)."""
    iid = _on_the_roof(center)
    center.record_on_site(iid, "to_truong", "nước tới mái, gọi 0900000188", operator)
    center.record_callback(iid, CallbackResult.CHUA_LIEN_LAC_DUOC, "không bắt máy, thử 0900000177", operator)
    shown = json.dumps(center.incident_detail(iid, operator.actor_id), ensure_ascii=False, default=str)
    assert "0900000188" not in shown
    assert "0900000177" not in shown
    details = [e.detail for e in center.incident(iid).evidence]
    assert any("nước tới mái" in d for d in details)  # phần còn lại của ghi chú giữ nguyên
    assert any("không bắt máy" in d for d in details)


def test_the_team_button_safe_is_a_field_report(center, operator, commander, team_lead):
    """T042: đội bấm "Đã đưa ra an toàn" trên thẻ (F15) là lời của người đã thấy tận nơi: một bằng chứng của đội, một nguồn
    trực tiếp, không phải lần xác minh. "Đã tới" chỉ nói đội đang ở đâu, chưa nói gì về người gặp nạn."""
    iid = _on_the_roof(center)
    sources = center.incident(iid).independent_sources
    plan = center.propose_dispatch()
    center.decide_plan(plan["plan_id"], PlanDecision(approve=[iid]), commander)
    team = center.incident(iid).assigned_team_id
    center.team_update(team, iid, "nhan", team_lead)
    center.team_update(team, iid, "da_toi", team_lead)
    assert EvidenceType.DOI_HIEN_TRUONG not in [e.type for e in center.incident(iid).evidence]
    before = center.incident(iid).credibility

    center.team_update(team, iid, "da_an_toan", team_lead, "2 người, gọi 0900000166 báo người nhà")

    inc = center.incident(iid)
    [report] = [e for e in inc.evidence if e.type == EvidenceType.DOI_HIEN_TRUONG]
    assert "an toàn" in report.detail
    assert "0900000166" not in report.detail
    assert inc.state.value == "RESOLVED"
    assert inc.independent_sources == sources + 1
    assert inc.credibility > before
    assert verification_status(inc) == V.CHUA_XAC_MINH
    assert not inc.has_successful_callback
    # cán bộ ghi lại lời của chính đội đó: vẫn một nguồn
    center.record_on_site(iid, "doi_cuu_ho", "đội báo xong việc", operator)
    assert center.incident(iid).independent_sources == sources + 1


def test_a_team_that_could_not_reach_the_place_confirms_nothing(center, commander, team_lead):
    """Đội không vào được thì chưa thấy ai: ghi chú có thể là "nhà không có ai". Không tự cộng nguồn, không tăng C; cán bộ
    đọc ghi chú rồi tự ghi báo cáo hiện trường nếu đúng."""
    iid = _on_the_roof(center)
    before = center.incident(iid)
    sources, c = before.independent_sources, before.credibility
    plan = center.propose_dispatch()
    center.decide_plan(plan["plan_id"], PlanDecision(approve=[iid]), commander)
    team = center.incident(iid).assigned_team_id
    center.team_update(team, iid, "nhan", team_lead)
    center.team_update(team, iid, "khong_tiep_can", team_lead, "tới nơi, nhà không có ai")
    inc = center.incident(iid)
    assert EvidenceType.DOI_HIEN_TRUONG not in [e.type for e in inc.evidence]
    assert (inc.independent_sources, inc.credibility) == (sources, c)


# --- F10 T026 (AC-F10-16, US6): lớp ngập quan trắc lưu sẵn có nguồn cấp, thời điểm ảnh, vùng phủ. Vai B viết thay Vai E.
OBS_RING = [[109.2, 12.8], [109.3, 12.8], [109.3, 12.95], [109.2, 12.95], [109.2, 12.8]]
INSIDE = (12.89, 109.25)  # trong đa giác OBS_RING
COVER_SMALL = [[109.0, 13.0], [109.1, 13.0], [109.1, 13.1], [109.0, 13.1], [109.0, 13.0]]  # không chứa INSIDE


def _observed_file(tmp_path, *, coverage=None, source_type="quan_trac", name="obs.geojson"):
    props = {
        "zone_id": "EMSR848-01",
        "source": "copernicus_ems_emsr848",
        "depth_class": "1_2m",
        "provider": "Copernicus EMS (EMSR848, sản phẩm 2098)",
        "captured_at": "2025-11-20T22:36:00+07:00",
        "attribution": "Chứa thông tin Copernicus Emergency Management Service",
    }
    if source_type is not None:
        props["source_type"] = source_type
    gj = {
        "type": "FeatureCollection",
        "depth_classes": {"1_2m": "1 đến 2 m"},
        "features": [
            {
                "type": "Feature",
                "properties": props,
                "geometry": {"type": "Polygon", "coordinates": [OBS_RING]},
            }
        ],
    }
    if coverage is not None:
        gj["coverage"] = {"type": "Polygon", "coordinates": [coverage]}
    p = tmp_path / name
    p.write_text(json.dumps(gj, ensure_ascii=False), encoding="utf-8")
    return p


def _precise_inc(resolution=None):
    from cuunan.domain.enums import LocationResolution

    inc = _inc([Hazard.KHAC], [Vulnerable.NGUOI_GIA])
    req = inc.requests[0]
    loc = req.location.model_copy(
        update={"lat": INSIDE[0], "lon": INSIDE[1], "resolution": resolution or LocationResolution.TOA_DO}
    )
    req = req.model_copy(update={"location": loc})
    return inc.model_copy(update={"requests": [req], "location": loc}), req


def test_observed_flood_layer_evidence_names_cached_source(tmp_path):
    layer = FloodLayer.load(_observed_file(tmp_path, coverage=OBS_RING))
    inc, req = _precise_inc()
    ev = evidence_for_report(inc, req, layer, T0)
    [zone] = [e for e in ev if e.type == EvidenceType.VUNG_NGAP]
    assert zone.illustrative is False
    assert "bản lưu" in zone.source
    assert "Copernicus EMS" in zone.source
    assert "20/11/2025 22:36" in zone.source  # thời điểm ảnh, không phải thời điểm nạp
    path = _observed_file(tmp_path, coverage=OBS_RING, name="utc.geojson")
    text = path.read_text(encoding="utf-8").replace("2025-11-20T22:36:00+07:00", "2025-11-20T15:36:00+00:00")
    path.write_text(text, encoding="utf-8")
    [zone] = [
        e
        for e in evidence_for_report(inc, req, FloodLayer.load(path), T0)
        if e.type == EvidenceType.VUNG_NGAP
    ]
    assert "20/11/2025 22:36" in zone.source  # tệp ghi giờ UTC, người trực vẫn đọc giờ Việt Nam
    assert "Copernicus Emergency Management Service" in zone.detail  # câu ghi công
    assert zone.weight == pytest.approx(W_HAZARD)
    _, parts = credibility(inc.model_copy(update={"evidence": ev}))
    assert parts["khop_hiem_hoa"] == 1.0


def test_outside_layer_coverage_no_flood_evidence(tmp_path):
    layer = FloodLayer.load(_observed_file(tmp_path, coverage=COVER_SMALL))
    inc, req = _precise_inc()
    ev = evidence_for_report(inc, req, layer, T0)
    assert [e for e in ev if e.type == EvidenceType.VUNG_NGAP] == []  # ngoài vùng phủ: không kết luận gì
    assert {e.type for e in ev} <= {EvidenceType.BAO_CAO_DOC_LAP, EvidenceType.NHAT_QUAN_NOI_TAI}
    assert not any("không ngập" in e.detail for e in ev)  # không có bằng chứng phủ định
    assert layer.zone_at(*INSIDE) is None


@pytest.mark.parametrize("resolution", ["xa", "thon_to"])
def test_approximate_location_zone_evidence_recorded_not_counted(tmp_path, resolution):
    from cuunan.domain.enums import LocationResolution

    layer = FloodLayer.load(_observed_file(tmp_path))
    inc, req = _precise_inc(LocationResolution(resolution))
    ev = evidence_for_report(inc, req, layer, T0)
    [zone] = [e for e in ev if e.type == EvidenceType.VUNG_NGAP]
    assert "theo vị trí gần đúng" in zone.detail
    assert zone.weight == 0.0
    _, parts = credibility(inc.model_copy(update={"evidence": ev}))
    assert parts["khop_hiem_hoa"] == 0.0  # chặn tự xác nhận bằng tâm xã


@pytest.mark.parametrize(
    ("resolution", "radius", "counted"),
    [
        ("so_nha", 7119.0, False),  # "số nhà 12 xã Hòa Thịnh": tọa độ là tâm xã
        ("so_nha", 30.0, True),  # số nhà lấy từ sổ hộ hay dịch vụ địa chỉ: tọa độ thật của căn nhà
        ("toa_do", 3000.0, False),  # vị trí điện thoại báo sai tới 3 km
        ("toa_do", 50.0, True),
    ],
)
def test_flood_evidence_counts_only_a_known_point(tmp_path, resolution, radius, counted):
    """AC-F08-17, AC-F08-18: điểm có được tính hay không theo bán kính, không theo nhãn độ phân giải."""
    from cuunan.domain.enums import LocationResolution

    layer = FloodLayer.load(_observed_file(tmp_path))
    inc, req = _precise_inc(LocationResolution(resolution))
    loc = req.location.model_copy(update={"uncertainty_m": radius})
    req = req.model_copy(update={"location": loc})
    inc = inc.model_copy(update={"requests": [req], "location": loc})
    [zone] = [e for e in evidence_for_report(inc, req, layer, T0) if e.type == EvidenceType.VUNG_NGAP]
    assert zone.weight == pytest.approx(W_HAZARD if counted else 0.0)
    assert ("theo vị trí gần đúng" in zone.detail) is not counted
    assert refresh_zone_evidence(inc, layer, T0, "vị trí ghim")
    [again] = [e for e in inc.evidence if e.type == EvidenceType.VUNG_NGAP]
    assert again.weight == zone.weight


def test_flood_layer_reads_provider_time_coverage_and_kind(tmp_path):
    layer = FloodLayer.load(_observed_file(tmp_path, coverage=OBS_RING))
    [z] = layer.zones
    assert (z.source_type, z.provider) == ("quan_trac", "Copernicus EMS (EMSR848, sản phẩm 2098)")
    assert z.captured_at is not None
    assert z.captured_at.isoformat() == "2025-11-20T22:36:00+07:00"
    assert layer.coverage
    assert layer.kind == "quan_trac"
    assert FloodLayer.load(tmp_path / "khong-co.geojson").kind == "khong_co"
    assert _layer(tmp_path, "minh_hoa_tong_hop").kind == "minh_hoa"


def test_declared_non_observed_source_type_is_never_counted(tmp_path):
    layer = FloodLayer.load(_observed_file(tmp_path, source_type="tong_hop"))
    inc, req = _precise_inc()
    [zone] = [e for e in evidence_for_report(inc, req, layer, T0) if e.type == EvidenceType.VUNG_NGAP]
    assert zone.illustrative is True
    assert zone.weight == 0.0


def test_settings_choose_the_flood_layer_and_health_reports_its_kind(settings, tmp_path, monkeypatch):
    from fastapi.testclient import TestClient

    from cuunan.api import main as api
    from cuunan.service import CommandCenter

    path = _observed_file(tmp_path, coverage=OBS_RING, name="lop-quan-trac.geojson")
    s = settings.model_copy(update={"flood_layer_file": path})
    assert CommandCenter(s).flood.kind == "quan_trac"
    monkeypatch.setattr(api, "get_settings", lambda: s)
    with TestClient(api.app) as client:
        health = client.get("/health").json()
        assert health["flood_layer_kind"] == "quan_trac"
        assert health["flood_layer"].startswith("lop-quan-trac.geojson")
        served = client.get("/api/reference/flood-zones").json()
        assert served["features"][0]["properties"]["zone_id"] == "EMSR848-01"  # bản đồ vẽ đúng lớp đang dùng


def test_default_layer_is_the_illustrative_one(center):
    assert center.flood.kind == "minh_hoa"


def test_synthetic_flood_zone_labelled_and_not_counted(center):
    """AC-F10-05: tin không dấu rơi vào vùng ngập tổng hợp của conftest (Z-TEST-1): bằng chứng vùng ngập có nhãn
    minh họa bằng tiếng Việt, không tính vào C, thành phần khớp hiểm họa bằng 0."""
    r = center.ingest("nuoc len toi mai roi, nha o thon My Xuan, Hoa Thinh, Tay Hoa co 3 nguoi", Channel.ZALO)
    inc = center.incident(r.incident_id)
    [zone] = [e for e in inc.evidence if e.type == EvidenceType.VUNG_NGAP]
    assert zone.illustrative
    assert "minh họa" in zone.source
    assert "dữ liệu tổng hợp" in zone.source
    assert zone.weight == 0
    assert credibility(inc)[1]["khop_hiem_hoa"] == 0.0


# --- F10 US6, T027 và T033 (AC-F10-15): bằng chứng mưa từ bản lưu. Số mưa trong tệp thử là số dựng.


def _rain_data(*windows, commune="22276", **over):
    """``windows``: (lệch giờ bắt đầu so với T0, mm); mỗi khoảng 6 giờ."""
    rows = [
        {
            "start": (T0 + timedelta(hours=h)).isoformat(),
            "end": (T0 + timedelta(hours=h + 6)).isoformat(),
            "mm": mm,
        }
        for h, mm in windows
    ]
    return {
        "provider": "nguồn thử",
        "licence": "giấy phép thử",
        "attribution": "ghi công thử",
        "cached_at": "2026-12-24T01:00:00+07:00",
        "synthetic": False,
        "communes": {commune: rows},
        **over,
    }


def _rain(tmp_path, data) -> RainCache:
    path = tmp_path / "mua.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    return RainCache.load(path, threshold_mm=50)


def _synced(rain, *reports):
    inc = new_incident(reports[0])
    inc.requests = list(reports)
    sync_rain_evidence(inc, rain, T0)
    return inc


def _mua(inc):
    return [e for e in inc.evidence if e.type == EvidenceType.MUA]


def test_cached_rain_evidence(tmp_path):
    inc = _synced(_rain(tmp_path, _rain_data((-2, 120))), _req("r1"))
    [ev] = _mua(inc)
    assert ev.weight > 0
    assert "bản lưu mưa" in ev.source
    assert "24/12/2026" in ev.source
    assert "120 mm" in ev.detail
    assert "ghi công thử" in ev.detail
    assert "giấy phép thử" in ev.detail
    assert credibility(inc)[1]["khop_hiem_hoa"] == 1.0


@pytest.mark.parametrize(
    "data",
    [_rain_data((-2, 50)), _rain_data((1, 120)), _rain_data((-2, 120), commune="99999")],
    ids=["khong_vuot_nguong", "ngoai_khung_gio", "xa_khac"],
)
def test_no_rain_evidence_without_a_covering_reading_over_threshold(tmp_path, data):
    inc = _synced(_rain(tmp_path, data), _req("r1"))
    assert _mua(inc) == []
    assert credibility(inc)[1]["khop_hiem_hoa"] == 0.0


def test_rain_evidence_follows_the_incident_commune(tmp_path):
    rain = _rain(tmp_path, _rain_data((-2, 120)))
    inc = _synced(rain, _req("r1"))
    inc.location = inc.location.model_copy(update={"commune_code": "99999"})
    sync_rain_evidence(inc, rain, T0)
    [old] = _mua(inc)
    assert old.active is False
    assert old.weight == 0.0

    inc.location = inc.location.model_copy(update={"commune_code": "22276"})
    sync_rain_evidence(inc, rain, T0)
    sync_rain_evidence(inc, rain, T0)  # gọi lại không nhân đôi
    assert [e.active for e in _mua(inc)] == [False, True]


def test_rain_line_reads_in_vietnamese_with_the_commune_name(tmp_path):
    """Người trực đọc "58,8 mm ở xã Hòa Thịnh", không phải dấu chấm thập phân và mã xã."""
    rain = _rain(tmp_path, _rain_data((-2, 58.8)))
    inc = new_incident(_req("r1"))
    inc.location = inc.location.model_copy(update={"commune_code": "22276", "commune_name": "Xã Hòa Thịnh"})
    sync_rain_evidence(inc, rain, T0)
    [ev] = _mua(inc)
    assert ev.detail.startswith("Mưa 58,8 mm ở xã Hòa Thịnh từ ")
    assert "22276" not in ev.detail + ev.source

    inc.location = inc.location.model_copy(update={"commune_name": None})
    inc.evidence = []
    sync_rain_evidence(inc, rain, T0)
    assert "ở xã 22276 " in _mua(inc)[0].detail  # chưa có tên thì vẫn nói được là xã nào


def test_rain_counts_from_any_report_and_drops_when_that_report_leaves(tmp_path):
    rain = _rain(tmp_path, _rain_data((6, 90)))  # tin đầu lúc trời chưa mưa, tin sau mới mưa
    dry, wet = _req("r1"), _req("r2", at=T0 + timedelta(hours=8))
    inc = _synced(rain, dry, wet)
    assert [e.active for e in _mua(inc)] == [True]

    inc.requests = [dry]  # tin trong giờ mưa được tách đi
    sync_rain_evidence(inc, rain, T0)
    assert [e.active for e in _mua(inc)] == [False]


def test_synthetic_rain_is_shown_but_never_counted(tmp_path):
    data = _rain_data((-2, 120))
    del data["synthetic"]  # quên ghi thì coi là số dựng
    inc = _synced(_rain(tmp_path, data), _req("r1"))
    [ev] = _mua(inc)
    assert ev.illustrative
    assert ev.weight == 0.0
    assert "minh họa" in ev.detail
    assert credibility(inc)[1]["khop_hiem_hoa"] == 0.0


def test_rain_hours_are_shown_in_vietnam_time(tmp_path):
    data = _rain_data()
    data["communes"]["22276"] = [
        {"start": "2025-11-20T00:00:00+00:00", "end": "2025-11-20T06:00:00+00:00", "mm": 120}
    ]
    at = datetime.fromisoformat("2025-11-20T09:00:00+07:00")
    inc = _synced(_rain(tmp_path, data), _req("r1", at=at))
    assert "07:00 20/11 đến 13:00 20/11" in _mua(inc)[0].detail


def test_rain_window_must_be_six_hours(tmp_path):
    data = _rain_data()
    data["communes"]["22276"] = [
        {"start": "2025-11-20T00:00:00+07:00", "end": "2025-11-21T00:00:00+07:00", "mm": 60}
    ]
    with pytest.raises(ValueError, match="6 giờ"):
        _rain(tmp_path, data)


def test_blank_rainfall_setting_means_no_file(monkeypatch):
    monkeypatch.setenv("CUUNAN_RAINFALL_FILE", "")
    assert Settings(_env_file=None).rainfall_file is None


def test_center_keeps_rain_evidence_right_through_intake_and_pin(settings, clock, tmp_path):
    text = "Cứu nhà tôi ở thôn Mỹ Xuân xã Hòa Thịnh, nước tới mái, 3 người"
    plain = CommandCenter(settings, use_configured_client=False, clock=clock)
    commune = plain.incident(plain.ingest(text, Channel.ZALO).incident_id).location.commune_code
    hours = (clock() - T0).total_seconds() // 3600
    path = tmp_path / "mua.json"
    path.write_text(json.dumps(_rain_data((hours - 3, 130), commune=commune)), encoding="utf-8")
    wet = CommandCenter(
        settings.model_copy(update={"rainfall_file": path}), use_configured_client=False, clock=clock
    )
    incident_id = wet.ingest(text, Channel.ZALO).incident_id
    assert [e.active for e in _mua(wet.incident(incident_id))] == [True]
    wet.ingest(text + " nhanh lên", Channel.ZALO)
    assert sum(e.active for i in wet._open_incidents() for e in _mua(i)) == len(wet._open_incidents())


# --- F38 T022, issue #210 (chủ F10 chọn A, 24/12/2026): sổ hộ của xã không phải người báo tin


def _register_req(rid="kiem-tra-1"):
    req = _req(rid, lat=12.89, lon=109.25)
    loc = req.location.model_copy(update={"raw_text": "Hộ H-0001, thôn Thử (theo sổ hộ)"})
    return req.model_copy(update={"channel": Channel.RA_SOAT, "location": loc})


def test_household_review_evidence_is_not_an_independent_report():
    req = _register_req()
    inc = new_incident(req)
    inc.evidence = evidence_for_report(inc, req, FloodLayer([], "rong"), T0)
    types = [e.type for e in inc.evidence]
    assert EvidenceType.BAO_CAO_DOC_LAP not in types
    [ev] = [e for e in inc.evidence if e.type == EvidenceType.HO_SO_HO]
    assert "Hộ H-0001" in ev.detail
    assert "thôn Thử" not in ev.detail  # chỉ mã hộ, không chép phần còn lại của sổ
    assert ev.weight == 0.0
    assert count_sources(inc) == 0
    assert count_independent_sources([req]) == 0
    assert _evidence_of_report(ev, req.report_id)  # tách tin thì bằng chứng đi theo tin


def test_area_survey_evidence_does_not_claim_the_household_register():
    req = _register_req("khao-sat-1")
    loc = req.location.model_copy(update={"raw_text": "Ô lưới g200:1:2 (khảo sát vùng im lặng)"})
    req = req.model_copy(update={"location": loc})
    inc = new_incident(req)
    [ev] = [
        e
        for e in evidence_for_report(inc, req, FloodLayer([], "rong"), T0)
        if e.type == EvidenceType.HO_SO_HO
    ]
    assert "Ô lưới g200:1:2" in ev.detail
    assert "sổ hộ" not in ev.detail
    assert "sổ hộ" not in ev.source


def test_register_entry_adds_no_source_to_a_citizen_report():
    citizen = _req("r1", contact="so-a")
    assert count_independent_sources([_register_req(), citizen]) == 1
