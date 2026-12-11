"""F13: người trực và chỉ huy vẫn thao tác được trên sự vụ, kể cả khi hệ thống thiếu đội."""

import json

import pytest
from fastapi.testclient import TestClient

from cuunan.api import main as api
from cuunan.domain.enums import ActorKind, CallbackResult, Channel, IncidentState, Priority, Role
from cuunan.domain.models import DecisionLogEntry
from cuunan.domain.state_machine import SYSTEM, Actor, TransitionError
from cuunan.policy import PolicyViolationError
from cuunan.service import CommandCenter, ReviewDecision
from cuunan.service.automation import AutomationStoppedError
from tests.test_api import CHI_HUY
from tests.test_center_flow import MSG_A, RESHARE
from tests.test_extraction_service import FIELDS, FakeLlm

S = IncidentState

TWO_P1 = [
    (
        "Cứu với nước lên tới mái rồi, cả nhà 6 người kẹt trên mái ở thôn Mỹ Xuân xã Hòa Thịnh huyện Tây Hòa",
        "0900000211",
    ),
    (
        "Cứu với nước lên tới mái rồi, cả nhà 6 người kẹt trên mái ở thôn Phú Thứ xã Hòa Đồng huyện Tây Hòa",
        "0900000212",
    ),
]


@pytest.fixture
def one_team_center(settings, clock, data_dir):
    import json

    from cuunan.service import CommandCenter
    from tests.conftest import TEAMS

    (data_dir / "reference" / "teams.json").write_text(
        json.dumps(TEAMS[:1], ensure_ascii=False), encoding="utf-8"
    )
    return CommandCenter(settings, use_configured_client=False, clock=clock)


# --- F13 T023 (AC-F13 US4): một đội, hai P1. Ca chưa có đội ở TRIAGED, người vẫn đổi mức, ghi gọi lại, ghim vị trí.
# Đã sửa ở #46 (D2: P1 thiếu đội ở lại TRIAGED kèm ALERT:P1_KHONG_DU_DOI), nên bỏ xfail.
def test_p1_without_team_stays_actionable_by_human(one_team_center, operator):
    center = one_team_center
    ids = [center.ingest(text, Channel.ZALO, phone=phone).incident_id for text, phone in TWO_P1]
    plan = center.propose_dispatch()
    assigned = {a["incident_id"] for a in plan["assignments"]}
    [left] = [i for i in ids if i not in assigned]
    assert center.incident(left).state == S.TRIAGED

    before = len(center.ledger.for_incident(left))
    center.set_priority(left, Priority.P2, "gọi lại: cả nhà đã lên được nhà văn hóa thôn", operator)
    center.record_callback(left, CallbackResult.XAC_NHAN, "còn kẹt, nước ngang cửa sổ", operator)
    center.set_location(left, 12.9, 109.26, operator, note="người dân gửi ghim")
    human = [
        e
        for e in center.ledger.for_incident(left)[before:]
        if e.actor_kind.value == "human" and e.actor_id == operator.actor_id
    ]
    actions = {e.action for e in human}
    assert {"PRIORITY_OVERRIDE", "CALLBACK", "SET_LOCATION"} <= actions
    assert center.ledger.verify()


# --- F13 T008, T009 (AC-F13 US1): quyết định của người được giữ khi tin mới làm hệ thống xếp lại. Khóa hành vi.
NOT_P1 = "nhà ở thôn Mỹ Xuân xã Hòa Thịnh huyện Tây Hòa Phú Yên, nước vào nhà, cần nước uống"
SUPPLIES = "nhà cần nước uống và mì tôm"
BECOMES_P1 = "giờ cả nhà mắc kẹt trên mái rồi, nước đang lên nhanh"
P1_MSG = (
    "Cứu với, cả nhà 3 người đang mắc kẹt trên mái, nước đang lên nhanh, "
    "thôn Mỹ Xuân xã Hòa Thịnh huyện Tây Hòa Phú Yên"
)
RECEDING = "nước đang rút rồi nhưng vẫn còn kẹt trên mái"
RAISED_NOTE = "Nâng lên P1 do tin mới"
# Câu bắt buộc của F01 khi hệ thống giữ sàn P1 (AC-F01-14, AC-F18-06); #46 đặt nó ở center.P1_HOLD_VI.
HOLD_PHRASE = "hệ thống đề xuất hạ mức, chờ người quyết"


