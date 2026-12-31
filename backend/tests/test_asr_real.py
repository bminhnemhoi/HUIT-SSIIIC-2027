"""Bộ nhận dạng thật (F20 T019, T026). Mặc định bỏ qua: cần gói faster-whisper và thư mục mô hình CTranslate2 ở
``CUUNAN_TEST_ASR_MODEL_DIR``; ca tệp nén cần thêm FFmpeg bản LGPL ở ``CUUNAN_TEST_ASR_FFMPEG``. Ca tổng hợp chỉ chứng minh đường chạy; ca ba đoạn cần bản ghi có đồng ý (T025).
"""

from __future__ import annotations

import hashlib
import importlib.util
import os
import socket
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))

from eval.asr import wer  # noqa: E402

from cuunan.extraction.asr import open_recogniser  # noqa: E402
from cuunan.extraction.audio_decode import RATE, Decoder  # noqa: E402
from tests.asr_tools import tone  # noqa: E402

MODEL_DIR = os.environ.get("CUUNAN_TEST_ASR_MODEL_DIR", "")
FFMPEG = os.environ.get("CUUNAN_TEST_ASR_FFMPEG", "")
MANIFEST = REPO / "eval" / "asr" / "manifest.yaml"

pytestmark = [
    pytest.mark.asr,
    pytest.mark.skipif(
        not MODEL_DIR or importlib.util.find_spec("faster_whisper") is None,
        reason="cần gói faster-whisper và CUUNAN_TEST_ASR_MODEL_DIR",
    ),
]


@pytest.fixture
def no_network(monkeypatch):
    def refuse(*_args, **_kwargs):
        raise AssertionError("bộ nhận dạng gọi ra mạng")

    monkeypatch.setattr(socket.socket, "connect", refuse)
    monkeypatch.setattr(socket, "getaddrinfo", refuse)


def test_real_engine_runs_offline_on_synthetic_sound(no_network, tmp_path):
    """Nạp mô hình, giải mã WAV, chạy hết đường; nốt nhạc không có lời nên không được bịa ra lời nào."""
    audio = tone(1, 2.0)
    sha = hashlib.sha256(audio).hexdigest()
    recogniser = open_recogniser(
        "faster_whisper", model_dir=Path(MODEL_DIR), cache_path=tmp_path / "asr.json"
    )
    first = recogniser.recognise(audio, sha)
    assert recogniser.status()["ready"] is True, recogniser.status()["reason"]
    assert first.duration_s == pytest.approx(2.0, abs=0.1), "tệp phải được giải mã thật"
    assert first.unheard == "khong_nghe_ra"
    again = recogniser.recognise(audio, sha)
    assert (first.source.value, again.source.value) == ("live", "cached")
    assert again.segments == first.segments


needs_ffmpeg = pytest.mark.skipif(not FFMPEG, reason="cần CUUNAN_TEST_ASR_FFMPEG")


@needs_ffmpeg
@pytest.mark.parametrize(
    "encode",
    [
        "-c:a aac -f adts",  # tin thoại Zalo
        "-c:a libopus -f ogg",
        "-c:a libopus -f webm",
        "-c:a libmp3lame -f mp3",
        "-c:a flac -f flac",
        "-c:a aac -b:a 128k -f mp4",  # điện thoại: mục lục nằm cuối tệp
        "-c:a pcm_mulaw -f wav",  # WAV của tổng đài: ``wave`` không đọc được
    ],
)
def test_real_ffmpeg_reads_every_kind_the_vault_takes(no_network, tmp_path, encode):
    # Ghi ra tệp như máy thật; ghi ra luồng thì phần đầu tệp để trống độ dài. 12 giây để m4a lớn hơn bộ đệm dò của FFmpeg
    out = tmp_path / "tin"
    subprocess.run(
        [FFMPEG, "-v", "error", "-i", "pipe:0", *encode.split(), str(out)], input=tone(1, 12.0), check=True
    )
    made = out.read_bytes()
    samples = Decoder(Path(FFMPEG))(made, 120)
    assert len(samples) / RATE == pytest.approx(12.0, abs=0.2)
    assert float(abs(samples).max()) > 0.1
    recogniser = open_recogniser("faster_whisper", model_dir=Path(MODEL_DIR), ffmpeg=Path(FFMPEG))
    heard = recogniser.recognise(made, hashlib.sha256(made).hexdigest())
    assert (heard.unheard, recogniser.status()["ready"]) == ("khong_nghe_ra", True)


@needs_ffmpeg
def test_real_ffmpeg_never_opens_another_file(tmp_path):
    """Danh sách phát do người gửi tạo không được kéo tệp trên máy vào bản phiên âm."""
    (tmp_path / "bi-mat.wav").write_bytes(tone(1, 2.0))
    inside = (tmp_path / "bi-mat.wav").as_posix()
    for bait in (
        f"#EXTM3U\n#EXT-X-TARGETDURATION:2\n#EXTINF:2,\n{inside}\n#EXT-X-ENDLIST\n",
        f"ffconcat version 1.0\nfile '{inside}'\n",
    ):
        with pytest.raises(ValueError, match="không giải mã được"):
            Decoder(Path(FFMPEG))(bait.encode(), 120)


def test_real_engine_transcribes_three_consented_clips(no_network):
    """DoD của T019. Chỉ kiểm có lời, không chấm đúng sai: chất lượng nghe do ``eval/asr/wer.py`` đo."""
    folder = os.environ.get(wer.AUDIO_DIR_ENV, "")
    # Chỉ phần chọn: nghe thử một đoạn của phần kiểm là làm lộ nó trước lượt chạy duy nhất
    clips = [c for c in wer.load_clips(MANIFEST) if c["split"] == "chon" and wer.consented(c)][:3]
    if len(clips) < 3 or not folder:
        pytest.skip(f"cần 3 đoạn có đồng ý trong manifest.yaml và {wer.AUDIO_DIR_ENV} (T025)")
    wer.check_audio(clips, Path(folder))
    recogniser = open_recogniser("faster_whisper", model_dir=Path(MODEL_DIR))
    for clip in clips:
        heard = recogniser.recognise((Path(folder) / f"{clip['clip_id']}.wav").read_bytes(), clip["sha256"])
        assert heard.unheard is None, clip["clip_id"]
