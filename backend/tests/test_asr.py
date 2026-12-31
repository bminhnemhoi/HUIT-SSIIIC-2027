"""F20 User Story 2 (GĐ1): hợp đồng bản phiên âm (T018, T012) và bộ nhận dạng chạy trên máy.

Mọi bản phiên âm ở đây là dữ liệu tổng hợp viết tay, không có giọng người.
"""

from __future__ import annotations

import hashlib
import sys
import threading
import unicodedata
from importlib.machinery import ModuleSpec
from pathlib import Path
from types import ModuleType, SimpleNamespace
from typing import Any, ClassVar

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
from cuunan.extraction.asr import (
    NOT_READY_VI,
    AsrCache,
    AsrTooLongError,
    FasterWhisperEngine,
    RawSegment,
    Recogniser,
    open_recogniser,
    tidy,
)
from cuunan.extraction.rules import analyse, life_danger
from tests.asr_tools import HELP_VOICE, FakeAsrEngine, said, send, tone, use_fake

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


# --- T019, T012: bộ nhận dạng trên máy, đệm theo mã băm âm thanh ----------------------------------------------------
def test_offline_no_network_live_then_cached(center, network_guard):
    """AC-F20-08. Bộ chặn mạng của conftest ghi mọi lần thử kết nối ra ngoài máy."""
    assert center.settings.mode == "OFFLINE"
    audio = tone(1)
    engine = use_fake(center, {audio: said(HELP_VOICE)})
    first, second = send(center, audio, phone="0900000321"), send(center, audio, phone="0900000322")
    heard = center.store.transcripts
    assert (heard[first].source, heard[second].source) == (ResultSource.LIVE, ResultSource.CACHED)
    assert engine.calls == 1
    assert heard[first].segments == heard[second].segments
    assert network_guard.attempts == []


def test_one_transcribe_entry_hash_only(center):
    """AC-F20-08: mỗi tin một bản ghi, chỉ mã băm và số đo; chạy lại bước trích xuất không ghi thêm."""
    audio = tone(2)
    use_fake(
        center,
        {audio: said(("nhà tui ở thôn Mỹ Xuân, gọi 0900000321", 0.8), ("nước lên lẹ quá", 0.6), ("", 0.0))},
    )
    msg_id = send(center, audio)
    center.voice.transcribe(msg_id)
    (entry,) = [e for e in center.ledger if e.action == "TRANSCRIBE"]
    assert (entry.actor_kind.value, entry.model_version, entry.incident_id) == ("model", "fake@1", None)
    assert entry.payload == {
        "msg_id": msg_id,
        "audio_sha256_16": hashlib.sha256(audio).hexdigest()[:16],
        "duration_s": 15.0,
        "segments": 3,
        "unclear_segments": 1,
        "min_confidence": 0.6,
        "mean_confidence": 0.7,
        "engine": "fake",
        "model_version": "fake@1",
        "params_version": "p1",
        "source": "live",
        "placeholder": False,
    }


def test_cache_key_changes_with_model_and_params(tmp_path):
    """Đổi mô hình hay tham số giải mã thì nghe lại, không dùng kết quả cũ."""
    cache = AsrCache(tmp_path / "c.json")
    engine = FakeAsrEngine({b"a": said("một")})
    recogniser = Recogniser(engine, cache)
    assert recogniser.recognise(b"a", SHA).source == ResultSource.LIVE
    assert recogniser.recognise(b"a", SHA).source == ResultSource.CACHED
    engine.model_version = "fake@2"
    assert recogniser.recognise(b"a", SHA).source == ResultSource.LIVE
    engine.params_version = "p2"
    assert recogniser.recognise(b"a", SHA).source == ResultSource.LIVE
    assert engine.calls == 3
    # Mở lại từ đĩa vẫn còn; âm thanh bị xóa thì mọi bản phiên âm của nó cũng mất, cả trên đĩa
    assert (
        Recogniser(engine, AsrCache(tmp_path / "c.json")).recognise(b"a", SHA).source == ResultSource.CACHED
    )
    recogniser.forget(SHA)
    assert Recogniser(engine, AsrCache(tmp_path / "c.json")).recognise(b"a", SHA).source == ResultSource.LIVE


