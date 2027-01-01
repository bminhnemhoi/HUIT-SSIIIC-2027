"""F36 T079, bản cắt gọn (AC-F36-27): POL-019 chặn mọi thẻ sai, và chỉ người chỉ huy mở được cổng.

Danh sách trường ở đây chép tay từ quyết định phạm vi ngày 24/12/2026, không lấy từ mã: thêm một trường vào mã mà không ai
quyết thì kiểm thử đỏ.
"""

from __future__ import annotations

import typing

import pytest

from cuunan.domain.enums import ActorKind, Role, Verdict
from cuunan.domain.models import ProposedAction
from cuunan.interop.models import CALL_OF, HandoffBody, HandoffKind, HandoffLocation, SecurityKind
from cuunan.policy.rules import pol_019_gui_doi_tac as pol_019
from tests.policy.test_rule_coverage import CARD_BODY

ALLOWED = {
    "incident_id",
    "security_kind",
    "priority",
    "people_count",
    "location",
    "commune_name",
    "first_report_at",
}
PLACE = {"lat", "lon", "resolution", "uncertainty_m"}


def _verdict(kind: ActorKind = ActorKind.HUMAN, **payload):
    base = {
        "adapter_kind": "simulator",
        "doc_status": "Exercise",
        "handoff_id": "hf-1",
        "body": CARD_BODY,
        "approver_id": "chi-huy-a",
        "approver_role": "chi_huy",
    }
    action = ProposedAction(
        action="GUI_DOI_TAC",
        actor_kind=kind,
        actor_id="ai-do",
        actor_role=Role.CHI_HUY,
        incident_id="inc-1",
        payload=base | payload,
    )
    got = pol_019.evaluate(action)
    assert got is not None
    return got.verdict, got.reason_code


def _body(**change) -> dict:
    return CARD_BODY | change


def test_allow_list_is_exactly_what_the_lead_decided_and_what_the_card_holds():
    assert set(pol_019.ALLOWED_FIELDS) == set(HandoffBody.model_fields) == ALLOWED
    assert set(pol_019.LOCATION_FIELDS) == set(HandoffLocation.model_fields) == PLACE
    assert set(pol_019.SECURITY_KINDS) == set(typing.get_args(SecurityKind))
    assert {k.value for k in HandoffKind if CALL_OF[k] == "113"} == set(pol_019.SECURITY_KINDS)


def test_commander_approval_opens_the_gate():
    assert _verdict() == (Verdict.CHO_PHEP, "PARTNER_SEND_APPROVED")


@pytest.mark.parametrize("role", [None, "truc_xa", "doi_truong", "quan_tri"])
def test_anyone_but_the_commander_still_asks(role):
    assert _verdict(approver_role=role) == (Verdict.HOI_NGUOI, "PARTNER_NEEDS_COMMANDER")


def test_role_without_a_named_approver_still_asks():
    assert _verdict(approver_id=None) == (Verdict.HOI_NGUOI, "PARTNER_NEEDS_COMMANDER")


@pytest.mark.parametrize("kind", [ActorKind.SYSTEM, ActorKind.MODEL])
def test_machine_never_sends(kind):
    assert _verdict(kind) == (Verdict.CHAN, "PARTNER_SEND_NOT_HUMAN")


@pytest.mark.parametrize("adapter", ["real", "", None, "Simulator", "http"])
def test_anything_but_the_simulated_desk_is_refused(adapter):
    assert _verdict(adapter_kind=adapter) == (Verdict.CHAN, "PARTNER_REAL_DESK_REFUSED")


@pytest.mark.parametrize("status", ["Actual", None, "Test"])
def test_live_operation_is_refused(status):
    assert _verdict(doc_status=status) == (Verdict.CHAN, "PARTNER_SIMULATED_IN_OPERATION")


@pytest.mark.parametrize(
    "extra", ["contact_phone", "name", "ticket_code", "raw_text", "summary_vi", "note", "approver_id", "la"]
)
def test_blocks_any_extra_field(extra):
    assert _verdict(body=_body(**{extra: "x"})) == (Verdict.CHAN, "PARTNER_FIELD_NOT_ALLOWED")


