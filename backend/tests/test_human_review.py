"""F13: người trực và chỉ huy vẫn thao tác được trên sự vụ, kể cả khi hệ thống thiếu đội."""

import json

import pytest
from fastapi.testclient import TestClient

from cuunan import RULESET_VERSION
from cuunan.api import main as api
from cuunan.domain.enums import ActorKind, CallbackResult, Channel, IncidentState, Priority, Role
from cuunan.domain.models import DecisionLogEntry
from cuunan.domain.state_machine import SYSTEM, TransitionError
from cuunan.policy import PolicyViolationError
from cuunan.service import CommandCenter, ReviewDecision
from cuunan.service.automation import AutomationStoppedError
from tests.intake_helpers import submit
from tests.test_api import CHI_HUY
from tests.test_center_flow import FLAG_A, FLAG_B, MSG_A, RESHARE, WAITING_P3
from tests.test_dispatch_handover import _write_table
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
# Câu bắt buộc của F01 khi hệ thống giữ sàn P1 (AC-F01-14, AC-F18-06); nằm ở domain.state_machine.P1_HOLD_VI (F01 T022).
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


def test_human_p2_kept_without_new_life_sign(center, operator):
    """T012 (AC-F13-06): ca đã có dấu hiệu tính mạng lúc người hạ P2; tin gộp sau không có dấu hiệu MỚI thì giữ P2."""
    phone = "0900000244"
    a = center.ingest(P1_MSG, Channel.ZALO, phone=phone)
    assert a.priority == Priority.P1.value
    center.set_priority(a.incident_id, Priority.P2, "gọi lại: cả nhà đã sang nhà hàng xóm, an toàn", operator)
    life_at_decision = {
        h for h in center.incident(a.incident_id).triage.rule_hits if h.startswith("R_TINH_MANG")
    }
    assert life_at_decision  # tập luật tính mạng được lưu lúc người quyết
    seen = len(list(center.ledger))

    b = center.ingest(SUPPLIES, Channel.ZALO, phone=phone)

    assert b.incident_id == a.incident_id
    inc = center.incident(a.incident_id)
    assert inc.triage.category == Priority.P2
    assert inc.triage.decided_by == ActorKind.HUMAN
    assert RAISED_NOTE not in inc.triage.rationale_vi
    new = _new_entries(center, seen)
    assert [e.payload["category"] for e in new if e.action == "TRIAGE"] == ["P2"]
    assert not [e for e in new if e.action == "PRIORITY_OVERRIDE"]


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


# ------------------------------------------------------------------ F13 US8 (T044): tách, gộp tay của F09
def test_split_creates_new_ticket_and_blocks_auto_remerge(center, operator):
    """AC-F13-26: người trực thấy một sự vụ gộp nhầm hai hộ; tách ra mã phiếu mới, hệ thống không ghép lại cặp này."""
    from tests.test_center_flow import MSG_A, MSG_B

    a = center.ingest(MSG_A, Channel.WEB, phone="0900000341")
    b = center.ingest(MSG_B, Channel.ZALO, phone="0900000342")
    assert a.incident_id == b.incident_id
    origin = center.incident(a.incident_id)
    old_ticket = origin.ticket_code
    n = len(center.ledger)

    out = center.split_report(origin.incident_id, b.msg_id, "Hai hộ khác nhau, đã gọi lại xác nhận", operator)

    new = center.incident(out["new"]["incident_id"])
    assert new.ticket_code
    assert new.ticket_code != old_ticket
    assert new.report_ids == [b.msg_id]
    assert origin.ticket_code == old_ticket
    assert new.triage is not None  # cả hai được xếp lại
    assert origin.triage is not None
    [row] = [e for e in list(center.ledger)[n:] if e.action == "SPLIT"]
    assert (row.payload["report_id"], row.actor_id) == (b.msg_id, operator.actor_id)
    center.ingest(
        MSG_B, Channel.ZALO, phone="0900000343"
    )  # tin nhắc lại: vào một sự vụ, không ghép lại cặp đã tách
    center.tick()
    assert new.state not in (S.REJECTED, S.RESOLVED)
    assert new.report_ids[0] == b.msg_id
    assert b.msg_id not in origin.report_ids
    assert all(c.incident_id != new.incident_id for c in origin.possible_duplicates)
    assert all(c.incident_id != origin.incident_id for c in new.possible_duplicates)