@pytest.mark.parametrize("broken", ["", "{", "[]", '{"k": 3}'])
def test_broken_cache_file_is_ignored(tmp_path, broken):
    path = tmp_path / "c.json"
    path.write_text(broken, encoding="utf-8")
    engine = FakeAsrEngine({b"a": said("một")})
    heard = Recogniser(engine, AsrCache(path)).recognise(b"a", SHA)
    assert [s.text for s in heard.segments] == ["một"]


def test_failures_are_not_cached():
    engine = FakeAsrEngine({b"a": RuntimeError("0900000321")})
    recogniser = Recogniser(engine, AsrCache(None))
    assert recogniser.recognise(b"a", SHA).unheard == "khong_nghe_ra"
    engine.script[b"a"] = said("một")
    assert recogniser.recognise(b"a", SHA).unheard is None


def test_a_hung_engine_hands_every_note_to_a_person(center):
    """Bộ nhận dạng treo: tin đang nghe và mọi tin sau tới tay người trực, không nằm im trong hàng; nghe lại được thì dùng lại."""
    engine = use_fake(center, {tone(1): said(HELP_VOICE), tone(2): said(HELP_VOICE)}, timeout_s=1)
    engine.gate = threading.Event()
    first, second = send(center, tone(1)), send(center, tone(2))
    assert {r["msg_id"] for r in center.needs_review.rows("x")} == {first, second}
    status = center.asr.status()
    assert (status["ready"], status["note"], engine.calls) == (False, NOT_READY_VI, 1)
    assert "không trả lời" in status["reason"]
    engine.gate.set()
    for thread in threading.enumerate():
        if thread.name == "cuunan-asr":
            thread.join(5)
    assert center.asr.ready
    assert center.asr.recognise(tone(2), SHA).unheard is None


def test_a_half_written_cache_file_is_removed(tmp_path):
    """Tắt máy giữa lúc ghi bộ đệm: phần dở có chữ chưa che số, không ai đọc lại và không hạn lưu nào xóa nó."""
    half = tmp_path / "asr_cache.part"
    half.write_text('{"k": "0900000321', encoding="utf-8")
    AsrCache(tmp_path / "asr_cache.json")
    assert not half.exists()


@pytest.fixture
def model_dir(tmp_path) -> Path:
    folder = tmp_path / "phowhisper-thu"
    folder.mkdir()
    (folder / "model.bin").write_bytes(b"trong so gia")
    for name in ("config.json", "tokenizer.json", "vocabulary.json"):
        (folder / name).write_text("{}", encoding="utf-8")
    return folder


class FakeWhisper:
    """Đứng chỗ ``faster_whisper.WhisperModel``: gói này không được cài trên máy kiểm thử."""

    seen: ClassVar[dict[str, Any]] = {}
    segments: ClassVar[list[SimpleNamespace]] = []
    duration: ClassVar[float] = 9.0
    bands: ClassVar[tuple[int, int]] = (80, 80)  # số dải mel mô hình cần, số dải bộ đặc trưng tạo ra

    def __init__(self, path: str, **options: Any) -> None:
        type(self).seen = {"path": path, "options": options}
        self.model = SimpleNamespace(n_mels=self.bands[0])
        self.feature_extractor = SimpleNamespace(mel_filters=[[0.0]] * self.bands[1])

    def transcribe(self, audio: Any, **params: Any) -> tuple[Any, SimpleNamespace]:
        type(self).seen |= {"audio": audio, "params": params}
        return iter(self.segments), SimpleNamespace(duration=self.duration)


def install_whisper(monkeypatch, *, there: bool = True) -> None:
    module = ModuleType("faster_whisper")
    module.__spec__ = ModuleSpec("faster_whisper", None)
    module.WhisperModel = FakeWhisper  # pyright: ignore[reportAttributeAccessIssue]
    monkeypatch.setitem(sys.modules, "faster_whisper", module if there else None)


