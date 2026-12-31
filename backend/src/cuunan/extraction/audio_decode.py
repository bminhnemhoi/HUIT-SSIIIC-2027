"""Giải mã âm thanh cho bộ nhận dạng mà không nạp PyAV (F20 T019, T049; ADR-0007).

faster-whisper kéo theo ``av``, mà bánh xe ``av`` đóng kèm ``libx264`` và ``libx265`` (GPL). ``pyproject.toml`` loại ``av``
khỏi cây phụ thuộc (``tool.uv`` ``exclude-dependencies``). WAV PCM được đọc ngay ở đây bằng thư viện chuẩn và numpy. Tệp nén
(aac của Zalo, ogg, m4a, mp3, webm, amr) cần một chương trình FFmpeg do người vận hành đặt sẵn, chạy ở tiến trình riêng;
bản FFmpeg có thành phần GPL hoặc nonfree bị từ chối. Không có FFmpeg thì tệp nén chờ người nghe.
"""

from __future__ import annotations

import importlib
import io
import re
import struct
import subprocess
import sys
import wave
from collections.abc import Iterator
from pathlib import Path
from types import ModuleType
from typing import Any

import numpy as np

RATE = 16_000  # Whisper chỉ nhận 16 kHz, một kênh
FFMPEG_TIMEOUT_S = 60
# Chỉ các dạng kho âm thanh nhận. Danh sách phát (m3u8, concat) có thể trỏ tới tệp khác trên máy nên không có ở đây
_FORMATS = "aac,ogg,mp3,mov,mp4,m4a,matroska,webm,flac,amr,wav"
# Thư viện GPL hay gặp: có bản dựng bật chúng mà không khai ``--enable-gpl`` (chính FFmpeg trong bánh xe ``av``)
_NOT_ALLOWED = re.compile(
    r"--enable-(gpl|nonfree|libx264|libx265|libxvid|libvidstab|librubberband|libfdk-aac)\b"
)


class AsrTooLongError(ValueError):
    """Âm thanh dài hơn ``asr_max_seconds``: không phiên âm một phần rồi coi như đã nghe hết."""


class NoDecoderError(ValueError):
    """Dạng tệp này chưa có gì trên máy giải mã được; bộ nhận dạng vẫn chạy với dạng khác."""


class FfmpegRefusedError(RuntimeError):
    """FFmpeg trong cấu hình không dùng được. Thông điệp cho người vận hành đọc, không có đường dẫn."""


def import_faster_whisper() -> Any:
    """Nạp faster-whisper với một mô-đun ``av`` rỗng: thư viện nhập ``av`` ngay lúc nạp nhưng chỉ dùng khi tự giải mã, còn ở
    đây nó luôn nhận mảng đã giải mã. Máy có cài sẵn ``av`` thì thư viện GPL trong đó cũng không được nạp."""
    if (loaded := sys.modules.get("faster_whisper")) is not None:
        return loaded
    before = sys.modules.get("av")
    sys.modules["av"] = ModuleType("av", "Chỗ trống thay PyAV (xem cuunan.extraction.audio_decode).")
    try:
        return importlib.import_module("faster_whisper")
    finally:
        if before is None:
            sys.modules.pop("av", None)
        else:
            sys.modules["av"] = before