def test_merge_keeps_higher_priority_and_old_ticket(center, operator):
    """AC-F13-27: gộp hai sự vụ cùng hộ; mức không thấp hơn; nguồn rời hàng đợi, mang "đã gộp vào"; mã cũ tra ra đích."""
    rank = {Priority.P1: 0, Priority.CHO_NGUOI_DUYET: 1, Priority.P2: 2, Priority.P3: 3}
    src = center.incident(center.ingest(FLAG_A, Channel.ZALO, phone="0900000344").incident_id)
    dst = center.incident(center.ingest(FLAG_B, Channel.ZALO, phone="0900000344").incident_id)
    higher = min(src.triage.category, dst.triage.category, key=rank.__getitem__)
    reports = [*dst.report_ids, *src.report_ids]
    n = len(center.ledger)

    center.merge_incidents(dst.incident_id, src.incident_id, "Cùng một hộ, đã gọi lại", operator)

    assert sorted(dst.report_ids) == sorted(reports)
    assert rank[dst.triage.category] <= rank[higher]
    assert src.merged_into == dst.incident_id
    [row] = [v for v in center.queue() if v["incident_id"] == src.incident_id]
    assert row["state"] == "REJECTED"  # đã đóng: rời hàng đợi việc cần làm
    assert row["merged_into"] == dst.incident_id  # ghi chú "đã gộp vào" ở danh sách và chi tiết
    assert center.ticket_status(src.ticket_code)["merged_into"] == dst.ticket_code
    assert [e.action for e in list(center.ledger)[n:]].count("MANUAL_MERGE") == 1


def test_merge_keeps_a_manually_raised_priority(center, operator):
    """AC-F13-27, ca sàn mức: sự vụ bị gộp đã được người nâng lên P1 dù văn bản tin chỉ ra P2 hoặc P3. Sau khi gộp, lần xếp
    lại theo văn bản không được hạ sự vụ giữ lại dưới P1. Ca trên không bắt được lỗi này vì tin của nó tự ra P1."""
    src = center.incident(center.ingest(NOT_P1, Channel.ZALO, phone="0900000345").incident_id)
    dst = center.incident(center.ingest(PLAIN_P2, Channel.ZALO, phone="0900000346").incident_id)
    assert src.incident_id != dst.incident_id
    assert {src.triage.category, dst.triage.category} <= {Priority.P2, Priority.P3}
    center.set_priority(src.incident_id, Priority.P1, "gọi lại: cả nhà đã lên gác, nước đang lên", operator)

    center.merge_incidents(dst.incident_id, src.incident_id, "Cùng một hộ, đã gọi lại", operator)

    assert dst.triage.category == Priority.P1
    assert dst.triage.decided_by == ActorKind.HUMAN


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
    iid = submit(api_client, {"text": MSG_A})["incident_id"]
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
    iid = submit(api_client, {"text": MSG_A})["incident_id"]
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


# --- F13 T024, T025 (AC-F13-04, AC-F13-18..20): đánh giá độc lập trước cho ca có thể là P1.
BLIND_P1_A = (
    "Cứu với, cả nhà 3 người đang mắc kẹt trên mái, nước đang lên nhanh, "
    "thôn Mỹ Xuân xã Hòa Thịnh huyện Tây Hòa Phú Yên"
)
BLIND_P1_B = (
    "Cứu với nước lên tới mái rồi, cả nhà 6 người kẹt trên mái ở thôn Phú Thứ xã Hòa Đồng huyện Tây Hòa"
)
PLAIN_P2 = "nhà ở thôn Phú Thứ xã Hòa Đồng huyện Tây Hòa, nước vào nhà, cần nước uống"
LEAK_MARKERS = ("R_TINH_MANG", "xếp mức P")


@pytest.fixture
def blind_settings(settings):
    return settings.model_copy(update={"blind_assessment": True})


@pytest.fixture
def blind_center(blind_settings, clock):
    from cuunan.service import CommandCenter

    return CommandCenter(blind_settings, use_configured_client=False, clock=clock)


@pytest.fixture
def blind_api(blind_settings, monkeypatch):
    monkeypatch.setattr(api, "get_settings", lambda: blind_settings)
    with TestClient(api.app) as c:
        yield c


def _blind_pair(center):
    """Một ca có thể là P1 và một ca thường (P2, không luật tính mạng, không nguy hiểm nặng)."""
    hot = center.ingest(BLIND_P1_A, Channel.ZALO, phone="0900000301")
    plain = center.ingest(PLAIN_P2, Channel.ZALO, phone="0900000302")
    assert hot.incident_id != plain.incident_id
    assert hot.priority == Priority.P1.value
    assert plain.priority in {Priority.P2.value, Priority.P3.value}
    return hot.incident_id, plain.incident_id


def _assert_no_proposal(view: dict) -> None:
    for key in (
        "priority",
        "urgency",
        "credibility",
        "actionability",
        "abstained",
        "decided_by",
        "rationale_vi",
    ):
        assert view[key] is None, key
    assert view["rule_hits"] == []
    assert view.get("criteria", {}) == {}
    assert view.get("override_reason") is None
    assert view["blind_pending"] is True


