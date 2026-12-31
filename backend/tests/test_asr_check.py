"""Lệnh kiểm bộ nhận dạng trước diễn tập (F20 T026), chạy với gói faster-whisper giả."""

from __future__ import annotations

import json
from types import SimpleNamespace

import pytest

from cuunan.config import Settings
from cuunan.ops import asr_check
from tests.asr_tools import tone
from tests.test_asr import model_dir, whisper, words

__all__ = ["model_dir", "whisper"]


def _settings(folder, **more) -> Settings:
    return Settings(asr_engine="faster_whisper", asr_model_dir=folder, **more)


def test_check_reports_version_and_time_but_never_the_words(
    whisper, model_dir, monkeypatch, tmp_path, capsys
):
    whisper.segments = [
        SimpleNamespace(
            start=0.0,
            end=4.0,
            text="nước lên tới cổ",
            words=words(0.9),
            no_speech_prob=0.1,
            compression_ratio=1.0,
        )
    ]
    monkeypatch.setattr(asr_check, "Settings", lambda: _settings(model_dir))
    wav = tmp_path / "thu.wav"
    wav.write_bytes(tone(1))
    assert asr_check.main(["--wav", str(wav)]) == 0
    printed = capsys.readouterr().out
    report = json.loads(printed)
    assert report["ready"] is True
    assert report["model_version"].startswith("phowhisper-thu@")
    assert report["file"]["segments"] == 1
    assert report["reads_compressed"] is False, "chưa có FFmpeg: chỉ WAV được phiên âm"
    assert "nước" not in printed
    assert str(tmp_path) not in printed


def test_check_fails_with_the_reason(whisper, model_dir, monkeypatch, capsys):
    (model_dir / "tokenizer.json").unlink()
    monkeypatch.setattr(asr_check, "Settings", lambda: _settings(model_dir))
    assert asr_check.main([]) == 1
    assert "tokenizer.json" in json.loads(capsys.readouterr().out)["reason"]


@pytest.mark.parametrize("engine", ["none"])
def test_check_says_when_it_is_switched_off(engine):
    report = asr_check.check(Settings(asr_engine=engine))
    assert report["ready"] is False
    assert "CUUNAN_ASR_ENGINE" in report["reason"]


def test_check_says_a_compressed_file_needs_ffmpeg(whisper, model_dir):
    report = asr_check.check(_settings(model_dir), b"OggS" + bytes(64))
    assert report["ready"] is False
    assert "CUUNAN_ASR_FFMPEG" in report["reason"]