def _new_entries(center, seen: int) -> list[DecisionLogEntry]:
    return list(center.ledger)[seen:]


def test_human_p1_kept_on_lower_retriage(center, operator):
    """T008: P1 do người đặt giữ nguyên khi tin mới làm hệ thống tính ra mức thấp hơn."""
    phone = "0900000241"
    a = center.ingest(NOT_P1, Channel.ZALO, phone=phone)
    assert a.priority != Priority.P1.value
    center.set_priority(
        a.incident_id, Priority.P1, "gọi lại: cụ già không đi lại được, nước lên nhanh", operator
    )
    seen = len(list(center.ledger))

    b = center.ingest(SUPPLIES, Channel.ZALO, phone=phone)

    assert b.incident_id == a.incident_id  # tin mới gộp vào đúng sự vụ
    inc = center.incident(a.incident_id)
    assert inc.triage.category == Priority.P1
    assert inc.triage.decided_by == ActorKind.HUMAN
    new = _new_entries(center, seen)
    assert [e.payload["category"] for e in new if e.action == "TRIAGE"] == ["P1"]
    assert not [e for e in new if e.action == "PRIORITY_OVERRIDE"]


def test_human_p2_raised_with_note_on_new_life_sign(center, operator):
    """T008: P2 do người đặt được nâng P1 kèm ghi chú khi tin mới có dấu hiệu tính mạng mới."""
    phone = "0900000242"
    a = center.ingest(NOT_P1, Channel.ZALO, phone=phone)
    center.set_priority(a.incident_id, Priority.P2, "gọi lại: nhà còn ở được, cần nước uống", operator)
    assert center.incident(a.incident_id).triage.category == Priority.P2

    b = center.ingest(BECOMES_P1, Channel.ZALO, phone=phone)

    assert b.incident_id == a.incident_id
    inc = center.incident(a.incident_id)
    assert inc.triage.category == Priority.P1
    assert RAISED_NOTE in inc.triage.rationale_vi
    human = [e for e in center.ledger.for_incident(a.incident_id) if e.action == "PRIORITY_OVERRIDE"]
    assert [(e.actor_kind, e.actor_id, e.payload["to"]) for e in human] == [
        (ActorKind.HUMAN, operator.actor_id, "P2")
    ]


def test_floor_hold_then_human_downgrade(center, operator):
    """T009: sau lần F01 giữ sàn, chỉ người có lý do hạ được P1, đúng một bản ghi mang mã người."""
    phone = "0900000243"
    a = center.ingest(P1_MSG, Channel.ZALO, phone=phone)
    assert a.priority == Priority.P1.value
    center.ingest(RECEDING, Channel.ZALO, phone=phone)
    inc = center.incident(a.incident_id)
    assert inc.triage.category == Priority.P1
    assert HOLD_PHRASE in inc.triage.rationale_vi
    seen = len(list(center.ledger))

    center.set_priority(
        a.incident_id, Priority.P2, "gọi lại: nước đã rút, cả nhà sang nhà hàng xóm", operator
    )

    overrides = [e for e in _new_entries(center, seen) if e.action == "PRIORITY_OVERRIDE"]
    assert len(overrides) == 1
    o = overrides[0]
    assert (o.actor_kind, o.actor_id) == (ActorKind.HUMAN, operator.actor_id)
    assert (o.payload["from"], o.payload["to"]) == ("P1", "P2")
    assert center.incident(a.incident_id).triage.category == Priority.P2
    # Không lần nào máy hạ P1: mọi dòng TRIAGE trước lần người hạ đều ghi P1.
    before = [e for e in center.ledger.for_incident(a.incident_id) if e.action == "TRIAGE" and e.seq < o.seq]
    assert before
    assert {e.payload["category"] for e in before} == {"P1"}