def test_callback_queue_does_not_tell_the_level_before_the_own_assessment(blind_center, clock, operator):
    """FR-015: danh sách cần gọi lại cũng là dữ liệu gửi tới bàn trực. Thứ tự cũng không được nói ra mức."""
    center = blind_center
    elsewhere = "nhà ở thôn Lạc Đạo xã Sơn Thành huyện Tây Hòa Phú Yên, nước vào nhà, cần nước uống"
    plain = center.ingest(elsewhere, Channel.ZALO, phone="0900000302").incident_id
    clock.advance(minutes=5)
    first = center.ingest(BLIND_P1_A, Channel.ZALO, phone="0900000301").incident_id
    clock.advance(minutes=5)
    second = center.ingest(BLIND_P1_B, Channel.ZALO, phone="0900000303").incident_id
    center.incident(
        second
    ).credibility = 0.05  # độ tin cậy cũng là phần của máy: không được đẩy ca này lên trước

    rows = center.callback_queue(operator)
    assert [r["incident_id"] for r in rows] == [first, second, plain]  # chờ lâu trước, như hàng đợi chính
    assert [(r["priority"], r["credibility"]) for r in rows[:2]] == [(None, None)] * 2
    assert rows[2]["priority"] is not None

    center.blind.assess(first, Priority.P2, operator)
    seen = {r["incident_id"]: r["priority"] for r in center.callback_queue(operator)}
    assert (seen[first], seen[second]) == ("P1", None)


def test_blind_view_hides_system_proposal(blind_center, blind_api):
    center = blind_center
    hot, plain = _blind_pair(center)

    # danh sách: ca có thể là P1 đứng đầu, không mang đề xuất; ca thường giữ nguyên
    rows = center.queue()
    assert rows[0]["incident_id"] == hot
    _assert_no_proposal(rows[0])
    plain_row = next(r for r in rows if r["incident_id"] == plain)
    assert plain_row["priority"] is not None
    assert plain_row["blind_pending"] is False

    # chi tiết và nhật ký trong chi tiết
    detail = center.incident_detail(hot, "truc-xa-b")
    _assert_no_proposal(detail)
    text = json.dumps(detail, ensure_ascii=False)
    assert not [m for m in LEAK_MARKERS if m in text], [
        text[max(0, text.find(m) - 120) : text.find(m) + 80] for m in LEAK_MARKERS if m in text
    ]
    actions = {e["action"] for e in detail["ledger"]}
    assert not actions & {"TRIAGE", "PRIORITY_OVERRIDE"}
    assert not any(a.startswith(("POLICY:", "BLIND_REVEAL")) for a in actions)
    assert center.incident_detail(plain, "truc-xa-b")["priority"] is not None

    # qua API: danh sách, chi tiết, nhật ký chung
    iid = submit(blind_api, {"text": BLIND_P1_A, "phone": "0900000303"})["incident_id"]
    api_rows = blind_api.get("/api/incidents").json()
    assert api_rows[0]["incident_id"] == iid
    _assert_no_proposal(api_rows[0])
    body = blind_api.get(f"/api/incidents/{iid}", headers=TRUC).json()
    _assert_no_proposal(body)
    assert not any(m in json.dumps(body, ensure_ascii=False) for m in LEAK_MARKERS)
    for path in (f"/api/ledger?incident_id={iid}", "/api/ledger"):
        entries = blind_api.get(path).json()
        assert not [
            e
            for e in entries
            if e.get("incident_id") == iid and e["action"] in {"TRIAGE", "PRIORITY_OVERRIDE"}
        ]
        assert not any(
            "xếp mức P" in json.dumps(e, ensure_ascii=False) for e in entries if e.get("incident_id") == iid
        )


def test_blind_stream_hides_system_proposal(blind_center):
    center = blind_center
    hot, plain = _blind_pair(center)
    review_id = center.ingest(RESHARE, Channel.ZALO, phone="0900000304").incident_id
    assert review_id in center.pending_reviews()

    events = [e for e in center.store.events_since(0) if e.kind == "incident.upserted"]
    hot_events = [e for e in events if e.data["incident_id"] in {hot, review_id}]
    assert hot_events
    for e in hot_events:
        _assert_no_proposal(e.data)
    assert all(e.data["priority"] is not None for e in events if e.data["incident_id"] == plain)

    # điểm dừng duyệt: payload interrupt() không mang mức hay lý do của máy
    state = center.review_graph.get_state({"configurable": {"thread_id": f"review:{review_id}"}})
    payload = state.tasks[0].interrupts[0].value
    assert payload["kind"] == "review"
    assert payload["priority"] is None
    assert payload["rationale_vi"] is None


def test_blind_mode_off_output_unchanged(center):
    """Tắt chế độ thì đầu ra giống hệt hiện tại: không có trường mới, không che gì."""
    a = center.ingest(BLIND_P1_A, Channel.ZALO, phone="0900000305")
    view = center.queue()[0]
    assert "blind_pending" not in view
    assert view["priority"] == "P1"
    assert view["rationale_vi"]
    detail = center.incident_detail(a.incident_id, None)
    assert "blind_pending" not in detail
    assert {"TRIAGE"} <= {e["action"] for e in detail["ledger"]}
    state = center.review_graph.get_state({"configurable": {"thread_id": f"review:{a.incident_id}"}})
    assert not state.tasks


