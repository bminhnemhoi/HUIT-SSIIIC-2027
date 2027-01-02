"""F32 US3, US4: định tuyến câu trả lời điểm danh (contracts/checkin-flow.md mục "Định tuyến câu trả lời").

"Cần giúp" và câu trả lời khác vào cổng tiếp nhận như tin mới, mang gợi ý của hộ; "Ổn" và "Đã sơ tán" ghi sổ hộ của F38
với nguồn "người dân trả lời". Hộ và khóa liên lạc là tổng hợp.
"""

from __future__ import annotations

import time

import pytest

from cuunan.checkin.replies import parse_checkin_reply
from cuunan.domain.enums import (
    Channel,
    EvidenceType,
    IncidentState,
    LocationResolution,
    Priority,
    SenderKind,
    Vulnerable,
)
from cuunan.domain.households import HouseholdState, StatusSource
from cuunan.domain.models import ReportedLocation
from cuunan.service.households import SAFE_STAY_VALID_FOR
from tests.test_checkin_rounds import CMD, TRUC_ACTOR, entries, homes, sent
from tests.test_household_review import hh

S = HouseholdState


@pytest.mark.parametrize(
    ("text", "want"),
    [
        ("1", "on"),
        (" Ổn ", "on"),
        ("OK", "on"),
        ("vẫn ổn", "on"),
        ("2", "can_giup"),
        ("Cần giúp", "can_giup"),
        ("cuu", "can_giup"),
        ("3", "da_so_tan"),
        ("Đã sơ tán", "da_so_tan"),
        ("so tan roi", "da_so_tan"),
        ("4", None),
        ("15%", None),
        ("", None),
        ("1 nha toi ngap toi mai roi", None),
        ("on " * 20, None),
    ],
)
def test_parse_checkin_reply(text, want):
    assert parse_checkin_reply(text) == want


# ------------------------------------------------------------------ US3: "Cần giúp" thành tin gốc gắn với hộ
def test_need_help_becomes_linked_message(center, checkin_template):
    """AC-F32-03: "2" thành một tin gốc trong kho của cổng, có biên nhận, gắn với hộ, trong ≤ 5 giây [Mục tiêu]."""
    rows = homes(2)
    rid = sent(center, rows)
    n_msgs = len(center.store.messages)
    t = time.perf_counter()
    res = center.receive("2", Channel.SMS, contact_ref="ref-h0000")
    took = time.perf_counter() - t
    assert took <= 5.0
    assert res["kind"] == "intake"
    assert len(center.store.messages) == n_msgs + 1
    msg = center.store.messages[res["msg_id"]]
    assert msg.contact_ref == "ref-h0000"
    assert center.store.msg_to_incident[res["msg_id"]] == res["incident_id"]
    assert res["ticket_code"]
    target = center.checkin.target(rid, "H-0000")
    assert target.result == "can_giup"
    assert target.msg_id == res["msg_id"]
    (reply,) = entries(center, "CHECKIN:REPLY")
    assert reply.payload == {
        "round_id": rid,
        "household_id": "H-0000",
        "result": "can_giup",
        "channel": "sms",
        "late": False,
        "simulated": False,
    }


def test_need_help_uses_household_facts(center, checkin_template):
    """AC-F32-11: "2" không nêu vị trí, từ hộ có tọa độ nhà, có người nằm liệt, trong vùng ngập: sự vụ có vị trí nhà
    nguồn "sổ hộ", có cờ của hộ, bộ quy tắc xếp P1 kèm mã luật, được gắn với hộ, hộ sang "cần hỗ trợ"."""
    bed = hh(
        "B-1",
        contact_ref="ref-b1",
        cannot_self_move=True,
        single_storey=True,
        vulnerable=["nam_liet"],
        members=2,
    )
    sent(center, [bed])
    res = center.receive("2", Channel.SMS, contact_ref="ref-b1")
    inc = center.incident(res["incident_id"])
    assert inc.location.lat == bed.lat
    assert inc.location.lon == bed.lon
    assert inc.location.resolution == LocationResolution.SO_NHA
    assert "sổ hộ" in inc.location.raw_text
    assert Vulnerable.NAM_LIET in inc.vulnerable
    assert inc.people_count == 2
    assert inc.triage is not None
    assert inc.triage.category == Priority.P1
    assert "R_TINH_MANG_KHONG_TU_DI_CHUYEN" in inc.triage.rule_hits
    assert [lk.method for lk in center.households.links_for(inc.incident_id)] == ["diem_danh"]
    assert center.households.current_state("B-1") == S.CAN_HO_TRO
    view = center.incident_detail(inc.incident_id)
    origin = {p["field"]: p["origin"] for p in view["requests"][0]["provenance"]}
    assert origin["vulnerable"] == "so_ho"
    assert origin["people_count"] == "so_ho"


