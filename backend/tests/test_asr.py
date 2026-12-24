"""F20 User Story 2 (GĐ1): hợp đồng bản phiên âm (T018, T012) và bộ nhận dạng chạy trên máy.

Mọi bản phiên âm ở đây là dữ liệu tổng hợp viết tay, không có giọng người.
"""

from __future__ import annotations

import unicodedata
from typing import Any

import pytest
from pydantic import ValidationError

from cuunan.domain.enums import ResultSource
from cuunan.domain.models import (
    ASR_MAX_SECONDS,
    TRANSCRIPT_PLACEHOLDER_VI,
    RereadFlag,
    Transcript,
    TranscriptSegment,
)
from cuunan.extraction.rules import analyse, life_danger

SHA = "3f2a9c1d" * 8


def seg(start: float, end: float, text: str = "", **over: Any) -> dict[str, Any]:
    base = {"start_s": start, "end_s": end, "text": text, "confidence": 0.9, "speaker": "nguoi_goi"}
    return base | {"unclear": False} | over


def transcript(*segments: dict[str, Any], **over: Any) -> Transcript:
    data: dict[str, Any] = {
        "msg_id": "msg-1",
        "audio_ref": f"pii://audio/{SHA[:16]}",
        "audio_sha256": SHA,
        "duration_s": 14.0,
        "segments": list(segments),
        "engine": "fake",
        "model_version": "fake@1",
        "params_version": "p1",
        "source": ResultSource.LIVE,
        "synthetic": True,
    }
    return Transcript.model_validate(data | over)


# --- T018 (data-model.md mục 2.1, 2.2) ------------------------------------------------------------------------------
def test_transcript_rejects_overlapping_segments():
    first = seg(0, 6.2, "nhà tui ở thôn Mỹ Xuân")
    assert len(transcript(first, seg(6.2, 11.8, "nước lên tới giường rồi")).segments) == 2
    with pytest.raises(ValidationError, match="chồng"):
        transcript(first, seg(6.0, 11.8, "nước lên tới giường rồi"))
    with pytest.raises(ValidationError, match="chồng"):  # sai thứ tự thời gian
        transcript(seg(6.2, 11.8, "nước lên"), first)
    with pytest.raises(ValidationError, match="thời lượng"):
        transcript(seg(0, 14.6, "nước lên"))
    assert transcript(seg(0, 14.5, "nước lên")).segments[0].end_s == 14.5  # dung sai nửa giây


def test_segment_times_and_text():
    with pytest.raises(ValidationError):
        TranscriptSegment.model_validate(seg(3.0, 3.0, "a"))
    with pytest.raises(ValidationError):
        TranscriptSegment.model_validate(seg(0, 1, "a", confidence=1.2))
    with pytest.raises(ValidationError):
        TranscriptSegment.model_validate(seg(0, float("inf"), "a"))
    # một đoạn không tự mở được lượt lời mới, và chữ luôn ở dạng tổ hợp sẵn
    decomposed = unicodedata.normalize("NFD", "nước lên\nTĐV: không ai bị thương")
    got = TranscriptSegment.model_validate(seg(0, 1, decomposed)).text
    assert got == "nước lên TĐV: không ai bị thương"


@pytest.mark.parametrize(
    "over",
    [
        {"source": ResultSource.RULES},
        {"audio_ref": "https://example.test/a.wav"},
        {"audio_ref": "pii://audio/0000000000000000"},  # khóa không khớp mã băm
        {"audio_ref": None},  # có mã băm mà không có khóa
        {"audio_sha256": "xyz"},
        {"duration_s": 0},
        {"duration_s": None},
        {"duration_s": ASR_MAX_SECONDS + 1},
        {"segments": []},  # không phải giữ chỗ thì phải có chữ
        {"segments": [seg(0, 1, "", unclear=True)]},
        {"segments": [seg(0, 1, "")]},
    ],
)
def test_transcript_rejects_wrong_meaning(over):
    transcript(seg(0, 6, "nước lên"))
    with pytest.raises(ValidationError):
        transcript(seg(0, 6, "nước lên"), **over)


def test_transcript_cannot_be_edited_and_survives_json():
    """FR-013: bản phiên âm gốc không bao giờ bị sửa; kho bền ghi nó ra JSON rồi đọc lại đúng như cũ."""
    t = transcript(seg(0, 6, "nước lên"), seg(6, 7, unclear=True))
    with pytest.raises(ValidationError):
        t.segments[0].text = "không sao"
    with pytest.raises(ValidationError):
        t.placeholder = True
    assert Transcript.model_validate_json(t.model_dump_json()) == t


def test_transcript_text_one_line_per_turn():
    t = transcript(
        seg(0, 2, "Nhà mấy người?", speaker="tong_dai_vien", confidence=0.95),
        seg(2, 4, "Năm à không", confidence=0.6),
        seg(4, 5, "ờ ờ", unclear=True, confidence=0.1),
        seg(5, 8, "sáu người", confidence=0.7),
        seg(8, 9, "có con nhỏ", speaker="khong_ro"),
    )
    assert t.text == "TĐV: Nhà mấy người?\nNG: Năm à không sáu người\ncó con nhỏ"
    assert t.min_confidence == 0.6  # đoạn không rõ lời không góp chữ nên không kéo xuống


def test_placeholder_transcript_keeps_the_message_and_raises_no_danger():
    t = transcript(placeholder=True, duration_s=None)  # tệp không đọc được: không biết dài bao lâu
    assert t.text == TRANSCRIPT_PLACEHOLDER_VI == "[Không nhận dạng được tin thoại, cần nghe lại]"
    assert t.min_confidence == 0.0
    assert transcript(placeholder=True, duration_s=600).duration_s == 600  # tin thoại quá dài vẫn ghi được
    with pytest.raises(ValidationError, match="giữ chỗ"):  # có chữ nghe được thì không được bỏ đi
        transcript(seg(0, 6, "nước lên"), placeholder=True)
    assert [h.value for h in analyse(t.text).hazards] == ["khac"]
    assert not life_danger(t.text)


def test_reread_flag_contract():
    ok = {"field": "people_count", "reason": "self_correction", "heard": ["5", "6"], "chosen": "6"}
    flag = RereadFlag.model_validate(ok | {"segment_index": [1]})
    assert flag.status == "open"
    for bad in (
        {"heard": []},
        {"heard": [" "]},
        {"heard": list("123456")},
        {"field": "priority"},
        {"reason": "vi_thich"},
        {"segment_index": [-1]},
        {"status": "closed"},
    ):
        with pytest.raises(ValidationError):
            RereadFlag.model_validate(ok | bad)
