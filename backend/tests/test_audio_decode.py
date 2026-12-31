"""Giải mã âm thanh không dùng PyAV (F20 T019, T049; ADR-0007). Âm thanh là nốt nhạc sinh bằng mã, không có giọng người."""

from __future__ import annotations

import importlib.util
import io
import struct
import subprocess
import sys
import tomllib
import wave
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

from cuunan.extraction import audio_decode
from cuunan.extraction.audio_decode import (
    RATE,
    AsrTooLongError,
    Decoder,
    FfmpegRefusedError,
    NoDecoderError,
)

BACKEND = Path(__file__).resolve().parents[1]


def wav(samples: np.ndarray, rate: int, width: int = 2, channels: int = 1) -> bytes:
    """WAV PCM từ mảng trong khoảng [-1, 1]."""
    if width == 1:
        raw = np.round(samples * 127 + 128).astype(np.uint8).tobytes()
    else:
        whole = np.round(samples * (2 ** (8 * width - 1) - 1)).astype("<i4")
        raw = whole.view(np.uint8).reshape(-1, 4)[:, :width].tobytes()
    out = io.BytesIO()
    with wave.open(out, "wb") as f:
        f.setnchannels(channels)
        f.setsampwidth(width)
        f.setframerate(rate)
        f.writeframes(raw)
    return out.getvalue()


def note(hz: float, rate: int, seconds: float = 1.0) -> np.ndarray:
    return 0.5 * np.sin(2 * np.pi * hz * np.arange(int(rate * seconds)) / rate)


def loudest(samples: np.ndarray) -> float:
    return float(np.argmax(np.abs(np.fft.rfft(samples)))) * RATE / len(samples)


# ---------------------------------------------------------------- giấy phép
def test_av_is_kept_out_of_the_dependency_tree():
    lock = tomllib.loads((BACKEND / "uv.lock").read_text(encoding="utf-8"))
    names = {p["name"] for p in lock["package"]}
    assert "av" not in names, "bánh xe av đóng kèm libx264, libx265 (GPL)"


def test_the_library_loads_without_av_and_leaves_no_trace(monkeypatch, tmp_path):
    (tmp_path / "faster_whisper.py").write_text("import av\nSEEN = av.__doc__\n", encoding="utf-8")
    monkeypatch.syspath_prepend(tmp_path)
    monkeypatch.delitem(sys.modules, "faster_whisper", raising=False)
    real = SimpleNamespace()
    for before in (None, real):  # máy có av cài sẵn cũng không được nạp nó
        if before is None:
            monkeypatch.delitem(sys.modules, "av", raising=False)
        else:
            monkeypatch.setitem(sys.modules, "av", before)
        assert "PyAV" in audio_decode.import_faster_whisper().SEEN
        assert sys.modules.get("av") is before
        sys.modules.pop("faster_whisper")


# ---------------------------------------------------------------- WAV
@pytest.mark.parametrize("rate", [8_000, 11_025, 16_000, 22_050, 44_100, 48_000])
def test_wav_becomes_16k_with_the_same_pitch_and_loudness(rate):
    out = Decoder()(wav(note(440, rate), rate), 120)
    assert out.dtype == np.float32
    assert len(out) == pytest.approx(RATE, abs=1)
    assert loudest(out) == pytest.approx(440, abs=2)
    assert float(np.abs(out[1000:-1000]).max()) == pytest.approx(0.5, abs=0.02)


@pytest.mark.parametrize("width", [1, 2, 3, 4])
def test_every_pcm_width_gives_the_same_wave(width):
    out = Decoder()(wav(note(300, RATE), RATE, width), 120)
    assert out == pytest.approx(note(300, RATE), abs=0.01)


def test_channels_are_averaged():
    both = np.stack([note(300, RATE), np.zeros(RATE)], axis=1).reshape(-1)
    out = Decoder()(wav(both, RATE, channels=2), 120)
    assert out == pytest.approx(note(300, RATE) / 2, abs=0.01)


def test_tones_above_the_new_band_are_dropped_not_folded():
    """12 kHz không có chỗ ở 16 kHz; gập phổ sẽ biến nó thành tiếng 4 kHz chen vào giọng nói."""
    out = Decoder()(wav(note(12_000, 48_000), 48_000), 120)
    assert float(np.abs(out[1000:-1000]).max()) < 0.01


def test_length_limit_and_empty_file():
    assert len(Decoder()(wav(note(300, RATE, 2.0), RATE), 2.0)) == 2 * RATE
    with pytest.raises(AsrTooLongError):
        Decoder()(wav(note(300, RATE, 2.1), RATE), 2.0)
    with pytest.raises(ValueError, match="không có âm thanh"):
        Decoder()(wav(np.zeros(0), RATE), 2.0)


