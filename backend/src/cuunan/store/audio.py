"""Kho âm thanh tách khỏi nhật ký và bảng tin (F20 T044, AC-F20-19, AC-F20-21).

Âm thanh chỉ được tham chiếu bằng khóa ``pii://audio/<16 hex>`` (băm nội dung), giống ``pii://contact`` của số liên
lạc: nhật ký, bảng tin và giao diện chỉ thấy khóa, không thấy byte. ``purge`` xóa byte nhưng giữ bản ghi (mã băm, kiểu
tệp) để nhật ký còn đối chiếu được. Bản demo giữ trong bộ nhớ; bản Postgres dùng bảng ``pii.audio`` (infra/db/schema.sql).
"""

from __future__ import annotations

import hashlib
import threading
from dataclasses import dataclass
from datetime import datetime

AUDIO_MIMES = frozenset(
    {"audio/wav", "audio/x-wav", "audio/mpeg", "audio/ogg", "audio/webm", "audio/mp4", "audio/flac"}
)


class AudioNotFoundError(KeyError):
    """Khóa âm thanh không có trong kho."""


class AudioPurgedError(LookupError):
    """Âm thanh đã bị xóa theo thao tác hoặc hết hạn (HTTP 410)."""


@dataclass
class _Record:
    sha256: str
    mime: str
    purge_after: datetime
    data: bytes | None  # None sau khi purge


class AudioVault:
    def __init__(self) -> None:
        self._records: dict[str, _Record] = {}
        self._lock = threading.Lock()

    def __len__(self) -> int:
        return len(self._records)

    def __repr__(self) -> str:  # không bao giờ in byte âm thanh
        return f"AudioVault(records={len(self._records)})"

    def put(self, audio: bytes, mime: str, purge_after: datetime) -> str:
        if not audio:
            raise ValueError("âm thanh rỗng")
        if mime not in AUDIO_MIMES:
            raise ValueError(f"kiểu tệp không phải âm thanh: {mime!r}")
        if purge_after.tzinfo is None:
            raise ValueError("purge_after phải có múi giờ")
        digest = hashlib.sha256(audio).hexdigest()
        ref = f"pii://audio/{digest[:16]}"
        with self._lock:
            rec = self._records.get(ref)
            if rec is None or rec.data is None:
                self._records[ref] = _Record(digest, mime, purge_after, audio)
        return ref

    def get(self, ref: str) -> bytes:
        with self._lock:
            rec = self._records.get(ref)
            if rec is None:
                raise AudioNotFoundError(ref)
            if rec.data is None:
                raise AudioPurgedError(ref)
            return rec.data

    def sha256(self, ref: str) -> str:
        with self._lock:
            rec = self._records.get(ref)
            if rec is None:
                raise AudioNotFoundError(ref)
            return rec.sha256

    def purge(self, ref: str) -> bool:
        """Xóa byte; True nếu vừa xóa, False nếu khóa lạ hoặc đã xóa từ trước."""
        with self._lock:
            rec = self._records.get(ref)
            if rec is None or rec.data is None:
                return False
            rec.data = None
            return True

    def due_for_purge(self, now: datetime) -> list[str]:
        with self._lock:
            return [r for r, rec in self._records.items() if rec.data is not None and rec.purge_after <= now]