def test_free_text_reply_goes_to_intake(center, checkin_template):
    """AC-F32-12: câu không khớp từ khóa vào cổng như tin mới kèm gợi ý của hộ; F32 không ghi sổ hộ; kết quả "trả lời khác"."""
    rid = sent(center, homes(1))
    res = center.receive("nuoc vo nha roi, ong ba toi khong di duoc", Channel.SMS, contact_ref="ref-h0000")
    assert res["kind"] == "intake"
    assert center.store.messages[res["msg_id"]].contact_ref == "ref-h0000"
    assert center.checkin.target(rid, "H-0000").result == "tra_loi_khac"
    by_reply = [
        e
        for e in entries(center, "HOUSEHOLD:STATUS")
        if e.payload["household_id"] == "H-0000" and e.payload["source"] == StatusSource.DAN_TRA_LOI.value
    ]
    assert by_reply == []
    center.checkin.close(rid, CMD)
    assert center.checkin.summary(rid)["other_reply"] == ["H-0000"]


def test_need_help_merges_with_relative_report(center, checkin_template):
    """AC-F32-13: người thân đã báo về đúng hộ; hộ trả lời "2": gộp vào sự vụ đã có, hoặc gắn cờ "có thể trùng" để người
    chọn; không bao giờ có sự vụ thứ hai lặng lẽ."""
    home = hh("L-1", contact_ref="ref-l1", vulnerable=["nguoi_gia"], members=2)
    sent(center, [home])
    first = center.ingest(
        "Nha me toi o thon 1 xa Hoa Thinh bi ngap, me toi 85 tuoi o nha mot minh, nuoc dang len",
        Channel.ZALO,
        sender_kind=SenderKind.NGUOI_THAN,
        reported_location=ReportedLocation(lat=home.lat, lon=home.lon, source="pin"),
    )
    res = center.receive("2", Channel.SMS, contact_ref="ref-l1")
    if res["incident_id"] != first.incident_id:
        new = center.incident(res["incident_id"])
        assert first.incident_id in [d.incident_id for d in new.possible_duplicates]


# ------------------------------------------------------------------ US4: "Ổn" và "Đã sơ tán" ghi sổ hộ
def test_ok_reply_records_safe_stay(center, checkin_template):
    """AC-F32-14: "1" ghi "ở lại, an toàn" nguồn "người dân trả lời" với hạn của F38; CHECKIN:REPLY không có nguyên văn."""
    rid = sent(center, homes(1))
    n_msgs = len(center.store.messages)
    res = center.receive("Vẫn ổn", Channel.SMS, contact_ref="ref-h0000")
    assert res == {
        "kind": "checkin",
        "round_id": rid,
        "household_id": "H-0000",
        "result": "on",
        "late": False,
    }
    assert len(center.store.messages) == n_msgs  # câu trả lời đã định tuyến không vào hàng đợi xử lý
    last = center.households.history("H-0000")[-1]
    assert last.state == S.O_LAI_AN_TOAN
    assert last.source == StatusSource.DAN_TRA_LOI
    assert last.expires_at == last.at + SAFE_STAY_VALID_FOR
    (reply,) = entries(center, "CHECKIN:REPLY")
    assert "ổn" not in reply.model_dump_json().lower()
    assert reply.payload["result"] == "on"


def test_evacuated_reply_records_evacuated(center, checkin_template):
    """AC-F32-15: "3" ghi "đã sơ tán" nguồn "người dân trả lời", không có hạn."""
    sent(center, homes(1))
    center.receive("3", Channel.SMS, contact_ref="ref-h0000")
    last = center.households.history("H-0000")[-1]
    assert last.state == S.DA_SO_TAN
    assert last.source == StatusSource.DAN_TRA_LOI
    assert last.expires_at is None


