"""Bộ nhận dạng giả và âm thanh tổng hợp cho kiểm thử F20: âm thanh là một nốt nhạc, không có giọng người nào.

Bộ giả chỉ có trong kiểm thử, không bật được bằng cấu hình: hệ thống chạy thật không bao giờ được bịa ra lời người gọi.
"""

from __future__ import annotations

import io
import math
import struct
import threading
import wave
from collections.abc import Sequence

from cuunan.domain.enums import Channel
from cuunan.domain.models import Speaker
from cuunan.extraction.asr import AsrCache, RawSegment, Recogniser, Recognition, tidy
from cuunan.service import CommandCenter

HELP_VOICE = "Alo cứu với, nhà tui ở thôn Mỹ Xuân xã Hòa Thịnh huyện Tây Hòa, nước lên tới cổ rồi, có 6 người"


def tone(note: int, seconds: float = 0.2) -> bytes:
    """Tệp WAV một nốt nhạc; mỗi ``note`` cho một tệp khác nhau."""
    rate = 8000
    frames = b"".join(
        struct.pack("<h", int(8000 * math.sin(2 * math.pi * (200 + 10 * note) * i / rate)))
        for i in range(int(rate * seconds))
    )
    out = io.BytesIO()
    with wave.open(out, "wb") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(rate)
        f.writeframes(frames)
    return out.getvalue()


def said(
    *parts: str | tuple[str, float], speaker: Speaker = "khong_ro", each_s: float = 5.0
) -> list[RawSegment]:
    """Các đoạn nối tiếp nhau; ``(chữ, độ tin cậy)`` hoặc chỉ chữ (0,95)."""
    rows = [p if isinstance(p, tuple) else (p, 0.95) for p in parts]
    return [
        RawSegment(i * each_s, (i + 1) * each_s, text, sure, unclear=not text, speaker=speaker)
        for i, (text, sure) in enumerate(rows)
    ]


class FakeAsrEngine:
    name = "fake"
    model_version = "fake@1"
    params_version = "p1"

    def __init__(self, script: dict[bytes, Sequence[RawSegment] | Exception]) -> None:
        self.script = script
        self.calls = 0
        self.gate: threading.Event | None = None  # đặt vào để bộ giả "nghe lâu"

    def transcribe(self, audio: bytes, max_seconds: float) -> Recognition:
        self.calls += 1
        if self.gate is not None:
            assert self.gate.wait(20)
        heard = self.script.get(audio, [])
        if isinstance(heard, Exception):
            raise heard
        return tidy(max((s.end_s for s in heard), default=3.0), heard)


def use_fake(
    center: CommandCenter,
    script: dict[bytes, Sequence[RawSegment] | Exception],
    cache: AsrCache | None = None,
    **limits: int,
) -> FakeAsrEngine:
    engine = FakeAsrEngine(script)
    center.asr = Recogniser(engine, cache, **limits)
    return engine


def drain(center: CommandCenter) -> None:
    while center.run_once() is not None:
        pass


def send(center: CommandCenter, audio: bytes, channel: Channel = Channel.WEB, **who: object) -> str:
    """Gửi một tin thoại, xử lý xong; trả mã tin."""
    msg_id = center.ingest_audio(audio, "audio/wav", channel, **who).receipt.msg_id
    drain(center)
    return msg_id


def entries(center: CommandCenter, action: str) -> list[dict]:
    return [e.payload for e in center.ledger if e.action == action]
