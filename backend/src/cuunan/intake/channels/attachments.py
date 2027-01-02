"""Nhận diện tệp đính kèm theo vài byte đầu của nội dung (F05 T029; data-model.md mục 2.2).

Không tin tên tệp hay loại do kênh khai. Tệp quá 10 MB bị bỏ; tin vẫn được nhận, chỉ thiếu tệp đó.
"""

from __future__ import annotations

from typing import Literal

MAX_ATTACHMENT_BYTES = 10 * 1024 * 1024
MAX_ATTACHMENTS_PER_MESSAGE = 10  # giới hạn ảnh của F21

AttachmentKind = Literal["image", "voice", "file"]


def sniff(data: bytes) -> tuple[AttachmentKind, str]:
    """(loại, MIME) theo chữ ký đầu tệp. Ảnh: ba dạng mà F21 đọc được, và GIF (F21 giữ làm tệp, không mô tả)."""
    if data.startswith(b"\xff\xd8\xff"):
        return "image", "image/jpeg"
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image", "image/png"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "image", "image/webp"
    if data.startswith((b"GIF87a", b"GIF89a")):
        return "image", "image/gif"
    if data.startswith(b"OggS"):
        return "voice", "audio/ogg"
    if data.startswith(b"#!AMR"):
        return "voice", "audio/amr"
    if data[4:8] == b"ftyp" and data[8:12] in {b"M4A ", b"M4B "}:
        return "voice", "audio/mp4"
    if data[:4] == b"RIFF" and data[8:12] == b"WAVE":
        return "voice", "audio/wav"
    sync = len(data) > 1 and data[0] == 0xFF
    if sync and data[1] & 0xF6 == 0xF0:  # khung ADTS (.aac, tin thoại Zalo)
        return "voice", "audio/aac"
    if data.startswith(b"ID3") or (sync and data[1] & 0xE6 in {0xE2, 0xE4, 0xE6}):
        return "voice", "audio/mpeg"
    return "file", "application/octet-stream"
