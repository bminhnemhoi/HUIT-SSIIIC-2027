"""F20 User Story 1 (GĐ0): bản ghi cuộc gọi tổng hợp đã phiên âm sẵn đi đúng luồng khi phát lại.

Chú thích của tổng đài ("[Cuộc gọi bị ngắt …]", "(ngắt quãng)", …) là lời mô tả cuộc gọi, không phải lời người gọi: nó
không được sinh loại nguy hiểm. Danh sách đóng các chú thích bị bỏ khi so khớp quy tắc nằm ở
``specs/020-voice-intake/contracts/transcript-format.md`` mục 2. Văn bản lưu không đổi. OFFLINE, không mô hình ngôn ngữ.
"""

from __future__ import annotations

import asyncio
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from pathlib import Path

import pytest

from cuunan.domain.enums import Channel, Hazard, IncidentState, Priority, ResultSource, Vulnerable
from cuunan.domain.models import ExtractedRequest, Incident
from cuunan.extraction import rules
from cuunan.extraction.asr import AsrTooLongError, AsrUnavailableError, RawSegment
from cuunan.extraction.transcript import read_turns
from cuunan.intake.worker import IntakeWorker
from cuunan.nlp.normalize import normalize_for_match
from cuunan.replay.scenario import Scenario, ScenarioMessage, load_scenario
from cuunan.service import CommandCenter
from cuunan.service.center import ReviewDecision
from tests.asr_tools import HELP_VOICE, drain, entries, said, send, tone, use_fake
from tests.durable_tools import durable, kill

REPO = Path(__file__).resolve().parents[2]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from eval import grade, provider, run_cases  # noqa: E402

CALL_CASES = run_cases.load_cases(REPO / "eval" / "cases" / "ban-ghi-cuoc-goi.yaml")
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


# --- F20 T016 (AC-F20-12, AC-F20-13): bản ghi cuộc gọi và tin thoại đã thành chữ, chạy trọn luồng tiếp nhận bằng quy tắc.
def _case_param(case):
    defect = case["vars"].get("known_defect")
    marks = (
        [pytest.mark.xfail(strict=True, raises=AssertionError, reason=f"{defect['owner']}: {defect['note']}")]
        if defect
        else []
    )
    return pytest.param(case, id=run_cases.case_id(case), marks=marks)


@pytest.mark.parametrize("case", [_case_param(c) for c in CALL_CASES])
def test_call_transcript_cases(case):
    result = provider.run_case(case["vars"], "none")
    if result.get("schema_error"):
        pytest.fail(result["schema_error"])
    out = grade.plain_outcome(result, case["vars"])
    assert out["pass"], out["reasons"]


# --- F20 T020 (FR-010, research R10): câu hỏi có/không của tổng đài viên chỉ tính khi người gọi xác nhận.
def _call(question: str, answer: str) -> str:
    return f"NG: Nhà tui ở Hòa Thịnh.\nTĐV: {question}\nNG: {answer}"


@pytest.mark.parametrize(
    ("question", "answer", "hurt"),
    [
        ("Trong nhà có ai bị thương không?", "Có.", True),
        ("Trong nhà có ai bị thương không ạ?", "Dạ có anh ơi.", True),
        ("Có ai bị thương hay cần cấp cứu không?", "Dạ có, mà còn nói được.", True),
        ("Có ai bị thương không?", "Hai người.", True),
        ("Có ai bị thương không?", "Ừ, ông nội.", True),
        ("Có ai bị thương không?", "Dạ không.", False),
        ("Có ai bị thương không?", "À không, hai người đều khỏe.", False),
        ("Có ai bị thương không? Nhà mấy người?", "Hai người.", False),
        ("Có ai bị thương không?", "Có ai bị gì đâu.", False),
        ("Có ai bị thương không?", "Dạ... (mất tín hiệu)", False),
        ("Bà còn thở không?", "Không!", True),
        ("Bà còn tỉnh không cô?", "Dạ không.", True),
        ("Bà còn thở không?", "Dạ còn.", False),
        ("Bà còn thở không?", "Không biết nữa.", False),
    ],
)
def test_operator_question_counts_only_when_confirmed(question, answer, hurt):
    assert (Hazard.CAP_CUU_Y_TE in rules.analyse(_call(question, answer)).hazards) is hurt


