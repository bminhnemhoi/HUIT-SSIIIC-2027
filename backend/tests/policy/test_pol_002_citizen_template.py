import pytest

from cuunan.comms import FOOTER, TemplateError, render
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


def test_template_slots_enforced():
    with pytest.raises(TemplateError):  # "đã giao đội" không còn khe giờ đến (F16, POL-009)
        render("DA_GIAO_DOI", ticket="ABC234", channel=Channel.SMS, contact_ref=None, eta=20)
    assert FOOTER in render("DA_GIAO_DOI", ticket="ABC234", channel=Channel.SMS, contact_ref=None).body_vi