# --- F13 T007 (AC-F13-01, AC-F13-05): hạ P1 phải có lý do, ở mức lệnh và qua API. Khóa hành vi.
BLANK_REASONS = ["", "   ", "\n\t ", "\u200b \ufeff"]
TRUC = {"X-Actor-Id": "truc-xa-b", "X-Actor-Role": "truc_xa"}


def _overrides(center, incident_id: str) -> list[DecisionLogEntry]:
    return [e for e in center.ledger.for_incident(incident_id) if e.action == "PRIORITY_OVERRIDE"]


@pytest.mark.parametrize("reason", BLANK_REASONS)
def test_downgrade_p1_without_reason_is_refused(center, operator, reason):
    a = center.ingest(MSG_A, Channel.ZALO)
    assert a.priority == Priority.P1.value
    with pytest.raises(PolicyViolationError) as exc:
        center.set_priority(a.incident_id, Priority.P2, reason, operator)
    assert "POL-001" in {v.rule_id for v in exc.value.decision.verdicts}
    assert center.incident(a.incident_id).triage.category == Priority.P1
    assert not _overrides(center, a.incident_id)


def test_downgrade_p1_with_reason_logs_human_actor(center, operator):
    a = center.ingest(MSG_A, Channel.ZALO)
    center.set_priority(a.incident_id, Priority.P2, "goi lai: da len duoc nha van hoa thon", operator)
    [o] = _overrides(center, a.incident_id)
    assert (o.actor_kind, o.actor_id) == (ActorKind.HUMAN, "truc-xa-b")
    assert o.payload["role"] == Role.TRUC_XA.value
    assert (o.payload["from"], o.payload["to"]) == ("P1", "P2")
    assert center.incident(a.incident_id).triage.category == Priority.P2


@pytest.fixture
def api_client(settings, monkeypatch):
    monkeypatch.setattr(api, "get_settings", lambda: settings)
    with TestClient(api.app) as c:
        yield c


@pytest.mark.parametrize("reason", ["   ", "\u200b\u200b\u200b"])
def test_priority_blank_reason_returns_policy_403(api_client, reason):
    iid = api_client.post("/api/messages", json={"text": MSG_A}).json()["incident_id"]
    r = api_client.post(
        f"/api/incidents/{iid}/priority", json={"priority": "P2", "reason": reason}, headers=TRUC
    )
    assert r.status_code == 403
    assert "POL-001" in json.dumps(r.json(), ensure_ascii=False)
    assert api_client.get(f"/api/incidents/{iid}").json()["priority"] == "P1"
    ledger = api_client.get("/api/ledger", params={"incident_id": iid}).json()
    assert not [e for e in ledger if e["action"] == "PRIORITY_OVERRIDE"]


# --- F13 T015 (AC-F13-11): lý do của người không bao giờ rỗng; đổi trùng mức và giữ mức "chờ duyệt" bị từ chối.
def _reshare_in_review(center, phone: str = "0900000251") -> str:
    r = center.ingest(RESHARE, Channel.ZALO, phone=phone)
    assert center.incident(r.incident_id).state == IncidentState.REVIEW
    return r.incident_id


def _assert_untouched_in_queue(center, iid: str, seen: int) -> None:
    assert center.incident(iid).state == IncidentState.REVIEW
    assert iid in center.pending_reviews()
    assert len(list(center.ledger)) == seen


@pytest.mark.parametrize("reason", ["   ", "\u200b\u200b\u200b"])
def test_review_blank_reason_refused(center, operator, reason):
    iid = _reshare_in_review(center)
    seen = len(list(center.ledger))
    with pytest.raises(ValueError):
        center.review(iid, ReviewDecision(action="doi_muc", priority=Priority.P3, reason=reason), operator)
    _assert_untouched_in_queue(center, iid, seen)
    with pytest.raises((PolicyViolationError, ValueError)):
        center.review(iid, ReviewDecision(action="bac_bo", reason=reason), operator)
    # Lá chắn POL-005 được phép ghi một dòng POLICY:CHAN; không có dòng nào khác.
    assert {e.action for e in list(center.ledger)[seen:]} <= {"POLICY:CHAN"}
    assert center.incident(iid).state == IncidentState.REVIEW
    assert iid in center.pending_reviews()


