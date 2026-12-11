"""F17 T003 (data-model.md mục 1–3): hợp đồng SitRep, CAPAlert, ReportApproval và dấu vết nội dung.

Dấu vết là SHA-256 của JSON chuẩn hóa mọi trường của SitRep đứng trước ``fingerprint`` trong bảng data-model mục 2. Trạng
thái duyệt nằm ngoài dấu vết, nên duyệt một bản không làm đổi dấu vết của bản đó.
"""

from __future__ import annotations

from datetime import timedelta

import pytest
from pydantic import ValidationError

from cuunan.domain.models import MODEL_TEXT_LABEL
from cuunan.reports import sitrep_numbers
from tests.conftest import T0
from tests.report_data import twelve_p1_store

CAP_XML = '<?xml version="1.0" encoding="UTF-8"?>\n<alert xmlns="urn:oasis:names:tc:emergency:cap:1.2" />'


def _cap(**kw):
    from cuunan.domain.models import CAPAlert

    base = {
        "identifier": "cuunan-20251119T214000",
        "sender": "ban-truc.dien-tap",
        "sent": T0,
        "status": "Exercise",
        "msg_type": "Alert",
        "references": [],
        "area_count": 3,
        "xml": CAP_XML,
    }
    return CAPAlert(**{**base, **kw})


def _fields(**kw) -> dict:
    from cuunan.domain.models import SitRepNumbers

    incs, teams = twelve_p1_store()
    base = {
        "report_id": "rp-1",
        "created_at": T0,
        "created_by": "truc-b",
        "numbers": SitRepNumbers.model_validate(sitrep_numbers(incs, teams, T0)),
        "text_vi": "BÁO CÁO NHANH",
        "text_source": "mau",
        "template_id": "mau-doi-2026-12",
        "mode": "OFFLINE",
        "scenario_source": None,
        "ledger_anchor": {"seq": 4, "hash": "a" * 64},
        "anchor_taken_at": T0,
        "cap": _cap(),
    }
    return {**base, **kw}


def _build(**kw):
    from cuunan.domain.models import SitRep

    return SitRep.build(**_fields(**kw))


def test_fingerprint_stable():
    a, b = _build(), _build()
    assert a.fingerprint == b.fingerprint
    assert len(a.fingerprint) == 64
    assert a.status == "nhap"
    assert a.approval is None
    # thứ tự khóa trong các bảng đếm không làm đổi dấu vết (JSON chuẩn hóa)
    numbers = a.numbers.model_copy(update={"by_state": dict(reversed(list(a.numbers.by_state.items())))})
    assert _build(numbers=numbers).fingerprint == a.fingerprint


def test_fingerprint_changes_with_numbers():
    a = _build()
    changed = a.numbers.model_copy(update={"p1_unassigned": a.numbers.p1_unassigned + 1})
    assert _build(numbers=changed).fingerprint != a.fingerprint
    assert _build(text_vi="BÁO CÁO NHANH (sửa)").fingerprint != a.fingerprint
    assert _build(cap=_cap(area_count=4)).fingerprint != a.fingerprint


def test_fingerprint_must_match_content():
    from cuunan.domain.models import SitRep

    good = _build()
    with pytest.raises(ValidationError, match="dấu vết"):
        SitRep(**{**_fields(text_vi="khác"), "fingerprint": good.fingerprint})


def test_sitrep_is_immutable_and_approval_matches():
    from cuunan.domain.models import ReportApproval, SitRep

    draft = _build()
    with pytest.raises(ValidationError):
        draft.text_vi = "sửa sau khi tạo"  # type: ignore[misc]
    approval = ReportApproval(
        approval_id="ap-1",
        report_id=draft.report_id,
        fingerprint=draft.fingerprint,
        approver_id="chi-huy-a",
        approved_at=T0 + timedelta(minutes=2),
    )
    approved = draft.approve(approval)
    assert approved.status == "da_duyet"
    assert approved.fingerprint == draft.fingerprint
    SitRep.model_validate(approved.model_dump())  # bản đã duyệt vẫn qua hợp đồng
    wrong = approval.model_copy(update={"fingerprint": "b" * 64})
    with pytest.raises(ValueError, match="dấu vết"):
        draft.approve(wrong)
    with pytest.raises(ValidationError, match="approval"):
        SitRep(**{**draft.model_dump(), "status": "da_duyet", "approval": None})