def test_ok_reply_with_open_incident_goes_to_review(center, checkin_template):
    """AC-F32-16: hộ có sự vụ mở sau khi đợt đã gửi trả lời "Ổn": hộ giữ "cần hỗ trợ", sự vụ có bằng chứng "người dân
    báo ổn qua điểm danh" và vào hàng chờ duyệt; không sự vụ nào bị đóng tự động."""
    sent(center, homes(1))
    iid, _ = center.create_check_incident("H-0000", TRUC_ACTOR)
    center.receive("1", Channel.SMS, contact_ref="ref-h0000")
    assert center.households.current_state("H-0000") == S.CAN_HO_TRO
    inc = center.incident(iid)
    assert any(e.type == EvidenceType.MAU_THUAN and "báo ổn qua điểm danh" in e.detail for e in inc.evidence)
    assert iid in center.pending_reviews()
    assert inc.state not in {IncidentState.RESOLVED, IncidentState.REJECTED}


def test_later_reply_wins(center, clock, checkin_template):
    """AC-F32-17: "1" rồi mười phút sau "2": câu sau được áp dụng, cả hai có bản ghi, bản tổng kết tính hộ ở "Cần giúp"."""
    rid = sent(center, homes(1))
    center.receive("1", Channel.SMS, contact_ref="ref-h0000")
    clock.advance(minutes=10)
    res = center.receive("2", Channel.SMS, contact_ref="ref-h0000")
    assert res["kind"] == "intake"
    assert res["incident_id"]
    assert [e.payload["result"] for e in entries(center, "CHECKIN:REPLY")] == ["on", "can_giup"]
    assert center.households.current_state("H-0000") == S.CAN_HO_TRO
    center.checkin.close(rid, CMD)
    counts = center.checkin.summary(rid)["counts"]
    assert counts["can_giup"] == 1
    assert counts["on"] == 0


def test_late_reply_within_a_day(center, clock, checkin_template):
    """Trường hợp biên: trả lời sau khi đợt đóng, trong 24 giờ thì vẫn ghi kèm "muộn"; quá 24 giờ thì là tin mới."""
    rid = sent(center, homes(2))
    clock.advance(minutes=61)
    center.tick()
    assert center.checkin.round(rid).state == "da_dong"
    res = center.receive("1", Channel.SMS, contact_ref="ref-h0000")
    assert res["kind"] == "checkin"
    assert res["late"] is True
    assert center.households.current_state("H-0000") == S.O_LAI_AN_TOAN
    clock.advance(hours=24)
    later = center.receive("3", Channel.SMS, contact_ref="ref-h0001")
    assert later["kind"] == "intake"
    assert center.checkin.target(rid, "H-0001").result == "chua_tra_loi"


def test_reply_without_round_is_plain_message(center):
    """Liên hệ chưa được hỏi điểm danh: "1" là tin mới như mọi tin, không ai bị ghi "an toàn"."""
    center.households.load(homes(1))
    res = center.receive("1", Channel.SMS, contact_ref="ref-h0000")
    assert res["kind"] == "intake"
    assert center.households.current_state("H-0000") == S.CHUA_RO


def _answer(center, household_id: str, text: str):
    target = next(t for t in center.checkin._targets.values() if t.household_id == household_id)
    res = center.checkin.receive(text, Channel.SMS, center.now(), contact_ref=target.contact_ref)
    return center.incident(res["incident_id"])


def test_same_answer_from_four_registered_homes_stays_four_incidents(center, clock, checkin_template):
    """Bốn hộ có mã trong sổ trả lời cùng một câu: hệ thống biết là bốn hộ, không đoán bằng chữ rồi gộp làm một."""
    registry = homes(4)
    sent(center, registry)
    seen = []
    for h in registry:
        clock.advance(minutes=1)
        seen.append(_answer(center, h.household_id, "Nha toi nuoc moi toi san, chua sao"))
    assert len({inc.incident_id for inc in seen}) == 4
    # chính hệ thống đã hỏi các số này, nên câu giống nhau không phải một đợt tin dựng sẵn (F10 AC-F10-14)
    assert all(inc.independent_sources == 1 for inc in seen)
    assert not entries(center, "SOURCE_FLAG")
    # một người lạ nhắn trùng câu với hai hộ trả lời cũng chưa đủ thành một đợt
    center.ingest("Nha toi nuoc moi toi san, chua sao", Channel.SMS, phone="0900000999")
    assert not entries(center, "SOURCE_FLAG")


def test_second_answer_from_the_same_home_joins_its_incident(center, clock, checkin_template):
    registry = homes(2)
    sent(center, registry)
    first = _answer(center, "H-0000", "Nha toi nuoc moi toi san, chua sao")
    _answer(center, "H-0001", "Nha toi nuoc moi toi san, chua sao")
    clock.advance(minutes=5)
    assert _answer(center, "H-0000", "Nuoc vao nha roi, xin cho nguoi toi").incident_id == first.incident_id
