"""F16 US5 (T035, AC-F16-18): bản SMS của mọi mẫu tin gửi người dân; US7 (T049, AC-F16-23): bộ mẫu có phiên bản và
người duyệt.

Điền khe dài nhất đã khai báo (mã phiếu 6 ký tự, giờ đến 3 chữ số, tối đa ``MAX_CHOICE_CODES`` mã phiếu ở tin hỏi chọn
mã): bản SMS chỉ có ký tự ASCII in được, dài tối đa 160 ký tự, vẫn có mã phiếu và "112".
"""

from __future__ import annotations

from datetime import date

import pytest

from cuunan.comms.feedback_templates import MAX_CHOICE_CODES, render_feedback
from cuunan.comms.templates import (
    CATALOGUE,
    CATALOGUE_PATH,
    SMS_MAX,
    TemplateError,
    load_catalogue,
    render,
    sms_text,
)
from cuunan.domain.enums import Channel, IncidentState, SenderKind
from cuunan.service import PlanDecision
from tests.test_center_flow import MSG_A

TICKET = "WWWWWW"  # 6 ký tự, chữ rộng nhất của bảng mã phiếu
OTHERS = ("XXXXXX", "YYYYYY", "ZZZZZZ", "VVVVVV", "UUUUUU", "TTTTTT")


def _all_messages():
    for tid, tpl in CATALOGUE.items():
        if tpl.slots == ("ticket",):
            yield render(tid, ticket=TICKET, channel=Channel.SMS, contact_ref="ref-1")
    yield render_feedback(
        "DOI_DANG_DEN_ETA",
        ticket=TICKET,
        channel=Channel.SMS,
        contact_ref="ref-1",
        state=IncidentState.EN_ROUTE,
        eta_minutes=999,
    )
    codes = (TICKET, *OTHERS[: MAX_CHOICE_CODES - 1])
    yield render_feedback(
        "CHON_MA", ticket=TICKET, channel=Channel.SMS, contact_ref="ref-1", ticket_codes=codes
    )


def test_every_template_sms_fits_160_ascii():
    seen = set()
    for msg in _all_messages():
        sms = sms_text(msg)
        seen.add(msg.template_id)
        assert len(sms) <= SMS_MAX == 160, (msg.template_id, len(sms), sms)
        assert sms.isascii(), (msg.template_id, sms)
        assert sms.isprintable(), (msg.template_id, sms)
        assert TICKET in sms, msg.template_id
        assert "112" in sms, msg.template_id
        assert "Tin tu dong" in sms, msg.template_id
    assert seen == set(CATALOGUE)


def test_sms_is_the_approved_sentence_without_diacritics():
    msg = render("DOI_DANG_DEN", ticket=TICKET, channel=Channel.SMS, contact_ref=None)
    assert sms_text(msg) == (
        f"Ma {TICKET}: doi cuu ho dang tren duong toi. Neu tinh hinh thay doi, nhan lai ngay. "
        "Tin tu dong. Khan cap goi 112."
    )


def test_choice_message_lists_at_most_the_codes_that_fit():
    codes = (TICKET, *OTHERS[:MAX_CHOICE_CODES])
    with pytest.raises(TemplateError):
        render_feedback(
            "CHON_MA", ticket=TICKET, channel=Channel.SMS, contact_ref="ref-1", ticket_codes=codes
        )


# --- US7: bộ mẫu có phiên bản và người duyệt (T049, T051, AC-F16-23) ------------------------------------------------

LIVE = {
    "TIEP_NHAN",
    "HOI_VI_TRI",
    "DA_GIAO_DOI",
    "DOI_DANG_DEN",
    "DOI_DANG_DEN_ETA",
    "DA_XAC_MINH",
    "PHAN_CONG_LAI",
    "CON_NGUY_HIEM",
    "XAC_NHAN_AN_TOAN",
    "CHON_MA",
}