@pytest.mark.parametrize("extra", ["raw_text", "plus_code", "old_admin_text", "address"])
def test_blocks_an_extra_field_inside_the_location(extra):
    place = CARD_BODY["location"] | {extra: "x"}
    assert _verdict(body=_body(location=place)) == (Verdict.CHAN, "PARTNER_FIELD_NOT_ALLOWED")


@pytest.mark.parametrize("name", sorted(ALLOWED))
def test_blocks_a_missing_field(name):
    body = {k: v for k, v in CARD_BODY.items() if k != name}
    assert _verdict(body=body) == (Verdict.CHAN, "PARTNER_FIELD_NOT_ALLOWED")


@pytest.mark.parametrize("body", [None, "chữ", [], {}])
def test_blocks_a_card_that_is_not_in_the_store(body):
    assert _verdict(body=body) == (Verdict.CHAN, "PARTNER_FIELD_NOT_ALLOWED")


def test_blocks_when_the_caller_says_it_carries_a_contact():
    assert _verdict(includes_contact=True) == (Verdict.CHAN, "PARTNER_FIELD_NOT_ALLOWED")


@pytest.mark.parametrize("people", [900000123, 0, -1, True, "3", 2.0])
def test_people_count_must_be_a_count(people):
    """Một số điện thoại viết liền không lọt qua ô số người."""
    assert _verdict(body=_body(people_count=people)) == (Verdict.CHAN, "PARTNER_FIELD_NOT_ALLOWED")


@pytest.mark.parametrize("at", ["gọi 0900000123", "2025-11-19T08:00:00", None, 5])
def test_first_report_must_be_a_time_with_a_zone(at):
    assert _verdict(body=_body(first_report_at=at)) == (Verdict.CHAN, "PARTNER_FIELD_NOT_ALLOWED")


@pytest.mark.parametrize("kind", ["chay", "sap_nha", "cap_cuu_y_te", "MAC_KET", "", None])
def test_blocks_what_is_not_a_security_case(kind):
    assert _verdict(body=_body(security_kind=kind)) == (Verdict.CHAN, "PARTNER_NOT_SECURITY")


@pytest.mark.parametrize("name", ["incident_id", "commune_name", "priority"])
@pytest.mark.parametrize("value", ["0900000123", "gọi 0900 000 123", "a.b@vi-du.vn"])
def test_blocks_a_phone_or_email_in_any_text(name, value):
    assert _verdict(body=_body(**{name: value})) == (Verdict.CHAN, "PARTNER_PERSONAL_DATA")


def test_blocks_a_phone_inside_a_list():
    """Bảy trường hiện nay không trường nào là danh sách; thêm một trường như vậy thì số điện thoại trong đó vẫn bị chặn."""
    body = _body(commune_name=["Xã Hòa Thịnh", "gọi 0900000123"])
    assert _verdict(body=body) == (Verdict.CHAN, "PARTNER_PERSONAL_DATA")


def test_blocks_a_phone_in_the_location():
    place = CARD_BODY["location"] | {"resolution": "0900000123"}
    assert _verdict(body=_body(location=place)) == (Verdict.CHAN, "PARTNER_PERSONAL_DATA")


def test_unknown_values_are_allowed_as_null():
    body = _body(priority=None, people_count=None, location=None, commune_name=None)
    assert _verdict(body=body) == (Verdict.CHO_PHEP, "PARTNER_SEND_APPROVED")


def test_reasons_never_repeat_the_offending_value():
    for body in (_body(raw_text="0900000123"), _body(commune_name="0900000123")):
        action = ProposedAction(
            action="GUI_DOI_TAC",
            actor_kind=ActorKind.HUMAN,
            actor_id="x",
            incident_id="inc-1",
            payload={
                "handoff_id": "hf-1",
                "adapter_kind": "simulator",
                "doc_status": "Exercise",
                "body": body,
            },
        )
        got = pol_019.evaluate(action)
        assert got is not None
        assert "0900000123" not in got.reason_vi


def test_other_actions_are_not_this_rules_business():
    action = ProposedAction(
        action="XUAT_BAO_CAO", actor_kind=ActorKind.HUMAN, actor_id="x", payload={"audience": "noi_bo"}
    )
    assert pol_019.evaluate(action) is None