@pytest.mark.parametrize(
    ("answer", "safe"),
    [
        ("Rồi.", True),
        ("Dạ rồi anh.", True),
        ("Chưa.", False),
        ("Rồi, mà ông nội chưa ra.", False),
        ("Còn một người ở trỏng.", False),
        ("Nhà tui chưa an toàn.", False),
        ("Alo, alo?", False),
    ],
)
def test_good_news_in_a_question_needs_a_full_yes(answer, safe):
    """Tin lành làm thấp mức, nên "đã an toàn chưa?" chỉ thành "đã an toàn" khi người gọi xác nhận trọn vẹn."""
    assert rules.analyse(_call("Mọi người đã an toàn chưa?", answer)).says_already_safe is safe


HURT, STUCK, WATER = "Có ai bị thương không?", "Có ai bị kẹt không?", "Nước tới cổ chưa?"


@pytest.mark.parametrize(
    ("question", "answer"),
    [
        # đáp có, ba miền
        ("Có người bị thương không ạ?", "Ừa."),
        ("Có bị kẹt trong nhà không?", "Dạ bị."),
        ("Nước tới cổ chưa anh?", "Tới rồi."),
        ("Có ai bị thương không cô ơi?", "Có á."),
        ("Có ai bị thương không, chị nói rõ giúp em?", "Dạ có."),
        ("Anh có thấy đường không, nước lên tới cổ chưa?", "Dạ rồi."),
        (STUCK, "Hết cả nhà luôn."),
        (STUCK, "Dạ cả nhà."),
        (STUCK, "Có người kẹt ở đâu đó trong hẻm."),
        # phủ định kép, đáp lại lời vừa đáp
        (HURT, "Không phải không có đâu, có một người."),
        (HURT, "Không... à có, một người."),
        (STUCK, "Không, à mà có, bà ngoại còn trong nhà."),
        (STUCK, "Không phải là không, có hai đứa nhỏ."),
        # đáp không cho câu hỏi tin lành là báo nguy hiểm
        ("Ông cụ có thở không?", "Dạ không."),
        ("Ông cụ có thở được không?", "Dạ hổng."),
        ("Ông cụ thở không?", "Nỏ."),
        ("Ông cụ sao rồi anh?", "Ông nỏ còn thở."),
        ("Bà có tỉnh không?", "Không."),
        ("Nhà mình có ra ngoài được không?", "Dạ không."),
        ("Anh có thoát ra được không?", "Không được."),
        # câu hỏi nêu sẵn sự việc, người gọi nhận
        ("Nước tới cổ rồi hả anh?", "Dạ."),
        ("Nước tới cổ rồi hả anh?", "Dạ đúng rồi."),
        ("Bị kẹt trong nhà phải không anh?", "Dạ."),
        ("Anh đang mắc kẹt trên mái nhà à?", "Ừ."),
        ("Ai bị thương vậy anh?", "Ông nội tui."),
        ("Anh bị kẹt ở đâu?", "Dạ không biết chỗ này là đâu."),
        ("Có mấy người bị kẹt?", "Ba, à nhầm, bốn người."),
    ],
)
def test_a_clear_yes_to_a_danger_question_is_danger(question, answer):
    assert rules.life_danger(_call(question, answer))


@pytest.mark.parametrize(
    ("question", "answer"),
    [
        (HURT, "Nỏ."),
        (HURT, "Nỏ có ai bị thương mô."),
        (HURT, "Có mô."),
        (HURT, "Có đâu anh."),
        (HURT, "Làm chi có."),
        (HURT, "Chả có ai."),
        ("Có ai bị thương không nè?", "Dạ hông."),
        (WATER, "Chưa, mới tới mắt cá."),
        (HURT, "Dạ không, mà có bà già ở chung."),
        ("Bà có khó thở không?", "Dạ không."),
        ("Ông có thở máy không?", "Dạ không."),
        ("Anh ở tỉnh Đắk Lắk phải không?", "Dạ không."),
        # câu hỏi nêu sẵn sự việc, người gọi phủ định, hỏi lại hay chưa đáp
        ("Nước tới cổ rồi hả anh?", "Dạ không, mới tới đầu gối thôi."),
        ("Nước tới cổ rồi hả anh?", "Mới tới đầu gối à."),
        ("Nước tới cổ rồi hả anh?", ""),
        ("Bao nhiêu người bị thương?", "Dạ không có ai."),
        ("Bao nhiêu người bị thương?", "Alo, alo?"),
        ("Bao nhiêu người bị thương?", "Tui không nghe rõ."),
        ("Bị kẹt trong nhà phải không anh?", "Không phải, tui ở ngoài đường."),
        ("Anh đang mắc kẹt trên mái nhà à?", "Không, tui đứng ở đường cái."),
    ],
)
def test_a_question_alone_or_denied_is_never_danger(question, answer):
    assert not rules.life_danger(_call(question, answer))


