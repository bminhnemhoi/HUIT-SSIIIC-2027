"""F18 T041 (AC-F18-19, contracts/policy-api.md mục 3–4): hàng chờ hành động HOI_NGUOI.

Hành động cổng trả ``HOI_NGUOI`` không bị bỏ: nó vào hàng "Chờ người có thẩm quyền". Nó chỉ được thực hiện, đúng một lần,
sau khi người chỉ huy duyệt, và bị hủy nếu người chỉ huy từ chối. Cả yêu cầu lẫn quyết định đều có bản ghi nhật ký, và
luồng sự kiện có ``policy.pending``, ``policy.decided``.
"""

from __future__ import annotations

from collections.abc import Iterator
from datetime import timedelta

import pytest
from fastapi.testclient import TestClient

from cuunan.api import main as api
from cuunan.auth.permissions import RoleDeniedError
from cuunan.domain.enums import Channel, SenderKind
from cuunan.policy import PolicyViolationError
from cuunan.service import PlanDecision
from tests.intake_helpers import submit
from tests.test_center_flow import MSG_A

CHI_HUY = {"X-Actor-Id": "chi-huy-a", "X-Actor-Role": "chi_huy"}
TRUC = {"X-Actor-Id": "truc-b", "X-Actor-Role": "truc_xa"}


def _actions(center) -> list[str]:
    return [e.action for e in center.ledger]


def test_ask_human_action_runs_only_after_commander(center, commander, operator):
    center.ingest(MSG_A, Channel.ZALO, sender_kind=SenderKind.NAN_NHAN)
    seq0 = center.store.events_since(0)[-1].seq

    # 1. Cán bộ trực xin xuất bản tin CAP: cổng hỏi người, yêu cầu vào hàng chờ, chưa có tệp nào được xuất.
    with pytest.raises(PolicyViolationError) as info:
        center.export_cap(operator)
    action_id = info.value.pending_action_id
    assert action_id
    (item,) = center.pending_actions()
    assert item.action_id == action_id
    assert item.status == "CHO"
    assert item.action.action == "XUAT_BAO_CAO"
    assert [r.rule_id for r in item.rules] == ["POL-006"]
    assert "REPORT:XUAT_CAP" not in _actions(center)
    assert _actions(center)[-2:] == ["POLICY:HOI_NGUOI", "POLICY_QUEUE:CHO"]

    # 2. Xin lại đúng việc đó: không thêm mục mới (khóa chống lặp).
    with pytest.raises(PolicyViolationError) as again:
        center.export_cap(operator)
    assert again.value.pending_action_id == action_id
    assert len(center.pending_actions()) == 1
    assert _actions(center).count("POLICY_QUEUE:CHO") == 1

    # 3. Cán bộ trực không tự duyệt được.
    with pytest.raises(RoleDeniedError):
        center.decide_pending(action_id, True, "tự duyệt", operator)
    assert _actions(center)[-1] == "AUTH:TU_CHOI"
    assert "REPORT:XUAT_CAP" not in _actions(center)

    # 4. Người chỉ huy duyệt: hành động chạy đúng một lần, dưới danh nghĩa người duyệt.
    done = center.decide_pending(action_id, True, "đã đối chiếu số liệu", commander)
    assert done.status == "DA_DUYET"
    assert done.decided_by == commander.actor_id
    reports = [e for e in center.ledger if e.action == "REPORT:XUAT_CAP"]
    assert len(reports) == 1
    assert reports[0].actor_id == commander.actor_id
    assert reports[0].payload["requested_by"] == f"human:{operator.actor_id}"
    assert reports[0].payload["pending_action_id"] == action_id
    assert done.result is not None
    assert done.result["sha256"] == reports[0].payload["sha256"]
    decided = [e for e in center.ledger if e.action == "POLICY_QUEUE:DA_DUYET"]
    assert len(decided) == 1
    assert decided[0].approver_id == commander.actor_id
    assert decided[0].payload["action_id"] == action_id

    # 5. Quyết định lần hai cho cùng mục: từ chối, không chạy lại.
    with pytest.raises(ValueError, match="không còn chờ"):
        center.decide_pending(action_id, True, "bấm lại", commander)
    assert _actions(center).count("REPORT:XUAT_CAP") == 1

    # 6. Yêu cầu mới, người chỉ huy từ chối: hủy, không xuất.
    with pytest.raises(PolicyViolationError) as third:
        center.export_cap(operator)
    second_id = third.value.pending_action_id
    assert second_id != action_id
    rejected = center.decide_pending(second_id, False, "chưa đủ số liệu", commander)
    assert rejected.status == "TU_CHOI"
    assert _actions(center).count("REPORT:XUAT_CAP") == 1
    assert _actions(center)[-1] == "POLICY_QUEUE:TU_CHOI"

    # T046: luồng sự kiện có cả hai loại sự kiện.
    kinds = [e.kind for e in center.store.events_since(seq0)]
    assert kinds.count("policy.pending") == 2
    assert kinds.count("policy.decided") == 2
    assert center.ledger.verify()


