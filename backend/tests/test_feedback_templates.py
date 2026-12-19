"""F16 T030: mẫu tin theo lần chuyển (``comms/feedback_templates.py``).

Mỗi mẫu điền đúng khe của nó; giờ đến chỉ có khi đội đã lên đường. Trên đường gửi thật của bộ báo tin, khe giờ đến đi
qua POL-009, nên trước ``EN_ROUTE`` tin bị chặn. Mọi mã phiếu là mã TỔNG HỢP.
"""

from __future__ import annotations

import pytest

from cuunan.comms.feedback_templates import render_feedback
from cuunan.comms.templates import APPROVED_TEMPLATES, FOOTER, TemplateError
from cuunan.domain.enums import Channel, IncidentState, SenderKind
from tests.test_center_flow import MSG_A

S = IncidentState
T1, T2 = "ABC234", "XYZ789"


def _render(template_id: str, **kwargs):
    return render_feedback(
        template_id, ticket=kwargs.pop("ticket", T1), channel=Channel.ZALO, contact_ref=None, **kwargs
    )


@pytest.mark.parametrize("template_id", ["DA_GIAO_DOI", "DA_XAC_MINH", "PHAN_CONG_LAI"])
def test_status_templates_fill_only_the_ticket(template_id):
    msg = _render(template_id)
    assert msg.template_id == template_id
    assert msg.body_vi.startswith(f"Mã {T1}:")
    assert msg.body_vi.endswith(FOOTER)
    body = msg.body_vi.removesuffix(FOOTER).replace(T1, "")
    assert not any(ch.isdigit() for ch in body)  # không số phút, không giờ đến (AC-F16-16 cho PHAN_CONG_LAI)
    with pytest.raises(TemplateError):
        _render(template_id, eta_minutes=10)
    with pytest.raises(TemplateError):
        _render(template_id, ticket_codes=(T1, T2))


def test_eta_template_says_estimate_and_needs_en_route():
    msg = _render("DOI_DANG_DEN_ETA", state=S.EN_ROUTE, eta_minutes=15)
    assert f"Mã {T1}:" in msg.body_vi
    assert "ước lượng còn 15 phút" in msg.body_vi
    for state in (S.TRIAGED, S.ASSIGNED, None):
        with pytest.raises(TemplateError):
            _render("DOI_DANG_DEN_ETA", state=state, eta_minutes=15)
    for eta in (0, -5, None, 2.5, True):
        with pytest.raises(TemplateError):
            _render("DOI_DANG_DEN_ETA", state=S.EN_ROUTE, eta_minutes=eta)


def test_choose_template_lists_two_distinct_valid_codes():
    msg = _render("CHON_MA", ticket_codes=(T1, T2))
    assert f"{T1}, {T2}" in msg.body_vi
    for codes in ((T1,), (T1, T1), (T2, "ABC235"), (T1, "ZZZZZ1")):
        with pytest.raises(TemplateError):
            _render("CHON_MA", ticket_codes=codes)


def test_unknown_template_and_malformed_ticket_are_refused():
    with pytest.raises(TemplateError):
        _render("KHONG_CO_MAU_NAY")
    with pytest.raises(TemplateError):
        _render("DA_GIAO_DOI", ticket="abc")


def test_eta_message_before_en_route_is_blocked_by_pol009(center, monkeypatch):
    """Bộ báo tin gắn khe giờ đến cho ``DOI_DANG_DEN_ETA``, nên POL-009 xét theo trạng thái thật của sự vụ."""
    monkeypatch.setitem(
        APPROVED_TEMPLATES, "DOI_DANG_DEN_ETA", ""
    )  # duyệt trong kiểm thử: chỉ còn POL-009 quyết
    r = center.ingest(MSG_A, Channel.ZALO, sender_kind=SenderKind.NAN_NHAN)
    assert center.incident(r.incident_id).state != S.EN_ROUTE
    msg = _render("DOI_DANG_DEN_ETA", ticket=r.ticket_code, state=S.EN_ROUTE, eta_minutes=12)
    before = len(list(center.ledger))
    assert center._authorize_feedback(msg) is False
    blocked = [e for e in list(center.ledger)[before:] if e.action == "POLICY:CHAN"]
    assert len(blocked) == 1
    assert "POL-009" in str(blocked[0].payload)
