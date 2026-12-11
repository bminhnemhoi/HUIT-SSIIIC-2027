"""Kho tệp đính kèm theo băm nội dung (F05 T029; data-model.md mục 2.2).

Loại tệp nhận diện theo vài byte đầu của nội dung, không tin tên tệp hay loại do kênh khai. Tệp lớn hơn 10 MB bị từ chối;
tin vẫn được nhận, chỉ thiếu tệp đó. Kho chỉ giữ nội dung tệp, không giữ người gửi.
"""

from __future__ import annotations

import hashlib
import os
import re
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

MAX_ATTACHMENT_BYTES = 10 * 1024 * 1024
MAX_ATTACHMENTS_PER_MESSAGE = 10  # giới hạn ảnh của F21

AttachmentKind = Literal["image", "voice", "file"]
_STORED_NAME = re.compile(r"[0-9a-f]{64}\.(jpg|png|webp|gif|ogg|amr|m4a|wav|aac|mp3|bin)")


class AttachmentRejectedError(ValueError):
    """Tệp không nhận được (quá lớn, rỗng). Lý do không chứa nội dung tệp."""


@dataclass(frozen=True, slots=True)
class StoredAttachment:
    ref: str  # "<loại>:<sha256>.<đuôi>", là giá trị trong RawMessage.attachments
    kind: AttachmentKind
    mime: str
    size: int
    sha256: str


def sniff(data: bytes) -> tuple[AttachmentKind, str, str]:
    """(loại, MIME, đuôi tệp) theo chữ ký đầu tệp."""
    if data.startswith(b"\xff\xd8\xff"):
        return "image", "image/jpeg", "jpg"
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image", "image/png", "png"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "image", "image/webp", "webp"
    if data.startswith((b"GIF87a", b"GIF89a")):
        return "image", "image/gif", "gif"
    if data.startswith(b"OggS"):
        return "voice", "audio/ogg", "ogg"
    if data.startswith(b"#!AMR"):
        return "voice", "audio/amr", "amr"
    if data[4:8] == b"ftyp" and data[8:12] in {b"M4A ", b"M4B "}:
        return "voice", "audio/mp4", "m4a"
    if data[:4] == b"RIFF" and data[8:12] == b"WAVE":
        return "voice", "audio/wav", "wav"
    if len(data) > 1 and data[0] == 0xFF and data[1] & 0xF6 == 0xF0:  # khung ADTS (.aac, tin thoại Zalo)
        return "voice", "audio/aac", "aac"
    if data.startswith(b"ID3") or (
        len(data) > 1 and data[0] == 0xFF and data[1] & 0xE6 in {0xE2, 0xE4, 0xE6}
    ):
        return "voice", "audio/mpeg", "mp3"
    return "file", "application/octet-stream", "bin"


class AttachmentStore:
    """Ghi tệp vào ``root`` theo tên băm nội dung; cùng nội dung chỉ ghi một lần. ``root=None``: chỉ giữ trong bộ nhớ."""

    def __init__(self, root: Path | None = None) -> None:
        self._root = root
        self._memory: dict[str, bytes] = {}

    def put(self, data: bytes, *, declared_type: str | None = None) -> StoredAttachment:
        """``declared_type`` của kênh chỉ để tham khảo; loại tệp lấy theo nội dung."""
        del declared_type
        if not data:
            raise AttachmentRejectedError("tệp rỗng")
        if len(data) > MAX_ATTACHMENT_BYTES:
            raise AttachmentRejectedError("tệp lớn hơn 10 MB")
        kind, mime, ext = sniff(data)
        digest = hashlib.sha256(data).hexdigest()
        name = f"{digest}.{ext}"
        if self._root is None:
            self._memory[name] = data
        else:
            self._write(name, data)
        return StoredAttachment(ref=f"{kind}:{name}", kind=kind, mime=mime, size=len(data), sha256=digest)

    def read(self, ref: str) -> bytes:
        """Đọc tệp theo ``ref``. Tên tệp phải đúng dạng băm do ``put`` sinh, nên không đọc được tệp ngoài kho."""
        kind, _, name = ref.partition(":")
        if kind not in {"image", "voice", "file"} or not _STORED_NAME.fullmatch(name):
            raise AttachmentRejectedError("tham chiếu tệp không hợp lệ")
        if self._root is None:
            return self._memory[name]
        return (self._root / name).read_bytes()

    def _write(self, name: str, data: bytes) -> None:
        assert self._root is not None
        target = self._root / name
        if target.exists():
            return
        self._root.mkdir(parents=True, exist_ok=True)
        fd, tmp = tempfile.mkstemp(dir=self._root, prefix=".tmp-")
        try:
            with os.fdopen(fd, "wb") as handle:
                handle.write(data)
            os.replace(tmp, target)
        except BaseException:
            Path(tmp).unlink(missing_ok=True)
            raise