def test_cut_off_wav_is_not_taken_for_the_whole_message():
    whole = wav(note(300, RATE), RATE)
    with pytest.raises(ValueError, match="bị cắt"):
        Decoder()(whole[: len(whole) // 2], 120)


def test_wav_written_to_a_stream_has_no_length_yet():
    whole = bytearray(wav(note(300, RATE), RATE))
    whole[40:44] = b"\xff\xff\xff\xff"
    assert len(Decoder()(bytes(whole), 120)) == RATE


# ---------------------------------------------------------------- FFmpeg
LGPL = "ffmpeg version thu\nconfiguration: --enable-version3 --enable-libopus\n"


@pytest.fixture
def program(tmp_path) -> Path:
    path = tmp_path / "ffmpeg.exe"
    path.write_bytes(b"gia")
    return path


def fake(monkeypatch, banner: str = LGPL, **decoded) -> list[list[str]]:
    calls: list[list[str]] = []

    def run(args, **more):
        calls.append(args)
        if "-version" in args:
            return SimpleNamespace(returncode=0, stdout=banner.encode())
        assert more["timeout"] > 0
        return SimpleNamespace(**({"returncode": 0, "stdout": b""} | decoded))

    monkeypatch.setattr(audio_decode.subprocess, "run", run)
    return calls


@pytest.mark.parametrize("data", [b"\xff\xf1" + bytes(64), b"OggS" + bytes(64), b"\0\0\0\x18ftypM4A "])
def test_compressed_file_without_ffmpeg_is_not_guessed(data):
    with pytest.raises(NoDecoderError):
        Decoder()(data, 120)


@pytest.mark.parametrize(
    "flags",
    [
        "--enable-gpl --enable-version3",
        "--enable-version3 --enable-libx264",  # đúng cách bánh xe av khai: có x264, không có --enable-gpl
        "--enable-libx265",
        "--enable-nonfree",
    ],
)
def test_ffmpeg_with_gpl_or_nonfree_parts_is_refused(monkeypatch, program, flags):
    fake(monkeypatch, f"ffmpeg version thu\nconfiguration: {flags}\n")
    with pytest.raises(FfmpegRefusedError, match="LGPL"):
        Decoder(program)


def test_ffmpeg_that_hides_how_it_was_built_is_refused(monkeypatch, program):
    fake(monkeypatch, "khong phai ffmpeg\n")
    with pytest.raises(FfmpegRefusedError, match="giấy phép"):
        Decoder(program)


def test_ffmpeg_that_cannot_start_is_refused(monkeypatch, program):
    def run(*_args, **_more):
        raise subprocess.TimeoutExpired("ffmpeg", 1)

    monkeypatch.setattr(audio_decode.subprocess, "run", run)
    with pytest.raises(FfmpegRefusedError, match="TimeoutExpired"):
        Decoder(program)


def test_ffmpeg_reads_only_the_bytes_it_is_given(monkeypatch, program):
    pcm = np.full(RATE, 0.25, "<f4").tobytes()
    calls = fake(monkeypatch, stdout=pcm)
    out = Decoder(program)(b"OggS" + bytes(64), 120)
    assert out == pytest.approx(np.full(RATE, 0.25))
    args = calls[-1]
    assert args[args.index("-protocol_whitelist") + 1] == "pipe", "không mở tệp khác, không ra mạng"
    assert args[args.index("-i") + 1] == "pipe:0"
    assert "hls" not in args[args.index("-format_whitelist") + 1]


def box(kind: bytes, *inside: bytes) -> bytes:
    body = b"".join(inside)
    return struct.pack(">I4s", 8 + len(body), kind) + body


@pytest.mark.parametrize(("table", "form"), [(b"stco", ">I"), (b"co64", ">Q")])
def test_phone_m4a_gets_its_index_first_and_still_points_at_the_sound(monkeypatch, program, table, form):
    def spots(at: int) -> bytes:
        rows = box(table, struct.pack(">II", 0, 1) + struct.pack(form, at))
        return box(
            b"moov", box(b"mvhd", bytes(8)), box(b"trak", box(b"mdia", box(b"minf", box(b"stbl", rows))))
        )

    head, sound = box(b"ftyp", b"M4A \0\0\0\0"), box(b"mdat", b"TIENG")
    given: list[bytes] = []
    calls = fake(monkeypatch, stdout=bytes(400))
    ran = audio_decode.subprocess.run
    monkeypatch.setattr(
        audio_decode.subprocess, "run", lambda args, **m: given.append(m.get("input", b"")) or ran(args, **m)
    )
    Decoder(program)(head + sound + spots(len(head) + 8), 120)
    assert calls
    seen = given[-1]
    assert seen == head + spots(seen.index(b"TIENG")) + sound
    already = head + spots(99) + sound
    Decoder(program)(already, 120)
    assert given[-1] == already
    with pytest.raises(ValueError, match="bị cắt"):
        Decoder(program)((head + sound + spots(9))[:-3], 120)


@pytest.mark.parametrize("table", [struct.pack(">II", 0, 2) + bytes(4), bytes(4)])
def test_mp4_table_cannot_reach_outside_its_own_box(monkeypatch, program, table):
    """Nhiều hộp nhỏ cùng khai bảng dài tới cuối tệp từng làm việc giải mã tăng theo bình phương cỡ tệp."""
    calls = fake(monkeypatch, stdout=bytes(400))
    rows = box(b"stco", table) + box(b"free", bytes(64))
    index = box(b"moov", box(b"trak", box(b"mdia", box(b"minf", box(b"stbl", rows)))))
    with pytest.raises(ValueError, match="MP4 hỏng"):
        Decoder(program)(box(b"ftyp", b"M4A ") + box(b"mdat", b"TIENG") + index, 120)
    assert len(calls) == 1, "chỉ có lần kiểm giấy phép, FFmpeg không nhận tệp hỏng"


def test_ffmpeg_failure_and_long_file(monkeypatch, program):
    fake(monkeypatch, returncode=1, stdout=bytes(400))
    with pytest.raises(ValueError, match="không giải mã được"):
        Decoder(program)(b"OggS", 120)
    fake(monkeypatch, stdout=bytes(4 * (2 * RATE + 1)))
    with pytest.raises(AsrTooLongError):
        Decoder(program)(b"OggS", 2.0)


@pytest.mark.skipif(importlib.util.find_spec("faster_whisper") is None, reason="cần --extra asr")
def test_the_pinned_package_really_loads_without_av():
    assert audio_decode.import_faster_whisper().WhisperModel
