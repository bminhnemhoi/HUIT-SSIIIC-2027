"""Kho âm thanh tách khỏi nhật ký và bảng tin (F20 T044, AC-F20-19, AC-F20-21).

Âm thanh chỉ được tham chiếu bằng khóa ``pii://audio/<16 hex>`` (băm nội dung), giống ``pii://contact`` của số liên
lạc: nhật ký, bảng tin và giao diện chỉ thấy khóa, không thấy byte. ``purge`` xóa byte nhưng giữ bản ghi (mã băm, kiểu
tệp) để nhật ký còn đối chiếu được. Bản demo giữ trong bộ nhớ; đi cùng kho bền thì ghi thêm ra thư mục ``root``, mỗi âm
thanh một tệp byte và một tệp mô tả; bản Postgres dùng bảng ``pii.audio`` (infra/db/schema.sql).
"""

from __future__ import annotations

import hashlib
import json
import logging
import os
import threading
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path

log = logging.getLogger(__name__)

AUDIO_REF = "pii://audio/"
AUDIO_KEEP = timedelta(days=30)  # Vai A duyệt 23/12/2026, docs/minh-bach/chinh-sach-luu-giu.md
AUDIO_MIMES = frozenset(
    {
        "audio/wav",
        "audio/x-wav",
        "audio/mpeg",
        "audio/ogg",
        "audio/webm",
        "audio/mp4",
        "audio/flac",
        "audio/aac",  # tin thoại Zalo
        "audio/amr",  # tin thoại qua MMS
    }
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
    saved: bool = False  # đã nằm trên đĩa; đĩa đầy thì byte chỉ còn trong bộ nhớ tới lần cất sau


class AudioVault:
    def __init__(self, root: Path | None = None, *, wipe: bool = False) -> None:
        self._records: dict[str, _Record] = {}
        self._lock = threading.Lock()
        self._root = root
        if root is None:
            return
        root.mkdir(parents=True, exist_ok=True)
        for meta in sorted(root.glob("*.json")):
            audio = meta.with_suffix(".audio")
            if wipe:
                audio.unlink(missing_ok=True)
                meta.unlink()
                continue
            row = json.loads(meta.read_text(encoding="utf-8"))
            self._records[f"{AUDIO_REF}{meta.stem}"] = _Record(
                row["sha256"],
                row["mime"],
                datetime.fromisoformat(row["purge_after"]),
                audio.read_bytes() if audio.exists() else None,
                saved=True,
            )
        for stray in (*root.glob("*.part"), *root.glob("*.audio")):  # cất dở dang: không thuộc tin nào
            if not stray.with_suffix(".json").exists() or stray.suffix == ".part":
                stray.unlink(missing_ok=True)

    def _path(self, ref: str, suffix: str) -> Path:
        assert self._root is not None
        return self._root / f"{ref.removeprefix(AUDIO_REF)}{suffix}"

    def _write(self, ref: str, rec: _Record) -> None:
        """Byte trước, tệp mô tả sau: tệp mô tả có mặt nghĩa là âm thanh đã nằm đủ trên đĩa."""
        assert rec.data is not None
        row = {"sha256": rec.sha256, "mime": rec.mime, "purge_after": rec.purge_after.isoformat()}
        for suffix, data in ((".audio", rec.data), (".json", json.dumps(row).encode())):
            part = self._path(ref, suffix + ".part")
            part.write_bytes(data)
            os.replace(part, self._path(ref, suffix))

    def _save(self) -> None:
        """(Đang giữ khóa) Ghi các âm thanh chưa nằm trên đĩa. Đĩa không ghi được thì tin vẫn phải được nhận."""
        for ref, rec in self._records.items():
            if rec.data is None or rec.saved:
                continue
            try:
                self._write(ref, rec)
            except OSError as exc:
                log.error("không ghi được âm thanh ra đĩa (%s), chỉ còn trong bộ nhớ", type(exc).__name__)
                return
            rec.saved = True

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
        ref = f"{AUDIO_REF}{digest[:16]}"
        with self._lock:
            rec = self._records.get(ref)
            if rec is None or rec.data is None:
                self._records[ref] = _Record(digest, mime, purge_after, audio)
            elif purge_after > rec.purge_after:  # cùng một bản ghi âm gửi lại: hạn tính theo lần gửi sau
                rec.purge_after = purge_after
                rec.saved = False
            if self._root is not None:
                self._save()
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

    def mime(self, ref: str) -> str:
        with self._lock:
            rec = self._records.get(ref)
            if rec is None:
                raise AudioNotFoundError(ref)
            return rec.mime

    def is_purged(self, ref: str) -> bool:
        with self._lock:
            rec = self._records.get(ref)
            return rec is None or rec.data is None

    def purge(self, ref: str) -> bool:
        """Xóa byte; True nếu vừa xóa, False nếu khóa lạ hoặc đã xóa từ trước."""
        with self._lock:
            rec = self._records.get(ref)
            if rec is None or rec.data is None:
                return False
            if self._root is not None:
                self._path(ref, ".audio").unlink(missing_ok=True)
            rec.data = None
            return True

    def due_for_purge(self, now: datetime) -> list[str]:
        with self._lock:
            return [r for r, rec in self._records.items() if rec.data is not None and rec.purge_after <= now]