def test_message_outside_templates_waits_for_commander(center, commander, monkeypatch):
    """T044: tin ngoài mẫu (POL-002 hỏi người) vào hàng chờ thay vì bị bỏ; duyệt thì vào hộp thư đi đúng một lần."""
    from cuunan.policy.rules import pol_002_citizen_template

    monkeypatch.setattr(pol_002_citizen_template, "CATALOGUE", {})  # coi mọi mẫu là ngoài bộ mẫu
    a = center.ingest(MSG_A, Channel.ZALO, sender_kind=SenderKind.NAN_NHAN)
    assert not center.store.outbox
    pending = center.pending_actions()
    assert pending
    assert {p.action.action for p in pending} == {"GUI_TIN_DAN"}
    assert all(p.action.incident_id == a.incident_id for p in pending)
    first = pending[0]
    center.decide_pending(first.action_id, True, "đã đọc nội dung", commander)
    assert [m.template_id for m in center.store.outbox] == [first.action.payload["template_id"]]
    outbox = [e for e in center.ledger if e.action == "OUTBOX"]
    assert len(outbox) == 1
    assert outbox[0].payload["pending_action_id"] == first.action_id


def test_approved_message_goes_to_the_reporter_it_was_written_for(center, commander, monkeypatch):
    """Hai người báo cùng một sự vụ, mẫu tin đang chờ duyệt lại câu chữ. Mỗi người có một mục riêng, và tin được duyệt tới
    đúng người có mã phiếu trong câu; không ai nhận mã phiếu của người khác."""
    from cuunan.policy.rules import pol_002_citizen_template

    first = center.ingest(MSG_A, Channel.ZALO, sender_kind=SenderKind.NAN_NHAN, phone="0900000104")
    second = center.ingest(MSG_A, Channel.SMS, sender_kind=SenderKind.NGUOI_THAN, phone="0900000105")
    assert first.incident_id == second.incident_id
    inc = center.incident(first.incident_id)
    template = pol_002_citizen_template.CATALOGUE["DA_GIAO_DOI"]
    unapproved = template.model_copy(update={"approved_by": None, "approved_on": None})
    monkeypatch.setitem(pol_002_citizen_template.CATALOGUE, "DA_GIAO_DOI", unapproved)
    plan = center.propose_dispatch(commander)
    center.decide_plan(plan["plan_id"], PlanDecision(approve=[inc.incident_id]), commander)

    waiting = [p for p in center.pending_actions() if p.action.payload.get("template_id") == "DA_GIAO_DOI"]
    assert len(waiting) == 2
    for item in waiting:
        center.decide_pending(item.action_id, True, "câu chữ ổn", commander)

    sent = [m for m in center.store.outbox if m.template_id == "DA_GIAO_DOI"]
    assert len(sent) == 2
    messages = center.store.messages
    for receipt in (first, second):
        [msg] = [m for m in sent if m.contact_ref == messages[receipt.msg_id].contact_ref]
        own = center._receipt_for(receipt.msg_id).ticket_code
        assert msg.ticket_code == own
        assert own in msg.body_vi
        assert msg.channel == messages[receipt.msg_id].channel


def test_approved_ticket_message_of_a_split_incident_reaches_its_reporter(
    center, commander, operator, monkeypatch
):
    """Sự vụ tách ra có mã phiếu của chính nó, không phải mã của biên nhận nào: tin "đã nhận yêu cầu" được duyệt vẫn phải
    tới người báo của tin vừa tách, không nằm lại vì "không rõ chủ mã"."""
    from cuunan.policy.rules import pol_002_citizen_template

    kept = center.ingest(MSG_A, Channel.ZALO, sender_kind=SenderKind.NAN_NHAN, phone="0900000104")
    moved = center.ingest(MSG_A, Channel.SMS, sender_kind=SenderKind.NGUOI_THAN, phone="0900000105")
    assert kept.incident_id == moved.incident_id
    template = pol_002_citizen_template.CATALOGUE["TIEP_NHAN"]
    unapproved = template.model_copy(update={"approved_by": None, "approved_on": None})
    monkeypatch.setitem(pol_002_citizen_template.CATALOGUE, "TIEP_NHAN", unapproved)
    code = center.split_report(kept.incident_id, moved.msg_id, "nhà khác", operator)["new"]["ticket_code"]
    [item] = [p for p in center.pending_actions() if p.action.payload.get("template_id") == "TIEP_NHAN"]

    center.decide_pending(item.action_id, True, "câu chữ ổn", commander)

    sent = center.store.outbox[-1]
    assert (sent.template_id, sent.ticket_code) == ("TIEP_NHAN", code)
    assert sent.contact_ref == center.store.messages[moved.msg_id].contact_ref
    assert sent.channel == Channel.SMS


