"""F20 User Story 3 (GĐ1): cờ "đọc lại" cho trường nghe không chắc (T027, T028, T031).

Bản phiên âm dựng tay, độ tin cậy định sẵn, không cần bộ nhận dạng. Mọi số điện thoại là số giả 0900000xxx.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from cuunan.api import main
from cuunan.domain.enums import Channel, Hazard, IncidentState, Priority, ResultSource, Vulnerable
from cuunan.domain.models import RereadFlag, Transcript
from cuunan.extraction.reread import critical_confidence, reread_flags
from cuunan.policy import PolicyViolationError
from cuunan.replay.labels import export_override_labels
from cuunan.replay.scenario import load_scenario
from cuunan.service import CommandCenter
from tests.asr_tools import said, send, tone, use_fake

REPO = Path(__file__).resolve().parents[2]
BELOW = 0.6
S1 = {m.msg_id: m for m in load_scenario(REPO / "data", "S1-dong-dak-lak-2025-11").messages}


def voice(*segments: tuple[str, float] | tuple[str, float, str]) -> Transcript:
    """Tin thoại tổng hợp: mỗi đoạn hai giây; chữ rỗng là đoạn không rõ lời."""
    rows: list[dict[str, Any]] = [
        {
            "start_s": 2.0 * i,
            "end_s": 2.0 * i + 2,
            "text": s[0],
            "confidence": s[1],
            "speaker": s[2] if len(s) > 2 else "nguoi_goi",
            "unclear": not s[0],
        }
        for i, s in enumerate(segments)
    ]
    return Transcript.model_validate(
        {
            "msg_id": "m",
            "duration_s": 2.0 * len(rows),
            "segments": rows,
            "engine": "fake",
            "model_version": "fake@1",
            "params_version": "p1",
            "source": ResultSource.LIVE,
            "synthetic": True,
        }
    )


def flags_of(center: CommandCenter, said: str | Transcript) -> dict[str, RereadFlag]:
    transcript = said if isinstance(said, Transcript) else None
    text = said.text if isinstance(said, Transcript) else said
    msg_id = center.ingest(text, Channel.WEB).msg_id
    found = reread_flags(
        center.store.messages[msg_id].text, center._requests[msg_id], transcript, below=BELOW
    )
    assert len({f.field for f in found}) == len(found)  # mỗi trường tối đa một cờ
    return {f.field: f for f in found}


# --- T027 (AC-F20-03, AC-F20-14) ------------------------------------------------------------------------------------
def test_low_confidence_people_count_is_flagged(center):
    said = voice(("Nhà tui ở thôn Mỹ Xuân xã Hòa Thịnh", 0.93), ("nhà có sáu người", 0.47))
    flags = flags_of(center, said)
    flag = flags["people_count"]
    assert (flag.reason, flag.heard, flag.chosen) == ("low_confidence", ["6"], "6")
    assert flag.segment_index == [1]
    assert flag.status == "open"
    assert set(flags) == {"people_count"}  # đoạn địa chỉ nghe rõ thì không có cờ

    clear = voice(("Nhà tui ở thôn Mỹ Xuân xã Hòa Thịnh", 0.93), ("nhà có sáu người", BELOW))
    assert flags_of(center, clear) == {}


def test_low_confidence_words_split_over_two_segments(center):
    flags = flags_of(center, voice(("nước lên tới", 0.9), ("cổ rồi anh ơi", 0.4)))
    assert flags["hazard"].reason == "low_confidence"
    assert flags["hazard"].segment_index == [0, 1]
    assert "mac_ket" in flags["hazard"].heard


def test_age_and_vulnerable_group_are_flagged(center):
    flags = flags_of(center, voice(("nước vô nhà", 0.9), ("bà già tám mươi tuổi", 0.3)))
    assert flags["age"].heard == ["80"]
    assert flags["vulnerable"].heard == ["nguoi_gia"]


def test_self_correction_shows_both_values(center):
    msg_id = center.ingest(S1["S1-0022"].text, Channel.HOTLINE).msg_id
    assert center._requests[msg_id].people_count == 6
    flag = next(f for f in center.store.reread_flags[msg_id] if f.field == "people_count")
    assert (flag.reason, flag.heard, flag.chosen) == ("self_correction", ["5", "6"], "6")


@pytest.mark.parametrize(
    ("said", "field", "heard"),
    [
        ("NG: Nhà năm người, à nhầm, bốn người", "people_count", ["5", "4"]),
        ("NG: không phải năm người mà là sáu người", "people_count", ["5", "6"]),
        ("NG: nhà ba, à không, một người thôi", "people_count", ["3", "1"]),
        ("NG: bà nội bảy mươi à không tám mươi tuổi", "age", ["70", "80"]),
        ("NG: nhà tui ở thôn Mỹ Xuân, à nhầm, thôn Mỹ Phú", "location", ["thôn Mỹ Xuân", "thôn Mỹ Phú"]),
    ],
)
def test_ways_to_correct_oneself(center, said, field, heard):
    flags = flags_of(center, said)
    assert flags[field].reason == "self_correction"
    assert flags[field].heard == heard
    assert set(flags) == {field}


def test_two_household_counts_are_flagged_but_parts_are_not(center):
    two = flags_of(center, "NG: Nhà tui năm người.\nTĐV: Mấy người anh?\nNG: Bốn người.")
    assert (two["people_count"].reason, two["people_count"].heard) == ("conflicting_values", ["5", "4"])
    assert flags_of(center, "NG: Nhà ba người, hai người kia ra được rồi, có 2 người già.") == {}
    # số trong câu hỏi của tổng đài viên không phải lời người gọi
    assert flags_of(center, "TĐV: Năm người phải không?\nNG: Sáu người.") == {}


def test_typed_message_is_never_flagged(center):
    assert flags_of(center, "Nhà tui năm, à không, sáu người (nhiễu) ở thôn Mỹ Xuân") == {}


def test_flag_never_changes_priority(settings, clock, monkeypatch):
    def outcome() -> list[Any]:
        c = CommandCenter(settings, clock=clock)
        for sid in ("S1-0008", "S1-0019", "S1-0022", "S1-0026"):
            c.ingest(S1[sid].text, Channel.HOTLINE)
        flagged = sum(len(f) for f in c.store.reread_flags.values())
        triages = [i.triage for i in c.store.incidents.values() if i.triage]
        return [flagged, [(t.category, t.urgency, t.criteria, t.rule_hits, t.rationale_vi) for t in triages]]

    with_flags = outcome()
    monkeypatch.setattr("cuunan.service.voice.reread_flags", lambda *a, **k: [])
    without = outcome()
    assert with_flags[0] >= 4
    assert without[0] == 0
    assert with_flags[1] == without[1]


def test_triage_never_reads_flags():
    for path in (REPO / "backend" / "src" / "cuunan" / "triage").glob("*.py"):
        assert not re.search(r"reread|transcript", path.read_text(encoding="utf-8")), path.name


def test_flagging_failure_never_loses_the_message(center, monkeypatch):
    def broken(*_: Any, **__: Any) -> list[RereadFlag]:
        raise RuntimeError("hỏng")

    monkeypatch.setattr("cuunan.service.voice.reread_flags", broken)
    got = center.ingest(S1["S1-0026"].text, Channel.HOTLINE)
    assert center.incident(got.incident_id).triage.category == Priority.P1


# --- T028 (AC-F20-15) -----------------------------------------------------------------------------------------------
QUESTIONS = ["Ai đang gặp nạn?", "Ở đâu, gần mốc nào?", "Mấy người?", "Nguy hiểm gì ngay lúc này?"]


def test_noisy_location_flagged_not_guessed(center):
    got = center.ingest(S1["S1-0026"].text, Channel.HOTLINE)
    inc = center.incident(got.incident_id)
    assert inc.triage is not None
    assert (inc.triage.category, inc.state) == (Priority.P1, IncidentState.NEED_INFO)
    assert inc.location.commune_code is None
    assert inc.location.lat is None

    detail = center.incident_detail(got.incident_id)
    [row] = detail["requests"]
    [flag] = [f for f in row["reread"] if f["field"] == "location"]
    assert flag["reason"] == "noise_adjacent"
    assert flag["heard"] == ["Phú", "gần cái"]
    assert flag["chosen"] is None
    assert flag["status"] == "open"
    assert detail["callback_questions"] == QUESTIONS
    # đội cứu hộ không thấy mảnh lời nói của người dân
    hidden = center.incident_detail(got.incident_id, show_text=False)
    assert "reread" not in hidden["requests"][0]


def test_unclear_segment_next_to_an_address_is_flagged(center):
    said = voice(("nhà tui ở thôn Mỹ Xuân", 0.9), ("", 0.1), ("nước lên tới giường rồi", 0.9))
    flags = flags_of(center, said)
    assert flags["location"].reason == "noise_adjacent"
    assert flags["location"].segment_index == [0]


def test_no_flag_no_questions(center):
    got = center.ingest("NG: Nhà tui ở thôn Mỹ Xuân xã Hòa Thịnh, nước lên tới giường rồi", Channel.HOTLINE)
    detail = center.incident_detail(got.incident_id)
    assert detail["requests"][0]["reread"] == []
    assert "callback_questions" not in detail


# --- chặn trên độ chắc của phiếu (T021 dùng) ------------------------------------------------------------------------
def test_critical_confidence_is_the_lowest_of_segments_that_matter():
    said = voice(
        ("alo alo", 0.1),
        ("nhà có sáu người", 0.7),
        ("nước lên tới giường", 0.5),
        ("Năm người hả anh?", 0.2, "tong_dai_vien"),
    )
    assert critical_confidence(said) == 0.5
    assert critical_confidence(voice(("alo alo", 0.1))) is None


# --- T029 (AC-F20-16): chỉ thao tác của người gỡ được cờ ------------------------------------------------------------
def statuses(center, msg_id: str) -> dict[str, str]:
    return {f.field: f.status for f in center.store.reread_flags[msg_id]}


def edits(center) -> list[Any]:
    return [e for e in center.ledger if e.action == "EDIT_FIELDS"]


@pytest.fixture
def heard(center):
    """Tin thoại nghe không chắc: số người, nhóm, nguy hiểm và vị trí đều có cờ; P1 vì nước tới cổ."""
    audio = tone(1)
    line = ("nhà ở xã Hòa Thịnh có năm à không sáu người, bà già tám mươi tuổi, nước lên tới cổ rồi", 0.4)
    use_fake(center, {audio: said(line)})
    msg_id = send(center, audio)
    assert set(statuses(center, msg_id)) == {"people_count", "location", "age", "hazard", "vulnerable"}
    return msg_id


def test_reread_flag_cleared_only_by_human_edit(center, operator, heard):
    inc = center.incident(center.store.msg_to_incident[heard])
    transcript, message = center.store.transcripts[heard], center.store.messages[heard]
    before = inc.people_count

    # xác nhận đúng giá trị đang có
    reason = "đã đọc lại với người gọi 0900000456"
    center.fields.edit(inc.incident_id, operator, reason, confirmed=["people_count"])
    assert statuses(center, heard)["people_count"] == "confirmed"
    (entry,) = edits(center)
    assert (entry.actor_id, entry.incident_id) == (operator.actor_id, inc.incident_id)
    assert entry.payload == {
        "field": "people_count",
        "from": before,
        "to": before,
        "reason": "đã đọc lại với người gọi [SĐT]",
        "role": "truc_xa",
        "confirmed": "people_count",
    }

    # sửa thành giá trị khác: người già nằm trong nhóm, nên cờ tuổi cũng được gỡ
    center.fields.edit(
        inc.incident_id, operator, "hỏi lại: có thêm trẻ nhỏ", vulnerable=[*inc.vulnerable, Vulnerable.TRE_EM]
    )
    assert statuses(center, heard) == {
        "people_count": "confirmed",
        "vulnerable": "corrected",
        "age": "corrected",
        "hazard": "open",
        "location": "open",
    }
    assert "confirmed" not in edits(center)[-1].payload

    # vị trí: ghim lại, hoặc xác nhận; nhật ký chỉ có mã xã
    center.fields.edit(inc.incident_id, operator, "đã đọc lại địa chỉ", confirmed=["location"])
    assert edits(center)[-1].payload["to"] == inc.location.commune_code
    assert statuses(center, heard)["location"] == "confirmed"
    assert "callback_questions" not in center.incident_detail(inc.incident_id)

    # bản phiên âm, âm thanh, văn bản tin không đổi
    assert center.store.transcripts[heard] is transcript
    assert center.store.messages[heard] is message
    assert center.audio.get(message.attachments[0]) == tone(1)


def test_removing_the_heard_danger_does_not_lower_p1(center, operator, heard):
    """Người trực thấy máy nghe nhầm "tới cổ" và bỏ nguy hiểm: mức vẫn P1 cho tới khi có người hạ, có lý do (POL-001)."""
    incident_id = center.store.msg_to_incident[heard]
    center.fields.edit(incident_id, operator, "người gọi nói nước tới cổ chân", hazards=[Hazard.NUOC_DANG])
    assert statuses(center, heard)["hazard"] == "corrected"
    assert center.incident(incident_id).triage.category == Priority.P1
    with pytest.raises((PolicyViolationError, ValueError)):
        center.set_priority(incident_id, Priority.P3, "", operator)
    assert center.incident(incident_id).triage.category == Priority.P1


def test_pinning_the_location_settles_its_flag(center, operator, heard):
    center.set_location(center.store.msg_to_incident[heard], 12.93, 109.19, operator)
    assert statuses(center, heard)["location"] == "corrected"
    assert statuses(center, heard)["people_count"] == "open"


def test_a_field_without_an_open_flag_cannot_be_confirmed(center, operator, heard):
    incident_id = center.store.msg_to_incident[heard]
    center.fields.edit(incident_id, operator, "đã đọc lại", confirmed=["age"])
    with pytest.raises(ValueError, match="cờ đọc lại"):
        center.fields.edit(incident_id, operator, "đã đọc lại", confirmed=["age"])
    with pytest.raises(ValueError, match="lý do"):
        center.fields.edit(incident_id, operator, "  ", confirmed=["hazard"])
    assert statuses(center, heard)["hazard"] == "open"
    assert len(edits(center)) == 1


def test_a_team_cannot_clear_a_flag(center, team_lead, heard):
    with pytest.raises(PermissionError):
        center.fields.edit(center.store.msg_to_incident[heard], team_lead, "đã đọc lại", confirmed=["age"])
    assert statuses(center, heard)["age"] == "open"


def test_settled_flags_survive_a_rerun(center, operator, heard):
    center.fields.edit(center.store.msg_to_incident[heard], operator, "đã đọc lại", confirmed=["age"])
    center.step_extract(heard)
    center._record_extraction(heard)
    assert statuses(center, heard)["age"] == "confirmed"
    assert statuses(center, heard)["hazard"] == "open"


def test_a_confirmed_value_survives_hearing_the_note_again(center, operator, heard):
    """Người trực xác nhận nguy hiểm; chạy lại tin mà máy nghe ra khác thì giá trị đã xác nhận còn nguyên."""
    inc = center.incident(center.store.msg_to_incident[heard])
    center.fields.edit(inc.incident_id, operator, "đã đọc lại", confirmed=["hazard", "age"])
    assert [(e.payload["field"], e.payload["confirmed"]) for e in edits(center)] == [
        ("hazards", "hazard"),
        ("vulnerable", "age"),
    ]
    hazards = list(inc.hazards)
    req = inc.requests[0].model_copy(update={"hazards": [Hazard.KHAC], "vulnerable": []})
    center.needs_review.replace_report(inc, req, center.now())
    assert (inc.hazards, inc.vulnerable) == (hazards, [Vulnerable.NGUOI_GIA])


def test_confirming_is_not_exported_as_a_correction(center, operator, heard):
    incident_id = center.store.msg_to_incident[heard]
    center.fields.edit(incident_id, operator, "đã đọc lại", people_count=9, confirmed=["location"])
    labels = [x for x in export_override_labels(center.ledger) if x.kind == "SUA_TRUONG"]
    assert [(x.field, x.human_value) for x in labels] == [("people_count", "9")]


# --- xác nhận đúng thứ đã đọc: tin mới đến giữa lúc đọc lại và lúc bấm lưu ---------------------------------------------
def _patch(center: CommandCenter, monkeypatch: pytest.MonkeyPatch, incident_id: str, **body: Any) -> Any:
    monkeypatch.setattr(main.app.state, "center", center, raising=False)
    return TestClient(main.app).patch(
        f"/api/incidents/{incident_id}/fields",
        json={"reason": "đã đọc lại với người gọi", **body},
        headers={"X-Actor-Id": "truc-xa-b", "X-Actor-Role": "truc_xa"},
    )


def test_confirming_what_was_read_clears_the_flag(center, heard, monkeypatch):
    incident_id = center.store.msg_to_incident[heard]
    marks = center.incident_detail(incident_id)["reread_marks"]
    assert set(marks) == {"people_count", "location", "age", "hazard", "vulnerable"}
    got = _patch(
        center,
        monkeypatch,
        incident_id,
        confirmed=["people_count"],
        confirmed_marks={"people_count": marks["people_count"]},
    )
    assert got.status_code == 200, got.text
    assert statuses(center, heard)["people_count"] == "confirmed"
    assert set(center.incident_detail(incident_id)["reread_marks"]) == {
        "location",
        "age",
        "hazard",
        "vulnerable",
    }


@pytest.mark.parametrize("drift", ["gia_tri", "co_moi", "khong_gui_dau"])
def test_confirming_something_else_than_what_was_read_is_refused(center, heard, monkeypatch, drift):
    """Giá trị hay cờ đổi sau khi người trực đọc lại, hoặc không nói đã đọc gì: 409, cờ vẫn mở, không ghi nhật ký."""
    inc = center.incident(center.store.msg_to_incident[heard])
    marks = {"people_count": center.incident_detail(inc.incident_id)["reread_marks"]["people_count"]}
    if drift == "gia_tri":
        inc.people_count = 8
    elif drift == "co_moi":
        flags = center.store.reread_flags
        [flag] = [f for f in flags[heard] if f.field == "people_count"]
        flags[heard] = [*flags[heard], flag.model_copy(update={"heard": ["7", "8"], "chosen": "8"})]
    else:
        marks = {}
    got = _patch(center, monkeypatch, inc.incident_id, confirmed=["people_count"], confirmed_marks=marks)
    assert got.status_code == 409
    assert "đọc lại" in got.json()["detail"]
    assert statuses(center, heard)["people_count"] == "open"
    assert edits(center) == []


def test_marks_only_for_open_flags_and_only_with_the_words(center, heard):
    incident_id = center.store.msg_to_incident[heard]
    assert "reread_marks" not in center.incident_detail(incident_id, show_text=False)
    quiet = center.ingest("NG: Nhà tui ở thôn Phú Diễn xã Hòa Thắng, nước vô sân", Channel.HOTLINE)
    assert "reread_marks" not in center.incident_detail(quiet.incident_id)
