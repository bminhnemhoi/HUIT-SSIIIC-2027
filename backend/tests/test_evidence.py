"""F10: nhãn xác minh theo lần gọi lại có thông tin gần nhất, và đếm nguồn độc lập không tính tin chia sẻ lại.

Tên kiểm thử theo specs/010-evidence-credibility/tasks.md (T002, T015, T019 của Vai E) để Vai E duyệt lại thay vì viết
mới. Dữ liệu tổng hợp; số điện thoại dạng 0900000xxx.
"""

from datetime import timedelta

import pytest

from cuunan.domain.enums import CallbackResult, Channel, EvidenceType, Priority
from cuunan.domain.models import EvidenceItem
from cuunan.fusion import callback_evidence, credibility, merge_into, new_incident
from cuunan.fusion.evidence import (
    VERIFICATION_LABEL_VI,
    VerificationStatus,
    count_independent_sources,
    evidence_for_report,
    latest_informative_callback,
    verification_status,
)
from tests.conftest import T0
from tests.test_dedup import _req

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
    from cuunan.geo import FloodLayer

    [report, *_] = evidence_for_report(inc, req, FloodLayer([], "test"), T0)
    assert "chia sẻ lại, không tính là nguồn độc lập" in report.detail
