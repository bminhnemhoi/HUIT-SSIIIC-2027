"""F02 T020: bản ghi quyết định của người mang approver_id, ruleset_version và inputs_hash (AC-F02-03, AC-F02-08).

Băm đầu vào được tính lại ở đây theo đúng định nghĩa của research.md D4 và dạng chuẩn hóa của hợp đồng
(contracts/ledger-canonical-form.md mục 2), không gọi hàm của mã: kiểm thử đóng vai bên kiểm chứng độc lập.
"""

import hashlib
import json
import re

from cuunan import RULESET_VERSION
from cuunan.domain.enums import Channel, IncidentState, Priority
from cuunan.service import PlanDecision, ReviewDecision
from tests.test_center_flow import MSG_A, RESHARE

S = IncidentState
PHONE_SHAPE = re.compile(r"(?<!\d)0\d{9}(?!\d)")


def _canonical_hash(obj: object) -> str:
    data = json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(data).hexdigest()


def _plan_inputs(center, plan_id: str) -> str:
    plan = center.store.plans[plan_id]
    return _canonical_hash(plan.model_dump(mode="json", exclude={"status", "approver_id"}))


def _one(center, action: str, plan_id: str | None = None, incident_id: str | None = None):
    found = [
        e
        for e in center.ledger
        if e.action == action
        and (plan_id is None or e.payload.get("plan_id") == plan_id)
        and (incident_id is None or e.incident_id == incident_id)
    ]
    assert len(found) == 1, f"{action}: {len(found)} bản ghi"
    return found[0]


def test_dispatch_approval_entry_has_approver_and_inputs_hash(center, commander):
    r = center.ingest(MSG_A, Channel.ZALO)
    plan = center.propose_dispatch()
    center.decide_plan(plan["plan_id"], PlanDecision(approve=[r.incident_id]), commander)

    proposed = _one(center, "PLAN:DE_XUAT", plan["plan_id"])
    approved = _one(center, "PLAN:DA_DUYET", plan["plan_id"])
    assert approved.approver_id == approved.actor_id == commander.actor_id
    assert approved.ruleset_version == RULESET_VERSION
    expected = _plan_inputs(center, plan["plan_id"])
    assert proposed.inputs_hash == expected  # thứ được duyệt chính là thứ đã đề xuất
    assert approved.inputs_hash == expected
    assert not PHONE_SHAPE.search(approved.model_dump_json())
    assert center.ledger.verify()


def test_plan_rejection_keeps_the_proposal_inputs_hash(center, commander):
    center.ingest(MSG_A, Channel.ZALO)
    plan = center.propose_dispatch()
    center.decide_plan(plan["plan_id"], PlanDecision(approve=[], note="chờ nước rút"), commander)

    rejected = _one(center, "PLAN:TU_CHOI", plan["plan_id"])
    assert rejected.approver_id == commander.actor_id
    assert rejected.inputs_hash == _one(center, "PLAN:DE_XUAT", plan["plan_id"]).inputs_hash
    assert rejected.inputs_hash == _plan_inputs(center, plan["plan_id"])


def test_assigned_transition_has_approver(center, commander):
    r = center.ingest(MSG_A, Channel.ZALO)
    plan = center.propose_dispatch()
    center.decide_plan(plan["plan_id"], PlanDecision(approve=[r.incident_id]), commander)

    assigned = _one(center, "STATE:PROPOSED->ASSIGNED", incident_id=r.incident_id)
    assert assigned.approver_id == commander.actor_id
    proposed = _one(center, "STATE:TRIAGED->PROPOSED", incident_id=r.incident_id)
    assert proposed.approver_id is None  # bước của hệ thống không có người duyệt


def test_rejected_transition_has_approver(center, operator):
    r = center.ingest(RESHARE, Channel.ZALO)
    center.review(r.incident_id, ReviewDecision(action="bac_bo", reason="tin cũ, đã xác minh"), operator)

    assert center.incident(r.incident_id).state == S.REJECTED
    rejected = _one(center, "STATE:REVIEW->REJECTED", incident_id=r.incident_id)
    assert rejected.approver_id == operator.actor_id


def test_p1_override_entry_has_approver(center, operator):
    """AC-F02-08: hạ P1 xuống P2 kèm lý do: một bản ghi, người đó là approver, inputs_hash của quyết định bị ghi đè."""
    r = center.ingest(MSG_A, Channel.ZALO)
    before = center.incident(r.incident_id).triage
    assert before is not None
    assert before.category == Priority.P1
    overridden = _canonical_hash(before.model_dump(mode="json"))

    center.set_priority(r.incident_id, Priority.P2, "gọi lại: cả nhà đã lên nhà cao tầng hàng xóm", operator)

    entry = _one(center, "PRIORITY_OVERRIDE", incident_id=r.incident_id)
    assert entry.actor_kind.value == "human"
    assert entry.approver_id == entry.actor_id == operator.actor_id
    assert (entry.payload["from"], entry.payload["to"]) == ("P1", "P2")
    assert entry.payload["reason"]
    assert entry.inputs_hash == overridden
    assert center.ledger.verify()
