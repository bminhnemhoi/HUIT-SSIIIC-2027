"""F02 T020: bản ghi quyết định của người mang approver_id, ruleset_version và inputs_hash (AC-F02-03, AC-F02-08).

Băm đầu vào được tính lại ở đây theo đúng định nghĩa của research.md D4 và dạng chuẩn hóa của hợp đồng
(contracts/ledger-canonical-form.md mục 2), không gọi hàm của mã: kiểm thử đóng vai bên kiểm chứng độc lập.
"""

import hashlib
import json
import re

import pytest

from cuunan import RULESET_VERSION
from cuunan.domain.enums import ActorKind, Channel, IncidentState, Priority
from cuunan.ledger import DecisionLedger
from cuunan.policy.engine import PolicyViolationError
from cuunan.service import PlanDecision, ReviewDecision
from tests.test_center_flow import MSG_A, RESHARE

S = IncidentState
# Dáng SĐT đứng riêng (giữa dấu cách, dấu câu, ngoặc kép). Không tính dãy số nằm trong một mã hex (plan_id, mã băm):
# trước đây "…0513023433…" trong mã ngẫu nhiên làm kiểm thử đỏ ngẫu nhiên (CI của PR #130, 16/12/2026).
PHONE_SHAPE = re.compile(r"(?<![0-9A-Za-z])0\d{9}(?![0-9A-Za-z])")


def _canonical_hash(obj: object) -> str:
    data = json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(data).hexdigest()


def _plan_inputs(center, plan_id: str) -> str:
    plan = center.store.plans[plan_id]
    return _canonical_hash(plan.model_dump(mode="json", exclude={"status", "approver_id", "explanation"}))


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


def test_p1_downgrade_without_reason_is_blocked_and_logged(center, operator):
    """AC-F02-08, vế sau: cùng thao tác nhưng lý do trống (kể cả chỉ có khoảng trắng): bị chặn, mức giữ P1, không có
    bản ghi đổi mức, và nhật ký có đúng một bản ghi chặn của cổng chính sách nêu POL-001."""
    r = center.ingest(MSG_A, Channel.ZALO)
    assert center.incident(r.incident_id).triage.category == Priority.P1
    before = len(center.ledger)

    with pytest.raises(PolicyViolationError):
        center.set_priority(r.incident_id, Priority.P2, "   ", operator)

    assert center.incident(r.incident_id).triage.category == Priority.P1
    new = list(center.ledger)[before:]
    assert [e.action for e in new] == ["POLICY:CHAN"]
    block = new[0]
    assert block.incident_id == r.incident_id
    assert any(rule["rule_id"] == "POL-001" for rule in block.payload["rules"])
    assert not [e for e in center.ledger if e.action == "PRIORITY_OVERRIDE"]
    assert center.ledger.verify()


# ------------------------------------------------------------------ F02 T041: nút áp dụng chạy lại (AC-F02-19, D12)
def _crash_once(monkeypatch, center, name: str) -> list[int]:
    """Nút áp dụng chạy xong (đã ghi nhật ký) rồi tiến trình dừng trước khi điểm khôi phục được lưu."""
    real = getattr(center, name)
    calls: list[int] = []

    def wrapped(*args, **kwargs):
        real(*args, **kwargs)
        calls.append(1)
        if len(calls) == 1:
            raise RuntimeError("mất điện sau khi ghi nhật ký, trước khi lưu điểm khôi phục")

    monkeypatch.setattr(center, name, wrapped)
    return calls


def _decision_entries(center) -> list[tuple[str, str | None]]:
    return [(e.action, e.incident_id) for e in center.ledger if e.actor_kind.value == "human"]


def test_replayed_apply_node_does_not_duplicate_entry(center, commander, monkeypatch):
    r = center.ingest(MSG_A, Channel.ZALO)
    plan = center.propose_dispatch()
    thread = center._plan_threads[plan["plan_id"]]
    calls = _crash_once(monkeypatch, center, "apply_plan_decision")
    with pytest.raises(RuntimeError, match="mất điện"):
        center.decide_plan(plan["plan_id"], PlanDecision(approve=[r.incident_id]), commander)
    once = _decision_entries(center)

    center.dispatch_graph.invoke(None, {"configurable": {"thread_id": thread}})  # tiếp tục từ điểm khôi phục

    assert len(calls) == 2  # nút áp dụng đã chạy lại thật
    assert _decision_entries(center) == once  # không có bản ghi trùng cho cùng quyết định
    decided = _one(center, "PLAN:DA_DUYET", plan["plan_id"])
    assert decided.idempotency_key == f"{thread}:apply:{plan['plan_id']}"
    assert [e.action for e in center.ledger if e.payload.get("plan_id") == plan["plan_id"]].count(
        "PLAN:TU_CHOI"
    ) == 0
    assert center.store.plans[plan["plan_id"]].status == "DA_DUYET"
    assert center.incident(r.incident_id).state == S.ASSIGNED
    assert center.ledger.verify()


def test_replayed_review_apply_node_does_not_duplicate_entry(center, operator, monkeypatch):
    r = center.ingest(RESHARE, Channel.ZALO)
    calls = _crash_once(monkeypatch, center, "apply_review")
    with pytest.raises(RuntimeError, match="mất điện"):
        center.review(r.incident_id, ReviewDecision(action="bac_bo", reason="tin cũ, đã xác minh"), operator)
    once = _decision_entries(center)

    center.review_graph.invoke(None, {"configurable": {"thread_id": f"review:{r.incident_id}"}})

    assert len(calls) == 2
    assert _decision_entries(center) == once
    rejected = _one(center, "STATE:REVIEW->REJECTED", incident_id=r.incident_id)
    assert rejected.idempotency_key is not None
    assert rejected.idempotency_key.startswith(f"review:{r.incident_id}:apply:")
    assert center.incident(r.incident_id).state == S.REJECTED


def test_append_with_a_known_key_returns_the_old_entry(tmp_path):
    """D12: ghi lại cùng khóa trả bản ghi cũ, không ghi mới; khóa giữ qua lần mở lại kho và nằm trong băm."""
    path = tmp_path / "ledger.sqlite3"
    ledger = DecisionLedger(path)
    first = ledger.append(
        actor_kind=ActorKind.SYSTEM, actor_id="kiem-thu", action="TEST:A", idempotency_key="k-1"
    )
    again = ledger.append(
        actor_kind=ActorKind.SYSTEM, actor_id="kiem-thu", action="TEST:B", idempotency_key="k-1"
    )
    assert again == first
    assert len(ledger) == 1
    body = json.loads(first.model_dump_json())
    assert body["idempotency_key"] == "k-1"
    del body["hash"]
    body = {k: v for k, v in body.items() if not (k in {"approver_id", "inputs_hash"} and v is None)}
    assert _canonical_hash(body) == first.hash  # khóa có giá trị thì được băm
    ledger.close()
    reopened = DecisionLedger(path)
    assert (
        reopened.append(actor_kind=ActorKind.SYSTEM, actor_id="x", action="TEST:C", idempotency_key="k-1")
        == first
    )
    other = reopened.append(actor_kind=ActorKind.SYSTEM, actor_id="x", action="TEST:D", idempotency_key="k-2")
    assert other.seq == 1
    assert reopened.find("k-2") == other
    assert reopened.find("khong-co") is None