@pytest.mark.parametrize(
    "answer", ["Còn ông nội trong nhà.", "Chưa.", "Alo?", "Dạ rồi, mà ông nội còn trong nhà."]
)
@pytest.mark.parametrize(
    "question",
    [
        "Mọi người đã an toàn rồi hả anh?",
        "Mọi người đã an toàn rồi phải không?",
        "Mọi người đã an toàn chưa?",
    ],
)
def test_good_news_the_operator_suggests_needs_a_full_yes(question, answer):
    assert not rules.analyse(_call(question, answer)).says_already_safe


def test_read_turns_keeps_everything_else():
    call = (
        "TĐV: Nhà mấy người? Có ai mắc kẹt không?\n[Tổng đài viên giữ máy]\nTĐV: Alo?\n"
        "NG (giọng nữ): Có, hai người. Có ai tới cứu không?\nTĐV: Anh đưa mọi người qua phía xa chỗ lở."
    )
    assert read_turns(call) == call.replace("Có ai mắc kẹt không?", "Có ai mắc kẹt. ")
    for plain in ("Có ai bị thương không?", "NG: có ai bị thương không", "bạn TĐV: hỏi có ai không"):
        assert read_turns(plain) is plain  # không có lượt tổng đài viên thì không đụng tới
    assert (
        len(read_turns("TĐV: " + " " * 50_000 + "không" + " " * 50_000 + "x")) > 0
    )  # không treo vì khoảng trắng dài


# --- US2 (GĐ1): tin thoại qua cổng tiếp nhận. Âm thanh là nốt nhạc, bộ nhận dạng giả trả bản phiên âm viết tay --------
def _incident(center: CommandCenter, msg_id: str) -> Incident:
    return center.incident(center.store.msg_to_incident[msg_id])


def test_offline_voice_note_yields_transcript_and_request(center):
    """AC-F20-01."""
    audio = tone(1)
    use_fake(center, {audio: said("Alo cứu với", (HELP_VOICE, 0.8))})
    got = center.ingest_audio(audio, "audio/wav", phone="0900000321")
    msg = center.store.messages[got.receipt.msg_id]
    assert (got.status, msg.text) == ("dang_xu_ly", "[Tin thoại]"), (
        "ghi nhận và có mã phiếu trước khi phiên âm"
    )
    assert center.ticket_status(got.receipt.ticket_code)["ticket_code"] == got.receipt.ticket_code
    drain(center)

    transcript = center.store.transcripts[msg.msg_id]
    assert [s.confidence for s in transcript.segments] == [0.95, 0.8]
    assert (transcript.source, transcript.synthetic, transcript.placeholder) == (
        ResultSource.LIVE,
        True,
        False,
    )
    assert center.store.messages[msg.msg_id].text == f"Alo cứu với {HELP_VOICE}"
    (ref,) = msg.attachments
    assert transcript.audio_ref == ref
    assert center.audio.get(ref) == audio
    inc = _incident(center, msg.msg_id)
    (req,) = inc.requests
    assert ExtractedRequest.model_validate(req.model_dump()) == req
    assert (req.people_count, req.location.commune_name) == (6, "Xã Hòa Thịnh")
    assert Hazard.NUOC_DANG in req.hazards
    assert inc.triage is not None
    assert inc.triage.category == Priority.P1
    assert center.needs_review.rows("x") == []


