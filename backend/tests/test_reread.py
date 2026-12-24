"""F20 User Story 3 (GĐ1): cờ "đọc lại" cho trường nghe không chắc (T027, T028, T031).

Bản phiên âm dựng tay, độ tin cậy định sẵn, không cần bộ nhận dạng. Mọi số điện thoại là số giả 0900000xxx.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import pytest

from cuunan.domain.enums import Channel, IncidentState, Priority, ResultSource
from cuunan.domain.models import RereadFlag, Transcript
from cuunan.extraction.reread import critical_confidence, reread_flags
from cuunan.replay.scenario import load_scenario
from cuunan.service import CommandCenter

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