@pytest.mark.parametrize(
    ("changes", "message"),
    [
        ({"sender": "cuunan@example.com"}, "mẫu"),
        ({"sender": "ban-truc.test"}, "mẫu"),
        ({"identifier": "cuunan 2025"}, "identifier"),
        ({"identifier": "cuunan,2025"}, "identifier"),
        ({"msg_type": "Update", "references": []}, "references"),
        (
            {"msg_type": "Alert", "references": ["ban-truc.dien-tap,cuunan-1,2025-11-19T21:00:00+07:00"]},
            "references",
        ),
        ({"msg_type": "Update", "references": ["thieu-phan"]}, "references"),
        ({"sent": T0.replace(tzinfo=None)}, "timezone"),
    ],
)
def test_cap_alert_rules(changes, message):
    with pytest.raises(ValidationError, match=message):
        _cap(**changes)


def test_cap_update_with_reference_ok():
    cap = _cap(
        msg_type="Update", references=["ban-truc.dien-tap,cuunan-20251119T213000,2025-11-19T21:30:00+07:00"]
    )
    assert cap.msg_type == "Update"


def test_model_text_needs_numbers_from_the_table():
    """R7: văn do mô hình viết chỉ được nhận khi mọi số trong văn có trong bảng số (hoặc giờ của báo cáo)."""
    label = f"{MODEL_TEXT_LABEL} (m)."
    ok = _build(text_vi=f"Hiện có 12 sự vụ P1, 3 chưa có đội.\n{label}", text_source="mo_hinh")
    assert ok.text_source == "mo_hinh"
    with pytest.raises(ValidationError, match="số không có trong bảng số"):
        _build(text_vi=f"Hiện có 13 sự vụ P1.\n{label}", text_source="mo_hinh")
    _build(text_vi="Hiện có 13 sự vụ P1.", text_source="mau")  # văn mẫu do mã điền, không qua bộ kiểm này


def test_model_text_must_carry_the_label():
    """T026: văn do mô hình viết phải có nhãn; phần được kiểm là phần giữa dòng trống đầu và dòng nhãn cuối."""
    with pytest.raises(ValidationError, match="phải mang nhãn"):
        _build(text_vi="Hiện có 12 sự vụ P1.", text_source="mo_hinh")
    # Phần đầu và chân do hệ thống ghi (giờ, neo #seq) không bị bộ kiểm số tính
    text = f"BÁO CÁO\nThời điểm: 2026-11-19T07:41:37+07:00\n\n1. Có 12 sự vụ P1.\n2. 3 chưa có đội.\n\n{MODEL_TEXT_LABEL} (m).\nNeo nhật ký: #4471"
    assert _build(text_vi=text, text_source="mo_hinh").text_source == "mo_hinh"


@pytest.mark.parametrize(
    ("body", "stray"),
    [
        ("1. Có 12 sự vụ P1.\n2. 3 chưa có đội.", []),  # số thứ tự đúng dãy không phải số liệu
        ("1. Có 12 sự vụ P1.\n999. người mắc kẹt.", [999]),  # sai dãy thì vẫn là số
        ("Có 12 sự vụ, khoảng 1.500 người.", [1500]),  # dấu chấm ngăn nghìn
    ],
)
def test_model_text_numbers(body, stray):
    from cuunan.domain.models import model_text_numbers

    assert sorted(set(model_text_numbers(body)) - {12, 3}) == stray


def test_anchor_needs_time():
    with pytest.raises(ValidationError, match="anchor_taken_at"):
        _build(anchor_taken_at=None)
    _build(ledger_anchor=None, anchor_taken_at=None)  # nhật ký rỗng: không có neo