def test_operator_question_in_a_recorded_call_is_read_with_its_answer(center):
    """Bản phiên âm biết ai nói đi qua cùng bộ đọc lượt lời như bản ghi văn bản (T020)."""
    audio = tone(2)
    call = [
        RawSegment(0, 4, "Trong nhà có ai bị thương không?", 0.9, speaker="tong_dai_vien"),
        RawSegment(4, 6, "Dạ không.", 0.9, speaker="nguoi_goi"),
        RawSegment(6, 9, "Nhà ở xã Hòa Thịnh, 3 người, nước mới vô sân", 0.9, speaker="nguoi_goi"),
    ]
    use_fake(center, {audio: call})
    msg_id = send(center, audio, Channel.HOTLINE)
    assert center.store.messages[msg_id].text.startswith(
        "TĐV: Trong nhà có ai bị thương không?\nNG: Dạ không."
    )
    assert Hazard.CAP_CUU_Y_TE not in _incident(center, msg_id).hazards


NOT_READY = "Chưa bật nhận dạng giọng nói, tin thoại chờ người nghe"


@pytest.mark.parametrize(
    ("heard", "reason", "reason_vi"),
    [
        ([], "khong_nghe_ra", "Máy chưa nghe ra hết tin thoại; cần người nghe lại"),
        (said("", ""), "khong_nghe_ra", "Máy chưa nghe ra hết tin thoại; cần người nghe lại"),
        (said("...", " . "), "khong_nghe_ra", "Máy chưa nghe ra hết tin thoại; cần người nghe lại"),
        (
            ValueError("lời người gọi 0900000321"),
            "khong_nghe_ra",
            "Máy chưa nghe ra hết tin thoại; cần người nghe lại",
        ),
        (
            AsrTooLongError(),
            "tin_thoai_qua_lon",
            "Tin thoại quá dài hoặc quá lớn, máy chưa nghe; cần người nghe",
        ),
        ("qua_co", "tin_thoai_qua_lon", "Tin thoại quá dài hoặc quá lớn, máy chưa nghe; cần người nghe"),
        ("chua_bat", "chua_bat_nhan_dang", NOT_READY),
        (AsrUnavailableError("hỏng mô hình"), "chua_bat_nhan_dang", NOT_READY),
    ],
    ids=["rong", "chi-tieng-mua", "chi-dau-cham", "loi", "qua-dai", "qua-co", "chua-bat", "mo-hinh-hong"],
)
def test_unrecognised_voice_note_is_kept_for_review(center, caplog, heard, reason, reason_vi):
    """AC-F20-10: không nghe ra vẫn ghi nhận, giữ âm thanh, vào "Cần người xem" với lý do; không sinh ra câu chữ nào."""
    audio = tone(3)
    if heard == "qua_co":
        engine = use_fake(center, {audio: said(HELP_VOICE)}, max_bytes=100)
    elif heard != "chua_bat":
        engine = use_fake(center, {audio: heard})
    msg_id = send(center, audio)

    msg, transcript = center.store.messages[msg_id], center.store.transcripts[msg_id]
    assert msg.text == transcript.text == "[Không nhận dạng được tin thoại, cần nghe lại]"
    assert transcript.placeholder
    assert center.audio.get(msg.attachments[0]) == audio
    (item,) = center.needs_review.rows("x")
    assert (item["reason"], item["reason_vi"]) == (reason, reason_vi)
    inc = _incident(center, msg_id)
    assert inc.incident_id == item["incident_id"]
    assert inc.triage is not None
    assert inc.triage.category == Priority.CHO_NGUOI_DUYET, "chưa nghe được thì chờ người, không xếp mức thấp"
    assert not any(h.startswith("R_TINH_MANG") for h in inc.triage.rule_hits)
    (entry,) = entries(center, "TRANSCRIBE")
    assert (entry["placeholder"], entry["reason"], entry["min_confidence"]) == (True, reason, None)
    assert "0900000321" not in caplog.text
    if heard == "qua_co":
        assert engine.calls == 0


