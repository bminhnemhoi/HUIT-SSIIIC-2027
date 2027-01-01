"""Kiểm thử công cụ trộn tiếng nền (F20 T025, T037, T038). Âm thanh là nốt nhạc và nhiễu ngẫu nhiên, không có giọng người."""

from __future__ import annotations

import hashlib
import math
import random
import sys
import wave
from array import array
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from eval.asr.mix_noise import MixError, main, mix, read_wav, rms  # noqa: E402

RATE = 8000
TONE = [round(12000 * math.sin(2 * math.pi * 300 * i / RATE)) for i in range(RATE)]
_RNG = random.Random(20)
HISS = [_RNG.randint(-6000, 6000) for _ in range(RATE // 3)]  # ngắn hơn tiếng nói để thử phần lặp


def _wav(path: Path, samples: list[int], rate: int = RATE, channels: int = 1) -> Path:
    with wave.open(str(path), "wb") as f:
        f.setnchannels(channels)
        f.setsampwidth(2)
        f.setframerate(rate)
        f.writeframes(array("h", samples).tobytes())
    return path


@pytest.mark.parametrize("target", [10, 15, 20])
def test_mix_reaches_target_ratio(target):
    mixed, measured = mix(TONE, HISS, target)
    left = [m - s for m, s in zip(mixed, TONE, strict=True)]
    assert measured == pytest.approx(target, abs=0.01)
    assert 20 * math.log10(rms(TONE) / rms(left)) == pytest.approx(target, abs=0.1), "đo lại từ tệp đã trộn"


def test_loud_mix_is_scaled_not_clipped():
    loud = [round(x * 2.7) for x in TONE]
    mixed, measured = mix(loud, HISS, 0)
    peak = max(abs(x) for x in mixed)
    assert peak == 32767
    assert sum(abs(x) == peak for x in mixed) < 5, "hạ biên độ chứ không cắt đỉnh"
    assert measured == pytest.approx(0, abs=0.01)


@pytest.mark.parametrize(("speech", "noise"), [([], HISS), (TONE, []), ([0] * 9, HISS), (TONE, [0] * 9)])
def test_empty_or_silent_input_stops(speech, noise):
    with pytest.raises(MixError):
        mix(speech, noise, 10)


def _run(tmp_path: Path, folder: Path, clip_id: str = "trung-01-mua-01", **noise: int) -> int:
    speech, rain = _wav(tmp_path / "s.wav", TONE), _wav(tmp_path / "n.wav", HISS, **noise)
    args = ["--speech", str(speech), "--noise", str(rain), "--snr", "15"]
    return main([*args, "--clip-id", clip_id, "--audio-dir", str(folder)])


def test_command_writes_clip_and_prints_row_fields_without_consent(tmp_path, capsys):
    folder = tmp_path / "am-thanh"
    folder.mkdir()
    assert _run(tmp_path, folder) == 0
    clip = folder / "trung-01-mua-01.wav"
    out = capsys.readouterr().out
    assert hashlib.sha256(clip.read_bytes()).hexdigest() in out
    assert "duration_s: 1.0" in out
    assert "snr_db: 15.0" in out
    assert "consent_ref" not in out
    assert read_wav(clip)[0] == RATE

    before = clip.read_bytes()
    assert _run(tmp_path, folder) == 2, "không ghi đè đoạn đã có"
    assert clip.read_bytes() == before


def test_command_refuses_bad_places_and_formats(tmp_path, capsys):
    folder = tmp_path / "am-thanh"
    folder.mkdir()
    assert _run(tmp_path, ROOT / "eval" / "asr") == 2
    assert "kho mã" in capsys.readouterr().err
    assert _run(tmp_path, tmp_path / "khong-co") == 2
    assert _run(tmp_path, folder, clip_id="../ra-ngoai") == 2
    assert _run(tmp_path, folder, rate=16000) == 2
    assert _run(tmp_path, folder, channels=2) == 2
    assert list(folder.iterdir()) == []