def test_approved_ticket_message_never_goes_to_the_other_reporter_after_a_merge_back(
    center, commander, operator, monkeypatch
):
    """Sự vụ vừa tách lại được gộp về trong lúc tin mang mã của nó chờ duyệt: tin vẫn tới người báo của nó, không tới
    người báo của sự vụ giữ lại."""
    from cuunan.policy.rules import pol_002_citizen_template

    kept = center.ingest(MSG_A, Channel.ZALO, sender_kind=SenderKind.NAN_NHAN, phone="0900000104")
    moved = center.ingest(MSG_A, Channel.SMS, sender_kind=SenderKind.NGUOI_THAN, phone="0900000105")
    template = pol_002_citizen_template.CATALOGUE["TIEP_NHAN"]
    unapproved = template.model_copy(update={"approved_by": None, "approved_on": None})
    monkeypatch.setitem(pol_002_citizen_template.CATALOGUE, "TIEP_NHAN", unapproved)
    new = center.split_report(kept.incident_id, moved.msg_id, "nhà khác", operator)["new"]["incident_id"]
    center.merge_incidents(kept.incident_id, new, "đúng là một nhà", operator)
    [item] = [p for p in center.pending_actions() if p.action.payload.get("template_id") == "TIEP_NHAN"]

    center.decide_pending(item.action_id, True, "câu chữ ổn", commander)

    assert center.store.outbox[-1].contact_ref == center.store.messages[moved.msg_id].contact_ref


# ------------------------------------------------------------------ F18 T056: thời hạn của hàng chờ (Vai A chốt 23/12/2026)
def test_citizen_message_request_expires_after_30_minutes(center, commander, clock, monkeypatch):
    """Tin gửi dân lỗi thời nhanh ("đội đang tới"): mục chờ quá 30 phút thì hết hạn, không còn duyệt được."""
    from cuunan.policy.rules import pol_002_citizen_template

    monkeypatch.setattr(pol_002_citizen_template, "CATALOGUE", {})  # coi mọi mẫu là ngoài bộ mẫu
    center.ingest(MSG_A, Channel.ZALO, sender_kind=SenderKind.NAN_NHAN)
    waiting = center.pending_actions()
    assert waiting
    assert {p.action.action for p in waiting} == {"GUI_TIN_DAN"}
    first = waiting[0]
    assert first.expires_at == first.requested_at + timedelta(minutes=30)
    seq0 = center.store.events_since(0)[-1].seq

    clock.advance(minutes=29, seconds=59)
    assert {p.status for p in center.pending_actions()} == {"CHO"}
    clock.advance(seconds=1)

    # Duyệt đúng lúc hết hạn: mục không còn chờ, tin không vào hộp thư đi.
    with pytest.raises(ValueError, match="không còn chờ quyết định \\(HET_HAN\\)"):
        center.decide_pending(first.action_id, True, "duyệt muộn", commander)
    assert not center.store.outbox
    assert "OUTBOX" not in _actions(center)

    listed = center.pending_actions()
    assert {p.status for p in listed} == {"HET_HAN"}
    assert all(p.decided_by is None for p in listed)
    expired = [e for e in center.ledger if e.action == "POLICY_QUEUE:HET_HAN"]
    assert len(expired) == len(waiting)  # mỗi mục đúng một bản ghi, kể cả khi đọc hàng nhiều lần
    center.pending_actions()
    assert _actions(center).count("POLICY_QUEUE:HET_HAN") == len(waiting)
    entry = next(e for e in expired if e.payload["action_id"] == first.action_id)
    assert entry.actor_id == "policy-guardian"
    assert entry.payload == {
        "action_id": first.action_id,
        "requested": "GUI_TIN_DAN",
        "by": first.requested_by,
        "expires_at": first.expires_at.isoformat(),
    }
    decided = [e for e in center.store.events_since(seq0) if e.kind == "policy.decided"]
    assert {e.data["status"] for e in decided} == {"HET_HAN"}
    assert len(decided) == len(waiting)
    assert center.ledger.verify()


