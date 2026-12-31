"""Trộn tiếng nền (mưa, gió, máy nổ) vào đoạn ghi âm sạch ở mức SNR định trước (F20 T025, T037, T038).

Chỉ dùng thư viện chuẩn. Tệp ra nằm ngoài kho mã, tên ``<clip_id>.wav``. Lệnh in mã băm, thời lượng và SNR đo được để chép vào
``clips`` của bảng khai; nó không ghi bảng khai và không sinh ``consent_ref``: mã đó chỉ có khi đã có bản ký thật.

SNR = 20·log10(RMS tiếng nói / RMS tiếng nền), tính trên cả đoạn, gồm cả chỗ ngừng nói.

Cách dùng (trong backend/):
  uv run python ../eval/asr/mix_noise.py --speech sach.wav --noise mua.wav --snr 15 --clip-id trung-01-mua-01
"""

from __future__ import annotations

import argparse
import hashlib
import math
import os
import re
import sys
import wave
from array import array
from collections.abc import Sequence
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
AUDIO_DIR_ENV = "CUUNAN_ASR_EVAL_DIR"
PEAK = 32767


class MixError(ValueError):
    """Đầu vào không trộn được: dừng, không ghi tệp."""


def read_wav(path: Path) -> tuple[int, array[int]]:
    """Tần số lấy mẫu và các mẫu; chỉ nhận WAV một kênh, 16 bit."""
    try:
        with wave.open(str(path), "rb") as f:
            if (f.getnchannels(), f.getsampwidth()) != (1, 2):
                raise MixError(f"{path.name}: cần WAV một kênh, 16 bit")
            rate, declared = f.getframerate(), f.getnframes()
            raw = f.readframes(declared)
    except (wave.Error, EOFError) as exc:
        raise MixError(f"{path.name}: không đọc được WAV ({exc})") from exc
    if len(raw) != declared * 2:
        raise MixError(f"{path.name}: tệp WAV bị cắt, ngắn hơn phần đầu tệp khai")
    samples = array("h", raw)
    if sys.byteorder == "big":
        samples.byteswap()
    return rate, samples


def rms(samples: Sequence[float]) -> float:
    return math.sqrt(sum(x * x for x in samples) / len(samples)) if samples else 0.0


def mix(speech: Sequence[int], noise: Sequence[int], snr_db: float) -> tuple[array[int], float]:
    """Mẫu đã trộn và SNR đo lại. Nền ngắn hơn thì lặp; vượt biên độ thì hạ cả hai cùng một tỉ lệ, SNR không đổi."""
    if not speech or not noise:
        raise MixError("tệp âm thanh rỗng")
    bed = [noise[i % len(noise)] for i in range(len(speech))]
    loud, floor = rms(speech), rms(bed)
    if not loud or not floor:
        raise MixError("tiếng nói hoặc tiếng nền chỉ có im lặng")
    gain = loud / (floor * 10 ** (snr_db / 20))
    scaled = [x * gain for x in bed]
    total = [s + n for s, n in zip(speech, scaled, strict=True)]
    shrink = min(1.0, PEAK / max(abs(x) for x in total))
    return array("h", (round(x * shrink) for x in total)), 20 * math.log10(loud / rms(scaled))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Trộn tiếng nền vào đoạn ghi âm sạch (F20)")
    parser.add_argument("--speech", type=Path, required=True)
    parser.add_argument("--noise", type=Path, required=True)
    parser.add_argument("--snr", type=float, required=True, help="dB; bảng khai dùng 10, 15, 20")
    parser.add_argument("--clip-id", required=True)
    parser.add_argument("--audio-dir", type=Path, help=f"thư mục âm thanh (mặc định: biến {AUDIO_DIR_ENV})")
    args = parser.parse_args(argv)
    folder = args.audio_dir or (Path(os.environ[AUDIO_DIR_ENV]) if os.environ.get(AUDIO_DIR_ENV) else None)
    try:
        if folder is None or not folder.is_dir():
            raise MixError(f"cần thư mục âm thanh có sẵn: --audio-dir hoặc biến {AUDIO_DIR_ENV}")
        if folder.resolve().is_relative_to(ROOT):
            raise MixError("thư mục âm thanh nằm trong kho mã")
        if not re.fullmatch(r"[a-z0-9-]+", args.clip_id):
            raise MixError("clip_id chỉ gồm chữ thường không dấu, số và gạch nối")
        out = folder / f"{args.clip_id}.wav"
        rate, speech = read_wav(args.speech)
        noise_rate, noise = read_wav(args.noise)
        if rate != noise_rate:
            raise MixError(f"tần số lấy mẫu khác nhau: {rate} và {noise_rate} Hz")
        mixed, measured = mix(speech, noise, args.snr)
        if sys.byteorder == "big":
            mixed.byteswap()
        with out.open("xb") as raw, wave.open(raw, "wb") as f:  # "x": không ghi đè đoạn đã khai
            f.setnchannels(1)
            f.setsampwidth(2)
            f.setframerate(rate)
            f.writeframes(mixed.tobytes())
    except (MixError, OSError) as exc:
        print(f"DỪNG: {exc}", file=sys.stderr)
        return 2
    print(f'sha256: "{hashlib.sha256(out.read_bytes()).hexdigest()}"')
    print(f"duration_s: {len(speech) / rate:.1f}")
    print(f"snr_db: {measured:.1f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