def test_review_keep_pending_level_refused(center, operator):
    iid = _reshare_in_review(center)
    assert center.incident(iid).triage.category == Priority.CHO_NGUOI_DUYET
    seen = len(list(center.ledger))
    with pytest.raises(ValueError):
        center.review(iid, ReviewDecision(action="giu_muc", reason="giữ nguyên chờ người duyệt"), operator)
    _assert_untouched_in_queue(center, iid, seen)


def test_set_priority_blank_reason_refused(center, operator):
    a = center.ingest(
        "nhà ở thôn Mỹ Xuân xã Hòa Thịnh huyện Tây Hòa Phú Yên, nước vào nhà, cần nước uống", Channel.ZALO
    )
    current = center.incident(a.incident_id).triage.category
    other = Priority.P3 if current != Priority.P3 else Priority.P2
    seen = len(list(center.ledger))
    with pytest.raises(ValueError):
        center.set_priority(a.incident_id, other, "   ", operator)
    assert len(list(center.ledger)) == seen
    assert center.incident(a.incident_id).triage.category == current


def test_set_same_priority_refused(center, operator, api_client):
    """Đổi sang đúng mức người đã đặt: 409, không bản ghi. Người xác nhận mức do máy đặt thì vẫn được."""
    a = center.ingest(MSG_A, Channel.ZALO)
    center.set_priority(a.incident_id, Priority.P2, "gọi lại: đã sang nhà hàng xóm", operator)
    seen = len(list(center.ledger))
    with pytest.raises(ValueError):
        center.set_priority(a.incident_id, Priority.P2, "gọi lại: vẫn ở nhà hàng xóm", operator)
    assert len(list(center.ledger)) == seen
    # Qua API: 409.
    iid = api_client.post("/api/messages", json={"text": MSG_A}).json()["incident_id"]
    body = {"priority": "P2", "reason": "gọi lại: đã sang nhà hàng xóm"}
    assert api_client.post(f"/api/incidents/{iid}/priority", json=body, headers=TRUC).status_code == 200
    assert api_client.post(f"/api/incidents/{iid}/priority", json=body, headers=TRUC).status_code == 409
    # Mức P1 do máy đặt: người xác nhận P1 (chuyển quyết định sang người) vẫn được.
    b = center.ingest(MSG_A.replace("0900000123", "0900000124").replace("Mỹ Xuân", "Phú Thứ"), Channel.ZALO)
    center.set_priority(b.incident_id, Priority.P1, "gọi lại: vẫn kẹt, giữ P1", operator)
    assert center.incident(b.incident_id).triage.decided_by == ActorKind.HUMAN


# --- F13 T016 (AC-F13-03): ca đã bác bỏ mở lại khi có tin mâu thuẫn. Khóa hành vi.
def test_rejected_reopens_on_contradicting_message(center, operator):
    phone = "0900000252"
    iid = _reshare_in_review(center, phone)
    center.review(iid, ReviewDecision(action="bac_bo", reason="video cũ, đã xác minh"), operator)
    assert center.incident(iid).state == IncidentState.REJECTED

    b = center.ingest("cả nhà vẫn kẹt trên mái ở Hòa Thịnh, nước đang lên nhanh", Channel.ZALO, phone=phone)

    assert b.incident_id == iid  # tin mới gộp vào đúng sự vụ
    assert center.incident(iid).state == IncidentState.TRIAGED
    assert "STATE:REJECTED->TRIAGED" in [e.action for e in center.ledger.for_incident(iid)]


def test_rejected_stays_on_safe_message(center, operator):
    phone = "0900000253"
    iid = _reshare_in_review(center, phone)
    center.review(iid, ReviewDecision(action="bac_bo", reason="video cũ, đã xác minh"), operator)

    b = center.ingest("Gia đình đã an toàn rồi, không cần cứu nữa, ở Hòa Thịnh", Channel.ZALO, phone=phone)

    assert b.incident_id == iid
    assert center.incident(iid).state == IncidentState.REJECTED
    assert "STATE:REJECTED->TRIAGED" not in [e.action for e in center.ledger.for_incident(iid)]


