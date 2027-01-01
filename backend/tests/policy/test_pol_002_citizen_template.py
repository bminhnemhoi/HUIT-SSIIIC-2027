import pytest

from cuunan.comms import FOOTER, TemplateError, render
from cuunan.comms.templates import CATALOGUE, CHECKIN_SMS_FOOTER, CHECKIN_TEMPLATES
from cuunan.domain.enums import ActorKind, Channel, Verdict
from cuunan.domain.models import ProposedAction
from cuunan.policy.rules.pol_002_citizen_template import evaluate


def _a(tpl, body):
    return ProposedAction(
        action="GUI_TIN_DAN",
        actor_kind=ActorKind.SYSTEM,
        actor_id="s",
        payload={"template_id": tpl, "body_vi": body},
    )


def test_free_text_needs_human():
    assert evaluate(_a("TU_DO", "Mọi người bình tĩnh")).verdict == Verdict.HOI_NGUOI


def test_approved_template_allowed():
    msg = render("TIEP_NHAN", ticket="ABC234", channel=Channel.SMS, contact_ref=None)
    assert evaluate(_a("TIEP_NHAN", msg.body_vi)).verdict == Verdict.CHO_PHEP


def test_edge_missing_automated_footer_blocked():
    assert evaluate(_a("TIEP_NHAN", "Đã nhận")).verdict == Verdict.CHAN


@pytest.mark.parametrize(
    ("body", "sms", "expected"),
    [
        (FOOTER, CHECKIN_SMS_FOOTER, Verdict.CHO_PHEP),
        ("", CHECKIN_SMS_FOOTER, Verdict.CHAN),
        (FOOTER, "", Verdict.CHAN),
    ],
)
def test_check_in_must_say_it_is_automated_in_both_versions(body, sms, expected):
    """Tin điểm danh có hai bản, đầy đủ và SMS không dấu: bản nào thiếu dòng ghi rõ tin tự động cũng bị chặn."""
    tpl = CHECKIN_TEMPLATES["DIEM_DANH"]
    payload = {
        "kind": "diem_danh",
        "template_id": tpl.template_id,
        "template_version": tpl.version,
        "body_vi": f"Xã Hòa Thịnh đang điểm danh an toàn. {body}",
        "sms": f"Xa Hoa Thinh diem danh an toan. {sms}",
    }
    action = ProposedAction(action="GUI_TIN_DAN", actor_kind=ActorKind.SYSTEM, actor_id="s", payload=payload)
    assert evaluate(action).verdict == expected


def test_template_slots_enforced():
    with pytest.raises(TemplateError):  # "đã giao đội" không còn khe giờ đến (F16, POL-009)
        render("DA_GIAO_DOI", ticket="ABC234", channel=Channel.SMS, contact_ref=None, eta=20)
    assert FOOTER in render("DA_GIAO_DOI", ticket="ABC234", channel=Channel.SMS, contact_ref=None).body_vi


def test_message_from_another_template_version_needs_human():
    """F16 US7 (AC-F16-23): tin mang bản câu chữ khác bản đã duyệt thì chờ người duyệt, kể cả khi mã mẫu đã duyệt."""
    msg = render("TIEP_NHAN", ticket="ABC234", channel=Channel.SMS, contact_ref=None)
    action = _a("TIEP_NHAN", msg.body_vi)
    current = action.payload | {"template_version": CATALOGUE["TIEP_NHAN"].version}
    assert evaluate(action.model_copy(update={"payload": current})).verdict == Verdict.CHO_PHEP
    stale = action.payload | {"template_version": CATALOGUE["TIEP_NHAN"].version + 1}
    assert evaluate(action.model_copy(update={"payload": stale})).verdict == Verdict.HOI_NGUOI


def test_template_without_approver_needs_human(monkeypatch):
    tpl = CATALOGUE["TIEP_NHAN"]
    monkeypatch.setitem(
        CATALOGUE, "TIEP_NHAN", tpl.model_copy(update={"approved_by": None, "approved_on": None})
    )
    msg = render("TIEP_NHAN", ticket="ABC234", channel=Channel.SMS, contact_ref=None)
    assert evaluate(_a("TIEP_NHAN", msg.body_vi)).verdict == Verdict.HOI_NGUOI