# F05 T032: Vai A duyệt câu chữ ngày 24/12/2026
UNREAD = {
    "XIN_NHAN_CHU": (
        "Mã {ticket}: hệ thống chưa nghe được tin thoại. Vui lòng nhắn chữ: thôn/xóm, tên xã và số người cần giúp."
    ),
    "KHONG_DOC_DUOC": (
        "Mã {ticket}: hệ thống không đọc được tin của bạn. Nhờ người bên cạnh nhắn giúp: thôn/xóm, tên xã và số người "
        "cần giúp."
    ),
}
# F28 T073: Vai A duyệt câu chữ ngày 23/12/2026 (bản 2, không hứa gọi lại qua số vì form web không bắt buộc số)
COMPLAINT_ACK = {"PHAN_ANH_DA_NHAN"}


def test_catalogue_file_holds_every_template_with_an_approver():
    """Câu chữ là dữ liệu: mười mẫu đang chạy, hai mẫu US6, mẫu xác nhận phản ánh (F28 T073) và hai mẫu cho tin chưa nghe,
    chưa đọc được (F05 T032); mỗi mẫu có phiên bản, người duyệt và ngày duyệt."""
    catalogue = load_catalogue(CATALOGUE_PATH)
    assert (
        set(catalogue) == set(CATALOGUE) == LIVE | {"HUONG_DAN_CHO", "HOI_PIN"} | COMPLAINT_ACK | set(UNREAD)
    )
    for tpl in catalogue.values():
        assert tpl.version >= 1
        assert tpl.approved_by == "vai_a"
        assert tpl.approved_on is not None
    assert catalogue["DOI_DANG_DEN_ETA"].allowed_states == (IncidentState.EN_ROUTE,)


def test_complaint_ack_carries_the_wording_vai_a_approved():
    """F28 T073: câu Vai A duyệt ngày 23/12/2026. Đổi câu thì tăng ``version`` và để trống người duyệt (đầu tệp mẫu)."""
    tpl = load_catalogue(CATALOGUE_PATH)["PHAN_ANH_DA_NHAN"]
    assert (tpl.version, tpl.approved_by, tpl.approved_on) == (2, "vai_a", date(2026, 12, 23))
    assert tpl.body_vi == (
        "Đã nhận phản ánh về dữ liệu cá nhân, mã {ticket}. Ban Chỉ huy xã sẽ trả lời trong 2 ngày làm việc. "
        "Giữ mã này khi liên hệ lại."
    )
    assert tpl.sms.startswith(
        "Da nhan phan anh ve du lieu ca nhan, ma {ticket}. Ban Chi huy xa se tra loi trong 2 ngay lam viec. "
        "Giu ma nay khi lien he lai."
    )
    assert "qua so" not in tpl.sms


def test_unread_templates_carry_the_wording_vai_a_approved():
    """F05 T032: hai câu Vai A duyệt nguyên văn ngày 24/12/2026. Đổi câu thì tăng ``version`` và để trống người duyệt."""
    catalogue = load_catalogue(CATALOGUE_PATH)
    for name, wording in UNREAD.items():
        tpl = catalogue[name]
        assert (tpl.version, tpl.approved_by, tpl.approved_on) == (1, "vai_a", date(2026, 12, 24))
        assert tpl.body_vi == wording
        assert (tpl.slots, tpl.allowed_states) == (("ticket",), ())


GOOD = """
[[mau]]
id = "THU"
version = 1
body_vi = "Mã {ticket}: câu thử."
sms = "Ma {ticket}: cau thu. Tin tu dong. Khan cap goi 112."
slots = ["ticket"]
allowed_states = []
approved_by = "vai_a"
approved_on = 2026-12-19
"""