# --- F13 T017 (AC-F13-12): gọi lại "sai thông tin" đưa ca TRIAGED vào hàng chờ duyệt, rồi bác bỏ được. Khóa hành vi.
def test_wrong_info_callback_moves_to_review_then_reject(center, operator):
    a = center.ingest(MSG_A, Channel.ZALO)
    assert center.incident(a.incident_id).state == IncidentState.TRIAGED
    center.record_callback(
        a.incident_id, CallbackResult.SAI_THONG_TIN, "người dân nói nhầm địa chỉ", operator
    )
    assert center.incident(a.incident_id).state == IncidentState.REVIEW
    assert a.incident_id in center.pending_reviews()
    to_review = [e for e in center.ledger.for_incident(a.incident_id) if e.action == "STATE:TRIAGED->REVIEW"]
    assert [(e.actor_kind, e.actor_id) for e in to_review] == [(ActorKind.HUMAN, operator.actor_id)]

    center.review(
        a.incident_id, ReviewDecision(action="bac_bo", reason="gọi lại: tin nhầm địa chỉ"), operator
    )

    assert center.incident(a.incident_id).state == IncidentState.REJECTED
    assert a.incident_id not in center.pending_reviews()
    reject = [e for e in center.ledger.for_incident(a.incident_id) if e.action == "STATE:REVIEW->REJECTED"]
    assert [(e.actor_kind, e.actor_id) for e in reject] == [(ActorKind.HUMAN, operator.actor_id)]


# --- F13 T020 (AC-F13-14): "chưa liên lạc được" không phải tin giả. Khóa hành vi.
def test_unreachable_callback_keeps_p1(center, operator):
    a = center.ingest(MSG_A, Channel.ZALO)
    inc = center.incident(a.incident_id)
    assert inc.triage.category == Priority.P1
    before_cred, before_state = inc.credibility, inc.state

    center.record_callback(
        a.incident_id, CallbackResult.CHUA_LIEN_LAC_DUOC, "gọi 3 lần không nghe máy", operator
    )

    inc = center.incident(a.incident_id)
    assert inc.triage.category == Priority.P1
    assert inc.credibility >= before_cred
    assert inc.state == before_state
    assert a.incident_id not in center.pending_reviews()


# --- F13 GĐ1 US6 (AC-F13-21..23): nút dừng toàn bộ tự động hóa. -----------------------------------------------------
PHU_HIEP = (
    "cuu voi nuoc len toi noc roi, nha o thon Phu Hiep xa Hoa Thinh, co ba 85 tuoi liet. SDT 0900000321"
)


@pytest.fixture
def llm_center(settings, clock):
    llm = FakeLlm(FIELDS)
    return CommandCenter(settings, client=llm, clock=clock), llm


def _actions(center, iid: str | None = None, action: str | None = None):
    entries = center.ledger.for_incident(iid) if iid else list(center.ledger)
    return [e for e in entries if action is None or e.action == action]


def test_kill_switch_stops_llm_and_proposals(llm_center, operator):
    center, llm = llm_center
    before = center.ingest(MSG_A, Channel.ZALO)
    assert llm.calls == 1  # đối chứng: đang chạy thì mô hình được gọi
    plans_before = len(center.store.plans)

    center.automation.stop("đợt tin đồn vỡ đập, máy đề xuất sai hàng loạt", operator)

    stop = _actions(center, action="AUTOMATION_STOP")
    assert [(e.actor_kind, e.actor_id) for e in stop] == [(ActorKind.HUMAN, operator.actor_id)]
    assert center.automation.state()["state"] == "DA_DUNG"

    center.ingest(RESHARE, Channel.ZALO, phone="0900000322")
    assert llm.calls == 1  # không thêm lời gọi mô hình
    with pytest.raises(AutomationStoppedError):
        center.propose_dispatch()
    assert len(center.store.plans) == plans_before
    assert center.incident(before.incident_id).state == IncidentState.TRIAGED  # không bị đẩy sang PROPOSED


