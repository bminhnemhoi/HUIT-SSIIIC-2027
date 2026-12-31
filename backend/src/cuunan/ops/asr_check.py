"""Kiểm bộ nhận dạng giọng nói trên máy này trước diễn tập (F20 T026): ``python -m cuunan.ops.asr_check``.

Nạp đúng mô hình trong cấu hình rồi cho chạy một tệp tổng hợp (một nốt nhạc). In JSON, thoát mã 1 khi chưa chạy được.
Đây không phải phép đo chất lượng nghe: tệp tổng hợp không có lời nói. Không in lời nghe được, không ghi bộ đệm.
"""

from __future__ import annotations

import argparse
import io
import json
import math
import struct
import sys
import time
import wave
from importlib import metadata
from pathlib import Path
from typing import Any

from cuunan.config import Settings
from cuunan.extraction.asr import AsrTooLongError, AsrUnavailableError, FasterWhisperEngine
from cuunan.extraction.audio_decode import NoDecoderError

PACKAGES = ("faster-whisper", "ctranslate2", "av", "onnxruntime", "tokenizers")


def _note(seconds: float = 2.0, rate: int = 16_000) -> bytes:
    out = io.BytesIO()
    with wave.open(out, "wb") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(rate)
        f.writeframes(
            b"".join(
                struct.pack("<h", int(8000 * math.sin(2 * math.pi * 440 * i / rate)))
                for i in range(int(rate * seconds))
            )
        )
    return out.getvalue()


def _versions() -> dict[str, str | None]:
    found: dict[str, str | None] = {}
    for name in PACKAGES:
        try:
            found[name] = metadata.version(name)
        except metadata.PackageNotFoundError:
            found[name] = None
    return found


def check(settings: Settings, audio: bytes | None = None) -> dict[str, Any]:
    report: dict[str, Any] = {
        "ready": False,
        "reason": None,
        "engine": settings.asr_engine,
        "packages": _versions(),
    }
    if settings.asr_engine != FasterWhisperEngine.name:
        return report | {"reason": "CUUNAN_ASR_ENGINE chưa đặt faster_whisper"}
    try:
        if (why := FasterWhisperEngine.missing(settings.asr_model_dir)) is not None:
            return report | {"reason": why}
        assert settings.asr_model_dir is not None
        engine = FasterWhisperEngine(settings.asr_model_dir, settings.asr_compute_type, settings.asr_ffmpeg)
        # ``False``: tin thoại Zalo (aac), ogg, m4a, mp3 chờ người nghe; chỉ WAV được phiên âm
        report["reads_compressed"] = engine.reads_compressed
        report |= {"model_version": engine.model_version, "params_version": engine.params_version}
        started = time.perf_counter()
        engine.transcribe(_note(), settings.asr_max_seconds)  # lần đầu: gồm cả lúc nạp mô hình
        report["first_run_s"] = round(time.perf_counter() - started, 2)
        if audio is not None:
            started = time.perf_counter()
            heard = engine.transcribe(audio, settings.asr_max_seconds)
            report["file"] = {
                "duration_s": heard.duration_s,
                "took_s": round(time.perf_counter() - started, 2),
                "segments": len(heard.segments),
            }
    except AsrTooLongError:
        return report | {"reason": "tệp dài hơn CUUNAN_ASR_MAX_SECONDS"}
    except NoDecoderError:
        return report | {"reason": "tệp nén cần FFmpeg (CUUNAN_ASR_FFMPEG)"}
    except AsrUnavailableError as exc:
        return report | {"reason": str(exc)}
    except Exception as exc:  # thư viện ngoài: chỉ nêu tên lỗi, thông điệp có thể chứa đường dẫn
        return report | {"reason": f"bộ nhận dạng báo lỗi ({type(exc).__name__})"}
    return report | {"ready": True}


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):  # Windows: đầu ra chuyển vào tệp dùng cp1252
        sys.stdout.reconfigure(encoding="utf-8")  # pyright: ignore[reportAttributeAccessIssue]
    parser = argparse.ArgumentParser(description="Kiểm bộ nhận dạng giọng nói cục bộ (F20 T026)")
    parser.add_argument("--wav", type=Path, help="đo thêm thời gian trên một tệp; không in lời nghe được")
    args = parser.parse_args(argv)
    report = check(Settings(), args.wav.read_bytes() if args.wav else None)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["ready"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