def test_blind_assessment_logged_and_disagreement_counted(blind_center, operator, commander):
    center = blind_center
    a = center.ingest(BLIND_P1_A, Channel.ZALO, phone="0900000306").incident_id
    b = center.ingest(BLIND_P1_B, Channel.ZALO, phone="0900000307").incident_id

    # người chọn mức trước; đề xuất chỉ hiện sau đó
    seen = len(list(center.ledger))
    view = center.blind.assess(a, Priority.P2, operator)
    assert view["priority"] == "P1"
    assert view["blind_pending"] is False
    assert view["blind"]["independent"] == "P2"
    assert view["blind"]["system_proposal"] == "P1"
    first = _new_entries(center, seen)[0]
    assert first.action == "BLIND_ASSESSMENT"
    assert (first.actor_kind, first.actor_id) == (ActorKind.HUMAN, operator.actor_id)
    assert first.payload["independent"] == "P2"
    assert "system_proposal" not in first.payload
    assert center.queue()[0]["incident_id"] == b  # ca còn chờ vẫn đứng đầu, ca đã đánh giá hiện mức
    with pytest.raises(ValueError):  # không đánh giá lại sau khi đã thấy đề xuất
        center.blind.assess(a, Priority.P1, operator)
    with pytest.raises(ValueError):  # chưa đánh giá thì không chốt được
        center.blind.finalize(b, "system", "", operator)

    # giữ mức thấp hơn P1 của máy: bắt buộc lý do (POL-001), không lý do thì không ghi gì
    with pytest.raises(PolicyViolationError):
        center.blind.finalize(a, "own", "  ", operator)
    assert not [e for e in center.ledger if e.action == "BLIND_REVEAL"]
    center.blind.finalize(a, "own", "gọi lại: cả nhà đã lên nhà văn hóa thôn", operator)
    assert center.incident(a).triage.category == Priority.P2
    [reveal] = [e for e in center.ledger if e.action == "BLIND_REVEAL"]
    assert reveal.payload == {"system_proposal": "P1", "final": "P2", "agree": False}

    # ca thứ hai: người khớp máy
    center.blind.assess(b, Priority.P1, commander)
    center.blind.finalize(b, "system", "", commander)
    assert center.incident(b).triage.category == Priority.P1

    stats = center.blind.stats()
    assert (stats["n"], stats["agree"], stats["rate"]) == (2, 1, 0.5)
    assert (stats["human_lower"], stats["human_higher"]) == (1, 0)
    assert set(stats) >= {"n", "agree", "rate", "human_lower", "human_higher", "base_accuracy"}
    assert not any(k in json.dumps(stats) for k in (operator.actor_id, commander.actor_id))
    assert center.ledger.verify()


def test_blind_endpoints_roles_and_stats(blind_api):
    iid = submit(blind_api, {"text": BLIND_P1_A, "phone": "0900000308"})["incident_id"]
    path = f"/api/incidents/{iid}/blind-assessment"
    doi_truong = {"X-Actor-Id": "doi-truong-c", "X-Actor-Role": "doi_truong"}
    assert blind_api.post(path, json={"priority": "P2"}, headers=doi_truong).status_code == 403
    r = blind_api.post(path, json={"priority": "P2"}, headers=TRUC)
    assert r.status_code == 200
    assert r.json()["priority"] == "P1"
    assert blind_api.post(path, json={"priority": "P2"}, headers=TRUC).status_code == 409
    own = {"keep": "own", "reason": "gọi lại: đã sang nhà hàng xóm"}
    assert blind_api.post(path + "/final", json=own, headers=TRUC).status_code == 200
    assert blind_api.get("/api/stats/disagreement", headers=TRUC).status_code == 403
    s = blind_api.get("/api/stats/disagreement", headers=CHI_HUY)
    assert s.status_code == 200
    assert (s.json()["n"], s.json()["human_lower"]) == (1, 1)


def test_blind_endpoints_refused_when_mode_off(settings, monkeypatch):
    monkeypatch.setattr(api, "get_settings", lambda: settings)
    with TestClient(api.app) as c:
        iid = submit(c, {"text": BLIND_P1_A})["incident_id"]
        r = c.post(f"/api/incidents/{iid}/blind-assessment", json={"priority": "P2"}, headers=TRUC)
        assert r.status_code == 409


def test_base_accuracy_absent_reports_unmeasured(blind_center, tmp_path):
    base = blind_center.blind.stats()["base_accuracy"]
    assert base == {"measured": False, "label_vi": "chưa đo"}  # không có con số nào
    broken = tmp_path / "base.json"
    broken.write_text("{không phải JSON", encoding="utf-8")
    from cuunan.service.blind import load_base_accuracy

    assert load_base_accuracy(broken) == base
    assert load_base_accuracy(tmp_path / "khong-co.json") == base
    good = {
        "accuracy": 0.85,
        "measured_on": "2026-12-20",
        "n": 40,
        "role": "giu_rieng",
        "ruleset_version": RULESET_VERSION,
        "provider": "none",
        "second_reader": False,
        "notice_vi": "số dựng cho kiểm thử",
    }
    broken.write_text(json.dumps([good | {"accuracy": 1.7}]), encoding="utf-8")
    assert load_base_accuracy(broken) == base  # số ngoài [0, 1] không phải số đo
    broken.write_text(json.dumps([good]), encoding="utf-8")
    got = load_base_accuracy(broken)
    assert (got["measured"], got["accuracy"], got["measured_on"], got["n"]) == (True, 0.85, "2026-12-20", 40)