def test_words_typed_with_an_unheard_voice_note_still_count(center):
    """Chưa bật nhận dạng: chữ gửi kèm vẫn được đọc và vẫn ra P1; sự vụ giữ P1 và mang ghi chú cần người nghe."""
    ref = center.audio.put(tone(4), "audio/wav", center.now() + timedelta(days=30))
    msg_id = center.accept(
        "nhà ở xã Hòa Thịnh, nước tới cổ rồi, 3 người",
        Channel.TELEGRAM,
        contact_ref="pii://account/a",
        audio_refs=[ref],
    ).msg_id
    drain(center)
    assert center.store.messages[msg_id].text == (
        "nhà ở xã Hòa Thịnh, nước tới cổ rồi, 3 người\n[Không nhận dạng được tin thoại, cần nghe lại]"
    )
    assert _category(center, msg_id) == Priority.P1
    mark = center.incident_detail(center.store.msg_to_incident[msg_id])["needs_review"]
    assert mark["reason_vi"] == NOT_READY


def test_unheard_note_can_be_heard_later(center, operator):
    """Bật nhận dạng rồi bấm chạy lại: nghe lại chính âm thanh đó, sự vụ cũ được cập nhật, không tạo sự vụ thứ hai."""
    audio = tone(5)
    msg_id = send(center, audio)
    (item,) = center.needs_review.rows("x")
    use_fake(center, {audio: said(HELP_VOICE)})
    center.needs_review.rerun(item["item_id"], operator)
    assert center.store.messages[msg_id].text == HELP_VOICE
    assert _category(center, msg_id) == Priority.P1
    assert len(center.store.incidents) == 1
    assert center.needs_review.rows("x") == []


def test_only_the_first_of_several_voice_notes_is_heard(center, operator):
    use_fake(center, {tone(6): said(HELP_VOICE), tone(7): said("còn một nhà nữa")})
    refs = [center.audio.put(tone(n), "audio/wav", center.now() + timedelta(days=30)) for n in (6, 7)]
    msg_id = center.accept(
        "[Tin thoại]", Channel.TELEGRAM, contact_ref="pii://account/a", audio_refs=refs
    ).msg_id
    drain(center)
    assert center.store.messages[msg_id].text == HELP_VOICE
    (item,) = center.needs_review.rows("x")
    assert item["reason"] == "khong_nghe_ra"
    center.needs_review.rerun(item["item_id"], operator)
    (again,) = center.needs_review.rows("x")
    assert again["reason"] == "khong_nghe_ra", "chạy lại không làm mất tin thoại thứ hai mà chưa ai nghe"


@pytest.mark.parametrize(
    ("how", "typed", "heard", "waiting"),
    [
        ("bac_bo", "nhà ở xã Hòa Thịnh, 3 người", HELP_VOICE, 1),
        ("gop", "nhà ở xã Hòa Thịnh, 3 người", HELP_VOICE, 1),
        ("gop", "nhà ở xã Hòa Thịnh, 3 người", "nhà tui ở xã Hòa Thịnh, xin ít gạo", 0),
        ("gop", "nhà ở xã Hòa Thịnh, nước tới cổ", "", 0),
    ],
    ids=["bac-bo", "gop", "xin-gao", "nguoi-gop-da-doc"],
)
def test_danger_heard_after_the_incident_was_closed_goes_back_to_a_person(
    center, operator, how, typed, heard, waiting
):
    """Người trực đóng hay gộp sự vụ trong lúc máy đang nghe lại: họ chưa biết tin thoại nói gì, nên lời báo nguy hiểm
    nghe được sau đó phải trở lại hàng "Cần người xem", không mất cùng lần chạy lại."""
    ref = center.audio.put(tone(15), "audio/wav", center.now() + timedelta(days=30))
    msg_id = center.accept(typed, Channel.TELEGRAM, contact_ref="pii://account/a", audio_refs=[ref]).msg_id
    drain(center)
    incident_id = center.store.msg_to_incident[msg_id]
    (item,) = center.needs_review.rows("x")
    engine = use_fake(center, {tone(15): said(heard)})
    engine.gate = threading.Event()
    with ThreadPoolExecutor(1) as pool:
        rerun = pool.submit(center.needs_review.rerun, item["item_id"], operator)
        while not engine.calls:
            time.sleep(0.01)
        if how == "gop":
            other = center.ingest("nhà ở xã Sơn Thành, nước vô sân, 2 người", Channel.WEB).incident_id
            center.merge_incidents(other, incident_id, "cùng một nhà", operator)
        else:
            decision = ReviewDecision(action="bac_bo", reason="không liên lạc được")
            center.review(incident_id, decision, operator)
            assert center.incident(incident_id).state == IncidentState.REJECTED
        engine.gate.set()
        with pytest.raises(ValueError):
            rerun.result(20)
    rows = center.needs_review.rows("x")
    assert len(rows) == waiting
    if waiting:
        assert "nước lên tới cổ" in rows[0]["text_redacted"]
        center.needs_review.rerun(rows[0]["item_id"], operator)  # bấm lại thì sự vụ đang giữ tin nhận lời này
        triage = _incident(center, msg_id).triage
        assert triage is not None
        assert triage.category == Priority.P1


