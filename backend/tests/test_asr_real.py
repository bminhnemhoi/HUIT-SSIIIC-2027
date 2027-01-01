"""Bộ nhận dạng giọng THẬT trên laptop trực (F20 T019, T026; bước 1 đến 3 của diễn tập T050).

Tự bỏ qua khi máy chưa cài faster-whisper hay chưa có mô hình, nên CI không chạy phần này. Trên laptop, khi còn mạng thì cài gói theo
`specs/020-voice-intake/quickstart.md` mục 2, rút mạng, rồi:

    uv run --no-sync pytest -q -s -m asr

Không ca nào ở đây đo độ chính xác: việc đó là của `eval/asr/wer.py`, và phần kiểm của tập ghi âm không được mở ở đây.
"""

from __future__ import annotations

import hashlib
import os
import sys
import time
from pathlib import Path

import pytest

from cuunan.config import get_settings
from cuunan.domain.enums import ResultSource
from cuunan.extraction.asr import FasterWhisperEngine, Recogniser, open_recogniser
from tests.asr_tools import tone

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from eval.asr.wer import AUDIO_DIR_ENV, check_audio, load_clips  # noqa: E402

pytestmark = pytest.mark.asr
MANIFEST = ROOT / "eval" / "asr" / "manifest.yaml"
CLIPS = 3  # DoD của T019


@pytest.fixture
def ears(tmp_path) -> Recogniser:
    s = get_settings()
    if (why := FasterWhisperEngine.missing(s.asr_model_dir)) is not None:
        pytest.skip(f"máy này chưa phiên âm được: {why}")
    return open_recogniser(
        "faster_whisper",
        model_dir=s.asr_model_dir,
        compute_type=s.asr_compute_type,
        cache_path=tmp_path / "asr.json",
        max_seconds=s.asr_max_seconds,
        max_bytes=s.asr_max_bytes,
        timeout_s=s.asr_timeout_s,
    )


def test_real_library_reads_audio(ears):
    """Ngày 31/12/2026: faster-whisper 1.2.1 đi với av 19.1.0 hỏng ở MỌI tin, mà /health vẫn báo sẵn sàng."""
    audio = tone(3, 6.0)
    heard = ears.recognise(audio, hashlib.sha256(audio).hexdigest())
    assert heard.duration_s == pytest.approx(6.0, abs=0.1), (
        "thư viện không mở được tệp WAV; cài đúng cặp bản trong specs/020-voice-intake/quickstart.md mục 2"
    )
    assert heard.unheard == "khong_nghe_ra", "một nốt nhạc không được thành lời người gọi"


def test_real_model_transcribes_consented_clips(ears, capsys):
    """Ba đoạn có đồng ý ở phần chọn: ra bản phiên âm ngay trên máy, lần sau lấy từ bộ đệm và giống hệt."""
    folder = Path(os.environ.get(AUDIO_DIR_ENV, ""))
    clips = [
        c
        for c in load_clips(MANIFEST)
        if c["split"] == "chon" and c.get("consent_ref") and (folder / f"{c['clip_id']}.wav").is_file()
    ][:CLIPS]
    if len(clips) < CLIPS:
        pytest.skip(f"cần {CLIPS} đoạn ghi âm có đồng ý trong {AUDIO_DIR_ENV}, mới có {len(clips)}")
    check_audio(clips, folder)
    for clip in clips:
        audio = (folder / f"{clip['clip_id']}.wav").read_bytes()
        digest = hashlib.sha256(audio).hexdigest()
        started = time.perf_counter()
        first = ears.recognise(audio, digest)
        seconds = time.perf_counter() - started
        with capsys.disabled():
            print(
                f"\n[F20-T019] {clip['clip_id']}: {first.duration_s:.1f} giây âm thanh, phiên âm {seconds:.1f} giây, "
                f"{len(first.segments)} đoạn, {first.model_version}"
            )
        assert (first.unheard, first.source) == (None, ResultSource.LIVE)
        again = ears.recognise(audio, digest)
        assert (again.source, again.segments) == (ResultSource.CACHED, first.segments)