def test_report_request_expires_after_two_hours_and_a_new_request_opens_a_new_item(
    center, operator, commander, clock
):
    center.ingest(MSG_A, Channel.ZALO, sender_kind=SenderKind.NAN_NHAN)
    with pytest.raises(PolicyViolationError) as info:
        center.export_cap(operator)
    action_id = info.value.pending_action_id
    (item,) = center.pending_actions()
    assert item.expires_at == item.requested_at + timedelta(hours=2)

    clock.advance(minutes=31)  # hạn của tin gửi dân không áp cho bản tin
    assert center.pending_actions()[0].status == "CHO"
    clock.advance(hours=1, minutes=29)

    # Xin lại khi mục cũ đã quá hạn (chưa ai đọc hàng): mục cũ hết hạn, yêu cầu mới mở mục mới.
    with pytest.raises(PolicyViolationError) as again:
        center.export_cap(operator)
    assert again.value.pending_action_id == f"{action_id}-2"
    old, new = center.pending_actions()
    assert (old.action_id, old.status) == (action_id, "HET_HAN")
    assert (new.status, new.expires_at) == ("CHO", new.requested_at + timedelta(hours=2))
    assert _actions(center).count("POLICY_QUEUE:HET_HAN") == 1

    # Mục mới vẫn duyệt được như thường.
    done = center.decide_pending(new.action_id, True, "đã đối chiếu số liệu", commander)
    assert done.status == "DA_DUYET"
    assert _actions(center).count("REPORT:XUAT_CAP") == 1
    assert center.ledger.verify()


def test_reading_the_queue_alone_marks_expired_items(center, operator, clock):
    """Bàn trực chỉ đọc hàng (không ai quyết, không ai xin lại) vẫn thấy mục quá hạn là ``HET_HAN``."""
    center.ingest(MSG_A, Channel.ZALO, sender_kind=SenderKind.NAN_NHAN)
    with pytest.raises(PolicyViolationError):
        center.export_cap(operator)
    clock.advance(hours=2)
    (item,) = center.pending_actions()
    assert item.status == "HET_HAN"
    assert _actions(center).count("POLICY_QUEUE:HET_HAN") == 1


# ------------------------------------------------------------------ API (contracts/policy-api.md mục 3)
@pytest.fixture
def client(settings, monkeypatch) -> Iterator[TestClient]:
    monkeypatch.setattr(api, "get_settings", lambda: settings)
    with TestClient(api.app) as c:
        yield c


def test_pending_message_shows_its_exact_words_to_the_commander(client, monkeypatch):
    """F18 T045: người chỉ huy đọc nguyên văn tin trước khi duyệt; việc không phải tin gửi dân thì không có nội dung."""
    from cuunan.policy.rules import pol_002_citizen_template

    monkeypatch.setattr(pol_002_citizen_template, "CATALOGUE", {})  # coi mọi mẫu là ngoài bộ mẫu
    submit(client, {"text": MSG_A})
    client.get("/api/reports/cap", headers=TRUC)
    items = client.get("/api/policy/pending", headers=CHI_HUY).json()
    messages = [p for p in items if p["action"] == "GUI_TIN_DAN"]
    assert messages
    assert [p["preview"] for p in items if p["action"] == "XUAT_BAO_CAO"] == [None]

    first = messages[0]
    ok = client.post(
        f"/api/policy/pending/{first['action_id']}/decision", json={"approve": True}, headers=CHI_HUY
    )
    assert ok.status_code == 200
    sent = client.get("/api/outbox", headers=CHI_HUY).json()
    assert [m["body_vi"] for m in sent] == [first["preview"]["body_vi"]]


def test_pending_api(client):
    submit(client, {"text": MSG_A})
    assert client.get("/api/policy/pending").status_code == 401
    r = client.get("/api/reports/cap", headers=TRUC)
    assert r.status_code == 403
    action_id = r.json()["action_id"]

    listed = client.get("/api/policy/pending", headers=TRUC)
    assert listed.status_code == 200
    (item,) = listed.json()
    assert item["action_id"] == action_id
    assert item["action"] == "XUAT_BAO_CAO"
    assert item["incident_id"] is None
    assert item["requested_by"] == "human:truc-b"
    assert item["status"] == "CHO"
    assert item["expires_at"] is not None  # F18 T056: bản tin hết hạn sau 2 giờ
    assert item["rules"][0]["rule_id"] == "POL-006"
    assert item["rules"][0]["verdict"] == "HOI_NGUOI"

    url = f"/api/policy/pending/{action_id}/decision"
    assert client.post(url, json={"approve": True, "note": "x"}, headers=TRUC).status_code == 403
    assert (
        client.post(
            "/api/policy/pending/pa-khong-co/decision", json={"approve": True}, headers=CHI_HUY
        ).status_code
        == 404
    )
    ok = client.post(url, json={"approve": True, "note": "đã đối chiếu số liệu"}, headers=CHI_HUY)
    assert ok.status_code == 200
    assert ok.json()["status"] == "DA_DUYET"
    assert client.post(url, json={"approve": True}, headers=CHI_HUY).status_code == 409

    # Người yêu cầu tải đúng bản đã được duyệt.
    doc = client.get(f"/api/policy/pending/{action_id}/result", headers=TRUC)
    assert doc.status_code == 200
    assert doc.headers["content-type"].startswith("application/xml")
    assert client.get("/api/policy/pending", headers=TRUC).json()[0]["status"] == "DA_DUYET"