# --- F13 T043 (AC-F13-25): người sửa số người, nhóm dễ tổn thương, loại nguy hiểm trên sự vụ; tin gốc không đổi.
TWO_PEOPLE = "nhà em ở thôn Mỹ Xuân xã Hòa Thịnh huyện Tây Hòa Phú Yên, nước vào nhà, có 2 người, cần nước uống và mì tôm"
SIX_STUCK = (
    "Cứu với nước lên tới mái rồi, cả nhà 6 người kẹt trên mái ở thôn Mỹ Xuân xã Hòa Thịnh huyện Tây Hòa"
)
EDIT_REASON = "gọi lại: 5 người, có ông 80 tuổi"


def _edit_entries(center, incident_id: str) -> list[DecisionLogEntry]:
    return [e for e in center.ledger.for_incident(incident_id) if e.action == "EDIT_FIELDS"]


def test_edit_fields_logged_and_p1_kept(center, operator):
    from cuunan.domain.enums import Vulnerable

    # 1. Sửa 2 → 5 người và thêm người già: xếp lại theo giá trị mới, tin gốc không đổi, nhật ký có cũ/mới/lý do/mã người.
    a = center.ingest(TWO_PEOPLE, Channel.ZALO, phone="0900000901")
    inc = center.incident(a.incident_id)
    assert (inc.people_count, inc.triage.category) == (2, Priority.P3)
    before = inc.triage
    stored = {m.msg_id: m.text for m in center.store.messages.values()}
    asked = [r.model_copy() for r in inc.requests]

    center.fields.edit(
        a.incident_id, operator, EDIT_REASON, people_count=5, vulnerable=[Vulnerable.NGUOI_GIA]
    )

    inc = center.incident(a.incident_id)
    assert inc.people_count == 5
    assert inc.vulnerable == [Vulnerable.NGUOI_GIA]
    assert inc.triage.criteria["N"] > before.criteria["N"]  # xếp lại theo số người mới
    assert inc.triage.criteria["V"] > before.criteria["V"]  # và theo nhóm dễ tổn thương mới
    assert {m.msg_id: m.text for m in center.store.messages.values()} == stored  # tin gốc không đổi
    assert inc.requests == asked
    edits = {e.payload["field"]: e for e in _edit_entries(center, a.incident_id)}
    assert set(edits) == {"people_count", "vulnerable"}
    assert (edits["people_count"].payload["from"], edits["people_count"].payload["to"]) == (2, 5)
    assert (edits["vulnerable"].payload["from"], edits["vulnerable"].payload["to"]) == ([], ["nguoi_gia"])
    for e in edits.values():
        assert e.payload["reason"] == EDIT_REASON
        assert (e.actor_kind, e.actor_id) == (ActorKind.HUMAN, operator.actor_id)
    assert center.ledger.verify()

    # 2. Sự vụ đang P1: sửa khiến công thức cho mức thấp hơn thì mức vẫn là P1; chỉ người hạ được (bất biến 4).
    b = center.ingest(SIX_STUCK, Channel.ZALO, phone="0900000902")
    assert center.incident(b.incident_id).triage.category == Priority.P1
    seen = len(list(center.ledger))
    center.fields.edit(
        b.incident_id, operator, "gọi lại: chỉ 1 người, đã xuống nhà", people_count=1, hazards=[]
    )
    inc = center.incident(b.incident_id)
    assert inc.triage.category == Priority.P1
    new = _new_entries(center, seen)
    assert not [e for e in new if e.action == "PRIORITY_OVERRIDE"]
    assert {e.payload["field"] for e in new if e.action == "EDIT_FIELDS"} == {"people_count", "hazards"}
    center.set_priority(b.incident_id, Priority.P2, "gọi lại: đã an toàn ở nhà văn hóa", operator)
    assert center.incident(b.incident_id).triage.category == Priority.P2  # người hạ thì được


def test_edit_fields_refusals_leave_no_trace(center, operator, team_lead):
    from cuunan.auth.permissions import RoleDeniedError

    a = center.ingest(TWO_PEOPLE, Channel.ZALO, phone="0900000903")
    iid = a.incident_id
    center.fields.edit(iid, operator, EDIT_REASON, people_count=5)
    seen = len(list(center.ledger))
    keep = center.incident(iid).model_dump()

    with pytest.raises(RoleDeniedError):  # đội trưởng không có quyền sửa trường
        center.fields.edit(iid, team_lead, EDIT_REASON, people_count=7)
    assert [e.action for e in _new_entries(center, seen)] == ["AUTH:TU_CHOI"]
    seen = len(list(center.ledger))
    for kwargs, reason in (
        ({"people_count": 7}, "   "),  # lý do trống
        ({"people_count": 7}, "\u200b\u200b"),  # lý do toàn ký tự vô hình
        ({"people_count": 0}, EDIT_REASON),  # ngoài khoảng 1..500
        ({"people_count": 501}, EDIT_REASON),
        ({"people_count": 5}, EDIT_REASON),  # không có gì để đổi
        ({}, EDIT_REASON),  # không nêu trường nào
    ):
        with pytest.raises(ValueError):
            center.fields.edit(iid, operator, reason, **kwargs)
    assert len(list(center.ledger)) == seen  # từ chối không để lại bản ghi
    assert center.incident(iid).model_dump() == keep

    center.record_callback(iid, CallbackResult.DA_AN_TOAN, "đã an toàn", operator)
    assert center.incident(iid).state == S.RESOLVED
    with pytest.raises(ValueError):  # sự vụ đã đóng thì không sửa
        center.fields.edit(iid, operator, EDIT_REASON, people_count=9)