@pytest.fixture
def whisper(monkeypatch) -> type[FakeWhisper]:
    install_whisper(monkeypatch)
    monkeypatch.setattr(FakeWhisper, "segments", [])
    monkeypatch.setattr(FakeWhisper, "duration", 9.0)
    monkeypatch.setattr(FakeWhisper, "bands", (80, 80))
    return FakeWhisper


def words(*probabilities: float) -> list[SimpleNamespace]:
    return [SimpleNamespace(probability=p) for p in probabilities]


def test_faster_whisper_runs_from_local_files_with_fixed_params(whisper, model_dir):
    """T019: chỉ đọc mô hình trên đĩa; tham số giải mã cố định để cùng âm thanh cho cùng bản phiên âm (R5)."""
    whisper.segments = [
        SimpleNamespace(
            start=0.0,
            end=4.0,
            text=" nước lên tới cổ rồi ",
            words=words(0.9, 0.4),
            no_speech_prob=0.1,
            compression_ratio=1.2,
        ),
        SimpleNamespace(
            start=4.0, end=9.0, text=" hò hò hò", words=words(0.9), no_speech_prob=0.95, compression_ratio=1.0
        ),
    ]
    engine = FasterWhisperEngine(model_dir, "int8")
    heard = engine.transcribe(tone(1), 120)
    assert whisper.seen["path"] == str(model_dir)
    assert whisper.seen["options"] == {"device": "cpu", "compute_type": "int8", "local_files_only": True}
    given = whisper.seen["audio"]
    assert (given.dtype.name, given.shape) == ("float32", (3200,)), "0,2 giây ở 16 kHz, đã giải mã sẵn"
    params = whisper.seen["params"]
    assert (params["language"], params["temperature"], params["word_timestamps"]) == ("vi", 0.0, True)
    assert params["condition_on_previous_text"] is False
    first, second = heard.segments
    assert first.text == "nước lên tới cổ rồi"
    assert first.confidence == pytest.approx((0.9 * 0.4) ** 0.5 * 0.9)
    assert (second.unclear, second.text, second.confidence) == (True, "", 0.0)
    assert engine.model_version.startswith("phowhisper-thu@")
    before = engine.model_version
    (model_dir / "model.bin").write_bytes(b"trong so khac")
    assert FasterWhisperEngine(model_dir, "int8").model_version != before


def test_faster_whisper_stops_before_decoding_a_long_file(whisper, model_dir):
    """Bộ sinh đoạn của faster-whisper chạy lười: quá dài thì chưa đoạn nào được giải mã."""

    def never():
        raise AssertionError("đã giải mã tệp quá dài")
        yield

    whisper.duration = 121.0
    whisper.segments = never()  # pyright: ignore[reportAttributeAccessIssue]
    with pytest.raises(AsrTooLongError):
        FasterWhisperEngine(model_dir, "int8").transcribe(tone(1), 120)


@pytest.mark.parametrize(
    ("installed", "folder", "ready", "word"),
    [
        (False, "co", False, "faster-whisper"),
        (True, "khong", False, "mô hình"),
        (True, "rong", False, "mô hình"),
        (True, None, False, "ASR_MODEL_DIR"),
        (True, "co", True, None),
    ],
)
def test_health_says_what_is_missing(monkeypatch, tmp_path, model_dir, installed, folder, ready, word):
    install_whisper(monkeypatch, there=installed)
    (tmp_path / "rong").mkdir()
    where = {"co": model_dir, "rong": tmp_path / "rong", "khong": tmp_path / "khong-co", None: None}[folder]
    recogniser = open_recogniser(
        "faster_whisper", model_dir=where, compute_type="int8", cache_path=None, max_seconds=120, max_bytes=1
    )
    status = recogniser.status()
    assert (status["ready"], status["engine"]) == (ready, "faster_whisper")
    assert (status["note"] is None) is ready
    if word:
        assert word in status["reason"]
        assert status["note"] == NOT_READY_VI
        assert str(tmp_path) not in status["reason"], "không lộ đường dẫn trên máy chủ"