def test_low_asr_confidence_keeps_life_rule_and_p1(settings, clock):
    """AC-F20-11: độ tin cậy thấp không làm mất luật tính mạng; độ chắc của phiếu không lớn hơn độ tin cậy của đoạn."""
    seen = {}
    for sure in (0.95, 0.3):
        center = CommandCenter(settings, use_configured_client=False, clock=clock)
        audio = tone(8)
        use_fake(center, {audio: said("alo", ("nước lên tới cổ rồi, nhà ở xã Hòa Thịnh", sure))})
        msg_id = send(center, audio)
        inc = _incident(center, msg_id)
        assert inc.triage is not None
        seen[sure] = (inc.triage.category, _life_rules(center, msg_id), inc.hazards)
        flags = {f.field: f.reason for f in center.store.reread_flags.get(msg_id, ())}
        (extract,) = entries(center, "EXTRACT")
        if sure == 0.3:
            assert inc.requests[0].extraction_confidence <= 0.3
            assert flags["hazard"] == "low_confidence"
            assert extract["capped_by_transcript"] is True
            assert set(extract["reread_fields"]) == set(flags)
        else:
            assert flags == {}
            assert "capped_by_transcript" not in extract
    assert seen[0.95] == seen[0.3]
    assert seen[0.3][0] == Priority.P1
    assert seen[0.3][1]


def test_low_asr_confidence_never_gives_a_lower_level(settings, clock):
    """Ca thường nghe không rõ thì chờ người duyệt; độ tin cậy không bao giờ đưa một ca xuống mức thấp hơn."""
    levels = {}
    for sure in (0.95, 0.3):
        center = CommandCenter(settings, use_configured_client=False, clock=clock)
        audio = tone(9)
        use_fake(center, {audio: said(("nhà ở xã Hòa Thịnh, 3 người, nước mới vô sân", sure))})
        levels[sure] = _category(center, send(center, audio))
    assert levels[0.3] in (levels[0.95], Priority.CHO_NGUOI_DUYET)


def test_danger_at_the_end_of_a_long_note_is_read(center):
    """Hai phút nói dài hơn 2.000 ký tự, mức cắt của tin chữ; câu nguy hiểm ở cuối vẫn phải ra P1."""
    filler = [
        "dạ tui kể anh nghe từ hồi sáng tới giờ mưa hoài không có ngớt, bà con trong xóm ai cũng lo hết trơn"
    ] * 23
    audio = tone(14)
    use_fake(center, {audio: said("nhà tui ở xã Hòa Thịnh", *filler, "giờ nước lên tới cổ rồi", each_s=4.8)})
    msg_id = send(center, audio)
    assert len(center.store.messages[msg_id].text) > center.settings.intake_extract_max_chars
    assert _category(center, msg_id) == Priority.P1
    assert entries(center, "MSG:TRUNCATED") == []


# --- số điện thoại đọc bằng lời (AC-F20-20)
@pytest.mark.parametrize(
    "parts",
    [
        ("gọi tui số không chín không không không không không một hai ba, nhà ở xã Hòa Thịnh",),
        ("gọi tui số không chín không không", "không không không", "một hai ba nghe, nhà ở xã Hòa Thịnh"),
        ("số 0900", "000 123 nghe"),
    ],
    ids=["mot-doan", "ba-doan", "chu-so-hai-doan"],
)
def test_spoken_phone_is_masked_everywhere(center, parts):
    audio = tone(10)
    use_fake(center, {audio: said(*parts)})
    msg_id = send(center, audio)
    msg, transcript = center.store.messages[msg_id], center.store.transcripts[msg_id]
    assert msg.text.count("[SĐT]") == 1
    assert "một hai ba" not in transcript.model_dump_json()
    assert "123" not in " ".join(s.text for s in transcript.segments)
    assert msg.contact_ref is not None
    assert center.vault.reveal(msg.contact_ref) == "0900000123", "người trực vẫn gọi lại được"
    ledger = "".join(e.model_dump_json() for e in center.ledger)
    assert "0900000123" not in ledger
    assert "Hòa Thịnh" not in ledger or "xã Hòa Thịnh" not in ledger