def test_edit_fields_reason_masked_in_ledger(center, operator):
    a = center.ingest(TWO_PEOPLE, Channel.ZALO, phone="0900000904")
    center.fields.edit(a.incident_id, operator, "gọi lại số 0912345678: 5 người", people_count=5)
    [e] = _edit_entries(center, a.incident_id)
    assert "0912345678" not in e.model_dump_json()


def test_edit_fields_endpoint(api_client):
    iid = submit(api_client, {"text": TWO_PEOPLE})["incident_id"]
    path = f"/api/incidents/{iid}/fields"
    body = {"people_count": 5, "vulnerable": ["nguoi_gia"], "reason": EDIT_REASON}
    doi_truong = {"X-Actor-Id": "doi-truong-c", "X-Actor-Role": "doi_truong"}
    assert api_client.patch(path, json=body, headers=doi_truong).status_code == 403
    assert api_client.patch(path, json=body).status_code == 401
    assert api_client.patch(path, json={**body, "people_count": 0}, headers=TRUC).status_code == 422
    assert api_client.patch(path, json={"reason": EDIT_REASON}, headers=TRUC).status_code == 409
    r = api_client.patch(path, json=body, headers=TRUC)
    assert r.status_code == 200
    assert (r.json()["people_count"], r.json()["vulnerable"]) == (5, ["nguoi_gia"])
    assert api_client.patch(path, json=body, headers=TRUC).status_code == 409  # lần hai không đổi gì
    ledger = api_client.get("/api/ledger", params={"incident_id": iid}).json()
    assert [e["payload"]["field"] for e in ledger if e["action"] == "EDIT_FIELDS"] == [
        "people_count",
        "vulnerable",
    ]