def test_kill_switch_keeps_intake(llm_center, operator):
    center, llm = llm_center
    center.automation.stop("dừng thử", operator)

    r = center.ingest(PHU_HIEP, Channel.SMS)

    inc = center.incident(r.incident_id)
    assert llm.calls == 0
    assert inc.ticket_code  # tin được lưu, có mã phiếu
    assert [m.template_id for m in center.store.outbox] == ["TIEP_NHAN"]
    assert all("0900000321" not in m.text for m in center.store.messages.values())
    assert all("0900000321" not in e.model_dump_json() for e in center.ledger)
    # hàng đợi thủ công: không mức đề xuất, có cờ tính mạng theo quy tắc, chờ người
    assert inc.triage.category == Priority.CHO_NGUOI_DUYET
    assert inc.triage.abstained
    assert any(h.startswith("R_TINH_MANG") for h in inc.triage.rule_hits)
    assert "tự động hóa đang dừng" in inc.triage.rationale_vi.lower()
    assert inc.state == IncidentState.REVIEW
    assert r.incident_id in center.pending_reviews()
    # tin đến sau khi dừng không xếp lại sự vụ đã có mức
    assert center.queue()[0]["incident_id"] == r.incident_id


def test_kill_switch_keeps_existing_level_on_merge(center, operator):
    a = center.ingest(MSG_A, Channel.ZALO)
    assert center.incident(a.incident_id).triage.category == Priority.P1
    center.automation.stop("dừng thử", operator)
    seen = len(_actions(center, a.incident_id, "TRIAGE"))

    b = center.ingest(MSG_A, Channel.ZALO, phone="0900000123")

    assert b.incident_id == a.incident_id
    assert center.incident(a.incident_id).triage.category == Priority.P1
    assert len(_actions(center, a.incident_id, "TRIAGE")) == seen


def test_kill_switch_stop_rules(center, operator, commander, team_lead):
    with pytest.raises(ValueError):
        center.automation.stop("   ", operator)
    with pytest.raises(PermissionError):
        center.automation.stop("lý do", team_lead)
    assert center.automation.state()["state"] == "DANG_CHAY"
    assert not _actions(center, action="AUTOMATION_STOP")
    center.automation.stop("lý do", commander)
    center.automation.stop("lần hai", operator)  # đã dừng: không làm gì, không thêm bản ghi
    assert len(_actions(center, action="AUTOMATION_STOP")) == 1


def test_only_commander_resumes_automation(center, operator, commander):
    a = center.ingest(MSG_A, Channel.ZALO)
    center.automation.stop("dừng thử", operator)
    stopped = center.ingest(PHU_HIEP, Channel.SMS)  # chờ người vì dừng
    center.set_priority(
        a.incident_id, Priority.P2, "gọi lại: đã lên nhà văn hóa", operator
    )  # người đặt trong lúc dừng

    with pytest.raises(PolicyViolationError) as e:
        center.automation.resume("máy ổn rồi", operator)
    assert "POL-TBD-RESUME" in str(e.value)
    assert center.automation.state()["state"] == "DA_DUNG"
    assert not _actions(center, action="AUTOMATION_RESUME")
    with pytest.raises(PolicyViolationError):
        center.automation.resume("  ", commander)  # chỉ huy cũng phải có lý do

    center.automation.resume("đã rà lại, máy ổn", commander)

    resume = _actions(center, action="AUTOMATION_RESUME")
    assert [(e.actor_kind, e.actor_id) for e in resume] == [(ActorKind.HUMAN, commander.actor_id)]
    assert center.automation.state()["state"] == "DANG_CHAY"
    # mức do người đặt lúc dừng được giữ; ca chờ vì dừng được xếp lại
    assert center.incident(a.incident_id).triage.category == Priority.P2
    assert center.incident(a.incident_id).triage.decided_by == ActorKind.HUMAN
    held = center.incident(stopped.incident_id)
    assert held.triage.category == Priority.P1
    assert held.state == IncidentState.TRIAGED
    assert stopped.incident_id not in center.pending_reviews()
    center.automation.resume("lần hai", commander)  # đang chạy: không làm gì
    assert len(_actions(center, action="AUTOMATION_RESUME")) == 1


