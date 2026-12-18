"""F20 User Story 1 (GĐ0): bản ghi cuộc gọi tổng hợp đã phiên âm sẵn đi đúng luồng khi phát lại.

Chú thích của tổng đài ("[Cuộc gọi bị ngắt …]", "(ngắt quãng)", …) là lời mô tả cuộc gọi, không phải lời người gọi: nó
không được sinh loại nguy hiểm. Danh sách đóng các chú thích bị bỏ khi so khớp quy tắc nằm ở
``specs/020-voice-intake/contracts/transcript-format.md`` mục 2. Văn bản lưu không đổi. OFFLINE, không mô hình ngôn ngữ.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from cuunan.domain.enums import Channel, Hazard, Priority, Vulnerable
from cuunan.extraction import rules
from cuunan.nlp.normalize import normalize_for_match
from cuunan.replay.scenario import Scenario, ScenarioMessage, load_scenario
from cuunan.service import CommandCenter

REPO = Path(__file__).resolve().parents[2]
S1_ID = "S1-dong-dak-lak-2025-11"
HEADER = "DỮ LIỆU TỔNG HỢP"
CALL_IDS = ("S1-0008", "S1-0019", "S1-0022", "S1-0026", "S1-0030", "S1-0043", "S1-0046", "S1-0061")
# Hai tin duy nhất của S1 mà chú thích sinh ra cap_cuu_y_te ("ngắt" trong "(ngắt quãng)" và "[Cuộc gọi bị ngắt …]")
ANNOTATION_ONLY_MEDICAL = ("S1-0008", "S1-0022")


@pytest.fixture(scope="module")
def s1() -> Scenario:
    return load_scenario(REPO / "data", S1_ID)


def _by_id(s1: Scenario) -> dict[str, ScenarioMessage]:
    return {m.msg_id: m for m in s1.messages}


def _ingest(center: CommandCenter, m: ScenarioMessage, channel: Channel | None = None) -> str:
    """Tiêm một tin S1 vào bàn trực; trả mã tin hệ thống cấp."""
    r = center.ingest(m.text, channel or m.channel, sender_kind=m.sender_kind, source_ref=m.msg_id)
    return r.msg_id


def _life_rules(center: CommandCenter, msg_id: str) -> list[str]:
    [inc] = [i for i in center.store.incidents.values() if any(q.report_id == msg_id for q in i.requests)]
    assert inc.triage is not None
    return [h for h in inc.triage.rule_hits if h.startswith("R_TINH_MANG")]


def _category(center: CommandCenter, msg_id: str) -> Priority:
    [inc] = [i for i in center.store.incidents.values() if any(q.report_id == msg_id for q in i.requests)]
    assert inc.triage is not None
    return inc.triage.category


def test_s1_has_exactly_eight_call_transcripts(s1):
    calls = [
        m.msg_id for m in s1.messages if m.origin_channel == Channel.HOTLINE
    ]  # kênh gốc trong tệp kịch bản
    assert tuple(calls) == CALL_IDS
    assert all(HEADER in _by_id(s1)[i].text for i in CALL_IDS)


# --- F20 T004 (AC-F20-04, khóa hành vi): 8 bản ghi cuộc gọi cho 8 phiếu, qua kênh tổng đài và qua kênh phát lại.
@pytest.mark.parametrize("channel", [Channel.HOTLINE, Channel.REPLAY])
def test_s1_call_transcripts_each_yield_one_request(center, s1, channel):
    msgs = _by_id(s1)
    ids = [_ingest(center, msgs[i], channel) for i in CALL_IDS]

    assert len(set(ids)) == 8
    incidents = list(center.store.incidents.values())
    for msg_id in ids:
        reqs = [(inc.incident_id, q) for inc in incidents for q in inc.requests if q.report_id == msg_id]
        assert len(reqs) == 1, msg_id  # đúng một phiếu, nằm trong đúng một sự vụ
        assert reqs[0][1].source.value == "rules"
        assert reqs[0][1].channel == channel
        assert HEADER in center.store.messages[msg_id].text  # dòng đầu không bao giờ bị xóa khỏi văn bản lưu
    actions = [e.action for e in center.ledger]
    assert actions.count("MSG:RECEIVED") == 8
    assert actions.count("EXTRACT") == 8


# --- F20 T005 (AC-F20-05): chú thích cuộc gọi không sinh cấp cứu y tế; nguy hiểm thật trong lời người gọi vẫn còn.
def test_call_annotations_do_not_create_medical_emergency(center, s1):
    msgs = _by_id(s1)
    a = _ingest(center, msgs["S1-0008"])
    b = _ingest(center, msgs["S1-0022"])
    req_a = center._requests[a]
    req_b = center._requests[b]

    assert Hazard.CAP_CUU_Y_TE not in req_a.hazards
    assert Hazard.NUOC_DANG in req_a.hazards
    assert Vulnerable.NAM_LIET in req_a.vulnerable

    assert Hazard.CAP_CUU_Y_TE not in req_b.hazards
    assert Hazard.SAT_LO in req_b.hazards
    assert Vulnerable.TRE_EM in req_b.vulnerable
    assert req_b.people_count == 6

    # vẫn có luật tính mạng, nhưng không phải luật cấp cứu y tế
    for msg_id in (a, b):
        life = _life_rules(center, msg_id)
        assert life
        assert "R_TINH_MANG_CAP_CUU_Y_TE" not in life
        assert _category(center, msg_id) == Priority.P1

    # văn bản lưu không đổi: chú thích chỉ bị bỏ khi so khớp quy tắc
    assert "(ngắt quãng)" in center.store.messages[a].text
    assert "[Cuộc gọi bị ngắt sau 37 giây]" in center.store.messages[b].text
    assert HEADER in center.store.messages[a].text
    assert HEADER in center.store.messages[b].text


# --- F20 T006 (AC-F20-06, khóa hành vi): bỏ chú thích chỉ đổi kết quả của đúng hai tin S1.
def test_annotation_strip_changes_only_two_s1_messages(center, s1, monkeypatch):
    msgs = _by_id(s1)
    # "(giọng người lớn tuổi)" và "[Tổng đài viên giữ máy …]" không thuộc danh sách: S1-0043 giữ người già và P1
    old = _ingest(center, msgs["S1-0043"])
    assert Vulnerable.NGUOI_GIA in center._requests[old].vulnerable
    assert _category(center, old) == Priority.P1
    # cấp cứu y tế nằm trong lời người gọi ("đau bụng sanh", "chảy máu") thì còn, dù có "[Cuộc gọi bị ngắt …]"
    for sid in ("S1-0019", "S1-0061"):
        mid = _ingest(center, msgs[sid])
        assert Hazard.CAP_CUU_Y_TE in center._requests[mid].hazards, sid
        assert _category(center, mid) == Priority.P1, sid

    others = [m for m in s1.messages if m.msg_id not in ANNOTATION_ONLY_MEDICAL]
    assert len(others) == 75
    stripped = {m.msg_id: rules.analyse(m.text) for m in others}
    monkeypatch.setattr(rules, "strip_call_annotations", lambda text: text)
    for m in others:
        assert rules.analyse(m.text) == stripped[m.msg_id], m.msg_id


def test_strip_call_annotations_closed_list():
    from cuunan.extraction.transcript import strip_call_annotations

    text = (
        "[Bản ghi cuộc gọi – chuyển giọng nói thành văn bản – DỮ LIỆU TỔNG HỢP]\n"
        "NG (giọng người lớn tuổi): Gần cầu... (Mất Tín Hiệu) (tiếng ồn) (nhiễu) (tín hiệu chập chờn) (ngắt quãng)\n"
        "[Cuộc gọi bị ngắt sau 37 giây]\n[CUỘC GỌI KẾT THÚC sau 1 phút]\n"
        "[Cuộc gọi kéo dài 19 giây; gọi lại không liên lạc được]\n[Tổng đài viên giữ máy]\n[Cuộc gọi tiếp tục]"
    )
    out = strip_call_annotations(text)
    for gone in ("Bản ghi cuộc gọi", "tín hiệu", "tiếng ồn", "nhiễu", "ngắt", "kết thúc"):
        assert gone not in out.lower(), gone
    # ngoài danh sách thì giữ nguyên
    for kept in (
        "NG (giọng người lớn tuổi): Gần cầu...",
        "[Cuộc gọi kéo dài 19 giây; gọi lại không liên lạc được]",
        "[Tổng đài viên giữ máy]",
        "[Cuộc gọi tiếp tục]",
    ):
        assert kept in out, kept
    # chỉ khớp đúng dấu nhiễu đứng riêng trong ngoặc, không đụng lời người gửi
    assert (
        strip_call_annotations("gọi cho bà thì (mất tín hiệu từ sáng)")
        == "gọi cho bà thì (mất tín hiệu từ sáng)"
    )
    plain = "Cứu với nước lên tới mái rồi"
    assert strip_call_annotations(plain) is plain


# --- F20 T007 (AC-F20-07): cuộc gọi đến sau ("nước rút bớt") không hạ P1 của cuộc gọi trước.
# Spec ghi xfail(strict=True) chờ sàn P1 của F01; sàn đó đã vào feat/khung-du-an (D1, #46: _retriage + _hold_p1), nên
# kiểm thử chạy thẳng, không đánh xfail.
FIRST_CALL = (
    "[Bản ghi cuộc gọi – chuyển giọng nói thành văn bản – DỮ LIỆU TỔNG HỢP]\n"
    "TĐV: Tổng đài xin nghe.\n"
    "NG: Bà ngoại tui 82 tuổi ở một mình, nước lên tới giường rồi, nhà ở thôn Mỹ Xuân xã Hòa Thịnh huyện Tây Hòa.\n"
    "TĐV: Số điện thoại người ở nhà?\n"
    "NG: 0900000412."
)
LATER_CALL = (
    "[Bản ghi cuộc gọi – chuyển giọng nói thành văn bản – DỮ LIỆU TỔNG HỢP]\n"
    "NG: Dạ nước rút bớt rồi anh ơi, nhà ở thôn Mỹ Xuân xã Hòa Thịnh, số 0900000412, mà bà ngoại vẫn... (mất tín hiệu)"
)


def test_later_call_transcript_never_lowers_p1(center, clock):
    assert "ngat" not in normalize_for_match(FIRST_CALL)  # P1 không dựa vào chữ "ngắt"
    first = center.ingest(FIRST_CALL, Channel.HOTLINE)
    inc = center.incident(first.incident_id)
    assert inc.triage is not None
    assert inc.triage.category == Priority.P1
    assert any(h.startswith("R_TINH_MANG") for h in inc.triage.rule_hits)
    state_before = inc.state

    clock.advance(minutes=20)
    later = center.ingest(LATER_CALL, Channel.HOTLINE)
    assert later.merged
    assert later.incident_id == first.incident_id  # cùng thôn, cùng số: hai tin thật sự gộp

    inc = center.incident(first.incident_id)
    assert inc.triage is not None
    assert inc.triage.category == Priority.P1
    assert inc.state == state_before
    blocks = [
        e
        for e in center.ledger.for_incident(first.incident_id)
        if e.action == "POLICY:CHAN" and any(r["rule_id"] == "POL-001" for r in e.payload["rules"])
    ]
    assert len(blocks) == 1  # nhật ký có đề xuất hạ của hệ thống, bị POL-001 chặn
    held = [
        e
        for e in center.ledger.for_incident(first.incident_id)
        if e.action == "TRIAGE" and "p1_held" in e.payload
    ]
    assert held