def _resample(samples: np.ndarray, rate: int) -> np.ndarray:
    """Đổi tần số bằng cách cắt hoặc nối phổ: phần trên nửa tần số mới bị bỏ hẳn nên không gập phổ."""
    if rate == RATE:
        return samples
    size = max(1, round(len(samples) * RATE / rate))
    spectrum = np.fft.rfft(samples)[: size // 2 + 1]
    return np.fft.irfft(spectrum, size) * (size / len(samples))


def _read_wav(audio: bytes, max_seconds: float) -> np.ndarray:
    with wave.open(io.BytesIO(audio)) as f:
        rate, channels, width = f.getframerate(), f.getnchannels(), f.getsampwidth()
        if not 1_000 <= rate <= 384_000 or not 1 <= width <= 4:
            raise ValueError("thông số WAV bất thường")
        want, declared = int((max_seconds + 1) * rate), f.getnframes()
        raw = f.readframes(want)
        # Máy ghi thẳng ra luồng để cỡ tối đa vì chưa biết độ dài; còn lại, thiếu dữ liệu là tệp bị cắt giữa chừng
        streamed = declared * width * channels >= 0x7FFF_0000
    if not streamed and len(raw) < min(want, declared) * width * channels:
        raise ValueError("tệp WAV bị cắt")
    raw = raw[: len(raw) // (width * channels) * (width * channels)]
    if width == 1:  # WAV 8 bit không dấu
        samples = np.frombuffer(raw, np.uint8).astype(np.float64) / 128 - 1
    else:  # dồn byte vào phần cao của số 32 bit: một đường cho cả 16, 24 và 32 bit
        wide = np.zeros((len(raw) // width, 4), np.uint8)
        wide[:, 4 - width :] = np.frombuffer(raw, np.uint8).reshape(-1, width)
        samples = wide.reshape(-1).view("<i4").astype(np.float64) / 2**31
    mono = samples.reshape(-1, channels).mean(axis=1)
    if len(mono) > max_seconds * rate:
        raise AsrTooLongError
    return _resample(mono, rate) if len(mono) else mono


def _boxes(data: bytes | bytearray, at: int, end: int) -> Iterator[tuple[bytes, int, int]]:
    """Các hộp MP4 liền nhau: loại, vị trí, cỡ."""
    while at + 8 <= end:
        size, kind = struct.unpack_from(">I4s", data, at)
        if size == 1 and at + 16 <= end:
            size = struct.unpack_from(">Q", data, at + 8)[0]
        elif size == 0:
            size = end - at
        if size < 8 or at + size > end:
            raise ValueError("tệp MP4 bị cắt")
        yield kind, at, size
        at += size


def _index_first(audio: bytes) -> bytes:
    """Điện thoại ghi m4a với mục lục (``moov``) ở cuối, FFmpeg đọc từ stdin thì không quay lại được. Đưa mục lục lên đầu
    ngay trong bộ nhớ, để không phải ghi giọng người gọi ra tệp tạm."""
    top = list(_boxes(audio, 0, len(audio)))
    kinds = [kind for kind, _, _ in top]
    if b"moov" not in kinds or b"mdat" not in kinds or kinds.index(b"moov") < kinds.index(b"mdat"):
        return audio
    _, at, size = top[kinds.index(b"moov")]
    index = bytearray(audio[at : at + size])

    def shift(start: int, end: int, path: tuple[bytes, ...]) -> None:
        for kind, box, length in _boxes(index, start, end):
            if path and kind == path[0]:
                shift(box + 8, box + length, path[1:])
            elif not path and kind in (
                b"stco",
                b"co64",
            ):  # bảng vị trí dữ liệu: dữ liệu lùi lại đúng cỡ mục lục
                width = 4 if kind == b"stco" else 8
                count = struct.unpack_from(">I", index, box + 12)[0] if length >= 16 else 0
                # Bảng phải nằm gọn trong hộp của nó: nhiều hộp nhỏ cùng khai bảng dài sẽ làm máy cộng lại cả tệp mỗi hộp
                if length < 16 or count > (length - 16) // width:
                    raise ValueError("tệp MP4 hỏng")
                places = np.frombuffer(index, f">u{width}", count, box + 16)
                places += size

    shift(8, size, (b"trak", b"mdia", b"minf", b"stbl"))
    head = top[0][2]  # hộp ``ftyp``
    return audio[:head] + bytes(index) + audio[head:at] + audio[at + size :]


def _run(args: list[str], **more: Any) -> subprocess.CompletedProcess[bytes]:
    return subprocess.run(  # noqa: S603  (chương trình do người vận hành đặt; tham số cố định, dữ liệu chỉ đi qua stdin)
        args,
        capture_output=True,
        check=False,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        **more,
    )


class Decoder:
    """Đổi một tệp âm thanh thành mảng 16 kHz một kênh. Âm thanh chỉ ở trong bộ nhớ, không ghi tệp tạm."""

    def __init__(self, ffmpeg: Path | None = None) -> None:
        self._ffmpeg = ffmpeg
        if ffmpeg is not None:
            self._check(ffmpeg)

    @property
    def reads_compressed(self) -> bool:
        return self._ffmpeg is not None

    @staticmethod
    def _check(ffmpeg: Path) -> None:
        if not ffmpeg.is_file():
            raise FfmpegRefusedError("không thấy chương trình FFmpeg (CUUNAN_ASR_FFMPEG)")
        try:
            told = _run([str(ffmpeg), "-version"], timeout=FFMPEG_TIMEOUT_S, stdin=subprocess.DEVNULL)
        except (OSError, subprocess.SubprocessError) as exc:
            raise FfmpegRefusedError(f"FFmpeg không chạy được ({type(exc).__name__})") from exc
        built = re.search(r"^configuration:.*$", told.stdout.decode("utf-8", "replace"), re.MULTILINE)
        if told.returncode or built is None:
            raise FfmpegRefusedError("FFmpeg không cho biết cách dựng nên không kiểm được giấy phép")
        if bad := sorted(set(_NOT_ALLOWED.findall(built.group(0)))):
            raise FfmpegRefusedError(
                f"bản FFmpeg này có thành phần không được dùng: {', '.join(bad)}; cần bản LGPL"
            )

    def __call__(self, audio: bytes, max_seconds: float) -> np.ndarray:
        if audio[:4] == b"RIFF" and audio[8:12] == b"WAVE":
            try:
                return self._checked(_read_wav(audio, max_seconds))
            except wave.Error:  # WAV nén (G.711 của tổng đài, số thực): để FFmpeg đọc
                pass
        if self._ffmpeg is None:
            raise NoDecoderError
        if audio[4:8] == b"ftyp":
            audio = _index_first(audio)
        return self._checked(self._through_ffmpeg(self._ffmpeg, audio, max_seconds))

    @staticmethod
    def _checked(samples: np.ndarray) -> np.ndarray:
        if not len(samples):
            raise ValueError("tệp không có âm thanh")
        return samples.astype(np.float32)

    @staticmethod
    def _through_ffmpeg(ffmpeg: Path, audio: bytes, max_seconds: float) -> np.ndarray:
        read = f"-v error -xerror -protocol_whitelist pipe -format_whitelist {_FORMATS} -i pipe:0 -map 0:a:0"
        write = f"-t {max_seconds + 1} -ac 1 -ar {RATE} -f f32le pipe:1"
        done = _run(
            [str(ffmpeg), *read.split(), *write.split()],
            input=audio,
            timeout=FFMPEG_TIMEOUT_S,
        )
        if done.returncode:  # hỏng giữa chừng: không coi phần đọc được là cả tin
            raise ValueError("FFmpeg không giải mã được tệp")
        samples = np.frombuffer(done.stdout[: len(done.stdout) // 4 * 4], "<f4")
        if len(samples) > max_seconds * RATE:
            raise AsrTooLongError
        return samples