# --- F13 T049 (AC-F13-28): xuất nhãn vận hành từ nhật ký: mỗi lần sửa đúng một dòng, đã che, chưa rà, không vào tập
# đóng băng. Mọi bản ghi do lệnh thật của bộ điều phối ghi ra, không dựng tay.
def test_override_labels_export_masked_and_not_frozen(center, operator, tmp_path, data_dir):
    from cuunan.domain.enums import Vulnerable
    from cuunan.replay.labels import (
        LABEL_STATUS,
        OperatingLabelsRejectedError,
        export_override_labels,
        write_labels_jsonl,
    )
    from cuunan.replay.scenario import load_scenario

    a = center.ingest(NOT_P1, Channel.ZALO, phone="0900000911")  # đổi mức
    center.set_priority(
        a.incident_id, Priority.P1, "gọi lại bà Nguyễn Thị Lan 0912345678: cụ già kẹt", operator
    )
    b = center.ingest(
        SIX_STUCK, Channel.ZALO, phone="0900000912"
    )  # sửa trường (hai trường: hai dòng nhật ký)
    center.fields.edit(
        b.incident_id, operator, EDIT_REASON, people_count=5, vulnerable=[Vulnerable.NGUOI_GIA]
    )
    c = center.ingest(RESHARE, Channel.ZALO)  # bác bỏ: REVIEW -> REJECTED
    center.record_callback(c.incident_id, CallbackResult.SAI_THONG_TIN, "gọi lại: tin sai", operator)
    if center.incident(c.incident_id).state == S.REVIEW:
        center.review(
            c.incident_id,
            ReviewDecision(action="bac_bo", reason="gọi lại: tin sai, không có ai kẹt"),
            operator,
        )
    # gộp tay hai sự vụ rồi tách một tin ra lại, bằng lệnh thật
    d = center.ingest(FLAG_A, Channel.ZALO, phone="0900000913")
    e = center.ingest(FLAG_B, Channel.ZALO, phone="0900000913")
    center.merge_incidents(e.incident_id, d.incident_id, "gọi lại 0987654321: cùng một hộ", operator)
    center.split_report(e.incident_id, d.msg_id, "gọi lại 0987654321: hai hộ khác nhau", operator)

    entries = list(center.ledger)
    labels = export_override_labels(entries)
    human_actions = ("PRIORITY_OVERRIDE", "EDIT_FIELDS", "SPLIT", "MANUAL_MERGE")
    expected = [
        x
        for x in entries
        if x.actor_kind == ActorKind.HUMAN
        and (
            x.action in human_actions
            # bước đóng sự vụ bị gộp là một phần của lệnh gộp, không phải người trực bác bỏ tin
            or (x.action == "STATE:REVIEW->REJECTED" and x.incident_id != d.incident_id)
        )
    ]
    assert len(labels) == len(expected) >= 6
    assert [lb.ledger_seq for lb in labels] == [
        e.seq for e in expected
    ]  # mỗi bản ghi đúng một dòng, theo thứ tự
    assert {lb.kind for lb in labels} == {"DOI_MUC", "BAC_BO", "SUA_TRUONG", "TACH", "GOP"}
    for lb in labels:
        assert lb.status == LABEL_STATUS == "NHAN_VAN_HANH_CHUA_RA"
        assert lb.actor_id
        assert lb.rules_version.startswith("rules-")
    by_kind = {lb.kind: lb for lb in labels}
    assert (by_kind["DOI_MUC"].system_value, by_kind["DOI_MUC"].human_value) == ("P3", "P1")
    assert by_kind["DOI_MUC"].model_version  # phiên bản mô hình của dòng máy đề xuất trước đó
    assert (by_kind["GOP"].system_value, by_kind["GOP"].human_value) == (d.incident_id, e.incident_id)
    assert (by_kind["TACH"].system_value, by_kind["TACH"].human_value) == (e.incident_id, d.msg_id)
    assert [lb.incident_id for lb in labels if lb.kind == "BAC_BO"] == [c.incident_id]
    edits = {lb.field: lb for lb in labels if lb.kind == "SUA_TRUONG"}
    assert (edits["people_count"].system_value, edits["people_count"].human_value) == ("6", "5")
    assert edits["vulnerable"].human_value == "nguoi_gia"

    blob = json.dumps([lb.model_dump(mode="json") for lb in labels], ensure_ascii=False)
    for secret in ("0912345678", "0987654321", "0900000911", "Nguyễn Thị Lan"):
        assert secret not in blob  # không số điện thoại, không họ tên

    # tệp xuất; bộ đánh giá từ chối nạp tập này làm nhãn vàng
    out = tmp_path / "nhan-van-hanh.jsonl"
    assert write_labels_jsonl(labels, out) == len(labels)
    rows = [json.loads(x) for x in out.read_text(encoding="utf-8").splitlines()]
    assert len(rows) == len(labels)
    assert {r["status"] for r in rows} == {"NHAN_VAN_HANH_CHUA_RA"}
    folder = data_dir / "scenarios" / "S-NHAN-VAN-HANH"
    folder.mkdir(parents=True)
    (folder / "messages.jsonl").write_text(
        json.dumps({"msg_id": "m1", "text": "x"}, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    (folder / "labels.jsonl").write_text(out.read_text(encoding="utf-8"), encoding="utf-8")
    with pytest.raises(OperatingLabelsRejectedError):
        load_scenario(data_dir, "S-NHAN-VAN-HANH")


def test_labels_ignore_system_and_incomplete_rows(center):
    from cuunan.replay.labels import export_override_labels

    a = center.ingest(NOT_P1, Channel.ZALO, phone="0900000921")
    assert center.incident(a.incident_id).triage is not None
    assert export_override_labels(list(center.ledger)) == []  # chỉ việc của người mới thành nhãn
    center.ledger.append(
        actor_kind=ActorKind.HUMAN,
        actor_id="truc-xa-b",
        action="EDIT_FIELDS",
        incident_id=a.incident_id,
        payload={},
    )  # bản ghi thiếu trường: bỏ qua, không làm hỏng cả lần xuất
    assert export_override_labels(list(center.ledger)) == []


def test_keeping_the_level_is_not_a_correction_label(center, operator):
    """Duyệt mà giữ nguyên mức vẫn ghi ``PRIORITY_OVERRIDE`` (người nhận quyết định), nhưng không phải lần sửa: máy và
    người cùng một mức thì không có gì để học, đếm vào chỉ làm phồng số lần sửa (F35, F37)."""
    from cuunan.replay.labels import export_override_labels

    kept = center.ingest(NOT_P1, Channel.ZALO, phone="0900000931")
    level = center.incident(kept.incident_id).triage.category
    center.set_priority(kept.incident_id, level, "gọi lại: đúng như máy xếp", operator)
    (entry,) = [e for e in center.ledger if e.action == "PRIORITY_OVERRIDE"]
    assert entry.payload["from"] == entry.payload["to"] == level.value  # bản ghi vẫn có trong nhật ký
    assert export_override_labels(center.ledger) == []

    center.set_priority(kept.incident_id, Priority.P1, "gọi lại: nước lên nhanh", operator)
    (label,) = export_override_labels(center.ledger)
    assert (label.kind, label.system_value, label.human_value) == ("DOI_MUC", level.value, "P1")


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
    assert "POL-024" in str(e.value)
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
    assert "POL-024" in r.text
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
    center.return_to_queue(iid, "đội xã rảnh trở lại", commander)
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
        center.return_to_queue(iid, "thử", operator)
    with pytest.raises(ValueError):
        center.return_to_queue(iid, "   ", commander)
    with pytest.raises(TransitionError):
        center._walk(center.incident(iid), [IncidentState.TRIAGED], SYSTEM, "hệ thống tự trả")
    assert center.incident(iid).state == IncidentState.ESCALATED
    assert not _actions(center, iid, "STATE:ESCALATED->TRIAGED")


# ------------------------------------------------------------------ gộp với F11 T035, F14 US6, F01 US6 (PR #103)
def test_periodic_rescore_pauses_while_automation_stopped(center, clock, operator, commander):
    """AC-F13-21: đang dừng thì vòng chấm lại định kỳ cũng không đổi mức; bật lại thì chấm tiếp."""
    iid = center.ingest(WAITING_P3, Channel.WEB).incident_id
    assert center.incident(iid).triage.category == Priority.P3
    center.automation.stop("mô hình đề xuất sai", operator)
    clock.advance(hours=6)
    center.tick()
    assert center.incident(iid).triage.category == Priority.P3
    center.automation.resume("đã rà soát", commander)
    center.tick()
    assert center.incident(iid).triage.category == Priority.P2


def test_blind_handover_card_hides_system_level(blind_center, operator):
    """AC-F13-18: thẻ chuyển giao không lộ mức và độ tin cậy của máy cho người chưa đánh giá."""
    center = blind_center
    _write_table(center.settings)
    iid = center.ingest(MSG_A, Channel.WEB).incident_id
    recorded = center.record_handover(iid, "115", operator)
    again = center.record_handover(iid, "115", operator)  # bấm lại cũng không được lộ (F12 T049)
    for card in (center.handover_card(iid, operator), recorded, again):
        assert "P1" not in card["summary_vi"]
        assert "Độ tin cậy" not in card["summary_vi"]
    center.blind.assess(iid, Priority.P1, operator)
    assert "Mức: P1" in center.handover_card(iid, operator)["summary_vi"]


def test_blind_on_site_response_hides_system_level(blind_center, operator):
    """AC-F13-18: ghi xác nhận tại chỗ trả về chi tiết sự vụ; người chưa đánh giá không được thấy mức của máy ở đó."""
    center = blind_center
    iid = center.ingest(MSG_A, Channel.WEB).incident_id
    assert center.record_on_site(iid, "to_truong", "đã thấy nước", operator)["priority"] is None


def test_blind_escalation_response_hides_system_level(blind_center, commander):
    """AC-F13-18: kết quả lệnh leo thang và rút leo thang cũng che mức với người chưa đánh giá."""
    center = blind_center
    iid = center.ingest(MSG_A, Channel.WEB).incident_id
    assert center.escalate(iid, "xã hết xuồng", commander)["priority"] is None
    assert center.return_to_queue(iid, "có xuồng rảnh", commander)["priority"] is None


def test_resume_backlog_transition_is_signed_by_the_commander(center, operator, commander):
    """AC-F13-23 cùng bảng tác nhân AC-F01-22: hệ thống không tự đưa REVIEW về TRIAGED, người bật lại đứng tên."""
    center.automation.stop("mô hình đề xuất sai", operator)
    iid = center.ingest(MSG_A, Channel.WEB).incident_id
    assert center.incident(iid).state == S.REVIEW
    center.automation.resume("đã rà soát", commander)
    assert center.incident(iid).state == S.TRIAGED
    moved = _actions(center, iid, "STATE:REVIEW->TRIAGED")
    assert [(e.actor_kind, e.actor_id) for e in moved] == [(ActorKind.HUMAN, commander.actor_id)]


# --- F13 T010: lý do hạ mức có SĐT vẫn che số trong nhật ký, câu lý do còn nguyên. Khóa hành vi.
RAW_PHONE_REASON = "đã gọi 0900000123, người nhà báo an toàn"


def test_reason_phone_not_in_ledger(center, operator):
    a = center.ingest(MSG_A, Channel.WEB)
    assert a.priority == Priority.P1.value

    center.set_priority(a.incident_id, Priority.P2, RAW_PHONE_REASON, operator)

    for entry in center.ledger.for_incident(a.incident_id):
        assert "0900000123" not in entry.model_dump_json()
    [override] = _actions(center, a.incident_id, "PRIORITY_OVERRIDE")
    assert "người nhà báo an toàn" in override.payload["reason"]  # che số, không xóa cả câu


def test_p1_is_not_lowered_when_the_ledger_cannot_record_it(center, commander, monkeypatch):
    """AC-F01-24 cho lệnh đổi mức: nhật ký ghi lỗi (đĩa đầy) thì sự vụ vẫn P1, không có lần hạ mức nào thiếu bản ghi."""
    iid = center.ingest(MSG_A, Channel.ZALO).incident_id
    before = center.incident(iid).triage
    assert before.category == Priority.P1

    def disk_full(entry):
        raise OSError(28, "No space left on device")

    with monkeypatch.context() as m:
        m.setattr(center.ledger, "_commit", disk_full)
        with pytest.raises(OSError, match="No space"):
            center.set_priority(iid, Priority.P2, "người nhà báo đã an toàn", commander)
    assert center.incident(iid).triage == before
    center.set_priority(iid, Priority.P2, "người nhà báo đã an toàn", commander)
    assert center.incident(iid).triage.category == Priority.P2