@pytest.mark.parametrize(
    ("old", "new"),
    [
        ('sms = "Ma {ticket}: cau thu.', 'sms = "Ma {ticket}: cau khac.'),  # bản SMS khác câu đã duyệt
        ('slots = ["ticket"]', 'slots = ["ticket", "eta"]'),  # khe khai mà câu không có
        (
            'slots = ["ticket"]',
            'slots = ["ticket", "codes"]',
        ),  # khe khai mà câu không có, không dính luật giờ đến
        ('body_vi = "Mã {ticket}: câu thử."', 'body_vi = "Mã {ticket}: câu {la}."'),  # khe lạ
        ("approved_on = 2026-12-19", ""),  # có người duyệt mà thiếu ngày
        ("version = 1", "version = 0"),
        ('id = "THU"', 'id = "thu"'),
        ("câu thử.", "câu thử " + "rất dài " * 20 + "."),  # bản SMS quá 160 ký tự
    ],
)
def test_loader_rejects_a_bad_template(tmp_path, old, new):
    bad = GOOD.replace(old, new)
    assert bad != GOOD
    if old.startswith("câu"):
        bad = bad.replace("cau thu.", "cau thu " + "rat dai " * 20 + ".")
    path = tmp_path / "mau.toml"
    path.write_text(GOOD.replace("THU", "OK") + bad, encoding="utf-8")
    with pytest.raises(ValueError):
        load_catalogue(path)


def test_loader_rejects_eta_outside_en_route_and_duplicate_ids(tmp_path):
    eta = GOOD.replace("{ticket}: câu thử.", "{ticket}: còn {eta} phút.").replace(
        "{ticket}: cau thu.", "{ticket}: con {eta} phut."
    )
    eta = eta.replace('slots = ["ticket"]', 'slots = ["ticket", "eta"]')
    path = tmp_path / "mau.toml"
    path.write_text(eta.replace("allowed_states = []", 'allowed_states = ["ASSIGNED"]'), encoding="utf-8")
    with pytest.raises(ValueError):
        load_catalogue(path)
    path.write_text(eta.replace("allowed_states = []", 'allowed_states = ["EN_ROUTE"]'), encoding="utf-8")
    assert load_catalogue(path)["THU"].slots == ("ticket", "eta")
    path.write_text(GOOD + GOOD, encoding="utf-8")
    with pytest.raises(TemplateError):
        load_catalogue(path)


def _en_route(center, commander, team_lead) -> str:
    r = center.ingest(MSG_A, Channel.ZALO, sender_kind=SenderKind.NAN_NHAN)
    plan = center.propose_dispatch()
    center.decide_plan(plan["plan_id"], PlanDecision(approve=[r.incident_id]), commander)
    center.team_update(center.incident(r.incident_id).assigned_team_id, r.incident_id, "nhan", team_lead)
    return r.incident_id


def test_unapproved_template_needs_human(center, commander, team_lead, monkeypatch):
    """Mẫu thiếu người duyệt: cổng POL-002 trả "hỏi người", tin vào hàng chờ người có thẩm quyền, hộp thư đi không có."""
    tpl = CATALOGUE["DOI_DANG_DEN"]
    monkeypatch.setitem(
        CATALOGUE, "DOI_DANG_DEN", tpl.model_copy(update={"approved_by": None, "approved_on": None})
    )
    _en_route(center, commander, team_lead)
    assert not [m for m in center.store.outbox if m.template_id == "DOI_DANG_DEN"]
    assert not [i for i in center.outbound.items() if i.message.template_id == "DOI_DANG_DEN"]
    waiting = [
        p for p in center.store.pending.values() if p.action.payload.get("template_id") == "DOI_DANG_DEN"
    ]
    assert len(waiting) == 1


def test_approved_template_logs_id_and_version(center, commander, team_lead):
    """Mẫu đã duyệt: bản ghi ``OUTBOX`` của tin có mã mẫu và phiên bản mẫu."""
    iid = _en_route(center, commander, team_lead)
    [out] = [
        e
        for e in center.ledger.for_incident(iid)
        if e.action == "OUTBOX" and e.payload["template_id"] == "DOI_DANG_DEN"
    ]
    assert out.payload["template_version"] == CATALOGUE["DOI_DANG_DEN"].version == 1