@pytest.mark.parametrize("name", ["config.json", "tokenizer.json", "vocabulary.json"])
def test_half_copied_model_folder_is_not_ready(whisper, model_dir, name):
    """T026: chép thiếu tệp thì ``/health`` nói ngay thiếu tệp nào, không đợi đến tin thoại đầu tiên."""
    (model_dir / name).unlink()
    status = open_recogniser("faster_whisper", model_dir=model_dir).status()
    assert status["ready"] is False
    assert name.split(".")[0] in status["reason"]
    assert str(model_dir) not in status["reason"]


def test_older_conversion_with_a_text_vocabulary_is_ready(whisper, model_dir):
    (model_dir / "vocabulary.json").rename(model_dir / "vocabulary.txt")
    assert open_recogniser("faster_whisper", model_dir=model_dir).status()["ready"] is True


def test_compressed_note_without_ffmpeg_waits_and_wav_still_works(whisper, model_dir):
    """Tin aac của Zalo khi máy chưa có FFmpeg: tin đó chờ người nghe, không mang tiếng "máy đã nghe", tin WAV vẫn chạy."""
    whisper.segments = [
        SimpleNamespace(
            start=0.0, end=0.2, text="cứu", words=words(0.9), no_speech_prob=0.1, compression_ratio=1.0
        )
    ]
    recogniser = open_recogniser("faster_whisper", model_dir=model_dir)
    heard = recogniser.recognise(b"\xff\xf1" + b"\0" * 64, "a" * 64)
    assert (heard.unheard, heard.model_version) == ("chua_bat_nhan_dang", "-")
    assert recogniser.status()["cache_entries"] == 0
    assert recogniser.status()["ready"] is True
    assert recogniser.recognise(tone(1), "b" * 64).unheard is None


def test_refused_ffmpeg_is_named_by_health_without_its_path(whisper, model_dir, tmp_path):
    status = open_recogniser("faster_whisper", model_dir=model_dir, ffmpeg=tmp_path / "khong-co.exe").status()
    assert status["ready"] is False
    assert "CUUNAN_ASR_FFMPEG" in status["reason"]
    assert str(tmp_path) not in status["reason"]


def test_model_that_needs_other_features_stops_the_recogniser(whisper, model_dir, monkeypatch):
    """Mô hình large-v3 cần 128 dải mel; thiếu ``preprocessor_config.json`` thì gói tạo 80 và mọi tin đều hỏng."""
    monkeypatch.setattr(whisper, "bands", (128, 80))
    recogniser = open_recogniser("faster_whisper", model_dir=model_dir)
    assert recogniser.recognise(tone(1), "a" * 64).unheard == "chua_bat_nhan_dang"
    status = recogniser.status()
    assert status["ready"] is False
    assert "preprocessor_config.json" in status["reason"]


def test_turned_off_is_the_default_and_says_so(center):
    assert center.settings.asr_engine == "none"
    status = center.asr.status()
    assert (status["engine"], status["ready"], status["note"]) == ("none", False, NOT_READY_VI)


def test_tidy_repairs_engine_timestamps():
    """Mốc thời gian của bộ nhận dạng có thể chồng hay vượt cuối tệp; bản phiên âm thì không được."""
    raw = [
        RawSegment(0, 5.02, "một", 0.9),
        RawSegment(5.0, 7, "hai", 1.2),
        RawSegment(7, 11, "ba", 0.8),
        RawSegment(11, 11, "bốn", 0.8),
    ]
    heard = tidy(10.0, raw)
    made = transcript(*[s.model_dump() for s in heard.segments], duration_s=heard.duration_s)
    assert [s.text for s in made.segments] == ["một", "hai", "ba", "bốn"], "không mất lời nào"