def test_only_segments_that_share_a_number_are_joined(center):
    audio = tone(11)
    use_fake(
        center,
        {audio: said("alo cứu với", "số không chín không không", "không không không một hai ba", "ba người")},
    )
    transcript = center.store.transcripts[send(center, audio)]
    assert [s.text for s in transcript.segments] == ["alo cứu với", "số [SĐT]", "ba người"]
    assert (transcript.segments[1].start_s, transcript.segments[1].end_s) == (5, 15)


# --- phiên âm lâu không giữ tin chữ
def test_slow_transcription_does_not_hold_back_a_written_message(center):
    audio = tone(12)
    engine = use_fake(center, {audio: said(HELP_VOICE)})
    engine.gate = threading.Event()
    voice = center.ingest_audio(audio, "audio/wav").receipt.msg_id
    text = center.accept(
        "nhà ở xã Hòa Thịnh, nước tới cổ rồi, 3 người", Channel.WEB, phone="0900000333"
    ).msg_id
    with ThreadPoolExecutor(1) as pool:
        listening = pool.submit(center.run_once, voice=True)
        try:
            assert center.run_once(voice=False) is not None
            assert _category(center, text) == Priority.P1
            assert voice not in center.store.msg_to_incident
        finally:
            engine.gate.set()
        assert listening.result(20) is not None
    assert _category(center, voice) == Priority.P1


def test_the_worker_hears_voice_notes(center):
    """Tiến trình nền có hai làn; thiếu làn tin thoại thì tin nằm trong hàng mà không ai biết."""
    use_fake(center, {tone(16): said(HELP_VOICE)})
    msg_id = center.ingest_audio(tone(16), "audio/wav").receipt.msg_id

    async def work() -> None:
        worker = IntakeWorker(center)
        running = asyncio.create_task(worker.run())
        for _ in range(500):
            if msg_id in center.store.msg_to_incident:
                break
            await asyncio.sleep(0.02)
        worker.stop()
        await running

    asyncio.run(work())
    assert _category(center, msg_id) == Priority.P1


def test_voice_note_left_by_a_crash_does_not_hold_back_new_messages(settings, clock):
    first = CommandCenter(durable(settings), use_configured_client=False, clock=clock)
    left = first.ingest_audio(tone(17), "audio/wav").receipt.msg_id
    kill(first)
    second = CommandCenter(durable(settings), use_configured_client=False, clock=clock)
    try:
        engine = use_fake(second, {tone(17): said(HELP_VOICE)})
        engine.gate = threading.Event()
        with ThreadPoolExecutor(2) as pool:
            resuming = pool.submit(second.resume_interrupted)
            try:
                while not engine.calls:
                    time.sleep(0.01)
                new = pool.submit(second.ingest, "nhà ở xã Sơn Thành, nước tới cổ rồi, 3 người", Channel.WEB)
                assert new.result(5).incident_id
                assert left not in second.store.msg_to_incident
            finally:
                engine.gate.set()
            assert resuming.result(20) == 1
    finally:
        kill(second)


def test_voice_note_left_by_a_crash_is_transcribed_after_restart(settings, clock):
    audio = tone(13)
    first = CommandCenter(durable(settings), use_configured_client=False, clock=clock)
    use_fake(first, {audio: said(HELP_VOICE)})
    msg_id = first.ingest_audio(audio, "audio/wav").receipt.msg_id
    kill(first)
    second = CommandCenter(durable(settings), use_configured_client=False, clock=clock)
    try:
        use_fake(second, {audio: said(HELP_VOICE)})
        assert second.resume_interrupted() == 1
        assert second.store.messages[msg_id].text == HELP_VOICE
        assert _category(second, msg_id) == Priority.P1
    finally:
        kill(second)