def test_resume_keeps_human_decision_made_in_review(center, operator, commander):
    center.automation.stop("dừng thử", operator)
    r = center.ingest(PHU_HIEP, Channel.SMS)
    center.review(
        r.incident_id, ReviewDecision(action="doi_muc", priority=Priority.P2, reason="đã gọi lại"), operator
    )
    center.automation.resume("rà xong", commander)
    inc = center.incident(r.incident_id)
    assert inc.triage.category == Priority.P2
    assert inc.triage.decided_by == ActorKind.HUMAN


def test_automation_api(api_client):
    assert api_client.get("/api/automation").json()["state"] == "DANG_CHAY"
    r = api_client.post("/api/automation/stop", json={"reason": "tin đồn"}, headers=TRUC)
    assert r.status_code == 200
    assert r.json()["state"] == "DA_DUNG"
    assert api_client.get("/api/automation").json()["changed_by_role"] == "truc_xa"
    r = api_client.post("/api/automation/resume", json={"reason": "ổn rồi"}, headers=TRUC)
    assert r.status_code == 403
    assert "POL-TBD-RESUME" in r.text
    assert api_client.get("/api/automation").json()["state"] == "DA_DUNG"
    r = api_client.post("/api/automation/resume", json={"reason": "  "}, headers=CHI_HUY)
    assert r.status_code == 403
    r = api_client.post("/api/automation/resume", json={"reason": "ổn rồi"}, headers=CHI_HUY)
    assert r.status_code == 200
    assert r.json()["state"] == "DANG_CHAY"
    events = api_client.app.state.center.store.events_since(0)
    assert [e.data["state"] for e in events if e.kind == "automation"] == ["DA_DUNG", "DANG_CHAY"]


# --- F13 GĐ1 US7 (AC-F13-24): lối ra của người cho sự vụ ESCALATED. ---------------------------------------------------
def _escalated(center, commander) -> str:
    a = center.ingest(MSG_A, Channel.ZALO)
    center._walk(
        center.incident(a.incident_id), [IncidentState.ESCALATED], commander, "đề nghị cấp trên hỗ trợ"
    )
    return a.incident_id


def test_commander_returns_escalated_to_commune_queue(center, commander):
    iid = _escalated(center, commander)
    center.return_escalated(iid, "đội xã rảnh trở lại", commander)
    assert center.incident(iid).state == IncidentState.TRIAGED
    moved = _actions(center, iid, "STATE:ESCALATED->TRIAGED")
    assert [(e.actor_kind, e.actor_id) for e in moved] == [(ActorKind.HUMAN, commander.actor_id)]
    plan = center.propose_dispatch()
    assert iid in {a["incident_id"] for a in plan["assignments"]}


def test_escalated_safe_callback_resolves(center, commander, operator):
    iid = _escalated(center, commander)
    center.record_callback(iid, CallbackResult.DA_AN_TOAN, "người dân đã an toàn", operator)
    assert center.incident(iid).state == IncidentState.RESOLVED


def test_operator_cannot_return_escalated(center, commander, operator):
    iid = _escalated(center, commander)
    with pytest.raises(PermissionError):
        center.return_escalated(iid, "thử", operator)
    with pytest.raises(ValueError):
        center.return_escalated(iid, "   ", commander)
    with pytest.raises(TransitionError):
        center._walk(center.incident(iid), [IncidentState.TRIAGED], SYSTEM, "hệ thống tự trả")
    assert center.incident(iid).state == IncidentState.ESCALATED
    assert not _actions(center, iid, "STATE:ESCALATED->TRIAGED")


def test_return_escalated_api(api_client):
    c = api_client.app.state.center
    iid = api_client.post("/api/messages", json={"text": MSG_A}).json()["incident_id"]
    c._walk(
        c.incident(iid), [IncidentState.ESCALATED], Actor(ActorKind.HUMAN, "chi-huy-a", Role.CHI_HUY), "x"
    )
    url = f"/api/incidents/{iid}/escalation/return"
    assert api_client.post(url, json={"reason": "rảnh đội"}, headers=TRUC).status_code == 403
    assert api_client.post(url, json={"reason": "  "}, headers=CHI_HUY).status_code in (403, 409, 422)
    assert api_client.post(url, json={"reason": "rảnh đội"}, headers=CHI_HUY).status_code == 200
    assert c.incident(iid).state == IncidentState.TRIAGED
